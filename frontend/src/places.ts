// Route parameters for the place page (app/poi/[id].tsx).
export const placeParams = (p: any) => ({
  id: p.id, name: p.name || "", kind: p.kind || "", description: p.description || "", source_name: p.source_name || "",
  source_url: p.source_url || "", image_url: p.image_url || "", lat: String(p.latitude ?? ""), lon: String(p.longitude ?? ""),
});

// Addresses from the map search: with a house number they start with it ("15, Via Roma, Sassari, …").
// Written the way people do: "Via Roma 15, Sassari, …".
export const tidyAddress = (address: string): string => {
  const [first, second, ...rest] = (address || "").split(",").map((p) => p.trim()).filter(Boolean);
  if (!first) return "";
  if (second && /^\d+\s*([a-z]|bis|ter)?(\s*[/-]\s*\w+)?$/i.test(first)) return [`${second} ${first}`, ...rest].join(", ");
  return [first, second, ...rest].filter(Boolean).join(", ");
};
// Name of the place when nobody wrote one: "Teatro Verdi", or the street with its number, never the number alone.
export const placeName = (address: string): string => tidyAddress(address).split(",")[0].trim();
