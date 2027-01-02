// Il "+" rosa: il primo tocco apre la scritta, il secondo porta al modulo. Con il mouse la scritta si apre passandoci sopra,
// con la tastiera quando ci si arriva (piu.css): lì basta un clic. Senza questo file il "+" resta un link normale.
(() => {
  const b = document.querySelector('.piu');
  if (!b) return;
  let dito = false, da = 0;
  const chiudi = () => b.classList.remove('aperto');
  addEventListener('pointerdown', x => { dito = x.pointerType !== 'mouse'; if (!b.contains(x.target)) chiudi(); }, true);
  addEventListener('keydown', () => { dito = false; }, true);
  // su window e in cattura: così visite.js non conta il primo tocco come un link aperto
  addEventListener('click', x => {
    if (!dito || !b.contains(x.target) || b.classList.contains('aperto')) return;
    x.preventDefault(); x.stopPropagation();
    da = scrollY;
    b.classList.add('aperto');
  }, true);
  addEventListener('scroll', () => { if (Math.abs(scrollY - da) > 40) chiudi(); }, { passive: true });
  addEventListener('pageshow', chiudi);
})();
