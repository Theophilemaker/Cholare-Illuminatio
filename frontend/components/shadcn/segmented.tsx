'use client';
import { useId } from 'react';
import { motion } from 'motion/react';
import { RadioGroup as P } from 'radix-ui';
import { cn } from '@/lib/utils';

/** A few choices side by side. The marker slides to the chosen one. */
export function Segmented<T extends string>({ label, value, onChange, options, className }: { label: string; value: T; onChange: (v: T) => void; options: readonly (readonly [T, string])[]; className?: string }) {
  const id = useId();
  return <P.Root aria-label={label} value={value} onValueChange={(v) => onChange(v as T)} className={cn('flex flex-wrap gap-1 rounded-xl border border-line bg-tint p-1', className)}>
    {options.map(([k, l]) => <P.Item key={k} value={k} className={cn('relative min-h-9 min-w-max flex-1 rounded-lg px-3 text-[.9375rem] font-semibold', value === k ? 'text-white' : 'text-ink hover:bg-card')}>
      {value === k && <motion.span layoutId={id} className="absolute inset-0 rounded-lg bg-navy" transition={{ duration: 0.2 }} />}<span className="relative">{l}</span></P.Item>)}</P.Root>;
}
