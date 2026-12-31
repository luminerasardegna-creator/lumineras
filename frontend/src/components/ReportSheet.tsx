import React, { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, font, radius, spacing } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import Question, { sheet } from "./Question";

export type Reported = { kind: "event" | "event_message" | "mesa_message"; id: string };
const REASONS = { event: ["wrong", "rights", "offensive", "illegal", "other"], event_message: ["offensive", "illegal", "other"], mesa_message: ["offensive", "illegal", "other"] };

/** Report an event or a message. No account is needed for what everybody can see. */
export default function ReportSheet({ what, onClose }: { what: Reported | null; onClose: () => void }) {
  const { lang, user, apiFetch } = useAuth();
  const [reason, setReason] = useState("");
  const [note, setNote] = useState("");
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"ask" | "busy" | "done" | "failed">("ask");

  useEffect(() => { setReason(""); setNote(""); setEmail(""); setState("ask"); }, [what]);
  if (!what) return null;

  const send = async () => {
    setState("busy");
    const ok = await apiFetch("/api/reports", {
      method: "POST",
      body: JSON.stringify({ kind: what.kind, target_id: what.id, reason, note: note.trim(), email: (!user && email.trim()) || null }),
    }).then((r) => r.ok, () => false);
    setState(ok ? "done" : "failed");
  };

  if (state === "done") {
    return (
      <Question visible onClose={onClose} title={t(lang, "rep_thanks")} text={t(lang, user ? "rep_thanks_user" : "rep_thanks_guest")} testID="report-done">
        <Pressable onPress={onClose} style={sheet.main} accessibilityRole="button" testID="report-close"><Text style={sheet.mainText}>{t(lang, "close")}</Text></Pressable>
      </Question>
    );
  }
  return (
    <Question visible onClose={onClose} title={t(lang, what.kind === "event" ? "rep_event" : "rep_message")} text={t(lang, "rep_why")} testID="report-sheet">
      {REASONS[what.kind].map((r) => (
        <Pressable key={r} onPress={() => setReason(r)} style={[styles.reason, reason === r && styles.reasonOn]} accessibilityRole="radio" accessibilityState={{ checked: reason === r }} testID={`rep-${r}`}>
          <Ionicons name={reason === r ? "radio-button-on" : "radio-button-off"} size={20} color={colors.brandPrimary} />
          <Text style={styles.reasonText}>{t(lang, `rep_${r}`)}</Text>
        </Pressable>
      ))}
      <TextInput value={note} onChangeText={setNote} maxLength={1000} multiline style={styles.input} placeholder={t(lang, "rep_note")} placeholderTextColor={colors.muted} testID="rep-note" />
      {!user && <TextInput value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" style={styles.input} placeholder={t(lang, "rep_email")} placeholderTextColor={colors.muted} testID="rep-email" />}
      {state === "failed" && <Text style={sheet.error}>{t(lang, "report_fail")}</Text>}
      <Pressable onPress={send} disabled={!reason || state === "busy"} style={[sheet.main, (!reason || state === "busy") && { opacity: 0.5 }]} accessibilityRole="button" testID="rep-send">
        {state === "busy" ? <ActivityIndicator color="#fff" /> : <Text style={sheet.mainText}>{t(lang, "rep_send")}</Text>}
      </Pressable>
      <Pressable onPress={onClose} style={sheet.other} accessibilityRole="button" testID="rep-cancel"><Text style={sheet.otherText}>{t(lang, "report_cancel")}</Text></Pressable>
    </Question>
  );
}

const styles = StyleSheet.create({
  reason: { flexDirection: "row", alignItems: "center", gap: spacing.md, minHeight: 46, paddingHorizontal: spacing.md, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  reasonOn: { borderColor: colors.brandPrimary },
  reasonText: { flex: 1, fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  input: { minHeight: 46, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
});
