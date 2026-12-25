import React, { useEffect, useState } from "react";
import { View, ActivityIndicator } from "react-native";
import { Redirect } from "expo-router";
import { colors } from "@/src/theme";
import { getIntroSeen } from "@/src/intro";

export default function Index() {
  const [seen, setSeen] = useState<boolean | null>(null);
  useEffect(() => { getIntroSeen().then(setSeen); }, []);

  if (seen === null) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" }}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  }
  return <Redirect href={seen ? "/(tabs)/discover" : "/intro"} />;
}
