import React, { useCallback, useState } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, TextInput, Alert, Modal, ScrollView, KeyboardAvoidingView, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import MaterialCommunityIcons from "@react-native-vector-icons/material-design-icons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, LIME, HEAD_SOFT, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Poi = {
  id: string; name: string; kind: string; description?: string;
  latitude: number; longitude: number; source_name?: string; source_url?: string;
  city?: string; image_url?: string | null;
};

const KINDS = ["museum", "beach", "viewpoint", "attraction", "restaurant"];

export default function AdminPlacesScreen() {
  const router = useRouter();
  const { user, lang, apiFetch } = useAuth();
  const [items, setItems] = useState<Poi[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState<Partial<Poi> | null>(null);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    const r = await apiFetch("/api/admin/pois");
    if (r.ok) setItems(await r.json());
    setLoading(false);
  }, [apiFetch]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const save = async () => {
    if (!editing?.name || editing.latitude == null || editing.longitude == null) {
      Alert.alert("", "Nome, latitudine e longitudine sono obbligatori");
      return;
    }
    setSaving(true);
    const body = {
      name: editing.name, kind: editing.kind || "attraction",
      latitude: Number(editing.latitude), longitude: Number(editing.longitude),
      description: editing.description || "", city: editing.city || "",
      source_url: editing.source_url || "", source_name: editing.source_name || "",
      image_url: editing.image_url || "",
    };
    const isNew = !editing.id;
    const r = await apiFetch(isNew ? "/api/admin/pois" : `/api/admin/pois/${editing.id}`, {
      method: isNew ? "POST" : "PATCH",
      body: JSON.stringify(body),
    });
    setSaving(false);
    if (r.ok) { setEditing(null); load(); }
    else Alert.alert("", "Errore nel salvataggio");
  };

  const remove = (p: Poi) => {
    const doDelete = async () => {
      const r = await apiFetch(`/api/admin/pois/${p.id}`, { method: "DELETE" });
      if (r.ok) load();
    };
    if (Platform.OS === "web") {
      // eslint-disable-next-line no-alert
      if (window.confirm(t(lang, "place_delete_confirm"))) doDelete();
      return;
    }
    Alert.alert("", t(lang, "place_delete_confirm"), [
      { text: "Annulla", style: "cancel" },
      { text: "Elimina", style: "destructive", onPress: doDelete },
    ]);
  };

  if (user?.role !== "admin") {
    return (
      <SafeAreaView style={styles.container}><View style={styles.center}>
        <Text style={styles.metaText}>Admin only</Text>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.addBtn}><Text style={styles.addText}>Close</Text></Pressable>
      </View></SafeAreaView>
    );
  }

  const kindIcon = (k: string) => k === "museum" ? "bank" : k === "beach" ? "umbrella-beach" : k === "viewpoint" ? "binoculars" : k === "restaurant" ? "silverware-fork-knife" : "map-marker";

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-places-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="places-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>{t(lang, "admin_places")}</Text>
          <Text style={styles.subtitle}>{items.length} · {t(lang, "admin_places_sub")}</Text>
        </View>
        <Pressable onPress={() => setEditing({ kind: "museum" })} style={styles.iconBtn} testID="place-add-btn"><Ionicons name="add" size={24} color={colors.brandPrimary} /></Pressable>
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <FlatList
          data={items}
          keyExtractor={(p) => p.id}
          contentContainerStyle={{ padding: spacing.lg, paddingBottom: 40, gap: spacing.sm }}
          renderItem={({ item }) => (
            <View style={styles.card} testID={`place-${item.id}`}>
              {item.image_url ? (
                <Image source={{ uri: item.image_url }} style={styles.thumb} contentFit="cover" />
              ) : (
                <View style={[styles.thumb, styles.thumbPlaceholder]}><MaterialCommunityIcons name={kindIcon(item.kind) as any} size={22} color={BRAND_GREEN} /></View>
              )}
              <View style={{ flex: 1 }}>
                <Text style={styles.cardTitle} numberOfLines={1}>{item.name}</Text>
                <Text style={styles.cardMeta} numberOfLines={1}>{item.kind}{item.city ? ` · ${item.city}` : ""}</Text>
              </View>
              <Pressable onPress={() => setEditing(item)} style={styles.smallBtn} testID={`place-edit-${item.id}`}><Ionicons name="create-outline" size={18} color={colors.onSurface} /></Pressable>
              <Pressable onPress={() => remove(item)} style={styles.smallBtn} testID={`place-del-${item.id}`}><Ionicons name="trash-outline" size={18} color={colors.error} /></Pressable>
            </View>
          )}
        />
      )}

      <Modal visible={!!editing} animationType="slide" transparent onRequestClose={() => setEditing(null)}>
        <KeyboardAvoidingView style={styles.modalWrap} behavior={Platform.OS === "ios" ? "padding" : undefined}>
          <View style={styles.sheet}>
            <View style={styles.sheetHead}>
              <Text style={styles.sheetTitle}>{editing?.id ? t(lang, "place_edit") : t(lang, "place_add")}</Text>
              <Pressable onPress={() => setEditing(null)} testID="place-close"><Ionicons name="close" size={24} color={colors.onSurface} /></Pressable>
            </View>
            <ScrollView contentContainerStyle={{ gap: spacing.sm, paddingBottom: spacing.lg }} keyboardShouldPersistTaps="handled">
              <Field label={t(lang, "place_name")} value={editing?.name || ""} onChange={(v) => setEditing((e) => ({ ...e, name: v }))} testID="pf-name" />
              <View style={styles.kindRow}>
                {KINDS.map((k) => (
                  <Pressable key={k} onPress={() => setEditing((e) => ({ ...e, kind: k }))} style={[styles.kindChip, editing?.kind === k && styles.kindChipActive]} testID={`pf-kind-${k}`}>
                    <Text style={[styles.kindText, editing?.kind === k && { color: colors.onSurfaceInverse }]}>{k}</Text>
                  </Pressable>
                ))}
              </View>
              <Field label={t(lang, "place_city")} value={editing?.city || ""} onChange={(v) => setEditing((e) => ({ ...e, city: v }))} testID="pf-city" />
              <Field label={t(lang, "place_desc")} value={editing?.description || ""} onChange={(v) => setEditing((e) => ({ ...e, description: v }))} multiline testID="pf-desc" />
              <View style={{ flexDirection: "row", gap: spacing.sm }}>
                <View style={{ flex: 1 }}><Field label={t(lang, "place_lat")} value={editing?.latitude != null ? String(editing.latitude) : ""} onChange={(v) => setEditing((e) => ({ ...e, latitude: v as any }))} keyboardType="numbers-and-punctuation" testID="pf-lat" /></View>
                <View style={{ flex: 1 }}><Field label={t(lang, "place_lon")} value={editing?.longitude != null ? String(editing.longitude) : ""} onChange={(v) => setEditing((e) => ({ ...e, longitude: v as any }))} keyboardType="numbers-and-punctuation" testID="pf-lon" /></View>
              </View>
              <Field label={t(lang, "place_link")} value={editing?.source_url || ""} onChange={(v) => setEditing((e) => ({ ...e, source_url: v }))} testID="pf-link" />
              <Pressable onPress={save} disabled={saving} style={[styles.saveBtn, saving && { opacity: 0.6 }]} testID="place-save">
                <Text style={styles.saveText}>{saving ? "..." : t(lang, "place_save")}</Text>
              </Pressable>
            </ScrollView>
          </View>
        </KeyboardAvoidingView>
      </Modal>
    </SafeAreaView>
  );
}

function Field({ label, value, onChange, multiline, keyboardType, testID }: any) {
  return (
    <View>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        value={value}
        onChangeText={onChange}
        style={[styles.input, multiline && { height: 70, textAlignVertical: "top" }]}
        multiline={multiline}
        keyboardType={keyboardType}
        placeholderTextColor={colors.muted}
        testID={testID}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flexShrink: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  subtitle: { fontFamily: mottoFont(), fontSize: 13, color: HEAD_SOFT},
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.md },
  metaText: { fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  card: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.sm },
  thumb: { width: 50, height: 50, borderRadius: radius.md, backgroundColor: colors.surfaceTertiary },
  thumbPlaceholder: { alignItems: "center", justifyContent: "center", backgroundColor: BRAND_GREEN + "18" },
  cardTitle: { fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  cardMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  smallBtn: { width: 36, height: 36, borderRadius: radius.pill, alignItems: "center", justifyContent: "center", backgroundColor: colors.surfaceTertiary },
  addBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 10, paddingHorizontal: spacing.xl },
  addText: { color: colors.onBrandPrimary, fontFamily: font(500) },
  modalWrap: { flex: 1, justifyContent: "flex-end", backgroundColor: "rgba(0,0,0,0.4)" },
  sheet: { backgroundColor: colors.surface, borderTopLeftRadius: radius.lg, borderTopRightRadius: radius.lg, padding: spacing.lg, maxHeight: "88%" },
  sheetHead: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginBottom: spacing.md },
  sheetTitle: { fontFamily: titleFont(700), fontSize: 18, color: TITLE },
  label: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, marginBottom: 4 },
  input: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, paddingHorizontal: spacing.md, paddingVertical: 10, fontFamily: font(400), fontSize: 14, color: colors.onSurface },
  kindRow: { flexDirection: "row", flexWrap: "wrap", gap: spacing.xs },
  kindChip: { paddingHorizontal: spacing.md, height: 32, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, alignItems: "center", justifyContent: "center" },
  kindChipActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  kindText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  saveBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center", marginTop: spacing.sm },
  saveText: { color: colors.onBrandPrimary, fontFamily: font(600), fontSize: 15 },
});
