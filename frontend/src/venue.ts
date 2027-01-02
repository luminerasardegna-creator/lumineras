// The drawings of Sa Mesa (made by scripts/mesa-art.py): one for each theme, and for a table without a theme
// one for each kind of venue (the server decides the kind: backend/venue.py).
const ART: Record<string, number> = {
  sarda: require("../assets/images/mesa/tavola-sarda.webp"),
  vino: require("../assets/images/mesa/tavola-vino.webp"),
  lingue: require("../assets/images/mesa/tavola-lingue.webp"),
  cammini: require("../assets/images/mesa/tavola-cammini.webp"),
  musica: require("../assets/images/mesa/tavola-musica.webp"),
  libri: require("../assets/images/mesa/tavola-libri.webp"),
  giochi: require("../assets/images/mesa/tavola-giochi.webp"),
  arrivi: require("../assets/images/mesa/tavola-arrivi.webp"),
  caffe: require("../assets/images/mesa/tavola-caffe.webp"),
  pizzeria: require("../assets/images/mesa/tavola-pizzeria.webp"),
  gelateria: require("../assets/images/mesa/tavola-gelateria.webp"),
};
ART.bar = ART.vino;
ART.ristorante = ART.sarda;

/** People at a laid table: the header of Sa Mesa. 1400 x 700. */
export const MESA_HERO: number = require("../assets/images/mesa/tavola-apertura.webp");

export const themeArt = (theme?: string) => ART[theme || ""] || ART.sarda;
export const tableArt = (m: { theme?: string; restaurant_kind?: string }) => ART[m.theme || ""] || ART[m.restaurant_kind || ""] || ART.sarda;
