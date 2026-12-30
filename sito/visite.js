// Conta le pagine viste, senza cookie e senza salvare nulla nel browser: vedi backend/analytics.py e la pagina privacy.
if (location.hostname === 'luminerasardegna.it') {
  const da = document.referrer, primo = !da.startsWith(location.origin + '/');
  fetch('https://lumi-backend-w4ic.onrender.com/api/visits', {
    method: 'POST', keepalive: true, credentials: 'omit', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ site: true, path: location.pathname.slice(0, 300), entry: primo, referrer: primo ? da.slice(0, 1000) : '',
      utm_source: primo ? (new URLSearchParams(location.search).get('utm_source') || '').slice(0, 60) : '' }),
  }).catch(() => {});
}
