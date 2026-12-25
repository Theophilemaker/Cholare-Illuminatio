import Markdown from 'react-markdown';

export type Part = { title: string; body: string; facts?: string };
/** The parts of an official document, for members and for visitors. */
export const PaperText = ({ parts, lang }: { parts: Part[]; lang?: string }) => <div lang={lang} className="min-w-0 space-y-9">{parts.map((s, i) => <section key={i} id={`part-${i + 1}`} className="scroll-mt-28"><h2 className="mb-2 text-2xl">{i + 1}. {s.title}</h2><div className="prose"><Markdown components={{ h1: 'h3', h2: 'h3' }}>{[s.body, s.facts].filter(Boolean).join('\n\n')}</Markdown></div></section>)}</div>;
