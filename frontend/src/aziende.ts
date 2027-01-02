// The businesses of Lumi. One file for the web app and for the site (sito/aziende.py): src/data/aziende.json.
// On the map a business is not a dot but a line: it joins the places where it works. When it is touched it lights up and reaches the events around.
// "events": ids of events the business takes part in, wherever they are. The texts are in Italian only until the owner approves the translations.
import list from "./data/aziende.json";
import ideas from "./data/proposte.json";

export type BizPlace = { name: string; text: string; lat: number; lon: number; base?: boolean; area?: boolean };   // area: a whole area it goes to, not a place of its own: the events there are not "around"
export type Business = {
  id: string; name: string; kind: string; town: string; summary: string; about: string[];
  offers: { name: string; text: string }[]; places: BizPlace[]; towns: string[][]; events: string[];
  phone: string; email: string; website: string; more: string[][]; photos: string[][]; services: string[]; grow: string[]; instagram: string; facebook: string;
  cin?: string;   // national code of who rents rooms, to be shown in the card
};
type Placed = { id: string; latitude: number; longitude: number; start_datetime: string };

export const BUSINESSES = list as unknown as Business[];
/** What they offer, as filters. The names are in i18n.ts (biz_<service>) and in sito/aziende.py. */
export const SERVICES = ["sport", "mare", "artigianato", "ospitalita", "lavoro"].filter((s) => BUSINESSES.some((b) => b.services.includes(s)));
export const businessOf = (id?: string) => BUSINESSES.find((b) => b.id === id);

/** Things Lumi proposes to do together: not events yet. When the businesses confirm a date, the event is published, its id goes in "events" of both and the proposal leaves proposte.json. */
export const ideasOf = (id: string) => ideas.filter((x) => x.businesses.includes(id));

/** Pairs of businesses (places in BUSINESSES) with a proposal or an event in common. */
export const TIES: [number, number][] = BUSINESSES.flatMap((a, i) => BUSINESSES.slice(i + 1).flatMap((b, n): [number, number][] =>
  (ideas.some((x) => x.businesses.includes(a.id) && x.businesses.includes(b.id)) || a.events.some((e) => b.events.includes(e)) ? [[i, i + 1 + n]] : [])));

const NEAR_KM = 6;

function km(aLat: number, aLon: number, bLat: number, bLon: number) {
  const r = Math.PI / 180, x = (bLon - aLon) * r * Math.cos(((aLat + bLat) / 2) * r), y = (bLat - aLat) * r;
  return Math.hypot(x, y) * 6371;
}

/** The points of the dash on the maps. Who works in one place has a short dash there, until it joins others. */
export const lineOf = (b: Business): { lat: number; lon: number }[] =>
  b.places.length > 1 ? b.places : [{ lat: b.places[0].lat - 0.002, lon: b.places[0].lon - 0.012 }, { lat: b.places[0].lat + 0.002, lon: b.places[0].lon + 0.012 }];

/** The place of the business closest to a point. */
export function closestPlace(b: Business, lat: number, lon: number) {
  return b.places.filter((p) => !p.area).map((p) => ({ p, d: km(p.lat, p.lon, lat, lon) })).sort((x, y) => x.d - y.d)[0];
}

/** Its own events first, then the ones a few kilometres from its places, by date. */
export function eventsAround<T extends Placed>(b: Business, events: T[]): T[] {
  return events
    .filter((e) => b.events.includes(e.id) || (e.latitude != null && e.longitude != null && closestPlace(b, e.latitude, e.longitude).d <= NEAR_KM))
    .sort((x, y) => Number(b.events.includes(y.id)) - Number(b.events.includes(x.id)) || x.start_datetime.localeCompare(y.start_datetime));
}
