// Baut aus index.html eine einzige Datei, die ohne Server und ohne Internet läuft (Karten, Rahmen, three.js, Manifold und Schrift stecken drin).
// Aufruf: node tools/einzeldatei.js ORDNER_MIT_node_modules [ziel.html]
// Vorher dort: npm i three@0.170.0 esbuild@0.24.0 @fontsource/barlow @fontsource/barlow-semi-condensed
const fs=require('fs'),path=require('path'),zlib=require('zlib'); const [,,nm,ziel]=process.argv, W=path.join(__dirname,'..'), N=path.resolve(nm,'node_modules'), aus=ziel||path.join(W,'cityframe-hamburg-lokal.html');
const {buildSync}=require(path.join(N,'esbuild')); let s=fs.readFileSync(path.join(W,'index.html'),'utf8'); const b64=(p,z)=>{ const b=fs.readFileSync(p); return (z?zlib.gzipSync(b,{level:9}):b).toString('base64'); };
const ersetze=(t,a,z)=>{ if(t.split(a).length!==2) throw Error('nicht eindeutig: '+a); return t.replace(a,()=>z); };
const m=s.match(/<script type="module">([\s\S]*?)<\/script>/); let js=m[1];
js=ersetze(js,'await mod.default()',"await mod.default({wasmBinary:await window.__datei('lib/manifold.wasm').then(r=>r.arrayBuffer())})");
js=buildSync({stdin:{contents:js,resolveDir:W,loader:'js'},bundle:true,format:'esm',minify:true,charset:'utf8',write:false,nodePaths:[N],external:['module','fs','path','url'],legalComments:'none',define:{'import.meta.url':'"https://localhost/lokal.js"'}}).outputFiles[0].text.replace(/<\/script/gi,'<\\/script');
const daten=Object.fromEntries([...fs.readdirSync(W).filter(f=>f.endsWith('.json')),'lib/manifold.wasm'].map(f=>[f,b64(path.join(W,f),true)]));
const vor=`<script>{const D=${JSON.stringify(daten)},alt=window.fetch.bind(window);
window.__datei=async n=>{const b=Uint8Array.from(atob(D[n]),c=>c.charCodeAt(0));return new Response(new Response(b).body.pipeThrough(new DecompressionStream('gzip')))};
window.fetch=(u,o)=>typeof u==='string'&&D[u]?window.__datei(u):alt(u,o);}</script>`;
const schrift=[['Barlow','barlow',400],['Barlow','barlow',500],['Barlow','barlow',600],['Barlow Semi Condensed','barlow-semi-condensed',500],['Barlow Semi Condensed','barlow-semi-condensed',700]].map(([f,d,w])=>`@font-face{font-family:"${f}";font-weight:${w};src:url(data:font/woff2;base64,${b64(path.join(N,'@fontsource',d,'files',`${d}-latin-${w}-normal.woff2`))}) format("woff2")}`).join('\n');
s=s.replace(m[0],()=>vor+'\n<script type="module">'+js+'</script>').replace(/<script type="importmap">[\s\S]*?<\/script>\n?/,'').replace(/<link[^>]*fonts\.g[^>]*>\n?/g,'').replace('<style>',()=>'<style>\n'+schrift);
fs.writeFileSync(aus,s); console.log(aus,(s.length/1048576).toFixed(1)+' MB');
