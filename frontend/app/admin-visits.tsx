import React, { useCallback, useEffect, useRef, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, SAND, INK, titleFont, LIME, HEAD_SOFT, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";

const PERIODS = [
  { key: 1, label: "Oggi" },
  { key: 7, label: "7 giorni" },
  { key: 30, label: "30 giorni" },
  { key: 90, label: "90 giorni" },
];
const BAR = "#0A6875";
const PLOT_H = 140;

type Point = { key: string; visitors: number; views: number };
type Row = { key: string; label: string; count: number; note?: string; onPress?: () => void };
type Count = { key: string; count: number };
type Named = Count & { label: string };
type Item = { id: string; label: string; place: string; count: number };
type Totals = {
  visitors: number; site: number; app: number; opens: number; views: number; to_app: number; to_site: number;
  visits: number; pages_per_visit: number; seconds: number | null; single: number | null;
};
type Leaving = { key: string; label: string; visits: number; left: number; percent: number; seconds: number | null; scroll: number | null };
type Area = "all" | "site" | "app";
type Stats = {
  days: number; area: Area; since: string | null; detailed_since: string | null; active_now: number; active_minutes: number;
  totals: Totals; previous: Totals | null; new_users: number;
  series: Point[]; hours: Point[]; weekdays: Point[];
  screens: Named[]; first_pages: Named[]; leaving: Leaving[]; flows: Named[]; problems: Named[];
  stays: Count[]; steps: Count[]; actions: Count[]; done: Count[];
  events: Item[]; places: Item[];
  sources: Count[]; channels: Count[]; campaigns: Count[];
  devices: Count[]; systems: Count[]; browsers: Count[]; languages: Count[]; countries: Count[];
  loading: { seconds: number; slow: number; count: number } | null;
};

const AREAS: { key: Area; label: string }[] = [
  { key: "all", label: "Tutto" },
  { key: "site", label: "Solo sito" },
  { key: "app", label: "Solo web app" },
];
const WEEKDAYS = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"];

const num = (n: number) => n.toLocaleString("it-IT");
const dayDate = (key: string) => new Date(`${key}T12:00:00`);
const dayShort = (key: string) => dayDate(key).toLocaleDateString("it-IT", { day: "numeric", month: "short" });
const dayLong = (key: string) => dayDate(key).toLocaleDateString("it-IT", { weekday: "long", day: "numeric", month: "long" });
const hourLong = (key: string) => `ore ${key}-${Number(key) + 1}`;

const plain = (rows: Count[]): Row[] => rows.map((r) => ({ ...r, label: r.key }));

/** 95 -> "1 min 35 s" */
function time(seconds: number) {
  const m = Math.floor(seconds / 60);
  return m ? `${num(m)} min${seconds % 60 ? ` ${seconds % 60} s` : ""}` : `${seconds} s`;
}

/** "de" -> "tedesco", "DE" -> "Germania". Older browsers do not know the names: the code is shown. */
function nameOf(type: "language" | "region", code: string) {
  try {
    const name = new Intl.DisplayNames(["it"], { type }).of(code) || code;
    return name.charAt(0).toUpperCase() + name.slice(1);
  } catch { return code; }
}

/** Round top of the scale that splits into two whole numbers. */
function niceMax(v: number) {
  if (v <= 4) return 4;
  const p = 10 ** Math.floor(Math.log10(v));
  return [1, 2, 4, 6, 8, 10].map((m) => m * p).find((m) => m >= v) || 10 * p;
}

function Columns({ data, short, long, testID }: { data: Point[]; short: (k: string) => string; long: (k: string) => string; testID: string }) {
  const [active, setActive] = useState<number | null>(null);
  const peak = data.reduce((best, d, i) => (d.visitors > data[best].visitors ? i : best), 0);
  const max = niceMax(data[peak]?.visitors || 0);
  const shown = data[active ?? peak];
  const step = data.length > 12 ? Math.ceil(data.length / 5) : data.length > 7 ? 2 : 1;
  const gap = data.length > 40 ? 1 : 2;
  return (
    <View testID={testID}>
      <Text style={styles.readout}>
        <Text style={{ fontFamily: font(600) }}>{long(shown.key)}</Text>
        {`: ${num(shown.visitors)} visitatori, ${num(shown.views)} pagine viste${active === null ? " (il picco)" : ""}`}
      </Text>
      <View style={{ flexDirection: "row" }}>
        <View style={styles.yAxis}>
          {[max, max / 2, 0].map((v) => <Text key={v} style={styles.tick}>{num(v)}</Text>)}
        </View>
        <View style={{ flex: 1 }}>
          <View style={{ height: PLOT_H }}>
            {[0, PLOT_H / 2, PLOT_H - 1].map((top) => <View key={top} style={[styles.grid, { top }]} />)}
            <View style={styles.plot}>
              {data.map((d, i) => (
                <Pressable
                  key={d.key}
                  onPress={() => setActive(i)}
                  onHoverIn={() => setActive(i)}
                  onHoverOut={() => setActive(null)}
                  accessibilityLabel={`${long(d.key)}: ${d.visitors} visitatori, ${d.views} pagine viste`}
                  style={[styles.slot, { paddingHorizontal: gap / 2 }]}
                >
                  <View style={[styles.column, {
                    height: d.visitors ? Math.max(3, (d.visitors / max) * PLOT_H) : 0,
                    opacity: active === null || active === i ? 1 : 0.45,
                  }]} />
                </Pressable>
              ))}
            </View>
          </View>
          <View style={{ height: 18 }}>
            {data.map((d, i) => (i % step === 0 && (
              <Text key={d.key} numberOfLines={1} style={[styles.xTick, { left: `${((i + 0.5) / data.length) * 100}%` }]}>{short(d.key)}</Text>
            )))}
          </View>
        </View>
      </View>
    </View>
  );
}

function Section({ title, help }: { title: string; help?: string }) {
  return (
    <View style={styles.section}>
      <Text style={styles.sectionTitle} accessibilityRole="header">{title}</Text>
      {help ? <Text style={styles.note}>{help}</Text> : null}
    </View>
  );
}

function Choice<T extends string | number>({ options, value, onChange, testID }: { options: { key: T; label: string }[]; value: T; onChange: (v: T) => void; testID: string }) {
  return (
    <View style={styles.periods}>
      {options.map((o) => (
        <Pressable
          key={o.key}
          onPress={() => onChange(o.key)}
          accessibilityRole="button"
          accessibilityState={{ selected: value === o.key }}
          style={[styles.period, value === o.key && styles.periodOn]}
          testID={`${testID}-${o.key}`}
        >
          <Text style={[styles.periodText, value === o.key && { color: "#fff" }]}>{o.label}</Text>
        </Pressable>
      ))}
    </View>
  );
}

function Ranking({ title, help, rows, empty, share }: { title: string; help?: string; rows: Row[]; empty: string; share?: boolean }) {
  const max = Math.max(1, ...rows.map((r) => r.count));
  const total = Math.max(1, rows.reduce((s, r) => s + r.count, 0));
  return (
    <View style={styles.card}>
      <Text style={styles.cardTitle}>{title}</Text>
      {help ? <Text style={styles.note}>{help}</Text> : null}
      {rows.length === 0 && <Text style={styles.note}>{empty}</Text>}
      {rows.map((r) => (
        <Pressable key={r.key} onPress={r.onPress} disabled={!r.onPress} style={{ marginTop: spacing.md }}>
          <View style={styles.rankHead}>
            <Text style={styles.rankLabel} numberOfLines={2}>{r.label}</Text>
            <Text style={styles.rankCount}>{num(r.count)}{share ? ` · ${Math.round((r.count / total) * 100)}%` : ""}</Text>
          </View>
          <View style={styles.track}><View style={[styles.rankBar, { width: `${(r.count / max) * 100}%` }]} /></View>
          {r.note ? <Text style={styles.note}>{r.note}</Text> : null}
        </Pressable>
      ))}
    </View>
  );
}

function Tile({ label, value, before, hint, show = num }: { label: string; value: number | null; before?: number | null; hint?: string; show?: (n: number) => string }) {
  const diff = before && value !== null ? Math.round(((value - before) / before) * 100) : null;
  return (
    <View style={styles.tile}>
      <Text style={styles.tileLabel}>{label}</Text>
      <Text style={styles.tileValue}>{value === null ? "–" : show(value)}</Text>
      {hint ? <Text style={styles.note}>{hint}</Text> : null}
      {diff !== null ? <Text style={styles.note}>{`${diff > 0 ? "▲ +" : diff < 0 ? "▼ " : ""}${diff}% sul periodo prima`}</Text> : null}
    </View>
  );
}

function leavingNote(r: Leaving) {
  const text = [
    r.visits ? `Va via da qui il ${r.percent}% di chi ci passa (${num(r.left)} su ${num(r.visits)})` : "",
    r.seconds !== null ? `ci resta in media ${time(r.seconds)}` : "",
    r.scroll !== null ? `ne vede in media il ${r.scroll}%` : "",
  ].filter(Boolean).join(", ");
  return text && `${text.charAt(0).toUpperCase()}${text.slice(1)}.`;
}

export default function AdminVisitsScreen() {
  const router = useRouter();
  const { user, loading: authLoading, apiFetch } = useAuth();
  const [days, setDays] = useState(7);
  const [area, setArea] = useState<Area>("all");
  const [stats, setStats] = useState<Stats | null>(null);
  const [error, setError] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const request = useRef(0);
  const isAdmin = user?.role === "admin";

  const load = useCallback(async () => {
    const mine = ++request.current;     // a slow answer for the old period must not replace the new one
    let data: Stats | null = null;
    try {
      const r = await apiFetch(`/api/admin/visits?days=${days}&area=${area}`);
      if (r.ok) data = await r.json();
    } catch { /* shown below */ }
    if (mine !== request.current) return;
    if (data) setStats(data);
    setError(!data);
    setRefreshing(false);
  }, [apiFetch, days, area]);

  useEffect(() => {
    if (!isAdmin) return;
    load();
    const timer = setInterval(load, 60000);
    return () => clearInterval(timer);
  }, [isAdmin, load]);

  const goBack = () => (router.canGoBack() ? router.back() : router.replace("/discover"));
  const waiting = authLoading || (isAdmin && !error && (stats?.days !== days || stats?.area !== area));

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-visits-screen">
      <View style={styles.header}>
        <Pressable onPress={goBack} style={styles.iconBtn} accessibilityLabel="Indietro" testID="admin-visits-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>Affluenza</Text>
          <Text style={styles.subtitle}>Visite al sito e alla webapp</Text>
        </View>
      </View>

      {!authLoading && !isAdmin ? (
        <Text style={[styles.note, { textAlign: "center", marginTop: spacing.xxl }]}>Pagina riservata agli admin</Text>
      ) : (
        <ScrollView
          contentContainerStyle={styles.content}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
        >
          <Choice options={PERIODS} value={days} onChange={setDays} testID="visits-period" />
          <Choice options={AREAS} value={area} onChange={setArea} testID="visits-area" />

          {error && (
            <Pressable onPress={load} style={styles.card} testID="visits-error">
              <Text style={styles.cardTitle}>Dati non aggiornati</Text>
              <Text style={styles.note}>Il server non ha risposto. Tocca qui per riprovare.</Text>
            </Pressable>
          )}
          {waiting && <ActivityIndicator color={colors.brandPrimary} style={{ marginVertical: spacing.xxl }} />}

          {!waiting && stats && stats.days === days && stats.area === area && (
            <>
              <View style={styles.live} testID="visits-active">
                <Ionicons name="pulse-outline" size={18} color={BAR} />
                <Text style={styles.liveText}>
                  <Text style={{ fontFamily: font(600) }}>{num(stats.active_now)}</Text>
                  {` ${stats.active_now === 1 ? "persona" : "persone"} negli ultimi ${stats.active_minutes} minuti`}
                </Text>
              </View>

              <View style={styles.tiles}>
                <Tile label="Visitatori" value={stats.totals.visitors} before={stats.previous?.visitors} hint={area === "all" ? "Sito e web app insieme" : undefined} />
                {area === "all" && <Tile label="Visitatori del sito" value={stats.totals.site} before={stats.previous?.site} />}
                {area === "all" && <Tile label="Visitatori della web app" value={stats.totals.app} before={stats.previous?.app} />}
                {area !== "site" && <Tile label="Aperture dell'app" value={stats.totals.opens} before={stats.previous?.opens} />}
                {area !== "app" && (
                  <Tile
                    label="Dal sito alla web app" value={stats.totals.to_app} before={stats.previous?.to_app}
                    hint={stats.totals.site ? `${Math.round((stats.totals.to_app / stats.totals.site) * 100)}% di chi apre il sito` : undefined}
                  />
                )}
                {area !== "site" && <Tile label="Dalla web app al sito" value={stats.totals.to_site} before={stats.previous?.to_site} />}
                <Tile label="Visite" value={stats.totals.visits} before={stats.previous?.visits} hint="Dopo 30 minuti di pausa ne inizia un'altra" />
                <Tile label="Pagine viste" value={stats.totals.views} before={stats.previous?.views} />
                <Tile label="Pagine per visita" value={stats.totals.pages_per_visit} before={stats.previous?.pages_per_visit} />
                <Tile label="Durata media" value={stats.totals.seconds} before={stats.previous?.seconds} show={time} hint="Di una visita" />
                <Tile label="Vanno via subito" value={stats.totals.single} show={(n) => `${n}%`} hint="Visite di una sola pagina, senza toccare link" />
                {area !== "site" && <Tile label="Nuovi iscritti" value={stats.new_users} />}
              </View>

              {stats.totals.views === 0 ? (
                <View style={styles.card} testID="visits-empty">
                  <Text style={styles.cardTitle}>Ancora nessuna visita in questo periodo</Text>
                  <Text style={styles.note}>I grafici compaiono appena qualcuno apre il sito o la webapp. Nella webapp le visite degli admin non vengono contate.</Text>
                </View>
              ) : (
                <>
                  <View style={styles.card}>
                    <Text style={styles.cardTitle}>{days === 1 ? "Visitatori di oggi, ora per ora" : "Visitatori al giorno"}</Text>
                    <Columns key={days} data={stats.series} short={days === 1 ? String : dayShort} long={days === 1 ? hourLong : dayLong} testID="visits-chart" />
                  </View>
                  {days > 1 && (
                    <View style={styles.card}>
                      <Text style={styles.cardTitle}>A che ora arrivano</Text>
                      <Columns key={days} data={stats.hours} short={String} long={hourLong} testID="visits-hours" />
                    </View>
                  )}
                  {days > 7 && (
                    <View style={styles.card}>
                      <Text style={styles.cardTitle}>In quali giorni arrivano, in media</Text>
                      <Columns key={days} data={stats.weekdays} short={(k) => WEEKDAYS[Number(k)].slice(0, 3)} long={(k) => WEEKDAYS[Number(k)]} testID="visits-weekdays" />
                    </View>
                  )}

                  <Section title="Dove vanno via" help="I numeri dicono dove le persone se ne vanno, non il perché. Una pagina con molte uscite, poco tempo di lettura, attese lunghe o errori è la prima da controllare." />
                  <Ranking
                    title="Ultima pagina prima di andare via" empty="Ancora nessuna visita conclusa."
                    help={area === "site" ? "Chi passa alla web app non conta come uscita." : area === "app" ? "Chi passa al sito non conta come uscita." : undefined}
                    rows={stats.leaving.map((r) => ({ key: r.key, label: r.label, count: r.left, note: leavingNote(r) }))}
                  />
                  <Ranking title="Quanto restano" empty="Ancora nessun tempo misurato." share rows={plain(stats.stays)} />
                  {stats.steps.length > 0 && (
                    <Ranking title="Fin dove arrivano" help="Quante persone fanno ogni passo." empty="" rows={plain(stats.steps).map((r) => ({ ...r, note: stats.steps[0].count ? `${Math.round((r.count / stats.steps[0].count) * 100)}% di chi inizia` : undefined }))} />
                  )}
                  <View style={styles.card}>
                    <Text style={styles.cardTitle}>Attesa per la prima pagina</Text>
                    {stats.loading ? (
                      <>
                        <Text style={styles.tileValue}>{`${num(stats.loading.seconds)} s`}</Text>
                        <Text style={styles.note}>{`Metà delle aperture è più veloce, metà più lenta. Il ${stats.loading.slow}% aspetta più di 4 secondi. Misurata su ${num(stats.loading.count)} aperture.`}</Text>
                      </>
                    ) : <Text style={styles.note}>Ancora nessuna attesa misurata.</Text>}
                  </View>
                  <Ranking title="Pagine con errori tecnici" help="Quante volte la pagina ha dato almeno un errore." empty="Nessun errore registrato." rows={stats.problems} />

                  <Section title="Cosa guardano" />
                  <Ranking title="Pagine più viste" empty="" rows={stats.screens} />
                  <Ranking title="Prima pagina della visita" empty="" share rows={stats.first_pages} />
                  <Ranking title="Passaggi più frequenti" help="Da quale pagina a quale altra." empty="Nessun passaggio in questo periodo." rows={stats.flows} />
                  <Ranking
                    title="Eventi più visti" empty="Nessun evento aperto in questo periodo."
                    rows={stats.events.map((e) => ({ key: e.id, label: e.place ? `${e.label} · ${e.place}` : e.label, count: e.count, onPress: () => router.push(`/event/${e.id}` as any) }))}
                  />
                  {area !== "site" && (
                    <Ranking
                      title="Luoghi più visti" empty="Nessun luogo aperto in questo periodo."
                      rows={stats.places.map((p) => ({ key: p.id, label: p.place ? `${p.label} · ${p.place}` : p.label, count: p.count }))}
                    />
                  )}

                  <Section title="Cosa fanno" />
                  <Ranking title="Link toccati e condivisioni" empty="Nessun link toccato in questo periodo." rows={plain(stats.actions)} />

                  <Section title="Da dove arrivano" />
                  <Ranking title="Tipo di provenienza" empty="Nessun dato." share rows={plain(stats.channels)} />
                  <Ranking title="Siti e app di provenienza" empty="Nessun dato." share rows={plain(stats.sources)} />
                  {stats.campaigns.length > 0 && <Ranking title="Campagne" help="Solo dai link preparati per una campagna." empty="" rows={plain(stats.campaigns)} />}

                  <Section title="Chi sono" help="Contati per visita." />
                  {stats.countries.length > 0 && <Ranking title="Paesi" empty="" share rows={stats.countries.map((r) => ({ ...r, label: nameOf("region", r.key) }))} />}
                  <Ranking title="Lingua del telefono o del computer" empty="Ancora nessun dato." share rows={stats.languages.map((r) => ({ ...r, label: nameOf("language", r.key) }))} />
                  <Ranking title="Dispositivi" empty="Nessun dato." share rows={plain(stats.devices)} />
                  <Ranking title="Sistemi" empty="Ancora nessun dato." share rows={plain(stats.systems)} />
                  <Ranking title="Browser" empty="Ancora nessun dato." share rows={plain(stats.browsers)} />
                </>
              )}

              {area !== "site" && <Ranking title="Cose salvate nella web app" help="Comprese quelle degli admin." empty="" rows={plain(stats.done.filter((r) => r.key !== "Nuovi iscritti"))} />}

              <Text style={styles.note}>
                {stats.since ? `Conteggio attivo dal ${new Date(stats.since).toLocaleDateString("it-IT")}. ` : ""}
                Le visite sono anonime. Quelle degli admin non contano nella webapp, contano invece sul sito, dove non si entra con un account. Chi torna in giorni diversi vale un visitatore per ogni giorno.{stats.detailed_since ? ` Tempi di lettura, lingue, browser, sistemi, link toccati, attese ed errori si contano dal ${new Date(stats.detailed_since).toLocaleDateString("it-IT")}.` : ""}
              </Text>
            </>
          )}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flexShrink: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  subtitle: { fontFamily: mottoFont(), fontSize: 13, color: HEAD_SOFT},
  content: { padding: spacing.lg, paddingBottom: 40, gap: spacing.md, width: "100%", maxWidth: 760, alignSelf: "center" },
  periods: { flexDirection: "row", gap: spacing.sm },
  period: { flex: 1, minHeight: 40, borderRadius: radius.pill, alignItems: "center", justifyContent: "center", backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border },
  periodOn: { backgroundColor: colors.onBrandTertiary, borderColor: colors.onBrandTertiary },
  periodText: { fontFamily: font(400), fontSize: 13, color: SAND },
  live: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  liveText: { fontFamily: font(400), fontSize: 14, color: SAND },
  tiles: { flexDirection: "row", flexWrap: "wrap", gap: spacing.md },
  tile: { flexGrow: 1, flexBasis: "45%", backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  section: { marginTop: spacing.lg, gap: 2 },
  sectionTitle: { fontFamily: titleFont(700), fontSize: 20, lineHeight: 26, color: INK },
  tileLabel: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary },
  tileValue: { fontFamily: font(600), fontSize: 28, lineHeight: 38, color: SAND },
  card: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.lg },
  cardTitle: { fontFamily: font(600), fontSize: 15, color: SAND },
  note: { fontFamily: font(400), fontSize: 12, lineHeight: 18, color: colors.onSurfaceTertiary },
  readout: { minHeight: 36, fontFamily: font(400), fontSize: 13, color: SAND, marginTop: spacing.xs, marginBottom: spacing.lg },
  yAxis: { width: 34, height: PLOT_H + 14, marginTop: -7, justifyContent: "space-between", alignItems: "flex-end", paddingRight: 6 },
  tick: { fontFamily: font(400), fontSize: 11, lineHeight: 14, color: colors.onSurfaceTertiary },
  grid: { position: "absolute", left: 0, right: 0, height: 1, backgroundColor: colors.border },
  plot: { flex: 1, flexDirection: "row" },
  slot: { flex: 1, height: "100%", justifyContent: "flex-end", alignItems: "center" },
  column: { width: "100%", maxWidth: 24, backgroundColor: BAR, borderTopLeftRadius: 4, borderTopRightRadius: 4 },
  xTick: { position: "absolute", top: 4, width: 60, marginLeft: -30, textAlign: "center", fontFamily: font(400), fontSize: 11, color: colors.onSurfaceTertiary },
  rankHead: { flexDirection: "row", gap: spacing.md, marginBottom: 4 },
  rankLabel: { flex: 1, fontFamily: font(400), fontSize: 13, color: SAND },
  rankCount: { fontFamily: font(600), fontSize: 13, color: SAND },
  track: { height: 8, borderRadius: 4, backgroundColor: colors.surfaceTertiary },
  rankBar: { height: 8, borderRadius: 4, backgroundColor: BAR },
});
