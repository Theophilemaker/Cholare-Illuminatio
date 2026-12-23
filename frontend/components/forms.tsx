'use client';
import { useState, type FormEvent, type ReactNode } from 'react';
import { Send } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { Check, Field, Modal, Notice, useT } from './ui';
import Link from 'next/link';

/** Shared behaviour of the public forms: keep what was typed, show the error beside its field, prevent double sending. */
export function useForm(path: string, extra: () => Record<string, unknown> = () => ({})) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<{ field: string; message: string } | null>(null);
  const [done, setDone] = useState<any>(null);
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    setBusy(true); setErr(null);
    try { setDone(await api(path, 'POST', { ...Object.fromEntries(new FormData(form)), ...extra() })); }
    catch (x) { const a = x as ApiError; setErr({ field: a.field, message: a.message }); (form.elements.namedItem(a.field) as HTMLElement | null)?.focus?.(); }
    finally { setBusy(false); }
  };
  const on = (f: string) => (err?.field === f ? err.message : undefined);
  return { busy, err, done, submit, on, general: err && !err.field ? err.message : err?.message };
}
const Trap = () => <input name="website" tabIndex={-1} autoComplete="off" aria-hidden className="absolute left-[-9999px]" />;
const Privacy = () => <>I agree that the choir may use these details to answer me, as described in the <Link href="/privacy" className="link">Privacy Policy</Link>.</>;

export function ContactForm({ kind = 'contact' }: { kind?: 'contact' | 'alumni' }) {
  const [consent, setConsent] = useState(false);
  const f = useForm('/forms/contact', () => ({ consent, kind }));
  if (f.done) return <Notice kind="good">Thank you. Your message was received. Your reference number is <strong>{f.done.reference}</strong>.</Notice>;
  return (
    <form onSubmit={f.submit} className="relative grid gap-4 sm:grid-cols-2">
      <Trap />
      <Field label="Full name" required error={f.on('full_name')}>{(p) => <input {...p} name="full_name" autoComplete="name" className="input" maxLength={120} />}</Field>
      <Field label="Email address" required error={f.on('email')}>{(p) => <input {...p} name="email" type="email" autoComplete="email" className="input" />}</Field>
      <Field label="Phone number (optional)" error={f.on('phone')}>{(p) => <input {...p} name="phone" type="tel" autoComplete="tel" className="input" />}</Field>
      <Field label="Subject" required error={f.on('subject')}>{(p) => <input {...p} name="subject" className="input" maxLength={160} />}</Field>
      <div className="sm:col-span-2"><Field label="Message" required error={f.on('message')}>{(p) => <textarea {...p} name="message" rows={5} className="input" maxLength={5000} />}</Field></div>
      <div className="sm:col-span-2"><Check label={<Privacy />} checked={consent} onChange={setConsent} required error={f.on('consent')} /></div>
      {f.err && !['full_name', 'email', 'phone', 'subject', 'message', 'consent'].includes(f.err.field) && <div className="sm:col-span-2"><Notice kind="bad">{f.general}</Notice></div>}
      <button disabled={f.busy} className="btn-gold sm:justify-self-start"><Send size={18} aria-hidden />{f.busy ? 'Sending…' : 'Send message'}</button>
    </form>
  );
}

export function AlumniForm() {
  const [c, setC] = useState({ consent: false, consent_directory: false, offers_mentorship: false });
  const f = useForm('/forms/alumni', () => c);
  if (f.done) return <Notice kind="good">Thank you. The alumni coordinator will check your details before they appear anywhere.</Notice>;
  const T = (name: string, label: string, props: object = {}, req = false) => <Field label={label} required={req} error={f.on(name)}>{(p) => <input {...p} name={name} className="input" {...props} />}</Field>;
  return (
    <form onSubmit={f.submit} className="relative grid gap-4 sm:grid-cols-2">
      <Trap />
      {T('full_name', 'Full name', { autoComplete: 'name', maxLength: 120 }, true)}{T('email', 'Email address', { type: 'email', autoComplete: 'email' }, true)}
      {T('phone', 'Phone number (optional)', { type: 'tel', autoComplete: 'tel' })}{T('years_active', 'Years in the choir', { placeholder: 'e.g. 2016–2020', maxLength: 40 })}
      <Field label="Choir family">{(p) => <select {...p} name="voice_family" className="input"><option value="">Choose…</option>{['Soprano', 'Alto', 'Tenor', 'Bass'].map((x) => <option key={x}>{x}</option>)}</select>}</Field>
      {T('occupation', 'Work or studies now', { maxLength: 160 })}{T('location', 'City and country', { maxLength: 120 })}
      <div className="sm:col-span-2"><Field label="Your story (optional)" error={f.on('story')}>{(p) => <textarea {...p} name="story" rows={4} className="input" maxLength={4000} />}</Field></div>
      <div className="sm:col-span-2">
        <Check label="Show my name, work and city in the public Alumni Directory. My email and phone stay private." checked={c.consent_directory} onChange={(v) => setC({ ...c, consent_directory: v })} />
        <Check label="I am willing to mentor current members." checked={c.offers_mentorship} onChange={(v) => setC({ ...c, offers_mentorship: v })} />
        <Check label={<Privacy />} checked={c.consent} onChange={(v) => setC({ ...c, consent: v })} required error={f.on('consent')} />
      </div>
      {f.err && <div className="sm:col-span-2"><Notice kind="bad">{f.general}</Notice></div>}
      <button disabled={f.busy} className="btn-gold sm:justify-self-start">{f.busy ? 'Sending…' : 'Send my details'}</button>
    </form>
  );
}

export function EventForm({ id }: { id: string }) {
  const f = useForm(`/forms/events/${id}/register`);
  if (f.done) return <Notice kind="good">You are registered. We look forward to seeing you.</Notice>;
  return (
    <form onSubmit={f.submit} className="relative grid gap-4"><Trap />
      <Field label="Full name" required error={f.on('full_name')}>{(p) => <input {...p} name="full_name" autoComplete="name" className="input" />}</Field>
      <Field label="Email address" required error={f.on('email')}>{(p) => <input {...p} name="email" type="email" autoComplete="email" className="input" />}</Field>
      <Field label="Phone number (optional)" error={f.on('phone')}>{(p) => <input {...p} name="phone" type="tel" autoComplete="tel" className="input" />}</Field>
      {f.err && !f.err.field && <Notice kind="bad">{f.general}</Notice>}
      <button disabled={f.busy} className="btn-gold">{f.busy ? 'Saving…' : 'Register for this event'}</button></form>
  );
}

export function NewsletterForm() {
  const t = useT();
  const f = useForm('/forms/newsletter');
  if (f.done) return <p role="status" className="text-sm font-semibold text-gold">Thank you. You are on the list.</p>;
  return (
    <form onSubmit={f.submit} className="relative"><Trap />
      <div className="flex"><input name="email" type="email" required autoComplete="email" aria-label={t('yourEmail')} placeholder={t('yourEmail')} className="h-11 w-full min-w-0 rounded-l-lg bg-white px-3 text-sm text-[#0b1b3f] placeholder:text-[#52607f]" />
        <button disabled={f.busy} className="h-11 shrink-0 rounded-r-lg bg-gold px-3 text-sm font-bold text-navy">{t('subscribe')}</button></div>
      {f.err && <p role="alert" className="mt-1.5 text-sm text-gold">{f.general}</p>}</form>
  );
}

/** A form that stays hidden until the visitor asks for it. */
export function Reveal({ label, title, children, className = 'btn-gold' }: { label: ReactNode; title: string; children: ReactNode; className?: string }) {
  const [open, setOpen] = useState(false);
  return <><button type="button" className={className} onClick={() => setOpen(true)}>{label}</button><Modal open={open} onClose={() => setOpen(false)} title={title} wide>{children}</Modal></>;
}
