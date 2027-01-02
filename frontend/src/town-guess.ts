import { TOWN_POINTS } from "@/src/island/towns";

const plain = (s: string) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z]/g, "");

/** How many letters to change, add, drop or swap to go from one word to the other. */
function typos(a: string, b: string): number {
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) {
    d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
  }
  return d[a.length][b.length];
}

/** "cagliri" -> Cagliari: up to two towns written almost like the search. */
export function guessTowns(q: string): string[] {
  const w = plain(q);
  if (w.length < 4) return [];
  return TOWN_POINTS.map(([name]) => ({ name, n: typos(w, plain(name)) }))
    .filter((x) => x.n <= (w.length > 6 ? 2 : 1)).sort((a, b) => a.n - b.n).slice(0, 2).map((x) => x.name);
}
