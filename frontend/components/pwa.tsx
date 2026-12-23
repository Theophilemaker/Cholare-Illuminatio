'use client';
import { useEffect, useState } from 'react';
import { CircleCheck, Download } from 'lucide-react';
import { Modal, useSite, useT } from './ui';

type PromptEvent = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };
let saved: PromptEvent | null = null;
const listeners = new Set<() => void>();
const tell = () => listeners.forEach((f) => f());
let justInstalled = false;

/** Mounted once in the root layout, so the browser's install offer is never missed. */
export function PwaBoot() {
  useEffect(() => {
    if ('serviceWorker' in navigator && process.env.NODE_ENV === 'production') navigator.serviceWorker.register('/sw.js');
    const offer = (e: Event) => { e.preventDefault(); saved = e as PromptEvent; tell(); };
    const done = () => { saved = null; justInstalled = true; tell(); };
    window.addEventListener('beforeinstallprompt', offer);
    window.addEventListener('appinstalled', done);
    return () => { window.removeEventListener('beforeinstallprompt', offer); window.removeEventListener('appinstalled', done); };
  }, []);
  return null;
}

export function InstallCard() {
  const { footer } = useSite().site;
  const t = useT();
  const [, redraw] = useState(0);
  const [inApp, setInApp] = useState(false);
  const [help, setHelp] = useState(false);
  const [ios, setIos] = useState(false);
  useEffect(() => {
    const f = () => redraw((n) => n + 1);
    listeners.add(f);
    setInApp(matchMedia('(display-mode: standalone)').matches || (navigator as any).standalone === true);
    setIos(/iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1));
    f();
    return () => { listeners.delete(f); };
  }, []);
  const install = async () => {
    if (!saved) return setHelp(true);
    await saved.prompt();
    await saved.userChoice;
    saved = null; tell();
  };
  return (
    <section aria-label={footer.install_title} className="rounded-xl border-2 border-gold p-4 text-center">
      <h2 className="flex items-center justify-center gap-2 font-sans text-base font-bold text-gold"><Download size={20} className="shrink-0" aria-hidden />{footer.install_title}</h2>
      {inApp || justInstalled ? <p className="mt-3 flex items-center justify-center gap-2 text-sm"><CircleCheck size={18} aria-hidden />{inApp ? 'You are using the CIMS app.' : 'CIMS is installed. Open it from your home screen or apps list.'}</p> : <>
        <p className="my-3 text-sm text-white/85">{footer.install_text}</p>
        <button type="button" onClick={install} className="btn-gold w-full rounded-lg"><Download size={19} aria-hidden />{t('install')}</button></>}
      <Modal open={help} onClose={() => setHelp(false)} title={t('install')}>
        <div className="prose text-left">
          {ios ? <ol><li>Open this website in <strong>Safari</strong>.</li><li>Tap the <strong>Share</strong> button.</li><li>Choose <strong>Add to Home Screen</strong>, then <strong>Add</strong>.</li></ol> : <>
            <p>Your browser has not offered a direct installation. You can do it from its menu:</p>
            <ul><li><strong>Chrome or Edge on a computer:</strong> choose the install icon at the right side of the address bar.</li><li><strong>Chrome on Android:</strong> open the menu (three dots) and choose <strong>Install app</strong> or <strong>Add to Home screen</strong>.</li><li><strong>iPhone or iPad:</strong> open the site in Safari, tap <strong>Share</strong>, then <strong>Add to Home Screen</strong>.</li><li><strong>Firefox on a computer:</strong> use Chrome or Edge to install.</li></ul>
            <p>If CIMS is already installed, open it from your apps list.</p></>}
        </div>
      </Modal>
    </section>
  );
}
