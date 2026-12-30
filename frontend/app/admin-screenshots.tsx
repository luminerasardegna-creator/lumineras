import React, { useEffect, useRef, useState } from "react";
import { Linking, View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, TextInput, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, INK, titleFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { ScreenshotReader, ocrSupported, OcrResult } from "@/src/ocr";

// Admin: many screenshots of posters -> event cards to check -> published. The text is read by the phone, without AI.

const API = process.env.EXPO_PUBLIC_BACKEND_URL;
const MAX = 40;

type State = "ready" | "check" | "covered" | "twin" | "past" | "done";
type Shot = { n: number; crop: [number, number]; has_poster: boolean };
type Card = {
  key: string; state: State; title: string; title_options: string[]; description: string;
  date: string | null; end_date: string | null; time: string | null; end_time: string | null;
  place: string; address: string; town: string | null; latitude: number | null; longitude: number | null;
  is_free: boolean; price: number | null; link: string; links: string[]; days: string[]; text: string; warnings: string[]; shots: Shot[];
  twin: { id: string; title: string } | null;
  photo: number | null; // which screenshot the picture comes from (index in shots), null = no picture
  photoUrl?: string; picked: boolean; error?: string; eventId?: string;
};

const GROUPS: { state: State; title: string; hint: string }[] = [
  { state: "ready", title: "Pronti da controllare", hint: "Tocca una scheda per correggerla. Spunta quelle giuste, poi pubblica." },
  { state: "check", title: "Da completare", hint: "Manca qualcosa o non è sicuro. Se non è un evento, lasciala senza spunta." },
  { state: "covered", title: "Elenchi sostituiti dalle locandine", hint: "Ogni giornata ha già la sua locandina singola: non servono, a meno che tu li spunti." },
  { state: "twin", title: "Già su Lumi", hint: "Non vengono pubblicati, a meno che tu li spunti." },
  { state: "past", title: "Già passati", hint: "Non si possono pubblicare con questa data." },
  { state: "done", title: "Pubblicati", hint: "" },
];

const newId = () => `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
const today = () => new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Rome" });
const day = (iso: string) => new Date(`${iso}T12:00:00`).toLocaleDateString("it-IT", { weekday: "short", day: "numeric", month: "short", year: iso.slice(0, 4) === today().slice(0, 4) ? undefined : "numeric" });

const missing = (c: Card): string | null => {
  if (c.title.trim().length < 2) return "Scrivi il titolo";
  if (!c.date) return "Scegli la data";
  if ((c.end_date && c.end_date > c.date ? c.end_date : c.date) < today()) return "La data è già passata";
  if (!c.town || c.town.trim().length < 2) return "Scrivi il paese";
  return null;
};

export default function AdminScreenshotsScreen() {
  const router = useRouter();
  const { user, token, apiFetch } = useAuth();
  const [step, setStep] = useState<"start" | "reading" | "review">("start");
  const [progress, setProgress] = useState({ done: 0, total: 0 });
  const [message, setMessage] = useState<string | null>(null);
  const [cards, setCards] = useState<Card[]>([]);
  const [open, setOpen] = useState<string | null>(null);
  const [thumbs, setThumbs] = useState<Record<number, string>>({});
  const [publishing, setPublishing] = useState<{ done: number; total: number } | null>(null);
  const files = useRef<File[]>([]);
  const photos = useRef<Record<number, Blob>>({});
  const reader = useRef<ScreenshotReader | null>(null);
  const run = useRef(0);
  const urls = useRef<string[]>([]);

  const clear = () => {
    run.current += 1;
    reader.current?.close();
    reader.current = null;
    urls.current.forEach((u) => URL.revokeObjectURL(u));
    urls.current = [];
    photos.current = {};
    files.current = [];
    setThumbs({});
  };
  useEffect(() => clear, []);

  const waiting = step === "reading" || !!publishing || cards.some((c) => c.picked && c.state !== "done");
  useEffect(() => {
    if (Platform.OS !== "web" || !waiting) return;
    const ask = (e: BeforeUnloadEvent) => { e.preventDefault(); };
    window.addEventListener("beforeunload", ask);
    return () => window.removeEventListener("beforeunload", ask);
  }, [waiting]);

  const patch = (key: string, p: Partial<Card>) => setCards((prev) => prev.map((c) => (c.key === key ? { ...c, ...p } : c)));

  const choose = () => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "image/*";
    input.multiple = true;
    input.onchange = () => { const list = Array.from(input.files || []); if (list.length) start(list); };
    input.click();
  };

  const start = async (list: File[]) => {
    clear();
    const me = run.current;
    const chosen = list.slice(0, MAX);
    files.current = chosen;
    setCards([]);
    setOpen(null);
    setMessage(null);
    setStep("reading");
    setProgress({ done: 0, total: chosen.length });
    let lock: any = null;
    try { lock = await (navigator as any).wakeLock?.request("screen"); } catch { /* the screen may switch off: not needed */ }
    const r = new ScreenshotReader();
    reader.current = r;
    let failed = 0;
    const read = await Promise.all(chosen.map(async (f): Promise<OcrResult> => {
      const empty = { width: 1, height: 1, lines: [] };
      try {
        const x = await r.read(f).catch(() => r.read(f)); // one more try
        return { width: x.width, height: x.height, lines: x.lines };
      } catch { failed += 1; return empty; }
      finally { if (me === run.current) setProgress((p) => ({ ...p, done: p.done + 1 })); }
    }));
    lock?.release?.().catch?.(() => {});
    if (me !== run.current) return;
    if (failed === chosen.length) {
      setStep("start");
      setMessage("Non riesco a leggere gli screenshot. Controlla la connessione, chiudi le altre schede e riprova.");
      return;
    }
    let data: any = null, error = "";
    try {
      const res = await apiFetch("/api/admin/screenshots/read", { method: "POST", body: JSON.stringify({ shots: read }) });
      if (res.ok) data = await res.json();
      else error = res.status === 401 || res.status === 403 ? "Accesso scaduto: entra di nuovo con il tuo account." : "Il server non ha risposto bene. Riprova tra poco.";
    } catch { error = "Connessione assente. Riprova."; }
    if (me !== run.current) return;
    if (!data) { setStep("start"); setMessage(error); return; }
    const got: Card[] = data.cards.map((c: any) => {
      const best = c.shots.findIndex((s: Shot) => s.has_poster);
      return { ...c, links: c.links || [], link: c.link || "", key: newId(), picked: false, photo: best >= 0 ? best : null };
    });
    setCards(got);
    setStep("review");
    const notes: string[] = [];
    if (list.length > MAX) notes.push(`Ho letto i primi ${MAX} screenshot: gli altri ${list.length - MAX} caricali dopo.`);
    const blank = (data.empty || []).length;
    if (blank) notes.push(blank === 1 ? "In uno screenshot non ho trovato testo." : `In ${blank} screenshot non ho trovato testo.`);
    if (!got.length) notes.push("Nessun evento trovato.");
    setMessage(notes.join(" ") || null);
    // the posters, cut out of the screenshots
    for (const c of got) {
      for (const s of c.shots) {
        if (!s.has_poster) continue;
        r.poster(chosen[s.n], s.crop).then((b) => {
          if (me !== run.current) return;
          photos.current[s.n] = b;
          const u = URL.createObjectURL(b);
          urls.current.push(u);
          setThumbs((p) => ({ ...p, [s.n]: u }));
        }).catch(() => { /* the card stays without picture */ });
      }
    }
  };

  const uploadPhoto = async (c: Card): Promise<string | null> => {
    if (c.photoUrl) return c.photoUrl;
    const blob = c.photo === null ? null : photos.current[c.shots[c.photo].n];
    if (!blob) return null;
    const form = new FormData();
    form.append("file", blob, "locandina.jpg");
    const res = await fetch(`${API}/api/admin/upload-image`, { method: "POST", headers: token ? { Authorization: `Bearer ${token}` } : {}, body: form });
    if (!res.ok) throw new Error("photo");
    return `${API}${(await res.json()).url}`;
  };

  const chosen = cards.filter((c) => c.picked && c.state !== "done");

  const publish = async () => {
    const list = chosen;
    setPublishing({ done: 0, total: list.length });
    for (const c of list) {
      try {
        const photoUrl = await uploadPhoto(c);
        patch(c.key, { photoUrl: photoUrl || undefined });
        const res = await apiFetch("/api/admin/screenshots/publish", {
          method: "POST",
          body: JSON.stringify({
            id: c.key, title: c.title.trim(), description: c.description.trim(), date: c.date, end_date: c.end_date || null, time: c.time || null,
            end_time: c.end_time || null, place: c.place.trim(), address: c.address.trim(), town: (c.town || "").trim(), latitude: c.latitude, longitude: c.longitude,
            is_free: c.is_free, price: c.price, image_url: photoUrl, link: c.link.trim(), text: c.text, days: c.days || [], force: !!c.twin,
          }),
        });
        const d = await res.json().catch(() => ({}));
        if (res.ok) {
          patch(c.key, { state: "done", picked: false, eventId: d.id, error: undefined });
          setOpen((o) => (o === c.key ? null : o));
        } else if (res.status === 409) {
          const title = String(d.detail || "").replace(/^Già su LUMI: /, "");
          patch(c.key, { state: "twin", picked: false, twin: { id: "", title } });
        } else patch(c.key, { error: typeof d.detail === "string" ? d.detail : "Non pubblicato: controlla i dati" });
      } catch (e: any) {
        patch(c.key, { error: e?.message === "photo" ? "Non pubblicato: la foto non si carica. Riprova o scegli Senza foto" : "Non pubblicato: controlla la connessione e riprova" });
      }
      setPublishing((p) => p && { ...p, done: p.done + 1 });
    }
    setPublishing(null);
  };

  const back = () => {
    if (waiting && !window.confirm("Le schede non pubblicate andranno perse. Vuoi uscire?")) return;
    if (router.canGoBack()) router.back(); else router.replace("/admin");
  };

  if (user?.role !== "admin" || Platform.OS !== "web" || !ocrSupported()) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.center}>
          <Text style={styles.body}>{user?.role !== "admin" ? "Pagina riservata a chi gestisce Lumi" : "Per caricare gli screenshot apri Lumi da un browser aggiornato, come Chrome."}</Text>
          <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.ghost}><Text style={styles.ghostText}>Chiudi</Text></Pressable>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-screenshots-screen">
      <View style={styles.header}>
        <Pressable onPress={back} style={styles.iconBtn} accessibilityLabel="Indietro" testID="shots-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>Carica screenshot</Text>
      </View>

      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        {step === "start" && (
          <View style={styles.box}>
            <Text style={styles.body}>Scegli fino a {MAX} screenshot di locandine insieme. Il telefono legge il testo e prepara le schede: le controlli tu prima di pubblicarle.</Text>
            <Text style={styles.small}>Non usa l&apos;AI. La prima volta scarica circa 15 MB.</Text>
            <Pressable onPress={choose} style={styles.main} testID="shots-choose">
              <Ionicons name="images-outline" size={18} color="#fff" /><Text style={styles.mainText}>Scegli gli screenshot</Text>
            </Pressable>
          </View>
        )}
        {message && <Text style={styles.message} testID="shots-message">{message}</Text>}
        {step === "reading" && (
          <View style={styles.box} testID="shots-reading">
            <ActivityIndicator color={colors.brandPrimary} />
            <Text style={[styles.body, { textAlign: "center" }]}>{progress.done < progress.total ? `Letti ${progress.done} di ${progress.total}` : "Preparo le schede e controllo i doppioni"}</Text>
            <View style={styles.bar}><View style={[styles.barFill, { width: `${Math.round((100 * progress.done) / Math.max(1, progress.total))}%` }]} /></View>
            <Text style={[styles.small, { textAlign: "center" }]}>Può servire qualche minuto. Tieni aperta questa pagina.</Text>
          </View>
        )}
        {step === "review" && GROUPS.map((g) => {
          const list = cards.filter((c) => c.state === g.state);
          if (!list.length) return null;
          return (
            <View key={g.state} style={{ gap: spacing.sm }} testID={`shots-group-${g.state}`}>
              <Text style={styles.group}>{g.title} · {list.length}</Text>
              {!!g.hint && <Text style={styles.small}>{g.hint}</Text>}
              {list.map((c) => (
                <CardRow key={c.key} card={c} thumbs={thumbs} open={open === c.key} busy={!!publishing}
                  onOpen={() => (c.state === "done" ? router.push({ pathname: "/event/[id]", params: { id: c.eventId! } }) : setOpen(open === c.key ? null : c.key))}
                  onChange={(p) => patch(c.key, { error: undefined, ...p })} />
              ))}
            </View>
          );
        })}
        {step === "review" && !publishing && (
          <Pressable onPress={() => { if (!waiting || window.confirm("Le schede non pubblicate andranno perse. Vuoi continuare?")) choose(); }} style={styles.ghost} testID="shots-again">
            <Text style={styles.ghostText}>Carica altri screenshot</Text>
          </Pressable>
        )}
      </ScrollView>

      {step === "review" && (chosen.length > 0 || publishing) && (
        <View style={styles.footer}>
          <Pressable onPress={publish} disabled={!!publishing} style={[styles.main, { marginTop: 0 }, publishing && { opacity: 0.7 }]} testID="shots-publish">
            {publishing ? <ActivityIndicator size="small" color="#fff" /> : <Ionicons name="checkmark" size={18} color="#fff" />}
            <Text style={styles.mainText}>{publishing ? `Pubblico ${Math.min(publishing.done + 1, publishing.total)} di ${publishing.total}` : chosen.length === 1 ? "Pubblica 1 evento" : `Pubblica ${chosen.length} eventi`}</Text>
          </Pressable>
        </View>
      )}
    </SafeAreaView>
  );
}

function CardRow({ card: c, thumbs, open, busy, onOpen, onChange }: {
  card: Card; thumbs: Record<number, string>; open: boolean; busy: boolean; onOpen: () => void; onChange: (p: Partial<Card>) => void;
}) {
  const todo = missing(c);
  const done = c.state === "done";
  const thumb = c.photo === null ? null : thumbs[c.shots[c.photo].n];
  const when = c.date ? `${day(c.date)}${c.end_date && c.end_date > c.date ? ` – ${day(c.end_date)}` : ""}${c.time ? ` · ${c.time}` : ""}` : "Data mancante";
  // warnings about something the admin has filled in meanwhile go away
  const warnings = c.warnings.filter((w) => !((w === "Manca la data" && c.date) || (w === "Manca l'orario" && c.time) || (w === "Manca il paese" && c.town) || (w === "Manca il titolo" && c.title)));
  if (!c.link.trim()) warnings.push("Manca il link");
  const sure = () => !c.twin || window.confirm(`Su Lumi c'è già: ${c.twin.title}. Se lo pubblichi, l'evento comparirà due volte. Vuoi pubblicarlo lo stesso?`);
  return (
    <View style={[styles.card, c.picked && { borderColor: colors.brandPrimary }]} testID="shots-card">
      <View style={styles.cardTop}>
        <Pressable onPress={onOpen} style={styles.cardMain} accessibilityRole="button" testID="shots-open">
          {thumb ? <Image source={{ uri: thumb }} style={styles.thumb} contentFit="cover" /> : <View style={[styles.thumb, styles.noThumb]}><Ionicons name="image-outline" size={20} color={colors.muted} /></View>}
          <View style={{ flex: 1, gap: 2 }}>
            <Text style={styles.cardTitle} numberOfLines={2}>{c.title || "Titolo mancante"}</Text>
            <Text style={styles.meta}>{when}</Text>
            <Text style={styles.meta} numberOfLines={1}>{[c.place, c.town !== c.place ? c.town : null].filter(Boolean).join(", ") || "Luogo mancante"}</Text>
            {c.twin && !done && <Text style={styles.warn}>Su Lumi c&apos;è: {c.twin.title}</Text>}
            {!done && !!warnings.length && <Text style={styles.warn}>{warnings.join(" · ")}</Text>}
            {!!c.error && <Text style={styles.err}>{c.error}</Text>}
          </View>
        </Pressable>
        {done ? <Ionicons name="checkmark-circle" size={26} color={colors.success} /> : (
          <Pressable
            onPress={() => { if (todo) { if (!open) onOpen(); } else if (c.picked || sure()) onChange({ picked: !c.picked }); }} disabled={busy} hitSlop={10}
            accessibilityRole="checkbox" accessibilityState={{ checked: c.picked }} accessibilityLabel={`Pubblica ${c.title}`} testID="shots-pick">
            <Ionicons name={c.picked ? "checkbox" : "square-outline"} size={28} color={c.picked ? colors.brandPrimary : colors.muted} style={todo ? { opacity: 0.35 } : undefined} />
          </Pressable>
        )}
      </View>
      {open && !done && (
        <View style={styles.form} pointerEvents={busy ? "none" : "auto"}>
          <Field label="Titolo" value={c.title} onChange={(title) => onChange({ title, picked: c.picked && title.trim().length > 1 })} testID="shots-title" />
          {c.title_options.length > 0 && (
            <View style={styles.chips}>
              {c.title_options.map((o) => (
                <Pressable key={o} onPress={() => onChange({ title: o, title_options: [...c.title_options.filter((x) => x !== o), ...(c.title ? [c.title] : [])] })} style={styles.chip} testID="shots-title-option">
                  <Text style={styles.chipText} numberOfLines={1}>{o}</Text>
                </Pressable>
              ))}
            </View>
          )}
          <View style={styles.two}>
            <Picker label="Giorno" type="date" value={c.date} onChange={(date) => onChange({ date, picked: c.picked && !!date })} />
            <Picker label="Ultimo giorno" type="date" value={c.end_date} onChange={(end_date) => onChange({ end_date })} />
          </View>
          <View style={styles.two}>
            <Picker label="Inizio" type="time" value={c.time} onChange={(time) => onChange({ time })} />
            <Picker label="Fine" type="time" value={c.end_time} onChange={(end_time) => onChange({ end_time })} />
          </View>
          {/* another place: the position on the map is looked for again */}
          <Field label="Luogo" value={c.place} onChange={(place) => onChange({ place, latitude: null, longitude: null })} testID="shots-place" />
          <Field label="Indirizzo" value={c.address} onChange={(address) => onChange({ address, latitude: null, longitude: null })} />
          <Field label="Paese" value={c.town || ""} onChange={(town) => onChange({ town, latitude: null, longitude: null, picked: c.picked && town.trim().length > 1 })} testID="shots-town" />
          <View style={[styles.two, { alignItems: "flex-end" }]}>
            <Pressable onPress={() => onChange({ is_free: !c.is_free, price: null })} style={styles.free} accessibilityRole="checkbox" accessibilityState={{ checked: c.is_free }}>
              <Ionicons name={c.is_free ? "checkbox" : "square-outline"} size={22} color={c.is_free ? colors.brandPrimary : colors.muted} /><Text style={styles.body}>Gratis</Text>
            </Pressable>
            {!c.is_free && <PriceField value={c.price} onChange={(price) => onChange({ price })} />}
          </View>
          <View style={[styles.two, { alignItems: "flex-end" }]}>
            <View style={{ flex: 1 }}><Field label="Link" value={c.link} onChange={(link) => onChange({ link })} keyboard="url" testID="shots-link" /></View>
            {/^https?:\/\/\S+\.\S+/i.test(c.link.trim()) && (
              <Pressable onPress={() => Linking.openURL(c.link.trim())} style={styles.openLink} accessibilityRole="link" testID="shots-link-open"><Text style={styles.ghostText}>Apri</Text></Pressable>
            )}
          </View>
          {c.links.some((l) => l !== c.link) && (
            <View style={styles.chips}>
              {c.links.filter((l) => l !== c.link).map((l) => (
                <Pressable key={l} onPress={() => onChange({ link: l })} style={styles.chip} testID="shots-link-option">
                  <Text style={styles.chipText} numberOfLines={1}>{l.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "")}</Text>
                </Pressable>
              ))}
            </View>
          )}
          <Field label="Descrizione" value={c.description} onChange={(description) => onChange({ description })} multiline />
          {c.shots.some((s) => s.has_poster) && (
            <View style={{ gap: 6 }}>
              <Text style={styles.label}>Foto</Text>
              <View style={styles.chips}>
                {c.shots.map((s, i) => s.has_poster && thumbs[s.n] ? (
                  <Pressable key={s.n} onPress={() => onChange({ photo: i, photoUrl: undefined })} style={[styles.photo, c.photo === i && { borderColor: colors.brandPrimary }]} accessibilityLabel={`Foto ${i + 1}`}>
                    <Image source={{ uri: thumbs[s.n] }} style={{ width: 84, height: 110 }} contentFit="contain" />
                  </Pressable>
                ) : null)}
                <Pressable onPress={() => onChange({ photo: null, photoUrl: undefined })} style={[styles.photo, styles.noThumb, { width: 84 }, c.photo === null && { borderColor: colors.brandPrimary }]}><Text style={styles.small}>Senza foto</Text></Pressable>
              </View>
            </View>
          )}
          {todo ? <Text style={styles.warn}>{todo}</Text> : (
            <Pressable onPress={() => { if (c.picked || sure()) { onChange({ picked: true }); onOpen(); } }} style={styles.ghost} testID="shots-ok"><Text style={styles.ghostText}>Va bene, aggiungi a quelli da pubblicare</Text></Pressable>
          )}
        </View>
      )}
    </View>
  );
}

function Field({ label, value, onChange, multiline, keyboard, testID }: { label: string; value: string; onChange: (v: string) => void; multiline?: boolean; keyboard?: "url"; testID?: string }) {
  return (
    <View style={{ gap: 4 }}>
      <Text style={styles.label}>{label}</Text>
      <TextInput value={value} onChangeText={onChange} multiline={multiline} inputMode={keyboard} autoCapitalize={keyboard ? "none" : undefined} autoCorrect={!keyboard} style={[styles.input, multiline && { height: 110, textAlignVertical: "top" }]} accessibilityLabel={label} testID={testID} />
    </View>
  );
}

function PriceField({ value, onChange }: { value: number | null; onChange: (v: number | null) => void }) {
  const [text, setText] = useState(value === null ? "" : String(value).replace(".", ","));
  return (
    <View style={{ gap: 4, flex: 1 }}>
      <Text style={styles.label}>Prezzo in euro</Text>
      <TextInput
        value={text} inputMode="decimal" style={styles.input} accessibilityLabel="Prezzo in euro"
        onChangeText={(v) => { setText(v); const n = parseFloat(v.replace(",", ".")); onChange(Number.isFinite(n) && n >= 0 ? n : null); }} />
    </View>
  );
}

// The phone's own calendar and clock
function Picker({ label, type, value, onChange }: { label: string; type: "date" | "time"; value: string | null; onChange: (v: string | null) => void }) {
  return (
    <View style={{ gap: 4, flex: 1, minWidth: 0 }}>
      <Text style={styles.label}>{label}</Text>
      {React.createElement("input", {
        type, value: value || "", "aria-label": label, onChange: (e: any) => onChange(e.target.value || null),
        style: {
          fontFamily: font(400), fontSize: 15, color: colors.onSurface, backgroundColor: colors.surface, border: `1px solid ${colors.border}`,
          borderRadius: radius.md, padding: "10px 12px", width: "100%", minWidth: 0, boxSizing: "border-box", height: 44,
        },
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flexShrink: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  scroll: { padding: spacing.lg, paddingBottom: 110, gap: spacing.lg, width: "100%", maxWidth: 720, alignSelf: "center" },
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.md, padding: spacing.xl },
  box: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.lg, gap: spacing.md },
  body: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurface },
  small: { fontFamily: font(400), fontSize: 13, lineHeight: 18, color: colors.onSurfaceTertiary },
  message: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurface, backgroundColor: colors.warning + "26", borderRadius: radius.md, padding: spacing.md },
  main: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8, backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, paddingHorizontal: spacing.lg, marginTop: spacing.xs },
  mainText: { fontFamily: font(600), fontSize: 15, color: "#fff" },
  ghost: { alignItems: "center", borderRadius: radius.pill, borderWidth: 1, borderColor: colors.brandPrimary, paddingVertical: 11, paddingHorizontal: spacing.lg },
  ghostText: { fontFamily: font(500), fontSize: 14, color: colors.brandPrimary, textAlign: "center" },
  bar: { height: 6, borderRadius: 3, backgroundColor: colors.surfaceTertiary, overflow: "hidden" },
  barFill: { height: 6, backgroundColor: colors.brandPrimary },
  group: { fontFamily: font(600), fontSize: 16, color: colors.onSurface },
  card: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  cardTop: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  cardMain: { flex: 1, flexDirection: "row", gap: spacing.md, minWidth: 0 },
  thumb: { width: 64, height: 84, borderRadius: radius.sm, backgroundColor: colors.surfaceTertiary },
  noThumb: { alignItems: "center", justifyContent: "center" },
  cardTitle: { fontFamily: font(600), fontSize: 15, lineHeight: 20, color: colors.onSurface },
  meta: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary },
  warn: { fontFamily: font(400), fontSize: 13, lineHeight: 18, color: "#8A5A12" },
  err: { fontFamily: font(400), fontSize: 13, lineHeight: 18, color: colors.error },
  form: { marginTop: spacing.md, paddingTop: spacing.md, borderTopWidth: 1, borderTopColor: colors.border, gap: spacing.md },
  label: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  input: { fontFamily: font(400), fontSize: 15, color: colors.onSurface, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: 12, height: 44, width: "100%", paddingVertical: 10 },
  two: { flexDirection: "row", gap: spacing.md },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: { borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface, paddingHorizontal: 12, paddingVertical: 7, maxWidth: "100%" },
  chipText: { fontFamily: font(400), fontSize: 13, color: colors.onSurface },
  openLink: { height: 44, justifyContent: "center", borderRadius: radius.md, borderWidth: 1, borderColor: colors.brandPrimary, paddingHorizontal: spacing.md },
  free: { flexDirection: "row", alignItems: "center", gap: 8, height: 44, flex: 1 },
  photo: { borderWidth: 2, borderColor: colors.border, borderRadius: radius.sm, overflow: "hidden", height: 114 },
  footer: { position: "absolute", left: 0, right: 0, bottom: 0, padding: spacing.lg, backgroundColor: colors.surface, borderTopWidth: 1, borderTopColor: colors.border },
});
