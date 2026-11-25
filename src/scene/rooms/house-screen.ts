// The diagnostics room's whiteboard, written live in House's hand: the case's symptoms in black marker under the
// heading, a differential in a corner with the usual suspect struck out. While House is in his scene it grows with
// him: the third symptom as he writes it at the board, a red ring round the fever when he circles it, the fourth
// when he comes back from his office. Between scenes it stands as he begins: the heading and the first symptom.
import type { Cast } from './performers';

interface Board {
  who: string;
  act: string;
  write1: [number, number];
  circle: [number, number];
  write2: [number, number];
}
interface Live {
  board?: Board;
  [k: string]: unknown;
}

const W = 1024,
  H = 772;
const BOARD_W = 1.22,
  BOARD_H = 0.92; // metres: the board's face
const LINES = [0.32, 0.18, 0.04, -0.1]; // metres up from its middle (as the hand writes them)
const X0 = -0.42,
  SPAN = 0.75; // where a line starts, how far the hand travels along it
const TEXT = ['SYMPTOMS:', 'FEVER', 'RASH', 'ARRHYTHMIA'];
const HAND = '"Segoe Print", "Bradley Hand", "Marker Felt", "Comic Sans MS", cursive';
const cx = (x: number) => ((x + BOARD_W / 2) / BOARD_W) * W;
const cy = (v: number) => ((BOARD_H / 2 - v) / BOARD_H) * H;
const clamp = (x: number) => Math.min(1, Math.max(0, x));

export function houseScreen(_q: number) {
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const g = canvas.getContext('2d')!;
  let cast: Cast | null = null,
    live: Board | null = null,
    shown = '';
  // how far the hand has got through a stroke between two moments of the act (the hand starts and ends 0.6 s in)
  const along = (t: number, [a, b]: [number, number]) =>
    clamp((t - a - 0.6) / Math.max(b - a - 1.2, 0.1));

  function line(i: number, frac: number) {
    if (frac <= 0) return;
    const s = TEXT[i],
      n = Math.max(1, Math.round(s.length * frac));
    g.font = `${i === 0 ? 50 : 60}px ${HAND}`;
    g.fillStyle = '#151618';
    g.textBaseline = 'middle';
    g.save();
    g.translate(cx(X0), cy(LINES[i]));
    g.rotate(-0.012 * (i + 1));
    g.fillText(s.slice(0, n), 0, 0);
    g.restore();
  }

  function draw(_t: number) {
    const cur = cast?.current(live?.who ?? 'house');
    const inScene =
      !!cur && cur.getClip().name === (live?.act ?? 'scene') && cur.getEffectiveWeight() > 0.3;
    const t = inScene ? cur!.time : 0;
    const w1 = live ? along(t, live.write1) : 0,
      c1 = live ? along(t, live.circle) : 0,
      w2 = live ? along(t, live.write2) : 0;
    const key = `${w1.toFixed(2)}|${c1.toFixed(2)}|${w2.toFixed(2)}`;
    if (key === shown) return false;
    shown = key;
    // the board: white, a little ghosting of old marker, the frame's shadow at the top
    g.fillStyle = '#f2f3f2';
    g.fillRect(0, 0, W, H);
    g.strokeStyle = 'rgba(160,170,176,0.1)';
    g.lineWidth = 16;
    g.lineCap = 'round';
    for (let j = 0; j < 6; j++) {
      g.beginPath();
      g.moveTo(80, 190 + j * 100);
      g.lineTo(420 + ((j * 137) % 360), 182 + j * 100);
      g.stroke();
    } // between the lines
    const sh = g.createLinearGradient(0, 0, 0, 30);
    sh.addColorStop(0, 'rgba(0,0,0,0.12)');
    sh.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = sh;
    g.fillRect(0, 0, W, 30);
    line(0, 1);
    line(1, 1);
    line(2, w1);
    line(3, w2);
    // the differential, small, in the right-hand corner: three guesses, the last struck through
    g.font = `34px ${HAND}`;
    g.fillStyle = '#1f3f8c';
    g.textBaseline = 'middle';
    const dx = cx(0.36),
      ddx = ['DDx', 'INFECTION', 'SARCOID', 'LUPUS'];
    ddx.forEach((s, j) => g.fillText(s, dx, cy(0.33) + j * 56));
    g.strokeStyle = '#1f3f8c';
    g.lineWidth = 4;
    g.beginPath();
    g.moveTo(dx - 6, cy(0.33) + 3 * 56);
    g.lineTo(dx + 120, cy(0.33) + 3 * 56 - 4);
    g.stroke();
    // the ring round the fever: drawn as his hand goes round it, twice
    if (c1 > 0) {
      g.strokeStyle = '#b8141b';
      g.lineWidth = 7;
      const ex = cx(X0 + 0.135),
        ey = cy(LINES[1]),
        rx = (0.175 / BOARD_W) * W,
        ry = (0.07 / BOARD_H) * H; // round the word FEVER
      g.beginPath();
      g.ellipse(ex, ey, rx, ry, -0.04, Math.PI, Math.PI + Math.min(c1 * 2, 1) * Math.PI * 2);
      g.stroke();
      if (c1 > 0.5) {
        g.beginPath();
        g.ellipse(
          ex + 4,
          ey - 3,
          rx * 1.04,
          ry * 1.08,
          -0.06,
          Math.PI,
          Math.PI + (c1 - 0.5) * 2 * Math.PI * 2,
        );
        g.stroke();
      }
    }
    return true;
  }
  draw(0);
  return {
    canvas,
    draw,
    gain: 1.15,
    every: 0.15,
    bind(c: Cast, l?: Live) {
      cast = c;
      live = (l?.board as Board) ?? null;
      shown = '';
    },
  };
}
