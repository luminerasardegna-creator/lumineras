import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, Pressable } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, spacing, radius, font, INK } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { PushState, pushState, testPush, turnOff, turnOn } from "@/src/push";

/** Top of the notifications page: turn on the sound on this phone, try it, turn it off. */
export default function PushCard() {
  const { lang, token } = useAuth();
  const [state, setState] = useState<PushState>("none");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    const look = () => { pushState().then(setState).catch(() => {}); };
    look();
    if (typeof document === "undefined") return;
    document.addEventListener("visibilitychange", look);     // back from the phone settings
    return () => document.removeEventListener("visibilitychange", look);
  }, []);

  if (state === "none" || !token) return null;

  const run = async (job: () => Promise<PushState | boolean>) => {
    setBusy(true); setMsg("");
    try {
      const r = await job();
      if (typeof r === "string") setState(r);
      else setMsg(t(lang, r ? "push_sent" : "push_error"));
    } catch { setMsg(t(lang, "push_error")); }
    setBusy(false);
  };

  const button = (label: string, job: () => Promise<PushState | boolean>, main: boolean, testID: string) => (
    <Pressable onPress={() => run(job)} disabled={busy} style={[styles.btn, main && styles.btnMain, busy && { opacity: 0.5 }]} testID={testID}>
      <Text style={[styles.btnText, main && { color: colors.onBrandPrimary }]}>{label}</Text>
    </Pressable>
  );

  return (
    <View style={styles.card} testID="push-card">
      <View style={styles.top}>
        <Ionicons name={state === "on" ? "notifications" : "notifications-outline"} size={22} color={colors.brandPrimary} />
        <Text style={styles.title}>{t(lang, state === "on" ? "push_active" : "push_title")}</Text>
      </View>
      {state !== "on" && <Text style={styles.text}>{t(lang, state === "blocked" ? "push_blocked" : "push_text")}</Text>}
      {state !== "blocked" && (
        <View style={styles.row}>
          {state === "on"
            ? <>{button(t(lang, "push_test"), () => testPush(token), true, "push-test")}{button(t(lang, "push_off"), () => turnOff(token), false, "push-off")}</>
            : button(t(lang, "push_on"), () => turnOn(token), true, "push-on")}
        </View>
      )}
      {msg ? <Text style={styles.text} testID="push-msg">{msg}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: { backgroundColor: colors.surfaceTertiary, borderRadius: radius.md, padding: spacing.md, gap: 10, marginBottom: spacing.md },
  top: { flexDirection: "row", alignItems: "center", gap: 10 },
  title: { flex: 1, fontFamily: font(600), fontSize: 16, color: INK },
  text: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurfaceSecondary },
  row: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  btn: { minHeight: 44, justifyContent: "center", paddingHorizontal: 20, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.brandPrimary },
  btnMain: { backgroundColor: colors.brandPrimary },
  btnText: { fontFamily: font(500), fontSize: 15, color: colors.brandPrimary },
});
