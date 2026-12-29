/** The Instagram caption of a weekly recap. In Italian for everyone, like the pictures it goes with. */
export type CaptionEvent = { title: string; town: string | null; place: string; day: string | null; time: string };
export type CaptionRecap = { zone: string; name: string; kind: string; dates: string; events: CaptionEvent[]; story_tags?: string[][] };

const LIMIT = 2000; // Instagram stops at 2200 characters
const PER_DAY = 4;
const WEEKDAYS = ["Domenica", "Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato"];

const dayLabel = (iso: string | null) => {
  if (!iso) return "Tutta la settimana";
  const [y, m, d] = iso.split("-").map(Number);
  return `${WEEKDAYS[new Date(y, m - 1, d).getDay()]} ${d}`;
};

/** The first events of a day, one for each town before repeating a town. */
function pick(list: CaptionEvent[], n: number) {
  const towns = new Set<string | null>();
  const fresh = list.filter((e) => !towns.has(e.town) && !!towns.add(e.town));
  const chosen = new Set([...fresh, ...list.filter((e) => !fresh.includes(e))].slice(0, n));
  return list.filter((e) => chosen.has(e));
}

/** The profiles to paste on each story: at most ten, more than that looks like spam. */
export function storyTags(recap: CaptionRecap): { picture: number; text: string }[] {
  return (recap.story_tags || [])
    .map((list, i) => ({ picture: i + 1, text: list.slice(0, 10).map((h) => `@${h}`).join(" ") }))
    .filter((x) => x.text);
}

export function recapCaption({ zone, name, kind, dates, events }: CaptionRecap): string {
  const days = [...new Set(events.map((e) => e.day))];
  const line = (e: CaptionEvent) => {
    const where = kind === "comune" ? e.place : e.town || e.place;
    const known = !where || (kind === "comune" ? where === name : e.title.toLowerCase().includes(where.toLowerCase()));
    return `• ${e.time ? `${e.time} ` : ""}${e.title}${known ? "" : ` (${where})`}`;
  };
  // five tags at most: Instagram refuses longer lists
  const tag = zone.replace(/^provincia-/, "").replace(/-/g, "");
  const tags = [...new Set(["luminerasardegna", "sardegna", tag, "eventisardegna", "cosafareinsardegna"])].map((x) => `#${x}`).join(" ");
  const write = (n: number) => [
    `✨ Gli eventi della settimana: ${name}\n🗓️ ${dates} · ${events.length} ${events.length === 1 ? "appuntamento" : "appuntamenti"}`,
    ...days.map((day) => {
      const all = events.filter((e) => e.day === day);
      const some = pick(all, n);
      const left = all.length - some.length;
      return [`📍 ${dayLabel(day)}`, ...some.map(line), ...(left ? [left === 1 ? "+ un altro evento" : `+ altri ${left} eventi`] : [])].join("\n");
    }),
    "👉 Orari, luoghi e tutti gli altri eventi su LUMI: link in bio @luminerasardegna\n💬 Tu dove vai? Tagga chi porti con te!",
    tags,
  ].join("\n\n");
  let n = PER_DAY;
  while (n > 1 && write(n).length > LIMIT) n--;
  return write(n);
}
