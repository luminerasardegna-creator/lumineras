import React, { useCallback, useEffect, useRef, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, SAND, INK, titleFont, LIME, HEAD_SOFT, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";

const PERIODS = [
  { days: 1, label: "Oggi" },
  { days: 7, label: "7 giorni" },
  { days: 30, label: "30 giorni" },
  { days: 90, label: "90 giorni" },
];
const BAR = "#0A6875";
const PLOT_H = 140;

type Point = { key: string; visitors: number; views: number };
type Row = { key: string; label: string; count: number; onPress?: () => void };
type Totals = { visitors: number; site: number; opens: number; views: number };
type Stats = {
  days: number; since: string | null; active_now: number; active_minutes: number;
  totals: Totals; previous: Totals | null; new_users: number;
  series: Point[]; hours: Point[];
  screens: { key: string; label: string; count: number }[];
  events: { id: string; label: string; place: string; count: number }[];
  places: { id: string; label: string; place: string; count: number }[];
  sources: { key: string; count: number }[];
  devices: { key: string; count: number }[];
};

const num = (n: number) => n.toLocaleString("it-IT");
const dayDate = (key: string) => new Date(`${key}T12:00:00`);
const dayShort = (key: string) => dayDate(key).toLocaleDateString("it-IT", { day: "numeric", month: "short" });
const dayLong = (key: string) => dayDate(key).toLocaleDateString("it-IT", { weekday: "long", day: "numeric", month: "long" });
const hourLong = (key: string) => `ore ${key}-${Number(key) + 1}`;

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

function Ranking({ title, rows, empty, share }: { title: string; rows: Row[]; empty: string; share?: boolean }) {
  const max = Math.max(1, ...rows.map((r) => r.count));
  const total = Math.max(1, rows.reduce((s, r) => s + r.count, 0));
  return (
    <View style={styles.card}>
      <Text style={styles.cardTitle}>{title}</Text>
      {rows.length === 0 && <Text style={styles.note}>{empty}</Text>}
      {rows.map((r) => (
        <Pressable key={r.key} onPress={r.onPress} disabled={!r.onPress} style={{ marginTop: spacing.md }}>
          <View style={styles.rankHead}>
            <Text style={styles.rankLabel} numberOfLines={1}>{r.label}</Text>
            <Text style={styles.rankCount}>{num(r.count)}{share ? ` · ${Math.round((r.count / total) * 100)}%` : ""}</Text>
          </View>
          <View style={styles.track}><View style={[styles.rankBar, { width: `${(r.count / max) * 100}%` }]} /></View>
        </Pressable>
      ))}
    </View>
  );
}

function Tile({ label, value, before, hint }: { label: string; value: number; before?: number; hint?: string }) {
  const diff = before ? Math.round(((value - before) / before) * 100) : null;
  return (
    <View style={styles.tile}>
      <Text style={styles.tileLabel}>{label}</Text>
      <Text style={styles.tileValue}>{num(value)}</Text>
      <Text style={styles.note}>
        {diff !== null ? `${diff > 0 ? "▲ +" : diff < 0 ? "▼ " : ""}${diff}% sul periodo prima` : hint || " "}
      </Text>
    </View>
  );
}

export default function AdminVisitsScreen() {
  const router = useRouter();
  const { user, loading: authLoading, apiFetch } = useAuth();
  const [days, setDays] = useState(7);
  const [stats, setStats] = useState<Stats | null>(null);
  const [error, setError] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const request = useRef(0);
  const isAdmin = user?.role === "admin";

  const load = useCallback(async () => {
    const mine = ++request.current;     // a slow answer for the old period must not replace the new one
    let data: Stats | null = null;
    try {
      const r = await apiFetch(`/api/admin/visits?days=${days}`);
      if (r.ok) data = await r.json();
    } catch { /* shown below */ }
    if (mine !== request.current) return;
    if (data) setStats(data);
    setError(!data);
    setRefreshing(false);
  }, [apiFetch, days]);

  useEffect(() => {
    if (!isAdmin) return;
    load();
    const timer = setInterval(load, 60000);
    return () => clearInterval(timer);
  }, [isAdmin, load]);

  const goBack = () => (router.canGoBack() ? router.back() : router.replace("/discover"));
  const waiting = authLoading || (isAdmin && !error && stats?.days !== days);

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
          <View style={styles.periods}>
            {PERIODS.map((p) => (
              <Pressable
                key={p.days}
                onPress={() => setDays(p.days)}
                accessibilityRole="button"
                accessibilityState={{ selected: days === p.days }}
                style={[styles.period, days === p.days && styles.periodOn]}
                testID={`visits-period-${p.days}`}
              >
                <Text style={[styles.periodText, days === p.days && { color: "#fff" }]}>{p.label}</Text>
              </Pressable>
            ))}
          </View>

          {error && (
            <Pressable onPress={load} style={styles.card} testID="visits-error">
              <Text style={styles.cardTitle}>Dati non aggiornati</Text>
              <Text style={styles.note}>Il server non ha risposto. Tocca qui per riprovare.</Text>
            </Pressable>
          )}
          {waiting && <ActivityIndicator color={colors.brandPrimary} style={{ marginVertical: spacing.xxl }} />}

          {!waiting && stats && stats.days === days && (
            <>
              <View style={styles.live} testID="visits-active">
                <Ionicons name="pulse-outline" size={18} color={BAR} />
                <Text style={styles.liveText}>
                  <Text style={{ fontFamily: font(600) }}>{num(stats.active_now)}</Text>
                  {` ${stats.active_now === 1 ? "persona" : "persone"} negli ultimi ${stats.active_minutes} minuti`}
                </Text>
              </View>

              <View style={styles.tiles}>
                <Tile label="Visitatori" value={stats.totals.visitors} before={stats.previous?.visitors} />
                <Tile label="Visitatori del sito" value={stats.totals.site} before={stats.previous?.site} />
                <Tile label="Aperture dell'app" value={stats.totals.opens} before={stats.previous?.opens} />
                <Tile label="Pagine viste" value={stats.totals.views} before={stats.previous?.views} />
                <Tile label="Nuovi iscritti" value={stats.new_users} />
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
                  <Ranking
                    title="Eventi più visti" empty="Nessun evento aperto in questo periodo."
                    rows={stats.events.map((e) => ({ key: e.id, label: e.place ? `${e.label} · ${e.place}` : e.label, count: e.count, onPress: () => router.push(`/event/${e.id}` as any) }))}
                  />
                  <Ranking
                    title="Luoghi più visti" empty="Nessun luogo aperto in questo periodo."
                    rows={stats.places.map((p) => ({ key: p.id, label: p.place ? `${p.label} · ${p.place}` : p.label, count: p.count }))}
                  />
                  <Ranking title="Pagine più viste" empty="" rows={stats.screens} />
                  <Ranking title="Da dove arrivano" empty="Nessun dato." share rows={stats.sources.map((s) => ({ ...s, label: s.key }))} />
                  <Ranking title="Dispositivi" empty="Nessun dato." share rows={stats.devices.map((d) => ({ ...d, label: d.key }))} />
                </>
              )}

              <Text style={styles.note}>
                {stats.since ? `Conteggio attivo dal ${new Date(stats.since).toLocaleDateString("it-IT")}. ` : ""}
                Le visite sono anonime. Quelle degli admin non contano nella webapp, contano invece sul sito, dove non si entra con un account. Chi torna in giorni diversi vale un visitatore per ogni giorno.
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
