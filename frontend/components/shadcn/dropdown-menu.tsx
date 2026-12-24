'use client';
import * as React from 'react';
import { DropdownMenu as P } from 'radix-ui';
import { Check } from 'lucide-react';
import { cn } from '@/lib/utils';

export const DropdownMenu = P.Root;
export const DropdownMenuTrigger = P.Trigger;
export const DropdownMenuRadioGroup = P.RadioGroup;
export function DropdownMenuContent({ className, sideOffset = 8, ...p }: React.ComponentProps<typeof P.Content>) {
  return <P.Portal><P.Content sideOffset={sideOffset} collisionPadding={8} className={cn('pop z-[70] max-h-[min(34rem,var(--radix-dropdown-menu-content-available-height))] min-w-56 overflow-y-auto rounded-xl border border-line bg-card p-1.5 text-ink shadow-[0_16px_40px_rgb(3_10_26/.25)]', className)} {...p} /></P.Portal>;
}
const item = 'relative flex min-h-10 cursor-pointer select-none items-center gap-2.5 rounded-lg px-3 py-2 text-[.9375rem] outline-none data-[highlighted]:bg-tint data-[disabled]:opacity-50';
export const DropdownMenuItem = ({ className, ...p }: React.ComponentProps<typeof P.Item>) => <P.Item className={cn(item, className)} {...p} />;
export const DropdownMenuRadioItem = ({ className, children, ...p }: React.ComponentProps<typeof P.RadioItem>) => <P.RadioItem className={cn(item, 'pr-9', className)} {...p}>{children}<P.ItemIndicator className="absolute right-3"><Check size={16} aria-hidden /></P.ItemIndicator></P.RadioItem>;
export const DropdownMenuLabel = ({ className, ...p }: React.ComponentProps<typeof P.Label>) => <P.Label className={cn('px-3 pb-1 pt-2 text-sm font-semibold text-muted', className)} {...p} />;
export const DropdownMenuSeparator = () => <P.Separator className="my-1.5 h-px bg-line" />;
