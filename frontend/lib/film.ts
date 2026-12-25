'use client';
/** Makes a small film without sound in the browser: from a long video, or from pictures. The upload stays under 4 MB, and the place where it was filmed is not in the file. */
export const LONGEST = 30;
const ROOM = 3.3 * 1024 * 1024 * 8; // bits; a little under the limit of 4 MB
const KINDS = ['video/mp4;codecs=avc1.42E01F', 'video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'];
type Paint = (c: CanvasRenderingContext2D, second: number) => void;
export const canFilm = () => typeof MediaRecorder !== 'undefined' && 'captureStream' in HTMLCanvasElement.prototype && KINDS.some((k) => MediaRecorder.isTypeSupported(k));

async function record(w: number, h: number, seconds: number, paint: Paint, tell: (percent: number) => void): Promise<File> {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d')!; g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
  const kind = KINDS.find((k) => MediaRecorder.isTypeSupported(k))!; const parts: Blob[] = [];
  const rec = new MediaRecorder(c.captureStream(30), { mimeType: kind, videoBitsPerSecond: Math.min(2_600_000, ROOM / seconds) });
  rec.ondataavailable = (e) => { if (e.data.size) parts.push(e.data); };
  const end = new Promise<void>((ok, no) => { rec.onstop = () => ok(); rec.onerror = () => no(new Error('record')); });
  paint(g, 0); rec.start(1000); const t0 = performance.now();
  await new Promise<void>((ok) => { const step = () => { const s = (performance.now() - t0) / 1000; if (s >= seconds) return ok(); paint(g, s); tell(Math.round((s / seconds) * 100)); requestAnimationFrame(step); }; step(); });
  rec.stop(); await end; const type = kind.split(';')[0]; return new File(parts, `film.${type.slice(6)}`, { type });
}

export async function openVideo(file: File): Promise<HTMLVideoElement> {
  const v = document.createElement('video'); v.muted = true; v.playsInline = true; v.preload = 'auto'; v.src = URL.createObjectURL(file);
  await new Promise<void>((ok, no) => { v.onloadeddata = () => ok(); v.onerror = () => no(new Error('open')); setTimeout(() => no(new Error('open')), 20000); });
  if (!Number.isFinite(v.duration)) { v.currentTime = 1e7; await new Promise((ok) => { v.ondurationchange = ok; setTimeout(ok, 3000); }); v.currentTime = 0; }
  return v;
}
export async function fromVideo(v: HTMLVideoElement, start: number, seconds: number, tell: (p: number) => void) {
  const k = Math.min(1, 1280 / Math.max(v.videoWidth, v.videoHeight)); const even = (n: number) => Math.max(2, Math.round((n * k) / 2) * 2); const w = even(v.videoWidth), h = even(v.videoHeight);
  const total = Number.isFinite(v.duration) ? v.duration : LONGEST; const from = Math.min(start, Math.max(0, total - 1));
  if (Math.abs(v.currentTime - from) > .05) { v.currentTime = from; await new Promise((ok) => { v.onseeked = ok; setTimeout(ok, 4000); }); }
  await v.play(); try { return await record(w, h, Math.max(1, Math.min(seconds, LONGEST, total - from)), (g) => g.drawImage(v, 0, 0, w, h), tell); } finally { v.pause(); }
}

/** Every picture moves slowly, and melts into the next one. The last one melts into the first, so that the film has no end. */
export async function fromPictures(urls: string[], tell: (p: number) => void) {
  const pics = await Promise.all(urls.map((u) => new Promise<HTMLImageElement>((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error('open')); i.src = u; })));
  const W = 1280, H = 720, each = 3.2, mix = .8, n = pics.length;
  const draw = (g: CanvasRenderingContext2D, k: number, p: number, a: number) => { const i = pics[k % n]; const z = Math.max(W / i.width, H / i.height) * (k % 2 ? 1.2 - .16 * p : 1.04 + .16 * p); const w = i.width * z, h = i.height * z; g.globalAlpha = a; g.drawImage(i, (W - w) / 2 + (k % 3 - 1) * (p - .5) * Math.min(60, w - W), (H - h) * .4, w, h); g.globalAlpha = 1; };
  return record(W, H, n * each, (g, s) => { const k = Math.min(n - 1, Math.floor(s / each)); const t = s - k * each; draw(g, k, (t + mix) / (each + mix), 1); if (t > each - mix) draw(g, k + 1 === n ? 0 : k + 1, (t - each + mix) / (each + mix), (t - each + mix) / mix); }, tell);
}
