// Day + time helpers shared by "publish an event" and "edit event".
export type When = { date: string; time: string; allDay: boolean; endDate: string | null };

// Events whose time is unknown are saved at midnight: show the day only, not "00:00".
export function hasTime(iso: string): boolean {
  const d = new Date(iso);
  return d.getHours() + d.getMinutes() > 0;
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
  return hhmm ? new Date(`${w.date}T${hhmm}:00`) : null;
}

// Last day included, only for events longer than one day.
export function endOf(w: When): Date | null {
  return w.endDate && w.endDate > w.date ? new Date(`${w.endDate}T23:59:00`) : null;
}

export function presetOf(w: When): string {
  if (w.allDay) return "tutto_il_giorno";
  const h = startOf(w)?.getHours() ?? 21;
  if (h < 13) return "mattina";
  if (h < 18) return "pomeriggio";
  return h < 20 ? "aperitivo" : "sera";
}
