// Zweiter Kartenstil „Retro-Adventure“: dieselben Kartendaten als 16-Bit-Kachelkarte mit eigenen Figuren. Gleiche Schnittstelle wie Karte (grund, beschriften).
// 96 × 96 Kacheln zu 6 × 6 Punkten, ein Punkt ist 0,39 mm, sieben Farben, Höhen in 0,4-mm-Stufen. Braucht karte.js.
{
const N=96, T=6, P=N*T, HMAX=48, METER=1700, VOR=18;       // VOR: so viele Kacheln darf der Ausschnitt zum Wasser rücken
const FARBEN=['#20382c','#5fb64a','#e2c078','#855632','#4a7fbd','#c3cdd3','#b23c2c'], [D,G,S,B,W,H,R]=[0,1,2,3,4,5,6], ZEICHEN='DGSBWHR';
const canvas=n=>{ const c=document.createElement('canvas'); c.width=c.height=n; return c; };
function zufall(a){ return ()=>{ a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; }
// zusammenhängende Gebiete (4er-Nachbarschaft) unter der Mindestgröße entfernen
function gross(m,min,n=N){ const o=new Uint8Array(m.length), da=new Uint8Array(m.length); for(let s=0;s<m.length;s++){ if(!m[s]||da[s]) continue; const l=[s]; da[s]=1; for(let i=0;i<l.length;i++){ const q=l[i],x=q%n; for(const r of[x>0?q-1:-1,x<n-1?q+1:-1,q-n,q+n]) if(r>=0&&r<m.length&&m[r]&&!da[r]){ da[r]=1; l.push(r); } } if(l.length>=min) for(const q of l) o[q]=1; } return o; }
// Abstand zum nächsten Punkt mit m=0; schach: Diagonale zählt 1, sonst 2
function abstand(m,n,schach){ const d=new Uint16Array(m.length).fill(9999), dg=schach?1:2, g=(x,y)=>x<0||y<0||x>=n||y>=n?9999:d[y*n+x];
  for(let i=0;i<m.length;i++) if(!m[i]) d[i]=0;
  for(let y=0;y<n;y++) for(let x=0;x<n;x++) d[y*n+x]=Math.min(d[y*n+x],g(x-1,y)+1,g(x,y-1)+1,g(x-1,y-1)+dg,g(x+1,y-1)+dg);
  for(let y=n-1;y>=0;y--) for(let x=n-1;x>=0;x--) d[y*n+x]=Math.min(d[y*n+x],g(x+1,y)+1,g(x,y+1)+1,g(x+1,y+1)+dg,g(x-1,y+1)+dg); return d; }

async function grund(_,o){
  const rand=VOR/N, {alle,pr}=await Karte.daten({...o,meter:METER},rand), r=zufall(Math.round(o.lat*1e4)*31+Math.round(o.lon*1e4)|0), wahl=l=>l[Math.floor(r()*l.length)];
  const art=f=>f.p.class||'';
  // Anteil einer Flächenart je Kachel; (ox,oy) verschiebt den Ausschnitt in Kacheln
  const anteil=(fs,n,ox,oy)=>{ const U=8, c=canvas(n*U).getContext('2d',{willReadFrequently:true}), k=N*U; for(const f of fs){ if(f.t!==3) continue; c.beginPath(); for(const l of f.g){ l.forEach((q,i)=>{ const [a,b]=pr(q); c[i?'lineTo':'moveTo'](a*k-ox*U,b*k-oy*U); }); c.closePath(); } c.fill(); }
    const d=c.getImageData(0,0,n*U,n*U).data, a=new Float32Array(n*n); for(let y=0;y<n*U;y++) for(let x=0;x<n*U;x++) a[(y/U|0)*n+(x/U|0)]+=d[(y*n*U+x)*4+3]/255/U/U; return a; };
  const nassF=alle('water').filter(f=>f.p.brunnel!=='tunnel'&&art(f)!=='swimming_pool');
  // Liegt Wasser knapp außerhalb, rückt der Ausschnitt ein Stück dorthin
  let ox=0, oy=0; { const n=N+2*VOR, w=anteil(nassF,n,-VOR,-VOR), s=new Float64Array((n+1)*(n+1)); for(let y=0;y<n;y++) for(let x=0;x<n;x++) s[(y+1)*(n+1)+x+1]=w[y*n+x]+s[y*(n+1)+x+1]+s[(y+1)*(n+1)+x]-s[y*(n+1)+x];
    let best=-1; for(let b=-VOR;b<=VOR;b++) for(let a=-VOR;a<=VOR;a++){ const x=a+VOR,y=b+VOR, q=(s[(y+N)*(n+1)+x+N]-s[y*(n+1)+x+N]-s[(y+N)*(n+1)+x]+s[y*(n+1)+x])/N/N, v=Math.min(q,.15)-Math.hypot(a,b)/VOR*.05; if(v>best+1e-9){ best=v; ox=a; oy=b; } } }
  const ant=fs=>anteil(fs,N,ox,oy), M=f=>Uint8Array.from({length:N*N},(_,i)=>f(i)?1:0), an=(m,x,y)=>x>=0&&y>=0&&x<N&&y<N&&m[y*N+x];
  const linie=fs=>{ const m=new Uint8Array(N*N); for(const f of fs) if(f.t===2) for(const l of f.g) for(let i=1;i<l.length;i++){ let [[x,y],[u,v]]=[l[i-1],l[i]].map(q=>pr(q).map((a,j)=>Math.floor(a*N)-(j?oy:ox))); if(Math.max(x,u)<0||Math.max(y,v)<0||Math.min(x,u)>=N||Math.min(y,v)>=N) continue;
    for(;;){ if(x>=0&&y>=0&&x<N&&y<N) m[y*N+x]=1; if(x===u&&y===v) break; const dx=u-x,dy=v-y; if(Math.abs(dx)>=Math.abs(dy)) x+=Math.sign(dx); else y+=Math.sign(dy); } } return m; };
  // ---------- Gelände je Kachel ----------
  const wa=ant(nassF); let nass=gross(M(i=>wa[i]>.45),4); { const t=gross(M(i=>!nass[i]),10); nass=M(i=>!t[i]); }
  const wege=alle('transportation').filter(f=>f.p.brunnel!=='tunnel'), von=(...k)=>wege.filter(f=>k.includes(art(f)));
  let haupt=linie(von('motorway','trunk','primary','secondary','tertiary')), neben=linie(von('minor')); haupt=M(i=>haupt[i]&&!nass[i]); neben=M(i=>neben[i]&&!nass[i]&&!haupt[i]);
  const lu=alle('landuse'), lc=alle('landcover'), gl=ant(lu.filter(f=>art(f)==='railway')), gs=linie(wege.filter(f=>['rail','transit'].includes(art(f))&&!f.p.service)); let weg=M(i=>haupt[i]||neben[i]);
  const bahn=gross(M(i=>(gs[i]||gl[i]>.5)&&!nass[i]&&!weg[i]),6);
  // doppelt geführte Nebenstraßen ausdünnen, einzelne eingeschlossene Kacheln zum Weg nehmen
  for(let y=0;y<N-1;y++) for(let x=0;x<N-1;x++) if(an(weg,x,y)&&an(weg,x+1,y)&&an(weg,x,y+1)&&an(weg,x+1,y+1)) for(const [a,b] of[[0,0],[1,0],[0,1],[1,1]]){ const i=(y+b)*N+x+a; if(neben[i]&&[[0,1],[1,0],[0,-1],[-1,0]].filter(([p,q])=>an(weg,x+a+p,y+b+q)).length===2){ neben[i]=weg[i]=0; break; } }
  { const t=gross(M(i=>!weg[i]),2); weg=M(i=>weg[i]||!t[i]&&!nass[i]); }
  let eigen=new Uint8Array(N*N); if(o.strasse){ const s=Karte.norm(o.strasse), e=linie(alle('transportation_name').filter(f=>['name','name:latin','name_en','name_de'].some(k=>f.p[k]&&Karte.norm(f.p[k])===s))); eigen=M(i=>e[i]&&weg[i]); }
  const bau=ant(alle('building')), wald=ant(lc.filter(f=>art(f)==='wood')), gruen=ant([...lc.filter(f=>['grass','wood'].includes(art(f))),...lu.filter(f=>['cemetery','recreation_ground'].includes(art(f))),...alle('park')]), platz=ant([...lu.filter(f=>art(f)==='pitch'),...lc.filter(f=>art(f)==='farmland')]), strand=ant(lc.filter(f=>art(f)==='sand'));
  // Fluss oder Meer: abseits des Ufers liegt das Land eine Stufe höher
  const fluss=gross(nass,120), fern=fluss.some(v=>v)?abstand(M(i=>!fluss[i]),N):null, oben=fern?gross(M(i=>fern[i]>=8&&!nass[i]),60):new Uint8Array(N*N);
  // ---------- Bildpunkte: F Farbe, Z Höhe in mm, Zb Höhe des Bodens ----------
  const F=new Uint8Array(P*P).fill(G), Z=new Float32Array(P*P), k6=(m,x,y)=>m[(y/T|0)*N+(x/T|0)], punkt=m=>{ const p=new Uint8Array(P*P); for(let y=0;y<P;y++) for(let x=0;x<P;x++) p[y*P+x]=k6(m,x,y); return p; };
  const jeder=f=>{ for(let y=0,i=0;y<P;y++) for(let x=0;x<P;x++,i++) f(i,x,y); }, op=punkt(oben), np=punkt(nass), wd=abstand(punkt(weg),P,1), hp=punkt(haupt), ep=punkt(eigen), bp=punkt(bahn);
  jeder(i=>Z[i]=op[i]?3.2:2); const Zb=Z.slice();
  // Sandflecken, Halme, Blumen
  { const f=new Float32Array(N*N), z=Float32Array.from({length:N*N},r); for(let y=0;y<N;y++) for(let x=0;x<N;x++){ let s=0,g=0; for(let b=-2;b<=2;b++) for(let a=-2;a<=2;a++) if(x+a>=0&&y+b>=0&&x+a<N&&y+b<N){ const w=Math.exp(-(a*a+b*b)/4.5); s+=w*z[(y+b)*N+x+a]; g+=w; } f[y*N+x]=s/g; } const g=[...f].sort((a,b)=>a-b)[N*N*.88|0], d=abstand(punkt(M(i=>f[i]>g)),P); jeder(i=>{ if(d[i]>1&&r()>.05) F[i]=S; });
    for(let n=0;n<700;n++){ const i=(1+(r()*(P-4)|0))*P+1+(r()*(P-4)|0), c=r()<.7?D:H; F[i]=F[i+P]=c; } }
  // Wasser, Wellen, Felskante
  jeder(i=>{ if(np[i]){ F[i]=W; Z[i]=.8; } }); const zuW=abstand(np.map(v=>v?0:1),P,1), tief=abstand(np,P,1); let zahl=0; for(const v of nass) zahl+=v;
  for(let n=0;n<zahl*.75;n++){ const x=4+(r()*(P-12)|0), y=3+(r()*(P-8)|0); if(tief[y*P+x+2]<6) continue; let frei=1; for(let b=-2;b<4&&frei;b++) for(let a=-3;a<9;a++) if(F[(y+b)*P+x+a]===H) frei=0; if(frei) for(const [a,b] of[[0,0],[1,0],[2,0],[3,1],[4,1]]){ F[(y+b)*P+x+a]=H; Z[(y+b)*P+x+a]=1.2; } }
  const hang=abstand(op,P,1);
  jeder(i=>{ const d=zuW[i], h=hang[i]; if(np[i]) return; if(d<=1){ F[i]=D; Z[i]=1.6; } else if(d<=4&&d<9999){ F[i]=B; Z[i]=3.2; } else if(d===5) F[i]=D; if(op[i]&&h<9999){ if(h===1) F[i]=D; else if(h<=4){ F[i]=B; Z[i]=4.4; } else if(h===5) F[i]=D; } });
  jeder((i,x,y)=>{ if(!np[i]&&k6(strand,x,y)>.3){ F[i]=S; Z[i]=Zb[i]; } });
  // Wege mit Kante, die eigene Straße aus hellem Stein, Treppen durch den Hang
  const istWeg=i=>!np[i]&&(hp[i]||wd[i]>1); jeder((i,x,y)=>{ if(np[i]) return; if(istWeg(i)){ const treppe=op[i]&&hang[i]<=6; F[i]=ep[i]?(y%3===2&&(x+(y/3|0)%2*2)%4===0||0?B:H):treppe&&y%2===0?H:S; Z[i]=treppe?2.8:Zb[i]-.4; } else for(let b=-1;b<2;b++) for(let a=-1;a<2;a++){ const u=x+a,v=y+b; if(u>=0&&v>=0&&u<P&&v<P&&istWeg(v*P+u)){ F[i]=B; return; } } });
  // Bahn: Schotter mit Schwellen
  const bd=abstand(bp.map(v=>v?0:1),P,1); jeder((i,x,y)=>{ if(bp[i]){ F[i]=y%3===0&&x%6>0&&x%6<5?H:B; Z[i]=Zb[i]+.4; } else if(bd[i]===1&&!np[i]&&!istWeg(i)) F[i]=D; });
  // ---------- Figuren ----------
  const setze=(x,y,b,h,f,z)=>{ for(let j=0;j<h;j++) for(let i=0;i<b;i++){ const u=x+i,v=y+j,c=f(i,j); if(c==null||u<0||v<0||u>=P||v>=P) continue; F[v*P+u]=c; Z[v*P+u]=Zb[v*P+u]+z(i,j); } }, bild=t=>(i,j)=>t[j][i]==='.'?null:ZEICHEN.indexOf(t[j][i]);
  const BAUM=['...DDDDDD...','..DGGGGGGD..','.DGGGGGGGGD.','DGGGDGGGGGGD','DGGGGGGDGGGD','DGGDGGGGGGGD','DDGGGGDGGGDD','.DDGGGGGGDD.','..DDDDDDDD..','....DBBD....','....DBBD....','............'], BUSCH=['.DDDD.','DGGGGD','DGDGGD','DGGGDD','DDDDDD','.DDDD.'];
  const baum=(x,y)=>setze(x*T,y*T,12,12,bild(BAUM),(i,j)=>{ const q=Math.hypot(i-5.5,j-4); return j>8?.8:q<2.4?4:q<4.3?3.2:2.4; }), busch=(x,y)=>setze(x*T,y*T,6,6,bild(BUSCH),(i,j)=>i>0&&i<5&&j>0&&j<4?2:1.2);
  function haus(x,y,w,h,f){ const b=w*T-1, l=h*T-1, a=l-4, m=a/2, mi=b>>1, rd=(i,j)=>i===0||j===0||i===b-1||j===l-1;   // Dach mit First, davor die Fassade mit Tür
    setze(x*T,y*T,b,l,(i,j)=>rd(i,j)||j===a-1?D:j<a?(j===Math.floor(m)?(f===S?B:S):f===H&&i%4===2&&j%3===0?D:f):Math.abs(i-mi)<2&&j>a?B:i%5===2&&j===a+1&&b>9?D:S,(i,j)=>rd(i,j)?.4:j<a?Math.round((3.2+1.6*(1-Math.abs(j+.5-m)/m))/.4)*.4:2); }
  function burg(x,y,w,h){ const b=w*T,l=h*T,p=b/2; setze(x*T,y*T,b,l,(i,j)=>{ const tor=j>=l-6&&Math.abs(i+.5-p)<3; if(tor) return S; if(i===0||j===0||i===b-1||j===l-1) return D; const u=Math.min(i,b-1-i),v=Math.min(j,l-1-j); if(u<10&&v<10) return u===9||v===9?D:u>2&&u<7&&v>2&&v<7?R:H; if(Math.abs(i+.5-p)<11&&j<20) return j<15?(j===14||Math.abs(i+.5-p)>10?D:j===7?S:R):j===19?D:Math.abs(i+.5-p)<2?B:H; return u<5||v<5?H:u===5||v===5?D:S; },
    (i,j)=>{ if(j>=l-6&&Math.abs(i+.5-p)<3||i===0||j===0||i===b-1||j===l-1) return .4; const u=Math.min(i,b-1-i),v=Math.min(j,l-1-j); if(u<10&&v<10) return u>2&&u<7&&v>2&&v<7?8.8:6.8; if(Math.abs(i+.5-p)<11&&j<20) return j<15?(Math.abs(j-7)<3?7.2:6.4):4.4; return u<6||v<6?((i+j)%4<2&&(u===1||v===1)?5.2:4.4):.8; }); }
  const ud=abstand(M(i=>!nass[i]),N,1), od=abstand(oben,N,1), frei=M(i=>!nass[i]&&!weg[i]&&!bahn[i]&&ud[i]>1&&!(oben[i]&&od[i]<=1)), fx=N/2-ox, fy=N/2-oy;   // (fx,fy): die Adresse
  const summe=(m,x,y,w,h)=>{ let s=0; for(let b=0;b<h;b++) for(let a=0;a<w;a++) s+=m[(y+b)*N+x+a]; return s; }, belege=(x,y,w,h)=>{ for(let b=0;b<h;b++) for(let a=0;a<w;a++) frei[(y+b)*N+x+a]=0; };
  // Burg: dort, wo am meisten zusammenhängend bebaut ist, mit etwas Abstand zu Rand und Adresse
  let schloss=null; for(const [w,h] of[[9,7],[8,6],[7,6]]){ let best=.45*w*h; for(let y=3;y<N-h-3;y++) for(let x=3;x<N-w-3;x++) if(Math.hypot(x+w/2-fx,y+h/2-fy)>12&&summe(frei,x,y,w,h)===w*h){ const v=summe(bau,x,y,w,h); if(v>best){ best=v; schloss=[x,y,w,h]; } } if(schloss) break; }
  if(schloss){ belege(...schloss); burg(...schloss); }
  const haeuser=[]; for(const [w,h,min,t] of[[5,4,.68,[H]],[4,3,.66,[H,H,R]],[3,3,.5,[R,R,R,B]],[3,2,.46,[R,R,R,B,H]],[2,3,.46,[R,R,B]],[2,2,.34,[R,R,R,R,B,H]]]) for(let y=0;y<=N-h;y++) for(let x=0;x<=N-w;x++) if(frei[y*N+x]&&summe(frei,x,y,w,h)===w*h&&summe(bau,x,y,w,h)>=min*w*h){ belege(x,y,w,h); haeuser.push([x,y,w,h,wahl(t)]); }
  for(let y=0;y<N;y++) for(let x=0;x<N;x++){ const i=y*N+x; if(frei[i]&&platz[i]>.45){ setze(x*T,y*T,T,T,(a,b)=>b%3?B:S,(a,b)=>b%3?.4:0); frei[i]=0; } }   // Felder
  for(let y=0;y<N-1;y++) for(let x=0;x<N-1;x++) if(gruen[y*N+x]>.4&&summe(frei,x,y,2,2)===4&&summe(gruen,x,y,2,2)>1.6&&(summe(wald,x,y,2,2)>1.6||r()<.5)){ baum(x,y); belege(x,y,2,2); }
  for(let y=0;y<N;y++) for(let x=0;x<N;x++) if(frei[y*N+x]&&r()<(gruen[y*N+x]>.4?.5:.2)) busch(x,y);
  haeuser.sort((a,b)=>a[1]-b[1]).forEach(h=>haus(...h));
  let hoechst=0; for(const z of Z) hoechst=Math.max(hoechst,z); return {F,Z,Zb,np,schloss,fahne:[fx*T,fy*T],hoechst:Math.max(hoechst,12.4),strasse:eigen.some(v=>v),haeuser:haeuser.length,wasser:zahl/N/N}; }

// ---------- Schild und Fahne ----------
// Pixelschrift 5 × 7, je Zeile eine Ziffer zur Basis 32
const SCHRIFT={A:'ehhvhhh',B:'uhhuhhu',C:'ehggghe',D:'uhhhhhu',E:'vgguggv',F:'vgguggg',G:'ehgnhhe',H:'hhhvhhh',I:'e44444e',J:'72222ic',K:'hikokih',L:'ggggggv',M:'hrllhhh',N:'hppljjh',O:'ehhhhhe',P:'uhhuggg',Q:'ehhhlid',R:'uhhukih',S:'fgge11u',T:'v444444',U:'hhhhhhe',V:'hhhhha4',W:'hhhllrh',X:'hha4ahh',Y:'hha4444',Z:'v1248gv',Ä:'a0ehvhh',Ö:'a0ehhhe',Ü:'a0hhhhe',0:'ehjlphe',1:'4c4444e',2:'eh1248v',3:'eh161he',4:'26aiv22',5:'vgu11he',6:'68guhhe',7:'v124444',8:'ehhehhe',9:'ehhf12c','-':'000e000','.':'00000cc',',':'0000448',"'":'4400000','’':'4400000','/':'11248gg','&':'ciiclid',' ':'0000000'};
const text=s=>[...(s||'').toUpperCase().replace(/Æ/g,'AE').replace(/Œ/g,'OE').replace(/Ø/g,'O').replace(/Ł/g,'L').replace(/Đ/g,'D')].map(c=>SCHRIFT[c]?c:(c=>SCHRIFT[c]?c:' ')(c.normalize('NFD')[0])).join('').trim();
function beschriften(ziel,g,o,hoehe){ const F=g.F.slice(), Z=g.Z.slice(), {np,Zb,schloss}=g, [fx,fy]=g.fahne, kasten=(x,y,w,h,f,z)=>{ for(let b=Math.max(0,y);b<Math.min(P,y+h);b++) for(let a=Math.max(0,x);a<Math.min(P,x+w);a++){ F[b*P+a]=f; Z[b*P+a]=z; } };
  if(o.haus){ const z=Zb[fy*P+fx]; kasten(fx-2,fy-14,3,18,D,z+6.4); kasten(fx-2,fy-15,20,12,D,z+6.4); kasten(fx,fy-14,17,10,H,z+6.8); ['01100110','11111111','11111111','01111110','00111100','00011000'].forEach((l,j)=>[...l].forEach((v,i)=>v==='1'&&kasten(fx+4+i,fy-12+j,1,1,R,z+7.2))); }
  const zeilen=[text(o.z1),text(o.z2)].filter(Boolean); if(zeilen.length){ const k=2, lang=Math.max(...zeilen.map(z=>z.length)), w=lang*6*k-k+6*k, h=zeilen.length*9*k-2*k+6*k, rand=16;
    // Platz in einer Ecke, am liebsten auf dem Wasser, nie auf Burg oder Fahne
    let best=-9, X=rand, Y=P-rand-h; for(const [x,y,plus] of[[rand,P-rand-h,.03],[P-rand-w,P-rand-h,.02],[rand,rand,.01],[P-rand-w,rand,0]]){ let n=0; for(let b=0;b<h;b+=2) for(let a=0;a<w;a+=2) n+=np[(y+b)*P+x+a]; const trifft=(u,v,p,q)=>x<u+p&&u<x+w&&y<v+q&&v<y+h; let v=n/(w*h/4)+plus; if(schloss&&trifft(...schloss.map(a=>a*T))) v-=2; if(o.haus&&trifft(fx-4,fy-17,24,24)) v-=3; if(v>best){ best=v; X=x; Y=y; } }
    let u=0; for(let b=0;b<h;b++) for(let a=0;a<w;a++) u=Math.max(u,Zb[(Y+b)*P+X+a]*(1-np[(Y+b)*P+X+a])); const z=u?u+3.6:2.8;   // an Land auf Dachhöhe, im Wasser flach
    kasten(X,Y,w,h,D,z); kasten(X+2,Y+2,w-4,h-4,B,z-.4); zeilen.forEach((t,n)=>{ const x0=X+3*k+Math.round((lang-t.length)*3)*k, y0=Y+3*k+n*9*k; [...t].forEach((c,i)=>[...SCHRIFT[c]].forEach((v,j)=>{ const m=parseInt(v,32); for(let a=0;a<5;a++) if(m>>4-a&1) kasten(x0+(i*6+a)*k,y0+j*k,k,k,S,z+.4); })); }); }
  const rgb=FARBEN.map(h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)));
  // Bildpunkte direkt ins Ziel schreiben, ohne gemeinsame Zwischenfläche: Safari auf dem iPhone zeichnet verzögert und nahm sonst das Höhenbild als Farbe
  const auf=(ziel,f)=>{ const k=Math.max(1,Math.round(ziel.width/P)), n=P*k; if(ziel.width!==n||ziel.height!==n) ziel.width=ziel.height=n; const x=ziel.getContext('2d'), im=x.createImageData(n,n), d=new Uint32Array(im.data.buffer);
    for(let b=0;b<P;b++){ const z=b*k*n; for(let a=0;a<P;a++){ const [r,g,l]=f(b*P+a), v=(255<<24|Math.round(l)<<16|Math.round(g)<<8|Math.round(r))>>>0; for(let i=0;i<k;i++) d[z+a*k+i]=v; } for(let j=1;j<k;j++) d.copyWithin(z+j*n,z,z+n); }
    x.putImageData(im,0,0); };
  // von vorne gesehen: Schatten nach rechts unten, höhere Flächen etwas heller
  auf(ziel,i=>{ let l=1; if(!hoehe){ const a=i%P,b=i/P|0; for(let k=1;k<5;k++) if(a>=k&&b>=k&&Z[i-k*P-k]-Z[i]>k*.9){ l=.68; break; } if(l===1) l=.97+Math.min(.09,Z[i]*.012); } return [...rgb[F[i]].map(v=>Math.min(255,v*l)),255]; });
  if(hoehe) auf(hoehe,i=>{ const v=Math.round(Z[i]/HMAX*255); return [v,v,v,255]; }); }
window.Abenteuer={grund,beschriften,METER,PUNKTE:P,FARBEN};
}
