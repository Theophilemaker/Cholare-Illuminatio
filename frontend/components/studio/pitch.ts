/** Everything about sound. It runs on the phone; no recording leaves it. */
export const NAMES = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'A♭', 'A', 'B♭', 'B'];
export const noteName = (midi: number) => `${NAMES[((midi % 12) + 12) % 12]}${Math.floor(midi / 12) - 1}`;
export const hertz = (midi: number) => 440 * 2 ** ((midi - 69) / 12);
export const midiOf = (hz: number) => 69 + 12 * Math.log2(hz / 440);
/** How far a sung note is from the wished one, in hundredths of a half step. Another octave counts as the same note. */
export const cents = (hz: number, midi: number) => { const c = (midiOf(hz) - midi) * 100; return c - 1200 * Math.round(c / 1200); };
export const median = (a: number[]) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.floor(s.length / 2)] : null; };

/** The pitch of a short piece of sound (YIN method), or null when it is silent or has no clear pitch. */
export function detect(x: Float32Array, rate: number): number | null {
  const n = Math.floor(x.length / 2); let sum = 0; for (let i = 0; i < x.length; i++) sum += x[i] * x[i];
  if (Math.sqrt(sum / x.length) < 0.008) return null;
  const from = Math.floor(rate / 1100), to = Math.min(n - 1, Math.floor(rate / 65)); const d = new Float32Array(to + 2); let run = 0; d[0] = 1;
  for (let lag = 1; lag <= to + 1 && lag < n; lag++) { let s = 0; for (let i = 0; i < n; i++) { const k = x[i] - x[i + lag]; s += k * k; } run += s; d[lag] = run ? (s * lag) / run : 1; }
  let at = -1; for (let lag = from; lag <= to; lag++) if (d[lag] < 0.15) { while (lag < to && d[lag + 1] < d[lag]) lag++; at = lag; break; }
  if (at < 1) return null;
  const [a, b, c] = [d[at - 1], d[at], d[at + 1]]; const k = a + c - 2 * b; return rate / (at + (k ? (a - c) / (2 * k) : 0));
}
/** A soft tone with a few overtones, so that also small speakers play it. */
export function tone(ctx: AudioContext, midi: number, at: number, seconds: number, volume = 0.22) {
  for (const [k, v] of [[1, 1], [2, 0.35], [3, 0.15]]) { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = hertz(midi) * k; o.connect(g).connect(ctx.destination); g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(volume * v, at + 0.03); g.gain.setValueAtTime(volume * v, at + seconds - 0.08); g.gain.linearRampToValueAtTime(0, at + seconds); o.start(at); o.stop(at + seconds + 0.02); }
}
/** "C4 D4:2 Eb4" becomes [[60,1],[62,2],[63,1]]. */
export function readNotes(text: string): [number, number][] | null {
  const out: [number, number][] = []; const base: Record<string, number> = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  for (const w of text.trim().split(/[\s,]+/).filter(Boolean)) { const m = /^([A-Ga-g])([#b♯♭]?)(\d)(?::(\d+(?:\.\d+)?))?$/.exec(w); if (!m) return null; const midi = base[m[1].toUpperCase()] + (m[2] === '#' || m[2] === '♯' ? 1 : m[2] ? -1 : 0) + (+m[3] + 1) * 12; const beats = m[4] ? +m[4] : 1; if (midi < 36 || midi > 96 || beats <= 0 || beats > 8) return null; out.push([midi, beats]); }
  return out.length && out.length <= 40 ? out : null;
}
export const writeNotes = (n: [number, number][]) => n.map(([m, b]) => `${['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B'][m % 12]}${Math.floor(m / 12) - 1}${b === 1 ? '' : `:${b}`}`).join(' ');

/** When each note began, in thousandths of a second from where it should begin; null when it cannot be measured.
 *  got = [beat, midi]. A delay that is the same for all notes comes from the phone, not from the singer, so it is taken away. */
export function onsets(got: [number, number][], notes: [number, number][], starts: number[], beat: number): (number | null)[] {
  const near = (p: number, m: number) => { const c = (p - m) * 100; return Math.abs(c - 1200 * Math.round(c / 1200)) < 90; };
  const raw = notes.map(([m, l], k) => { const from = starts[k] - Math.min(0.5, (notes[k - 1]?.[1] ?? 1) * 0.5), to = starts[k] + l * 0.75; let last = -9, was = false;
    for (const [b, p] of got) { if (b >= to) break; const hit = near(p, m); if (b < from) { was = hit; last = b; continue; } if (hit && (!was || (b - last) * beat > 0.11)) return (b - starts[k]) * beat * 1000; if (hit && was && k && notes[k - 1][0] === m) { last = b; continue; } was = hit; last = b; }
    return null; });
  const v = raw.filter((x): x is number => x !== null); if (v.length < 2) return raw.map(() => null); const lag = Math.max(-250, Math.min(250, median(v)!)); return raw.map((x) => (x === null ? null : Math.round(x - lag)));
}
