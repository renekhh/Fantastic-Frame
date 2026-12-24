// 3D-Ansicht: Karte als Höhenrelief im Rahmen, je Bildpunkt ein Sehstrahl im Grafikchip (WebGL 2, ohne Bibliothek).
// Raum.zeige(canvas,{farbe,hoehe,rahmen}) lädt die Bilder, Drehen durch Ziehen oder Pfeiltasten.
{
const FS=`#version 300 es
precision highp float; uniform sampler2D uF,uH; uniform vec2 uG; uniform vec3 uO,uR,uU,uV,uK; uniform float uL,uM,uW; uniform int uN; out vec4 aus;
const float P=113.2,A=124.1,T=4.,B=-29.,Q=48.; const vec3 L=normalize(vec3(-.5,.62,.9));
float H(vec2 p){ return max(abs(p.x),abs(p.y))>P?T:texture(uH,p/(2.*P)+.5).r*Q; }
float licht(vec3 p){ float s=1.; for(int i=1;i<=30;i++){ vec3 q=p+L*(float(i)*.4*(1.+float(i)*.05)); if(q.z>uM||max(abs(q.x),abs(q.y))>A) break; s=min(s,1.-clamp((H(q.xy)-q.z)*1.6,0.,1.)); } return s; }
vec4 grund(vec3 d,vec2 u){ if(d.z>-.01) return vec4(0.); vec2 g=(uO+d*((B-uO.z)/d.z)).xy-vec2(16.,-20.); vec2 q=abs(g)-A+10.; float e=length(max(q,0.))+min(max(q.x,q.y),0.); return vec4(0.,0.,0.,.75*(1.-smoothstep(-6.,40.,e))*smoothstep(.5,.4,max(abs(u.x),abs(u.y)))); }
vec4 strahl(vec2 u){ vec3 d=normalize(uV+uR*u.x+uU*u.y), i=1./d, a=(vec3(-A,-A,B)-uO)*i, b=(vec3(A,A,uM)-uO)*i, n=min(a,b), f=max(a,b); float t0=max(n.x,max(n.y,n.z)), t1=min(f.x,min(f.y,f.z));
 if(t0>t1||t1<0.) return grund(d,u);
 vec3 p=uO+d*t0; bool da=p.z<=T;
 vec3 v=p; if(!da){ float weg=min(t1-t0,(p.z+.2)/max(-d.z,.05)); int k=int(clamp(weg/.45,40.,220.)); float s=weg/float(k); for(int j=0;j<=k;j++){ v=p; p+=d*s; if(max(abs(p.x),abs(p.y))>A) break; if(p.z<=H(p.xy)){ da=true; break; } } if(da) for(int j=0;j<6;j++){ vec3 m=(v+p)*.5; if(m.z<=H(m.xy)) p=m; else v=m; }
  else return grund(d,u); }
 else { vec3 m=abs(p.x)>abs(p.y)?vec3(sign(p.x),0,0):vec3(0,sign(p.y),0); float k=.30+.62*max(dot(m,L),0.)+.10*smoothstep(B,T,p.z); return vec4(uK*k+.012,1.); }
 float r=max(abs(p.x),abs(p.y)); vec2 e=vec2(.22,0.);
 vec3 m=r>P-1.?(p.z<T-.2&&r>P-.02?normalize(vec3(-(abs(p.x)>abs(p.y)?vec2(sign(p.x),0.):vec2(0.,sign(p.y))),.15)):vec3(0,0,1)):normalize(vec3(H(p.xy-e)-H(p.xy+e),H(p.xy-e.yx)-H(p.xy+e.yx),.8));
 vec3 c=r>P-.02?uK:textureLod(uF,(p.xy-m.xy*.3)/(2.*P)+.5,uL).rgb;   // Wände nehmen die Dachfarbe
 float sch=licht(p+m*.12+vec3(0,0,.06)), di=max(dot(m,L),0.), gl=pow(max(dot(reflect(d,m),L),0.),24.)*.10; return vec4(c*mix(.44+.86*di*sch,.62+.42*di*sch,uW)+gl*sch*(1.-uW),1.); }
void main(){ vec4 s=vec4(0.); for(int y=0;y<uN;y++) for(int x=0;x<uN;x++){ vec2 o=(vec2(x,y)+.5)/float(uN); vec4 c=strahl((floor(gl_FragCoord.xy)+o-uG*.5)/uG.y); s+=vec4(c.rgb*c.a,c.a); } aus=s/float(uN*uN); }`;
let gl=null, pr, u={}, tex=[], blick={dreh:.1,kipp:1.1}, daten=null, cv=null, bild=0, ruhe;
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255);
function start(c){ gl=c.getContext('webgl2',{premultipliedAlpha:true,antialias:false}); if(!gl) return false; const s=(t,q)=>{ const x=gl.createShader(t); gl.shaderSource(x,q); gl.compileShader(x); if(!gl.getShaderParameter(x,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(x)); return x; };
  pr=gl.createProgram(); gl.attachShader(pr,s(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){ gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0,1); }')); gl.attachShader(pr,s(gl.FRAGMENT_SHADER,FS)); gl.linkProgram(pr); if(!gl.getProgramParameter(pr,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(pr)); gl.useProgram(pr);
  for(const n of['uF','uH','uG','uO','uR','uU','uV','uK','uL','uM','uW','uN']) u[n]=gl.getUniformLocation(pr,n); tex=[gl.createTexture(),gl.createTexture()]; gl.uniform1i(u.uF,0); gl.uniform1i(u.uH,1); return true; }
function lade(i,c){ gl.activeTexture(gl.TEXTURE0+i); gl.bindTexture(gl.TEXTURE_2D,tex[i]); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true); gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,c); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  if(i) gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR); else { gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR); } }
function male(fein){ if(!gl||!daten||!cv.clientWidth) return; const w=Math.min(fein?1400:640,Math.round(cv.clientWidth*Math.min(2,devicePixelRatio||1)));   // beim Drehen gröber, danach scharf
  if(cv.width!==w){ cv.width=cv.height=w; } gl.viewport(0,0,w,w);
  const {dreh:a,kipp:k}=blick, ab=900, o=[Math.sin(a)*Math.cos(k)*ab,-Math.cos(a)*Math.cos(k)*ab,Math.sin(k)*ab], v=o.map(x=>-x/ab), r=[Math.cos(a),Math.sin(a),0], up=[-Math.sin(a)*Math.sin(k)*1,Math.cos(a)*Math.sin(k),Math.cos(k)];
  const f=.415; gl.uniform2f(u.uG,w,w); gl.uniform3fv(u.uO,o); gl.uniform3fv(u.uV,v); gl.uniform3fv(u.uR,r.map(x=>x*f)); gl.uniform3fv(u.uU,up.map(x=>x*f)); gl.uniform3fv(u.uK,rgb(daten.rahmen)); gl.uniform1f(u.uL,Math.max(0,Math.log2(daten.farbe.width/(w*.7)/(fein?2:1)))); gl.uniform1f(u.uM,Math.max(4,daten.hoechst||46)+.2); gl.uniform1f(u.uW,daten.hell?1:0); gl.uniform1i(u.uN,fein?2:1);   // helle Karte: weichere Schatten
  gl.drawArrays(gl.TRIANGLES,0,3); }
const bewegt=()=>{ cancelAnimationFrame(bild); bild=requestAnimationFrame(()=>male(false)); clearTimeout(ruhe); ruhe=setTimeout(()=>male(true),160); };
function dreh(x,y){ blick.dreh=Math.max(-1.1,Math.min(1.1,blick.dreh+x)); blick.kipp=Math.max(.42,Math.min(1.52,blick.kipp+y)); bewegt(); }
function binde(c){ cv=c; let q=null; c.addEventListener('touchmove',e=>{ if(e.cancelable) e.preventDefault(); },{passive:false}); c.addEventListener('pointerdown',e=>{ if(!e.isPrimary) return; q=[e.clientX,e.clientY]; c.setPointerCapture(e.pointerId); }); c.addEventListener('pointermove',e=>{ if(!q||!e.isPrimary) return; dreh((q[0]-e.clientX)*.007,(e.clientY-q[1])*.006); q=[e.clientX,e.clientY]; }); for(const t of['pointerup','pointercancel']) c.addEventListener(t,()=>q=null);
  c.addEventListener('keydown',e=>{ const d={ArrowLeft:[.1,0],ArrowRight:[-.1,0],ArrowUp:[0,-.08],ArrowDown:[0,.08]}[e.key]; if(d){ e.preventDefault(); dreh(...d); } }); c.addEventListener('webglcontextlost',e=>{ e.preventDefault(); gl=null; }); c.addEventListener('webglcontextrestored',()=>{ if(start(c)&&daten) window.Raum.zeige(c,daten); }); new ResizeObserver(()=>daten&&bewegt()).observe(c); }
window.Raum={geht:()=>{ try{ return !!document.createElement('canvas').getContext('webgl2'); }catch{ return false; } },
  zeige(c,d){ if(cv!==c) binde(c); if(!gl&&!start(c)) return false; if(d.farbe){ lade(0,d.farbe); lade(1,d.hoehe); } daten={...daten,...d}; male(true); return true; }};
}
