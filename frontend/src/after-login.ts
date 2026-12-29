// Where to take the person once the login is done: the page that asked for it.
const NOT_A_DESTINATION = ["/auth", "/reset-password", "/intro"];
let lastPage = "";

/** A page of this app, or "" for anything else (the value can come from the address bar). */
export function safePage(path: unknown): string {
  if (typeof path !== "string" || !/^\/(?![/\\])/.test(path)) return "";
  return NOT_A_DESTINATION.includes(path.split(/[?#]/)[0]) ? "" : path;
}

export function rememberPage(path: string) {
  lastPage = safePage(path) || lastPage;
}

export const pageBeforeLogin = () => lastPage;
