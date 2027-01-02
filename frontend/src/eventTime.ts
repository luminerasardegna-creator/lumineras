// Day + time helpers shared by "publish an event" and "edit event".
export type When = { date: string; time: string; allDay: boolean; endDate: string | null };

// Everything happens in Sardinia: days and times are always the Italian ones, also for who looks from another country.
export const ROME = { timeZone: "Europe/Rome" } as const;
export const localeOf = (lang: string) => (({ en: "en-GB", de: "de-DE", fr: "fr-FR", es: "es-ES" }) as Record<string, string>)[lang] || "it-IT";
export const upFirst = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
/** "12,50 €", or "12 €". */
export const priceText = (price: number, lang: string) => Number(price).toLocaleString(localeOf(lang), { style: "currency", currency: "EUR", minimumFractionDigits: price % 1 ? 2 : 0 });
/** "2027-01-02" in Italy. */
export const romeDay = (d: string | Date) => new Date(d).toLocaleDateString("en-CA", { year: "numeric", month: "2-digit", day: "2-digit", ...ROME });
/** "21:30" in Italy. */
export const romeTime = (d: string | Date) => new Date(d).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", ...ROME });
/** The moment when it is that day and time in Italy. */
export function romeDate(day: string, hhmm: string): Date {
  const want = Date.parse(`${day}T${hhmm}:00Z`);
  const shift = (ms: number) => Date.parse(`${romeDay(new Date(ms))}T${romeTime(new Date(ms))}:00Z`) - ms;
  const first = want - shift(want);
  return new Date(want - shift(first));
}

// Events whose time is unknown are saved at midnight: show the day only, not "00:00".
export function hasTime(iso: string): boolean {
  return romeTime(iso) !== "00:00";
}

/** Last day of the event; a night out that ends before 6 is still one evening. */
export function lastDay(start: string, end?: string | null): string {
  const a = romeDay(start), b = end ? romeDay(new Date(Date.parse(end) - 6 * 3600000)) : a;
  return b > a ? b : a;
}

/** "sabato 2 gennaio", or "dal 2 al 7 gennaio" for an event of more days. */
export function daysText(start: string, end: string | null | undefined, lang: string): string {
  const loc = localeOf(lang), a = romeDay(start), b = lastDay(start, end);
  const say = (iso: string, o: Intl.DateTimeFormatOptions) => new Date(`${iso}T12:00:00Z`).toLocaleDateString(loc, { ...o, timeZone: "UTC" });
  if (a === b) return say(a, { weekday: "long", day: "numeric", month: "long" });
  const n = Number(a.slice(8)), to = say(b, { day: "numeric", month: "long" });
  const from = a.slice(0, 7) === b.slice(0, 7) ? (lang === "de" ? `${n}.` : lang === "fr" && n === 1 ? "1er" : String(n)) : say(a, { day: "numeric", month: "long" });
  const ell = (iso: string) => [1, 8, 11].includes(Number(iso.slice(8)));
  if (lang === "en") return `${from} to ${to}`;
  if (lang === "de") return `${from} bis ${to}`;
  if (lang === "fr") return `du ${from} au ${to}`;
  if (lang === "es") return `del ${from} al ${to}`;
  return `${ell(a) ? "dall’" : "dal "}${from} ${ell(b) ? "all’" : "al "}${to}`;
}

// Accepts 21, 21:30, 21.30, 9:05 -> "HH:MM"; null when it is not a valid time.
export function parseTime(text: string): string | null {
  const m = text.trim().match(/^(\d{1,2})(?:[:.,](\d{2}))?$/);
  if (!m) return null;
  const h = Number(m[1]), min = Number(m[2] || 0);
  if (h > 23 || min > 59) return null;
  return `${String(h).padStart(2, "0")}:${String(min).padStart(2, "0")}`;
}

// Start of the event; null when the time is missing or wrong. All-day events start at 10:00.
export function startOf(w: When): Date | null {
  const hhmm = w.allDay ? "10:00" : parseTime(w.time);
  return hhmm ? romeDate(w.date, hhmm) : null;
}

// Last day included, only for events longer than one day.
export function endOf(w: When): Date | null {
  return w.endDate && w.endDate > w.date ? romeDate(w.endDate, "23:59") : null;
}

export function presetOf(w: When): string {
  if (w.allDay) return "tutto_il_giorno";
  const h = Number((parseTime(w.time) || "21:00").slice(0, 2));
  if (h < 13) return "mattina";
  if (h < 18) return "pomeriggio";
  return h < 20 ? "aperitivo" : "sera";
}
