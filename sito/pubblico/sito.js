{
const TX=JSON.parse(document.getElementById('testi').textContent), BASE=TX.base, LN=document.documentElement.lang, LC=TX.loc;
const APP='https://lumi.luminerasardegna.it', API='https://lumi-backend-w4ic.onrender.com/api/events';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const h=(tag,attr={},...figli)=>{const e=document.createElement(tag);for(const k in attr)if(attr[k]!=null)e.setAttribute(k,attr[k]);e.append(...figli.filter(f=>f!=null));return e};
const poco=matchMedia('(prefers-reduced-motion: reduce)');
let lento=false;                                             // senza scheda grafica l'animazione blocca la pagina: resta il disegno, fermo
const fermo={get matches(){return poco.matches||lento}};
const UMORI=TX.umori;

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

/* ---------- stato ---------- */
let caricati=false,eventi=[],costa=[[[8.368,40.496],[8.338,40.5],[8.339,40.507],[8.309,40.561],[8.315,40.561],[8.311,40.565],[8.317,40.565],[8.317,40.572],[8.295,40.593],[8.274,40.592],[8.263,40.583],[8.247,40.582],[8.244,40.57],[8.203,40.569],[8.198,40.576],[8.22,40.601],[8.209,40.615],[8.196,40.618],[8.189,40.616],[8.189,40.607],[8.182,40.599],[8.173,40.594],[8.172,40.582],[8.167,40.584],[8.163,40.581],[8.164,40.56],[8.15,40.586],[8.144,40.624],[8.187,40.639],[8.199,40.673],[8.196,40.677],[8.205,40.68],[8.203,40.688],[8.175,40.695],[8.169,40.709],[8.133,40.731],[8.154,40.749],[8.166,40.767],[8.167,40.781],[8.161,40.791],[8.184,40.812],[8.193,40.826],[8.193,40.835],[8.219,40.87],[8.222,40.892],[8.213,40.903],[8.192,40.914],[8.191,40.921],[8.176,40.935],[8.202,40.973],[8.213,40.961],[8.236,40.949],[8.233,40.94],[8.228,40.939],[8.236,40.917],[8.232,40.911],[8.239,40.903],[8.282,40.864],[8.314,40.845],[8.343,40.841],[8.35,40.85],[8.384,40.851],[8.352,40.851],[8.35,40.84],[8.418,40.84],[8.459,40.82],[8.525,40.824],[8.567,40.833],[8.604,40.849],[8.625,40.864],[8.633,40.882],[8.683,40.903],[8.7,40.915],[8.711,40.918],[8.726,40.913],[8.74,40.918],[8.768,40.916],[8.79,40.922],[8.835,40.956],[8.866,40.987],[8.877,41.009],[8.869,41.015],[8.888,41.017],[8.882,41.028],[8.892,41.027],[8.904,41.036],[8.916,41.036],[8.929,41.043],[8.982,41.087],[8.99,41.103],[8.997,41.105],[9.012,41.124],[9.046,41.138],[9.061,41.128],[9.108,41.134],[9.123,41.147],[9.121,41.155],[9.149,41.155],[9.159,41.161],[9.171,41.175],[9.159,41.186],[9.154,41.197],[9.167,41.229],[9.16,41.236],[9.144,41.232],[9.138,41.239],[9.144,41.247],[9.165,41.236],[9.181,41.248],[9.194,41.246],[9.195,41.24],[9.215,41.255],[9.235,41.258],[9.237,41.246],[9.261,41.241],[9.28,41.229],[9.282,41.218],[9.27,41.197],[9.277,41.193],[9.288,41.219],[9.299,41.204],[9.289,41.198],[9.29,41.193],[9.315,41.192],[9.32,41.203],[9.319,41.196],[9.332,41.185],[9.341,41.192],[9.331,41.195],[9.342,41.206],[9.35,41.208],[9.354,41.203],[9.363,41.208],[9.37,41.183],[9.381,41.188],[9.386,41.181],[9.423,41.177],[9.422,41.166],[9.406,41.157],[9.43,41.155],[9.432,41.141],[9.443,41.135],[9.441,41.105],[9.45,41.104],[9.471,41.128],[9.472,41.132],[9.464,41.137],[9.467,41.143],[9.512,41.141],[9.519,41.143],[9.512,41.151],[9.516,41.156],[9.527,41.156],[9.537,41.14],[9.526,41.134],[9.546,41.134],[9.539,41.121],[9.54,41.114],[9.547,41.113],[9.561,41.12],[9.569,41.11],[9.562,41.084],[9.549,41.079],[9.542,41.083],[9.543,41.09],[9.535,41.082],[9.529,41.069],[9.541,41.065],[9.523,41.052],[9.523,41.031],[9.505,41.009],[9.521,41.01],[9.53,41.018],[9.527,41.027],[9.561,41.038],[9.551,41.007],[9.555,41.004],[9.57,41.008],[9.577,41.003],[9.58,41.014],[9.586,41.011],[9.594,41.022],[9.609,41.018],[9.623,41.005],[9.639,41.001],[9.655,41.004],[9.665,40.996],[9.647,40.985],[9.611,41.003],[9.598,40.991],[9.585,40.986],[9.584,40.976],[9.594,40.968],[9.568,40.942],[9.575,40.928],[9.563,40.924],[9.539,40.926],[9.534,40.933],[9.527,40.933],[9.508,40.929],[9.524,40.922],[9.508,40.924],[9.502,40.92],[9.502,40.913],[9.561,40.921],[9.576,40.904],[9.589,40.9],[9.612,40.919],[9.644,40.92],[9.618,40.889],[9.636,40.884],[9.643,40.873],[9.648,40.877],[9.646,40.88],[9.654,40.88],[9.658,40.876],[9.653,40.863],[9.665,40.853],[9.681,40.861],[9.704,40.843],[9.727,40.843],[9.725,40.838],[9.709,40.832],[9.686,40.835],[9.682,40.821],[9.692,40.811],[9.688,40.806],[9.681,40.809],[9.674,40.804],[9.671,40.785],[9.687,40.766],[9.718,40.751],[9.712,40.74],[9.716,40.709],[9.723,40.7],[9.742,40.691],[9.75,40.678],[9.742,40.634],[9.744,40.624],[9.753,40.616],[9.752,40.601],[9.763,40.588],[9.782,40.581],[9.791,40.57],[9.796,40.545],[9.828,40.528],[9.817,40.488],[9.793,40.443],[9.774,40.427],[9.773,40.411],[9.764,40.391],[9.754,40.381],[9.73,40.375],[9.682,40.337],[9.636,40.283],[9.624,40.252],[9.63,40.19],[9.646,40.168],[9.657,40.142],[9.686,40.111],[9.728,40.091],[9.736,40.079],[9.722,40.052],[9.706,40.034],[9.699,40.002],[9.687,39.984],[9.687,39.949],[9.7,39.936],[9.706,39.937],[9.706,39.942],[9.711,39.939],[9.716,39.928],[9.713,39.922],[9.69,39.916],[9.681,39.891],[9.683,39.868],[9.697,39.853],[9.684,39.84],[9.67,39.786],[9.676,39.711],[9.66,39.697],[9.661,39.678],[9.647,39.652],[9.658,39.58],[9.651,39.549],[9.639,39.541],[9.632,39.504],[9.644,39.486],[9.645,39.461],[9.639,39.439],[9.631,39.433],[9.607,39.386],[9.598,39.349],[9.604,39.32],[9.634,39.299],[9.607,39.294],[9.582,39.265],[9.571,39.241],[9.563,39.198],[9.565,39.189],[9.578,39.184],[9.579,39.176],[9.57,39.167],[9.562,39.138],[9.556,39.133],[9.532,39.129],[9.521,39.118],[9.524,39.095],[9.502,39.11],[9.509,39.122],[9.503,39.131],[9.484,39.135],[9.466,39.127],[9.451,39.129],[9.438,39.122],[9.434,39.13],[9.409,39.143],[9.392,39.145],[9.39,39.157],[9.384,39.163],[9.369,39.175],[9.347,39.18],[9.339,39.193],[9.322,39.204],[9.305,39.205],[9.297,39.213],[9.247,39.217],[9.231,39.228],[9.213,39.227],[9.186,39.219],[9.167,39.206],[9.16,39.194],[9.17,39.189],[9.161,39.182],[9.14,39.189],[9.111,39.214],[9.07,39.199],[9.039,39.173],[9.019,39.149],[9.009,39.123],[9.016,39.105],[9.017,39.087],[9.024,39.082],[9.037,39.088],[9.054,39.085],[9.038,39.086],[9.025,39.081],[9.046,39.056],[9.024,39.02],[9.027,39.001],[9.018,38.996],[9.014,38.986],[9.0,38.986],[8.994,38.976],[8.921,38.926],[8.903,38.905],[8.855,38.876],[8.839,38.88],[8.835,38.877],[8.822,38.893],[8.809,38.894],[8.806,38.9],[8.8,38.897],[8.801,38.884],[8.779,38.904],[8.782,38.912],[8.72,38.937],[8.719,38.926],[8.682,38.909],[8.664,38.913],[8.67,38.897],[8.665,38.894],[8.654,38.898],[8.648,38.89],[8.649,38.886],[8.659,38.882],[8.658,38.871],[8.64,38.865],[8.637,38.868],[8.647,38.876],[8.641,38.883],[8.646,38.894],[8.608,38.893],[8.607,38.904],[8.621,38.921],[8.623,38.937],[8.619,38.949],[8.603,38.963],[8.587,38.956],[8.585,38.96],[8.589,38.964],[8.566,38.997],[8.567,39.01],[8.576,39.02],[8.575,39.032],[8.565,39.045],[8.549,39.044],[8.531,39.059],[8.498,39.063],[8.468,39.055],[8.47,39.052],[8.453,39.025],[8.45,38.989],[8.442,38.968],[8.43,38.96],[8.409,38.957],[8.371,39.019],[8.373,39.023],[8.37,39.022],[8.364,39.032],[8.35,39.078],[8.35,39.083],[8.358,39.088],[8.351,39.098],[8.361,39.101],[8.362,39.109],[8.37,39.114],[8.38,39.1],[8.41,39.102],[8.426,39.109],[8.434,39.095],[8.456,39.084],[8.46,39.065],[8.467,39.057],[8.478,39.061],[8.479,39.072],[8.488,39.085],[8.466,39.119],[8.44,39.115],[8.435,39.132],[8.437,39.156],[8.414,39.172],[8.409,39.165],[8.417,39.148],[8.411,39.15],[8.399,39.194],[8.396,39.199],[8.382,39.202],[8.369,39.216],[8.367,39.228],[8.411,39.264],[8.424,39.268],[8.437,39.29],[8.432,39.311],[8.418,39.324],[8.42,39.333],[8.396,39.34],[8.396,39.347],[8.387,39.352],[8.389,39.363],[8.373,39.374],[8.379,39.374],[8.385,39.391],[8.404,39.408],[8.413,39.428],[8.411,39.441],[8.393,39.447],[8.382,39.457],[8.387,39.476],[8.41,39.493],[8.45,39.545],[8.471,39.599],[8.466,39.616],[8.455,39.62],[8.45,39.633],[8.457,39.67],[8.445,39.678],[8.455,39.71],[8.447,39.718],[8.449,39.742],[8.444,39.758],[8.451,39.769],[8.46,39.768],[8.498,39.721],[8.499,39.717],[8.489,39.716],[8.503,39.714],[8.508,39.722],[8.506,39.73],[8.521,39.746],[8.512,39.753],[8.532,39.772],[8.545,39.795],[8.556,39.849],[8.553,39.861],[8.546,39.86],[8.566,39.86],[8.569,39.864],[8.544,39.866],[8.54,39.869],[8.545,39.875],[8.539,39.888],[8.53,39.899],[8.506,39.908],[8.49,39.902],[8.492,39.91],[8.482,39.904],[8.466,39.904],[8.469,39.901],[8.442,39.88],[8.435,39.858],[8.432,39.862],[8.438,39.868],[8.439,39.875],[8.432,39.887],[8.412,39.9],[8.402,39.899],[8.399,39.904],[8.401,39.957],[8.394,39.98],[8.41,39.999],[8.414,40.017],[8.402,40.033],[8.381,40.03],[8.377,40.036],[8.384,40.042],[8.397,40.044],[8.399,40.051],[8.412,40.041],[8.438,40.052],[8.444,40.048],[8.454,40.051],[8.493,40.087],[8.485,40.118],[8.472,40.131],[8.458,40.154],[8.461,40.172],[8.456,40.177],[8.467,40.2],[8.462,40.214],[8.465,40.228],[8.484,40.274],[8.482,40.285],[8.471,40.291],[8.459,40.318],[8.443,40.319],[8.427,40.335],[8.383,40.339],[8.384,40.35],[8.379,40.36],[8.389,40.371],[8.402,40.409],[8.395,40.438],[8.368,40.496]],[[8.319,41.121],[8.326,41.114],[8.323,41.106],[8.343,41.098],[8.348,41.09],[8.335,41.079],[8.339,41.061],[8.326,41.054],[8.281,41.065],[8.275,41.056],[8.259,41.051],[8.266,41.046],[8.235,41.024],[8.248,41.027],[8.251,41.013],[8.264,41.001],[8.258,40.989],[8.255,40.985],[8.211,40.987],[8.211,40.993],[8.218,40.993],[8.211,41.004],[8.23,41.023],[8.22,41.029],[8.224,41.034],[8.22,41.041],[8.245,41.047],[8.265,41.072],[8.274,41.076],[8.284,41.075],[8.281,41.088],[8.273,41.097],[8.276,41.105],[8.305,41.106],[8.319,41.121]],[[9.471,41.245],[9.482,41.237],[9.486,41.217],[9.48,41.216],[9.479,41.2],[9.464,41.184],[9.481,41.186],[9.471,41.177],[9.47,41.169],[9.469,41.177],[9.454,41.192],[9.447,41.191],[9.442,41.181],[9.436,41.183],[9.441,41.196],[9.456,41.2],[9.447,41.215],[9.459,41.228],[9.461,41.243],[9.471,41.245]],[[9.341,41.253],[9.355,41.248],[9.36,41.242],[9.356,41.235],[9.346,41.229],[9.335,41.233],[9.334,41.248],[9.341,41.253]],[[9.421,41.268],[9.431,41.26],[9.436,41.247],[9.433,41.226],[9.439,41.235],[9.446,41.234],[9.436,41.229],[9.44,41.216],[9.383,41.21],[9.374,41.226],[9.377,41.234],[9.401,41.243],[9.4,41.258],[9.413,41.251],[9.415,41.268],[9.421,41.268]],[[9.735,40.924],[9.742,40.911],[9.717,40.903],[9.697,40.89],[9.674,40.892],[9.735,40.924]],[[8.309,39.188],[8.306,39.163],[8.311,39.149],[8.308,39.144],[8.313,39.139],[8.306,39.103],[8.29,39.096],[8.255,39.104],[8.247,39.111],[8.255,39.115],[8.249,39.126],[8.252,39.129],[8.24,39.141],[8.22,39.146],[8.23,39.165],[8.242,39.164],[8.267,39.179],[8.297,39.179],[8.309,39.188]]],
  luci=[],perNome=[],finestra='mese',umore='',quanti=10,scelta=null,sopra=null;
let vista='elenco';try{vista=localStorage.getItem('vista')==='griglia'?'griglia':'elenco'}catch{}
const prepara=l=>l.map(e=>({...e,t:e.t.replace(/'/g,'\u2019'),g1:giorno(e.s),g2:giorno(e.e||e.s)})).map(e=>e.g2<e.g1?{...e,g2:e.g1}:e).filter(e=>e.g2>=oggi).sort((a,b)=>a.s<b.s?-1:1);
let parola='',data='';                                         // la ricerca: parole (paese, titolo, luogo) e un giorno preciso
const piano=s=>s.normalize('NFD').replace(/[\u0300-\u036f\u2019']/g,' ').replace(/ +/g,' ').toLowerCase().trim();
const cercato=e=>!parola||(e.testo??=piano([e.t,e.p,e.c].filter(Boolean).join(' ')),piano(parola).split(' ').every(x=>e.testo.includes(x)));
const dentro=(e,f=finestra)=>!cercato(e)?false:data?e.g1<=data&&e.g2>=data:e.g1<=FINESTRE[f][1]&&e.g2>=FINESTRE[f][0];

/* ---------- mappa ---------- */
const K=Math.cos(40*Math.PI/180), X=lo=>(lo-8.98)*K, Y=la=>40.07-la;   // unità: gradi di latitudine, centro isola
const isola=$('#isola'), cx=isola.getContext('2d'), testa=$('header'), lettere=$$('h1 span');
let W,H,S,CX,CY,DPR,stretto,sagoma,base0,Z=1,DX=0,DY=0;   // Z e D: zoom e spostamento della mappa
const px=p=>[CX+X(p[0])*S,CY+Y(p[1])*S];
function misura(){
  W=testa.clientWidth;H=testa.clientHeight;DPR=Math.min(devicePixelRatio||1,2);stretto=W<=760;
  isola.width=W*DPR;isola.height=H*DPR;
  // le lettere si adattano al font: si misurano a 100px e poi si scalano
  lettere.forEach(l=>l.style.fontSize='100px');
  const st=getComputedStyle(lettere[0]);cx.setTransform(1,0,0,1,0,0);cx.font=`${st.fontWeight} 100px ${st.fontFamily}`;
  const mt=cx.measureText('LUMI'), cap=mt.actualBoundingBoxAscent/100, base=.5+(mt.fontBoundingBoxAscent-mt.fontBoundingBoxDescent)/200;
  // contorno vero dell'inchiostro: i corsivi escono dalla loro casella
  const [ia,ib]=lettere.map(l=>{const m=cx.measureText(l.textContent);return {s:m.actualBoundingBoxLeft/100,w:(m.actualBoundingBoxLeft+m.actualBoundingBoxRight)/100,av:m.width/100}});
  const a1=ia.w,b1=ib.w;let fs,riga,orlo;
  if(stretto){
    // LU e MI ai lati dell'isola: si cerca l'altezza dove la costa lascia più posto alle lettere
    const alto=68,spazio=H-262-alto;S=Math.min(spazio/2.5,W*.42);CY=alto+spazio/2;let meta;fs=0;
    for(let ys=-.25;ys<.16;ys+=.05){
      let f=Math.min(150,H*.2)/cap,o,e;
      for(let i=0;i<8;i++){
        const m=(f*cap/2+4)/S;o=e=0;
        for(const g of costa)for(const p of g)if(Math.abs(Y(p[1])-ys)<m){o=Math.max(o,-X(p[0]));e=Math.max(e,X(p[0]))}
        const g=(W-32-(o+e)*S)/(a1+b1);if(g>=f)break;f=g;
      }
      if(f>fs){fs=f;meta=CY+ys*S;const libero=(W-(o+e)*S-(a1+b1)*f)/4;CX=2*libero+a1*f+o*S;orlo=[CX-o*S,CX+e*S]}
    }
    riga=meta+fs*cap/2;
  }else{
    S=(H-130)/2.5;if(S*1.34>W*.36)S=W*.36/1.34;CX=W/2;CY=(H-60)/2-4;
    fs=Math.min((W/2-S*.68-56)/Math.max(a1,b1),H*.5/cap);riga=CY-20+fs*cap/2;
  }
  const a=a1*fs,b=b1*fs;lettere.forEach(l=>{l.style.fontSize=fs+'px';l.style.top=riga-base*fs+'px'});
  if(stretto){lettere[0].style.left=(orlo[0]-a)/2+ia.s*fs+'px';lettere[1].style.left=(orlo[1]+W-b)/2+ib.s*fs+'px'}
  else{const vano=W/2-S*.68;lettere[0].style.left=(vano-a)/2+ia.s*fs+'px';lettere[1].style.left=W-(vano+b)/2+ib.s*fs+'px'}
  const gr=$('.grande');gr.style.cssText='font-size:100px;width:max-content';gr.style.fontSize=100*(W-parseFloat(getComputedStyle(gr.parentNode).paddingLeft)*2)/gr.offsetWidth+'px';
  base0={S,CX,CY};inquadra();
}
function inquadra(){
  const lx=.8*base0.S*(Z-1),ly=1.35*base0.S*(Z-1);
  DX=Math.max(-lx,Math.min(lx,DX));DY=Math.max(-ly,Math.min(ly,DY));
  S=base0.S*Z;CX=base0.CX+DX;CY=base0.CY+DY;
  sagoma=new Path2D();
  for(const r of costa){r.forEach((p,i)=>{const q=px(p);i?sagoma.lineTo(...q):sagoma.moveTo(...q)});sagoma.closePath()}
  luci.forEach(l=>[l.x,l.y]=px([l.lo,l.la]));
}
function accendi(){
  const m=new Map();
  for(const e of eventi){
    if(e.la==null||!dentro(e)||(umore&&!e.m.includes(umore)))continue;
    const k=e.c||e.la.toFixed(2)+e.lo.toFixed(2);
    const l=m.get(k)||m.set(k,{nome:e.c||e.p,la:0,lo:0,ev:[]}).get(k);l.ev.push(e);l.la+=e.la;l.lo+=e.lo;
  }
  luci=[...m.values()].map((l,i)=>({...l,la:l.la/l.ev.length,lo:l.lo/l.ev.length,f:i*2.4,r:2+Math.min(5,Math.sqrt(l.ev.length))*1.1}));
  perNome=[...luci].sort((a,b)=>b.ev.length-a.ev.length);
  if(W)luci.forEach(l=>[l.x,l.y]=px([l.lo,l.la]));
  chiudi();
}
const alone=document.createElement('canvas');alone.width=alone.height=128;
{const c=alone.getContext('2d'),g=c.createRadialGradient(64,64,0,64,64,64);g.addColorStop(0,'rgba(255,240,166,.75)');g.addColorStop(.25,'rgba(255,232,140,.28)');g.addColorStop(1,'rgba(255,232,140,0)');c.fillStyle=g;c.fillRect(0,0,128,128)}
function disegna(t){
  cx.setTransform(DPR,0,0,DPR,0,0);cx.clearRect(0,0,W,H);
  cx.fillStyle='#0d2a1f';cx.fill(sagoma);
  for(const l of luci){
    const v=fermo.matches?1:.8+.2*Math.sin(t*1.3+l.f), on=l===sopra||l===scelta, r=l.r*(1+(Z-1)*.12), R=r*(on?9:6.5)*v;
    if(l.x<-R||l.x>W+R||l.y<-R||l.y>H+R)continue;
    cx.drawImage(alone,l.x-R,l.y-R,R*2,R*2);
    cx.fillStyle=on?'#fff':'#fff0a6';cx.beginPath();cx.arc(l.x,l.y,r*(on?1.4:1)*(.9+.1*v),0,7);cx.fill();
  }
  if(Z>=2.2){                                                  // da vicino compaiono i nomi, senza accavallarsi
    const occ=[];cx.font='500 13px "Spline Sans Mono",monospace';cx.lineJoin='round';cx.lineWidth=4;cx.strokeStyle='#0d2a1f';cx.fillStyle='#e6f2e4';
    for(const l of perNome){
      if(!l.nome||l.x<0||l.x>W||l.y<0||l.y>H)continue;
      const w=l.lw||(l.lw=cx.measureText(l.nome).width), x=l.x+l.r*1.5+6, y=l.y;
      if(x+w>W-4||occ.some(o=>x<o[1]&&x+w>o[0]&&Math.abs(y-o[2])<18))continue;
      occ.push([x-14,x+w+6,y]);cx.strokeText(l.nome,x,y+4);cx.fillText(l.nome,x,y+4);
    }
  }
  if(sopra&&sopra!==scelta){
    const s=sopra.nome+' · '+sopra.ev.length;cx.font='500 14px "Spline Sans Mono",monospace';
    const w=cx.measureText(s).width+20, x=Math.min(Math.max(8,sopra.x-w/2),W-w-8), y=sopra.y-44;
    cx.fillStyle='#fbfdf7';cx.beginPath();cx.roundRect(x,y,w,28,8);cx.fill();cx.fillStyle='#0d2a1f';cx.fillText(s,x+10,y+19);
  }
}
const vicina=(e,max)=>{const b=isola.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top;let m=max,k=null;for(const l of luci){const d=Math.hypot(l.x-x,l.y-y);if(d<m){m=d;k=l}}return k};
isola.addEventListener('pointermove',e=>{if(e.pointerType!=='touch'){sopra=vicina(e,22);isola.style.cursor=sopra?'pointer':'';if(fermo.matches)disegna(0)}});
isola.addEventListener('pointerleave',()=>{sopra=null;if(fermo.matches)disegna(0)});
isola.addEventListener('click',e=>{if(mosso){mosso=false;return}const l=vicina(e,30);l?apri(l):chiudi();if(fermo.matches)disegna(0)});
addEventListener('keydown',e=>{if(e.key==='Escape')chiudi()});

/* ---------- zoom: due dita, pulsanti, Ctrl+rotella; da ingrandita la mappa si trascina ---------- */
let mosso=false,anima=0;const intera=$('#intera'),meno=$('#meno'),piuz=$('#piuz');
function ingrandisci(z,x,y){
  z=Math.max(1,Math.min(6,z));const k=z/Z;DX=x-(x-CX)*k-base0.CX;DY=y-(y-CY)*k-base0.CY;Z=z;if(Z<1.02){Z=1;DX=DY=0}
  inquadra();const v=Z>1;testa.classList.toggle('vicino',v);intera.hidden=!v;meno.disabled=!v;piuz.disabled=Z>=6;chiudi();avanti();
}
function verso(z){
  cancelAnimationFrame(anima);const da=Z,t0=performance.now(),x=base0.CX,y=base0.CY;if(fermo.matches)return ingrandisci(z,x,y);
  const f=t=>{const k=Math.max(0,Math.min(1,(t-t0)/280));ingrandisci(da*(z/da)**(1-(1-k)**3),x,y);if(k<1)anima=requestAnimationFrame(f)};anima=requestAnimationFrame(f);
}
piuz.onclick=()=>verso(Math.min(6,Z*1.8));meno.onclick=()=>verso(Math.max(1,Z/1.8));intera.onclick=()=>verso(1);
// sposta la mappa e restituisce quanto non è riuscita a muoversi in verticale
function sposta(dx,dy){const y=DY+dy;DX+=dx;DY=y;inquadra();avanti();return y-DY}
{
  let dita=null;
  const leggi=e=>{const b=isola.getBoundingClientRect(),p=[...e.touches].slice(0,2).map(t=>[t.clientX-b.left,t.clientY-b.top]);
    return p.length>1?{x:(p[0][0]+p[1][0])/2,y:(p[0][1]+p[1][1])/2,d:Math.hypot(p[0][0]-p[1][0],p[0][1]-p[1][1])}:p.length?{x:p[0][0],y:p[0][1],d:0,cy:e.touches[0].clientY}:null};
  isola.addEventListener('touchstart',e=>{cancelAnimationFrame(anima);dita=leggi(e);if(e.touches.length>1&&e.cancelable)e.preventDefault()},{passive:false});
  isola.addEventListener('touchmove',e=>{
    const n=leggi(e);if(!dita||!base0||(!n.d&&Z===1))return;if(!e.cancelable)return;e.preventDefault();
    if(n.d&&dita.d){sposta(n.x-dita.x,n.y-dita.y);ingrandisci(Z*n.d/dita.d,n.x,n.y);dita=n}
    else if(!n.d&&!dita.d){const resto=sposta(n.x-dita.x,n.cy-dita.cy);if(resto)scrollBy({top:-resto,behavior:'instant'});dita=leggi(e)}   // a fondo corsa scorre la pagina
    else dita=n;
  },{passive:false});
  for(const f of ['touchend','touchcancel'])isola.addEventListener(f,e=>{dita=leggi(e)});
  let giu=null;
  isola.addEventListener('pointerdown',e=>{mosso=false;if(e.pointerType==='mouse'&&e.button===0&&Z>1)giu=[e.clientX,e.clientY,0]});
  addEventListener('pointermove',e=>{if(!giu)return;const dx=e.clientX-giu[0],dy=e.clientY-giu[1];giu[2]+=Math.abs(dx)+Math.abs(dy);if(giu[2]>5){if(!mosso)chiudi();mosso=true;sposta(dx,dy)}giu=[e.clientX,e.clientY,giu[2]]});
  addEventListener('pointerup',()=>giu=null);
  isola.addEventListener('wheel',e=>{if(!e.ctrlKey||!base0)return;e.preventDefault();const b=isola.getBoundingClientRect();ingrandisci(Z*Math.exp(-e.deltaY*.01),e.clientX-b.left,e.clientY-b.top)},{passive:false});
}

/* ---------- schede ed elenco ---------- */
const scheda=$('#scheda');
const link=e=>APP+'/event/'+encodeURIComponent(e.id)+(LN==='it'?'':'?lang='+LN);
const luogo=e=>e.c&&e.p&&!e.p.toLowerCase().includes(e.c.toLowerCase())?e.p+', '+e.c:e.p||e.c||TX.isola;
function chiudi(){scelta=null;scheda.hidden=true}
function apri(l){
  scelta=l;const x=h('button',{'aria-label':TX.chiudi},'×');x.onclick=chiudi;
  scheda.replaceChildren(h('b',{},l.nome),x,...l.ev.slice(0,12).map(e=>h('a',{href:link(e)},h('span',{},e.t,h('small',{},quando(e)+(e.p&&e.p!==l.nome?' · '+e.p:''))))));
  scheda.hidden=false;scheda.scrollTop=0;
  scheda.style.left=(l.x+350<W?l.x+24:l.x-344)+'px';scheda.style.top=Math.max(16,Math.min(l.y-60,H-scheda.offsetHeight-90))+'px';
}
function filtrati(){
  const visti=new Set();
  return eventi.filter(e=>dentro(e)&&(!umore||e.m.includes(umore)))
    .sort((a,b)=>(a.g1<oggi)-(b.g1<oggi))                       // prima quelli che iniziano, poi quelli già in corso
    .filter(e=>!visti.has(e.t)&&visti.add(e.t));
}
function mostra(){
  const l=filtrati(), box=$('#lista');box.className=vista;
  box.replaceChildren(...l.slice(0,quanti).map(e=>h('a',{href:link(e)},h('time',{datetime:e.g1},quando(e)),h('strong',{},e.t),h('span',{},luogo(e)))));
  if(!l.length)box.append(h('p',{class:'vuoto'},caricati?TX.nessuno:TX.carico));
  $('#piu').hidden=l.length<=quanti;
  $$('[data-q]').forEach(b=>b.setAttribute('aria-pressed',!data&&b.dataset.q===finestra));
  $$('[data-v]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===vista));
  const n=l.length;$('#conto').textContent=!caricati?TX.momento:n+' '+(n===1?TX.uno:TX.piu)+' '+(data?breve(data):TX.fin[finestra]);
  const r=$('.trovati');r.hidden=!parola&&!data;
  r.firstElementChild.textContent=n+' '+(n===1?TX.uno:TX.piu)+(parola?TX.per.replace('{x}',()=>parola):'')+(data?', '+breve(data):'');
}
const aggiorna=()=>{accendi();mostra();if(fermo.matches&&W)disegna(0)};
$$('[data-q]').forEach(b=>b.onclick=()=>{finestra=b.dataset.q;data=$('#giorno').value='';etichetta();quanti=10;aggiorna()});
$$('[data-v]').forEach(b=>b.onclick=()=>{vista=b.dataset.v;try{localStorage.setItem('vista',vista)}catch{}mostra()});
const etichetta=()=>{$('#scegli span').textContent=data?breve(data):TX.giorno;$('#scegli').classList.toggle('scelta',!!data)};
const cerca=()=>{
  const nuova=$('#parola').value.trim();if(nuova&&!parola)finestra='tutto';if(!nuova&&parola)finestra='mese';
  parola=nuova;data=$('#giorno').value;etichetta();quanti=10;chiudi();aggiorna();
};
$('#parola').oninput=$('#giorno').onchange=cerca;$('#giorno').min=oggi;
$('#scegli').onclick=()=>{try{$('#giorno').showPicker()}catch{}};
$('.ricerca').onsubmit=e=>{e.preventDefault();document.activeElement.blur();cerca();$('#eventi').scrollIntoView()};
$('.trovati button').onclick=()=>{$('#parola').value=$('#giorno').value='';cerca()};
$('#umore').append(...Object.entries(UMORI).map(([k,v])=>h('option',{value:k},v)));
$('#umore').onchange=e=>{umore=e.target.value;quanti=10;aggiorna()};
$('#piu').onclick=()=>{quanti+=10;mostra()};
$('#data').textContent=new Date().toLocaleDateString(LC,{weekday:'long',day:'numeric',month:'long',timeZone:'Europe/Rome'});

/* ---------- mare: linee di profondità attorno alla costa (WebGL) ---------- */
const mare=$('#mare');let gl,U;
// i numeri a caso arrivano da una tabella: calcolati nello shader, su certi telefoni cambiano da un riquadro all'altro e spezzano le linee
const VS='#version 300 es\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
const FS=`#version 300 es
precision highp float;precision highp int;precision highp sampler2D;out vec4 o;uniform vec2 res,c,m;uniform float t,s,dpr;uniform sampler2D sd,caso;
float h2(ivec2 i){return texelFetch(caso,i&255,0).r;}
float n(vec2 p){vec2 b=floor(p),f=p-b;ivec2 i=ivec2(b);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+ivec2(1,0)),f.x),mix(h2(i+ivec2(0,1)),h2(i+ivec2(1,1)),f.x),f.y);}
void main(){
  vec2 q=vec2(gl_FragCoord.x,res.y-gl_FragCoord.y)/dpr;vec2 u=(q-c)/s;
  float d=texture(sd,u/vec2(8.,5.)+.5).r;d+=max(0.,length(max(abs(u)-vec2(3.95,2.45),0.)));
  vec2 w=vec2(n(u*1.1+t*.03),n(u*1.1+7.-t*.025))-.5;
  float g=n(u*.55+w+t*.02),k=n(u*.7-w*1.4+3.-t*.015);
  vec3 col=mix(vec3(.26,.60,.45),vec3(.56,.77,.62),smoothstep(.15,.75,g));
  col=mix(col,vec3(.87,.94,.88),smoothstep(.45,.95,k+.18*length(u)-.12));
  col=mix(col,vec3(.17,.50,.38),.55*exp(-3.5*d));
  float mm=length(q-m)/s;
  float e=d+.34*smoothstep(0.,.9,d)*(n(u*1.5+w*2.+t*.04)-.5)+.05*(n(u*7.+t*.05)-.5)+.016*(n(u*26.)-.5)-.10*exp(-mm*mm*14.);
  float lv=sqrt(max(e,0.)+.02)*6.2-t*.035, a=abs(fract(lv)-.5), fw=fwidth(sqrt(max(e,0.)+.02)*6.2);
  float sp=mix(.7,1.7,n(u*3.+5.));
  float line=(1.-smoothstep(sp*.55,sp*.55+1.,(.5-a)/max(fw,1e-4)/dpr*1.))*step(.05,d);
  col=mix(col,vec3(.05,.165,.12),line*.88);
  o=vec4(col,1.);
}`;
function preparaMare(){
  gl=mare.getContext('webgl2',{antialias:false,alpha:false});if(!gl)return;
  const info=gl.getExtension('WEBGL_debug_renderer_info');
  if(info&&/swiftshader|llvmpipe|software|basic render/i.test(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)))lento=true;
  const sh=(tp,src)=>{const s=gl.createShader(tp);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s};
  try{
    const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,VS));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(p);gl.useProgram(p);
    U=Object.fromEntries(['res','c','m','t','s','dpr','sd','caso'].map(n=>[n,gl.getUniformLocation(p,n)]));
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
    const a=gl.getAttribLocation(p,'p');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
    const w=256,hh=160,D=new Float32Array(w*hh),seg=[];      // distanza dalla costa su una griglia 8×5
    for(const r of costa)for(let i=0;i<r.length;i++){const [A,B]=[r[i],r[(i+1)%r.length]],x=X(A[0]),y=Y(A[1]),dx=X(B[0])-x,dy=Y(B[1])-y;seg.push([x,y,dx,dy,dx*dx+dy*dy||1e-9])}
    for(let j=0;j<hh;j++)for(let i=0;i<w;i++){const x=((i+.5)/w-.5)*8,y=((j+.5)/hh-.5)*5;let m=99;for(const s of seg){const u=x-s[0],v=y-s[1],k=Math.max(0,Math.min(1,(u*s[2]+v*s[3])/s[4])),a=u-k*s[2],b=v-k*s[3],q=a*a+b*b;if(q<m)m=q}D[j*w+i]=Math.sqrt(m)}
    gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());gl.texImage2D(gl.TEXTURE_2D,0,gl.R16F,w,hh,0,gl.RED,gl.FLOAT,D);
    for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR);
    for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);
    let seme=20261229;const R=new Uint8Array(65536).map(()=>{seme=(Math.imul(seme,1664525)+1013904223)>>>0;return seme>>>24});
    gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,256,256,0,gl.RED,gl.UNSIGNED_BYTE,R);
    for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.NEAREST);
    gl.uniform1i(U.sd,0);gl.uniform1i(U.caso,1);
  }catch(e){console.warn('mare',e);gl=null;mare.hidden=true}
}
const mouse={x:-999,y:-999,tx:-999,ty:-999};
testa.addEventListener('pointermove',e=>{const b=testa.getBoundingClientRect();mouse.tx=e.clientX-b.left;mouse.ty=e.clientY-b.top;if(mouse.x<-900){mouse.x=mouse.tx;mouse.y=mouse.ty}});
function onde(t){
  if(!gl)return;const d=Math.min(DPR,1.5),w=Math.round(W*d),k=Math.round(H*d);
  if(mare.width!==w||mare.height!==k){mare.width=w;mare.height=k;gl.viewport(0,0,w,k)}
  mouse.x+=(mouse.tx-mouse.x)*.08;mouse.y+=(mouse.ty-mouse.y)*.08;
  gl.uniform2f(U.res,w,k);gl.uniform2f(U.c,CX,CY);gl.uniform2f(U.m,mouse.x,mouse.y);gl.uniform1f(U.t,t);gl.uniform1f(U.s,S);gl.uniform1f(U.dpr,d);
  gl.drawArrays(gl.TRIANGLES,0,3);
}
let visibile=true,corre=false;
let ultimo=0,pesanti=0;
function giro(ms){
  corre=false;const t=ms/1000,passo=ms-ultimo;ultimo=ms;
  if(passo>120&&passo<2000){if(++pesanti>12)lento=true}else pesanti=0;     // dodici scatti di fila: il telefono non ce la fa
  onde(fermo.matches?8:t+8);disegna(t);if(visibile&&!fermo.matches)avanti()}
function avanti(){if(!corre){corre=true;requestAnimationFrame(giro)}}
poco.addEventListener('change',avanti);

/* ---------- menu: sezione corrente ---------- */
const voci=$$('nav div:first-child a');
const occhio=new IntersectionObserver(l=>l.forEach(x=>{if(x.isIntersecting)voci.forEach(v=>v.hash==='#'+x.target.id?v.setAttribute('aria-current','true'):v.removeAttribute('aria-current'))}),{rootMargin:'-45% 0px -50% 0px'});
$$('[data-sez]').forEach(s=>occhio.observe(s));
const guarda=new IntersectionObserver(([x])=>{visibile=x.isIntersecting;if(visibile)avanti()});guarda.observe(testa);

/* ---------- lingua ---------- */
{
  const m=$('.lingua');
  $$('a[data-l]').forEach(a=>a.addEventListener('click',()=>{try{localStorage.setItem('lingua',a.dataset.l)}catch{}}));
  document.addEventListener('click',e=>{if(!m.contains(e.target))m.open=false});
  addEventListener('keydown',e=>{if(e.key==='Escape'&&m.open){m.open=false;$('summary',m).focus()}});
}

/* ---------- telefono: il menu si toglie quando si scende e torna quando si risale ---------- */
{
  const nav=$('nav');let prima=scrollY;
  addEventListener('scroll',()=>{const y=scrollY,d=y-prima;if(Math.abs(d)<8)return;prima=y;nav.classList.toggle('via',d>0&&y>testa.clientHeight*.5)},{passive:true});
  const piu=$('.piu');new IntersectionObserver(v=>piu.classList.toggle('giu',!v[0].isIntersecting)).observe(testa);   // oltre la mappa il "+" resta a portata di dito, come nella web app
  nav.addEventListener('focusin',()=>nav.classList.remove('via'));
}

/* ---------- la tavola di Sa Mesa ---------- */
{
  let s='<circle cx="412" cy="424" r="330" fill="#4c1122"/><circle cx="400" cy="400" r="330" fill="#c98f5e"/>';
  for(let i=-5;i<6;i++){const y=400+i*58,w=Math.sqrt(330*330-(i*58)**2);s+=`<path d="M${400-w} ${y}H${400+w}" stroke="#a9713f" stroke-width="2.5"/>`}
  s+='<circle cx="406" cy="408" r="118" fill="#8f5c33"/><circle cx="400" cy="400" r="118" fill="#f0d49a"/>';
  [[-50,-40,26],[30,-62,18],[52,10,28],[-12,18,20],[-62,38,16],[14,66,22],[-8,-24,10],[70,-34,10]].forEach(([x,y,r])=>s+=`<circle cx="${400+x}" cy="${400+y}" r="${r}" fill="#e2b86c"/><circle cx="${397+x}" cy="${397+y}" r="${r*.72}" fill="#f7e3b4"/>`);
  const cibo=['<circle r="17" cx="-6" cy="3" fill="#8c2f2a"/><circle r="10" cx="13" cy="-9" fill="#5c8a4a"/>','<path d="M-22 6q22-30 44 0q-22 16-44 0z" fill="#f2c14e"/><circle r="5" cx="2" cy="1" fill="#8c2f2a"/>','<circle r="9" cx="-11" cy="-7" fill="#e7a63a"/><circle r="9" cx="10" cy="-8" fill="#e7a63a"/><circle r="9" cy="11" fill="#e7a63a"/>','<circle r="22" fill="#5c8a4a"/><circle r="7" cx="-7" cy="-5" fill="#d8412f"/><circle r="7" cx="9" cy="6" fill="#d8412f"/>'];
  for(let i=0;i<8;i++){const vino=i%3?'#7d1530':'#f1d77a';
    s+=`<g transform="rotate(${i*45+12} 400 400) translate(400 158)"><circle cx="4" cy="7" r="54" fill="#8f5c33"/><circle r="54" fill="#fffaf0"/><circle r="38" fill="#eee2cf"/>${cibo[i%4]}<path d="M-72-30v64M72-30v64" stroke="#fdf3df" stroke-width="6" stroke-linecap="round"/><circle cx="75" cy="87" r="21" fill="#8f5c33"/><circle cx="72" cy="82" r="21" fill="#fffaf0"/><circle cx="72" cy="82" r="15" fill="${vino}"/><path d="M63 76a11 11 0 0 1 9-6" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round"/></g>`}
  $('#tavola').innerHTML=s;
}

/* ---------- avvio: prima i dati salvati col sito, poi quelli aggiornati di Lumi ---------- */
const COMUNI=[];
function daLumi(l){
  return l.filter(e=>e.status==='approved').map(e=>{
    const ok=!/da verificare/.test(e.address_complete||'')&&!(Math.abs(e.latitude-40.558)<1e-6&&Math.abs(e.longitude-8.318)<1e-6&&!/lghero/.test(e.address_complete||''));
    let c=null;if(ok){let m=.004;for(const k of COMUNI){const d=(k.la-e.latitude)**2+((k.lo-e.longitude)*K)**2;if(d<m){m=d;c=k.c}}}
    return {id:String(e.id),t:String(e['title_'+LN]||e.title_it||'').trim(),s:e.start_datetime,e:e.end_datetime,p:(e.location_name||'').trim(),c,la:ok?e.latitude:null,lo:ok?e.longitude:null,m:(e.mood_ids||[]).map(m=>m.slice(5)),i:e.image_url};
  });
}
const json=(u,o)=>fetch(u,o).then(r=>{if(!r.ok)throw Error(r.status);return r.json()});
// l'isola si disegna subito, senza aspettare gli eventi: le luci si accendono quando arrivano
const attesa=ms=>new Promise(r=>setTimeout(r,ms));
Promise.race([document.fonts.load('900 200px "Big Shoulders"','LUMI').catch(()=>{}),attesa(2000)]).then(()=>{
  misura();aggiorna();$('h1').classList.add('pronto');avanti();
  setTimeout(()=>{preparaMare();avanti()},30);
  document.fonts.ready.then(()=>{misura();avanti()});
  addEventListener('cambia-font',()=>{misura();avanti()});
  new ResizeObserver(()=>{misura();chiudi();avanti()}).observe(testa);
});
const arrivano=l=>{eventi=l;caricati=true;$('#paesi').replaceChildren(...[...new Set(l.map(e=>e.c).filter(c=>c&&c.length<30))].sort().map(c=>h('option',{value:c})));aggiorna()};
const salvati=()=>json(BASE+'data/eventi.json');
salvati().catch(()=>attesa(1500).then(salvati)).then(l=>{COMUNI.push(...l.filter(e=>e.c&&e.la));arrivano(prepara(l))}).catch(e=>console.warn('eventi salvati',e))
  .then(()=>json(API,{signal:AbortSignal.timeout?.(90000)})).then(n=>{const nuovi=Array.isArray(n)?prepara(daLumi(n)):[];if(nuovi.length)arrivano(nuovi)}).catch(()=>{})
  .then(()=>{if(!caricati){$('#conto').textContent='';$('#lista').replaceChildren(h('p',{class:'vuoto'},TX.errore))}});
}
