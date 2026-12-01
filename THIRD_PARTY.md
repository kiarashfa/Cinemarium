# Third-party material

Cinemarium includes or relies on the third-party material listed here. Each item stays under its own license, and the KFA Source-Available License does not apply to it.

## Required notices

- This product uses the [TMDB](https://www.themoviedb.org) API but is not endorsed or certified by TMDB.

## Software

| Name | Used for | License |
| --- | --- | --- |
| [three.js](https://threejs.org) | Real-time rendering of the club and the rooms (WebGPU, falling back to WebGL 2) | MIT |
| [Astro](https://astro.build) | Site framework that builds the pages | MIT |

The app icons are drawn with [Satori](https://github.com/vercel/satori) (MPL 2.0) and [resvg](https://github.com/linebender/resvg) (MPL 2.0), the social image is rendered with Chrome through [Playwright](https://playwright.dev) (Apache 2.0), and the rooms are assembled and lit in [Blender](https://www.blender.org) (GPL; the files it outputs are not covered by its license); these build tools are not distributed with the site.

## Fonts

| Font | License | Source |
| --- | --- | --- |
| Bodoni Moda | [SIL Open Font License 1.1](https://openfontlicense.org) | [indestructible-type/Bodoni](https://github.com/indestructible-type/Bodoni), self-hosted through [Fontsource](https://fontsource.org) |
| Cormorant Garamond | [SIL Open Font License 1.1](https://openfontlicense.org) | [CatharsisFonts/Cormorant](https://github.com/CatharsisFonts/Cormorant), self-hosted through [Fontsource](https://fontsource.org) |
| Manrope | [SIL Open Font License 1.1](https://openfontlicense.org) | [sharanda/manrope](https://github.com/sharanda/manrope), self-hosted through [Fontsource](https://fontsource.org) |

Subsets of the three are also bundled in `scripts/brand/fonts/` (license texts in `FONT-LICENSES.txt`) for the script that draws the social image; they are not served by the site.

## Data and services

| Name | Used for | Terms |
| --- | --- | --- |
| [OMDb API](https://www.omdbapi.com) | IMDb ratings and vote counts, fetched at build time. Ratings are © [IMDb](https://www.imdb.com). | Data licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) |
| [TMDB](https://www.themoviedb.org) | Title details, fetched at build time | See Required notices |
| Google Analytics | Counting visits, only after the visitor accepts it in the cookie bar | Google's terms for Google Analytics |

## Media

### People and motion: Microsoft Rocketbox (MIT)

The people in the rooms (`public/rooms/*/people/*.glb`) are derived from avatars and motion-capture animations of the [Microsoft Rocketbox Avatar Library](https://github.com/microsoft/Microsoft-Rocketbox): re-dressed by texture edits, reshaped, and with clips retargeted and layered. The library is Copyright (c) 2020 Microsoft and licensed under the MIT License; its full text is reproduced under License texts. Many of the heads listed below are set on Rocketbox bodies.

Two character heads (`jules.glb` and `coffey.glb`) were generated with Tripo Studio.

### Textures, props and light: CC0

Released into the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/); credited with thanks.

- [Poly Haven](https://polyhaven.com): textures *rough_linen*, *poly_wool_herringbone*, *jersey_melange*, *white_plaster_02*, *ceiling_interior*, *decrepit_wallpaper*, *damaged_plaster*, *leather_red_03*, *old_wood_floor*, *floral_jacquard*, *concrete_wall_008*, *smooth_concrete_floor*, *brushed_concrete*, *worn_tile_floor*, *leather_red_02*, *wood_table_worn*, *laminate_floor_02*, *cotton_jersey*, *painted_plaster_wall*, *sapele_veneer*, *rosewood_veneer1*, *velour_velvet*, *brown_leather*, *waffle_pique_cotton*, *large_floor_tiles_02*, *wooden_floor_02*, *lacquered_cherry_wood*, *leather_white*, *stone_block_wall*, *sandstone_blocks_08*, *slate_floor*, *medieval_blocks_03*, *marble_01*, *crepe_satin*, *quatrefoil_jacquard_fabric*, *oak_veneer_01*, *dark_wood*, *american_walnut_veneer*, *red_brick_03*, *wool_boucle*, *ribbed_corduroy*, *knitted_fleece*, *wood_floor_worn*, *plastered_wall_04*, *denim_fabric*, *dirty_carpet*, *old_linoleum_flooring_01*, *denim_fabric_04*, *painted_brick*, *concrete_floor_worn_001*, *green_metal_rust*, *caban*, *stretch_poplin*, *granite_tile*, *worn_concrete_floor*, *painted_metal_shutter*, *corrugated_iron_02*, *painted_concrete*, *plywood*; models *wheelchair_01* (its leather recolored), *brass_candleholders*, *brass_vase_01*, *brass_vase_03*, *wall_clock*, *office_notepads*, *stationery_supplies*, *vintage_stapler*, *binder_notebook*, *fire_alarm*, *mantel_clock_01*, *ornate_mirror_01*, *desk_lamp_arm_01*, *wooden_cutting_board*, *bananas*, *food_apple_01*, *potted_plant_02*, *fancy_picture_frame_01*, *vintage_cabinet_01*, *standing_picture_frame_01*, *standing_picture_frame_02*, *antique_ceramic_vase_01*, *ClassicConsole_01*, *pachira_aquatica_01*, *horse_statue_01*, *wine_bottles_01*, *Rockingchair_01*, *alarm_clock_01*, *painted_wooden_nightstand*, *security_camera_01*, *service_pistol*, *cardboard_box_01*, *plastic_crate_01*, *metal_trash_can*, *korean_fire_extinguisher_01*, *mid_century_lounge_chair*, *clipboard*, *potted_plant_01*, *potted_plant_04*, *classic_laptop*, *book_encyclopedia_set_01*.
- [ambientCG](https://ambientcg.com): *Carpet012*, *Carpet013*.

### 3D models: CC BY 4.0

Each model below is licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) by its author on Sketchfab. "Via Objaverse" means the model was obtained through the [Objaverse](https://huggingface.co/datasets/allenai/objaverse) mirror; "from Sketchfab" means it was obtained from Sketchfab directly.

| Item | Author or source | License | Changes |
| --- | --- | --- | --- |
| ["Cat"](https://sketchfab.com/3d-models/cat-69db9de4d5c446a895cec3c2a048f7a8), a photogrammetry scan of a real cat: the cat in Don Corleone's lap | [mustafasahinfb](https://sketchfab.com/mustafasahinfb), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Cut from the cushion it was scanned on and closed underneath, its colors made a little grayer, rigged and animated. |
| ["Apollo Lunar Module"](https://sketchfab.com/3d-models/apollo-lunar-module-c495d75f2a89496a89d92e92e42a4694): the lunar lander model on Murph's shelf in the Interstellar room | [onebillionth](https://sketchfab.com/onebillionth), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Scaled to a model kit's size, decimated, recolored, and split into its two stages. |
| ["House Mouse"](https://sketchfab.com/3d-models/house-mouse-b2737ba987794081bfb9cebc6aa6b55e): the mouse in The Green Mile room | [Jean-Christophe Sekinger](https://sketchfab.com/jc.sekinger), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Its whiskers removed, simplified, scaled to a house mouse, its coat browned, and animated. |
| ["Iron Throne"](https://sketchfab.com/3d-models/iron-throne-19840e7ca3b840218e51a58ed701a27a): the throne in the Game of Thrones room | [The Mangle](https://sketchfab.com/pizzapizza), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Scaled to the throne's height, its metal made rougher, and modeled blades added to its crown. |
| ["Tyrion Lannister FanArt Lowpoly Game of Thrones"](https://sketchfab.com/3d-models/tyrion-lannister-fanart-lowpoly-game-of-thrones-bc675241a3094b34b213bcf3ee1e08ed): Tyrion's head in the Game of Thrones room | [kling](https://sketchfab.com/kling), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Set on a Rocketbox body: cut at the neck, matched to the body's eyes and skinned to its head. |
| ["cersei Lannister \| Game Of thrones"](https://sketchfab.com/3d-models/cersei-lannister-game-of-thrones-874b0953c9ac453ba75d77ad202f90de): Cersei's head in the Game of Thrones room | [imthirutj](https://sketchfab.com/imthirutj), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Lit as a surface, its colors warmed to the body's, the collar on its neck painted as skin and its hair recolored. Set on a Rocketbox body: cut at the neck, matched to the body's eyes and skinned to its head. |
| ["The Hound"](https://sketchfab.com/3d-models/the-hound-4afb31e3e247445b88fd0955d720b34d): the Hound's head in the Game of Thrones room | [MadCatD](https://sketchfab.com/MadCatD), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Part of its strand hair and beard thinned out, recolored, its skin warmed. Set on a Rocketbox body: cut at the neck, matched to the body's eyes and skinned to its head. |
| ["White-Tailed Deer Skull With Antlers"](https://sketchfab.com/3d-models/white-tailed-deer-skull-with-antlers-29bccce82a184e93bea39933d33b4760): one of the hunting lodge's trophies, dressing the ballroom in the Succession room | [RISDNaturelab](https://sketchfab.com/RISDNaturelab), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified, its colors warmed; hung on a modeled shield. |
| ["3D scan of a set of mounted deer antlers"](https://sketchfab.com/3d-models/3d-scan-of-a-set-of-mounted-deer-antlers-4996e5cb1c624bd88b43deba79f713be): the hunting lodge's trophies, dressing the ballroom in the Succession room | [c.turansky](https://sketchfab.com/c.turansky), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified, tilted upright, its colors neutralized; repeated round the walls. |
| ["Lowpoly PBR Knight Armour"](https://sketchfab.com/3d-models/lowpoly-pbr-knight-armour-7e8485a272784e6cb3b5bda68ff319fa): the hunting lodge's armor, dressing the ballroom in the Succession room | [soidev](https://sketchfab.com/soidev), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | One of its three suits, simplified, the steel blackened and the cloth darkened; set on a stand. |
| ["Candelabra"](https://sketchfab.com/3d-models/candelabra-f00558f1fba44a9698a2df0d9feb0d59): the hunting lodge's candelabra, dressing the ballroom in the Succession room | [AndreiVNK](https://sketchfab.com/AndreiVNK), via Objaverse | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Made black iron. |
| ["Jeff Bridges"](https://sketchfab.com/3d-models/jeff-bridges-751203ca076f4709912c201a8b20391e): the Dude's head in The Big Lebowski room | [Roberto Domínguez (vmmaniac)](https://sketchfab.com/vmmaniac), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and its color re-projected onto the simpler mesh, its hair and beard recolored, cut at the neck and set on a Rocketbox body. |
| ["Vincent Vega - Pulp Fiction"](https://sketchfab.com/3d-models/vincent-vega-pulp-fiction-d95ef568294f407cb814186a087c0ef0): Vincent's head in the Pulp Fiction room | [Roberto Domínguez (vmmaniac)](https://sketchfab.com/vmmaniac), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and its color re-projected onto the simpler mesh, cut at the neck (its collar and lapels removed) and set on a Rocketbox body. |
| ["tom hanks"](https://sketchfab.com/3d-models/tom-hanks-8dd93f96cd2841d3bb6c0d6010d52705), a scan of a wax figure: Paul Edgecomb's head in The Green Mile room | [tipatat](https://sketchfab.com/tipatat), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Lit as a surface, simplified and its color re-projected onto the simpler mesh, turned to face forward, cut at the neck (its collar and jacket removed) and set on a Rocketbox body, a modeled cap over it. |
| ["Navy Chair Emeco 1006"](https://sketchfab.com/3d-models/navy-chair-emeco-1006-cc17b6d209ff408e8459442660747293): furnishes the diagnostics room in the House M.D. room | [oyez](https://sketchfab.com/oyez), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified, scaled and recolored (brushed aluminum). |
| ["3D Eames Lounge Chair & Ottoman"](https://sketchfab.com/3d-models/3d-eames-lounge-chair-ottoman-364a26b67bc145e49bffa117c41b330d): furnishes the diagnostics room in the House M.D. room | [offshoreclipping](https://sketchfab.com/offshoreclipping), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified, scaled and recolored (its leather made white). |
| ["Medical X-ray Image Viewer"](https://sketchfab.com/3d-models/medical-x-ray-image-viewer-200-uploads-1caaa90f0e6b48d08109e517ddd8aab0): furnishes the diagnostics room in the House M.D. room | [re1monsen](https://sketchfab.com/re1monsen), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and scaled. |
| ["Coffee Maker"](https://sketchfab.com/3d-models/coffee-maker-383923d4412f4b66937d9c1779a9a0a2): furnishes the diagnostics room in the House M.D. room | [Ryan_Nein](https://sketchfab.com/Ryan_Nein), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and scaled. |
| ["Ergonomic mesh office chair"](https://sketchfab.com/3d-models/ergonomic-mesh-office-chair-cd5ef0305d8545dd8cd934ebb99cf7d5): furnishes the diagnostics room in the House M.D. room | [guillaumecrz](https://sketchfab.com/guillaumecrz), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and scaled. |
| ["Wassily Chair"](https://sketchfab.com/3d-models/wassily-chair-6e4123c255654de993fab5576ef5084f): furnishes the diagnostics room in the House M.D. room | [renderedbyzhai](https://sketchfab.com/renderedbyzhai), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and scaled. |
| ["Realistic HD Bamboo palm (29/30)"](https://sketchfab.com/3d-models/realistic-hd-bamboo-palm-2930-d0a6acb1b4e047a4a0f4dd579125fff0): furnishes the diagnostics room in the House M.D. room | [PlantCatalog](https://sketchfab.com/PlantCatalog), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and scaled. |
| ["Drum shade floor lamp"](https://sketchfab.com/3d-models/drum-shade-floor-lamp-1aa6739d774348efa691340e3a12b870): furnishes the diagnostics room in the House M.D. room | [alpaca.](https://sketchfab.com/alpaca.), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and scaled. |
| ["Range Hood (Kitchen Hood)"](https://sketchfab.com/3d-models/range-hood-kitchen-hood-e846cb48e88446808af55976ff76b1da): furnishes the diagnostics room in the House M.D. room | [govindu94](https://sketchfab.com/govindu94), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified, scaled and recolored (brushed steel). |
| ["Microwave"](https://sketchfab.com/3d-models/microwave-xyz-school-homework-6e4cc39012504c99b7841314f2218e0e): furnishes the diagnostics room in the House M.D. room | [mariaSavels](https://sketchfab.com/mariaSavels), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and scaled. |
| ["Coat Rack"](https://sketchfab.com/3d-models/coat-rack-72e821fc75d9473183a63d548959693b): furnishes the diagnostics room in the House M.D. room | [Whostea](https://sketchfab.com/Whostea), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified, scaled and recolored (chromed). |
| ["Office Phone"](https://sketchfab.com/3d-models/office-phone-4176a01b6d0b4d13ad165c0df278a6b5): furnishes the diagnostics room in the House M.D. room | [maxdragon](https://sketchfab.com/maxdragon), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified and scaled. |
| ["Agent Dale Cooper"](https://sketchfab.com/3d-models/agent-dale-cooper-40dea6f8cd5c474abcb6c42f966c221d): peoples the Red Room in the Twin Peaks room | [yugengen](https://sketchfab.com/yugengen), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Its head only, simplified, given a neck, its color re-projected, and set on a Rocketbox body. |
| ["Laura Palmer"](https://sketchfab.com/3d-models/laura-palmer-760d7537ce2548e9a9c62483a3dd1aa7): peoples the Red Room in the Twin Peaks room | [yugengen](https://sketchfab.com/yugengen), from Sketchfab | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Simplified, its up-do pressed down to the skull under modeled long hair, cut below the neck and set on a Rocketbox body. |

### Heads made with Tripo Studio

These heads were made with [Tripo Studio](https://studio.tripo3d.ai) from the sources named below, then adapted as described and set on Rocketbox bodies.

| Item | Made from | Changes |
| --- | --- | --- |
| Jules's head in the Pulp Fiction room | A still of the film | Simplified the same way as Vincent's head (see the CC BY table) and set on a Rocketbox body. |
| John Coffey's head in The Green Mile room | A still of the film | Simplified, leveled, cut below the neck and set on a Rocketbox body. |
| L.B. Jefferies's and Lisa Fremont's heads in the Rear Window room | Stills of the film | Simplified, leveled, cut below the neck and set on Rocketbox bodies; Lisa's hair recolored. |
| Howard Ratner's, Arno's and Phil's heads in the Uncut Gems room | Stills of the film | Simplified, cut to the head and neck, their crowns closed where the stills cut them off, and set on Rocketbox bodies. Nico wears his Rocketbox avatar's own head. |
| Elliot Alderson's, Mr. Robot's and Tyrell Wellick's heads in the Mr. Robot room | The series' cast portraits | Simplified, cut to the head and neck and set on Rocketbox bodies; Elliot's color corrected. |
| Gregory House's, Lisa Cuddy's and Eric Foreman's heads in the House M.D. room | The series' cast portraits | Simplified, cut to the head and neck (Cuddy's long hair kept) and set on Rocketbox bodies. Chase and Cameron wear their Rocketbox avatars' own heads. |
| The heads of the man from another place and of the giant in the Twin Peaks room | Stills | Simplified, opened under the neck and set on Rocketbox bodies; the first's color corrected. |

### Public domain

| Item | Author or source | License | Use and changes |
| --- | --- | --- | --- |
| ["Venus de Milo #StatuesTexturingChallenge [SMK]"](https://sketchfab.com/3d-models/venus-de-milo-statuestexturingchallenge-smk-2983d92ac4e744f485492580ca7629f2), a scan of a plaster cast | [SMK - National Gallery of Denmark](https://sketchfab.com/smkmuseum), from Sketchfab | Dedicated to the public domain ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)) | Simplified, made white marble, set on a plinth in the Twin Peaks room. |
| The Constitution of the United States (1787), page one | The U.S. National Archives' scan, via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Constitution_of_the_United_States,_page_1.jpg) | Public domain | It papers the bay of Saul Goodman's office. |
| The *Vase Carpet* (Iran, 17th century), The Metropolitan Museum of Art, The James F. Ballard Collection, Gift of James F. Ballard, 1922 | The museum's photograph, released under its [Open Access](https://www.metmuseum.org/art/collection/search/447526) policy | CC0 | It lies on Don Corleone's floor. |
| Gustave Courbet, *Fighting Stags in a Forest*, Statens Museum for Kunst, Copenhagen (KMS1957) | The museum's photograph, via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Gustave_Courbet_-_Fighting_Stags_in_a_Forest_-_KMS1957_-_Statens_Museum_for_Kunst.jpg) | Public domain | It hangs, toned as old varnish, over the fireplace of the hunting lodge. |

### Icons

The PayPal and Buy Me a Coffee marks on the About panel come from [Simple Icons](https://simpleicons.org) (CC0); the brands are their owners' trademarks.

## License texts

<details>
<summary>MIT License</summary>

```
MIT License

three.js: Copyright © 2010-2026 three.js authors
  three.js includes fflate (https://github.com/101arrowz/fflate), licensed under MIT.
Astro: Copyright (c) 2021 Fred K. Schott
  Parts of Astro from SvelteKit: Copyright (c) 2020 [these people](https://github.com/sveltejs/kit/graphs/contributors)
  Parts of Astro from Vite: Copyright (c) 2019-present, Yuxi (Evan) You and Vite contributors
Microsoft Rocketbox Avatar Library: Copyright (c) 2020 Microsoft

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

</details>

<details>
<summary>SIL Open Font License 1.1</summary>

```
Bodoni Moda: Copyright 2020 The Bodoni Moda Project Authors (https://github.com/indestructible-type/Bodoni)
Cormorant Garamond: Copyright 2015 The Cormorant Project Authors (github.com/CatharsisFonts/Cormorant)
Manrope: Copyright 2019 The Manrope Project Authors (https://github.com/sharanda/manrope)

This Font Software is licensed under the SIL Open Font License, Version 1.1.

-----------------------------------------------------------
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
-----------------------------------------------------------

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide
development of collaborative font projects, to support the font creation
efforts of academic and linguistic communities, and to provide a free and
open framework in which fonts may be shared and improved in partnership
with others.

The OFL allows the licensed fonts to be used, studied, modified and
redistributed freely as long as they are not sold by themselves. The
fonts, including any derivative works, can be bundled, embedded,
redistributed and/or sold with any software provided that any reserved
names are not used by derivative works. The fonts and derivatives,
however, cannot be released under any other type of license. The
requirement for fonts to remain under this license does not apply
to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright
Holder(s) under this license and clearly marked as such. This may
include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the
copyright statement(s).

"Original Version" refers to the collection of Font Software components as
distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting,
or substituting -- in part or in whole -- any of the components of the
Original Version, by changing formats or by porting the Font Software to a
new environment.

"Author" refers to any designer, engineer, programmer, technical
writer or other person who contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining
a copy of the Font Software, to use, study, copy, merge, embed, modify,
redistribute, and sell modified and unmodified copies of the Font
Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components,
in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled,
redistributed and/or sold with any software, provided that each copy
contains the above copyright notice and this license. These can be
included either as stand-alone text files, human-readable headers or
in the appropriate machine-readable metadata fields within text or
binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font
Name(s) unless explicit written permission is granted by the corresponding
Copyright Holder. This restriction only applies to the primary font name as
presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
Software shall not be used to promote, endorse or advertise any
Modified Version, except to acknowledge the contribution(s) of the
Copyright Holder(s) and the Author(s) or with their explicit written
permission.

5) The Font Software, modified or unmodified, in part or in whole,
must be distributed entirely under this license, and must not be
distributed under any other license. The requirement for fonts to
remain under this license does not apply to any document created
using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are
not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.
```

</details>
