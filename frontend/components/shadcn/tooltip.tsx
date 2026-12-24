'use client';
import type { ReactNode } from 'react';
import { Tooltip as P } from 'radix-ui';

export const TooltipProvider = P.Provider;
/** A name beside an icon. It does nothing when `text` is empty. */
export function Tip({ text, children, side = 'right' }: { text?: string; children: ReactNode; side?: 'right' | 'bottom' }) {
  return <P.Root open={text ? undefined : false}><P.Trigger asChild>{children}</P.Trigger><P.Portal><P.Content side={side} sideOffset={8} className="pop z-[70] rounded-lg bg-ink px-3 py-1.5 text-sm font-medium text-page">{text}</P.Content></P.Portal></P.Root>;
}
