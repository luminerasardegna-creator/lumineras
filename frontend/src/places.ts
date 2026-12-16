// Route parameters for the place page (app/poi/[id].tsx).
export const placeParams = (p: any) => ({
  id: p.id, name: p.name || "", kind: p.kind || "", description: p.description || "", source_name: p.source_name || "",
  source_url: p.source_url || "", image_url: p.image_url || "", lat: String(p.latitude ?? ""), lon: String(p.longitude ?? ""),
});
