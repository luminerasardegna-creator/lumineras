import { Tabs } from "expo-router";
import Ionicons from "@react-native-vector-icons/ionicons";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { colors, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

export default function TabsLayout() {
  const { lang } = useAuth();
  const insets = useSafeAreaInsets();
  const bottomPad = Math.max(insets.bottom, 8);
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarShowLabel: true,
        tabBarActiveTintColor: colors.onSurface,
        tabBarInactiveTintColor: colors.muted,
        tabBarLabelStyle: { fontFamily: font(500), fontSize: 10, marginTop: 2 },
        tabBarIconStyle: { marginTop: 2 },
        tabBarStyle: [
          styles.tabBar,
          { height: 62 + bottomPad, paddingBottom: bottomPad },
        ],
        tabBarItemStyle: { paddingTop: 4 },
        tabBarBackground: () => (
          <View style={[StyleSheet.absoluteFill, styles.tabBg]} />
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
        name="percorsi"
        options={{
          title: t(lang, "perc_title"),
          tabBarIcon: ({ color }) => <Ionicons name="trail-sign-outline" size={26} color={color} />,
          tabBarButtonTestID: "tab-itinerari",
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
  tabBg: { backgroundColor: colors.surfaceSecondary },
  tabBar: {
    borderTopWidth: 0,
    paddingTop: 4,
    backgroundColor: colors.surfaceSecondary,
    position: "absolute",
    left: 0,
    right: 0,
    bottom: 0,
    elevation: 0,
    shadowOpacity: 0,
  },
});
