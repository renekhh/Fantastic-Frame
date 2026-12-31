// Karte im Comic-Stil aus Vektorkacheln (OpenMapTiles-Schema) auf ein Canvas zeichnen.
{
const ORT=window.FFV_KARTE||'karte/';                 // Ordner der mitgelieferten Kacheln
const PLATE=226.4, Z=14, NT=2**Z;                    // Bildfläche in mm wie beim City Frame
// Farbwelten; 'neon' sind die Bambu-Filamente der Miami-Karte
const PALETTEN={sand:{ink:'#1c2024',land:'#2a2e31',gleis:'#8f8577',meer:'#0f7d8b',tief:'#0c6d7c',flach:'#24a0a6',flach2:'#38bdbb',sand:'#f9d48a',park:'#69a834',block:['#c9b49f','#bda792','#d3c0ab'],pink:'#f57f95',strasse:'#fbe2be',creme:'#fdeacb',sonne:'#fb8590',sonne2:'#fdaa9f'},
 neon:{ink:'#482960',land:'#52336b',gleis:'#9b9ea0',meer:'#00b1b7',tief:'#00a7ae',flach:'#2cbfc5',flach2:'#a3d8e1',sand:'#e8dbb7',park:'#3f8e43',block:['#9b9ea0','#93969a','#a5a8aa'],pink:'#f5547c',strasse:'#ffffff',creme:'#ffffff',sonne:'#f99963',sonne2:'#f99963',himmel:['#5e43b7','#f5547c']},
 // helle Karte: 'ink' ist hier der weiße Grund, Schrift und Straßen sind dunkel
 klassik:{ink:'#f6f4ef',land:'#e4e0d8',gleis:'#a7a59f',meer:'#8fc3d9',tief:'#7db6cf',flach:'#a9d3e3',flach2:'#c5e3ec',sand:'#f0dfb6',park:'#b4d096',block:['#ffffff','#f7f5f1','#fbfaf7'],pink:'#f5708a',strasse:'#7f858c',creme:'#2b3036',sonne:'#f58f86',sonne2:'#f9b3a4',nadel:'#e8506e'},
 // Nacht: nur Schwarz und Grau, für alle Motive; die eigene Straße ist der hellste Ton
 nacht:{ink:'#0c0c0c',land:'#1d1d1d',gleis:'#6e6e6e',meer:'#070707',tief:'#030303',flach:'#121212',flach2:'#262626',sand:'#5c5c5c',park:'#323232',block:['#565656','#5f5f5f','#4d4d4d'],pink:'#f0f0f0',strasse:'#9c9c9c',creme:'#e4e4e4',sonne:'#8a8a8a',sonne2:'#c8c8c8',himmel:['#565656','#a2a2a2'],nadel:'#ffffff',gischt:'#8c8c8c',schatten:'0,0,0'}};
let F=PALETTEN.klassik; const palette=o=>{ F=PALETTEN[o.palette]||PALETTEN.neon; };
const tx=lo=>(lo+180)/360*NT, ty=la=>(1-Math.asinh(Math.tan(la*Math.PI/180))/Math.PI)/2*NT;
const mPerTile=la=>40075016.7*Math.cos(la*Math.PI/180)/NT;

// ---------- Kachel lesen (Protobuf) ----------
const dec=new TextDecoder();
function lese(b,i,e,cb){ while(i<e){ let k,w; [k,i]=vi(b,i); w=k&7; k=Math.floor(k/8);
  if(w===0){ let v; [v,i]=vi(b,i); cb(k,v); } else if(w===2){ let n; [n,i]=vi(b,i); cb(k,i,i+n); i+=n; } else if(w===5){ cb(k,i,i+4); i+=4; } else if(w===1){ cb(k,i,i+8); i+=8; } else throw Error('Kachel unlesbar'); } }
function vi(b,i){ let r=0,m=1,c; do{ c=b[i++]; r+=(c&127)*m; m*=128; }while(c>127); return [r,i]; }
const WILL=new Set(['building','landcover','landuse','park','transportation','transportation_name','water']);
function kachel(b,X,Y){ const out={};
  lese(b,0,b.length,(k,i,e)=>{ if(k!==3) return; let name='',ext=4096; const keys=[],vals=[],fs=[];
    lese(b,i,e,(k,a,z)=>{ if(k===1) name=dec.decode(b.subarray(a,z)); else if(k===2) fs.push([a,z]); else if(k===3) keys.push(dec.decode(b.subarray(a,z)));
      else if(k===4){ let v; lese(b,a,z,(k,a,z)=>{ v = k===1?dec.decode(b.subarray(a,z)):z!==undefined?0:k===6?(a%2?-(a+1)/2:a/2):a; }); vals.push(v); } else if(k===5) ext=a; });
    if(!WILL.has(name)) return;
    out[name]=fs.map(([a,z])=>{ const p={}; let t=0,g=[]; 
      lese(b,a,z,(k,a,z)=>{ if(k===2){ let q=[],v; while(a<z){ [v,a]=vi(b,a); q.push(v); } for(let j=0;j<q.length;j+=2) p[keys[q[j]]]=vals[q[j+1]]; } else if(k===3) t=a;
        else if(k===4){ let x=0,y=0,l=null; while(a<z){ let c; [c,a]=vi(b,a); const id=c&7; let n=c>>3; if(id===7){ continue; }
          while(n--){ let u,v; [u,a]=vi(b,a); [v,a]=vi(b,a); x+=u&1?-(u+1)/2:u/2; y+=v&1?-(v+1)/2:v/2; if(id===1){ l=[]; g.push(l); } l.push([X+x/ext,Y+y/ext]); } } } });
      return {p,t,g}; }); });
  return out; }

// ---------- Kacheln holen: erst die mitgelieferten, sonst live von OpenFreeMap ----------
let paket=null, vorlage=null; const cache=new Map();
const index=()=>paket||=fetch(ORT+'index.json').then(r=>r.ok?r.json():Promise.reject()).catch(()=>({tiles:[],strassen:[]}));
async function holeKachel(x,y){ const k=x+'_'+y; if(cache.has(k)) return cache.get(k);
  const p=(async()=>{ const idx=await index(); let b;
    if(idx.tiles.includes(k)){ const s=atob((await (await fetch(`${ORT}14_${k}.json`)).json()).d); b=new Uint8Array(s.length); for(let i=0;i<s.length;i++) b[i]=s.charCodeAt(i); }
    else { vorlage||=fetch('https://tiles.openfreemap.org/planet').then(r=>r.json()).then(j=>j.tiles[0]); vorlage.catch(()=>vorlage=null);
      const r=await fetch((await vorlage).replace('{z}',Z).replace('{x}',x).replace('{y}',y)); if(r.status===404||r.status===204) return {}; if(!r.ok) throw Error('Karte '+r.status); b=new Uint8Array(await r.arrayBuffer()); }
    return kachel(b,x,y); })();
  cache.set(k,p); p.catch(()=>cache.delete(k)); return p; }

// ---------- Hilfen ----------
const canvas=(w,h=w)=>{ const c=document.createElement('canvas'); c.width=w; c.height=h; return c; };
function abstand(m,n){      // euklidischer Abstand zum nächsten Pixel mit m=0 (Felzenszwalb)
  const INF=1e12,g=new Float64Array(n*n),f=new Float64Array(n),d=new Float64Array(n),v=new Int32Array(n),z=new Float64Array(n+1);
  for(let i=0;i<n*n;i++) g[i]=m[i]?INF:0;
  const eins=(o,s)=>{ for(let q=0;q<n;q++) f[q]=g[o+q*s]; let k=0; v[0]=0; z[0]=-INF; z[1]=INF;
    for(let q=1;q<n;q++){ let s; do{ const r=v[k]; s=(f[q]+q*q-f[r]-r*r)/(2*(q-r)); }while(s<=z[k]&&--k>-1); k++; v[k]=q; z[k]=s; z[k+1]=INF; }
    k=0; for(let q=0;q<n;q++){ while(z[k+1]<q) k++; d[q]=(q-v[k])**2+f[v[k]]; } for(let q=0;q<n;q++) g[o+q*s]=d[q]; };
  for(let x=0;x<n;x++) eins(x,n); for(let y=0;y<n;y++) eins(y*n,1);
  for(let i=0;i<n*n;i++) g[i]=Math.sqrt(g[i]); return g; }
const norm=s=>s.toLowerCase().replace(/ß/g,'ss').replace(/ı/g,'i').replace(/ł/g,'l').replace(/đ/g,'d').replace(/ø/g,'oe').replace(/æ/g,'ae').replace(/ä/g,'ae').replace(/ö/g,'oe').replace(/ü/g,'ue').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/str(asse|\.)?(?=\s|$)/g,'str').replace(/[^\p{L}\p{N}]+/gu,'');
const BR={motorway:1.6,trunk:1.6,primary:1.6,secondary:1.4,tertiary:1.2,minor:.92,busway:.9}, RANG=['minor','busway','tertiary','secondary','primary','trunk','motorway'];
const vorn=(p,pts,o)=>pts.forEach((q,i)=>i?p.lineTo(...o(q)):p.moveTo(...o(q)));

// Zeichenfläche für Motive in mm mit y nach oben
function stift(c,x,y,s,dunkel,hell){ const o=([a,b])=>[x+a*s,y-b*s]; return {
  fl(q){ c.fillStyle=dunkel; c.beginPath(); vorn(c,q,o); c.closePath(); c.fill(); }, li(q,w){ c.strokeStyle=dunkel; c.lineWidth=w*s; c.lineJoin='round'; c.lineCap='butt'; c.beginPath(); vorn(c,q,o); c.stroke(); },
  hell(q){ c.fillStyle=hell; c.beginPath(); vorn(c,q,o); c.closePath(); c.fill(); }, hellk(a,b,r){ c.fillStyle=hell; c.beginPath(); c.arc(...o([a,b]),r*s,0,7); c.fill(); } }; }

function emblem(c,mm,S,z1,z2,motiv,nurSchrift){
  const cx=-63.5,cy=79, X=v=>S/2+v*mm, Y=v=>S/2-v*mm, W=61, li=-94;         // Mittelpunkt der Sonne, linke Kante
  const zeile=(t,cap)=>{ if(!t) return null; const px=cap*mm/.6885; c.font=`${px}px "Squada One"`; const w=c.measureText(t).width/mm; const f=Math.min(1.12,W/w); return {t,px,w:w*f,f}; };
  const a=zeile(z1,15.5), b=zeile(z2,15.5); let h=15.5; 
  // sehr lange Namen: nicht nur schmaler, sondern auch niedriger
  const klein=l=>{ if(l&&l.f<.62){ const k=Math.max(.62,l.f/.62); l.px*=k; l.f/=k; l.cap=15.5*k; } else if(l) l.cap=15.5; return l; }; klein(a); klein(b);
  const y1=cy-(a&&b?10.5:17)+(a?15.5-a.cap:0), y2=y1-1.2-(b?b.cap:0)-1.1;
  if(!nurSchrift){ c.save(); c.fillStyle=F.ink; c.beginPath(); c.arc(X(cx),Y(cy),31.2*mm,0,7); c.fill();
  c.beginPath(); c.arc(X(cx),Y(cy),30*mm,0,7); c.clip(); c.fillStyle=F.sonne; c.fillRect(X(cx-31),Y(cy+31),62*mm,62*mm);
  if(F.himmel) [[14,40],[5,14]].forEach(([u,o],i)=>{ c.fillStyle=F.himmel[i]; c.fillRect(X(cx-31),Y(cy+o),62*mm,(o-u)*mm); });
  else { c.fillStyle=F.sonne2; [[17,-3,14],[21,4,20],[13.2,8,27],[9,-22,-6],[5.2,-28,-12],[2,18,29],[24,-14,-4]].forEach(([y,p,q])=>{ c.beginPath(); vorn(c,[[p,y],[p+(q-p)*.3,y+.8],[q,y+.4],[q-3,y-.6],[p+4,y-.7]],([u,v])=>[X(cx+u),Y(cy+v)]); c.fill(); }); }
  const basis=y1+(a?a.cap:0)-1; MOTIVE[motiv].z(stift(c,X(cx),Y(basis),.92*mm,F.ink,F.sonne2)); c.fillStyle=F.ink; c.fillRect(X(cx-31),Y(basis+.3),62*mm,60*mm); c.restore(); }
  const setz=(l,x,y,rand)=>{ if(!l) return; c.save(); c.translate(X(x),Y(y)); c.scale(l.f,1); c.font=`${l.px}px "Squada One"`; c.lineJoin='miter'; c.miterLimit=2.2;
    if(rand){ c.strokeStyle=c.fillStyle=F.ink; c.lineWidth=3.5*mm; c.strokeText(l.t,0,0); } else { c.fillStyle=c.strokeStyle=F.creme; c.lineWidth=.35*mm; c.strokeText(l.t,0,0); c.fillText(l.t,0,0); } c.restore(); };
  const xa=a?Math.max(li,Math.min(cx-a.w/2-4,li+8)):0, xb=b?Math.min(li+9+Math.max(0,(W-b.w)/2),li+W+6-b.w):0;
  if(!nurSchrift){ c.fillStyle=F.ink; if(a&&b) { const l=Math.max(xa,xb)-1, r=Math.min(xa+a.w,xb+b.w)+1; if(r>l) c.fillRect(X(l),Y(y1),(r-l)*mm,(y1-y2-b.cap)*mm); }
  setz(a,xa,y1,1); setz(b,xb,y2,1); } setz(a,xa,y1); setz(b,xb,y2); }

function ecke(c,mm,S,motiv,len,km){
  const X=v=>S/2+v*mm, Y=v=>S/2-v*mm, R=PLATE/2, e=canvas(S), g=e.getContext('2d');
  g.fillStyle=F.ink; g.beginPath(); vorn(g,[[R+1,-R-1],[R-92,-R-1],[R-84,-R+4],[R-76,-R+8],[R-70,-R+19],[R-63,-R+24],[R-60,-R+30.6],[R+1,-R+30.6]],([a,b])=>[X(a),Y(b)]); g.fill();
  const hell=F.creme; MOTIVE[motiv].z(stift(g,X(R-29),Y(-R+30),.92*mm,F.ink,hell));
  const f=canvas(S), h=f.getContext('2d'); h.drawImage(e,0,0); h.globalCompositeOperation='source-in'; h.fillStyle=hell; h.fillRect(0,0,S,S);
  for(let i=0;i<20;i++) c.drawImage(f,Math.cos(i*Math.PI/10)*.75*mm,Math.sin(i*Math.PI/10)*.75*mm); c.drawImage(e,0,0);
  const x1=R-10, x0=x1-len, y=-R+7; c.fillStyle=F.creme;
  const bal=(a,b,w,h)=>c.fillRect(X(a),Y(b+h),w*mm,h*mm); bal(x0,y,len,.8); [x0,(x0+x1)/2-.4,x1-.8].forEach(v=>bal(v,y,.8,2.8));
  c.font=`600 ${4.3*mm}px "Inter Tight",sans-serif`; c.textAlign='center'; const de=v=>String(v).replace('.',','); [['0',x0+.4],[de(km/2),(x0+x1)/2],[de(km)+' km',x1-1.4]].forEach(([t,v])=>c.fillText(t,X(v),Y(y+4.3)));
  const nx=R-14; c.font=`800 ${4.4*mm}px "Inter Tight",sans-serif`; c.fillText('N',X(nx),Y(-R+24.4)); c.beginPath(); vorn(c,[[nx,-R+23.6],[nx+2.9,-R+17],[nx,-R+18.6],[nx-2.9,-R+17]],([a,b])=>[X(a),Y(b)]); c.fill(); c.textAlign='left'; }


function schiff(c,mm,x,y,w,gross){ c.save(); c.translate(x,y); c.rotate(w); c.scale(mm*gross,mm*gross);
  const po=(q,f)=>{ c.fillStyle=f; c.beginPath(); q.forEach((a,i)=>i?c.lineTo(...a):c.moveTo(...a)); c.closePath(); c.fill(); };
  po([[-11,-1.2],[-24,-3.6],[-15,-.4]],F.gischt||'#d6efe8'); po([[-11,1.2],[-24,3.6],[-15,.4]],F.gischt||'#d6efe8'); po([[-11,-.4],[-21,0],[-11,.4]],F.gischt||'#d6efe8');
  po([[-11.6,-3],[7,-3],[12.6,0],[7,3],[-11.6,3]],F.ink); po([[-10.9,-2.35],[6.7,-2.35],[11.2,0],[6.7,2.35],[-10.9,2.35]],F.creme);
  [0,1,2,3].forEach(i=>[-1.9,.15].forEach((v,j)=>po([[-6+i*3.1,v],[-3.3+i*3.1,v],[-3.3+i*3.1,v+1.75],[-6+i*3.1,v+1.75]],[F.pink,F.meer,F.ink,F.park][(i+j*3)%4]))); po([[-10,-1.8],[-7,-1.8],[-7,1.8],[-10,1.8]],'#fff'); po([[-9,-1],[-8.2,-1],[-8.2,1],[-9,1]],F.ink); c.restore(); }

// ---------- Karte zeichnen ----------
// Relief für die 3D-Ansicht: ist H gesetzt, fallen gemalte Schatten weg und jede Ebene schreibt ihre Höhe (mm, höchstens HMAX) als Grauwert
let H=null; const HMAX=48, BUENDIG=2.4;   // Rahmenkante 4 mm; Straßen, Emblem und Ecke liegen bündig auf 2,4 darunter, die Häuser wachsen darüber hinaus
const HAUSSTUFEN=[...Array.from({length:12},(_,i)=>3.6+.8*i),...Array.from({length:17},(_,i)=>14+2*i)], rund=h=>HAUSSTUFEN.reduce((a,b)=>Math.abs(b-h)<Math.abs(a-h)?b:a);   // gleiche Stufen in render/rahmen.py
function hoch(e,h){ const S=e.width, q=canvas(S), g=q.getContext('2d'), v=Math.round(h/HMAX*255); g.drawImage(e,0,0); g.globalCompositeOperation='source-in'; g.fillStyle=`rgb(${v},${v},${v})`; g.fillRect(0,0,S,S); H.drawImage(q,0,0); }
function auflegen(c,malen,tiefe,mm,h,oben){ const S=c.canvas.width,e=canvas(S); malen(e.getContext('2d'));
  if(H){ c.drawImage(e,0,0); let q=e; if(oben){ q=canvas(S); oben(q.getContext('2d')); } return hoch(q,h); }
  if(!tiefe){ c.drawImage(e,0,0); return; }
  c.save(); c.shadowColor=`rgba(${F.schatten||'8,14,18'},.55)`; c.shadowOffsetX=tiefe*.7*mm; c.shadowOffsetY=tiefe*mm; c.shadowBlur=tiefe*.8*mm; c.drawImage(e,0,0); c.restore(); }
async function grund(S,o){   // o: lat, lon, meter, strasse
  const mm=S/PLATE, k=PLATE/o.meter;
  const mt=mPerTile(o.lat), T=mt*k*mm, X0=tx(o.lon), Y0=ty(o.lat), h=o.meter/2/mt;
  const xy=[]; for(let x=Math.floor(X0-h);x<=X0+h;x++) for(let y=Math.floor(Y0-h);y<=Y0+h;y++) xy.push([x,y]);
  const [K]=await Promise.all([Promise.all(xy.map(q=>holeKachel(...q))),document.fonts.load('40px "Squada One"','abc'),document.fonts.load('600 20px "Inter Tight"','N0')]);
  const pr=([x,y])=>[S/2+(x-X0)*T,S/2+(y-Y0)*T], alle=n=>K.flatMap(t=>t[n]||[]);
  const pfad=(c,g,zu)=>{ for(const l of g){ l.forEach((q,i)=>{ const [a,b]=pr(q); i?c.lineTo(a,b):c.moveTo(a,b); }); if(zu) c.closePath(); } };
  const fuell=(c,fs,farbe,w)=>{ c.fillStyle=c.strokeStyle=farbe; c.lineWidth=w||.12*mm; c.lineJoin='miter'; c.miterLimit=3; for(const f of fs){ c.beginPath(); pfad(c,f.g,1); c.fill(); c.stroke(); } };
  palette(o); const c=canvas(S).getContext('2d');   // ab hier ohne await, die Farbwelt gilt also bis zum Ende
  const ebene=(malen,tiefe,h,oben)=>auflegen(c,malen,tiefe,mm,h,oben);
  const relief=o.relief?canvas(S):null; H=relief&&relief.getContext('2d'); if(H){ H.fillStyle='#000'; H.fillRect(0,0,S,S); }
  // Wasser mit Wellenbändern entlang des Ufers
  const n=720, wc=canvas(n).getContext('2d',{willReadFrequently:true}); wc.scale(n/S,n/S); wc.fillStyle='#000'; wc.fillRect(0,0,S,S);
  const wasser=alle('water').filter(f=>f.p.brunnel!=='tunnel'); fuell(wc,wasser,'#fff'); const bild=wc.getImageData(0,0,n,n), m=new Uint8Array(n*n); let nass=0; for(let i=0;i<n*n;i++) nass+=m[i]=bild.data[i*4]>127?1:0;
  const D=abstand(m,n), je=PLATE/n, rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)), A=rgb(F.flach2),B=rgb(F.flach),C=rgb(F.meer),E=rgb(F.tief);
  const see=canvas(n), sc=see.getContext('2d'), im=sc.createImageData(n,n), mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t), st=(d,g)=>Math.max(0,Math.min(1,(d-g)/je+.5));
  for(let i=0;i<n*n;i++){ const x=i%n*je,y=Math.floor(i/n)*je,d=D[i]*je, w=Math.sin(x*.19+y*.07)*.7+Math.sin(y*.23-x*.05)*.6; let q=mix(A,B,st(d,1.9+w*.5)); q=mix(q,C,st(d,4.6+w)); q=mix(q,E,st(d,17+w*2.4)); im.data.set([...q,255],i*4); }
  sc.putImageData(im,0,0);
  c.fillStyle=F.ink; c.fillRect(0,0,S,S);
  const land=canvas(S), lc=land.getContext('2d'); lc.fillStyle=F.ink; lc.fillRect(0,0,S,S);
  const lcov=alle('landcover'), lu=alle('landuse');
  fuell(lc,lu.filter(f=>['residential','commercial','retail','industrial','school','hospital','university','college','railway','garages','quarry','military'].includes(f.p.class)),F.land);
  fuell(lc,[...lcov.filter(f=>['grass','wood','farmland','wetland'].includes(f.p.class)),...lu.filter(f=>['cemetery','pitch','stadium','track'].includes(f.p.class))],F.park);
  fuell(lc,lcov.filter(f=>f.p.class==='sand'),F.sand);
  // Wasser aus dem Land ausschneiden; das Land wirft seinen Schatten aufs Wasser
  c.imageSmoothingEnabled=true; c.drawImage(see,0,0,S,S);
  lc.globalCompositeOperation='destination-out'; fuell(lc,wasser,'#000'); 
  if(H){ c.drawImage(land,0,0); hoch(land,1.6); }
  else { c.save(); c.shadowColor=`rgba(${F.schatten||'6,20,26'},.6)`; c.shadowOffsetX=.5*mm; c.shadowOffsetY=.8*mm; c.shadowBlur=.6*mm; c.drawImage(land,0,0); c.restore(); }
  const wege=alle('transportation').filter(f=>f.t===2&&f.p.brunnel!=='tunnel');
  // Bahn: helle Schwellenlinie auf dunklem Bett
  const bahn=wege.filter(f=>f.p.class==='rail'&&!f.p.service);
  ebene(e=>{ e.lineCap='butt'; for(const [w,f,d] of [[2.1,F.ink],[.42,F.gleis,[1.5,.8]]]){ e.lineWidth=w*mm; e.strokeStyle=f; e.setLineDash((d||[]).map(v=>v*mm)); e.beginPath(); bahn.forEach(q=>pfad(e,q.g)); e.stroke(); } },.25,2);
  // Häuser: zu Blöcken verschmolzen; an der eigenen Straße pink
  const eigen=[]; if(o.strasse){ const s=norm(o.strasse); for(const f of alle('transportation_name')) if(f.t===2&&['name','name:latin','name_en','name_de'].some(k=>f.p[k]&&norm(f.p[k])===s)) f.g.forEach(l=>{ for(let i=1;i<l.length;i++) eigen.push([l[i-1],l[i]]); }); }
  const nah=q=>{ let b=1e9; for(const [u,v] of eigen){ const dx=v[0]-u[0],dy=v[1]-u[1],t=Math.max(0,Math.min(1,((q[0]-u[0])*dx+(q[1]-u[1])*dy)/(dx*dx+dy*dy||1))); b=Math.min(b,Math.hypot(q[0]-u[0]-t*dx,q[1]-u[1]-t*dy)); } return b*mt; };
  const flaeche=r=>{ let a=0; for(let i=0,j=r.length-1;i<r.length;j=i++) a+=(r[j][0]*r[i][1]-r[i][0]*r[j][1]); return a/2; };
  const topf=[[],[],[],[]];
  for(const f of alle('building')){ let cur=null; const hm=f.p.render_height??5; for(const r of f.g){ if(r.length<3) continue; if(flaeche(r)>0||!cur){ cur={g:[r],h:hm};
      let x=0,y=0; r.forEach(q=>{x+=q[0];y+=q[1];}); x/=r.length; y/=r.length; const [a,b]=pr([x,y]); if(a<-60||b<-60||a>S+60||b>S+60){ cur={g:[],h:hm}; continue; } cur.x=(a-S/2)/mm; cur.y=(S/2-b)/mm; cur.o=Math.max(...r.map(q=>(S/2-pr(q)[1])/mm));
      let i=Math.floor(Math.abs(Math.sin(Math.round(x*9000)*1.7+Math.round(y*9000)*2.9))*2.999);
      if(eigen.length&&nah([x,y])<42&&Math.min(...r.map(nah))<17) i=3; topf[i].push(cur); } else cur.g.push(r); } }
  const luecke=Math.min(.62,4.4*k)*mm;
  const dach=e=>topf.forEach((t,i)=>fuell(e,t,i===3?F.pink:F.block[i],luecke));
  // Relief: Höhen aus OpenStreetMap, 2,8 mm Sockel plus 0,2 mm je Meter (15 m → 5,8 mm, 100 m → 23 mm), gut 2,5-fach überhöht; stehen viele Türme im Ausschnitt, wird die Skala kleiner
  let nadel=0, hoechst=0; const haeuserHoch=()=>{ const t=topf.flat().filter(q=>q.g.length), h=t.map(q=>q.h).sort((a,b)=>a-b), je=Math.min(.2,38/(h[Math.floor(h.length*.995)]||1));
    for(const q of t){ q.z=2.8+je*Math.max(4,q.h); if(!o.nackt&&q.x>-100&&q.x<-22&&q.y<49) q.z=Math.min(q.z,3.4+1.6*Math.max(0,48-q.o)); }   // vor dem Emblem niedriger, damit der Schriftzug frei bleibt
    nadel=rund(1.6+Math.max(3,...t.filter(q=>Math.hypot(q.x,q.y)<7).map(q=>q.z))); for(const q of t){ if(!o.nackt&&Math.abs(q.x)<7&&q.y<-2&&q.y>-25) q.z=Math.min(q.z,nadel+2*(-2-q.y)); q.z=rund(q.z); hoechst=Math.max(hoechst,q.z); }
    for(const z of HAUSSTUFEN){ const u=t.filter(q=>q.z===z), v=Math.round(z/HMAX*255); if(u.length) fuell(H,u,`rgb(${v},${v},${v})`,luecke); } };
  ebene(e=>{ fuell(e,topf.flat(),F.ink,luecke+1.1*mm); dach(e); },.45,3.6,dach); if(H) haeuserHoch();
  // Straßen mit dunkler Kante
  const fak=Math.max(.8,Math.min(1.25,2600/o.meter)), str=wege.filter(f=>BR[f.p.class]||(f.p.class==='path'&&f.p.subclass==='pedestrian')||(f.p.class==='pier'));
  const breite=f=>(BR[f.p.class]||.85)*(f.p.ramp?.7:1)*fak; str.sort((a,b)=>RANG.indexOf(a.p.class)-RANG.indexOf(b.p.class));
  const zug=arten=>e=>{ e.lineJoin='round'; for(const [z,f] of arten){ e.strokeStyle=f; e.lineCap=z?'butt':'round'; for(const q of str){ e.lineWidth=(breite(q)+z)*mm; e.beginPath(); pfad(e,q.g); e.stroke(); } } };
  ebene(zug([[.85,F.ink],[0,F.strasse]]),.4,2.4,zug([[0,F.strasse]]));
  // Schiff an die breiteste freie Wasserstelle
  if(nass>n*n*.012){ let best=0,bi=0; for(let y=20;y<n-20;y++) for(let x=20;x<n-20;x++){ const a=x*je,b=y*je; if(a<16||b<16||a>PLATE-16||b>PLATE-16||(a<104&&b<92)||(a>PLATE-100&&b>PLATE-68)) continue; const v=Math.min(D[y*n+x]*je,x*je,y*je,(n-x)*je,(n-y)*je); if(v>best){best=v;bi=y*n+x;} }
    if(best>5.2){ const x=bi%n,y=Math.floor(bi/n); let wi=0,wl=0; for(let w=0;w<24;w++){ const a=w*Math.PI/24; let l=0; for(const s of[1,-1]) for(let r=0;r<n/3;r++){ const u=Math.round(x+Math.cos(a)*r*s),v=Math.round(y+Math.sin(a)*r*s); if(!m[v*n+u]) break; l++; } if(l>wl){wl=l;wi=a;} }
      const boot=e=>schiff(e,mm,x*S/n,y*S/n,wi>Math.PI/2?wi+Math.PI:wi,Math.min(1.15,best/4.6)); H?auflegen(c,boot,0,mm,2.2):boot(c); } }
  H=null;
  return {bild:c.canvas,hoehe:relief,nadel,hoechst:Math.max(nadel,hoechst),strasse:eigen.length>0,haeuser:topf.flat().length,wasser:nass/n/n}; }

// Kartendaten für andere Stile: alle(ebene) liefert die Objekte, pr rechnet auf den Ausschnitt um (0…1), rand holt mehr Umgebung
async function daten(o,rand=0){ const mt=mPerTile(o.lat), X0=tx(o.lon), Y0=ty(o.lat), h=o.meter/2/mt, w=h*(1+2*rand), xy=[]; for(let x=Math.floor(X0-w);x<=X0+w;x++) for(let y=Math.floor(Y0-w);y<=Y0+w;y++) xy.push([x,y]);
  const K=await Promise.all(xy.map(q=>holeKachel(...q))); return {alle:n=>K.flatMap(t=>t[n]||[]),pr:([x,y])=>[((x-X0)/h+1)/2,((y-Y0)/h+1)/2]}; }
function beschriften(ziel,g,o,hoehe){   // o: meter, z1, z2, motiv, haus
  palette(o); const S=ziel.width, mm=S/PLATE, c=ziel.getContext('2d'); c.drawImage(g.bild,0,0); H=hoehe?hoehe.getContext('2d'):null; if(H) H.drawImage(g.hoehe,0,0);
  if(o.haus){ const p=[[-3.4,.4],[0,3.8],[3.4,.4],[2.3,.4],[2.3,-2.8],[-2.3,-2.8],[-2.3,.4]], q=([a,b])=>[S/2+a*mm,S/2-b*mm]; auflegen(c,e=>{ e.lineJoin='miter'; e.beginPath(); vorn(e,p,q); e.closePath(); e.lineWidth=2.4*mm; e.strokeStyle=F.ink; e.stroke(); e.fillStyle=F.nadel||'#fff'; e.fill(); e.fillStyle=F.ink; e.fillRect(S/2-.7*mm,S/2+.4*mm,1.4*mm,2.4*mm); },.4,mm,g.nadel||6); }
  if(o.z1||o.z2) { auflegen(c,e=>emblem(e,mm,S,o.z1,o.z2,o.motiv),0,mm,BUENDIG); if(H) auflegen(c,e=>emblem(e,mm,S,o.z1,o.z2,o.motiv,1),0,mm,2.8); }
  auflegen(c,e=>ecke(e,mm,S,o.motiv,500*PLATE/o.meter,.5),0,mm,BUENDIG); H=null; }
window.Karte={grund,beschriften,daten,index,norm};
}
