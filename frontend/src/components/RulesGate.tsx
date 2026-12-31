import React, { useState } from "react";
import { ActivityIndicator, Pressable, Text } from "react-native";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import RulesBox from "./RulesBox";
import Question, { sheet } from "./Question";

/** Asked once, after the login, to who came in with Google or registered before the rules existed. */
export default function RulesGate() {
  const { user, lang, consent, logout } = useAuth();
  const [checked, setChecked] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // undefined = a server that does not know the rules yet: nothing to ask
  if (user?.rules_ok !== false) return null;

  const go = async () => {
    if (!checked) { setError(t(lang, "rules_needed")); return; }
    setBusy(true);
    if (!(await consent({ rules: true }))) setError(t(lang, "report_fail"));
    setBusy(false);
  };

  return (
    <Question visible onClose={() => { /* an answer is needed */ }} title={t(lang, "rules_title")} text={t(lang, "rules_text")} testID="rules-gate">
      <RulesBox checked={checked} onChange={(v) => { setChecked(v); setError(""); }} />
      {!!error && <Text style={sheet.error}>{error}</Text>}
      <Pressable onPress={go} disabled={busy} style={[sheet.main, busy && { opacity: 0.6 }]} accessibilityRole="button" testID="rules-go">
        {busy ? <ActivityIndicator color="#fff" /> : <Text style={sheet.mainText}>{t(lang, "rules_go")}</Text>}
      </Pressable>
      <Pressable onPress={logout} style={sheet.other} accessibilityRole="button" testID="rules-logout"><Text style={sheet.otherText}>{t(lang, "logout")}</Text></Pressable>
    </Question>
  );
}
