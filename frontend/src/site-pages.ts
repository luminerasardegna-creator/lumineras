import type { Lang } from "./i18n";

const SITE = "https://luminerasardegna.it";
const page = (lang: Lang, file: string) => `${SITE}${lang === "it" ? "" : `/${lang}`}/${file}`;

export const rulesUrl = (lang: Lang) => page(lang, "regole.html");
export const privacyUrl = (lang: Lang) => page(lang, "privacy.html");
