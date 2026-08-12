import { Tabs } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { StyleSheet, View, Platform } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { BlurView } from "expo-blur";
import { colors, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

export default function TabsLayout() {
  const { lang } = useAuth();
  const insets = useSafeAreaInsets();
  const bottomPad = Math.max(insets.bottom, 12) + 6;
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.brandPrimary,
        tabBarInactiveTintColor: colors.muted,
        tabBarLabelStyle: { fontFamily: font(500), fontSize: 11.5, marginTop: 2 },
        tabBarIconStyle: { marginTop: 2 },
        tabBarStyle: [
          styles.tabBar,
          { height: 62 + bottomPad, paddingBottom: bottomPad },
        ],
        tabBarItemStyle: { paddingTop: 6 },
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
          tabBarIcon: ({ color }) => <Ionicons name="sparkles-outline" size={26} color={color} />,
          tabBarButtonTestID: "tab-discover",
        }}
      />
      <Tabs.Screen
        name="map"
        options={{
          title: t(lang, "tab_map"),
          tabBarIcon: ({ color }) => <Ionicons name="map-outline" size={26} color={color} />,
          tabBarButtonTestID: "tab-map",
        }}
      />
      <Tabs.Screen
        name="mesa"
        options={{
          title: t(lang, "tab_mesa"),
          tabBarIcon: ({ color }) => <Ionicons name="restaurant-outline" size={26} color={color} />,
          tabBarButtonTestID: "tab-mesa",
        }}
      />
      <Tabs.Screen
        name="sostenibile"
        options={{
          title: t(lang, "tab_sustain"),
          tabBarIcon: ({ color }) => <Ionicons name="leaf-outline" size={26} color={color} />,
          tabBarButtonTestID: "tab-sustain",
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: t(lang, "tab_profile"),
          tabBarIcon: ({ color }) => <Ionicons name="person-outline" size={26} color={color} />,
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
    paddingTop: 8,
    backgroundColor: Platform.OS === "ios" ? "transparent" : colors.surfaceSecondary,
    position: "absolute",
    left: 0,
    right: 0,
    bottom: 0,
    elevation: 0,
  },
});
