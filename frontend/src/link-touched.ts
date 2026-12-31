/** Counts a tap that leads outside LUMI: VisitTracker says how, once it listens. */
let count: (address: string) => void = () => {};
export const linkTouched = (address: string) => count(address);
export const onLinkTouched = (f: (address: string) => void) => { count = f; };
