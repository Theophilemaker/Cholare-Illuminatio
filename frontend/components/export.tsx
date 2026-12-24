'use client';
import { Download } from 'lucide-react';
import { useTx } from './ui';

/** One list, two files: a real Excel file, and CSV for other programs. `url` ends with .csv and may have a query. */
export function Export({ url, name = '', small, link }: { url: string; name?: string; small?: boolean; link?: boolean }) {
  const tx = useTx(); const more = <span className="sr-only"> ({tx("Download")}{name && `: ${name}`})</span>; const c = link ? 'link inline-block py-1' : `btn-soft${small ? ' btn-sm' : ''}`;
  return <span className="no-print inline-flex flex-wrap items-center gap-x-3 gap-y-2"><a className={c} href={url.replace('.csv', '.xlsx')}>{!link && <Download size={small ? 16 : 17} aria-hidden />}Excel{more}</a><a className={c} href={url}>{!link && <Download size={small ? 16 : 17} aria-hidden />}CSV{more}</a></span>;
}
