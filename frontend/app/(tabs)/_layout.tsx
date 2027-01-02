import { Tabs } from "expo-router";
import Ionicons from "@react-native-vector-icons/ionicons";
import { StyleSheet, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { monoFont, WINE } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

/** The open page is the lamp that is lit. */
function TabIcon({ name, color, on }: { name: string; color: any; on: boolean }) {
  return (
    <View style={on ? styles.lit : undefined}>
      <Ionicons name={(on ? name : `${name}-outline`) as any} size={25} color={color} />
    </View>
  );
}

export default function TabsLayout() {
  const { lang } = useAuth();
  const insets = useSafeAreaInsets();
  const { width } = useWindowDimensions();
  const bottomPad = Math.max(insets.bottom, 8);
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarShowLabel: true,
        tabBarActiveTintColor: WINE,
        tabBarInactiveTintColor: "#5A6C88",
        tabBarLabelStyle: { fontFamily: monoFont(), fontSize: width < 380 ? 9 : 10, lineHeight: 15, marginTop: 1, marginHorizontal: width < 768 ? -8 : 6, letterSpacing: -0.2 },
        tabBarIconStyle: { marginTop: 2 },
        tabBarStyle: [
          styles.tabBar,
          { height: 64 + bottomPad, paddingBottom: bottomPad },
        ],
        tabBarItemStyle: { paddingTop: 3, paddingHorizontal: 0, minWidth: 0 },
        tabBarBackground: () => (
          <View style={[StyleSheet.absoluteFill, styles.tabBg]} />
        ),
      }}
    >
      <Tabs.Screen
        name="discover"
        options={{
          title: t(lang, "tab_discover"),
          tabBarIcon: ({ color, focused }) => <TabIcon name="sparkles" color={color} on={focused} />,
          tabBarButtonTestID: "tab-discover",
        }}
      />
      <Tabs.Screen
        name="map"
        options={{
          title: t(lang, "tab_map"),
          tabBarIcon: ({ color, focused }) => <TabIcon name="map" color={color} on={focused} />,
          tabBarButtonTestID: "tab-map",
        }}
      />
      <Tabs.Screen
        name="percorsi"
        options={{
          title: t(lang, "perc_title"),
          tabBarIcon: ({ color, focused }) => <TabIcon name="trail-sign" color={color} on={focused} />,
          tabBarButtonTestID: "tab-itinerari",
        }}
      />
      <Tabs.Screen
        name="mesa"
        options={{
          title: t(lang, "tab_mesa"),
          tabBarIcon: ({ color, focused }) => <TabIcon name="restaurant" color={color} on={focused} />,
          tabBarButtonTestID: "tab-mesa",
        }}
      />
      <Tabs.Screen
        name="aziende"
        options={{
          title: t(lang, "tab_biz"),
          tabBarIcon: ({ color, focused }) => <TabIcon name="storefront" color={color} on={focused} />,
          tabBarButtonTestID: "tab-aziende",
        }}
      />
      <Tabs.Screen
        name="sostenibile"
        options={{
          title: t(lang, "tab_sustain"),
          tabBarIcon: ({ color, focused }) => <TabIcon name="leaf" color={color} on={focused} />,
          tabBarButtonTestID: "tab-sustain",
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: t(lang, "tab_profile"),
          tabBarIcon: ({ color, focused }) => <TabIcon name="person" color={color} on={focused} />,
          tabBarButtonTestID: "tab-profile",
        }}
      />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  tabBg: { backgroundColor: "#FFFFFF" },
  lit: { borderRadius: 14, boxShadow: "0px 0px 0px 7px rgba(230,145,168,0.24)", backgroundColor: "rgba(230,145,168,0.24)" },
  tabBar: {
    borderTopWidth: 1,
    borderTopColor: "#EADFE2",
    paddingTop: 4,
    backgroundColor: "#FFFFFF",
    position: "absolute",
    left: 0,
    right: 0,
    bottom: 0,
    elevation: 0,
    shadowOpacity: 0,
  },
});
