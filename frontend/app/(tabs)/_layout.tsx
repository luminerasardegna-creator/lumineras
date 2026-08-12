import { Tabs } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { StyleSheet, View, Platform } from "react-native";
import { BlurView } from "expo-blur";
import { colors, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

export default function TabsLayout() {
  const { lang } = useAuth();
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.brandPrimary,
        tabBarInactiveTintColor: colors.muted,
        tabBarLabelStyle: { fontFamily: font(500), fontSize: 10 },
        tabBarStyle: styles.tabBar,
        tabBarBackground: () =>
          Platform.OS === "ios" ? (
            <BlurView intensity={40} tint="light" style={StyleSheet.absoluteFill} />
          ) : (
            <View style={[StyleSheet.absoluteFill, { backgroundColor: colors.surfaceSecondary }]} />
          ),
      }}
    >
      <Tabs.Screen
        name="discover"
        options={{
          title: t(lang, "tab_discover"),
          tabBarIcon: ({ color, size }) => <Ionicons name="sparkles-outline" size={size} color={color} />,
          tabBarButtonTestID: "tab-discover",
        }}
      />
      <Tabs.Screen
        name="map"
        options={{
          title: t(lang, "tab_map"),
          tabBarIcon: ({ color, size }) => <Ionicons name="map-outline" size={size} color={color} />,
          tabBarButtonTestID: "tab-map",
        }}
      />
      <Tabs.Screen
        name="mesa"
        options={{
          title: t(lang, "tab_mesa"),
          tabBarIcon: ({ color, size }) => <Ionicons name="restaurant-outline" size={size} color={color} />,
          tabBarButtonTestID: "tab-mesa",
        }}
      />
      <Tabs.Screen
        name="sostenibile"
        options={{
          title: t(lang, "tab_sustain"),
          tabBarIcon: ({ color, size }) => <Ionicons name="leaf-outline" size={size} color={color} />,
          tabBarButtonTestID: "tab-sustain",
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: t(lang, "tab_profile"),
          tabBarIcon: ({ color, size }) => <Ionicons name="person-outline" size={size} color={color} />,
          tabBarButtonTestID: "tab-profile",
        }}
      />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  tabBar: {
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: colors.border,
    height: Platform.OS === "ios" ? 82 : 64,
    paddingTop: 6,
    backgroundColor: Platform.OS === "ios" ? "transparent" : colors.surfaceSecondary,
    position: "absolute",
    bottom: 15,
    elevation: 0,
  },
});
