'use client';
import { motion } from 'motion/react';
import type { ReactNode } from 'react';
/** Each page of the dashboard comes in softly. */
export default function Template({ children }: { children: ReactNode }) { return <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0, transitionEnd: { transform: 'none' } }} transition={{ duration: 0.28, ease: [0.2, 0.7, 0.2, 1] }}>{children}</motion.div>; }
