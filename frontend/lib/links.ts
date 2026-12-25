/** People paste a link into the text, and nothing more. Alone on a line it becomes a button, inside a sentence a normal link. */
const NAMES: [RegExp, string][] = [[/(forms\.gle|docs\.google\.com\/forms|\/(info|forms)\/)/, 'Open the form'], [/(youtube\.com|youtu\.be)/, 'Watch the video'], [/(maps\.app\.goo\.gl|google\.[a-z.]+\/maps)/, 'Open the map'], [/(wa\.me|whatsapp\.com)/, 'Open WhatsApp'], [/\/(register|join)\/?$/, 'Join Our Choir']];
export function easyLinks(text: string, tx: (s: string, ...a: any[]) => string) {
  return text.replace(/(?<!\]\(\s*<?)(?<![\w"'<=/[])(?:https?:\/\/|www\.)[^\s<>\])"]*[^\s<>\])".,;:!?]/g, (link: string, at: number) => {
    const url = link.startsWith('www.') ? `https://${link}` : link; let host = ''; try { host = new URL(url).hostname.replace(/^www\./, ''); } catch { return link; }
    const end = text.indexOf('\n', at); const line = text.slice(text.lastIndexOf('\n', at) + 1, end < 0 ? undefined : end).trim(); const alone = line === link;
    const name = NAMES.find(([r]) => r.test(url))?.[1]; const words = name ? tx(name) : alone ? tx('Open {0}', host) : host;
    return `[${words}](<${url}>${alone ? ' "button"' : ''})`; });
}
/** A place needs no link: the map finds it by its name. */
export const mapLink = (url: string, place: string) => url || (place ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(place)}` : '');
