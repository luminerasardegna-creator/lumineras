// Drawings of the Sa Mesa venues, one for each kind of place (the server decides the kind: backend/venue.py).
const DRAWINGS: Record<string, number> = {
  caffe: require("../assets/images/mesa/caffe.webp"),
  bar: require("../assets/images/mesa/bar.webp"),
  pizzeria: require("../assets/images/mesa/pizzeria.webp"),
  gelateria: require("../assets/images/mesa/gelateria.webp"),
  ristorante: require("../assets/images/mesa/ristorante.webp"),
};

export function venuePicture(m: { restaurant_image?: string | null; restaurant_kind?: string }) {
  return m.restaurant_image ? { uri: m.restaurant_image } : DRAWINGS[m.restaurant_kind || ""] || DRAWINGS.ristorante;
}
