import React, { useCallback, useEffect, useRef, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, TextInput, Platform } from "react-native";
import { openOut, warmUp } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, TERRA_DEEP, INK, LIME, HEAD_SOFT, accentFont, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { findTrails, plain, trailFacts, Found, Trail } from "@/src/sentieri";
import { THEMES, ThemeId, Percorso } from "@/src/percorsi";

const PLACES_SHORT = 6;
const LOCALES: Record<string, string> = { it: "it-IT", en: "en-GB", de: "de-DE", fr: "fr-FR", es: "es-ES" };
const TRAILS_STEP = 20;
const EXAMPLES = ["Supramonte", "Cala Luna", "Gorropu", "Gennargentu", "Santa Barbara"];

// Itineraries by theme (wild, literary, history...) and search of the trails: also links to share, /itinerari?tema=letterari and /itinerari?q=gorropu
export default function ItinerariScreen({ asTab = false }: { asTab?: boolean }) {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const { tema, q } = useLocalSearchParams<{ tema?: string; q?: string }>();
  const first = THEMES.some((x) => x.id === tema) ? (tema as ThemeId) : null;
  const [theme, setTheme] = useState<ThemeId | null>(first);
  const [data, setData] = useState<Percorso[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [allPlaces, setAllPlaces] = useState(false);
  const scroll = useRef<ScrollView>(null);
  const [search, setSearch] = useState(q || "");
  const [found, setFound] = useState<Found | null>(null);
  const [trailsFailed, setTrailsFailed] = useState(false);
  const [shown, setShown] = useState(TRAILS_STEP);
  const [again, setAgain] = useState(0);
  const query = search.trim();
  useEffect(() => {
    setShown(TRAILS_STEP); setTrailsFailed(false);
    if (!query) { setFound(null); return; }
    let on = true;    // an answer to an older text is dropped
    const id = setTimeout(() => {
      findTrails(query).then((f) => { if (on) setFound(f); }).catch(() => { if (on) { setFound(null); setTrailsFailed(true); } });
    }, 200);
    return () => { on = false; clearTimeout(id); };
  }, [query, again]);

  const load = useCallback(async () => {
    setFailed(false);
    try {
      const r = await apiFetch("/api/percorsi");
      if (r.ok) setData(await r.json());
      else setFailed(true);
    } catch { setFailed(true); }
  }, [apiFetch]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (theme) warmUp("https://www.sardegnaturismo.it"); }, [theme]);

  const searchFor = (text: string) => { setTheme(null); setSearch(text); scroll.current?.scrollTo({ y: 0, animated: false }); };
  const pick = (id: ThemeId | null) => { setSearch(""); setTheme(id); setAllPlaces(false); scroll.current?.scrollTo({ y: 0, animated: false }); };
  const back = () => {
    if (query && !q) setSearch("");
    else if (theme && !first) pick(null);
    else if (router.canGoBack()) router.back();
    else router.replace("/discover");
  };
  const create = () => router.push({ pathname: "/itinerary", params: theme ? { gusti: t(lang, `perc_${theme}_like`) } : {} });

  const meta = THEMES.find((x) => x.id === theme);
  const cur = data?.find((x) => x.id === theme);
  const places = cur ? (allPlaces ? cur.places : cur.places.slice(0, PLACES_SHORT)) : [];

  // the routes and places of the themes that have the words of the search
  const words = plain(query).split(" ").filter((w) => w.length > 2);
  const has = (text: string) => words.length > 0 && words.every((w) => ` ${plain(text)}`.includes(` ${w}`));
  const others = new Map<string, { title: string; sub: string; url: string }>();
  for (const x of data || []) {
    for (const r of x.routes) if (has(r.title)) others.set(r.url, { title: r.title, sub: "Sardegna Turismo", url: r.url });
    for (const p of x.places) if (has(`${p.name} ${p.city}`)) others.set(p.id, { title: p.name, sub: `${p.city} · ${p.source_name}`, url: p.source_url });
  }

  const trailRow = (x: Trail) => (
    <Pressable key={x.url} onPress={() => openOut(x.url)} style={styles.row} accessibilityRole="link" testID="trail-row">
      <Ionicons name={x.kind === "s" ? "trail-sign-outline" : "footsteps-outline"} size={20} color="#0E7D6E" />
      <View style={{ flex: 1 }}>
        <Text style={styles.rowTitle}>{x.title}</Text>
        <Text style={styles.rowText}>{[x.town, trailFacts(x, LOCALES[lang] || "it-IT")].filter(Boolean).join(" · ")}</Text>
        {x.closed ? <Text style={styles.closed}>{t(lang, "trail_closed")}</Text> : null}
      </View>
      {x.code ? <Text style={styles.code}>{x.code}</Text> : null}
      <Ionicons name="open-outline" size={16} color={colors.muted} />
    </Pressable>
  );
  const results = (
    <View testID="trail-results">
      {trailsFailed ? <Pressable onPress={() => setAgain((n) => n + 1)} testID="trail-retry"><Text style={styles.empty}>{t(lang, "trail_error")}</Text></Pressable>
        : !found ? <ActivityIndicator style={{ marginTop: spacing.xl }} color={colors.brandPrimary} />
        : (
          <>
            {found.trails.length > 0 ? <Text style={styles.section}>{t(lang, "trail_title")} ({found.trails.length})</Text>
              : found.near.length > 0 ? null : <Text style={[styles.empty, { textAlign: "left", marginTop: spacing.lg }]} testID="trail-none">{t(lang, "trail_none")}</Text>}
            {found.trails.slice(0, shown).map(trailRow)}
            {found.near.length > 0 && found.trails.length <= shown ? (
              <>
                <Text style={styles.section}>{t(lang, "trail_near")} {found.nearName}</Text>
                {found.near.slice(0, shown).map(trailRow)}
              </>
            ) : null}
            {Math.max(found.trails.length, found.near.length) > shown && (
              <Pressable onPress={() => setShown((n) => n + TRAILS_STEP)} style={styles.more} testID="trail-more">
                <Text style={styles.moreText}>{t(lang, "trail_more")}</Text>
              </Pressable>
            )}
            {found.trails.length + found.near.length > 0 ? <Text style={styles.note}>{t(lang, "trail_note")}</Text> : null}
          </>
        )}
      {others.size > 0 && <Text style={styles.section}>{t(lang, "trail_more_places")}</Text>}
      {[...others.entries()].slice(0, 12).map(([id, o]) => (
        <Pressable key={id} onPress={() => openOut(o.url)} style={styles.row} accessibilityRole="link" testID="trail-other">
          <Ionicons name="location-outline" size={20} color="#0E7D6E" />
          <View style={{ flex: 1 }}>
            <Text style={styles.rowTitle}>{o.title}</Text>
            <Text style={styles.rowSource}>{o.sub}</Text>
          </View>
          <Ionicons name="open-outline" size={16} color={colors.muted} />
        </Pressable>
      ))}
    </View>
  );

  const createBox = (
    <Pressable onPress={create} style={styles.create} testID="itinerari-create">
      <Ionicons name="sparkles-outline" size={18} color="#fff" />
      <View style={{ flex: 1 }}>
        <Text style={styles.createTitle}>{t(lang, "perc_create")}</Text>
        <Text style={styles.createText}>{t(lang, "perc_create_sub")}</Text>
      </View>
      <Ionicons name="chevron-forward" size={18} color="#fff" />
    </Pressable>
  );

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="itinerari-screen">
      <View style={styles.header}>
        {(!asTab || !!meta || !!query) && (
          <Pressable onPress={back} style={styles.iconBtn} testID="itinerari-back">
            <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
          </Pressable>
        )}
        <View style={{ flex: 1 }}>
          <Text style={[styles.title, asTab && { fontSize: 30, lineHeight: 36 }]}>{t(lang, "perc_title")}</Text>
          {!meta && !query ? <Text style={styles.subtitle}>{t(lang, "perc_intro")}</Text> : null}
        </View>
      </View>

      <ScrollView ref={scroll} contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <View style={styles.searchBar} testID="trail-search-bar">
          <Ionicons name="search" size={18} color={INK} />
          <TextInput value={search} onChangeText={(v) => { setTheme(null); setSearch(v); }} placeholder={t(lang, "trail_search")} placeholderTextColor="#5A6C88"
            accessibilityLabel={t(lang, "trail_search")} style={styles.searchInput} returnKeyType="search" autoCorrect={false} testID="trail-search-input" />
          {search.length > 0 && (
            <Pressable onPress={() => setSearch("")} hitSlop={12} testID="trail-search-clear"><Ionicons name="close-circle" size={20} color={INK} /></Pressable>
          )}
        </View>
        {query ? results : !meta ? (
          <>
            <Text style={styles.tryText}>{t(lang, "trail_try")}</Text>
            <View style={styles.examples}>
              {EXAMPLES.map((x) => (
                <Pressable key={x} onPress={() => searchFor(x)} style={styles.chip} testID={`trail-example-${x}`}><Text style={styles.chipText}>{x}</Text></Pressable>
              ))}
              <Pressable onPress={() => searchFor("sentieri")} style={[styles.chip, { borderColor: TITLE }]} testID="trail-all"><Text style={[styles.chipText, { color: TITLE }]}>{t(lang, "trail_all")}</Text></Pressable>
            </View>
            <View style={styles.themesBox} testID="itinerari-temi">
            <View style={styles.grid}>
              {THEMES.map((x) => (
                <Pressable key={x.id} onPress={() => pick(x.id)} style={[styles.tile, { backgroundColor: x.color + "17" }]} testID={`tema-${x.id}`}>
                  <Ionicons name={x.icon as any} size={18} color={x.color} style={styles.tileIcon} />
                  <View>
                    <Text style={[styles.tileTitle, { color: INK }]}>{t(lang, `perc_${x.id}`)}</Text>
                    <Text style={[styles.tileText, { color: INK }]}>{t(lang, `perc_${x.id}_sub`)}</Text>
                  </View>
                </Pressable>
              ))}
            </View>
            <Pressable onPress={() => router.push("/cultura")} style={[styles.create, { backgroundColor: "#0E728217", marginTop: 12, paddingVertical: 13 }]} testID="itinerari-cultura">
              <Ionicons name="library-outline" size={18} color="#0E7282" />
              <View style={{ flex: 1 }}>
                <Text style={[styles.createTitle, { color: INK }]}>{t(lang, "cult_title")}</Text>
              </View>
            </Pressable>
            </View>
            <View style={{ height: 30 }} />
            {createBox}
          </>
        ) : (
          <>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
              {THEMES.map((x) => (
                <Pressable key={x.id} onPress={() => pick(x.id)} style={[styles.chip, x.id === theme && { backgroundColor: x.color, borderColor: x.color }]} testID={`tema-chip-${x.id}`}>
                  <Text style={[styles.chipText, x.id === theme && { color: "#fff" }]}>{t(lang, `perc_${x.id}`)}</Text>
                </Pressable>
              ))}
            </ScrollView>
            <View style={[styles.hero, { backgroundColor: meta.color }]}>
              <Ionicons name={meta.icon as any} size={32} color="#fff" />
              <View style={{ flex: 1 }}>
                <Text style={styles.heroTitle}>{t(lang, `perc_${meta.id}`)}</Text>
                <Text style={styles.tileText}>{t(lang, `perc_${meta.id}_sub`)}</Text>
              </View>
            </View>
            {createBox}
            {theme === "wild" ? (
              <Pressable onPress={() => searchFor("sentieri")} style={[styles.more, { marginTop: spacing.md }]} testID="wild-trails"><Text style={styles.moreText}>{t(lang, "trail_all")}</Text></Pressable>
            ) : null}

            {!data && !failed ? <ActivityIndicator style={{ marginTop: spacing.xl }} color={colors.brandPrimary} /> : null}
            {failed ? <Pressable onPress={load}><Text style={styles.empty}>{t(lang, "pwd_error")}</Text></Pressable> : null}

            {cur ? (
              <>
                <Text style={styles.section}>{t(lang, "perc_routes")}</Text>
                {cur.routes.map((r) => (
                  <Pressable key={r.url} onPress={() => openOut(r.url)} style={styles.row} testID="percorso-route">
                    <Ionicons name="trail-sign-outline" size={20} color={meta.color} />
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle}>{r.title}</Text>
                      <Text style={styles.rowSource}>Sardegna Turismo</Text>
                    </View>
                    <Ionicons name="open-outline" size={16} color={colors.muted} />
                  </Pressable>
                ))}

                {places.length > 0 && <Text style={styles.section}>{t(lang, "perc_places")}</Text>}
                {places.map((p) => (
                  <Pressable key={p.id} onPress={() => openOut(p.source_url)} style={styles.row} testID="percorso-place">
                    <Ionicons name="location-outline" size={20} color={meta.color} />
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle}>{p.name}</Text>
                      <Text style={styles.rowText}>{p.description}</Text>
                      <Text style={styles.rowSource}>{p.city} · {p.source_name}</Text>
                    </View>
                    <Ionicons name="open-outline" size={16} color={colors.muted} />
                  </Pressable>
                ))}
                {cur.places.length > PLACES_SHORT && !allPlaces && (
                  <Pressable onPress={() => setAllPlaces(true)} style={styles.more} testID="percorso-more">
                    <Text style={styles.moreText}>{t(lang, "perc_all_places")} ({cur.places.length})</Text>
                  </Pressable>
                )}

                {cur.links.length > 0 && <Text style={styles.section}>{t(lang, "itin_more")}</Text>}
                {cur.links.map((l) => (
                  <Pressable key={l.url} onPress={() => openOut(l.url)} style={styles.row} testID="percorso-link">
                    <Ionicons name="library-outline" size={20} color={meta.color} />
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle}>{l.title}</Text>
                      <Text style={styles.rowSource}>{l.source}</Text>
                    </View>
                    <Ionicons name="open-outline" size={16} color={colors.muted} />
                  </Pressable>
                ))}
              </>
            ) : null}
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  themesBox: { marginTop: 8 },
  searchBar: { flexDirection: "row", alignItems: "center", gap: 10, height: 48, borderRadius: 24, borderWidth: 1, borderColor: "#E691A8", backgroundColor: "#FFFFFF", paddingHorizontal: 14, marginTop: 6, marginBottom: 12 },
  searchInput: { flex: 1, minWidth: 0, height: 46, fontFamily: font(400), fontSize: 16, color: INK, paddingVertical: 0, ...(Platform.OS === "web" ? ({ outlineStyle: "none" } as any) : null) },
  tryText: { fontFamily: font(400), fontSize: 13, color: HEAD_SOFT, marginBottom: 8 },
  examples: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm, marginBottom: 12 },
  closed: { fontFamily: font(600), fontSize: 13, color: "#A3283F", marginTop: 3 },
  code: { fontFamily: font(600), fontSize: 12.5, color: colors.onSurfaceTertiary },
  note: { fontFamily: font(400), fontSize: 13, lineHeight: 19, color: colors.onSurfaceTertiary, marginTop: spacing.md },
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flexShrink: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  subtitle: { fontFamily: mottoFont(), fontSize: 16, lineHeight: 21, color: HEAD_SOFT, marginTop: 2 },
  scroll: { padding: spacing.lg, paddingTop: spacing.sm, paddingBottom: 110 },
  intro: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurfaceTertiary, marginTop: -6, marginBottom: spacing.md },
  grid: { flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: 12 },
  tile: { width: "48.6%", minHeight: 104, borderRadius: radius.lg, paddingVertical: 14, paddingHorizontal: 13, justifyContent: "flex-end" },
  tileIcon: { position: "absolute", top: 12, right: 12, opacity: 0.9 },
  tileTitle: { fontFamily: titleFont(700), fontSize: 20, lineHeight: 25, color: "#fff", paddingRight: 20 },
  tileText: { fontFamily: font(400), fontSize: 12.5, lineHeight: 17, color: "#fff", marginTop: 3 },
  create: { flexDirection: "row", alignItems: "center", gap: 10, backgroundColor: BRAND_GREEN, borderRadius: radius.lg, paddingVertical: 13, paddingHorizontal: 14, marginTop: 12 },
  createTitle: { fontFamily: font(600), fontSize: 15, color: "#fff" },
  createText: { fontFamily: font(400), fontSize: 12, color: "#fff", marginTop: 1 },
  chips: { gap: spacing.sm, paddingBottom: spacing.md },
  chip: { paddingHorizontal: spacing.md, paddingVertical: 9, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  chipText: { fontFamily: font(600), fontSize: 13.5, color: colors.onSurfaceTertiary },
  hero: { flexDirection: "row", alignItems: "center", gap: spacing.md, borderRadius: radius.lg, padding: spacing.lg },
  heroTitle: { fontFamily: titleFont(700), fontSize: 19, color: "#fff" },
  section: { fontFamily: accentFont(), fontSize: 17, color: TITLE, marginTop: spacing.xl, marginBottom: spacing.sm },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, padding: spacing.md, marginBottom: spacing.sm },
  rowTitle: { fontFamily: font(600), fontSize: 15, lineHeight: 20, color: colors.onSurfaceTertiary },
  rowText: { fontFamily: font(400), fontSize: 13.5, lineHeight: 19, color: colors.onSurfaceTertiary, marginTop: 2 },
  rowSource: { fontFamily: font(400), fontSize: 12.5, color: colors.onSurfaceTertiary, marginTop: 3 },
  more: { alignSelf: "center", paddingHorizontal: spacing.lg, paddingVertical: 11, borderRadius: radius.pill, borderWidth: 1, borderColor: TITLE, marginTop: spacing.xs },
  moreText: { fontFamily: font(600), fontSize: 13.5, color: TITLE },
  empty: { textAlign: "center", marginTop: spacing.xl, fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
});
