// Phone notifications of LUMI. This file only shows them and opens the right screen: it keeps no copy of the pages.
self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) { e.waitUntil(self.clients.claim()); });

function pages() {
  return self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (all) {
    return all.filter(function (c) { return new URL(c.url).pathname !== "/vai.html"; });
  });
}

self.addEventListener("push", function (e) {
  var n = {};
  try { n = e.data.json(); } catch (err) { /* shown with the name only */ }
  e.waitUntil(Promise.all([
    self.registration.showNotification(n.title || "LUMI", {
      body: n.body || "", tag: n.id || "lumi", renotify: true, silent: false, vibrate: [200, 100, 200],
      icon: "/icons/lumi-192.png", badge: "/icons/lumi-badge.png", lang: "it", data: { id: n.id || "", url: n.url || "/notifications" }
    }),
    pages().then(function (all) { all.forEach(function (c) { c.postMessage({ type: "arrived" }); }); })
  ]));
});

self.addEventListener("notificationclick", function (e) {
  e.notification.close();
  var d = e.notification.data || {}, to = new URL(d.url || "/notifications", self.location.origin);
  if (to.origin !== self.location.origin) return;
  e.waitUntil(pages().then(function (all) {
    var c = all.filter(function (x) { return x.focused; })[0] || all[0];
    if (!c) { to.searchParams.set("notifica", d.id || ""); return self.clients.openWindow(to.href); }
    return c.focus().catch(function () { return c; }).then(function () { c.postMessage({ type: "open", id: d.id, url: to.pathname }); });
  }));
});
