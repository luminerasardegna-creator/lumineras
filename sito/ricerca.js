/* La ricerca degli eventi: la stessa sulla home (accende le luci) e sulla pagina Eventi (mostra l'elenco).
   Campo di testo, poi Cosa, Dove e Quando, come nella web app. Il modulo lo scrive search_box() in backend/seo_layout.py.
   "Cerca" sulla home apre la pagina Eventi con i filtri nell'indirizzo: ?q=&cosa=&dove=&quando=&giorno= */
window.LUMI=(()=>{
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const h=(tag,attr={},...figli)=>{const e=document.createElement(tag);for(const k in attr)if(attr[k]!=null)e.setAttribute(k,attr[k]);e.append(...figli.filter(f=>f!=null));return e};
const TX=JSON.parse($('#testi-ricerca').textContent), LN=document.documentElement.lang, LC=TX.loc, K=Math.cos(40*Math.PI/180);
const API='https://lumi-backend-w4ic.onrender.com/api/events', modulo=$('.ricerca');

/* ---------- date, sempre all'ora della Sardegna ---------- */
const pezzi=new Intl.DateTimeFormat('en-US',{timeZone:'Europe/Rome',year:'numeric',month:'2-digit',day:'2-digit'});
const giorno=d=>{const p=Object.fromEntries(pezzi.formatToParts(new Date(d)).map(x=>[x.type,x.value]));return `${p.year}-${p.month}-${p.day}`};           // 2026-12-28
const piu=(g,n)=>{const d=new Date(g+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const breve=g=>new Date(g+'T12:00:00Z').toLocaleDateString(LC,{weekday:'short',day:'numeric',month:'short',timeZone:'UTC'});
const ora=d=>new Date(d).toLocaleTimeString(LC,{hour:'2-digit',minute:'2-digit',timeZone:'Europe/Rome'});
const oggi=giorno(Date.now());
const dow=new Date(oggi+'T12:00:00Z').getUTCDay(), sabato=piu(oggi,dow===0?-1:6-dow);
const FINESTRE={oggi:[oggi,oggi],weekend:[sabato<oggi?oggi:sabato,piu(sabato,1)],mese:[oggi,piu(oggi,30)],tutto:[oggi,'9999']};
const quando=e=>{
  if(e.g1<=oggi&&e.g2>oggi)return TX.fino+breve(e.g2);
  const o=ora(e.s);return (e.g1===oggi?TX.oggi:breve(e.g1))+(o==='00:00'?'':', '+o);
};
const luogo=e=>e.c&&e.p&&!e.p.toLowerCase().includes(e.c.toLowerCase())?e.p+', '+e.c:e.p||e.c||TX.isola;
const piano=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[\u2019']/g,' ').replace(/ +/g,' ').toLowerCase().trim();
// film e avvisi non hanno una pagina sul sito (tidy() in backend/seo.py): si aprono nella web app
const link=e=>e.m.includes('cinema')||/^info\s?point/i.test(e.t)?'https://lumi.luminerasardegna.it/event/'+encodeURIComponent(e.id)+(LN==='it'?'':'?lang='+LN):TX.evento+(piano(e.t).replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,70).replace(/-$/,'')||'lumi')+'/'+encodeURIComponent(e.id);

/* ---------- stato ---------- */
const VUOTO={q:'',cosa:'',dove:'',quando:'mese',giorno:''}, st={...VUOTO}, L={eventi:[],caricati:false,errore:false,cambia:()=>{}};
const attivi=()=>Object.keys(VUOTO).some(k=>st[k]!==VUOTO[k]);
// singolare e plurale valgono uguale: "mostre" trova "mostra" (stessa regola della web app, backend/search_words.py)
const parola=x=>{const r=x.replace(/[^\p{L}\p{N}]/gu,'\\$&');return new RegExp(/[aeio]$/.test(x)&&(x.length>5||/^(sagr|fest)[ae]$/.test(x))?r.slice(0,-1)+'[aeio]':r)};
const cercato=e=>!st.q||(e.testo??=piano([e.t,e.p,e.c].filter(Boolean).join(' ')),piano(st.q).split(' ').every(x=>parola(x).test(e.testo)));
const dentro=e=>{
  if(!cercato(e)||(st.dove&&e.c!==st.dove)||(st.cosa&&!e.m.includes(st.cosa)))return false;
  const [a,b]=st.quando==='data'&&st.giorno?[st.giorno,st.giorno]:FINESTRE[st.quando]||FINESTRE.mese;return e.g1<=b&&e.g2>=a;
};
const filtrati=()=>{const visti=new Set();return L.eventi.filter(dentro).sort((a,b)=>(a.g1<oggi)-(b.g1<oggi)).filter(e=>!visti.has(e.t)&&visti.add(e.t))};   // prima quelli che iniziano, poi quelli già in corso
// "cagliri" -> Cagliari: paesi scritti quasi come la ricerca (stessa regola della web app, src/town-guess.ts)
const errori=(a,b)=>{const d=[...Array(a.length+1)].map((_,i)=>[i,...Array(b.length).fill(0)]);for(let j=1;j<=b.length;j++)d[0][j]=j;
  for(let i=1;i<=a.length;i++)for(let j=1;j<=b.length;j++){d[i][j]=Math.min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(a[i-1]!==b[j-1]));if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])d[i][j]=Math.min(d[i][j],d[i-2][j-2]+1)}return d[a.length][b.length]};
const forse=()=>{const q=piano(st.q).replace(/[^a-z]/g,'');return q.length<4?[]:[...new Set(L.eventi.map(e=>e.c).filter(Boolean))].map(c=>[c,errori(q,piano(c).replace(/[^a-z]/g,''))]).filter(x=>x[1]<=(q.length>6?2:1)).sort((a,b)=>a[1]-b[1]).slice(0,2).map(x=>x[0])};
const conta=n=>!L.caricati?TX.momento:n+' '+(n===1?TX.uno:TX.piu)+' '+(st.quando==='data'&&st.giorno?breve(st.giorno):TX.fin[st.quando]||'');
const indirizzo=()=>{const p=new URLSearchParams();for(const k in VUOTO)if(st[k]&&st[k]!==VUOTO[k])p.set(k,st[k]);const s=p.toString();return s?'?'+s:''};

/* ---------- modulo ---------- */
const scelte=$$('.filtri3 select',modulo), campo=$('input[type=search]',modulo), altro=$('.giorno',modulo), data=$('input',altro);
function segna(){
  scelte.forEach(s=>{const k=s.name,v=st[k],l=s.parentNode,on=v!==VUOTO[k];s.value=v;l.classList.toggle('scelta',on);
    l.firstElementChild.textContent=!on?s.getAttribute('aria-label'):v==='data'?breve(st.giorno):s.selectedOptions[0]?.textContent||v});
  altro.hidden=st.quando!=='data';data.value=st.giorno;data.disabled=altro.hidden;
}
const nuovo=()=>{segna();L.cambia()};
const scrivo=()=>{const q=campo.value.trim();if(q&&!st.q&&st.quando==='mese')st.quando='tutto';if(!q&&st.q&&st.quando==='tutto')st.quando='mese';st.q=q;nuovo()};   // chi cerca un nome lo vuole anche se manca più di un mese
campo.addEventListener('input',scrivo);
scelte.forEach(s=>s.addEventListener('change',()=>{
  const k=s.name;st[k]=s.value;
  if(k==='dove'&&st.dove&&st.quando==='mese')st.quando='tutto';
  if(k==='quando')st.giorno=st.quando==='data'?st.giorno||oggi:'';
  nuovo();if(st.quando==='data'&&k==='quando')try{data.showPicker()}catch{}
}));
data.min=oggi;data.addEventListener('change',()=>{st.giorno=data.value;if(!st.giorno)st.quando='mese';nuovo()});
const azzera=()=>{Object.assign(st,VUOTO);campo.value='';nuovo()};
{ // filtri scritti nell'indirizzo
  const p=new URLSearchParams(location.search);for(const k in VUOTO)if(p.get(k))st[k]=p.get(k).slice(0,80);
  if(!(st.quando in FINESTRE)&&!(st.quando==='data'&&/^\d{4}-\d\d-\d\d$/.test(st.giorno)))st.quando='mese';
  if(st.quando!=='data')st.giorno='';if(st.cosa&&!TX.umori[st.cosa])st.cosa='';campo.value=st.q;
}

/* ---------- dati: prima quelli salvati col sito, poi quelli aggiornati di Lumi ---------- */
const COMUNI=[];
const prepara=l=>l.map(e=>({...e,t:e.t.replace(/'/g,'\u2019'),g1:giorno(e.s),g2:giorno(e.e||e.s)})).map(e=>e.g2<e.g1?{...e,g2:e.g1}:e).filter(e=>e.g2>=oggi).sort((a,b)=>a.s<b.s?-1:1);
function daLumi(l){
  return l.filter(e=>e.status==='approved').map(e=>{
    const ok=!/da verificare/.test(e.address_complete||'')&&!(Math.abs(e.latitude-40.558)<1e-6&&Math.abs(e.longitude-8.318)<1e-6&&!/lghero/.test(e.address_complete||''));
    let c=null;if(ok){let m=.004;for(const k of COMUNI){const d=(k.la-e.latitude)**2+((k.lo-e.longitude)*K)**2;if(d<m){m=d;c=k.c}}}
    return {id:String(e.id),t:String(e['title_'+LN]||e.title_it||'').trim(),s:e.start_datetime,e:e.end_datetime,p:(e.location_name||'').trim(),c,la:ok?e.latitude:null,lo:ok?e.longitude:null,m:(e.mood_ids||[]).map(m=>m.slice(5)),i:e.image_url};
  });
}
const json=(u,o)=>fetch(u,o).then(r=>{if(!r.ok)throw Error(r.status);return r.json()});
const attesa=ms=>new Promise(r=>setTimeout(r,ms));
const arrivano=l=>{
  L.eventi=l;L.caricati=true;const paesi=[...new Set(l.map(e=>e.c).filter(c=>c&&c.length<30))].sort((a,b)=>a.localeCompare(b,'it'));
  $('#paesi').replaceChildren(...paesi.map(c=>h('option',{value:c})));
  const d=scelte.find(s=>s.name==='dove');d.replaceChildren(d.options[0],...(st.dove&&!paesi.includes(st.dove)?[st.dove,...paesi]:paesi).map(c=>h('option',{value:c},c)));nuovo();
};
const salvati=()=>json('/data/eventi.json');
let chiesti=null;
const carica=()=>chiesti??=salvati().catch(()=>attesa(1500).then(salvati)).then(l=>{COMUNI.push(...l.filter(e=>e.c&&e.la));arrivano(prepara(l))}).catch(e=>console.warn('eventi salvati',e))
  .then(()=>json(API,{signal:AbortSignal.timeout?.(90000)})).then(n=>{const nuovi=Array.isArray(n)?prepara(daLumi(n)):[];if(nuovi.length)arrivano(nuovi)}).catch(()=>{})
  .then(()=>{if(!L.caricati){L.errore=true;L.cambia()}});

/* ---------- pagina Eventi: l'elenco trovato prende il posto del calendario ---------- */
const box=$('#risultati');
if(box){
  const cal=$('#calendario'), titolo=$('h2',box), lista=$('ul',box), ancora=$('[data-altri]',box), consiglio=$('.forse',box);let quanti=20,toccato=attivi();
  const mostra=()=>{
    const si=attivi();box.hidden=!si;cal.hidden=si;if(!si)return;
    const l=filtrati();titolo.textContent=L.errore?TX.errore:!L.caricati?TX.carico:l.length?conta(l.length):TX.nessuno;
    lista.replaceChildren(...l.slice(0,quanti).map(e=>h('li',{},h('a',{href:link(e)},h('strong',{},e.t),h('span',{},h('time',{datetime:e.g1},quando(e)),' · '+luogo(e))))));
    const f=L.caricati&&!l.length&&st.q?forse():[];consiglio.hidden=!f.length;
    consiglio.replaceChildren(TX.forse,...f.map(c=>{const b=h('button',{type:'button',class:'tasto chiaro'},c);b.onclick=()=>{campo.value=c;scrivo();tocco()};return b}));
    ancora.hidden=l.length<=quanti;
  };
  L.cambia=()=>{if(attivi())carica();mostra()};
  const tocco=()=>{quanti=20;history.replaceState(null,'',location.pathname+indirizzo())};
  modulo.addEventListener('input',()=>setTimeout(tocco));modulo.addEventListener('change',()=>setTimeout(tocco));
  modulo.addEventListener('submit',e=>{e.preventDefault();document.activeElement.blur();if(attivi())box.scrollIntoView({behavior:'smooth'})});
  ancora.onclick=()=>{quanti+=20;mostra()};$('[data-azzera]',box).onclick=()=>{azzera();tocco()};
  carica();
}else modulo.addEventListener('submit',e=>{e.preventDefault();location.href=modulo.getAttribute('action')+indirizzo()});
nuovo();
return Object.assign(L,{$,$$,h,TX,LN,LC,K,st,dentro,filtrati,conta,quando,luogo,link,carica,attesa});
})();
