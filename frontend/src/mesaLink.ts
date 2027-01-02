// Same address as mesa_link in backend/server.py: the name is for people, the 8 characters at the end find the table.
export function mesaLink(mesa: { id: string; restaurant_name: string }): string {
  const name = (mesa.restaurant_name || "").normalize("NFKD").replace(/[^\x00-\x7f]/g, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "sa-mesa";
  const whole = name.match(/^.{1,40}(?=-|$)/); // long names end at a whole word
  return `https://luminerasardegna.it/tavolo/${whole ? whole[0] : name.slice(0, 40)}-${mesa.id.slice(0, 8)}`;
}
