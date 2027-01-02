import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  View, Text, StyleSheet, TextInput, Pressable, ActivityIndicator,
  KeyboardAvoidingView, Platform, ScrollView,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, INK, LIME, HEAD_SOFT, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import AdultAsk from "@/src/components/AdultAsk";

type Msg = { role: "user" | "assistant"; content: string };

export default function AssistantScreen() {
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loc, setLoc] = useState<{ lat: number; lon: number } | null>(null);
  const [askAdult, setAskAdult] = useState(false);
  const scrollRef = useRef<ScrollView>(null);

  useEffect(() => {
    setMessages([{ role: "assistant", content: t(lang, "ai_intro") }]);
  }, [lang]);

  useEffect(() => {
    (async () => {
      try {
        const { status } = await Location.getForegroundPermissionsAsync();
        if (status === "granted") {
          const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
          setLoc({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        }
      } catch { /* silent */ }
    })();
  }, []);

  const scrollToEnd = useCallback(() => {
    requestAnimationFrame(() => scrollRef.current?.scrollToEnd({ animated: true }));
  }, []);

  const send = async (adult = !!user?.adult_ok) => {
    const text = input.trim();
    if (!text || sending) return;
    if (!user) { router.push("/auth"); return; }
    if (!adult) { setAskAdult(true); return; }
    setInput("");
    setMessages((m) => [...m, { role: "user", content: text }]);
    setSending(true);
    scrollToEnd();
    try {
      const r = await apiFetch("/api/ai/chat", {
        method: "POST",
        body: JSON.stringify({ message: text, session_id: sessionId, lang, lat: loc?.lat, lon: loc?.lon }),
      });
      if (r.ok) {
        const data = await r.json();
        setSessionId(data.session_id);
        setMessages((m) => [...m, { role: "assistant", content: data.reply || "…" }]);
      } else {
        setMessages((m) => [...m, { role: "assistant", content: "⚠️" }]);
      }
    } catch {
      setMessages((m) => [...m, { role: "assistant", content: "⚠️" }]);
    } finally {
      setSending(false);
      scrollToEnd();
    }
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="assistant-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="assistant-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <View style={styles.headerTitleWrap}>
          <Text style={styles.title}>{t(lang, "ai_assistant")}</Text>
          <Text style={styles.subtitle}>{t(lang, "ai_assistant_sub")}</Text>
        </View>
        <View style={styles.aiBadge}><Ionicons name="sparkles" size={13} color="#fff" /></View>
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <ScrollView
          ref={scrollRef}
          contentContainerStyle={styles.scroll}
          onContentSizeChange={scrollToEnd}
          keyboardShouldPersistTaps="handled"
        >
          {messages.map((m, i) => (
            <View key={i} style={[styles.bubble, m.role === "user" ? styles.userBubble : styles.aiBubble]} testID={`msg-${m.role}-${i}`}>
              <Text style={[styles.bubbleText, m.role === "user" && styles.userText]}>{m.content}</Text>
            </View>
          ))}
          {sending && (
            <View style={[styles.bubble, styles.aiBubble, styles.thinking]}>
              <ActivityIndicator size="small" color={BRAND_GREEN} />
              <Text style={styles.thinkingText}>{t(lang, "ai_thinking")}</Text>
            </View>
          )}
        </ScrollView>

        <Text style={styles.aiNote} testID="assistant-ai-note">{t(lang, "ai_note")}</Text>
        <View style={styles.inputBar}>
          <TextInput
            value={input}
            onChangeText={setInput}
            style={styles.input}
            placeholder={t(lang, "ai_ask_ph")}
            placeholderTextColor={colors.muted}
            multiline
            onSubmitEditing={() => send()}
            testID="assistant-input"
          />
          <Pressable onPress={() => send()} disabled={sending || !input.trim()} style={[styles.sendBtn, (sending || !input.trim()) && { opacity: 0.5 }]} testID="assistant-send">
            <Ionicons name="arrow-up" size={20} color="#fff" />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
      <AdultAsk visible={askAdult} onClose={() => setAskAdult(false)} onYes={() => { setAskAdult(false); send(true); }} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border, backgroundColor: LIME },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  headerTitleWrap: { flex: 1 },
  title: { flexShrink: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  subtitle: { fontFamily: mottoFont(), fontSize: 13, color: HEAD_SOFT},
  aiBadge: { width: 30, height: 30, borderRadius: 15, backgroundColor: BRAND_GREEN, alignItems: "center", justifyContent: "center" },
  scroll: { padding: spacing.lg, gap: spacing.md, paddingBottom: spacing.xl, width: "100%", maxWidth: 760, alignSelf: "center" },
  bubble: { maxWidth: "85%", paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.lg },
  aiBubble: { alignSelf: "flex-start", backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderTopLeftRadius: 4 },
  userBubble: { alignSelf: "flex-end", backgroundColor: BRAND_GREEN, borderTopRightRadius: 4 },
  bubbleText: { fontFamily: font(400), fontSize: 15, lineHeight: 21, color: colors.onSurface },
  userText: { color: "#fff" },
  thinking: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  thinkingText: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary },
  aiNote: { fontFamily: font(400), fontSize: 12, lineHeight: 16, color: colors.onSurfaceTertiary, textAlign: "center", paddingHorizontal: spacing.lg, paddingBottom: spacing.sm },
  inputBar: { flexDirection: "row", alignItems: "flex-end", gap: spacing.sm, padding: spacing.md, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border, backgroundColor: colors.surface },
  input: { flex: 1, maxHeight: 120, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.lg, paddingHorizontal: spacing.md, paddingVertical: 10, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  sendBtn: { width: 44, height: 44, borderRadius: 22, backgroundColor: BRAND_GREEN, alignItems: "center", justifyContent: "center" },
});
