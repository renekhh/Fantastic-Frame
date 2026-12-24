// Bedienung: Adresssuche, Schriftzug, Motiv, Rahmen, Bestellknopf. Braucht motive.js und karte.js.
{
const $=i=>document.getElementById('ffv-'+i), METER=3000, FARBE={schwarz:['Schwarz','#1d1d1f'],weiss:['Weiß','#f7f7f5'],eiche:['Eiche','#b88b5c']};
const BSP=[{adresse:'Bahrenfelder Straße, Hamburg-Ottensen',strasse:'Bahrenfelder Straße',lat:53.5530,lon:9.9293,z1:'ottensen',z2:'hamburg',motiv:'fabrik',f:'schwarz'},
 {adresse:'Clemens-Schultz-Straße, Hamburg-St. Pauli',strasse:'Clemens-Schultz-Straße',lat:53.5525,lon:9.9640,z1:'st. pauli',z2:'hamburg',motiv:'hafen',f:'schwarz'},
 {adresse:'Am Sandtorkai, Hamburg-HafenCity',strasse:'Am Sandtorkai',lat:53.5437,lon:9.9925,z1:'hafencity',z2:'hamburg',motiv:'hafen',f:'eiche'},
 {adresse:'Eppendorfer Landstraße, Hamburg-Eppendorf',strasse:'Eppendorfer Landstraße',lat:53.5915,lon:9.9857,z1:'eppendorf',z2:'hamburg',motiv:'kirche',f:'weiss'}];
let st={...BSP[0],haus:true}, basis=null, key='', lauf=0, treffer=[], wahl=-1;
const info=(t,f)=>{ $('info').textContent=t||''; $('info').className=f?'f':''; };
const klein=s=>(s||'').toLocaleLowerCase('de');

// ---------- Zeichnen ----------
async function zeige(){ const n=++lauf, k=[st.lat,st.lon,st.strasse].join();
  if(k!==key||!basis){ $('laedt').textContent='Karte wird gezeichnet …'; $('laedt').hidden=false; await new Promise(r=>setTimeout(r,30));
    try{ const b=await Karte.grund(1400,{...st,meter:METER}); if(n!==lauf) return; basis=b; key=k; }
    catch(e){ if(n!==lauf) return; basis=null; key=''; $('laedt').textContent='Die Karte für diese Adresse ist gerade nicht erreichbar.'; info('Kartendaten konnten nicht geladen werden. Bitte später noch einmal versuchen.',1); return; } }
  if(basis){ Karte.beschriften($('karte'),basis,{...st,meter:METER}); $('laedt').hidden=true; } }
function regler(felder=true){
  if(felder){ $('adresse').value=st.adresse; $('z1').value=st.z1; $('z2').value=st.z2; $('haus').checked=st.haus; }
  $('rahmen').dataset.f=st.f; $('karte').setAttribute('aria-label',`Karte rund um ${st.adresse} mit dem Schriftzug ${st.z1} ${st.z2}`);
  document.querySelectorAll('.ffv [data-m],.ffv button[data-f]').forEach(b=>{ const an=b.dataset.m?b.dataset.m===st.motiv:b.dataset.f===st.f; b.classList.toggle('an',an); b.setAttribute('aria-pressed',an); });
  $('fazit').replaceChildren(...[['Adresse',st.adresse],['Schriftzug',[st.z1,st.z2].filter(Boolean).join(' / ')||'ohne'],['Motiv',MOTIVE[st.motiv].name],['Rahmen',FARBE[st.f][0]]].flatMap(([a,b])=>{ const t=document.createElement('dt'),d=document.createElement('dd'); t.textContent=a; d.textContent=b; return [t,d]; })); }
const setze=(o,f)=>{ Object.assign(st,o); regler(f); return zeige(); };

// ---------- Adresse finden ----------
const KUESTE=/kiel|lübeck|rostock|bremerhaven|cuxhaven|sylt|westerland|norderney|usedom|warnemünde|flensburg|büsum|husum|wilhelmshaven|stralsund|travemünde|sankt peter/i;
function motivFuer(z1,z2,lat){ const s=z1+' '+z2; if(/ottensen/i.test(s)) return 'fabrik'; if(KUESTE.test(s)) return 'leuchtturm'; if(/hamburg|bremen|duisburg|rotterdam|antwerpen/i.test(s)) return 'hafen';
  if(/berlin|frankfurt|düsseldorf|stuttgart|new york|london/i.test(s)) return 'skyline'; if(/essen|dortmund|bochum|gelsenkirchen|leipzig|chemnitz|wuppertal/i.test(s)) return 'fabrik'; if(lat>45.5&&lat<47.95) return 'berge'; return 'kirche'; }
const eintrag=([n,o,lon,lat])=>({titel:n,neben:o+', Hamburg',adresse:`${n}, Hamburg-${o}`,strasse:n,lat,lon,z1:klein(o),z2:'hamburg'});
async function lokal(q,max=7){ const {strassen}=await Karte.index(); const w=q.replace(/\d+\s*[a-z]?\b/gi,' ').replace(/\b(hamburg|deutschland)\b/gi,' ').split(/[,\s]+/).map(Karte.norm).filter(Boolean); if(!w.length) return [];
  const g=w.join(''); return strassen.map(s=>{ const a=Karte.norm(s[0]),b=a+Karte.norm(s[1]); return w.every(x=>b.includes(x))?[a===g||b===g?0:a.startsWith(w[0])?1:2,s]:null; }).filter(Boolean).sort((x,y)=>x[0]-y[0]||x[1][0].localeCompare(y[1][0],'de')).slice(0,max)
   .map(([r,s])=>({...eintrag(s),gut:r<2})); }
// Tippfehler: ähnlichste Straßennamen, höchstens zwei Abweichungen (bei kurzen Namen eine)
function abweichung(a,b,max){ if(Math.abs(a.length-b.length)>max) return 9; let v=[...Array(b.length+1).keys()]; for(let i=1;i<=a.length;i++){ const w=[i]; for(let j=1;j<=b.length;j++) w[j]=Math.min(v[j]+1,w[j-1]+1,v[j-1]+(a[i-1]===b[j-1]?0:1)); if(Math.min(...w)>max) return 9; v=w; } return v[b.length]; }
async function aehnlich(q){ const {strassen}=await Karte.index(); const a=Karte.norm(q.split(',')[0].replace(/\d+\s*[a-z]?\b.*$/i,' ').replace(/\bhamburg\b/gi,' ')), max=a.length>7?2:1; if(a.length<4) return [];
  return strassen.map(s=>[abweichung(a,Karte.norm(s[0]),max),s]).filter(x=>x[0]<=max).sort((x,y)=>x[0]-y[0]).slice(0,5).map(([,s])=>eintrag(s)); }
async function online(q){ const c=new AbortController(), t=setTimeout(()=>c.abort(),8000);
  try{ const r=await fetch('https://nominatim.openstreetmap.org/search?'+new URLSearchParams({q,format:'jsonv2',addressdetails:1,limit:5,'accept-language':'de'}),{signal:c.signal}); if(!r.ok) throw Error(r.status);
    const ge=new Set(); return (await r.json()).map(e=>{ const a=e.address||{}, stadt=a.city||a.town||a.village||a.municipality||a.county||'', t0=a.suburb||a.quarter||a.city_district||a.village||a.town||stadt, teil=stadt.includes(t0)?stadt:t0, s=a.road||a.pedestrian||'';
      const nr=a.house_number?' '+a.house_number:'', ort=teil&&teil!==stadt?`${stadt}-${teil}`:stadt; return {genau:!!nr,titel:s?s+nr:(e.name||teil),neben:[ort,a.state,a.country].filter((v,i,l)=>v&&l.indexOf(v)===i).join(', '),adresse:[s+nr,ort].filter(Boolean).join(', '),strasse:s,lat:+e.lat,lon:+e.lon,z1:klein(teil||e.name),z2:teil===stadt?'':klein(stadt)}; })
      .filter(e=>{ const k=e.adresse; return ge.has(k)?0:ge.add(k); }); }
  finally{ clearTimeout(t); } }
function liste(l){ treffer=l; wahl=-1; $('liste').replaceChildren(...l.map((e,i)=>{ const b=document.createElement('button'),s=document.createElement('small'); b.type='button'; b.id='ffv-v'+i; b.tabIndex=-1; b.setAttribute('role','option'); b.append(e.titel); s.textContent=e.neben; b.append(s); b.onclick=()=>waehle(e); return b; })); $('liste').hidden=!l.length; $('adresse').setAttribute('aria-expanded',!!l.length); $('adresse').removeAttribute('aria-activedescendant'); }
function nimm(e,text){ liste([]); info(text||''); setze({adresse:e.adresse,strasse:e.strasse,lat:e.lat,lon:e.lon,z1:e.z1.slice(0,24),z2:e.z2.slice(0,24),motiv:motivFuer(e.z1,e.z2,e.lat)}); }
async function waehle(e){ const nr=($('adresse').value.split(',')[0].match(/\s(\d+\s*[a-z]?)\b/i)||[])[1]; const n=++such; liste([]); $('adresse').value=e.adresse;
  if(nr){ info('Hausnummer wird gesucht …'); let l=[]; try{ l=(await online(`${e.strasse} ${nr}, ${e.z1}, Hamburg`)).filter(x=>x.genau&&Karte.norm(x.strasse)===Karte.norm(e.strasse)); }catch{} if(n!==such) return; if(l.length) return nimm(l[0]); return nimm(e,'Die Hausnummer wurde nicht gefunden, die Karte zeigt die Mitte der Straße.'); }
  nimm(e); }
let such=0;
$('adresse').oninput=async()=>{ const n=++such, q=$('adresse').value.trim(); info(''); let l=q.length<3?[]:await lokal(q); if(!l.length&&q.length>4) l=await aehnlich(q); if(n===such) liste(l); };
$('adresse').onfocus=e=>e.target.select();
$('adresse').onkeydown=e=>{ if(e.key==='Escape') return liste([]); if(!treffer.length||!/^Arrow(Up|Down)$/.test(e.key)) return; e.preventDefault(); wahl=(wahl+(e.key==='ArrowDown'?1:-1)+treffer.length)%treffer.length;
  [...$('liste').children].forEach((b,i)=>{ b.classList.toggle('an',i===wahl); b.setAttribute('aria-selected',i===wahl); if(i===wahl) b.scrollIntoView({block:'nearest'}); }); e.target.setAttribute('aria-activedescendant','ffv-v'+wahl); };
document.addEventListener('pointerdown',e=>{ if(!$('suche').contains(e.target)) liste([]); });
$('suche').onsubmit=async e=>{ e.preventDefault(); const q=$('adresse').value.trim(); if(wahl>=0) return waehle(treffer[wahl]); if(!q) return info('Bitte eine Straße und einen Ort eingeben.',1); if(q===st.adresse) return liste([]);
  const n=++such; liste([]); info('Suche läuft …'); $('los').disabled=true; let netz=true, l=[];
  try{ l=await online(q); }catch{ netz=false; } if(!l.length){ const a=await lokal(q); l=netz?a:a.filter(v=>v.gut); } $('los').disabled=false; if(n!==such) return;
  if(l.length){ nimm(l[0],/\d/.test(q)&&!l[0].genau?'Die Hausnummer wurde nicht gefunden, die Karte zeigt die Mitte der Straße.':''); if(l.length>1){ treffer=[]; info(($('info').textContent+' Nicht richtig? Tippe weiter und wähle aus der Liste oder ergänze den Ort.').trim()); } }
  else if((l=await aehnlich(q)).length){ $('adresse').focus(); liste(l); info('Diese Schreibweise kennen wir nicht. Meintest du eine dieser Straßen?'); }
  else info(netz?'Diese Adresse haben wir nicht gefunden. Prüfe die Schreibweise und ergänze den Ort.':'Diese Straße haben wir nicht gefunden. In dieser Testversion geht nur das innere Hamburg, bitte prüfe auch die Schreibweise.',1); };

// ---------- Einstellungen ----------
let warte; for(const z of['z1','z2']) $(z).oninput=e=>{ st[z]=klein(e.target.value.trim()); regler(false); clearTimeout(warte); warte=setTimeout(zeige,120); };
$('haus').onchange=e=>setze({haus:e.target.checked},false);
$('motive').replaceChildren(...Object.entries(MOTIVE).map(([k,m])=>{ const b=document.createElement('button'),c=document.createElement('canvas'); b.type='button'; b.dataset.m=k; c.width=240; c.height=160; const g=c.getContext('2d'),o=([x,y])=>[120+x*3.7,146-y*3.7];
  const p=(q,f)=>{ g.fillStyle=f; g.beginPath(); q.forEach((a,i)=>g[i?'lineTo':'moveTo'](...o(a))); g.closePath(); g.fill(); }; m.z({fl:q=>p(q,'#1c2024'),hell:q=>p(q,'#fdaa9f'),hellk(x,y,r){ g.fillStyle='#fdaa9f'; g.beginPath(); g.arc(...o([x,y]),r*3.7,0,7); g.fill(); },li(q,w){ g.strokeStyle='#1c2024'; g.lineWidth=w*3.7; g.beginPath(); q.forEach((a,i)=>g[i?'lineTo':'moveTo'](...o(a))); g.stroke(); }}); g.fillStyle='#1c2024'; g.fillRect(0,145,240,15);
  b.append(c,m.name); b.onclick=()=>setze({motiv:k},false); return b; }));
$('farben').replaceChildren(...Object.entries(FARBE).map(([k,[n,c]])=>{ const b=document.createElement('button'),i=document.createElement('i'); b.type='button'; b.dataset.f=k; i.style.background=c; b.append(i,n); b.onclick=()=>setze({f:k},false); return b; }));
$('bestellen').onclick=()=>{ 
  // Für den Shop: ein Theme-Skript kann hier übernehmen (preventDefault) und die Angaben als Artikel-Eigenschaften in den Warenkorb legen
  const angaben={Adresse:st.adresse,Kartenmitte:st.lat.toFixed(5)+', '+st.lon.toFixed(5),Ausschnitt:`${METER/1000} × ${METER/1000} km`,Schriftzug:[st.z1,st.z2].filter(Boolean).join(' / ')||'ohne',Motiv:MOTIVE[st.motiv].name,Rahmen:FARBE[st.f][0],'Haus markiert':st.haus?'ja':'nein'};
  if(!document.querySelector('.ffv').dispatchEvent(new CustomEvent('ffv:bestellen',{bubbles:true,cancelable:true,detail:angaben}))) return;
  $('text').value=['Rahmen mit Stadtkarte','',...Object.entries(angaben).map(([k,v])=>k+': '+v)].join('\n'); $('kopie').textContent='Kopieren'; $('dlg').showModal(); };
$('kopie').onclick=async()=>{ try{ await navigator.clipboard.writeText($('text').value); $('kopie').textContent='Kopiert'; }catch{ $('text').select(); $('kopie').textContent='Markiert, bitte kopieren'; } };
$('zu').onclick=()=>$('dlg').close();

// ---------- Beispiele ----------
const gal=BSP.slice(1).map(b=>{ const t=document.createElement('button'),r=document.createElement('div'),c=document.createElement('canvas'),s=document.createElement('span'); t.type='button'; r.className='rahmen'; r.dataset.f=b.f; c.width=c.height=760; r.append(c); s.textContent=b.adresse; t.append(r,s);
  t.onclick=()=>{ setze({...b,haus:st.haus}); info(''); document.querySelector('.ffv').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'}); }; return [t,c,b]; });
$('gal').replaceChildren(...gal.map(g=>g[0]));
async function start(d){ if(d&&d.adresse&&MOTIVE[d.motiv]&&FARBE[d.f]) st={...st,...d}; regler(); await zeige();
  for(const [,c,b] of gal) try{ Karte.beschriften(c,await Karte.grund(760,{...b,meter:METER}),{...b,meter:METER,haus:true}); }catch{} }
const hot=window.claude?.hot; hot?.snapshot?.(()=>st); hot?.ready?hot.ready(start):start(hot?.data);
}
