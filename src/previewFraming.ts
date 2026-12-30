export type PreviewTrack = {
  width: number;
  height: number;
  offset: number;
  keys: [number, number][];
  box?: { cx: number; cy: number; w: number; h: number; found: boolean; type?: string };
};

const clamp = (v: number, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));

// Same piecewise linear interpolation as face_track.cx_expression.
export function centerAt(keys: PreviewTrack['keys'], t: number) {
  if (keys.length < 2 || keys.every(k => k[1] === keys[0][1])) return undefined;
  const i = keys.findIndex(([time]) => time > t);
  if (i < 0) return keys[keys.length - 1][1];
  if (!i) return keys[0][1];
  const [t0, x0] = keys[i - 1];
  const [t1, x1] = keys[i];
  return x0 + (x1 - x0) * (t - t0) / Math.max(.001, t1 - t0);
}

// CSS object-position is a fraction of the excess width, not of the source frame.
export function cropPercent(aspect: string, seconds: number, track: PreviewTrack | null,
                            fallback: number, manual?: number, sourceRatio = 16/9) {
  if (manual !== undefined && aspect === '9:16') return clamp(manual, 0, 100);
  const dynamic = track && manual === undefined
    ? centerAt(track.keys, seconds - track.offset) : undefined;
  let cx = dynamic ?? (manual === undefined ? fallback : clamp(manual / 100, .05, .95));
  if (dynamic === undefined) {
    if (cx >= .46 && cx <= .54) cx = .5;
    if (aspect === '9:16') return Math.round(clamp((clamp(cx, .22, .78) - .158) / .684) * 1000) / 10;
    cx = clamp(cx, .15, .85);
  }
  const target = aspect === '9:16' ? 9/16 : aspect === '1:1' ? 1 : aspect === '4:3' ? 4/3 : 16/9;
  const fraction = target / (track ? track.width / track.height : sourceRatio);
  return fraction >= 1 ? 50 : 100 * clamp((cx - fraction / 2) / (1 - fraction));
}
