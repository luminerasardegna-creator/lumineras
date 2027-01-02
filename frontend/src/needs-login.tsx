import React from "react";
import { View } from "react-native";
import { Redirect, type Href } from "expo-router";
import { useAuth } from "@/src/auth";
import { colors } from "@/src/theme";

/** For the pages of one's own account: what to draw instead of the page while nobody is logged in, or null. After the login it comes back to `page`. */
export function useNeedsLogin(page: string): React.ReactElement | null {
  const { user, loading } = useAuth();
  if (user) return null;
  if (loading) return <View style={{ flex: 1, backgroundColor: colors.surface }} />;   // the login is still being read
  return <Redirect href={`/auth?next=${encodeURIComponent(page)}` as Href} />;
}
