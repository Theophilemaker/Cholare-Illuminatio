'use client';
import { animate, motion, useReducedMotion } from 'motion/react';
import { useEffect, useRef, type ReactNode } from 'react';
import { useLook } from './theme';

const ease = [0.2, 0.7, 0.2, 1] as const;
export const useCalm = () => { const os = useReducedMotion(); return useLook().look.motion === 'reduced' || !!os; };

/** Cards that come in one after the other. The whole group is ready in less than half a second. */
export const Stagger = ({ children, className }: { children: ReactNode; className?: string }) => <motion.div className={className} initial="off" animate="on" variants={{ on: { transition: { staggerChildren: 0.05 } } }}>{children}</motion.div>;
export const Rise = ({ children, className }: { children: ReactNode; className?: string }) => <motion.div className={className} variants={{ off: { opacity: 0, y: 10 }, on: { opacity: 1, y: 0 } }} transition={{ duration: 0.3, ease }}>{children}</motion.div>;

/** A number that counts up once. Screen readers get the final number at once. */
export function Count({ to, suffix = '' }: { to: number; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null); const calm = useCalm(); const last = useRef(0);
  useEffect(() => { const el = ref.current!; if (calm) { el.textContent = `${to}${suffix}`; return; } const c = animate(last.current, to, { duration: 0.9, ease: 'easeOut', onUpdate: (v) => { el.textContent = `${Math.round(v)}${suffix}`; } }); last.current = to; return () => c.stop(); }, [to, suffix, calm]);
  return <><span ref={ref} aria-hidden className="tabular-nums">{calm ? to : 0}{suffix}</span><span className="sr-only">{to}{suffix}</span></>;
}
export function Bar({ value, className = 'bg-gold', label }: { value: number; className?: string; label?: string }) {
  return <div className="h-2.5 overflow-hidden rounded-full bg-tint" role="progressbar" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={100}><motion.div className={`h-full rounded-full ${className}`} initial={{ width: 0 }} animate={{ width: `${value}%` }} transition={{ duration: 0.7, ease }} /></div>;
}
