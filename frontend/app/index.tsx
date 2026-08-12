import React, { useEffect, useState } from "react";
import { View, ActivityIndicator, Platform } from "react-native";
import { Redirect } from "expo-router";
import * as SecureStore from "expo-secure-store";
import { colors } from "@/src/theme";

const INTRO_KEY = "lumi_intro_seen";

async function getSeen(): Promise<boolean> {
  try {
    if (Platform.OS === "web") return typeof localStorage !== "undefined" && !!localStorage.getItem(INTRO_KEY);
    return !!(await SecureStore.getItemAsync(INTRO_KEY));
  } catch {
    return false;
  }
}

export default function Index() {
  const [seen, setSeen] = useState<boolean | null>(null);
  useEffect(() => { getSeen().then(setSeen); }, []);

  if (seen === null) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" }}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  }
  return <Redirect href={seen ? "/(tabs)/discover" : "/intro"} />;
}
