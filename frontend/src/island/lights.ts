import { TOWN_POINTS } from "./towns";

export type Light<E = any> = { key: string; name: string; town: boolean; lat: number; lon: number; events: E[] };

const K = Math.cos((40 * Math.PI) / 180);

/** Events without a checked address carry made-up coordinates in Alghero: they stay in the list, not on the island. */
export function hasPlace(e: any): boolean {
  if (e.latitude == null || e.longitude == null) return false;
  const a = e.address_complete || "";
  if (/da verificare/i.test(a)) return false;
  return !(Math.abs(e.latitude - 40.558) < 1e-6 && Math.abs(e.longitude - 8.318) < 1e-6 && !/lghero/.test(a));
}

export function townOf(e: any): string | null {
  let best = 0.004, name: string | null = null;
  for (const [n, la, lo] of TOWN_POINTS) {
    const d = (la - e.latitude) ** 2 + ((lo - e.longitude) * K) ** 2;
    if (d < best) { best = d; name = n; }
  }
  return name;
}

/** One light for each town, with its events. */
export function toLights<E = any>(events: E[]): Light<E>[] {
  const m = new Map<string, Light<E>>();
  for (const e of events as any[]) {
    if (!hasPlace(e)) continue;
    const town = townOf(e);
    const key = town || `${e.latitude.toFixed(2)},${e.longitude.toFixed(2)}`;
    let l = m.get(key);
    if (!l) { l = { key, name: town || e.location_name, town: !!town, lat: 0, lon: 0, events: [] }; m.set(key, l); }
    l.events.push(e); l.lat += e.latitude; l.lon += e.longitude;
  }
  for (const l of m.values()) { l.lat /= l.events.length; l.lon /= l.events.length; }
  return [...m.values()];
}
