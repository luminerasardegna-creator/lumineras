import React from "react";
import { Redirect } from "expo-router";

// Straight to the events: who Lumi is can be read in Profile > La missione.
export default function Index() {
  return <Redirect href="/(tabs)/discover" />;
}
