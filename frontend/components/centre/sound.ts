'use client';
export type Sound = { seconds: number; peak: number; loud: number; floor: number; clipped: number; wave: number[] };
const db = (v: number) => Math.max(-120, Math.round(20 * Math.log10(Math.max(v, 1e-6)) * 10) / 10);
/** Measures a recording in the browser: length, loudest point, average level, quiet parts and distortion. The sound does not leave the phone for this. */
export async function measure(file: Blob): Promise<Sound | null> {
  try {
    const ctx = new AudioContext(); const b = await ctx.decodeAudioData(await file.arrayBuffer()); await ctx.close(); const d = b.getChannelData(0); const step = Math.floor(b.sampleRate * 0.05); let peak = 0, sum = 0, clipped = 0; const parts: number[] = [];
    for (let i = 0; i < d.length; i += step) { let s = 0; const end = Math.min(i + step, d.length); for (let j = i; j < end; j++) { const v = Math.abs(d[j]); if (v > peak) peak = v; if (v >= 0.999) clipped++; s += v * v; } sum += s; parts.push(Math.sqrt(s / Math.max(end - i, 1))); }
    const quiet = [...parts].sort((x, y) => x - y)[Math.floor(parts.length / 10)] ?? 0; const wave: number[] = []; const n = Math.min(160, parts.length); for (let i = 0; i < n; i++) wave.push(Math.round(Math.max(...parts.slice(Math.floor((i * parts.length) / n), Math.max(Math.floor(((i + 1) * parts.length) / n), Math.floor((i * parts.length) / n) + 1))) * 1000) / 1000);
    return { seconds: Math.round(b.duration * 10) / 10, peak: Math.min(6, db(peak)), loud: Math.min(6, db(Math.sqrt(sum / Math.max(d.length, 1)))), floor: Math.min(6, db(quiet)), clipped, wave };
  } catch { return null; }
}
/** Plain advice from fixed limits. A person listens and decides. */
export function advice(s: Sound): [string, 'good' | 'warn'][] {
  const a: [string, 'good' | 'warn'][] = [];
  if (s.clipped > 20) a.push(['The sound is distorted. Record again, a little farther from the microphone.', 'warn']); if (s.loud < -34) a.push(['The recording is very quiet. Sing closer to the microphone.', 'warn']);
  if (s.floor > -42 && s.loud - s.floor < 14) a.push(['There is noise in the background. Choose a quiet room.', 'warn']); if (!a.length) a.push(['The level is good. Now a person should listen.', 'good']); return a;
}
