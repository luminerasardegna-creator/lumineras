// Tasti "Condividi" degli articoli: link, copia del link, copertine per Instagram.
(() => {
  const box = document.querySelector('.condividi'), stato = box.querySelector('[role=status]');
  const url = document.querySelector('link[rel=canonical]').href, title = document.querySelector('h1').textContent;
  const di = t => { stato.textContent = ''; setTimeout(() => { stato.textContent = t; }, 50); };
  const copia = async () => {
    try { await navigator.clipboard.writeText(url); di(box.dataset.copiato); }
    catch { di(url); }  // il browser non lascia copiare: almeno si legge
  };
  document.querySelectorAll('[data-condividi]').forEach(b => {
    b.hidden = false;
    b.addEventListener('click', async () => {
      if (!navigator.share) { box.scrollIntoView({ block: 'center' }); return copia(); }
      try { await navigator.share({ title, url }); } catch (x) { if (x.name !== 'AbortError') copia(); }
    });
  });
  const c = box.querySelector('[data-copia]');
  c.hidden = false;
  c.addEventListener('click', copia);
  // sul telefono la copertina si apre nel menu di condivisione (Instagram, WhatsApp...); al computer si scarica
  if (!matchMedia('(pointer:coarse)').matches || !navigator.canShare) return;
  const prova = new File([''], 'a.jpg', { type: 'image/jpeg' });
  if (!navigator.canShare({ files: [prova] })) return;
  box.querySelectorAll('a[download]').forEach(a => {
    let file;
    const prendi = () => (file ||= fetch(a.href).then(r => { if (!r.ok) throw Error(r.status); return r.blob(); })
      .then(b => new File([b], a.download, { type: 'image/jpeg' })).catch(x => { file = null; throw x; }));
    a.addEventListener('pointerdown', () => { prendi().catch(() => {}); });
    a.addEventListener('click', async ev => {
      ev.preventDefault();
      try { await navigator.share({ files: [await prendi()] }); }
      catch (x) { if (x.name !== 'AbortError') location.href = a.href; }
    });
  });
})();
