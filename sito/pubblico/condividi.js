// Tasti "Condividi" di articoli ed eventi: link, copia del link, copertine per Instagram, tasto accanto a ogni evento degli elenchi.
(() => {
  const box = document.querySelector('.condividi'), stato = box?.querySelector('[role=status]');
  const url = box?.dataset.url || document.querySelector('link[rel=canonical]').href, title = document.querySelector('h1').textContent;
  const di = t => { stato.textContent = ''; setTimeout(() => { stato.textContent = t; }, 50); };
  const scrivi = async (testo, fatto) => {
    try { await navigator.clipboard.writeText(testo); fatto(); return true; }
    catch { return false; }  // il browser non lascia copiare
  };
  const copia = async () => { if (!await scrivi(url, () => di(box.dataset.copiato))) di(url); };
  // negli elenchi: il link dell'evento di quella riga
  const riga = async b => {
    const a = b.previousElementSibling, dati = { title: a.querySelector('strong').textContent, url: a.href };
    if (navigator.share) {
      try { return await navigator.share(dati); } catch (x) { if (x.name === 'AbortError') return; }
    }
    if (!await scrivi(dati.url, () => {
      b.querySelector('[role=status]')?.remove();
      const s = Object.assign(document.createElement('span'), { textContent: b.dataset.copiato });
      s.setAttribute('role', 'status');
      b.append(s);
      setTimeout(() => s.remove(), 2500);
    })) location.href = dati.url;
  };
  document.querySelectorAll('[data-condividi]').forEach(b => {
    b.hidden = false;
    b.addEventListener('click', async () => {
      if (b.dataset.condividi === 'riga') return riga(b);
      if (!navigator.share) { box.scrollIntoView({ block: 'center' }); return copia(); }
      try { await navigator.share({ title, url }); } catch (x) { if (x.name !== 'AbortError') copia(); }
    });
  });
  // codice del badge per il sito di chi organizza
  document.querySelectorAll('[data-codice]').forEach(b => {
    b.hidden = false;
    b.addEventListener('click', () => {
      const t = b.closest('details').querySelector('textarea'), prima = b.textContent;
      t.select();
      scrivi(t.value, () => { b.textContent = b.dataset.copiato; setTimeout(() => { b.textContent = prima; }, 2500); });
    });
  });
  if (!box) return;
  const c = box.querySelector('[data-copia]');
  c.hidden = false;
  c.addEventListener('click', copia);
  // sul telefono la copertina si apre nel menu di condivisione (Instagram, WhatsApp...); al computer si scarica
  if (!matchMedia('(pointer:coarse)').matches || !navigator.canShare) return;
  const prova = new File([''], 'a.jpg', { type: 'image/jpeg' });
  if (!navigator.canShare({ files: [prova] })) return;
  // su Android il link va insieme all'immagine (WhatsApp lo scrive sotto la foto); su iPhone farebbe sparire Instagram dal menu
  const testo = /Android/i.test(navigator.userAgent) ? { text: `${title}\n${url}` } : {};
  box.querySelectorAll('a[download]').forEach(a => {
    let file;
    const prendi = () => (file ||= fetch(a.href).then(r => { if (!r.ok) throw Error(r.status); return r.blob(); })
      .then(b => new File([b], a.download, { type: 'image/jpeg' })).catch(x => { file = null; throw x; }));
    a.addEventListener('pointerdown', () => { prendi().catch(() => {}); });
    a.addEventListener('click', async ev => {
      ev.preventDefault();
      // il link resta negli appunti, pronto per l'adesivo Link delle storie
      scrivi(url, () => di(box.dataset.incolla || box.dataset.copiato));
      try { await navigator.share({ files: [await prendi()], ...testo }); }
      catch (x) { if (x.name !== 'AbortError') location.href = a.href; }
    });
  });
})();
