// Downloads the source assets a room needs into pipeline/cache/ (git-ignored) and records where each
// came from and under which licence in pipeline/cache/MANIFEST.json. Re-running skips what is there.
// Usage: node pipeline/fetch.mjs severance
import { mkdirSync, existsSync, writeFileSync, readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const CACHE = fileURLToPath(new URL('./cache/', import.meta.url));
const RB = 'https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/Assets';
const manifestPath = join(CACHE, 'MANIFEST.json');
const manifest = existsSync(manifestPath) ? JSON.parse(readFileSync(manifestPath, 'utf8')) : {};

async function get(url, out) {
  if (existsSync(out) && statSync(out).size > 0) return false;
  mkdirSync(dirname(out), { recursive: true });
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  writeFileSync(out, Buffer.from(await r.arrayBuffer()));
  return true;
}
const note = (key, source, licence, files) => {
  manifest[key] = { source, licence, files, fetched: new Date().toISOString().slice(0, 10) };
};

// ---------- Microsoft Rocketbox (MIT) ----------
async function avatar(path) {
  const name = path.split('/').pop(),
    tree = JSON.parse(readFileSync(join(CACHE, 'rocketbox', 'tree.json'), 'utf8')).tree;
  const files = tree.filter(
    (e) =>
      e.type === 'blob' &&
      e.path.startsWith(`Assets/Avatars/${path}/`) &&
      !/_facial\.fbx$|\.png$|\.mat$|\.shader$|\.meta$/i.test(e.path),
  );
  for (const f of files)
    await get(
      `${RB}/${f.path.slice(7)}`,
      join(CACHE, 'rocketbox', 'avatars', name, f.path.split('/').slice(-2).join('/')),
    );
  note(
    `rocketbox/${name}`,
    `https://github.com/microsoft/Microsoft-Rocketbox/tree/master/Assets/Avatars/${path}`,
    'MIT',
    files.length,
  );
}
async function clip(folder, name) {
  await get(
    `${RB}/Animations/${folder}/${encodeURIComponent(name)}.max.fbx`,
    join(CACHE, 'rocketbox', 'animations', `${name.replace(/ /g, '_')}.fbx`),
  );
  note(
    `rocketbox-anim/${name}`,
    `https://github.com/microsoft/Microsoft-Rocketbox/tree/master/Assets/Animations/${folder}`,
    'MIT',
    1,
  );
}

// ---------- Poly Haven (CC0) ----------
async function polyhaven(id, res = '1k', kind = 'gltf') {
  const files = await (await fetch(`https://api.polyhaven.com/files/${id}`)).json(),
    out = join(CACHE, 'polyhaven', id);
  if (kind === 'gltf') {
    const g = files.gltf[res].gltf;
    await get(g.url, join(out, g.url.split('/').pop()));
    for (const [rel, f] of Object.entries(g.include ?? {})) await get(f.url, join(out, rel));
  } else {
    for (const map of ['Diffuse', 'nor_gl', 'Rough', 'AO', 'Displacement', 'arm']) {
      const src = map === 'Diffuse' && !files.Diffuse ? files.coll1 : files[map]; // some textures name their colour map coll1
      const f = src?.[res]?.png ?? src?.[res]?.jpg;
      if (f) await get(f.url, join(out, `${map}.${f.url.split('.').pop()}`));
    }
  }
  note(`polyhaven/${id}`, `https://polyhaven.com/a/${id}`, 'CC0', kind);
}

// ---------- ambientCG (CC0) ----------
async function ambientcg(id, res = '2K-JPG') {
  const out = join(CACHE, 'ambientcg', id),
    zip = join(out, `${id}_${res}.zip`);
  if (await get(`https://ambientcg.com/get?file=${id}_${res}.zip`, zip))
    execFileSync(process.platform === 'win32' ? 'C:/Windows/System32/tar.exe' : 'tar', [
      '-xf',
      zip,
      '-C',
      out,
    ]);
  note(`ambientcg/${id}`, `https://ambientcg.com/view?id=${id}`, 'CC0', res);
}

// ---------- Wikimedia Commons (public-domain scans) ----------
async function commons(file, width, out) {
  const api = `https://commons.wikimedia.org/w/api.php?action=query&titles=File:${encodeURIComponent(file)}&prop=imageinfo&iiprop=url&iiurlwidth=${width}&format=json`;
  const page = Object.values(
    (await (await fetch(api, { headers: { 'User-Agent': 'Cinemarium/1.0' } })).json()).query.pages,
  )[0];
  const info = page.imageinfo[0];
  await get(info.thumburl, join(CACHE, 'commons', out));
  note(`commons/${out}`, info.descriptionurl, 'Public domain', 1);
}

// ---------- The Met Open Access (CC0 photographs of public-domain works) ----------
async function met(id, out) {
  const o = await (
    await fetch(`https://collectionapi.metmuseum.org/public/collection/v1/objects/${id}`, {
      headers: { 'User-Agent': 'Cinemarium/1.0' },
    })
  ).json();
  if (!o.isPublicDomain) throw new Error(`The Met ${id} is not open access`);
  await get(o.primaryImage, join(CACHE, 'met', out));
  note(`met/${out}`, o.objectURL, 'CC0', 1);
}

// ---------- Objaverse (Sketchfab models under their authors' licences, mirrored on Hugging Face) ----------
async function objaverse(uid, shard, out, source, licence) {
  await get(
    `https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/${shard}/${uid}.glb`,
    join(CACHE, 'objaverse', out),
  );
  note(`objaverse/${out}`, source, licence, 1);
}

// ---------- Sketchfab (downloaded by hand while signed in; placed under cache/sketchfab/) ----------
function sketchfab(out, source, licence) {
  if (!existsSync(join(CACHE, 'sketchfab', out)))
    return console.warn(
      `missing pipeline/cache/sketchfab/${out}: download it from ${source} (signed in)`,
    );
  note(`sketchfab/${out}`, source, licence, 1);
}

const ROOMS = {
  async severance() {
    mkdirSync(join(CACHE, 'rocketbox'), { recursive: true });
    if (!existsSync(join(CACHE, 'rocketbox', 'tree.json')))
      await get(
        'https://api.github.com/repos/microsoft/Microsoft-Rocketbox/git/trees/master?recursive=1',
        join(CACHE, 'rocketbox', 'tree.json'),
      );
    for (const a of [
      'Professions/Business_Male_01',
      'Professions/Business_Male_05',
      'Adults/Male_Adult_12',
      'Adults/Female_Adult_15',
      'Adults/Male_Adult_03',
    ])
      await avatar(a);
    const S = 'all_animations_max_motextr_static',
      XY = 'all_animations_max_motextr_xy';
    // seated at a desk: one breathing base for the work loop, and idles to break it up
    const seated = [
      'breathe_01',
      'idle_neutral_01',
      'idle_neutral_02',
      'idle_look_around',
      'idle_scratch_head',
      'idle_touch_face',
      'idle_roll_head',
      'idle_yawn',
      'idle_relaxed_01',
      'idle_dust',
      'idle_waiting_01',
      'gestic_thoughtful',
      'gestic_shrug_01',
    ];
    for (const c of seated) await clip(S, `m_sit_table_${c}`);
    for (const c of [
      ...seated.filter((c) => c !== 'idle_dust'),
      'idle_touch_hair',
      'idle_stretch arms',
    ])
      await clip(S, `f_sit_table_${c}`);
    // standing, for the supervisor on his rounds
    for (const c of [
      'm_idle_neutral_01',
      'm_idle_neutral_02',
      'm_idle_breathe_01',
      'm_idle_look_around_01',
      'm_idle_waiting_01',
      'm_gestic_listen_neutral_01',
      'm_gestic_talk_neutral_01',
    ])
      await clip(S, c);
    for (const c of ['m_walk_cool_01', 'm_walk_neutral_02']) await clip(XY, c);
    for (const t of [
      'rough_linen',
      'poly_wool_herringbone',
      'jersey_melange',
      'white_plaster_02',
      'ceiling_interior',
    ])
      await polyhaven(t, '2k', 'tex');
    for (const m of [
      'wall_clock',
      'office_notepads',
      'stationery_supplies',
      'vintage_stapler',
      'binder_notebook',
      'fire_alarm',
    ])
      await polyhaven(m, '1k', 'gltf');
    for (const t of ['Carpet012', 'Carpet013']) await ambientcg(t);
  },
  async 'the-matrix'() {
    // Morpheus (Male_Adult_12, cached for Severance), Neo, Trinity
    for (const a of [
      'Adults/Male_Adult_12',
      'Professions/Business_Male_02',
      'Adults/Female_Adult_04',
    ])
      await avatar(a);
    const S = 'all_animations_max_motextr_static';
    // in the wingback chairs: a breathing base and idles; standing talk, its arms layered over the seated base
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'idle_neutral_02',
      'idle_relaxed_01',
      'gestic_thoughtful',
      'gestic_shrug_01',
      'idle_touch_face',
      'idle_scratch_head',
      'idle_look_around',
      'idle_nervous_01',
      'idle_waiting_01',
      'idle_roll_head',
    ])
      await clip(S, `m_sit_chair_${c}`);
    for (const c of ['neutral_01', 'neutral_02', 'neutral_03', 'relaxed_01', 'relaxed_02', 'cool'])
      await clip(S, `m_gestic_talk_${c}`);
    // Trinity, standing by the window
    for (const c of [
      'f_idle_breathe_01',
      'f_idle_neutral_01',
      'f_idle_neutral_02',
      'f_idle_neutral_03',
      'f_idle_look_around_01',
      'f_idle_move_01',
      'f_idle_waiting_01',
      'f_idle_roll_head_01',
      'f_gestic_listen_self-assured_01',
      'f_gestic_listen_neutral_01',
    ])
      await clip(S, c);
    for (const t of [
      'decrepit_wallpaper',
      'damaged_plaster',
      'leather_red_03',
      'old_wood_floor',
      'floral_jacquard',
      'white_plaster_02',
      'ceiling_interior',
    ])
      await polyhaven(t, '2k', 'tex');
    for (const m of ['mantel_clock_01', 'ornate_mirror_01']) await polyhaven(m, '1k', 'gltf');
  },
  async lost() {
    // Desmond, Jack, Locke, Ben, Kate
    for (const a of [
      'Professions/Sports_Male_03',
      'Adults/Male_Adult_08',
      'Adults/Male_Adult_14',
      'Adults/Male_Adult_02',
      'Adults/Female_Adult_07',
    ])
      await avatar(a);
    const S = 'all_animations_max_motextr_static';
    // Desmond at the keyboard: the seated table set (cached for Severance)
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'idle_look_around',
      'idle_scratch_head',
      'idle_touch_face',
      'idle_roll_head',
      'idle_waiting_01',
      'gestic_thoughtful',
      'idle_touch_hair',
    ])
      await clip(S, `m_sit_table_${c}`);
    // Jack and Locke standing behind him
    for (const c of [
      'm_idle_breathe_01',
      'm_idle_breathe_02',
      'm_idle_breathe_03',
      'm_idle_neutral_01',
      'm_idle_neutral_02',
      'm_idle_neutral_03',
      'm_idle_look_around_01',
      'm_idle_waiting_01',
      'm_gestic_listen_neutral_01',
      'm_gestic_talk_neutral_01',
      'm_idle_stretch_arms_01',
    ])
      await clip(S, c);
    // Ben and Kate in the booth: seated bases, coffee, talk
    for (const c of [
      'm_drink_drinking',
      'm_drink_idle',
      'm_gestic_talk_relaxed_01',
      'm_gestic_talk_relaxed_02',
    ])
      await clip(S, c);
    for (const c of [
      'f_drink_drinking',
      'f_drink_idle',
      'f_gestic_talk_neutral_01',
      'f_gestic_talk_relaxed_01',
      'f_gestic_talk_relaxed_02',
    ])
      await clip(S, c);
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'idle_touch_face',
      'idle_touch_hair',
      'idle_look_around',
      'gestic_thoughtful',
    ])
      await clip(S, `f_sit_table_${c}`);
    for (const t of [
      'worn_tile_floor',
      'brushed_concrete',
      'concrete_wall_008',
      'leather_red_02',
      'wood_table_worn',
      'smooth_concrete_floor',
    ])
      await polyhaven(t, '2k', 'tex');
    await polyhaven('desk_lamp_arm_01', '1k', 'gltf');
  },
  async seinfeld() {
    // Jerry (Male_Adult_08, cached for LOST), George, Kramer, Elaine
    for (const a of [
      'Adults/Male_Adult_08',
      'Adults/Male_Adult_13',
      'Adults/Male_Adult_06',
      'Professions/Business_Female_03',
    ])
      await avatar(a);
    const S = 'all_animations_max_motextr_static';
    // Jerry mid-room, George behind the counter, Kramer in the doorway: standing idles, talk and listen
    for (const c of [
      'm_idle_breathe_01',
      'm_idle_breathe_02',
      'm_idle_neutral_01',
      'm_idle_neutral_02',
      'm_idle_look_around_01',
      'm_gestic_listen_neutral_01',
      'm_gestic_talk_neutral_01',
      'm_gestic_talk_neutral_02',
      'm_gestic_talk_relaxed_01',
      'm_gestic_shrug_01',
      'm_gestic_shrug_02',
      'm_gestic_talk_nervous_01',
      'm_gestic_talk_excited_01',
      'm_gestic_listen_excited_01',
      'm_idle_shake_arms_01',
      'm_gestic_laugh_loud',
      'm_gestic_laugh_low',
      'm_idle_nervous_01',
      'm_gestic_listen_accept_01',
      'm_gestic_listen_deny_01',
      'm_idle_neutral_04',
    ])
      await clip(S, c);
    // Elaine perched on the couch's arm: the seated-chair set, and standing talk to layer over it
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'gestic_shrug_01',
      'idle_touch_hair',
      'gestic_thoughtful',
      'idle_look_around',
      'idle_waiting_01',
    ])
      await clip(S, `f_sit_chair_${c}`);
    for (const c of [
      'f_gestic_talk_excited_01',
      'f_gestic_talk_neutral_01',
      'f_gestic_listen_neutral_01',
      'f_gestic_laugh_low',
      'f_gestic_talk_self-assured_01',
    ])
      await clip(S, c);
    for (const t of [
      'laminate_floor_02',
      'cotton_jersey',
      'painted_plaster_wall',
      'white_plaster_02',
    ])
      await polyhaven(t, '2k', 'tex');
    for (const m of [
      'bananas',
      'food_apple_01',
      'food_pears_asian_01',
      'wooden_cutting_board',
      'potted_plant_02',
      'desk_lamp_arm_01',
      'mantel_clock_01',
    ])
      await polyhaven(m, '1k', 'gltf');
  },
  async 'the-sopranos'() {
    // Tony (Male_Adult_14, cached for LOST), Melfi
    for (const a of ['Adults/Male_Adult_14', 'Professions/Business_Female_02']) await avatar(a);
    const S = 'all_animations_max_motextr_static',
      XY = 'all_animations_max_motextr_xy',
      XYZ = 'all_animations_max_motextr_xyz';
    // in the two armchairs: breathing bases, idles, talk to layer over them
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'idle_relaxed_01',
      'gestic_thoughtful',
      'gestic_shrug_01',
      'idle_touch_face',
      'idle_scratch_head',
      'idle_look_around',
      'idle_nervous_01',
      'idle_waiting_01',
    ])
      await clip(S, `m_sit_chair_${c}`);
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'idle_neutral_02',
      'gestic_thoughtful',
      'idle_touch_hair',
      'idle_touch_face',
      'idle_look_around',
      'idle_relaxed_01',
    ])
      await clip(S, `f_sit_chair_${c}`);
    for (const c of [
      'm_gestic_talk_relaxed_01',
      'm_gestic_talk_neutral_01',
      'm_gestic_talk_nervous_01',
      'm_gestic_talk_excited_01',
      'm_idle_angry_01',
      'm_idle_angry_02',
      'm_idle_breathe_01',
      'm_idle_look_around_01',
      'f_gestic_talk_neutral_01',
      'f_gestic_listen_neutral_01',
    ])
      await clip(S, c);
    // the walk-out: up from the chair, the outburst, out of the door and back, down into the chair again
    for (const c of [
      'm_sit_stand_up_chair_01',
      'm_sit_down_chair_01',
      'm_gestic_talk_angry_01',
      'm_gestic_talk_angry_02',
    ])
      await clip(XYZ, c);
    for (const c of ['m_walk_fast_01', 'm_walk_neutral_02', 'm_walk_slow_01']) await clip(XY, c);
    for (const t of [
      'sapele_veneer',
      'rosewood_veneer1',
      'velour_velvet',
      'brown_leather',
      'waffle_pique_cotton',
      'poly_wool_herringbone',
      'rough_linen',
      'white_plaster_02',
    ])
      await polyhaven(t, '2k', 'tex');
    for (const m of [
      'hanging_picture_frame_01',
      'desk_lamp_arm_01',
      'office_notepads',
      'binder_notebook',
    ])
      await polyhaven(m, '1k', 'gltf');
    for (const t of ['Carpet012', 'Carpet013']) await ambientcg(t);
  },
  async 'breaking-bad'() {
    // Walt, Jesse, Saul, Huell (Male_Adult_12, cached for The Matrix)
    for (const a of [
      'Professions/Business_Male_04',
      'Adults/Male_Adult_20',
      'Professions/Business_Male_03',
      'Adults/Male_Adult_12',
    ])
      await avatar(a);
    const S = 'all_animations_max_motextr_static',
      XY = 'all_animations_max_motextr_xy',
      XYZ = 'all_animations_max_motextr_xyz';
    // in the client chairs and behind the desk: breathing bases, idles, talk to layer over them
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'idle_neutral_02',
      'idle_relaxed_01',
      'gestic_thoughtful',
      'gestic_shrug_01',
      'idle_touch_face',
      'idle_scratch_head',
      'idle_look_around',
      'idle_nervous_01',
      'idle_waiting_01',
      'idle_roll_head',
    ])
      await clip(S, `m_sit_chair_${c}`);
    for (const c of [
      'm_gestic_talk_relaxed_01',
      'm_gestic_talk_neutral_01',
      'm_gestic_talk_nervous_01',
      'm_gestic_talk_excited_01',
      'm_gestic_talk_cool',
      'm_gestic_listen_neutral_01',
      'm_idle_angry_01',
      'm_idle_angry_02',
      'm_idle_breathe_01',
      'm_idle_breathe_02',
      'm_idle_neutral_01',
      'm_idle_neutral_02',
      'm_idle_look_around_01',
      'm_idle_waiting_01',
      'm_idle_nervous_01',
    ])
      await clip(S, c);
    // up from a chair and down again (Walt, Saul, Jesse), the outburst, the walks (Jesse in and out of the office)
    for (const c of [
      'm_sit_stand_up_chair_01',
      'm_sit_down_chair_01',
      'm_gestic_talk_angry_01',
      'm_gestic_talk_angry_02',
    ])
      await clip(XYZ, c);
    for (const c of ['m_walk_cool_01', 'm_walk_neutral_01', 'm_walk_neutral_02', 'm_walk_slow_01'])
      await clip(XY, c);
    for (const t of [
      'sapele_veneer',
      'rosewood_veneer1',
      'brown_leather',
      'leather_red_02',
      'leather_red_03',
      'floral_jacquard',
      'velour_velvet',
      'painted_plaster_wall',
      'white_plaster_02',
      'large_floor_tiles_02',
      'rough_linen',
      'cotton_jersey',
    ])
      await polyhaven(t, '2k', 'tex');
    for (const m of [
      'potted_plant_02',
      'desk_lamp_arm_01',
      'office_notepads',
      'binder_notebook',
      'stationery_supplies',
    ])
      await polyhaven(m, '1k', 'gltf');
    for (const t of ['Carpet012', 'Carpet013']) await ambientcg(t);
    // the wallpaper behind the desk: the Constitution's first page (National Archives scan)
    await commons('Constitution_of_the_United_States,_page_1.jpg', 2400, 'constitution_page1.jpg');
  },
  async 'the-godfather'() {
    // Vito (Male_Adult_03, cached for Severance), Hagen (Male_Adult_13) and Sonny (Male_Adult_06), cached for Seinfeld; Bonasera
    for (const a of [
      'Adults/Male_Adult_03',
      'Adults/Male_Adult_13',
      'Adults/Male_Adult_06',
      'Professions/Business_Male_07',
    ])
      await avatar(a);
    const S = 'all_animations_max_motextr_static',
      XY = 'all_animations_max_motextr_xy',
      XYZ = 'all_animations_max_motextr_xyz';
    // Vito behind the desk and Hagen in his armchair: breathing bases and idles
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'idle_relaxed_01',
      'gestic_thoughtful',
      'idle_touch_face',
      'idle_look_around',
      'idle_scratch_head',
      'idle_waiting_01',
    ])
      await clip(S, `m_sit_chair_${c}`);
    // Bonasera's plea and the listeners; Sonny's wine at the window; Hagen's papers
    for (const c of [
      'm_gestic_talk_sad_01',
      'm_gestic_listen_sad_01',
      'm_gestic_talk_nervous_01',
      'm_gestic_talk_neutral_01',
      'm_gestic_talk_relaxed_01',
      'm_gestic_listen_neutral_01',
      'm_gestic_listen_accept_01',
      'm_gestic_thoughtful_01',
      'm_idle_breathe_01',
      'm_idle_breathe_02',
      'm_idle_neutral_01',
      'm_idle_neutral_02',
      'm_idle_look_around_01',
      'm_idle_waiting_01',
      'm_idle_nervous_01',
      'm_idle_scratch_head_01',
      'm_drink_drinking',
      'm_drink_idle',
      'm_documents_check',
      'm_documents_idle',
      'm_documents_note',
      'm_try_door_inwards',
    ])
      await clip(S, c);
    // up out of the chairs and down again, Vito's walk to the window and round the desk, Bonasera out to the hall and back
    for (const c of [
      'm_sit_stand_up_chair_01',
      'm_sit_down_chair_01',
      'm_gestic_talk_self_assured_01',
      'm_turn_left_180',
      'm_turn_right_180',
    ])
      await clip(XYZ, c);
    for (const c of ['m_walk_slow_01', 'm_walk_neutral_02', 'm_walk_stroll_01']) await clip(XY, c);
    for (const t of [
      'wooden_floor_02',
      'leather_white',
      'lacquered_cherry_wood',
      'rosewood_veneer1',
      'sapele_veneer',
      'brown_leather',
      'floral_jacquard',
      'velour_velvet',
      'rough_linen',
      'white_plaster_02',
    ])
      await polyhaven(t, '2k', 'tex');
    for (const m of [
      'fancy_picture_frame_01',
      'vintage_cabinet_01',
      'standing_picture_frame_01',
      'standing_picture_frame_02',
      'antique_ceramic_vase_01',
      'ClassicConsole_01',
      'pachira_aquatica_01',
      'horse_statue_01',
      'mantel_clock_01',
      'potted_plant_02',
      'ornate_mirror_01',
    ])
      await polyhaven(m, '1k', 'gltf');
    // the rug: a 17th-century Persian vase carpet (The Met, open access)
    await met(447526, 'vase_carpet.jpg');
    // the Don's cat: a photogrammetry scan of a grey tabby lying on its back
    await objaverse(
      '69db9de4d5c446a895cec3c2a048f7a8',
      '000-014',
      'cat_mustafasahinfb.glb',
      'https://sketchfab.com/3d-models/cat-69db9de4d5c446a895cec3c2a048f7a8 (by mustafasahinfb)',
      'CC BY 4.0',
    );
  },
  async 'game-of-thrones'() {
    // Robert, Ned, Jaime, Joffrey, Littlefinger; Varys (Business_Male_04), Tyrion's body (Male_Adult_06), the Hound's (Male_Adult_12)
    // and Cersei's (Female_Adult_15) are cached for earlier rooms
    for (const a of [
      'Adults/Male_Adult_05',
      'Professions/Medical_Male_01',
      'Adults/Male_Adult_16',
      'Adults/Male_Adult_11',
      'Adults/Male_Adult_07',
      'Professions/Business_Male_04',
      'Adults/Male_Adult_06',
      'Adults/Male_Adult_12',
      'Adults/Female_Adult_15',
    ])
      await avatar(a);
    const S = 'all_animations_max_motextr_static',
      XY = 'all_animations_max_motextr_xy',
      XYZ = 'all_animations_max_motextr_xyz';
    // the king on his throne: seated bases and idles; the court standing round it; the talk and the laughter
    for (const c of [
      'breathe_01',
      'idle_neutral_01',
      'idle_neutral_02',
      'idle_relaxed_01',
      'gestic_thoughtful',
      'gestic_shrug_01',
      'idle_look_around',
      'idle_waiting_01',
    ])
      await clip(S, `m_sit_chair_${c}`);
    for (const c of [
      'm_gestic_talk_neutral_01',
      'm_gestic_talk_neutral_02',
      'm_gestic_talk_relaxed_01',
      'm_gestic_talk_self_assured_01',
      'm_gestic_talk_cool',
      'm_gestic_listen_neutral_01',
      'm_gestic_listen_neutral_02',
      'm_gestic_listen_neutral_03',
      'm_gestic_listen_accept_01',
      'm_gestic_laugh_loud',
      'm_gestic_laugh_low',
      'm_gestic_laugh_extreme',
      'm_gestic_thoughtful_01',
      'm_idle_breathe_01',
      'm_idle_breathe_02',
      'm_idle_breathe_03',
      'm_idle_neutral_01',
      'm_idle_neutral_02',
      'm_idle_neutral_03',
      'm_idle_neutral_04',
      'm_idle_neutral_05',
      'm_idle_look_around_01',
      'm_idle_look_around_02',
      'm_idle_waiting_01',
      'm_idle_waiting_02',
      'm_idle_roll_head_01',
      'm_idle_touch_face_01',
      'm_drink_drinking',
      'm_drink_idle',
      'm_moderate_01',
      'm_gestic_presentation_left_01',
      'm_crouch_idle',
      'm_crouch_gestic',
      'f_idle_neutral_01',
      'f_idle_neutral_03',
      'f_idle_breathe_01',
      'f_idle_breathe_02',
      'f_idle_look_around_02',
      'f_drink_idle',
      'f_drink_drinking',
      'f_gestic_listen_self-assured_01',
      'f_gestic_talk_self-assured_01',
    ])
      await clip(S, c);
    // Ned's kneel, the walks in and out of the doors, the turns; up from the throne and the step and down again
    for (const c of [
      'm_crouch_in',
      'm_crouch_out',
      'm_walk_slow_01',
      'm_walk_neutral_01',
      'm_walk_neutral_02',
      'm_walk_neutral_03',
      'm_walk_cool_01',
      'm_walk_stroll_01',
      'm_walk_stroll_02',
      'f_walk_slow_01',
      'f_walk_neutral_01',
      'f_walk_self-assured',
    ])
      await clip(XY, c);
    for (const c of [
      'm_sit_stand_up_chair_01',
      'm_sit_down_chair_01',
      'm_gestic_talk_self_assured_02',
      'm_turn_left_90',
      'm_turn_right_90',
      'm_turn_left_120',
      'm_turn_left_180',
      'm_turn_right_180',
      'f_turn_left_180',
      'f_turn_right_180',
    ])
      await clip(XYZ, c);
    // the walls (warm ashlar), the arches and plinths (sandstone), the dais (rough dark stone), the floor (marble)
    for (const t of [
      'stone_block_wall',
      'sandstone_blocks_08',
      'slate_floor',
      'medieval_blocks_03',
      'marble_01',
      'painted_plaster_wall',
      'velour_velvet',
      'rough_linen',
    ])
      await polyhaven(t, '2k', 'tex');
    // the court's cloth: the queen's satin, Varys's silk, brocade, leather, wool
    for (const t of [
      'crepe_satin',
      'quatrefoil_jacquard_fabric',
      'floral_jacquard',
      'brown_leather',
      'leather_red_02',
      'poly_wool_herringbone',
    ])
      await polyhaven(t, '2k', 'tex');
    // the Iron Throne; Tyrion's and Cersei's heads (fan sculpts, CC BY), the Hound's (signed-in download)
    await objaverse(
      '19840e7ca3b840218e51a58ed701a27a',
      '000-128',
      'iron_throne_the_mangle.glb',
      'https://sketchfab.com/3d-models/iron-throne-19840e7ca3b840218e51a58ed701a27a (by The Mangle)',
      'CC BY 4.0',
    );
    await objaverse(
      'bc675241a3094b34b213bcf3ee1e08ed',
      '000-149',
      'tyrion_head_kling.glb',
      'https://sketchfab.com/3d-models/tyrion-lannister-fanart-lowpoly-game-of-thrones-bc675241a3094b34b213bcf3ee1e08ed (by kling)',
      'CC BY 4.0',
    );
    await objaverse(
      '874b0953c9ac453ba75d77ad202f90de',
      '000-090',
      'cersei_head_imthirutj.glb',
      'https://sketchfab.com/3d-models/cersei-lannister-game-of-thrones-874b0953c9ac453ba75d77ad202f90de (by imthirutj)',
      'CC BY 4.0',
    );
    sketchfab(
      'the_hound_madcatd.glb',
      'https://sketchfab.com/3d-models/the-hound-4afb31e3e247445b88fd0955d720b34d (by MadCatD)',
      'CC BY 4.0',
    );
  },
  async succession() {
    // Logan (Male_Adult_03), Greg (Male_Adult_02), Tom (Male_Adult_06), Roman (Male_Adult_08), Karl (Male_Adult_13),
    // Kendall (Business_Male_06), Frank (Business_Male_07), the waiter (Business_Male_01), Gerri (Business_Female_02)
    for (const a of [
      'Adults/Male_Adult_03',
      'Adults/Male_Adult_02',
      'Adults/Male_Adult_06',
      'Adults/Male_Adult_08',
      'Adults/Male_Adult_13',
      'Professions/Business_Male_06',
      'Professions/Business_Male_07',
      'Professions/Business_Male_01',
      'Professions/Business_Female_02',
    ])
      await avatar(a);
    const S = 'all_animations_max_motextr_static',
      XY = 'all_animations_max_motextr_xy',
      XYZ = 'all_animations_max_motextr_xyz';
    // the diners: seated at the table, their idles; Gerri's own
    for (const c of [
      'breathe_01',
      'idle_look_around',
      'idle_neutral_01',
      'idle_neutral_02',
      'gestic_thoughtful',
      'idle_touch_face',
      'idle_nervous_01',
      'gestic_shrug_01',
      'idle_scratch_head',
      'idle_relaxed_01',
    ])
      await clip(S, `m_sit_table_${c}`);
    for (const c of [
      'breathe_01',
      'idle_look_around',
      'idle_neutral_01',
      'gestic_thoughtful',
      'idle_touch_hair',
      'idle_touch_face',
    ])
      await clip(S, `f_sit_table_${c}`);
    for (const c of ['breathe_01', 'idle_neutral_01']) await clip(S, `m_sit_chair_${c}`);
    // talk, laughter, the phone, the wine; the boars on their knees; the waiter at the wall
    for (const c of [
      'm_gestic_talk_neutral_01',
      'm_gestic_talk_neutral_02',
      'm_gestic_talk_relaxed_01',
      'm_gestic_talk_cool',
      'm_gestic_talk_excited_01',
      'm_gestic_listen_neutral_01',
      'm_gestic_listen_neutral_02',
      'm_gestic_listen_nervous_01',
      'm_gestic_laugh_loud',
      'm_gestic_laugh_low',
      'm_gestic_laugh_extreme',
      'm_gestic_thoughtful_01',
      'm_gestic_shrug_01',
      'm_gestic_presentation_left_01',
      'm_cell_phone_textmessage',
      'm_take_picture',
      'm_crouch_idle',
      'm_crouch_gestic',
      'm_idle_breathe_01',
      'm_idle_breathe_02',
      'm_idle_breathe_03',
      'm_idle_neutral_01',
      'm_idle_neutral_02',
      'm_idle_look_around_01',
      'm_idle_waiting_01',
      'm_idle_nervous_01',
      'm_drink_drinking',
      'm_drink_idle',
      'm_trolley_idle',
    ])
      await clip(S, c);
    // Logan up from his chair, round the table with the sausages and back; the boars down onto the boards; the waiter's round
    for (const c of [
      'm_crouch_in',
      'm_crouch_out',
      'm_walk_slow_01',
      'm_walk_slow_02',
      'm_walk_neutral_01',
      'm_walk_neutral_02',
      'm_walk_stroll_01',
    ])
      await clip(XY, c);
    for (const c of [
      'm_sit_stand_up_table_left',
      'm_sit_stand_up_table_right',
      'm_sit_down_table_left',
      'm_sit_down_table_right',
      'm_sit_stand_up_chair_01',
      'm_sit_down_chair_01',
      'm_gestic_talk_angry_01',
      'm_gestic_talk_self_assured_01',
      'm_gestic_talk_self_assured_02',
      'm_turn_left_180',
      'm_turn_right_180',
      'm_turn_left_90',
      'm_turn_right_90',
    ])
      await clip(XYZ, c);
    // the ballroom: oak strip floor, cream boiserie, the walnut table and doors, cognac leather, the fireplace's marble and brick,
    // champagne silk drapes, the brocade runner, the rug's pile
    for (const t of [
      'oak_veneer_01',
      'dark_wood',
      'american_walnut_veneer',
      'brown_leather',
      'marble_01',
      'red_brick_03',
      'white_plaster_02',
      'crepe_satin',
      'velour_velvet',
      'rough_linen',
      'floral_jacquard',
    ])
      await polyhaven(t, '2k', 'tex');
    // the people's cloth: Logan's tweed (a glen check), Greg's cords, the knits, Roman's shirt, Kendall's leather, Karl's wool
    for (const t of [
      'poly_wool_herringbone',
      'ribbed_corduroy',
      'knitted_fleece',
      'cotton_jersey',
      'leather_red_02',
      'wool_boucle',
    ])
      await polyhaven(t, '2k', 'tex');
    for (const m of ['wine_bottles_01', 'ClassicConsole_01']) await polyhaven(m, '1k', 'gltf');
    // over the mantel: Courbet's Fighting Stags in a Forest (Statens Museum for Kunst, public domain)
    await commons(
      'Gustave Courbet - Fighting Stags in a Forest - KMS1957 - Statens Museum for Kunst.jpg',
      1600,
      'courbet_fighting_stags.jpg',
    );
    // the trophies: a stag's skull with its antlers, a scanned roe frontlet on its plaque; the suits of armour; the candelabra
    await objaverse(
      '29bccce82a184e93bea39933d33b4760',
      '000-152',
      'deer_skull_risd.glb',
      'https://sketchfab.com/3d-models/white-tailed-deer-skull-with-antlers-29bccce82a184e93bea39933d33b4760 (by RISDNaturelab)',
      'CC BY 4.0',
    );
    await objaverse(
      '4996e5cb1c624bd88b43deba79f713be',
      '000-107',
      'mounted_antlers_turansky.glb',
      'https://sketchfab.com/3d-models/3d-scan-of-a-set-of-mounted-deer-antlers-4996e5cb1c624bd88b43deba79f713be (by c.turansky)',
      'CC BY 4.0',
    );
    await objaverse(
      '7e8485a272784e6cb3b5bda68ff319fa',
      '000-056',
      'knight_armour_soidev.glb',
      'https://sketchfab.com/3d-models/lowpoly-pbr-knight-armour-7e8485a272784e6cb3b5bda68ff319fa (by soidev)',
      'CC BY 4.0',
    );
    await objaverse(
      'f00558f1fba44a9698a2df0d9feb0d59',
      '000-150',
      'candelabra_andreivnk.glb',
      'https://sketchfab.com/3d-models/candelabra-f00558f1fba44a9698a2df0d9feb0d59 (by AndreiVNK)',
      'CC BY 4.0',
    );
  },
};

ROOMS['the-big-lebowski'] = async () => {
  // the Dude (a body for the sculpted head), Walter, Donny, the Stranger, Jesus, Liam, Smokey
  for (const a of [
    'Adults/Male_Adult_06',
    'Adults/Male_Adult_05',
    'Adults/Male_Adult_02',
    'Adults/Male_Adult_03',
    'Adults/Male_Adult_07',
    'Adults/Male_Adult_13',
    'Professions/Business_Male_07',
  ])
    await avatar(a);
  const S = 'all_animations_max_motextr_static',
    XY = 'all_animations_max_motextr_xy',
    XYZ = 'all_animations_max_motextr_xyz';
  // on the bar stools: a seated base and its idles; talk and drink layered over it
  for (const c of [
    'breathe_01',
    'idle_neutral_01',
    'idle_neutral_02',
    'idle_relaxed_01',
    'idle_look_around',
    'gestic_thoughtful',
    'gestic_shrug_01',
    'idle_touch_face',
    'idle_scratch_head',
  ])
    await clip(S, `m_sit_chair_${c}`);
  for (const c of [
    'm_gestic_talk_neutral_01',
    'm_gestic_talk_relaxed_01',
    'm_gestic_talk_relaxed_02',
    'm_gestic_talk_cool',
    'm_gestic_talk_excited_01',
    'm_gestic_listen_neutral_01',
    'm_gestic_laugh_low',
    'm_gestic_laugh_loud',
    'm_gestic_shrug_01',
    'm_drink_drinking',
    'm_drink_idle',
    'm_idle_breathe_01',
    'm_idle_breathe_02',
    'm_idle_neutral_01',
    'm_idle_look_around_01',
    'm_idle_waiting_01',
    'm_cheer_01',
    'm_cheer_03',
    'm_claphands_01',
    'm_documents_note',
    'm_documents_check',
  ])
    await clip(S, c);
  // up to the lane and back; the walk-up; Jesus's swagger and his hips
  for (const c of [
    'm_walk_neutral_01',
    'm_walk_neutral_02',
    'm_walk_slow_01',
    'm_walk_cool_01',
    'm_walk_start',
    'm_walk_stop',
    'm_crouch_in',
    'm_crouch_out',
    'm_cheer_02',
  ])
    await clip(XY, c);
  for (const c of [
    'm_sit_stand_up_chair_01',
    'm_sit_down_chair_01',
    'm_turn_left_90',
    'm_turn_right_90',
    'm_turn_left_180',
    'm_turn_right_180',
    'm_dancing_sexy',
    'm_gestic_talk_angry_02',
  ])
    await clip(XYZ, c);
  await clip(S, 'm_dancing_cool');
  // the alley: maple lanes, cream and blue tile, the bar's wood, the stools' vinyl, plaster; the people's cloth
  for (const t of [
    'oak_veneer_01',
    'american_walnut_veneer',
    'white_plaster_02',
    'leather_red_02',
    'cotton_jersey',
    'knitted_fleece',
    'poly_wool_herringbone',
    'rough_linen',
    'wool_boucle',
  ])
    await polyhaven(t, '2k', 'tex');
  // the Dude's head: a sculpt of Jeff Bridges (downloaded signed in, glTF archive unzipped into cache/sketchfab/bridges/)
  sketchfab(
    'bridges/scene.gltf',
    'https://sketchfab.com/3d-models/jeff-bridges-751203ca076f4709912c201a8b20391e (by Roberto Domínguez, vmmaniac)',
    'CC BY 4.0',
  );
};

ROOMS.interstellar = async () => {
  // Murph (Female_Child_01), Cooper twice (Male_Adult_08: in the room, and in the tesseract)
  for (const a of ['Children/Female_Child_01', 'Adults/Male_Adult_08']) await avatar(a);
  const S = 'all_animations_max_motextr_static',
    XY = 'all_animations_max_motextr_xy',
    XYZ = 'all_animations_max_motextr_xyz';
  // Murph on the bed's side, combing; up, to the shelf with her notebook; down by the books; back to the bed
  for (const c of [
    'breathe_01',
    'idle_neutral_01',
    'idle_touch_hair',
    'idle_look_around',
    'gestic_thoughtful',
    'idle_touch_face',
  ])
    await clip(S, `f_sit_chair_${c}`);
  for (const c of [
    'f_idle_neutral_01',
    'f_idle_breathe_01',
    'f_idle_look_around_01',
    'f_documents_note',
    'f_crouch_idle',
    'f_crouch_gestic',
    'f_crouch_in',
    'f_crouch_out',
    'f_gestic_listen_sad_01',
    'f_gestic_talk_sad_01',
    'f_idle_touch_hair_01',
  ])
    await clip(S, c);
  for (const c of ['f_walk_slow_01', 'f_walk_neutral_01']) await clip(XY, c);
  for (const c of [
    'f_sit_stand_up_chair_01',
    'f_sit_down_chair_01',
    'f_turn_left_180',
    'f_turn_right_180',
  ])
    await clip(XYZ, c);
  // Cooper: the door, a look round, down by the books, a word with her on the bed, out; in the tesseract, at the shelf's back
  for (const c of [
    'm_try_door_inwards',
    'm_idle_neutral_01',
    'm_idle_breathe_01',
    'm_idle_look_around_01',
    'm_crouch_idle',
    'm_crouch_gestic',
    'm_gestic_talk_sad_01',
    'm_gestic_listen_sad_01',
    'm_gestic_talk_neutral_01',
    'm_idle_angry_01',
    'm_idle_angry_02',
    'm_sit_chair_breathe_01',
    'm_sit_chair_idle_neutral_01',
  ])
    await clip(S, c);
  for (const c of ['m_walk_slow_01', 'm_walk_neutral_01', 'm_crouch_in', 'm_crouch_out'])
    await clip(XY, c);
  for (const c of [
    'm_sit_down_chair_01',
    'm_sit_stand_up_chair_01',
    'm_turn_left_180',
    'm_turn_right_180',
    'm_turn_left_90',
    'm_turn_right_90',
    'm_gestic_talk_angry_01',
  ])
    await clip(XYZ, c);
  // the farmhouse bedroom: worn pine boards, painted plaster, stained wood; the people's cloth
  for (const t of [
    'wood_floor_worn',
    'plastered_wall_04',
    'dark_wood',
    'old_wood_floor',
    'rough_linen',
    'waffle_pique_cotton',
    'knitted_fleece',
    'denim_fabric',
    'cotton_jersey',
    'ribbed_corduroy',
    'crepe_satin',
  ])
    await polyhaven(t, '2k', 'tex');
  for (const m of ['Rockingchair_01', 'alarm_clock_01', 'painted_wooden_nightstand'])
    await polyhaven(m, '1k', 'gltf');
  // the lunar lander model on the shelf
  await objaverse(
    'c495d75f2a89496a89d92e92e42a4694',
    '000-048',
    'apollo_lunar_module_onebillionth.glb',
    'https://sketchfab.com/3d-models/apollo-lunar-module-c495d75f2a89496a89d92e92e42a4694 (by onebillionth)',
    'CC BY 4.0',
  );
};

ROOMS['pulp-fiction'] = async () => {
  // Jules and Vincent (suited bodies under sculpted heads), Brett, Roger, Marvin, the man in the bathroom
  for (const a of [
    'Professions/Business_Male_01',
    'Adults/Male_Adult_04',
    'Professions/Business_Male_06',
    'Adults/Male_Adult_16',
    'Adults/Male_Adult_12',
    'Adults/Male_Adult_07',
  ])
    await avatar(a);
  const S = 'all_animations_max_motextr_static',
    XY = 'all_animations_max_motextr_xy',
    XYZ = 'all_animations_max_motextr_xyz';
  // Brett at the table; the two at the counter; Marvin against the wall
  for (const c of [
    'breathe_01',
    'idle_neutral_01',
    'idle_nervous_01',
    'idle_look_around',
    'idle_touch_face',
  ])
    await clip(S, `m_sit_chair_${c}`);
  for (const c of [
    'm_gestic_talk_neutral_01',
    'm_gestic_talk_neutral_02',
    'm_gestic_talk_cool',
    'm_gestic_talk_nervous_01',
    'm_gestic_listen_nervous_01',
    'm_gestic_listen_neutral_01',
    'm_idle_neutral_01',
    'm_idle_neutral_02',
    'm_idle_breathe_01',
    'm_idle_nervous_01',
    'm_idle_look_around_01',
    'm_idle_waiting_01',
    'm_idle_angry_01',
    'm_drink_drinking',
    'm_drink_idle',
    'm_try_door_inwards',
    'm_crouch_idle',
    'm_documents_check',
  ])
    await clip(S, c);
  // in from the lift and the door, out again; the dash from the bathroom and back
  for (const c of [
    'm_walk_neutral_01',
    'm_walk_slow_01',
    'm_walk_cool_01',
    'm_walk_start',
    'm_walk_stop',
    'm_crouch_in',
    'm_crouch_out',
    'm_run_fast_01',
    'm_run_neutral',
    'm_run_stop',
    'm_walk_to_run',
  ])
    await clip(XY, c);
  for (const c of [
    'm_sit_stand_up_chair_01',
    'm_sit_down_chair_01',
    'm_turn_left_90',
    'm_turn_right_90',
    'm_turn_left_180',
    'm_turn_right_180',
    'm_gestic_talk_angry_01',
    'm_gestic_talk_angry_02',
  ])
    await clip(XYZ, c);
  // the apartment: worn carpet, painted plaster, kitchen linoleum, bathroom tile, the dinette's wood; the people's cloth
  for (const t of [
    'dirty_carpet',
    'painted_plaster_wall',
    'old_linoleum_flooring_01',
    'worn_tile_floor',
    'oak_veneer_01',
    'quatrefoil_jacquard_fabric',
    'leather_white',
    'denim_fabric_04',
    'cotton_jersey',
    'jersey_melange',
    'rough_linen',
    'knitted_fleece',
  ])
    await polyhaven(t, '2k', 'tex');
  // Vincent's head: a sculpt of John Travolta in the part (downloaded signed in, glTF archive unzipped into cache/sketchfab/vincent/)
  sketchfab(
    'vincent/scene.gltf',
    'https://sketchfab.com/3d-models/vincent-vega-pulp-fiction-d95ef568294f407cb814186a087c0ef0 (by Roberto Domínguez, vmmaniac)',
    'CC BY 4.0',
  );
};

ROOMS['the-green-mile'] = async () => {
  // Paul, Brutal, Dean, Harry, Percy (suited bodies under their uniforms), Coffey, Delacroix, Bitterbuck
  for (const a of [
    'Professions/Business_Male_01',
    'Professions/Business_Male_06',
    'Professions/Business_Male_02',
    'Professions/Business_Male_07',
    'Professions/Business_Male_03',
    'Adults/Male_Adult_12',
    'Adults/Male_Adult_14',
    'Adults/Male_Adult_07',
  ])
    await avatar(a);
  const S = 'all_animations_max_motextr_static',
    XY = 'all_animations_max_motextr_xy',
    XYZ = 'all_animations_max_motextr_xyz';
  for (const c of [
    'm_idle_breathe_01',
    'm_idle_breathe_02',
    'm_idle_neutral_01',
    'm_idle_neutral_02',
    'm_idle_nervous_01',
    'm_idle_waiting_01',
    'm_idle_look_around_01',
    'm_gestic_talk_neutral_01',
    'm_gestic_talk_neutral_02',
    'm_gestic_talk_cool',
    'm_gestic_talk_angry_01',
    'm_gestic_listen_neutral_01',
    'm_gestic_listen_deny_01',
    'm_gestic_laugh_low',
    'm_gestic_laugh_loud',
    'm_listen_door',
    'm_crouch_idle',
    'm_sit_chair_breathe_01',
    'm_sit_chair_idle_nervous_01',
    'm_sit_chair_idle_look_around',
    'm_sit_table_breathe_01',
    'm_sit_table_idle_neutral_01',
  ])
    await clip(S, c);
  for (const c of [
    'm_walk_slow_01',
    'm_walk_slow_02',
    'm_walk_neutral_01',
    'm_walk_cool_01',
    'm_walk_bruised',
    'm_crouch_in',
    'm_crouch_out',
  ])
    await clip(XY, c);
  for (const c of [
    'm_sit_down_chair_01',
    'm_sit_stand_up_chair_01',
    'm_turn_left_180',
    'm_turn_right_180',
    'm_turn_left_90',
    'm_turn_right_90',
  ])
    await clip(XYZ, c);
  // the block: painted brick, the Mile's linoleum, the cells' concrete, painted iron, the desk's wood; the people's cloth
  for (const t of [
    'painted_brick',
    'old_linoleum_flooring_01',
    'concrete_floor_worn_001',
    'green_metal_rust',
    'dark_wood',
    'caban',
    'denim_fabric',
    'denim_fabric_04',
    'cotton_jersey',
    'rough_linen',
  ])
    await polyhaven(t, '2k', 'tex');
  // Mr. Jingles
  await objaverse(
    'b2737ba987794081bfb9cebc6aa6b55e',
    '000-129',
    'house_mouse_sekinger.glb',
    'https://sketchfab.com/3d-models/house-mouse-b2737ba987794081bfb9cebc6aa6b55e (by Jean-Christophe Sekinger)',
    'CC BY 4.0',
  );
  // Paul's head: a scan of the Tom Hanks wax figure (downloaded signed in, glTF archive unzipped into cache/sketchfab/hanks/)
  sketchfab(
    'hanks/scene.gltf',
    'https://sketchfab.com/3d-models/tom-hanks-8dd93f96cd2841d3bb6c0d6010d52705 (by tipatat)',
    'CC BY 4.0',
  );
};

ROOMS['rear-window'] = async () => {
  // Jeff (Male_Adult_08: a lean, tall body under the sculpted head) and Lisa (Female_Adult_17)
  for (const a of ['Adults/Male_Adult_08', 'Adults/Female_Adult_17']) await avatar(a);
  const S = 'all_animations_max_motextr_static',
    XY = 'all_animations_max_motextr_xy',
    XYZ = 'all_animations_max_motextr_xyz';
  // Jeff in the wheelchair: a seated base and its idles; the camera, the glass and talk layered over it
  for (const c of [
    'breathe_01',
    'idle_neutral_01',
    'idle_relaxed_01',
    'idle_look_around',
    'idle_roll_head',
    'idle_scratch_head',
    'idle_touch_face',
    'idle_waiting_01',
    'gestic_shrug_01',
    'gestic_thoughtful',
  ])
    await clip(S, `m_sit_chair_${c}`);
  for (const c of [
    'm_take_picture',
    'm_drink_drinking',
    'm_drink_idle',
    'm_gestic_talk_relaxed_01',
    'm_gestic_laugh_low',
    'm_gestic_listen_neutral_01',
    'm_sit_table_idle_yawn',
  ])
    await clip(S, c);
  // Lisa: in at the door, the dress shown, the bottle, the glass, the daybed, out
  for (const c of [
    'f_try_door_inwards',
    'f_try_door_outwards',
    'f_idle_neutral_01',
    'f_idle_breathe_01',
    'f_idle_look_around_01',
    'f_idle_touch_hair_01',
    'f_gestic_talk_relaxed_01',
    'f_gestic_talk_excited_01',
    'f_gestic_listen_neutral_01',
    'f_gestic_laugh_low',
    'f_gestic_presentation_left_01',
    'f_gestic_presentation_right_01',
    'f_drink_drinking',
    'f_drink_idle',
    'f_hold_bag_idle_01',
    'f_crouch_in',
    'f_crouch_out',
    'f_documents_take',
    'f_wave_01',
    'f_sit_chair_breathe_01',
    'f_sit_chair_idle_relaxed_01',
    'f_sit_chair_idle_touch_hair',
  ])
    await clip(S, c);
  for (const c of [
    'f_walk_self-assured',
    'f_walk_neutral_01',
    'f_walk_slow_01',
    'f_walk_start',
    'f_walk_stop',
  ])
    await clip(XY, c);
  for (const c of [
    'f_turn_left_180',
    'f_turn_right_180',
    'f_turn_left_90',
    'f_turn_right_90',
    'f_sit_down_chair_01',
    'f_sit_stand_up_chair_01',
  ])
    await clip(XYZ, c);
  // the studio: dark boards, painted plaster, the brick outside, mahogany, leather; the people's cloth
  for (const t of [
    'wooden_floor_02',
    'painted_plaster_wall',
    'red_brick_03',
    'sapele_veneer',
    'brown_leather',
    'dirty_carpet',
    'floral_jacquard',
    'stretch_poplin',
    'crepe_satin',
    'cotton_jersey',
    'rough_linen',
    'velour_velvet',
  ])
    await polyhaven(t, '2k', 'tex');
  for (const m of [
    'wheelchair_01',
    'mantel_clock_01',
    'brass_candleholders',
    'brass_vase_01',
    'brass_vase_03',
  ])
    await polyhaven(m, '1k', 'gltf');
};

ROOMS['uncut-gems'] = async () => {
  // Howard (Male_Adult_06: the zipped jacket), Arno (Male_Adult_08: a long-sleeved shirt), Phil (Business_Male_06), Nico
  // (Male_Adult_14), each under a sculpted head
  for (const a of [
    'Adults/Male_Adult_06',
    'Adults/Male_Adult_08',
    'Professions/Business_Male_06',
    'Adults/Male_Adult_14',
  ])
    await avatar(a);
  const S = 'all_animations_max_motextr_static',
    XY = 'all_animations_max_motextr_xy',
    XYZ = 'all_animations_max_motextr_xyz';
  // the game on the TV (Howard: the stool, up and down, pacing, pointing, cheering, the phone); the three in the vestibule
  for (const c of [
    'm_idle_neutral_01',
    'm_idle_neutral_02',
    'm_idle_breathe_01',
    'm_idle_nervous_01',
    'm_idle_angry_01',
    'm_idle_angry_02',
    'm_idle_waiting_01',
    'm_idle_look_around_01',
    'm_gestic_talk_angry_01',
    'm_gestic_talk_angry_02',
    'm_gestic_talk_excited_01',
    'm_gestic_talk_neutral_01',
    'm_gestic_talk_nervous_01',
    'm_gestic_listen_angry_01',
    'm_gestic_listen_neutral_01',
    'm_cheer_01',
    'm_cheer_02',
    'm_cheer_03',
    'm_cheer_04',
    'm_cheer_05',
    'm_claphands_01',
    'm_claphands_02',
    'm_cell_phone_talk_01',
    'm_cell_phone_listen_01',
    'm_knock_door',
    'm_try_door_inwards',
    'm_crouch_idle',
    'm_sit_chair_breathe_01',
    'm_sit_chair_idle_nervous_01',
    'm_sit_chair_idle_look_around',
  ])
    await clip(S, c);
  for (const c of [
    'm_walk_neutral_01',
    'm_walk_slow_01',
    'm_walk_fast_01',
    'm_walk_cool_01',
    'm_crouch_in',
    'm_crouch_out',
  ])
    await clip(XY, c);
  for (const c of [
    'm_sit_down_chair_01',
    'm_sit_stand_up_chair_01',
    'm_turn_left_90',
    'm_turn_right_90',
    'm_turn_left_180',
    'm_turn_right_180',
    'm_cell_phone_talk_02',
  ])
    await clip(XYZ, c);
  // the showroom: granite tiles, oak panelling, painted plaster, leather; the people's cloth
  for (const t of [
    'granite_tile',
    'oak_veneer_01',
    'painted_plaster_wall',
    'brown_leather',
    'velour_velvet',
    'stretch_poplin',
    'cotton_jersey',
    'denim_fabric_04',
    'rough_linen',
    'crepe_satin',
  ])
    await polyhaven(t, '2k', 'tex');
  for (const m of ['potted_plant_02', 'wall_clock', 'security_camera_01'])
    await polyhaven(m, '1k', 'gltf');
};

ROOMS['twin-peaks'] = async () => {
  // the agent (Business_Male_01: the suit), Laura (Female_Adult_15), the man from another place (Male_Adult_06,
  // re-proportioned) and the giant (Male_Adult_12), under sculpted heads
  for (const a of [
    'Professions/Business_Male_01',
    'Adults/Female_Adult_15',
    'Adults/Male_Adult_06',
    'Adults/Male_Adult_12',
  ])
    await avatar(a);
  const S = 'all_animations_max_motextr_static',
    XY = 'all_animations_max_motextr_xy',
    XYZ = 'all_animations_max_motextr_xyz';
  for (const c of [
    'm_sit_chair_breathe_01',
    'm_sit_chair_idle_relaxed_01',
    'm_sit_chair_idle_neutral_01',
    'm_sit_chair_gestic_shrug_01',
    'f_sit_chair_breathe_01',
    'f_sit_chair_idle_touch_face',
    'm_idle_breathe_01',
    'f_idle_breathe_01',
    'm_gestic_talk_neutral_02',
    'm_dancing_cool',
  ])
    await clip(S, c);
  for (const c of ['m_walk_slow_01', 'f_walk_slow_01']) await clip(XY, c);
  for (const c of [
    'm_sit_down_chair_01',
    'm_sit_stand_up_chair_01',
    'f_sit_down_chair_01',
    'f_sit_stand_up_chair_01',
  ])
    await clip(XYZ, c);
  // the drapes, the chairs' velvet and damask, their wooden bands, marble; the people's cloth
  for (const t of [
    'velour_velvet',
    'quatrefoil_jacquard_fabric',
    'rosewood_veneer1',
    'marble_01',
    'poly_wool_herringbone',
    'stretch_poplin',
    'floral_jacquard',
  ])
    await polyhaven(t, '2k', 'tex');
  sketchfab(
    'venus_de_milo_smk.glb',
    'https://sketchfab.com/3d-models/venus-de-milo-statuestexturingchallenge-smk-2983d92ac4e744f485492580ca7629f2 (by SMK – National Gallery of Denmark)',
    'CC0 1.0',
  );
  sketchfab(
    'cooper_yugengen.glb',
    'https://sketchfab.com/3d-models/agent-dale-cooper-40dea6f8cd5c474abcb6c42f966c221d (by yugengen)',
    'CC BY 4.0',
  );
  sketchfab(
    'laura_yugengen.glb',
    'https://sketchfab.com/3d-models/laura-palmer-760d7537ce2548e9a9c62483a3dd1aa7 (by yugengen)',
    'CC BY 4.0',
  );
};

ROOMS['mr-robot'] = async () => {
  // Elliot (Male_Adult_20: the zipped hoodie), Mr. Robot (Male_Adult_06: the work jacket), Tyrell (Business_Male_01:
  // the suit), each under a sculpted head
  for (const a of ['Adults/Male_Adult_20', 'Adults/Male_Adult_06', 'Professions/Business_Male_01'])
    await avatar(a);
  const S = 'all_animations_max_motextr_static',
    XY = 'all_animations_max_motextr_xy',
    XYZ = 'all_animations_max_motextr_xyz';
  for (const c of [
    'm_idle_neutral_01',
    'm_idle_neutral_02',
    'm_idle_breathe_01',
    'm_idle_nervous_01',
    'm_idle_angry_01',
    'm_idle_waiting_01',
    'm_gestic_talk_neutral_01',
    'm_gestic_talk_neutral_02',
    'm_gestic_talk_excited_01',
    'm_gestic_talk_nervous_01',
    'm_gestic_talk_cool',
    'm_gestic_talk_self_assured_01',
    'm_gestic_listen_neutral_01',
    'm_gestic_listen_nervous_01',
    'm_gestic_shrug_01',
    'm_work_table',
    'm_sit_table_breathe_01',
    'm_sit_table_idle_neutral_01',
    'm_sit_chair_breathe_01',
  ])
    await clip(S, c);
  for (const c of ['m_walk_neutral_01', 'm_walk_slow_01', 'm_walk_cool_01']) await clip(XY, c);
  for (const c of [
    'm_sit_down_chair_01',
    'm_sit_stand_up_chair_01',
    'm_sit_down_table_left',
    'm_sit_stand_up_table_left',
    'm_turn_left_90',
    'm_turn_right_90',
    'm_turn_left_180',
    'm_turn_right_180',
  ])
    await clip(XYZ, c);
  // the arcade: a worn floor, roll shutters and corrugated iron, the drop ceiling, painted block, plywood; the people's cloth
  for (const t of [
    'worn_concrete_floor',
    'old_linoleum_flooring_01',
    'painted_metal_shutter',
    'rusty_metal_shutter',
    'corrugated_iron_02',
    'ceiling_interior',
    'painted_concrete',
    'plywood',
    'wood_table_worn',
    'denim_fabric_04',
    'poly_wool_herringbone',
    'stretch_poplin',
    'cotton_jersey',
  ])
    await polyhaven(t, '2k', 'tex');
  for (const m of [
    'service_pistol',
    'mounted_fluorescent_lights',
    'metal_office_desk',
    'classic_laptop',
    'cardboard_box_01',
    'metal_trash_can',
    'korean_fire_extinguisher_01',
    'modular_electric_cables',
    'plastic_crate_01',
  ])
    await polyhaven(m, '1k', 'gltf');
};

ROOMS['house-md'] = async () => {
  // House (Business_Male_01: the jacket), Foreman (Male_Adult_12), Chase (Male_Adult_08: the shirt), Cameron
  // (Medical_Female_02: the white coat), Cuddy (Business_Female_03: the skirt suit)
  for (const a of [
    'Professions/Business_Male_01',
    'Adults/Male_Adult_12',
    'Adults/Male_Adult_08',
    'Professions/Medical_Female_02',
    'Professions/Business_Female_03',
  ])
    await avatar(a);
  const where = {}; // each clip's folder (static, xy or xyz), from the repository's tree
  for (const e of JSON.parse(readFileSync(join(CACHE, 'rocketbox', 'tree.json'), 'utf8')).tree) {
    const m = e.path.match(/^Assets\/Animations\/([^/]+)\/(.+)\.max\.fbx$/);
    if (m) where[m[2]] ??= m[1];
  }
  for (const c of [
    'm_idle_neutral_01',
    'm_idle_neutral_02',
    'm_idle_breathe_01',
    'm_idle_waiting_01',
    'm_idle_scratch_head_01',
    'm_gestic_talk_neutral_01',
    'm_gestic_talk_neutral_02',
    'm_gestic_talk_cool',
    'm_gestic_talk_self_assured_01',
    'm_gestic_talk_excited_01',
    'm_gestic_talk_angry_02',
    'm_gestic_listen_neutral_01',
    'm_gestic_shrug_01',
    'm_sit_table_breathe_01',
    'm_sit_table_idle_neutral_01',
    'm_sit_table_gestic_shrug_01',
    'm_sit_table_gestic_thoughtful',
    'm_sit_chair_breathe_01',
    'm_sit_chair_idle_relaxed_01',
    'f_idle_neutral_01',
    'f_idle_neutral_02',
    'f_idle_waiting_01',
    'f_idle_angry_01',
    'f_idle_angry_02',
    'f_gestic_talk_angry_01',
    'f_gestic_talk_angry_02',
    'f_gestic_listen_angry_01',
    'f_gestic_talk_neutral_01',
    'f_gestic_talk_self-assured_01',
    'f_sit_table_breathe_01',
    'f_sit_table_idle_neutral_01',
    'f_sit_table_gestic_thoughtful',
    'f_sit_table_gestic_shrug_01',
    'f_sit_chair_breathe_01',
    'm_walk_slow_01',
    'm_walk_neutral_01',
    'f_walk_neutral_01',
    'f_walk_slow_01',
    'm_turn_left_90',
    'm_turn_right_90',
    'm_turn_left_180',
    'm_turn_right_180',
    'f_turn_left_90',
    'f_turn_right_90',
    'f_turn_left_180',
    'f_turn_right_180',
    'm_sit_down_chair_01',
    'm_sit_stand_up_chair_01',
  ])
    await clip(where[c], c);
  // the suite: sapele panelling, sage paint, charcoal carpet, the corridor's tiles; the people's cloth
  for (const t of [
    'sapele_veneer',
    'painted_plaster_wall',
    'large_floor_tiles_02',
    'brushed_concrete',
    'denim_fabric_04',
    'poly_wool_herringbone',
    'stretch_poplin',
    'cotton_jersey',
    'knitted_fleece',
    'wool_boucle',
    'leather_white',
    'brown_leather',
  ])
    await polyhaven(t, '2k', 'tex');
  await ambientcg('Carpet013');
  for (const m of [
    'mid_century_lounge_chair',
    'metal_trash_can',
    'classic_laptop',
    'clipboard',
    'binder_notebook',
    'office_notepads',
    'potted_plant_01',
    'potted_plant_04',
    'desk_lamp_arm_01',
    'book_encyclopedia_set_01',
    'stationery_supplies',
  ])
    await polyhaven(m, '1k', 'gltf');
  // Sketchfab (CC BY, downloaded with the account's key): the Navy chairs, the Eames lounge, the x-ray viewer, the coffee maker
  sketchfab(
    'navy_chair_oyez.glb',
    'https://sketchfab.com/3d-models/navy-chair-emeco-1006-cc17b6d209ff408e8459442660747293 (by oyez)',
    'CC BY 4.0',
  );
  sketchfab(
    'eames_lounge_offshoreclipping.glb',
    'https://sketchfab.com/3d-models/3d-eames-lounge-chair-ottoman-364a26b67bc145e49bffa117c41b330d (by offshoreclipping)',
    'CC BY 4.0',
  );
  sketchfab(
    'xray_viewer_re1monsen.glb',
    'https://sketchfab.com/3d-models/medical-x-ray-image-viewer-200-uploads-1caaa90f0e6b48d08109e517ddd8aab0 (by re1monsen)',
    'CC BY 4.0',
  );
  sketchfab(
    'coffee_maker_ryan_nein.glb',
    'https://sketchfab.com/3d-models/coffee-maker-383923d4412f4b66937d9c1779a9a0a2 (by Ryan_Nein)',
    'CC BY 4.0',
  );
  for (const [f, url, by] of [
    [
      'mesh_chair_guillaumecrz.glb',
      'ergonomic-mesh-office-chair-cd5ef0305d8545dd8cd934ebb99cf7d5',
      'guillaumecrz',
    ],
    [
      'wassily_renderedbyzhai.glb',
      'wassily-chair-6e4123c255654de993fab5576ef5084f',
      'renderedbyzhai',
    ],
    [
      'bamboo_palm_plantcatalog.glb',
      'realistic-hd-bamboo-palm-2930-d0a6acb1b4e047a4a0f4dd579125fff0',
      'PlantCatalog',
    ],
    ['drum_lamp_alpaca.glb', 'drum-shade-floor-lamp-1aa6739d774348efa691340e3a12b870', 'alpaca.'],
    [
      'range_hood_govindu94.glb',
      'range-hood-kitchen-hood-e846cb48e88446808af55976ff76b1da',
      'govindu94',
    ],
    [
      'microwave_mariasavels.glb',
      'microwave-xyz-school-homework-6e4cc39012504c99b7841314f2218e0e',
      'mariaSavels',
    ],
    ['coat_rack_whostea.glb', 'coat-rack-72e821fc75d9473183a63d548959693b', 'Whostea'],
    ['office_phone_maxdragon.glb', 'office-phone-4176a01b6d0b4d13ad165c0df278a6b5', 'maxdragon'],
  ])
    sketchfab(f, `https://sketchfab.com/3d-models/${url} (by ${by})`, 'CC BY 4.0');
};

const room = process.argv[2];
if (!ROOMS[room]) {
  console.error('usage: node pipeline/fetch.mjs <' + Object.keys(ROOMS).join('|') + '>');
  process.exit(1);
}
await ROOMS[room]();
writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));
console.log('ok', Object.keys(manifest).length, 'entries in', manifestPath);
