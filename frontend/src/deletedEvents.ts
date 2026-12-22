import { useCallback } from "react";
import { Alert, Platform } from "react-native";
import { useFocusEffect } from "expo-router";
import { t, Lang } from "@/src/i18n";

// Admin only: delete an event from the app. The server checks the admin role again on its own.

const FAILED: Record<string, string> = {
  it: "Evento non eliminato. Controlla la connessione e riprova.",
  en: "Event not deleted. Check your connection and try again.",
  de: "Event nicht gelöscht. Prüfe die Verbindung und versuche es erneut.",
  fr: "Événement non supprimé. Vérifie la connexion et réessaie.",
  es: "Evento no eliminado. Comprueba la conexión e inténtalo de nuevo.",
};

const deleted = new Set<string>();

type ApiFetch = (path: string, init?: RequestInit) => Promise<Response>;

/** Asks for confirmation, deletes the event, then calls onDeleted. */
export function confirmDeleteEvent(apiFetch: ApiFetch, lang: Lang, event: { id: string; title_it: string }, onDeleted: () => void) {
  const run = async () => {
    let ok = false;
    try {
      const r = await apiFetch(`/api/admin/events/${event.id}`, { method: "DELETE" });
      ok = r.ok || r.status === 404; // 404: already deleted
    } catch { /* no connection: reported below */ }
    if (ok) {
      deleted.add(event.id);
      onDeleted();
    } else if (Platform.OS === "web") window.alert(FAILED[lang] || FAILED.it);
    else Alert.alert(FAILED[lang] || FAILED.it);
  };
  if (Platform.OS === "web") {
    if (window.confirm(`${t(lang, "admin_delete_confirm")}\n\n${event.title_it}`)) run();
  } else {
    Alert.alert(t(lang, "admin_delete_confirm"), event.title_it, [
      { text: t(lang, "close"), style: "cancel" },
      { text: t(lang, "admin_delete"), style: "destructive", onPress: run },
    ]);
  }
}

/** Going back to a list already on screen: take out the events deleted meanwhile.
 * `drop` gets a filter to apply to the list; it must not change between renders. */
export function useDropDeleted(drop: (keep: (e: { id: string }) => boolean) => void) {
  useFocusEffect(useCallback(() => {
    if (deleted.size) drop((e) => !deleted.has(e.id));
  }, [drop]));
}
