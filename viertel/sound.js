// Soundpacks als Platzhalter, komplett selbst erzeugt (Web Audio), also ohne fremde Aufnahmen oder GEMA-Werke.
{
const sek=9;
const rauschen=c=>{ const b=c.createBuffer(1,c.sampleRate*sek,c.sampleRate), d=b.getChannelData(0); let z=7; for(let i=0;i<d.length;i++){ z=(z*16807)%2147483647; d[i]=z/1073741823.5-1; } const s=c.createBufferSource(); s.buffer=b; return s; };
const huelle=(c,ziel,punkte)=>{ const g=c.createGain(); g.gain.setValueAtTime(0,0); punkte.forEach(([t,v])=>g.gain.linearRampToValueAtTime(v,t)); g.connect(ziel); return g; };
const ton=(c,ziel,f,t,d,v,form='sine',an=.01,f2)=>{ const o=c.createOscillator(), g=c.createGain(); o.type=form; o.frequency.setValueAtTime(f,t); if(f2) o.frequency.exponentialRampToValueAtTime(f2,t+d); g.gain.setValueAtTime(0,t); g.gain.linearRampToValueAtTime(v,t+an); g.gain.exponentialRampToValueAtTime(.0001,t+d); o.connect(g).connect(ziel); o.start(t); o.stop(t+d+.05); return o; };
const filter=(c,ziel,art,f,q=.7)=>{ const n=c.createBiquadFilter(); n.type=art; n.frequency.value=f; n.Q.value=q; n.connect(ziel); return n; };
const wellen=(c,z,v,tief=700)=>{ const s=rauschen(c); s.connect(filter(c,huelle(c,z,[[.6,v*.35],[2.2,v],[3.8,v*.3],[5.6,v],[7.4,v*.3],[9,0]]),'lowpass',tief)); s.start(); };
const horn=(c,z,t,d,f,v)=>{ const g=huelle(c,z,[[t,0],[t+.25,v],[t+d-.4,v*.9],[t+d,0]]), l=filter(c,g,'lowpass',520); [1,1.006,1.5,2.01].forEach((m,i)=>{ const o=c.createOscillator(); o.type='sawtooth'; o.frequency.value=f*m; const a=c.createGain(); a.gain.value=[.5,.4,.2,.12][i]; o.connect(a).connect(l); o.start(t); o.stop(t+d+.1); }); };
const moewe=(c,z,t,v)=>{ for(let i=0;i<4;i++){ const o=ton(c,filter(c,z,'bandpass',2000,1.2),1050-i*25,t+i*.27,.24,v*(1-i*.17),'sawtooth',.03); o.frequency.setValueAtTime(1050,t+i*.27); o.frequency.linearRampToValueAtTime(1650-i*60,t+i*.27+.07); o.frequency.linearRampToValueAtTime(900,t+i*.27+.24); } };
const glocke=(c,z,f,t,v)=>[[.5,.5,5],[1,1,3.8],[1.19,.55,2.6],[1.5,.4,2.2],[2,.6,1.7],[2.74,.25,1],[4.1,.12,.5]].forEach(([m,a,d])=>ton(c,z,f*m,t,d,v*a,'sine',.004));
const PACKS={
 hafen:{name:'Hafen',text:'Schiffshorn, Wasser, Möwen',bau(c,z){ wellen(c,z,.3,480); horn(c,z,.7,2.3,87,.5); horn(c,z,3.7,1.3,87,.42); moewe(c,z,5.9,.09); moewe(c,z,7.3,.05); }},
 kueste:{name:'Meer',text:'Brandung und Möwen',bau(c,z){ wellen(c,z,.75,1300); moewe(c,z,1,.09); moewe(c,z,3.9,.13); moewe(c,z,6.6,.06); }},
 glocken:{name:'Altstadt',text:'Kirchturmglocken',bau(c,z){ [[294,.2],[233,1.35],[294,2.5],[196,3.65],[294,4.8],[233,5.95]].forEach(([f,t])=>glocke(c,z,f,t,.2)); }},
 bahn:{name:'Unterwegs',text:'Zug auf Schienen',bau(c,z){ const s=rauschen(c); s.connect(filter(c,huelle(c,z,[[1.5,.3],[7.5,.3],[9,0]]),'lowpass',260)); s.start(); const k=rauschen(c), g=c.createGain(); g.gain.value=0; k.connect(filter(c,g,'bandpass',850,1.4)); g.connect(z); for(let t=.6;t<8.2;t+=1.05) [0,.13,.52,.65].forEach((d,i)=>{ const a=t+d; g.gain.setValueAtTime(i%2?.45:.7,a); g.gain.exponentialRampToValueAtTime(.001,a+.09); ton(c,z,95,a,.09,.3); }); k.start(); [[659,0],[523,.32]].forEach(([f,t])=>ton(c,z,f,t+.05,.7,.13,'triangle')); }},
 natur:{name:'Morgen im Park',text:'Vögel und Wind',bau(c,z){ const s=rauschen(c); s.connect(filter(c,huelle(c,z,[[1,.07],[4,.13],[7,.06],[9,0]]),'bandpass',600,.5)); s.start(); [[.4,2900,5],[1.9,3700,8],[3.3,2500,4],[4.4,3100,6],[5.9,3900,9],[7.3,2700,5]].forEach(([t,f,n],k)=>{ for(let i=0;i<n;i++) ton(c,z,f*(1+(i%3)*.09),t+i*(k%2?.085:.15),k%2?.07:.13,.09,'sine',.012,f*(k%2?1.35:.8)); }); }},
 retro:{name:'80er',text:'Synthesizer, retro',bau(c,z){ const s=60/104/2, A=[[57,60,64,69],[53,57,60,65],[48,55,60,64],[55,59,62,67]], hz=m=>440*2**((m-69)/12), l=filter(c,z,'lowpass',2100); A.forEach((a,i)=>{ const t=i*4*s; for(let k=0;k<4;k++){ ton(c,l,hz(a[0]-12),t+k*s,s*.9,.2,'sawtooth'); ton(c,l,hz(a[[0,2,3,1][k]]+12),t+k*s,s*1.6,.12,'square'); } a.forEach(m=>ton(c,filter(c,z,'lowpass',900),hz(m),t,4*s*1.1,.06,'sawtooth',.12)); [0,2].forEach(k=>ton(c,z,150,t+k*s,.22,.55,'sine',.003,42)); }); }}
};
const VORSCHLAG={fabrik:'hafen',hafen:'hafen',kirche:'glocken',skyline:'bahn',leuchtturm:'kueste',berge:'natur',strand:'kueste',kuppeln:'natur',pagode:'natur',tempel:'natur',bruecke:'hafen',windmuehle:'natur'};
let ctx=null, quelle=null, audio=null, url='', melde=()=>{}; const fertig={};
async function rendere(k){ if(fertig[k]) return fertig[k]; const c=new OfflineAudioContext(1,44100*sek,44100), g=c.createGain(); PACKS[k].bau(c,g); g.connect(c.destination); const b=await c.startRendering(), d=b.getChannelData(0); let m=.001; for(const v of d) m=Math.max(m,Math.abs(v)); for(let i=0;i<d.length;i++) d[i]*=.75/m*Math.min(1,(d.length-i)/8000); return fertig[k]=b; }
let lauf=0;
function stopp(){ lauf++; if(quelle){ quelle.onended=null; try{ quelle.stop(); }catch{} quelle=null; } if(audio) audio.pause(); melde(false); }
async function spiele(k){ stopp(); const n=lauf; melde(true);
  try{ if(k==='eigen'){ audio.currentTime=0; audio.onended=stopp; await audio.play(); return; }
    ctx||=new (window.AudioContext||window.webkitAudioContext)(); if(ctx.state==='suspended') await ctx.resume(); const b=await rendere(k); if(n!==lauf) return; quelle=ctx.createBufferSource(); quelle.buffer=b; quelle.connect(ctx.destination); quelle.onended=stopp; quelle.start(); }
  catch(e){ if(n===lauf) stopp(); throw e; } }
const lade=f=>new Promise((ja,nein)=>{ stopp(); const u=URL.createObjectURL(f), a=new Audio(); a.preload='metadata'; const weg=()=>{ URL.revokeObjectURL(u); nein(Error('unlesbar')); }, uhr=setTimeout(weg,10000);
  a.onloadedmetadata=()=>{ clearTimeout(uhr); if(url) URL.revokeObjectURL(url); url=u; audio=a; ja(Number.isFinite(a.duration)?a.duration:0); }; a.onerror=()=>{ clearTimeout(uhr); weg(); }; a.src=u; });
window.Sound={PACKS,VORSCHLAG,spiele,stopp,lade,rendere,entferne(){ stopp(); if(url) URL.revokeObjectURL(url); url=''; audio=null; },melder:f=>melde=f};
}
