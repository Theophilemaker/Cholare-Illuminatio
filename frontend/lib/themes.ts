/** Themes a visitor can choose. The colours are in app/globals.css. */
export const THEMES = [['light', 'Light'], ['dark', 'Dark'], ['candle', 'Candlelight'], ['contrast', 'High contrast'], ['auto', 'Same as my device']] as const;
export type Theme = (typeof THEMES)[number][0];
export const asTheme = (v: string | undefined, standard: string): Theme => (THEMES.some(([k]) => k === v) ? v : standard) as Theme;

/** Brand colours for the seasons of the Church year. Every pair is a dark colour with a bright one, so texts stay readable. */
export const SEASONS: [name: string, dark: string, bright: string][] = [
  ['Illuminatio', '#071C46', '#F5B51B'], ['Advent', '#2E1A47', '#E8B4D0'], ['Christmas', '#0B3D2E', '#F2C14E'], ['Lent', '#3B1547', '#D9C2F0'], ['Easter', '#0A3A5C', '#FFD966'], ['Pentecost', '#6B1010', '#FFC857'], ['Ordinary Time', '#1B4332', '#D8C46A'],
];

/** Text sizes in percent. */
export const SIZES = [90, 100, 112, 125, 150] as const;
export const asSize = (v: string | undefined): number => (SIZES.some((s) => String(s) === v) ? Number(v) : 100);
