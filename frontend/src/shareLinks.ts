// Same addresses as _short_link in backend/server.py: the name is for people, the characters at the end find what was shared.
const SITE = "https://luminerasardegna.it";

function shortLink(kind: string, title: string, fallback: string, code: string): string {
  const name = title.normalize("NFKD").replace(/[^\x00-\x7f]/g, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || fallback;
  const whole = name.match(/^.{1,40}(?=-|$)/); // long names end at a whole word
  return `${SITE}/${kind}/${whole ? whole[0] : name.slice(0, 40)}-${code}`;
}

export const mesaLink = (mesa: { id: string; restaurant_name: string }): string =>
  shortLink("tavolo", mesa.restaurant_name || "", "sa-mesa", mesa.id.slice(0, 8));

export const eventLink = (ev: { id: string; title_it?: string }): string =>
  /^[0-9a-f]{8}-[0-9a-f]{4}-/.test(ev.id)
    ? shortLink("evento", ev.title_it || "", "lumi", ev.id.slice(0, 8))
    : `${SITE}/evento/${ev.id.replace(/^manual-/, "")}`; // written by hand: its id is already a name

export const itineraryLink = (id: string, city?: string | null): string =>
  shortLink("itinerario", city || "", "sardegna", id.slice(0, 13).replace("-", ""));
