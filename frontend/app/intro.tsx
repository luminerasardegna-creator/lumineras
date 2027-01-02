import React from "react";
import { Redirect } from "expo-router";

// The welcome page is gone (people came for the events): saved addresses still lead somewhere.
export default function IntroScreen() {
  return <Redirect href="/(tabs)/discover" />;
}
