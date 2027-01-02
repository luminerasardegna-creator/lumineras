// "Add to calendar" for the web version of the app (expo-calendar only works in the native app).
// iPhone/iPad: downloads an .ics file that opens straight in Apple Calendar.
// Android and computers: opens Google Calendar with the event already filled in.

type CalEvent = { title: string; start: Date; end: Date; location?: string; details?: string; reminderMinutes?: number[]; allDay?: [string, string] };   // allDay: first and last day, "2027-01-02"

const utc = (d: Date) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
// whole days end, for the calendars, on the day after the last one
const dayAfter = (iso: string) => new Date(Date.parse(`${iso}T12:00:00Z`) + 86400000).toISOString().slice(0, 10);
const esc = (s: string) => (s || "").replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\n/g, "\\n");

// Apple devices get an .ics file, which can carry reminders. Google Calendar links cannot.
export function usesIcsFile(): boolean {
  const ua = ((typeof window !== "undefined" && window.navigator?.userAgent) || "").toLowerCase();
  return /iphone|ipad|ipod|macintosh/.test(ua) && !/android/.test(ua);
}

export function addToCalendarWeb(ev: CalEvent) {
  const days = ev.allDay && [ev.allDay[0], dayAfter(ev.allDay[1])].map((x) => x.replace(/-/g, ""));
  const w: any = typeof window !== "undefined" ? window : null;
  if (!w) return;
  if (usesIcsFile()) {
    const alarms = (ev.reminderMinutes || []).map((m) =>
      ["BEGIN:VALARM", "ACTION:DISPLAY", `DESCRIPTION:${esc(ev.title)}`, `TRIGGER:-PT${m}M`, "END:VALARM"].join("\r\n"));
    const ics = [
      "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//LUMI//Eventi in Sardegna//IT", "BEGIN:VEVENT",
      `UID:${Date.now()}@lumi`, `DTSTAMP:${utc(new Date())}`, ...(days ? [`DTSTART;VALUE=DATE:${days[0]}`, `DTEND;VALUE=DATE:${days[1]}`] : [`DTSTART:${utc(ev.start)}`, `DTEND:${utc(ev.end)}`]),
      `SUMMARY:${esc(ev.title)}`, `LOCATION:${esc(ev.location || "")}`, `DESCRIPTION:${esc(ev.details || "")}`,
      ...alarms, "END:VEVENT", "END:VCALENDAR",
    ].join("\r\n");
    const url = "data:text/calendar;charset=utf-8," + encodeURIComponent(ics);
    const a = w.document.createElement("a");
    a.href = url;
    a.download = "lumi-evento.ics";
    w.document.body.appendChild(a);
    a.click();
    a.remove();
    return;
  }
  const params = new URLSearchParams({
    action: "TEMPLATE",
    text: ev.title,
    dates: days ? days.join("/") : `${utc(ev.start)}/${utc(ev.end)}`,
    location: ev.location || "",
    details: ev.details || "",
    ctz: "Europe/Rome",
  });
  w.open(`https://calendar.google.com/calendar/render?${params.toString()}`, "_blank");
}
