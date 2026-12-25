/** Interface words in four languages, in the order English, Kinyarwanda, French, Kiswahili.
 *  A fluent speaker should review each translation. Leaders correct them in the dashboard, under Languages. */
export const LANGS = { en: 'English', rw: 'Kinyarwanda', fr: 'Français', sw: 'Kiswahili' } as const;
export type Lang = keyof typeof LANGS;

const W = {
  home: ['Home', 'Ahabanza', 'Accueil', 'Nyumbani'],
  about: ['About Us', 'Abo turi bo', 'À propos', 'Kuhusu sisi'],
  story: ['Our Story', 'Amateka yacu', 'Notre histoire', 'Hadithi yetu'],
  mission: ['Mission and Vision', "Intego n'icyerekezo", 'Mission et vision', 'Dhamira na maono'],
  history: ['Choir History', 'Amateka ya korali', 'Histoire du chœur', 'Historia ya kwaya'],
  values: ['Motto and Values', "Intero n'indangagaciro", 'Devise et valeurs', 'Kaulimbiu na maadili'],
  choir: ['Our Choir', 'Korali yacu', 'Notre chœur', 'Kwaya yetu'],
  leadership: ['Choir Leadership', 'Ubuyobozi bwa korali', 'Direction du chœur', 'Uongozi wa kwaya'],
  voices: ['Vocal Sections', 'Amajwi ya korali', 'Les voix du chœur', 'Sauti za kwaya'],
  families: ['Choir Families', 'Imiryango ya korali', 'Familles du chœur', 'Familia za kwaya'],
  membership: ['Membership', 'Ubunyamuryango', 'Adhésion', 'Uanachama'],
  join: ['Join Our Choir', 'Injira muri korali', 'Rejoindre le chœur', 'Jiunge na kwaya'],
  activities: ['Activities', 'Ibikorwa', 'Activités', 'Shughuli'],
  rehearsals: ['Rehearsals', 'Imyitozo', 'Répétitions', 'Mazoezi'],
  events: ['Events', 'Ibirori', 'Événements', 'Matukio'],
  special: ['Special Events', 'Ibirori byihariye', 'Événements spéciaux', 'Matukio maalumu'],
  performances: ['Concerts and Performances', 'Ibitaramo', 'Concerts et prestations', 'Matamasha na maonyesho'],
  calendar: ['Choir Calendar', 'Ingengabihe ya korali', 'Calendrier du chœur', 'Kalenda ya kwaya'],
  music: ['Music & Resources', "Umuziki n'imfashanyigisho", 'Musique et ressources', 'Muziki na rasilimali'],
  repertoire: ['Song Repertoire', 'Urutonde rw’indirimbo', 'Répertoire', 'Orodha ya nyimbo'],
  library: ['Music Library', 'Isomero ry’umuziki', 'Bibliothèque musicale', 'Maktaba ya muziki'],
  learning: ['Learning Resources', 'Imfashanyigisho', "Ressources d'apprentissage", 'Nyenzo za kujifunzia'],
  development: ['Musical Development', 'Iterambere mu muziki', 'Développement musical', 'Maendeleo ya muziki'],
  media: ['Media', 'Amafoto na videwo', 'Médias', 'Picha na video'],
  gallery: ['Photo Gallery', 'Amafoto', 'Galerie photos', 'Picha'],
  videos: ['Videos', 'Videwo', 'Vidéos', 'Video'],
  news: ['News & Updates', 'Amakuru', 'Actualités', 'Habari'],
  announcements: ['Announcements', 'Amatangazo', 'Annonces', 'Matangazo'],
  latest: ['Latest News', 'Amakuru mashya', 'Dernières nouvelles', 'Habari mpya'],
  achievements: ['Achievements', 'Ibyagezweho', 'Réalisations', 'Mafanikio'],
  alumni: ['Alumni Portal', "Abahoze muri korali", 'Espace anciens', 'Wahitimu'],
  alumniHome: ['Alumni Portal Home', 'Ahabanza h’abahoze muri korali', 'Accueil des anciens', 'Nyumbani kwa wahitimu'],
  directory: ['Alumni Directory', 'Urutonde rw’abahoze muri korali', 'Annuaire des anciens', 'Orodha ya wahitimu'],
  legacy: ['Alumni Legacy', 'Umurage w’abahoze muri korali', 'Héritage des anciens', 'Urithi wa waliokuwa wanachama'],
  stories: ['Alumni Stories & Achievements', 'Inkuru n’ibyagezweho', 'Parcours et réussites', 'Hadithi na mafanikio'],
  reunions: ['Alumni Events & Reunions', 'Ibirori n’amahuriro', 'Rencontres des anciens', 'Matukio na mikutano'],
  mentorship: ['Alumni Mentorship', 'Ubujyanama', 'Mentorat', 'Ushauri'],
  giveBack: ['Give Back to Chorale', 'Shyigikira korali', 'Soutenir la chorale', 'Changia kwaya'],
  alumniRegister: ['Alumni Registration / Update Details', 'Kwiyandikisha / Guhindura umwirondoro', 'Inscription / Mise à jour', 'Kujisajili / Kusasisha taarifa'],
  coordinator: ['Contact Alumni Coordinator', 'Andikira umuhuzabikorwa', 'Contacter le coordinateur', 'Wasiliana na mratibu'],
  contact: ['Contact Us', 'Twandikire', 'Contact', 'Wasiliana nasi'],
  sendMessage: ['Send a Message', 'Ohereza ubutumwa', 'Envoyer un message', 'Tuma ujumbe'],
  office: ['Office Location and Map', 'Aho ibiro biri n’ikarita', 'Bureau et plan d’accès', 'Mahali pa ofisi na ramani'],
  heritage: ['Sacred Music Heritage', 'Umurage w’umuziki mutagatifu', 'Patrimoine sacré', 'Urithi wa muziki mtakatifu'],
  network: ['International Network', 'Korali dufatanya', 'Réseau international', 'Mtandao wa kimataifa'],
  global: ['Global Virtual Choir', 'Korali yo kuri interineti', 'Chœur virtuel mondial', 'Kwaya ya mtandaoni'],
  research: ['Music Research', 'Ubushakashatsi ku muziki', 'Recherche musicale', 'Utafiti wa muziki'],
  languages: ['Performance Texts', 'Amagambo y’ibitaramo', 'Textes des concerts', 'Maandishi ya matamasha'],
  numbers: ['Our Journey in Numbers', 'Urugendo rwacu mu mibare', 'Notre parcours en chiffres', 'Safari yetu kwa namba'],
  exchange: ['Choir Exchange', 'Guhana ubumenyi n’izindi korali', 'Échanges entre chorales', 'Mabadilishano ya kwaya'],
  signature: ['Signature Concert', 'Igitaramo gikuru cy’umwaka', 'Grand concert annuel', 'Tamasha kuu la mwaka'],
  publications: ['Magazine and Publications', 'Ikinyamakuru n’ibitabo', 'Magazine et publications', 'Jarida na machapisho'],
  sponsors: ['Support Our Choir', 'Shyigikira korali yacu', 'Soutenir notre chorale', 'Saidia kwaya yetu'],
  service: ['Service to others', 'Gufasha abandi', 'Service aux autres', 'Huduma kwa wengine'],
  live: ['Livestream', 'Imbonankubone', 'En direct', 'Matangazo ya moja kwa moja'],
  login: ['Member Login', 'Injira', 'Connexion', 'Ingia'],
  dashboard: ['My Dashboard', 'Urubuga rwanjye', 'Mon espace', 'Dashibodi yangu'],
  search: ['Search', 'Shakisha', 'Rechercher', 'Tafuta'],
  menu: ['Menu', 'Ibikubiyemo', 'Menu', 'Menyu'],
  upcoming: ['Upcoming Events', 'Ibirori biri imbere', 'Événements à venir', 'Matukio yajayo'],
  viewAll: ['View all', 'Reba byose', 'Tout voir', 'Ona yote'],
  ourMission: ['Our Mission', 'Intego yacu', 'Notre mission', 'Dhamira yetu'],
  ourVision: ['Our Vision', 'Icyerekezo cyacu', 'Notre vision', 'Maono yetu'],
  quick: ['Quick Links', 'Aho wakwihutira', 'Liens rapides', 'Viungo vya haraka'],
  services: ['Our Services', 'Serivisi zacu', 'Nos services', 'Huduma zetu'],
  resources: ['Resources', 'Ibikoresho', 'Ressources', 'Rasilimali'],
  connected: ['Stay Connected', 'Komeza kutugeraho', 'Restons en contact', 'Endelea kuwasiliana'],
  message: ['Message Us', 'Twohereze ubutumwa', 'Écrivez-nous', 'Tutumie ujumbe'],
  subscribe: ['Subscribe', 'Iyandikishe', "S'abonner", 'Jisajili'],
  yourEmail: ['Your email address', 'Imeri yawe', 'Votre adresse e-mail', 'Barua pepe yako'],
  install: ['Install App', 'Shyiramo porogaramu', "Installer l'application", 'Sakinisha programu'],
  documents: ['Documents', 'Inyandiko za korali', 'Documents', 'Nyaraka'],
  guestbook: ['Guestbook', 'Igitabo cy’abashyitsi', 'Livre d’or', 'Kitabu cha wageni'],
  faq: ['FAQ', 'Ibibazo bikunze kubazwa', 'FAQ', 'Maswali ya kawaida'],
  help: ['Help Centre', 'Ubufasha', "Centre d'aide", 'Kituo cha msaada'],
  privacy: ['Privacy Policy', 'Politiki y’ibanga', 'Confidentialité', 'Sera ya faragha'],
  terms: ['Terms and Conditions', 'Amategeko n’amabwiriza', 'Conditions générales', 'Sheria na masharti'],
  sitemap: ['Sitemap', 'Ikarita y’urubuga', 'Plan du site', 'Ramani ya tovuti'],
  email: ['Email Address', 'Imeri', 'Adresse e-mail', 'Barua pepe'],
  password: ['Password', 'Ijambo ry’ibanga', 'Mot de passe', 'Nenosiri'],
  confirm: ['Confirm Password', 'Emeza ijambo ry’ibanga', 'Confirmer le mot de passe', 'Thibitisha nenosiri'],
  fullName: ['Full Name', 'Amazina yombi', 'Nom complet', 'Jina kamili'],
  phone: ['Phone Number', 'Nimero ya telefone', 'Téléphone', 'Nambari ya simu'],
  remember: ['Remember me', 'Nyibuka', 'Se souvenir de moi', 'Nikumbuke'],
  forgot: ['Forgot password?', 'Wibagiwe ijambo ry’ibanga?', 'Mot de passe oublié ?', 'Umesahau nenosiri?'],
  signIn: ['Sign In', 'Injira', 'Se connecter', 'Ingia'],
  createAccount: ['Create My Account', 'Fungura konti', 'Créer mon compte', 'Fungua akaunti'],
  orWith: ['or continue with', 'cyangwa ukoreshe', 'ou continuer avec', 'au endelea na'],
  noAccount: ["Don't have an account?", 'Nta konti ufite?', 'Pas encore de compte ?', 'Huna akaunti?'],
  registerNow: ['Register Now', 'Iyandikishe', "S'inscrire", 'Jisajili sasa'],
  haveAccount: ['Already have an account?', 'Usanzwe ufite konti?', 'Déjà un compte ?', 'Tayari una akaunti?'],
} as const;
export type Word = keyof typeof W;
const order: Lang[] = ['en', 'rw', 'fr', 'sw'];
export const translate = (lang: Lang) => (k: Word) => W[k][order.indexOf(lang)] || W[k][0];
export const asLang = (v?: string): Lang => (v && v in LANGS ? (v as Lang) : 'en');

/* ---------- all other interface texts: the English sentence is the key ---------- */
export type Words = Record<string, string>;
export type Tx = ((en: string, ...values: unknown[]) => string) & { lang: Lang };
/** Messages from the server that carry a name or a number inside. */
const PATTERNS = ['{0} is waiting for review.', "Today is {0}'s birthday", 'Happy birthday, {0}!', 'You are responsible for decision {0}', 'You joined the committee {0}', 'Written by {0}', 'From {0}', 'Due {0}', 'The AI service is not available. {0}',
  'This picture is too large. The longest side can be {0} pixels.', 'You cannot give the role {0}, because it can do more than you can.', '{0} sign-in is not set up yet.', '{0} waiting', 'Show: {0}', 'This can be {0} at most.', '{0} was approved', 'Birthday wish from {0}', '{0} was returned', '{0} was voided', 'Too many people: {0}', 'Nobody has the role {0}, so nobody could decide.', 'YouTube answered with error {0}.']
  .map((en) => [en, new RegExp('^' + en.split('{0}').map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('(.+)') + '$', 's')] as const);

export function makeTx(lang: Lang, words: Words): Tx {
  const lookup = (en: string) => {
    if (lang === 'en' || words[en]) return words[en] ?? en;
    for (const [k, re] of PATTERNS) {
      const m = re.exec(en);
      if (m && words[k]) return words[k].replace('{0}', () => words[m[1]] ?? m[1]);
    }
    return en;
  };
  const f = (en: string, ...v: unknown[]) => {
    const s = typeof en === 'string' ? lookup(en) : en;
    return v.length ? s.replace(/\{(\d)\}/g, (_, i) => String(v[+i] ?? '')) : s;
  };
  return Object.assign(f, { lang });
}
const LOAD: Record<string, () => Promise<{ default: unknown }>> = { fr: () => import('./locales/fr.json'), rw: () => import('./locales/rw.json'), sw: () => import('./locales/sw.json') };
export const loadWords = async (lang: string): Promise<Words> => (LOAD[lang] ? ((await LOAD[lang]()).default as Words) : {});
