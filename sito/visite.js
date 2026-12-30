// Conta le visite, senza cookie e senza salvare nulla nel browser: vedi backend/analytics.py e la pagina privacy.
if (location.hostname === 'luminerasardegna.it') (() => {
  const API = 'https://lumi-backend-w4ic.onrender.com/api/visits', path = location.pathname.slice(0, 300);
  const da = document.referrer, primo = !da.startsWith(location.origin + '/'), utm = new URLSearchParams(location.search);
  const visita = entry => fetch(API, {
    method: 'POST', keepalive: true, credentials: 'omit', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ site: true, path, entry, referrer: entry ? da.slice(0, 1000) : '',
      utm_source: entry ? (utm.get('utm_source') || '').slice(0, 60) : '', utm_campaign: entry ? (utm.get('utm_campaign') || '').slice(0, 60) : '' }),
  }).catch(() => {});

  // tempo di lettura (solo mentre la pagina è davvero sullo schermo), punto più basso raggiunto, errori
  let ms = 0, da_quando = document.hidden ? 0 : performance.now(), fondo = 0, errori = 0, attesa;
  const pausa = () => { if (da_quando) ms += performance.now() - da_quando; da_quando = 0; };
  const guarda = () => { fondo = Math.max(fondo, Math.min(100, Math.round((scrollY + innerHeight) / document.documentElement.scrollHeight * 100))); };
  const segnala = extra => {
    const ora = ms + (da_quando ? performance.now() - da_quando : 0);
    // testo semplice: una pagina che si chiude può mandare solo questo tipo di richiesta a un altro dominio
    fetch(API + '/signal', { method: 'POST', keepalive: true, credentials: 'omit',
      body: JSON.stringify({ site: true, path, seconds: Math.round(ora / 1000), scroll: fondo, errors: Math.min(errori, 1000), load_ms: attesa, ...extra }) }).catch(() => {});
  };
  addEventListener('scroll', guarda, { passive: true });
  addEventListener('load', () => { guarda(); if (!document.hidden) attesa = Math.min(120000, Math.round(performance.now())); });
  addEventListener('error', () => { errori++; });
  addEventListener('unhandledrejection', () => { errori++; });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { pausa(); segnala(); } else da_quando = performance.now();
  });
  addEventListener('pagehide', () => { if (da_quando) { pausa(); segnala(); } });
  // tornando indietro il browser può ridare la stessa pagina senza ricaricarla
  addEventListener('pageshow', x => { if (x.persisted) { ms = 0; fondo = 0; errori = 0; attesa = undefined; da_quando = performance.now(); guarda(); visita(false); } });

  // dei link toccati si manda solo il nome del sito a cui portano
  addEventListener('click', x => {
    const a = x.target.closest?.('a[href],[data-condividi]');
    if (!a) return;
    if (a.matches('[data-condividi]')) return segnala({ action: 'share' });
    if (a.hasAttribute('download')) return segnala({ action: 'download' });
    if (a.protocol === 'tel:' || a.protocol === 'mailto:') return segnala({ action: a.protocol === 'tel:' ? 'phone' : 'mail' });
    if (a.protocol.startsWith('http') && a.host !== location.host) segnala({ action: 'link', target: a.hostname.slice(0, 100) });
  }, true);
  visita(primo);
})();
