// Search of the trails: public/sentieri.json, made by scripts/sentieri.py from sardegnasentieri.it (Regione Sardegna).
export type Trail = {
  kind: "s" | "i" | "c"; title: string; code: string; town: string; km: number; up: number; minutes: number; url: string; closed: boolean;
};
type Row = Trail & { inTitle: string[]; inTown: string[]; words: string[] };
type Book = { rows: Row[]; towns: Record<string, [number, number]> };
export type Found = { trails: Trail[]; near: Trail[]; nearName: string };

const SITE = "https://www.sardegnasentieri.it/";

/** "Cala Goloritzé" and "gologone / gollogone" are written in many ways: no accents, no double letters. */
export const plain = (s: string) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
const split = (s: string) => plain(s).replace(/([a-z])\1+/g, "$1").split(" ").filter(Boolean);

// words that say "a trail" or nothing at all, in the five languages of LUMI
const NO_MEANING = new Set(split(
  "sentiero sentieri trekking trek escursione escursioni escursionismo itinerario itinerari percorso percorsi camminata camminate passeggiata passeggiate " +
  "trail trails hike hikes hiking walk walks route routes path paths wanderweg wanderwege wandern wanderung wanderungen weg wege " +
  "sentier sentiers randonnee randonnees itineraire itineraires parcours sendero senderos senderismo ruta rutas excursion excursiones " +
  "di da a ad al alla alle allo del della delle dei degli de il lo la le i gli l d un una in con per tra vicino verso e ed " +
  "the to of in near from and der die das zu nach bei von und du des les en vers pres el los las cerca sardegna sardinia sardinien sardaigne cerdena",
));
const WALKS = new Set(split("cammino cammini pilgrimage pilgerweg camino caminos chemin chemins"));
const SAME: Record<string, string> = {
  waterfall: "cascata", waterfalls: "cascata", cascate: "cascata", wasserfall: "cascata", cascade: "cascata", cascades: "cascata", cascada: "cascata", cascadas: "cascata",
  grotte: "grotta", cave: "grotta", caves: "grotta", hohle: "grotta", hohlen: "grotta", cueva: "grotta", cuevas: "grotta",
  beach: "spiaggia", beaches: "spiaggia", strand: "spiaggia", plage: "spiaggia", playa: "spiaggia", spiagge: "spiaggia",
  nuraghi: "nuraghe", nuraghes: "nuraghe", nuraghen: "nuraghe", miniere: "miniera", mine: "miniera", mines: "miniera", minen: "miniera", mina: "miniera", minas: "miniera",
  foreste: "foresta", bosco: "foresta", boschi: "foresta", forest: "foresta", wald: "foresta", foret: "foresta", bosque: "foresta",
  laghi: "lago", lake: "lago", see: "lago", lac: "lago",
};
const ALIKE = Object.fromEntries(Object.entries(SAME).map(([k, v]) => [split(k)[0], split(v)[0]]));

// well known places without a trail of their own in the official list: the trails around them
const PLACES: Record<string, [number, number]> = {
  "cala goloritze": [40.11, 9.69], "goloritze": [40.11, 9.69], "cala mariolu": [40.12, 9.68], "cala biriola": [40.14, 9.67], "cala biriala": [40.14, 9.67],
  "cala sisine": [40.18, 9.64], "selvaggio blu": [40.1, 9.69], "asinara": [41.0, 8.25], "giara": [39.74, 8.96], "giara di gesturi": [39.74, 8.96],
  "capo caccia": [40.56, 8.17], "porto conte": [40.6, 8.2], "caprera": [41.2, 9.47], "tavolara": [40.9, 9.7], "capo figari": [41.0, 9.63],
  "monte arcosu": [39.17, 8.87], "pan di zucchero": [39.33, 8.4], "porto flavia": [39.34, 8.41], "chia": [38.89, 8.88], "monte arci": [39.78, 8.74],
};

let book: Promise<Book> | null = null;
function load(): Promise<Book> {
  if (!book) {
    book = fetch("/sentieri.json").then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); }).then(toBook);
    book.catch(() => { book = null; });    // a later search tries again
  }
  return book;
}

export function toBook(d: any): Book {
  return {
    towns: d.towns,
    rows: d.items.map(([kind, title, code, town, km, up, minutes, url, closed, words]: any[]) => {
      const number = split(code);
      return {
        kind, title, code, town, km, up, minutes, url: SITE + url + "/", closed: !!closed,
        inTitle: [...split(title), ...number, number.join("")], inTown: split(town), words: split(words),
      };
    }),
  };
}

const starts = (list: string[], q: string) => list.some((w) => w.startsWith(q));
/** One letter wrong, missing or too many (only for words of five letters or more). */
function almost(w: string, q: string): boolean {
  if (q.length < 5 || Math.abs(w.length - q.length) > 1) return false;
  let i = 0;
  while (i < q.length && w[i] === q[i]) i++;
  const a = w.slice(i), b = q.slice(i);
  return a.slice(1) === b.slice(1) || a.slice(1) === b || a === b.slice(1);
}
const km = (a: [number, number], b: [number, number]) => Math.hypot((a[0] - b[0]) * 111, (a[1] - b[1]) * 85);

const NEAR_KM = 25, FEW = 5;

/** The trails for what somebody wrote. `loose` also forgives a mistyped letter and understands "sentieri" alone. */
export function findIn({ rows, towns }: Book, text: string, loose = true): Found {
  const none: Found = { trails: [], near: [], nearName: "" };
  const all = split(text);
  if (!all.length) return none;
  const walks = all.some((w) => WALKS.has(w));
  const asked = all.filter((w) => !NO_MEANING.has(w) && !WALKS.has(w)).map((w) => ALIKE[w] || w);
  const pool = walks && rows.some((r) => r.kind === "c") ? rows.filter((r) => r.kind === "c" || r.words.some((w) => WALKS.has(w))) : rows;
  const isWalkWord = all.every((w) => NO_MEANING.has(w) || WALKS.has(w));
  if (isWalkWord) return { ...none, trails: walks ? pool : rows };

  const search = (from: Row[], hit: (list: string[], q: string) => boolean) => {
    const out: [number, Row][] = [];
    for (const r of from) {
      let score = 0;
      for (const q of asked) {
        if (hit(r.inTitle, q)) score += r.inTitle.includes(q) ? 0 : 1;
        else if (hit(r.inTown, q)) score += r.inTown.includes(q) ? 0 : 2;
        else if (q.length > 2 && hit(r.words, q)) score += 3;
        else { score = -1; break; }
      }
      if (score >= 0) out.push([score, r]);
    }
    return out.sort((a, b) => a[0] - b[0]).map((x) => x[1]);
  };
  let trails = search(pool, starts);
  if (!trails.length && pool !== rows) trails = search(rows, starts);
  if (!trails.length && loose) trails = search(rows, (list, q) => list.some((w) => almost(w, q)));

  // a town or a place with few trails: also those of the towns around it
  let near: Row[] = [], nearName = "";
  if (trails.length < FEW) {
    const key = asked.join(" ");
    const same = (n: string) => split(n).filter((w) => !NO_MEANING.has(w)).join(" ") === key;
    const place = Object.keys(PLACES).find(same), town = Object.keys(towns).find(same);
    const at = place ? PLACES[place] : town ? towns[town] : null;
    if (at) {
      nearName = town && !place ? town : place!.replace(/(^| )(?!di )[a-z]/g, (c) => c.toUpperCase());
      near = rows.filter((r) => towns[r.town] && !trails.includes(r))
        .map((r): [number, Row] => [km(at, towns[r.town]), r]).filter((x) => x[0] <= NEAR_KM).sort((a, b) => a[0] - b[0]).map((x) => x[1]);
    }
  }
  return { trails, near, nearName };
}

export const findTrails = (text: string, loose = true) => load().then((b) => findIn(b, text, loose));

/** "7,8 km · +348 m · 3 h 15 min" */
export function trailFacts(x: Trail, locale: string): string {
  const h = Math.floor(x.minutes / 60), m = x.minutes % 60;
  return [
    x.km ? `${x.km.toLocaleString(locale, { maximumFractionDigits: 1 })} km` : "",
    x.up ? `+${x.up.toLocaleString(locale)} m` : "",
    x.minutes ? [h ? `${h} h` : "", m ? `${m} min` : ""].filter(Boolean).join(" ") : "",
  ].filter(Boolean).join(" · ");
}
