// On the web the letters are declared in public/index.html (see scripts/fonts-web.py): the browser
// fetches them together with the code, and the pages do not wait for them to be drawn.
export function useAppFonts(): { loaded: boolean; error: Error | null } {
  return { loaded: true, error: null };
}
