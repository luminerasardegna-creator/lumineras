import React, { useState } from "react";
import { ActivityIndicator, Pressable, Text } from "react-native";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import Question, { sheet } from "./Question";

/** Asked once, the first time somebody uses the artificial intelligence of LUMI: Google wants adults only. */
export default function AdultAsk({ visible, onClose, onYes }: { visible: boolean; onClose: () => void; onYes: () => void }) {
  const { lang, consent } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  const yes = async () => {
    setBusy(true); setError(false);
    const ok = await consent({ adult: true });
    setBusy(false);
    if (ok) onYes(); else setError(true);
  };

  return (
    <Question visible={visible} onClose={onClose} title={t(lang, "adult_title")} text={t(lang, "adult_text")} testID="adult-ask">
      {error && <Text style={sheet.error}>{t(lang, "report_fail")}</Text>}
      <Pressable onPress={yes} disabled={busy} style={[sheet.main, busy && { opacity: 0.6 }]} accessibilityRole="button" testID="adult-yes">
        {busy ? <ActivityIndicator color="#fff" /> : <Text style={sheet.mainText}>{t(lang, "adult_yes")}</Text>}
      </Pressable>
      <Pressable onPress={onClose} style={sheet.other} accessibilityRole="button" testID="adult-no"><Text style={sheet.otherText}>{t(lang, "adult_no")}</Text></Pressable>
    </Question>
  );
}
