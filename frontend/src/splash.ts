// The opening picture is in public/index.html: it covers the page until splashDone(), and comes back with a button if the app breaks.
const page = () => (typeof window === "undefined" ? {} : window) as { lumiReady?: () => void; lumiFail?: () => void };
export const splashDone = () => page().lumiReady?.();
export const splashFail = () => page().lumiFail?.();
