// Pagine delle aziende: i prossimi eventi a pochi chilometri dai suoi luoghi. Senza risposta restano i tasti dei paesi.
(() => {
  // in una copia di prova del sito, i tasti portano alla web app della stessa prova
  const prova = location.hostname.match(/^sito-lumineras-git-(.+\.vercel\.app)$/);
  if (prova) document.querySelectorAll('main a[href^="https://lumi.luminerasardegna.it"]').forEach(a => { a.host = 'lumineras-frontend-git-' + prova[1]; });

  // il menu delle categorie, uguale a Cosa, Dove e Quando della ricerca (aspetto in ricerca.css)
  const menu = document.querySelector('.servizi');
  if (menu) {
    const s = menu.querySelector('select'), l = s.parentNode;
    const filtra = () => {
      l.classList.toggle('scelta', !!s.value);
      l.firstElementChild.textContent = s.value ? s.selectedOptions[0].textContent : s.getAttribute('aria-label');
      document.querySelectorAll('.schede li').forEach(li => { li.hidden = !!s.value && !li.dataset.servizi.split(' ').includes(s.value); });
    };
    menu.hidden = false;
    s.addEventListener('change', filtra);
    filtra();
  }

  const sez = document.querySelector('.vicini');
  if (!sez) return;
  const suoi = (sez.dataset.suoi || '').split(' ');
  const punti = JSON.parse(sez.dataset.punti), r = Math.PI / 180;
  const km = (a, b) => Math.hypot((b[1] - a[1]) * r * Math.cos(a[0] * r), (b[0] - a[0]) * r) * 6371;
  const nome = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 70).replace(/-$/, '') || 'lumi';
  const giorno = d => new Date(d).toLocaleDateString('it-IT', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'Europe/Rome' });
  fetch(`https://lumi-backend-w4ic.onrender.com/api/events?lat=${punti[0][0]}&lon=${punti[0][1]}&radius_km=25&when=all`)
    .then(x => x.ok ? x.json() : [])
    .then(tutti => {
      const vicini = tutti.filter(v => !suoi.includes(v.id) && v.latitude != null && punti.some(p => km(p, [v.latitude, v.longitude]) <= 6))
        .sort((a, b) => a.start_datetime.localeCompare(b.start_datetime)).slice(0, 5);
      const riga = v => {
        const li = document.createElement('li'), a = document.createElement('a'), s = document.createElement('strong'), q = document.createElement('span');
        a.href = `/evento/${nome(v.title_it)}/${encodeURIComponent(v.id)}`; s.textContent = v.title_it; q.textContent = `${giorno(v.start_datetime)}, ${v.location_name}`;
        a.append(s, q); li.append(a); return li;
      };
      const propri = tutti.filter(v => suoi.includes(v.id)).sort((a, b) => a.start_datetime.localeCompare(b.start_datetime));
      if (propri.length) { sez.querySelector('.suoi ul').append(...propri.map(riga)); sez.querySelector('.suoi').hidden = false; }
      const ul = sez.querySelector(':scope > ul');
      if (vicini.length) { ul.append(...vicini.map(riga)); ul.hidden = false; }
    }).catch(() => {});
})();
