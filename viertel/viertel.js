// Bedienung: Adresssuche, Schriftzug, Motiv, Rahmen, Bestellknopf. Braucht motive.js, karte.js und abenteuer.js.
{
const $=i=>document.getElementById('ffv-'+i), METER=3000, FARBE={schwarz:['Schwarz','#1d1d1f'],weiss:['Weiß','#f7f7f5'],wunsch:['Wunschfarbe','']}, WELT={neon:['Neon','#5e43b7','#00b1b7','#f5547c'],klassik:['Klassik','#f6f4ef','#8fc3d9','#f58f86'],nacht:['Nacht','#0c0c0c','#565656','#b4b4b4'],sand:['Sand','#c9b49f','#24a0a6','#fb8590']};
// Kartenstile: beide liefern grund() und beschriften(); 'game' ist der bisherige Stil. aus: Regler, die es dort nicht gibt
const STIL={game:{name:'Open-World',text:'Stadtplan wie im Action-Game',werk:()=>Karte,meter:METER,S:1400,RS:1600,aus:[]},abenteuer:{name:'Retro-Adventure',text:'16-Bit-Welt mit Burg und Wald',werk:()=>Abenteuer,meter:Abenteuer.METER,S:3*Abenteuer.PUNKTE,RS:3*Abenteuer.PUNKTE,aus:['motivwahl','farbwahl']}}, stil=()=>STIL[st.stil], optionen=()=>({...st,meter:stil().meter});
const ANFANG={adresse:'Bahrenfelder Straße, Hamburg-Ottensen',strasse:'Bahrenfelder Straße',lat:53.5530,lon:9.9293,z1:'ottensen',z2:'hamburg',motiv:'fabrik',f:'schwarz'};
const HH=['Hamburg','DE','Hamburg',53.5507,9.993];
let st={...ANFANG,haus:true,ort:HH,sound:'hafen',selbst:false,palette:'neon',stil:'game',ansicht:'vorn',ton:'#1f6f8b',tonname:''}, basis=null, key='', lauf=0;
// Die Vorschau in Claude darf nichts aus dem Internet laden und zeigt nur mitgelieferte Karten (Hamburg und die Beispiele)
const ENG=!!window.claude||/claude/.test(location.hostname);
const nurDemo=()=>{ info('Diese Vorschau kennt nur Hamburg und die Beispielstädte. Alle Adressen gehen hier: ',1); const a=document.createElement('a'); a.href='https://dein-viertel-vorschau.netlify.app'; a.target='_blank'; a.rel='noopener'; a.textContent='dein-viertel-vorschau.netlify.app'; a.style.color='inherit'; $('info').append(a); };
const info=(t,f)=>{ $('info').textContent=t||''; $('info').className=f?'f':''; };
// die Schrift im Emblem kennt nur westeuropäische Zeichen, andere lateinische Buchstaben verlieren ihren Zusatz (ş → s)
const ERSATZ={ı:'i',ł:'l',đ:'d',ħ:'h',ŧ:'t',ə:'e',ŋ:'n'}, retro=s=>[...s].map(c=>c.codePointAt(0)<256?c:ERSATZ[c]||c.normalize('NFD').replace(/[\u0300-\u036f]/g,'')).join('');
const klein=s=>retro((s||'').replace(/\s*\(.*\)/,'').toLocaleLowerCase('de').normalize('NFC'));

// ---------- Zeichnen ----------
async function zeige(){ const n=++lauf, k=[st.stil,st.lat,st.lon,st.strasse,st.palette].join();
  if(k!==key||!basis){ $('laedt').textContent='Karte wird gezeichnet …'; $('laedt').hidden=false; await new Promise(r=>setTimeout(r,30));
    try{ const b=await stil().werk().grund(stil().S,optionen()); if(n!==lauf) return; basis=b; key=k; }
    catch(e){ if(n!==lauf) return; basis=null; key=''; $('laedt').textContent=ENG?'Diese Karte gibt es nur auf der Demo-Seite.':'Die Karte für diese Adresse ist gerade nicht erreichbar.'; ENG?nurDemo():info('Kartendaten konnten nicht geladen werden. Bitte später noch einmal versuchen.',1); return; } }
  if(basis){ if($('karte').width!==stil().S) $('karte').width=$('karte').height=stil().S; stil().werk().beschriften($('karte'),basis,optionen()); $('laedt').hidden=true; await raum(n); } }
// 3D-Ansicht: gleiche Karte noch einmal als Relief, erst wenn sie gebraucht wird
let relief=null, rkey=''; const rFarbe=document.createElement('canvas'), rHoehe=document.createElement('canvas');
const rahmenTon=()=>st.f==='wunsch'?st.ton:FARBE[st.f][1];
async function raum(n){ if(st.ansicht!=='3d') return; if(rkey!==key||!relief){ $('raumlaedt').hidden=false; await new Promise(r=>setTimeout(r,30)); try{ const g=await stil().werk().grund(stil().RS,{...optionen(),relief:true}); if(n!==lauf) return; relief=g; rkey=key; }catch{ if(n===lauf) ansicht('vorn'); return; } }
  for(const c of[rFarbe,rHoehe]) if(c.width!==stil().RS) c.width=c.height=stil().RS; stil().werk().beschriften(rFarbe,relief,optionen(),rHoehe); try{ if(!Raum.zeige($('raum'),{farbe:rFarbe,hoehe:rHoehe,hoechst:relief.hoechst,hell:st.stil==='game'&&st.palette==='klassik',rahmen:rahmenTon()})) ansicht('vorn'); }catch(e){ console.warn(e); ansicht('vorn'); info('Die 3D-Ansicht wird auf diesem Gerät leider nicht unterstützt.',1); } $('raumlaedt').hidden=true; }
function ansicht(a){ st.ansicht=a; const d=a==='3d'; $('rahmen').hidden=d; $('raumbox').hidden=!d; document.querySelectorAll('.ffv [data-a]').forEach(b=>{ b.classList.toggle('an',b.dataset.a===a); b.setAttribute('aria-pressed',b.dataset.a===a); }); if(d) return zeige(); }
function regler(felder=true){
  if(felder){ $('stadt').value=st.ort[0]; $('adresse').value=st.feld??st.strasse; $('z1').value=st.z1; $('z2').value=st.z2; $('haus').checked=st.haus; $('ton').value=st.ton; $('tonname').value=st.tonname; }
  $('rahmen').dataset.f=st.f; $('rahmen').style.setProperty('--ton',st.ton); $('wunsch').hidden=st.f!=='wunsch'; $('karte').setAttribute('aria-label',`Karte rund um ${st.adresse} mit dem Schriftzug ${st.z1} ${st.z2}`);
  for(const k of['motivwahl','farbwahl']) $(k).hidden=stil().aus.includes(k); $('haustext').textContent=st.stil==='abenteuer'?'Adresse mit Herz-Fahne markieren':'Adresse mit kleinem Haus markieren'; galerieStil();
  document.querySelectorAll('.ffv [data-m],.ffv button[data-f],.ffv button[data-p],.ffv button[data-stil]').forEach(b=>{ const an=b.dataset.stil?b.dataset.stil===st.stil:b.dataset.m?b.dataset.m===st.motiv:b.dataset.p?b.dataset.p===st.palette:b.dataset.f===st.f; b.classList.toggle('an',an); b.setAttribute('aria-pressed',an); });
  $('fazit').replaceChildren(...[['Adresse',st.adresse],['Schriftzug',[st.z1,st.z2].filter(Boolean).join(' / ')||'ohne'],['Kartenstil',stil().name],...(st.stil==='game'?[['Motiv',MOTIVE[st.motiv].name],['Kartenfarben',WELT[st.palette][0]]]:[]),['Sound',soundName()],['Rahmen',rahmenName()]].flatMap(([a,b])=>{ const t=document.createElement('dt'),d=document.createElement('dd'); t.textContent=a; d.textContent=b; return [t,d]; })); }
const rahmenName=()=>st.f==='wunsch'?`Wunschfarbe ${st.tonname||st.ton} (gegen Aufpreis)`:FARBE[st.f][0];
const soundName=()=>st.sound==='eigen'?`Eigener Sound (${st.datei})`:Sound.PACKS[st.sound].name;
// solange niemand selbst einen Sound gewählt hat, passt er sich dem Motiv an
const setze=(o,f)=>{ if(o.motiv&&!st.selbst&&o.motiv!==st.motiv){ Sound.stopp(); o={...o,sound:Sound.VORSCHLAG[o.motiv]}; } Object.assign(st,o); klangZeigen(); regler(f); return zeige(); };

// ---------- Adresse finden ----------
const KUESTE=/kiel|lübeck|rostock|bremerhaven|cuxhaven|sylt|westerland|norderney|usedom|warnemünde|flensburg|büsum|husum|wilhelmshaven|stralsund|travemünde|sankt peter/i;
const DACH={DE:'Deutschland',AT:'Österreich',CH:'Schweiz'}, laender=new Intl.DisplayNames(['de'],{type:'region'}), landName=c=>{ try{ return laender.of(c); }catch{ return ''; } };
const NACH_LAND={pagode:'JP CN TW KR KP VN TH MM KH LA BT NP MN',kuppeln:'TR EG MA TN DZ LY SA AE QA KW BH OM YE IQ IR JO SY LB PS PK UZ TM TJ AZ IN BD AF SD',tempel:'GR IT CY MT',windmuehle:'NL',skyline:'US CA AU SG HK PA'};
const NACH_ORT=[[/ottensen/i,'fabrik'],[KUESTE,'leuchtturm'],[/miami|los angeles|santa monica|honolulu|san diego|palma|málaga|malaga|las palmas|valencia|nizza|cannes|gold coast|rio de janeiro|cancún/i,'strand'],[/san francisco|lissabon|budapest|brooklyn/i,'bruecke'],[/kapstadt|innsbruck|grenoble|denver|vancouver/i,'berge'],
 [/hamburg|bremen|duisburg|rotterdam|antwerpen|kopenhagen|göteborg|genua|marseille/i,'hafen'],[/berlin|frankfurt|düsseldorf|stuttgart|new york|london|dubai|abu dhabi|doha|shanghai|shenzhen|hongkong|tokio|seoul|warschau/i,'skyline'],[/essen|dortmund|bochum|gelsenkirchen|leipzig|chemnitz|wuppertal|manchester|birmingham|kattowitz|katowice/i,'fabrik']];
function motivFuer(z1,z2,lat,land){ const s=z1+' '+(z2||''), dach=!land||DACH[land]; for(const [r,m] of NACH_ORT) if(r.test(s)&&(dach||m!=='leuchtturm')) return m;
  for(const m in NACH_LAND) if(NACH_LAND[m].includes(land||'--')) return m; if(dach) return lat>45.5&&lat<47.95?'berge':'kirche'; return Math.abs(lat)<24?'strand':'kirche'; }
const grob=s=>Karte.norm(s||'');
const hole=async(u,ms=8000)=>{ const c=new AbortController(), t=setTimeout(()=>c.abort(),ms); try{ const r=await fetch(u,{signal:c.signal}); if(!r.ok) throw Error(r.status); return await r.json(); } finally{ clearTimeout(t); } };

// Vorschlagsliste unter einem Feld: Pfeiltasten, Enter, Escape, Antippen
function vorschlaege(feld,kasten,suche,nimm){ let l=[], w=-1, n=0, uhr;
  const zu=()=>{ n++; clearTimeout(uhr); zeig([]); };
  const zeig=x=>{ l=x; w=-1; kasten.replaceChildren(...l.map((e,i)=>{ const b=document.createElement('button'),s=document.createElement('small'); b.type='button'; b.id=kasten.id+i; b.tabIndex=-1; b.setAttribute('role','option'); b.append(e.titel); s.textContent=e.neben; b.append(s); b.onclick=()=>{ zu(); nimm(e); }; return b; }));
    kasten.hidden=!l.length; feld.setAttribute('aria-expanded',!!l.length); feld.removeAttribute('aria-activedescendant'); };
  const los=async()=>{ const m=++n, x=await suche(feld.value.trim()).catch(()=>[]); if(m===n&&document.activeElement===feld) zeig(x); };
  feld.addEventListener('input',()=>{ info(''); n++; clearTimeout(uhr); uhr=setTimeout(los,feld===$('stadt')?40:220); });
  feld.addEventListener('focus',()=>feld.select());
  feld.addEventListener('blur',()=>setTimeout(()=>{ if(!kasten.contains(document.activeElement)) zu(); },150));
  kasten.addEventListener('pointerdown',e=>e.preventDefault());
  feld.addEventListener('keydown',e=>{ if(e.key==='Escape') return zu(); if(e.key==='Enter'&&w>=0){ e.preventDefault(); const x=l[w]; zu(); return nimm(x); }
    if(!l.length||!/^Arrow(Up|Down)$/.test(e.key)) return; e.preventDefault(); w=(w+(e.key==='ArrowDown'?1:w<0?0:-1)+l.length)%l.length;
    [...kasten.children].forEach((b,i)=>{ b.classList.toggle('an',i===w); b.setAttribute('aria-selected',i===w); if(i===w) b.scrollIntoView({block:'nearest'}); }); feld.setAttribute('aria-activedescendant',kasten.id+w); });
  return {zu,zeig}; }

// ---------- Schritt 1: Stadt, aus der mitgelieferten Liste (nach Größe sortiert) ----------
const stamm=n=>grob(n.split(/ (?=am |an |im |in |bei |ob |\()/)[0]), flach=n=>grob(n.normalize('NFD').replace(/[\u0300-\u036f]/g,'')), ortKey=o=>[grob(o[0]),flach(o[0]),stamm(o[0]),o,o[5]?o[5].split('|').map(grob):[]];
let orte=null; const alleOrte=()=>orte||=fetch('orte.json').then(r=>r.json()).then(l=>{ const x=l.map(ortKey); x.rang=new Map(l.map((o,i)=>[o,i])); return x; }).catch(()=>{ orte=null; const x=[ortKey(HH)]; x.rang=new Map([[HH,0]]); return x; });
async function stadtSuche(q,max=7){ const g=grob(q); if(!g) return []; const l=await alleOrte(), a=[], b=[];
  // genau dieser Ort zuerst, dann Namensanfänge, beides nach Einwohnerzahl
  const c=[]; for(const [k,f,t,o,n] of l){ if(k===g) a.push(o); else if(t===g||n.includes(g)) c.push(o); else if(k.startsWith(g)||f.startsWith(g)||g.length>2&&n.some(v=>v.startsWith(g))) b.push(o); }
  const fest=new Set([...a,...c].sort((x,y)=>l.rang.get(x)-l.rang.get(y))), x=[...fest,...b]; if(x.length<3&&g.length>3) for(const [k,,,o] of l) if(x.length>=max) break; else if(k.includes(g)&&!x.includes(o)) x.push(o);
  return x.slice(0,max).map(o=>({titel:o[0],neben:[o[2]!==o[0]&&o[2],landName(o[1])].filter(Boolean).join(', '),ort:o,fest:fest.has(o)})); }
function nimmStadt(e){ const o=e.ort; $('stadt').value=o[0]; info(DACH[o[1]]?'':`Straßen in ${o[0]} bitte ganz ausschreiben, dort gibt es noch keine Vorschläge.`); setze({ort:o,feld:'',adresse:o[0],strasse:'',lat:o[3],lon:o[4],genau:false,z1:klein(o[0]).slice(0,24),z2:'',motiv:motivFuer(o[0],'',o[3],o[1])}); $('adresse').focus(); }
async function stadtFest(){ const q=$('stadt').value.trim(); if(!q) return null; if(st.ort&&grob(q)===grob(st.ort[0])) return st.ort; const [e]=await stadtSuche(q,1); if(e?.fest) return e.ort;
  try{ const [x]=await online(q); if(x) return [grob(x.titel).includes(grob(q))?q[0].toUpperCase()+q.slice(1):x.titel,x.land,'',x.lat,x.lon]; }catch{} return e?e.ort:undefined; }

// ---------- Schritt 2: Straße, Vorschläge von OpenPLZ (DE, AT, CH), sonst aus den Hamburger Kartendaten ----------
const zerlege=(q,land)=>{ if(land&&!DACH[land]){ const v=q.match(/^(\d+[a-z]?)[,\s]+(.*\p{L}{2}.*)$/iu); if(v) return [v[2].trim(),v[1]]; q=q.replace(/,\s*(?=\d+[a-z]?$)/i,' '); } const m=q.match(/^(.*?\D)\s+(\d+\s*[a-z]?(?:\s*[-\/]\s*\d+\s*[a-z]?)?)$/i); return m&&!/\b(des|am|der)$/i.test(m[1])?[m[1].trim(),m[2].replace(/\s+/g,'')]:[q.trim(),'']; };
const voll=n=>n.replace(/Str\.(?=\s|$)/g,'Straße').replace(/str\.(?=\s|$)/g,'straße');
const muster=t=>t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&').replace(/stra(?:ß|ss?)?e?$|str\\\.$/i,'str').replace(/stra(?:ß|ss)e(?=[\s-])|str\\\.(?=[\s-])/gi,'str[^ -]*').replace(/ss/gi,'(ss|ß)').replace(/oe/gi,'(oe|ö)').replace(/ae/gi,'(ae|ä)').replace(/ue/gi,'(ue|ü)');
async function plz(o,name,groesse=30){ const frag=async ortsname=>{ const l=await hole(`https://openplzapi.org/${o[1].toLowerCase()}/Streets?`+new URLSearchParams({name,locality:'^'+ortsname.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),page:1,pageSize:groesse}));
    const land=l.filter(s=>o[1]!=='DE'||!o[2]||s.federalState?.name===o[2]), g=grob(ortsname), genau=land.filter(s=>grob(s.locality.split(',')[0])===g); return genau.length?genau:land; };
  let l=await frag(o[0]); const kurz=o[0].split(/ (?=am |an |im |in |bei |ob |\()/)[0]; if(!l.length&&kurz!==o[0]) l=await frag(kurz);
  const da=new Set(); return l.map(s=>({name:voll(s.name),teil:/\p{L}{2}/u.test(s.suburb||'')?s.suburb:s.locality.split(', ')[1]||'',plz:s.postalCode})).filter(s=>{ const k=s.name+'|'+(s.teil||s.plz); return da.has(k)?0:da.add(k); }); }
function abweichung(a,b,max){ if(Math.abs(a.length-b.length)>max) return 9; let v=[...Array(b.length+1).keys()]; for(let i=1;i<=a.length;i++){ const w=[i]; for(let j=1;j<=b.length;j++) w[j]=Math.min(v[j]+1,w[j-1]+1,v[j-1]+(a[i-1]===b[j-1]?0:1)); if(Math.min(...w)>max) return 9; v=w; } return v[b.length]; }
const nahe=(t,l)=>{ const a=grob(t), max=a.length>7?2:1; return a.length<4?[]:l.map(s=>{ const k=grob(s.name); return [Math.min(abweichung(a,k,max),abweichung(a,k.slice(0,a.length),max)),s]; }).filter(x=>x[0]<=max).sort((x,y)=>x[0]-y[0]).map(x=>x[1]); };
async function strassen(o,t,max=7){ if(t.length<2||!DACH[o[1]]) return []; let l;
  try{ const extra=t.length>4&&plz(o,'^'+muster(t.slice(0,3)),50).catch(()=>[]); l=await plz(o,'^'+muster(t)); if(!l.length&&t.length>3){ const [mitte,anfang]=await Promise.all([plz(o,muster(t)),extra||[]]); l=mitte.length?mitte:nahe(t,anfang); } }
  catch(e){ if(o[0]!=='Hamburg') throw e; const a=(await Karte.index()).strassen.map(([name,teil,lon,lat])=>({name,teil,lat,lon})), g=grob(t); l=a.filter(s=>grob(s.name).startsWith(g)); if(!l.length) l=a.filter(s=>grob(s.name).includes(g)); if(!l.length) l=nahe(t,a); }
  return l.sort((a,b)=>(grob(b.name)===grob(t))-(grob(a.name)===grob(t))).slice(0,max); }
const alsVorschlag=nr=>s=>({titel:s.name+(nr?' '+nr:''),neben:[s.plz,s.teil&&grob(s.teil)!==grob(st.ort[0])?s.teil:st.ort[0]].filter(Boolean).join(' '),s,nr});

// ---------- Adresse genau verorten: eine Anfrage je Auswahl, nie beim Tippen ----------
// Verwaltungsnamen wie „4e arrondissement“ oder „Ward 115“ taugen nicht als Schriftzug, fremde Schriften kann das Emblem nicht
const LATEIN=/^[\p{Script=Latin}\p{M}\p{N}\p{P}\p{Zs}]+$/u, AMT=/\d|arrondissement|\bward\b|municipal|gemeinde|bezirk|community|commission|\bzone\b|\bsector\b|^kreis /i;
const putz=t=>(t||'').replace(/^bezirk\s+/i,'').replace(/^(quartier|barrio|bairro|quartiere|rione)\s+(?:(?:de la|de las|de los|du|des|de|do|da)\s+|de l['’]|d['’])?/i,'').replace(/\s+(district|quarter|neighbou?rhood|subdistrict|mahallesi)$/i,'').trim();
async function online(q,mehr={}){ const da=new Set(); return (await hole('https://nominatim.openstreetmap.org/search?'+new URLSearchParams({q,format:'jsonv2',addressdetails:1,limit:5,'accept-language':'de,en',...mehr}))).map(e=>{ const a=e.address||{}, land=(a.country_code||'').toUpperCase(), stadt=a.city||a.town||a.village||a.municipality||a.county||'';
    // in Japan steht der Bezirk (Shibuya) an der Stelle der Stadt
    const wahl=DACH[land]?[a.suburb,a.quarter,a.city_district,a.village,a.town,stadt].filter(x=>x&&!/^(katastralgemeinde|kreis )/i.test(x)):[land==='JP'&&stadt,a.suburb,a.borough,a.quarter,a.neighbourhood,a.city_block,a.city_district,a.village,a.town].filter(x=>x&&LATEIN.test(x)).map(putz).filter(x=>x.length>1&&!AMT.test(x));
    const t0=wahl[0]||'', teil=DACH[land]&&stadt.includes(t0)?stadt:t0, s=a.road||a.pedestrian||(e.category==='highway'?e.name:'')||'';
    return {genau:!!a.house_number,nr:a.house_number||'',titel:e.name||stadt||teil,strasse:s,weg:e.category==='highway',stadt:land==='JP'?'':stadt,teil,land,lat:+e.lat,lon:+e.lon}; }).filter(e=>{ const k=[e.strasse,e.nr,e.teil].join(); return da.has(k)?0:da.add(k); }); }
const km=(a,b)=>Math.hypot((a.lat-b[3])*111,(a.lon-b[4])*111*Math.cos(b[3]*Math.PI/180));
let such=0;
async function zeigeStrasse(s,nr){ const n=++such, o=st.ort; info('Adresse wird gesucht …'); $('los').disabled=true; let l=[], netz=true; const fern=!DACH[o[1]];
  const passt=x=>x.filter(e=>e.strasse&&km(e,o)<45&&(!s.name||nahe(s.name,[{name:e.strasse}]).length||fern&&(e.weg||nr&&e.genau)));
  // im Ausland Ländercode statt deutschem Ländernamen, den kennt der Adressdienst dort nicht immer
  const wo=fern?{countrycodes:o[1].toLowerCase()}:{}, frage=fern?nr+' '+s.name:s.name+' '+nr;
  try{ l=passt(await online([frage.trim(),[s.plz,o[0]].filter(Boolean).join(' '),!fern&&landName(o[1])].filter(Boolean).join(', '),wo));
    if(!l.length&&(nr||s.plz)) l=passt(await online(`${s.name}, ${o[0]}`,wo));
    if(!l.length&&fern) l=passt(await online(s.name,{viewbox:[o[4]-.35,o[3]+.25,o[4]+.35,o[3]-.25].join(),bounded:1}));
    if(fern&&!l.some(e=>e.genau)) l.sort((a,b)=>km(a,o)-km(b,o)); }catch{ netz=false; }
  $('los').disabled=false; if(n!==such) return true; if(s.teil) l.sort((a,b)=>(grob(b.teil)===grob(s.teil))-(grob(a.teil)===grob(s.teil)));
  let e=l.find(x=>x.genau)||l[0]; if(!e&&s.lat) e={...s,strasse:s.name,teil:s.teil,stadt:o[0],nr:'',genau:false};
  if(!e) return netz?false:null;
  const teil=e.teil&&grob(e.teil)!==grob(o[0])&&grob(e.teil)!==grob(e.stadt)?e.teil:s.teil&&grob(s.teil)!==grob(o[0])?s.teil:'', str=LATEIN.test(e.strasse)?e.strasse:s.name;
  info(nr&&!e.genau?`Hausnummer ${nr} konnten wir nicht finden, das Haus steht deshalb in der Mitte der Straße.`:'');
  setze({feld:str+(nr?' '+nr:''),adresse:`${str}${nr?' '+nr:''}, ${o[0]}${teil?'-'+teil:''}`,strasse:e.strasse,lat:e.lat,lon:e.lon,z1:klein(teil||o[0]).slice(0,24),z2:teil?klein(o[0]).slice(0,24):'',motiv:motivFuer(teil||o[0],teil?o[0]:'',e.lat,o[1])}); return true; }

const stadtL=vorschlaege($('stadt'),$('stadtliste'),stadtSuche,nimmStadt);
const strL=vorschlaege($('adresse'),$('liste'),async q=>{ const o=await stadtFest(); if(!o) return []; const [t,nr]=zerlege(q,o[1]); st.ort=o; return (await strassen(o,t)).map(alsVorschlag(nr)); },e=>{ $('adresse').value=e.titel; $('adresse').blur(); zeigeStrasse(e.s,e.nr); });
$('stadt').addEventListener('focus',alleOrte,{once:true});
$('suche').onsubmit=async ev=>{ ev.preventDefault(); stadtL.zu(); strL.zu(); const q=$('adresse').value.trim(), alt=st.ort; $('los').disabled=true; info('Suche läuft …'); const o=await stadtFest(); $('los').disabled=false;
  if(o===null){ $('stadt').focus(); return info('Bitte zuerst eine Stadt eingeben.',1); } if(!o){ $('stadt').focus(); return info('Diese Stadt haben wir nicht gefunden. Bitte prüfe die Schreibweise.',1); }
  if(!q||o!==alt&&document.activeElement===$('stadt')){ return nimmStadt({ort:o}); } st.ort=o;
  const [t,nr]=zerlege(q,o[1]); let l=[]; try{ l=await strassen(o,t); }catch{} const g=l.find(s=>grob(s.name)===grob(t)), ok=await zeigeStrasse(g||{name:t},nr); if(ok) return;
  if(l.length){ $('adresse').focus(); strL.zeig(l.map(alsVorschlag(nr))); return info('Diese Schreibweise kennen wir nicht. Meintest du eine dieser Straßen?'); }
  if(ok===null&&ENG&&o[0]!=='Hamburg') return nurDemo();
  info(ok===null&&o[0]!=='Hamburg'?'Der Adressdienst ist gerade nicht erreichbar. Bitte versuche es später noch einmal.':`„${t}“ haben wir in ${o[0]} nicht gefunden. Bitte prüfe die Schreibweise${DACH[o[1]]?'':' oder nimm den Namen in Landessprache'}.`,1); };

// ---------- Sound ----------
let spielt=false;
function klangZeigen(){ document.querySelectorAll('.ffv [data-s]').forEach(b=>{ const an=b.dataset.s===st.sound; b.classList.toggle('an',an); b.classList.toggle('spielt',an&&spielt); b.setAttribute('aria-pressed',an); });
  $('hoeren').classList.toggle('spielt',spielt); $('hoeren').setAttribute('aria-label',spielt?'Sound stoppen':'Sound anhören'); $('hoertext').textContent=spielt?'Läuft: '+soundName():'Sound anhören'; }
Sound.melder(v=>{ spielt=v; klangZeigen(); });
const spiele=()=>Sound.spiele(st.sound).catch(()=>klang('Der Sound lässt sich hier nicht abspielen.',1));
const klang=(t,f)=>{ $('klanginfo').textContent=t; $('klanginfo').className='mut klein'+(f?' f':''); };
$('sounds').replaceChildren(...Object.entries(Sound.PACKS).map(([k,p])=>{ const b=document.createElement('button'),i=document.createElement('i'),t=document.createElement('span'),s=document.createElement('small'); b.type='button'; b.dataset.s=k; i.setAttribute('aria-hidden','true'); t.append(p.name); s.textContent=p.text; t.append(s); b.append(i,t);
  b.onclick=()=>{ if(spielt&&st.sound===k) return Sound.stopp(); st.sound=k; st.selbst=true; regler(false); spiele(); }; return b; }));
$('hoeren').onclick=()=>spielt?Sound.stopp():spiele();
async function nimmDatei(f){ if(!f) return; if(!/^(audio|video)\//.test(f.type)&&!/\.(mp3|m4a|wav|ogg|aac|flac|opus)$/i.test(f.name)) return klang('Das ist keine Audiodatei. Geeignet sind zum Beispiel MP3, M4A oder WAV.',1); if(f.size>30e6) return klang('Die Datei ist größer als 30 MB. Bitte nimm eine kürzere Aufnahme.',1);
  klang('Datei wird gelesen …'); try{ const d=await Sound.lade(f); st.datei=f.name; st.sound='eigen'; st.selbst=true; $('eigenname').textContent=f.name; $('eigendauer').textContent=d?`${Math.floor(d/60)}:${String(Math.round(d%60)).padStart(2,'0')} min`:''; $('eigen').hidden=false; $('ablage').hidden=true; klang('Die Datei bleibt in dieser Demo auf deinem Gerät.'); regler(false); klangZeigen(); }
  catch{ klang('Diese Datei lässt sich nicht abspielen. Versuche es mit MP3, M4A oder WAV.',1); } }
$('datei').onchange=e=>{ nimmDatei(e.target.files[0]); e.target.value=''; };
for(const t of['dragenter','dragover','dragleave','drop']) $('ablage').addEventListener(t,e=>{ e.preventDefault(); $('ablage').classList.toggle('an',t==='dragenter'||t==='dragover'); if(t==='drop') nimmDatei(e.dataTransfer.files[0]); });
$('eigenplay').onclick=()=>{ if(spielt&&st.sound==='eigen') return Sound.stopp(); st.sound='eigen'; regler(false); spiele(); };
$('eigenweg').onclick=()=>{ Sound.entferne(); $('eigen').hidden=true; $('ablage').hidden=false; st.datei=''; st.selbst=false; st.sound=Sound.VORSCHLAG[st.motiv]; klang(''); regler(false); klangZeigen(); };

// die Galerie zeigt immer den gewählten Stil
function galerieBild(id,k){ return `bsp/${id}${k==='game'?'':'-'+k}.webp`; }
function galerieStil(){ document.querySelectorAll('.ffv [data-id]').forEach(i=>{ const s=galerieBild(i.dataset.id,st.stil); if(i.getAttribute('src')!==s) i.src=s; }); }

// ---------- Einstellungen ----------
let warte; for(const z of['z1','z2']) $(z).oninput=e=>{ st[z]=e.target.value.trim().toLocaleLowerCase('de'); regler(false); clearTimeout(warte); warte=setTimeout(zeige,120); };
$('haus').onchange=e=>setze({haus:e.target.checked},false);
$('motive').replaceChildren(...Object.entries(MOTIVE).map(([k,m])=>{ const b=document.createElement('button'),c=document.createElement('canvas'); b.type='button'; b.dataset.m=k; c.width=240; c.height=160; const g=c.getContext('2d'),o=([x,y])=>[120+x*3.7,146-y*3.7];
  const p=(q,f)=>{ g.fillStyle=f; g.beginPath(); q.forEach((a,i)=>g[i?'lineTo':'moveTo'](...o(a))); g.closePath(); g.fill(); }; m.z({fl:q=>p(q,'#1c2024'),hell:q=>p(q,'#fdaa9f'),hellk(x,y,r){ g.fillStyle='#fdaa9f'; g.beginPath(); g.arc(...o([x,y]),r*3.7,0,7); g.fill(); },li(q,w){ g.strokeStyle='#1c2024'; g.lineWidth=w*3.7; g.beginPath(); q.forEach((a,i)=>g[i?'lineTo':'moveTo'](...o(a))); g.stroke(); }}); g.fillStyle='#1c2024'; g.fillRect(0,145,240,15);
  b.append(c,m.name); b.onclick=()=>setze({motiv:k},false); return b; }));
$('welten').replaceChildren(...Object.entries(WELT).map(([k,[n,...c]])=>{ const b=document.createElement('button'),i=document.createElement('i'); b.type='button'; b.dataset.p=k; i.style.background=`linear-gradient(90deg,${c[0]} 33%,${c[1]} 33% 67%,${c[2]} 67%)`; b.append(i,n); b.onclick=()=>setze({palette:k},false); return b; }));
$('stile').replaceChildren(...Object.entries(STIL).map(([k,s])=>{ const b=document.createElement('button'),i=document.createElement('img'),t=document.createElement('span'),m=document.createElement('small'); b.type='button'; b.dataset.stil=k; i.src=galerieBild('hamburg',k); i.alt=''; i.width=i.height=800; m.textContent=s.text; t.append(s.name,m); b.append(i,t); b.onclick=()=>setze({stil:k},false); return b; }));
$('ton').oninput=e=>{ st.ton=e.target.value; regler(false); if(st.ansicht==='3d'&&relief) Raum.zeige($('raum'),{rahmen:st.ton}); };
document.querySelectorAll('.ffv [data-a]').forEach(b=>b.onclick=()=>ansicht(b.dataset.a)); $('ansicht').hidden=!Raum.geht(); $('tonname').oninput=e=>{ st.tonname=e.target.value.trim(); regler(false); };
$('farben').replaceChildren(...Object.entries(FARBE).map(([k,[n,c]])=>{ const b=document.createElement('button'),i=document.createElement('i'); b.type='button'; b.dataset.f=k; i.style.background=c||'conic-gradient(#e5383b,#f6c344,#3f8e43,#00b1b7,#5e43b7,#e5383b)'; b.append(i,n); b.onclick=()=>setze({f:k},false); return b; }));
const alleAngaben=()=>({Adresse:st.adresse,Koordinaten:st.lat.toFixed(5)+', '+st.lon.toFixed(5),Kartenstil:stil().name,Ausschnitt:`${stil().meter/1000} × ${stil().meter/1000} km`.replaceAll('.',','),Schriftzug:[st.z1,st.z2].filter(Boolean).join(' / ')||'ohne',...(st.stil==='game'?{Motiv:MOTIVE[st.motiv].name,Kartenfarben:WELT[st.palette][0]}:{}),Sound:soundName(),Rahmen:rahmenName(),'Adresse markiert':st.haus?'ja':'nein'});
$('bestellen').onclick=()=>{ 
  // Für den Shop: ein Theme-Skript kann hier übernehmen (preventDefault) und die Angaben als Artikel-Eigenschaften in den Warenkorb legen
  const angaben=alleAngaben();
  if(!document.querySelector('.ffv').dispatchEvent(new CustomEvent('ffv:bestellen',{bubbles:true,cancelable:true,detail:angaben}))) return;
  $('text').value=['Rahmen mit Stadtkarte','',...Object.entries(angaben).map(([k,v])=>k+': '+v)].join('\n'); $('kopie').textContent='Kopieren'; $('dlg').showModal(); };
$('kopie').onclick=async()=>{ try{ await navigator.clipboard.writeText($('text').value); $('kopie').textContent='Kopiert'; }catch{ $('text').select(); $('kopie').textContent='Markiert, bitte kopieren'; } };
$('zu').onclick=()=>$('dlg').close();
// Rendering per Mail (detail.entwurf geht an render/auftrag.sh): im Shop übernimmt ein Skript das Ereignis ffv:rendering (Server rendert, Mail-System verschickt). Die Demo speichert und sendet nichts.
$('mailknopf').onclick=()=>{ $('mailform').hidden=false; $('mailfertig').hidden=true; $('maildlg').showModal(); };
$('mailform').onsubmit=e=>{ e.preventDefault(); const detail={mail:$('mail').value.trim(),werbung:$('werbung').checked,angaben:alleAngaben(),entwurf:Object.fromEntries(['stil','strasse','lat','lon','z1','z2','motiv','palette','haus','f','ton'].map(k=>[k,st[k]]))};
  const demo=document.querySelector('.ffv').dispatchEvent(new CustomEvent('ffv:rendering',{bubbles:true,cancelable:true,detail}));
  $('mailtext').textContent=demo?'So würde es weitergehen: Das Bild wird gerendert und kommt per Mail. In dieser Demo wurde nichts gespeichert und nichts verschickt.':'Danke! Dein Bild wird gerendert und kommt in Kürze per Mail.'; $('mail').value=''; $('werbung').checked=false; $('mailform').hidden=true; $('mailfertig').hidden=false; };
for(const k of['mailzu','mailzu2']) $(k).onclick=()=>$('maildlg').close();

// ---------- Beispiele ----------
$('gal').replaceChildren(...BEISPIELE.map(({id,teil,...b})=>{ const t=document.createElement('button'),r=document.createElement('div'),c=document.createElement('img'),s=document.createElement('span'),k=document.createElement('small'); t.type='button'; r.className='rahmen'; r.dataset.f=b.f; c.src=galerieBild(id,st.stil); c.dataset.id=id; c.alt=''; c.width=c.height=800; c.loading='lazy'; c.draggable=false; r.append(c); s.textContent=b.ort[0]; k.textContent=b.strasse; s.append(k); t.append(r,s);
  t.onclick=()=>{ setze({...b,feld:b.strasse}); info(''); document.querySelector('.ffv').scrollIntoView({behavior:sanft()}); }; return t; }));
const sanft=()=>matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth', band=$('gal');
const blaettern=r=>band.scrollBy({left:r*(band.clientWidth+32),behavior:sanft()}), enden=()=>{ $('zurueck').disabled=band.scrollLeft<8; $('weiter').disabled=band.scrollLeft>band.scrollWidth-band.clientWidth-8; };
$('zurueck').onclick=()=>blaettern(-1); $('weiter').onclick=()=>blaettern(1); band.addEventListener('scroll',enden,{passive:true}); new ResizeObserver(enden).observe(band);
async function start(d){ if(d&&d.adresse&&Array.isArray(d.ort)&&MOTIVE[d.motiv]&&FARBE[d.f]) st={...st,...d,palette:WELT[d.palette]?d.palette:'neon',stil:STIL[d.stil]?d.stil:'game',...(d.sound==='eigen'||!Sound.PACKS[d.sound]?{sound:Sound.VORSCHLAG[d.motiv],selbst:false,datei:''}:{})}; if(st.ansicht!=='3d'||!Raum.geht()) st.ansicht='vorn'; regler(); klangZeigen(); ansicht(st.ansicht); await zeige(); }
const hot=window.claude?.hot; hot?.snapshot?.(()=>st); hot?.ready?hot.ready(start):start(hot?.data);
}
