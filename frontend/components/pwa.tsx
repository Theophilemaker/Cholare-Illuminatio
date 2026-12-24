'use client';
import { useEffect, useState } from 'react';
import { CircleCheck, Download } from 'lucide-react';
import { Modal, useSite, useT, useTx } from './ui';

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

export function InstallCard() { const tx = useTx();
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
    <>
      {!inApp && !justInstalled && <button type="button" onClick={install} title={footer.install_text} className="inline-flex min-h-10 items-center gap-1.5 rounded-full bg-gold px-3.5 text-sm font-bold text-navy transition-opacity hover:opacity-90"><Download size={14} aria-hidden />{t('install')}</button>}
      {!inApp && justInstalled && <p role="status" className="flex items-center gap-1.5 text-xs"><CircleCheck size={15} aria-hidden />{tx('CIMS is installed. Open it from your home screen or apps list.')}</p>}
      <Modal open={help} onClose={() => setHelp(false)} title={t('install')}>
        <div className="prose text-left">
          {ios ? <ol><li>{tx('Open this website in')}{' '}<strong>{tx('Safari')}</strong>.</li><li>{tx('Tap the')}{' '}<strong>{tx('Share')}</strong>.</li><li>{tx('Choose')}{' '}<strong>{tx('Add to Home Screen')}</strong>, {tx('then')}{' '}<strong>{tx('Add')}</strong>.</li></ol> : <>
            <p>{tx('Your browser has not offered a direct installation. You can do it from its menu:')}</p>
            <ul><li><strong>{tx('Chrome or Edge on a computer:')}</strong> {tx('choose the install icon at the right side of the address bar.')}</li><li><strong>{tx('Chrome on Android:')}</strong> {tx('open the menu (three dots) and choose')}{' '}<strong>{tx('Install app')}</strong>{' '}{tx('or')}{' '}<strong>{tx('Add to Home screen')}</strong>.</li><li><strong>{tx('iPhone or iPad:')}</strong> {tx('open the site in Safari, tap')}{' '}<strong>{tx('Share')}</strong>, {tx('then')}{' '}<strong>{tx('Add to Home Screen')}</strong>.</li><li><strong>{tx('Firefox on a computer:')}</strong> {tx('use Chrome or Edge to install.')}</li></ul>
            <p>{tx('If CIMS is already installed, open it from your apps list.')}</p></>}
        </div>
      </Modal>
    </>
  );
}
