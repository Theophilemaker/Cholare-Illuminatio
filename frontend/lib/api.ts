'use client';

export class ApiError extends Error {
  constructor(message: string, public status: number, public field = '', public code = '') { super(message); }
}

async function handle(r: Response) {
  const d = await r.json().catch(() => null);
  if (!r.ok) throw new ApiError(d?.message || 'The server did not answer. Please try again.', r.status, d?.field, d?.code);
  return d;
}

export async function api<T = any>(path: string, method = 'GET', body?: unknown): Promise<T> {
  let r: Response;
  try {
    r = await fetch('/api' + path, {
      method, credentials: 'same-origin', cache: 'no-store',
      headers: { ...(method !== 'GET' ? { 'X-CIMS-Request': '1' } : {}), ...(body instanceof Blob ? { 'Content-Type': 'application/octet-stream' } : body !== undefined && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}) },
      body: body === undefined ? undefined : body instanceof FormData || body instanceof Blob ? body : JSON.stringify(body),
    });
  } catch { throw new ApiError('No connection. Check your internet and try again.', 0); }
  return handle(r);
}

/** Saves a file that the server makes from a choice on the page. */
export async function download(path: string, body: unknown, name: string) {
  const r = await fetch('/api' + path, { method: 'POST', credentials: 'same-origin', headers: { 'X-CIMS-Request': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).catch(() => { throw new ApiError('No connection. Check your internet and try again.', 0); });
  if (!r.ok) await handle(r);
  const url = URL.createObjectURL(await r.blob()); const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 10000);
}

/** Phones take very large photos. Shrink them in the browser so the upload is fast and under the 4 MB limit. */
export async function shrink(file: File): Promise<File> {
  if (file.size < 1_500_000 || !file.type.startsWith('image/')) return file;
  try {
    const bmp = await createImageBitmap(file);
    const k = Math.min(1, 2600 / Math.max(bmp.width, bmp.height));
    const c = document.createElement('canvas');
    c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
    c.getContext('2d')!.drawImage(bmp, 0, 0, c.width, c.height);
    const blob = await new Promise<Blob | null>((ok) => c.toBlob(ok, 'image/webp', 0.88));
    return blob && blob.size < file.size ? new File([blob], file.name.replace(/\.\w+$/, '') + (blob.type === 'image/webp' ? '.webp' : '.png'), { type: blob.type }) : file;
  } catch { return file; }
}
