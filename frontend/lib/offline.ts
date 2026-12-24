'use client';
import { api } from './api';

/** The private copy on this phone. Everything is encrypted with a key that this browser made and that cannot be read out again.
    It protects against somebody who copies the files of the phone, not against somebody who uses the open phone. */
export type Waiting = { id: string; kind: 'reply' | 'practice' | 'attendance' | 'absence' | 'draft'; title: string; made_at: string; data: any; base?: any; force?: boolean; state?: 'waiting' | 'conflict' | 'failed'; message?: string; server?: any; people?: { id: string; name: string; server: string | null; mine: string }[]; mine?: any };
type Meta = { user: string; at?: string; sent?: string };
const NAME = 'cims-offline';
const open = () => new Promise<IDBDatabase>((ok, no) => { const r = indexedDB.open(NAME, 1); r.onupgradeneeded = () => { for (const s of ['keys', 'meta', 'data', 'queue', 'files']) r.result.createObjectStore(s); }; r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
async function run<T>(store: string, mode: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> { const db = await open(); try { return await new Promise<T>((ok, no) => { const t = db.transaction(store, mode); const r = f(t.objectStore(store)); t.oncomplete = () => ok(r.result); t.onerror = () => no(t.error); t.onabort = () => no(t.error); }); } finally { db.close(); } }
async function key() { const k = await run<CryptoKey | undefined>('keys', 'readonly', (s) => s.get('k')); if (k) return k; const n = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']); await run('keys', 'readwrite', (s) => s.put(n, 'k')); return n; }
type Box = { iv: Uint8Array<ArrayBuffer>; body: ArrayBuffer };
async function seal(b: BufferSource): Promise<Box> { const iv = crypto.getRandomValues(new Uint8Array(12)); return { iv, body: await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, await key(), b) }; }
const unseal = async (x: Box) => crypto.subtle.decrypt({ name: 'AES-GCM', iv: x.iv }, await key(), x.body);
const put = async (store: string, id: string, v: unknown) => { const x = await seal(new TextEncoder().encode(JSON.stringify(v))); await run(store, 'readwrite', (s) => s.put(x, id)); };
const get = async <T,>(store: string, id: string): Promise<T | null> => { const x = await run<Box | undefined>(store, 'readonly', (s) => s.get(id)); return x ? JSON.parse(new TextDecoder().decode(await unseal(x))) : null; };

export const able = () => typeof indexedDB !== 'undefined' && !!globalThis.crypto?.subtle && 'serviceWorker' in navigator;
export const meta = async () => { try { return (await run<Meta | undefined>('meta', 'readonly', (s) => s.get('m'))) ?? null; } catch { return null; } };
const setMeta = async (p: Partial<Meta>) => { const m = { ...((await meta()) ?? {}), ...p } as Meta; await run('meta', 'readwrite', (s) => s.put(m, 'm')); return m; };
export const bundle = () => get<any>('data', 'bundle');

/** The words of the offline page and its scripts, in the language of today. */
export async function keepPage(): Promise<boolean> { const w = (await navigator.serviceWorker.ready).active; if (!w) return false; return new Promise((ok) => { const c = new MessageChannel(); const t = setTimeout(() => ok(false), 25000); c.port1.onmessage = (e) => { clearTimeout(t); ok(e.data === 'ok'); }; w.postMessage('offline-page', [c.port2]); }); }
export async function download(user: string) { const b = await api('/offline/bundle'); await put('data', 'bundle', b); return setMeta({ user, at: b.at }); }

export async function queue(): Promise<Waiting[]> { const ids = await run<IDBValidKey[]>('queue', 'readonly', (s) => s.getAllKeys()); const all = (await Promise.all(ids.map((i) => get<Waiting>('queue', String(i))))).filter(Boolean) as Waiting[]; return all.sort((a, b) => a.made_at.localeCompare(b.made_at)); }
/** One answer for each activity: a new choice takes the place of the one that still waits. */
export async function later(x: Omit<Waiting, 'id' | 'made_at' | 'state'>) { if (x.kind === 'reply' || x.kind === 'attendance') for (const o of await queue()) if (o.kind === x.kind && o.data.event_id === x.data.event_id) { if (x.base === undefined || x.kind === 'attendance') x = { ...x, base: o.base }; await drop(o.id); } const w: Waiting = { ...x, id: crypto.randomUUID(), made_at: new Date().toISOString(), state: 'waiting' }; await put('queue', w.id, w); return w; }
export const drop = (id: string) => run('queue', 'readwrite', (s) => s.delete(id));
export async function again(w: Waiting, force = false) { await put('queue', w.id, { ...w, force: force || w.force, state: 'waiting', message: '' }); }

let busy: Promise<{ done: number; left: number }> | null = null;
/** Sends what waits. What the server refuses stays here with the reason, so nothing gets lost in silence. */
export function sync(): Promise<{ done: number; left: number }> {
  return (busy ??= (async () => { const all = (await queue()).filter((x) => x.state === 'waiting'); let done = 0;
    for (let i = 0; i < all.length; i += 25) { const part = all.slice(i, i + 25); const r = await api<{ items: any[] }>('/offline/sync', 'POST', { items: part.map(({ id, kind, title, made_at, data, base, force }) => ({ id, kind, title, made_at, data, base: base ?? null, force: !!force })) });
      for (const a of r.items) { const w = part.find((x) => x.id === a.id)!; if (a.status === 'done') { await drop(w.id); done++; } else await put('queue', w.id, { ...w, state: a.status, message: a.message, server: a.server, mine: a.mine, people: a.people }); } }
    await setMeta({ sent: new Date().toISOString() }); window.dispatchEvent(new Event('cims-offline')); return { done, left: (await queue()).length }; })().finally(() => { busy = null; }));
}

export async function keepFile(f: { id: string; mime: string }) { const r = await fetch(`/api/music/resources/${f.id}/file`, { credentials: 'same-origin' }); if (!r.ok) throw new Error('The file could not be loaded.'); const x = await seal(await r.arrayBuffer()); await run('files', 'readwrite', (s) => s.put({ ...x, mime: f.mime }, f.id)); }
export const keptFiles = async () => (await run<IDBValidKey[]>('files', 'readonly', (s) => s.getAllKeys())).map(String);
export const dropFile = (id: string) => run('files', 'readwrite', (s) => s.delete(id));
export async function openFile(id: string) { const x = await run<(Box & { mime: string }) | undefined>('files', 'readonly', (s) => s.get(id)); return x ? URL.createObjectURL(new Blob([await unseal(x)], { type: x.mime })) : null; }

/** Everything leaves this phone, also the key. */
export const wipe = () => new Promise<void>((ok) => { if (typeof indexedDB === 'undefined') return ok(); const r = indexedDB.deleteDatabase(NAME); r.onsuccess = r.onerror = r.onblocked = () => ok(); });
export async function space() { try { const e = await navigator.storage.estimate(); return { used: e.usage ?? 0, all: e.quota ?? 0 }; } catch { return null; } }
