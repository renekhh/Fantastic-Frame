// Zeichnet die Galeriebilder bsp/*.webp mit derselben Kartenlogik wie die Seite (Playwright nötig).
// Aufruf: python3 -m http.server 8770 (in viertel/), dann node tools/beispiele_zeichnen.js [Adresse] [id …]
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),ziel=path.join(__dirname,'../bsp');
(async()=>{ const b=await chromium.launch(), p=await b.newPage(); await p.goto(process.argv[2]||'http://localhost:8770/'); fs.mkdirSync(ziel,{recursive:true}); const nur=process.argv.slice(3);
  for(const id of await p.evaluate(()=>BEISPIELE.map(b=>b.id))){ if(nur.length&&!nur.includes(id)) continue; const [d,ok]=await p.evaluate(async id=>{ const o={...BEISPIELE.find(b=>b.id===id),meter:3000,haus:true}, c=document.createElement('canvas'); c.width=c.height=800; const g=await Karte.grund(1600,o), v=document.createElement('canvas'); v.width=v.height=1600; Karte.beschriften(v,g,o); const x=c.getContext('2d'); x.imageSmoothingQuality='high'; x.drawImage(v,0,0,800,800); return [c.toDataURL('image/webp',.8).split(',')[1],g.strasse]; },id);
    fs.writeFileSync(path.join(ziel,id+'.webp'),Buffer.from(d,'base64')); console.log(id,Math.round(d.length*.75/1024)+' KB',ok?'':'Straße nicht in den Kartendaten'); }
  await b.close(); })();
