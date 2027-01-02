import React, { useEffect, useState } from "react";
import { View, Text, Image, StyleSheet, ScrollView, Pressable, Linking, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, accentFont, mottoFont, INK, LIME, LUCE, ON_DARK, TITLE } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { EventDay } from "@/src/components/EventText";
import { businessOf, eventsAround, ideasOf } from "@/src/aziende";
import { openOut } from "@/src/open-out";
import { t, localizedTitle, Lang } from "@/src/i18n";

// the same pictures are in public/foto-aziende (copied there by sito/genera.py) and on the site
const PHOTOS = Platform.OS === "web" ? "/foto-aziende/" : "https://luminerasardegna.it/img/aziende/";

/** Card of a business: what it does, the places it joins, the events around, how to reach it. */
export default function BusinessCard() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const b = businessOf(id);
  const [events, setEvents] = useState<any[]>([]);

  useEffect(() => {
    if (!b) return;
    const base = b.places.find((p) => p.base) || b.places[0];
    apiFetch(`/api/events?lat=${base.lat}&lon=${base.lon}&radius_km=25&when=all&light=1`)
      .then(async (r) => { if (r.ok) setEvents(eventsAround(b, await r.json()).slice(0, 5)); })
      .catch(() => { /* the card works without */ });
  }, [b, apiFetch]);

  const back = () => (router.canGoBack() ? router.back() : router.replace("/map"));

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="business-screen">
      <View style={styles.header}>
        <Pressable onPress={back} style={styles.iconBtn} accessibilityRole="button" accessibilityLabel={t(lang, "tab_map")} testID="business-back"><Ionicons name="chevron-back" size={22} color={INK} /></Pressable>
        <Text style={styles.headerTitle} numberOfLines={1}>{t(lang, "biz_one")}</Text>
      </View>
      {!b ? <Text style={[styles.text, { padding: spacing.lg }]}>{t(lang, "biz_missing")}</Text> : (
        <ScrollView contentContainerStyle={{ paddingBottom: 60 }}>
          <View style={styles.hero}>
            <Text style={styles.name}>{b.name}</Text>
            <Text style={styles.kind}>{b.kind}</Text>
            <Text style={styles.town}>{b.town}</Text>
            <Text style={styles.town}>{b.services.map((s) => t(lang, `biz_${s}`)).join(" · ")}</Text>
          </View>

          {b.photos.length > 0 && (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.photos}>
              {b.photos.map(([file, alt]) => <Image key={file} source={{ uri: `${PHOTOS}${file}` }} accessibilityLabel={alt} style={styles.photo} />)}
            </ScrollView>
          )}

          <View style={styles.body}>
            {b.about.map((p) => <Text key={p} style={styles.text}>{p}</Text>)}
            <View style={styles.actions}>
              <Pressable onPress={() => Linking.openURL(`https://wa.me/${b.phone.replace("+", "")}`)} style={styles.mainBtn} testID="business-whatsapp">
                <Ionicons name="logo-whatsapp" size={18} color="#FFFFFF" /><Text style={styles.mainBtnText}>{t(lang, "biz_write")}</Text>
              </Pressable>
              <Pressable onPress={() => Linking.openURL(`tel:${b.phone}`)} style={styles.btn} testID="business-call"><Ionicons name="call-outline" size={18} color={INK} /><Text style={styles.btnText}>{t(lang, "biz_call")}</Text></Pressable>
              {!!b.website && <Pressable onPress={() => openOut(b.website)} style={styles.btn} testID="business-site"><Ionicons name="globe-outline" size={18} color={INK} /><Text style={styles.btnText}>{t(lang, "biz_site")}</Text></Pressable>}
              {b.more.map(([name, url]) => (
                <Pressable key={url} onPress={() => openOut(url)} style={styles.btn}><Ionicons name="globe-outline" size={18} color={INK} /><Text style={styles.btnText}>{name}</Text></Pressable>
              ))}
              <Pressable onPress={() => Linking.openURL(b.instagram)} style={styles.btn} testID="business-instagram"><Ionicons name="logo-instagram" size={18} color={INK} /><Text style={styles.btnText}>Instagram</Text></Pressable>
              {!!b.facebook && <Pressable onPress={() => Linking.openURL(b.facebook)} style={styles.btn} testID="business-facebook"><Ionicons name="logo-facebook" size={18} color={INK} /><Text style={styles.btnText}>Facebook</Text></Pressable>}
            </View>
            {!!b.cin && <Text style={styles.soft} testID="business-cin">CIN: {b.cin}</Text>}

            <Text style={styles.section}>{t(lang, "biz_do")}</Text>
            {b.offers.map((o) => (
              <View key={o.name} style={styles.offer}><Text style={styles.offerName}>{o.name}</Text><Text style={styles.text}>{o.text}</Text></View>
            ))}

            <Text style={styles.section}>{t(lang, "biz_grow")}</Text>
            {b.grow.map((g) => (
              <View key={g} style={styles.growRow}><Ionicons name="leaf-outline" size={18} color={colors.success} style={{ marginTop: 3 }} /><Text style={[styles.text, { flex: 1 }]}>{g}</Text></View>
            ))}

            <Text style={styles.section}>{t(lang, "biz_places")}</Text>
            <View>
              {b.places.map((p, i) => (
                <View key={p.name} style={styles.stop}>
                  <View style={styles.rail}>
                    <View style={[styles.wire, i === 0 && { backgroundColor: "transparent" }]} />
                    <View style={[styles.knot, p.base && styles.knotBase]} />
                    <View style={[styles.wire, { flex: 1 }, i === b.places.length - 1 && { backgroundColor: "transparent" }]} />
                  </View>
                  <View style={{ flex: 1, paddingBottom: spacing.lg }}><Text style={styles.stopName}>{p.name}</Text><Text style={styles.soft}>{p.text}</Text></View>
                </View>
              ))}
            </View>
            <Pressable onPress={() => router.push({ pathname: "/map", params: { azienda: b.id } })} style={[styles.btn, { alignSelf: "flex-start" }]} testID="business-map">
              <Ionicons name="map-outline" size={18} color={INK} /><Text style={styles.btnText}>{t(lang, "biz_on_map")}</Text>
            </Pressable>

            {([["biz_own", events.filter((e) => b.events.includes(e.id))], ["biz_near", events.filter((e) => !b.events.includes(e.id))]] as [string, any[]][]).map(([head, list]) => list.length > 0 && (
              <View key={head} style={{ gap: spacing.md }}>
                <Text style={styles.section}>{t(lang, head)}</Text>
                {list.map((e) => (
              <Pressable key={e.id} onPress={() => router.push({ pathname: "/event/[id]", params: { id: e.id } })} style={styles.event} testID={`business-event-${e.id}`}>
                <EventDay id={e.id} start={e.start_datetime} end={e.end_datetime} lang={lang} />
                <View style={{ flex: 1 }}><Text style={styles.stopName} numberOfLines={2}>{localizedTitle(lang as Lang, e)}</Text><Text style={styles.soft} numberOfLines={1}>{e.location_name}</Text></View>
                <Ionicons name="chevron-forward" size={16} color={colors.muted} />
              </Pressable>
                ))}
              </View>
            ))}

            {ideasOf(b.id).length > 0 && <><Text style={styles.section}>{t(lang, "biz_ideas")}</Text><Text style={styles.soft}>{t(lang, "biz_ideas_note")}</Text></>}
            {ideasOf(b.id).map((x) => (
              <View key={x.id} style={styles.idea} testID={`business-idea-${x.id}`}>
                <Text style={styles.ideaTag}>{t(lang, "biz_idea")}</Text>
                <Text style={styles.offerName}>{x.title}</Text>
                <Text style={styles.text}>{x.text}</Text>
                <Text style={styles.soft}>{x.when}</Text>
                <Pressable onPress={() => Linking.openURL(`mailto:luminerasardegna@gmail.com?subject=${encodeURIComponent(`${t(lang, "biz_idea_yes")}: ${x.title}`)}`)} style={[styles.btn, { alignSelf: "flex-start", marginTop: spacing.sm }]}><Text style={styles.btnText}>{t(lang, "biz_idea_yes")}</Text></Pressable>
              </View>
            ))}
          </View>
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  headerTitle: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 28, color: INK },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  hero: { backgroundColor: INK, paddingHorizontal: spacing.lg, paddingVertical: spacing.xl, gap: spacing.xs },
  name: { fontFamily: titleFont(700), fontSize: 32, lineHeight: 38, color: LUCE },
  kind: { fontFamily: mottoFont(), fontSize: 17, lineHeight: 24, color: ON_DARK },
  town: { fontFamily: font(400), fontSize: 14, color: ON_DARK },
  photos: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg, gap: spacing.sm },
  photo: { width: 264, height: 176, borderRadius: radius.lg, backgroundColor: colors.surfaceTertiary },
  body: { padding: spacing.lg, gap: spacing.md },
  text: { fontFamily: font(400), fontSize: 15, lineHeight: 23, color: colors.onSurface },
  soft: { fontFamily: font(400), fontSize: 13, lineHeight: 19, color: colors.onSurfaceTertiary },
  section: { fontFamily: accentFont(), fontSize: 21, lineHeight: 26, color: TITLE, marginTop: spacing.lg },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm, marginTop: spacing.xs },
  mainBtn: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 46, paddingHorizontal: spacing.lg, borderRadius: radius.pill, backgroundColor: colors.brandPrimary },
  mainBtnText: { fontFamily: font(500), fontSize: 14, color: "#FFFFFF" },
  btn: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 46, paddingHorizontal: spacing.lg, borderRadius: radius.pill, borderWidth: 1, borderColor: INK },
  btnText: { fontFamily: font(500), fontSize: 14, color: INK },
  idea: { borderWidth: 1.5, borderStyle: "dashed", borderColor: INK, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.xs },
  ideaTag: { alignSelf: "flex-start", fontFamily: font(500), fontSize: 12, color: INK, backgroundColor: LUCE, borderRadius: radius.pill, paddingHorizontal: spacing.md, paddingVertical: 3 },
  growRow: { flexDirection: "row", gap: spacing.sm },
  offer: { borderTopWidth: 1, borderTopColor: colors.border, paddingTop: spacing.md, gap: 2 },
  offerName: { fontFamily: font(600), fontSize: 16, color: INK },
  stop: { flexDirection: "row", gap: spacing.md },
  rail: { width: 20, alignItems: "center" },
  wire: { width: 3, height: 4, backgroundColor: INK },
  knot: { width: 14, height: 14, borderRadius: 7, borderWidth: 3, borderColor: INK, backgroundColor: "#FFFFFF" },
  knotBase: { backgroundColor: LUCE, width: 20, height: 20, borderRadius: 10 },
  stopName: { fontFamily: font(600), fontSize: 15, lineHeight: 21, color: INK },
  event: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.sm, paddingRight: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border },
});
