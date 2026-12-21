// Montage-Animation Fanbox: wie die Teile auf die Rückwand kommen.
// Daten (Meshes in Rahmen-Koordinaten, mm) kommen aus cad/tools/animation_export.py.
// Bauen: siehe cad/animation/README.md
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

const D = JSON.parse(document.getElementById('teile').textContent);
const K = D.k;

// ------------------------------------------------------------------ Szene
const host = document.getElementById('view');
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
host.appendChild(renderer.domElement);
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(35, 1, 1, 5000);
cam.up.set(0, 0, 1);
const controls = new OrbitControls(cam, renderer.domElement);
controls.enableDamping = true;
scene.add(new THREE.HemisphereLight(0xffffff, 0x445566, 1.6));
const sun = new THREE.DirectionalLight(0xffffff, 2.2); sun.position.set(-150, -250, 400); scene.add(sun);
const rim = new THREE.DirectionalLight(0xffeedd, 0.8); rim.position.set(250, 200, 150); scene.add(rim);

function b64(s, T) { const b = Uint8Array.from(atob(s), c => c.charCodeAt(0)); return new T(b.buffer); }
function geo(m) {
  const g = new THREE.BufferGeometry();
  const p = b64(m.p, Int16Array), f = new Float32Array(p.length);
  for (let i = 0; i < p.length; i++) f[i] = p[i] / 100;
  g.setAttribute('position', new THREE.BufferAttribute(f, 3));
  g.setIndex(new THREE.BufferAttribute(b64(m.i, m.i32 ? Uint32Array : Uint16Array), 1));
  g.computeVertexNormals();
  return g;
}
const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0.05, side: THREE.DoubleSide, ...o });
const C = { rueck: 0xd9d6cf, druck: 0xf28c28, pcb: 0x1f7a3d, radar: 0x2459b8, ring: 0x1b1b1b, schraube: 0xb9bec6, alt: 0x8a8f99, rahmen: 0x3a3631 };

const parts = {};    // name -> {obj, mats}
function add(name, obj) {
  const mats = [];
  obj.traverse(o => {
    if (!o.material) return;
    const one = m => { m = m.clone(); m.transparent = true; mats.push(m); return m; };
    o.material = Array.isArray(o.material) ? o.material.map(one) : one(o.material);
  });
  scene.add(obj); parts[name] = { obj, mats }; return obj;
}
const meshOf = (key, color, o) => new THREE.Mesh(geo(D[key]), mat(color, o));

// Gehäuse aus der Original-STEP
add('rueckwand', meshOf('rueckwand', C.rueck));
add('batteriedeckel', meshOf('batteriedeckel', 0xc9c5bc));
add('alt_lautsprecher', meshOf('alt_lautsprecher', C.alt));
add('alt_platine', meshOf('alt_platine', 0x4f7a5a));
add('alt_batterien', meshOf('alt_batterien', 0x9b7d3c));
add('rahmen', meshOf('rahmen', C.rahmen, { roughness: 0.8 }));
add('frontplatte', meshOf('frontplatte', 0x222222));

// Schrauben als Zylinder (Kopf oben)
function schraube(x, y, zTop, len, r, kopfR = r * 1.9) {
  const g = new THREE.Group();
  const m = mat(C.schraube, { metalness: 0.8, roughness: 0.3 });
  const s = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, 12), m);
  s.rotation.x = Math.PI / 2; s.position.z = -len / 2; g.add(s);
  const k = new THREE.Mesh(new THREE.CylinderGeometry(kopfR, kopfR, 1.6, 20), m);
  k.rotation.x = Math.PI / 2; k.position.z = 0.8; g.add(k);
  const slot = new THREE.Mesh(new THREE.BoxGeometry(kopfR * 1.6, 0.5, 0.6), mat(0x555555));
  slot.position.z = 1.5; g.add(slot);
  g.position.set(x, y, zTop); return g;
}
function gruppe(list) { const g = new THREE.Group(); list.forEach(o => g.add(o)); return g; }

D.rahmen_schrauben.forEach((s, i) => add('rs' + i, schraube(s[0], s[1], s[3] - 1.6, s[3] - s[2] - 1.6, 1.1, s[4])));
D.platinen_schrauben.forEach((s, i) => add('ps' + i, schraube(s[0], s[1], s[3] - 1.4, s[3] - s[2] - 1.4, 0.85, s[4])));

// unsere Druckteile
add('kamera_sockel', meshOf('kamera_sockel', C.druck));
add('kamera_kopf', meshOf('kamera_kopf', C.druck));
add('radar_halter', meshOf('radar_halter', C.druck));
add('pi_platte', meshOf('pi_platte', C.druck));
const zBridge = K.Z_SPK_BOSS_TOP + 4;
K.SPK_BOSSES.forEach(([x, y], i) => add('sockel_s' + i, schraube(x, y, zBridge, 10, 1.25, 2.4)));
K.HEAD_SCREWS.forEach(([x, y], i) => add('kopf_s' + i, schraube(x, y, K.z_head_top, 8, 1.2, 2.2)));
K.PCB_SCREW_BOSSES.forEach(([x, y], i) => add('platte_s' + i, schraube(x, y, K.Z_PCB_BOSS_TOP + 2, 5, 0.85, 1.9)));

// Elektronik (vereinfachte Modelle)
const camCy = -(K.CAM_H / 2 - K.CAM_LENS_FROM_TOP);
{
  const g = new THREE.Group();
  const pcb = new THREE.Mesh(new THREE.BoxGeometry(K.CAM_W, K.CAM_H, 1), mat(C.pcb));
  pcb.position.set(0, camCy, K.z_cam_pcb + 0.5); g.add(pcb);
  const blk = new THREE.Mesh(new THREE.BoxGeometry(8.5, 8.5, 4), mat(0x222222)); blk.position.z = K.z_cam_pcb + 3; g.add(blk);
  const lens = new THREE.Mesh(new THREE.CylinderGeometry(3.6, 3.9, K.CAM_HEIGHT - 5, 32), mat(0x111111, { roughness: 0.3 }));
  lens.rotation.x = Math.PI / 2; lens.position.z = K.z_lens - (K.CAM_HEIGHT - 5) / 2; g.add(lens);
  const glas = new THREE.Mesh(new THREE.CircleGeometry(2.6, 32), mat(0x3355aa, { metalness: 0.9, roughness: 0.05 }));
  glas.position.z = K.z_lens + 0.02; g.add(glas);
  const fpc = new THREE.Mesh(new THREE.BoxGeometry(22, 5, 2.5), mat(0xeeeeee)); fpc.position.set(0, camCy - 9, K.z_cam_pcb - 1.2); g.add(fpc);
  const stub = new THREE.CatmullRomCurve3([[0, camCy - 11, K.z_cam_pcb - 1.5], [0, -20, K.z_cam_pcb - 1.8], [0, -27, K.z_head_bot - 0.5], [3, -31, K.z_head_bot - 6]].map(p => new THREE.Vector3(...p)));
  const band = new THREE.Mesh(bandGeo(stub, 16, 40), mat(0xd9dde3, { roughness: 0.4 })); g.add(band);
  const ende = new THREE.Mesh(new THREE.BoxGeometry(16, 4, 0.6), mat(0x2a5bd7)); ende.position.set(0, camCy - 12.5, K.z_cam_pcb - 1.5); g.add(ende);
  add('kamera', g);
}
K.CAM_HOLES.forEach(([x, y], i) => add('kam_s' + i, schraube(x, y, K.z_cam_pcb + 1, 6, 0.95, 1.8)));
{
  const g = new THREE.Group();
  const zb = K.Z_RING_TOP - K.RING_THK;
  const pcb = new THREE.Mesh(new THREE.RingGeometry(K.RING_ID / 2, K.RING_OD / 2, 64), mat(C.ring));
  pcb.position.z = zb + 1.6; g.add(pcb);
  const back = pcb.clone(); back.position.z = zb; g.add(back);
  const edge = new THREE.Mesh(new THREE.CylinderGeometry(K.RING_OD / 2, K.RING_OD / 2, 1.6, 64, 1, true), mat(C.ring));
  edge.rotation.x = Math.PI / 2; edge.position.z = zb + 0.8; g.add(edge);
  g.userData.leds = [];
  const rr = (K.RING_OD + K.RING_ID) / 4;
  for (let i = 0; i < 16; i++) {
    const a = i / 16 * Math.PI * 2;
    const m = new THREE.MeshStandardMaterial({ color: 0xf4f1e8, emissive: 0xff7a1a, emissiveIntensity: 0 });
    const led = new THREE.Mesh(new THREE.BoxGeometry(4.2, 4.2, 1.4), m);
    led.position.set(rr * Math.cos(a), rr * Math.sin(a), zb + 2.4); led.rotation.z = a; g.add(led);
    g.userData.leds.push(led);
  }
  add('ring', g);
}
{
  const g = new THREE.Group();
  const z = K.Z_RADAR_FRONT - K.RADAR_PCB;
  const pcb = new THREE.Mesh(new THREE.BoxGeometry(K.RADAR_W, K.RADAR_H, K.RADAR_PCB), mat(C.radar));
  pcb.position.set(K.RADAR_CENTER[0], K.RADAR_CENTER[1], z + K.RADAR_PCB / 2); g.add(pcb);
  const chip = new THREE.Mesh(new THREE.BoxGeometry(5, 5, 1.2), mat(0x222222));
  chip.position.set(K.RADAR_CENTER[0] + 4, K.RADAR_CENTER[1], z - 0.6); g.add(chip);
  const hdr = new THREE.Mesh(new THREE.BoxGeometry(12.7, 2.5, 3), mat(0x111111));
  hdr.position.set(K.RADAR_CENTER[0], K.RADAR_CENTER[1] - K.RADAR_H / 2 + 2, z - 1.5); g.add(hdr);
  for (let i = 0; i < 5; i++) {   // Dupont-Stecker auf den 5 Stiften (zeigen nach hinten in den Radar-Halter)
    const pl = new THREE.Mesh(new THREE.BoxGeometry(2.4, 2.4, 14), mat(0x161616));
    pl.position.set(K.RADAR_CENTER[0] + (i - 2) * 2.54, K.RADAR_CENTER[1] - K.RADAR_H / 2 + 1.3, z - 2.5 - 7); g.add(pl);
  }
  add('radar', g);
}
const piZ = K.Z_PCB_BOSS_TOP + 2 + K.PI_STANDOFF;
const [px, py] = K.PI_CENTER;
// Pi liegt quer (v5): lange Seite entlang X, Kamera-Anschluss zeigt zur Kamera (-X),
// Stiftleiste unten (-Y), Mini-HDMI/USB/Strom oben (+Y), SD-Karte rechts (+X)
// (v11: so ist es beim echten Pi, wenn die Bauteile nach vorne zeigen)
const hy = py - K.PI_W / 2 + 3.5;
const pin = n => [px + 25.4 - Math.floor((n - 1) / 2) * 2.54, hy + (n % 2 ? 1.27 : -1.27)];
{
  const g = new THREE.Group();
  const pcb = new THREE.Mesh(new THREE.BoxGeometry(K.PI_L, K.PI_W, 1.4), mat(C.pcb));
  pcb.position.set(px, py, piZ + 0.7); g.add(pcb);
  const soc = new THREE.Mesh(new THREE.BoxGeometry(11, 11, 1.4), mat(0x9a9a9a, { metalness: 0.6 }));
  soc.position.set(px + 2, py - 2, piZ + 2.1); g.add(soc);
  const hdr = new THREE.Mesh(new THREE.BoxGeometry(51, 5, 2.5), mat(0x111111));
  hdr.position.set(px, hy, piZ + 2.6); g.add(hdr);
  const pins = new THREE.Mesh(new THREE.BoxGeometry(50, 4, 6), mat(0xd4af37, { metalness: 0.8, roughness: 0.3, wireframe: true }));
  pins.position.set(px, hy, piZ + 6.5); g.add(pins);
  for (const dx of [20.1, -8.9, K.PI_PWR_X]) {   // Mini-HDMI, USB, Strom (PWR) an der unteren Kante
    const p = new THREE.Mesh(new THREE.BoxGeometry(dx === 20.1 ? 11 : 8, 5, 3), mat(0xb0b0b0, { metalness: 0.7 }));
    p.position.set(px + dx, py + K.PI_W / 2 - 2, piZ + 2.9); g.add(p);
  }
  const csi = new THREE.Mesh(new THREE.BoxGeometry(4, 17, 1.5), mat(0x333333));
  csi.position.set(px - K.PI_L / 2 + 2, py, piZ + 2.1); g.add(csi);
  add('pi', g);
}
const piHoles = [-1, 1].flatMap(sx => [-1, 1].map(sy => [px + sx * K.PI_HOLE_DX / 2, py + sy * K.PI_HOLE_DY / 2]));
piHoles.forEach(([x, y], i) => add('pi_s' + i, schraube(x, y, piZ + 1.4, 8, 1.2, 2.2)));

// Kabel (wachsen beim Einstecken)
// flaches Band (Kamera-Flachbandkabel): Rechteck entlang der Kurve, Breite meist waagerecht
function bandGeo(curve, breite, n = 160) {
  const pos = [], idx = [], Z = new THREE.Vector3(0, 0, 1);
  for (let i = 0; i <= n; i++) {
    const u = i / n, p = curve.getPointAt(u), t = curve.getTangentAt(u);
    let w = new THREE.Vector3().crossVectors(t, Z);
    if (w.lengthSq() < 1e-4) w.set(1, 0, 0);
    w.normalize().multiplyScalar(breite / 2);
    pos.push(p.x - w.x, p.y - w.y, p.z - w.z, p.x + w.x, p.y + w.y, p.z + w.z);
    if (i < n) { const a = 2 * i; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}
function kabel(name, pts, color, r = 0.9, flach = false) {
  const curve = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p)));
  const g = flach ? bandGeo(curve, flach) : new THREE.TubeGeometry(curve, 160, r, 8, false);
  const m = new THREE.Mesh(g, mat(color, flach ? { roughness: 0.4 } : {}));
  m.userData.cable = g.index.count;
  add(name, m);
}
const hz = piZ + 11;   // 90°-Stecker: Kabel gehen seitlich weg
const anPin = (n, dy = 6) => { const [x, y] = pin(n); return [[x, y + dy, hz + 1], [x, y, hz]]; };
kabel('kabel_kamera', [[0, camCy - 11, K.z_cam_pcb - 1.5], [0, -20, K.z_cam_pcb - 1.8], [0, -27, K.z_head_bot - 0.5],
  [6, -31, K.z_head_bot - 4], [24, py - 1, piZ + 5], [px - K.PI_L / 2 - 8, py, piZ + 3], [px - K.PI_L / 2 + 2, py, piZ + 2.4]], 0xd9dde3, 0, 16);
kabel('kabel_led_5v', [[-8, -21, K.Z_RING_TOP - 3.5], [-12, -26, K.z_head_bot - 2], [30, -6, piZ + 14], ...anPin(2)], 0xd62828);
kabel('kabel_led_gnd', [[-4, -22, K.Z_RING_TOP - 3.5], [-10, -27, K.z_head_bot - 2], [34, -7, piZ + 14], ...anPin(6)], 0x222222);
kabel('kabel_led_din', [[0, -22, K.Z_RING_TOP - 3.5], [-8, -28, K.z_head_bot - 2], [38, -8, piZ + 14], ...anPin(19)], 0x2f9e44);
[[0xd62828, 4], [0x222222, 9], [0xf2c12e, 11], [0x2f75d6, 10], [0x8e44ad, 8]].forEach(([c, n], i) =>
  kabel('kabel_radar' + i, [[K.RADAR_CENTER[0] + (i - 2) * 2.54, K.RADAR_CENTER[1] - K.RADAR_H / 2 + 1.3, K.Z_RADAR_FRONT - 18.5],
    [K.RADAR_CENTER[0] + (i - 2) * 2.54, K.RADAR_CENTER[1] - K.RADAR_H / 2 - 6, K.Z_RADAR_FRONT - 20],
    [pin(n)[0], hy + 10, hz + 6], ...anPin(n, 5)], c, 0.8));
const pwr = [px + K.PI_PWR_X, py + K.PI_W / 2];
kabel('kabel_strom', [[pwr[0], pwr[1] + 12, piZ + 3], [pwr[0], pwr[1] + 18, K.Z_PCB_BOSS_TOP + 8], [pwr[0] + 20, pwr[1] + 22, K.Z_PCB_BOSS_TOP + 8],
  [pwr[0] + 45, pwr[1] + 22, K.Z_PCB_BOSS_TOP + 8], [124, pwr[1] + 22, K.Z_PCB_BOSS_TOP + 8]], 0x111111, 1.8);
{ const p = new THREE.Mesh(new THREE.BoxGeometry(8, 14, 6), mat(0x111111)); p.position.set(pwr[0], pwr[1] + 6, piZ + 3); add('stecker', p); }

// Motivplatte (Acryl, Iris-Motiv) – wird vorne auf die Frontplatte geklebt (wie das Bild beim normalen Frame)
{
  const cv = document.createElement('canvas'); cv.width = cv.height = 1024;
  const x = cv.getContext('2d');
  x.fillStyle = '#0b0d10'; x.fillRect(0, 0, 1024, 1024);
  const c = 512;
  let gr = x.createRadialGradient(c, c, 20, c, c, 330);
  gr.addColorStop(0, '#000'); gr.addColorStop(0.18, '#111'); gr.addColorStop(0.2, '#3d6b54');
  gr.addColorStop(0.45, '#7aa35a'); gr.addColorStop(0.7, '#2f5a6e'); gr.addColorStop(0.96, '#10202a'); gr.addColorStop(1, '#0b0d10');
  x.fillStyle = gr; x.beginPath(); x.arc(c, c, 330, 0, 7); x.fill();
  for (let i = 0; i < 260; i++) {
    const a = Math.random() * 7, r0 = 70 + Math.random() * 30, r1 = 200 + Math.random() * 120;
    x.strokeStyle = `hsla(${70 + Math.random() * 120},55%,${40 + Math.random() * 35}%,.35)`; x.lineWidth = 1 + Math.random() * 2.5;
    x.beginPath(); x.moveTo(c + r0 * Math.cos(a), c + r0 * Math.sin(a));
    x.quadraticCurveTo(c + (r0 + r1) / 2 * Math.cos(a + 0.12), c + (r0 + r1) / 2 * Math.sin(a + 0.12), c + r1 * Math.cos(a), c + r1 * Math.sin(a)); x.stroke();
  }
  x.fillStyle = '#000'; x.beginPath(); x.arc(c, c, 62, 0, 7); x.fill();
  x.fillStyle = 'rgba(255,255,255,.8)'; x.beginPath(); x.arc(c - 90, c - 110, 26, 0, 7); x.fill();
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const s = 226;
  const m = new THREE.Mesh(new THREE.BoxGeometry(s, s, 2), [mat(0xcccccc), mat(0xcccccc), mat(0xcccccc), mat(0xcccccc),
    new THREE.MeshStandardMaterial({ map: tex, roughness: 0.15 }), mat(0x111111)]);
  m.position.z = K.Z_ACRYL_BACK + 1;
  add('motivplatte', m);
}

// Schein der LEDs durch die Motivplatte (am Ende)
const schein = new THREE.Mesh(new THREE.RingGeometry(K.RING_ID / 2 - 3, K.RING_OD / 2 + 4, 64),
  new THREE.MeshBasicMaterial({ color: 0xff8a2a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
schein.position.z = K.Z_ACRYL_BACK + 2.05; scene.add(schein);

// ------------------------------------------------------------------ Ablauf
// e: [Schritt, Start, Ende] (Anteil im Schritt) · from: Versatz beim Hereinfliegen · out: Schritt in dem es verschwindet
const SCHRAUBEN = n => Object.keys(parts).filter(k => k.startsWith(n));
const ALT = ['alt_lautsprecher', 'alt_platine', 'alt_batterien', ...SCHRAUBEN('ps')];
const plan = {};
const P = (names, step, t0, t1, from = [0, 0, 70], extra = {}) => [].concat(names).forEach((n, i, arr) => {
  const d = (t1 - t0) / arr.length;
  plan[n] = { e: [step, extra.gleich ? t0 : t0 + i * d * 0.6, extra.gleich ? t1 : t0 + i * d * 0.6 + d * (arr.length > 1 ? 1.4 : 1)], from, ...extra };
});
P(['rueckwand', 'batteriedeckel', ...SCHRAUBEN('rs')], 0, 0, 0, [0, 0, 0]);
P(ALT, 0, 0, 0, [0, 0, 0]);
ALT.forEach((n, i) => { plan[n].out = [1, 0.05 + 0.08 * (i % 4), 0.55 + 0.08 * (i % 4)]; });
P('kamera_sockel', 2, 0, 0.5);
P(SCHRAUBEN('sockel_s'), 2, 0.5, 1, [0, 0, 40], { dreh: true });
P('kamera_kopf', 3, 0, 0.45);
P(SCHRAUBEN('kopf_s'), 3, 0.45, 1, [0, 0, 40], { dreh: true });
P('kamera', 4, 0, 0.5);
P(SCHRAUBEN('kam_s'), 4, 0.5, 1, [0, 0, 35], { dreh: true });
P('radar_halter', 5, 0, 0.45);
P('radar', 5, 0.45, 1, [0, 0, 50]);
P('ring', 6, 0, 0.7, [0, 0, 50]);
P('pi_platte', 7, 0, 0.45);
P(SCHRAUBEN('platte_s'), 7, 0.45, 1, [0, 0, 40], { dreh: true });
P('pi', 8, 0, 0.45);
P(SCHRAUBEN('pi_s'), 8, 0.45, 1, [0, 0, 35], { dreh: true });
P('kabel_kamera', 9, 0, 0.6, [0, 0, 0], { kabel: true });
P(['kabel_led_5v', 'kabel_led_gnd', 'kabel_led_din'], 10, 0, 0.8, [0, 0, 0], { kabel: true, gleich: true });
P(['kabel_radar0', 'kabel_radar1', 'kabel_radar2', 'kabel_radar3', 'kabel_radar4'], 11, 0, 0.8, [0, 0, 0], { kabel: true, gleich: true });
P('kabel_strom', 12, 0.25, 0.9, [0, 0, 0], { kabel: true });
P('stecker', 12, 0, 0.3, [0, -40, 0]);
P(['rahmen', 'frontplatte'], 13, 0, 0.5, [0, 0, 220], { gleich: true });
P('motivplatte', 13, 0.5, 0.95, [0, 0, 160]);

const S = [
  { t: 'Die Rückwand', x: 'So sieht die Rückwand von innen aus, mit der alten Elektronik: Lautsprecher, Platine und Batterien. Du schaust von vorne in die offene Rückwand.', v: [[0, -330, 330], [0, 0, -25]] },
  { t: 'Alte Elektronik raus', x: 'Lautsprecher, Platine und Batterien kommen raus. Die Schrauben vom Lautsprecher (2 Stück, M2,6) und von der Platine (1,7 × 5) aufheben, die brauchst du gleich wieder. Gebohrt oder geklebt wird nichts: alle neuen Teile kommen auf die vorhandenen Schraub-Dome.', v: [[0, -300, 260], [0, 0, -25]] },
  { t: '1 · Kamera-Sockel', x: 'Den orangen Sockel auf die zwei alten Lautsprecher-Dome in der Mitte setzen und mit den 2 Original-Lautsprecherschrauben festschrauben.', v: [[-140, -150, 90], [0, 10, -25]] },
  { t: '2 · Kamera-Kopf', x: 'Den Kopf oben auf den Sockel legen und mit 3 Schrauben M2,5 × 8 festschrauben. Das kommt zuerst, weil zwei der Schrauben später unter der Kamera verschwinden.', v: [[-120, -130, 80], [0, 10, -15]] },
  { t: '3 · Kamera', x: 'Zuerst das Flachbandkabel an der Kamera einstecken. Es läuft flach nach unten über die Aussparung am unteren Rand des Kopfes und biegt erst dahinter nach hinten ab, nicht direkt hinter der Kamera knicken. Dann die Kamera mit 4 Schrauben M2 × 6 auf die kleinen Säulen schrauben.', v: [[-80, -110, 70], [0, 0, -12]] },
  { t: '4 · Radar', x: 'Der Radar-Halter steht rechts neben der Kamera, Richtung Pi, auf dem Boden der Rückwand: mit starkem doppelseitigem Klebeband festkleben, die offene Seite zeigt nach unten zum Pi. Die 5 Jumper-Kabel auf das Radar stecken, das Radar oben in die Vertiefung legen (Stecker nach hinten) und die Drähte seitlich aus der offenen Seite herausführen. Ein kleines Stück Klebeband unter dem Radar hält es fest. Das Radar sieht durch den Kunststoff des Rahmens.', v: [[20, -60, 110], [62, 14, -20]] },
  { t: '5 · LED-Ring', x: 'Die drei Kabel am Ring anstecken. Dann den Ring um das Objektiv auf die 4 breiten Auflagen legen: auf jede ein Stück doppelseitiges Schaumklebeband, die kleinen Kanten außen halten den Ring mittig.', v: [[-80, -100, 90], [0, 0, -10]] },
  { t: '6 · Pi-Platte', x: 'Die Pi-Platte rechts auf die alten Platinen-Dome legen (der schmale Teil unten liegt auf den Domen). Die zwei Stifte schauen durch die Fenster. Mit den 2 Original-Platinenschrauben (1,7 × 5) festschrauben.', v: [[20, -190, 130], [86, -45, -25]] },
  { t: '7 · Raspberry Pi', x: 'Den Pi quer auf die 4 Säulen legen: Kamera-Anschluss zeigt nach links zur Kamera, Stiftleiste nach unten (zum Batteriefach), Strom- und USB-Buchsen nach oben. Die Bauteile zeigen nach vorne zu dir. Mit 4 Schrauben M2,5 × 8 festschrauben.', v: [[30, -160, 120], [86, -35, -20]] },
  { t: '8 · Kamerakabel', x: 'Das Flachbandkabel läuft jetzt fast gerade von der Kamera in den Kamera-Anschluss am Pi. Bügel vorsichtig aufziehen, Kabel rein (Kontakte zur Platine), Bügel zudrücken. Nicht knicken!', v: [[40, -150, 130], [50, -25, -18]] },
  { t: '9 · LED-Kabel', x: 'Die 3 Kabel vom LED-Ring auf die Stiftleiste: Rot 5V auf Pin 2, Schwarz GND auf Pin 6, Grün DIN auf Pin 19. Über der Stiftleiste ist wenig Platz: 90°-Stecker nehmen.', v: [[30, -170, 150], [60, -40, -15]] },
  { t: '10 · Radar-Kabel', x: 'Die 5 Kabel vom Radar auf die Stiftleiste: VCC → Pin 4, GND → Pin 9, OUT → Pin 11, TX → Pin 10, RX → Pin 8 (siehe Pinbelegung).', v: [[20, -120, 170], [55, -10, -15]] },
  { t: '11 · Stromkabel', x: 'Das Micro-USB-Kabel in den Strom-Anschluss (PWR) am Pi stecken und mit einem Kabelbinder durch die Schlitze an der Platte sichern, damit nichts am Stecker zieht.', v: [[200, -160, 140], [95, -45, -20]] },
  { t: '12 · Rahmen zu', x: 'Zuerst den Rahmen mit der Frontplatte auf die Rückwand setzen. Dann die Motivplatte (Acryl) vorne auf die Frontplatte kleben, genau wie das Bild beim normalen Frame. Das Auge sitzt über der Kamera, der LED-Ring leuchtet durch.', v: [[0, -380, 260], [0, 0, -15]] },
];
S.forEach((s, i) => { s.dauer = i === 0 ? 2 : i === S.length - 1 ? 4 : 3.2; });

// ------------------------------------------------------------------ Zustand berechnen
const ease = t => t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
const clamp = t => Math.max(0, Math.min(1, t));
function apply(step, t) {   // t: 0..1 innerhalb von step
  const now = step + t;
  for (const [n, p] of Object.entries(parts)) {
    const pl = plan[n]; if (!pl) continue;
    const [es, a, b] = pl.e;
    let k = es < step ? 1 : es > step ? 0 : (b <= a ? 1 : clamp((t - a) / (b - a)));
    let vis = k > 0 || es < step || (es === step && b <= a);
    let op = 1, off = [0, 0, 0];
    if (pl.kabel) {
      p.obj.geometry.setDrawRange(0, Math.floor(p.obj.userData.cable * ease(k) / 3) * 3);
      vis = k > 0;
    } else {
      const e = ease(k);
      off = pl.from.map(v => v * (1 - e));
      op = Math.min(1, k * 3);
      if (pl.dreh) p.obj.rotation.z = (1 - e) * Math.PI * 6;
    }
    if (pl.out) {
      const [os, a2, b2] = pl.out;
      const q = os < step ? 1 : os > step ? 0 : clamp((t - a2) / (b2 - a2));
      if (q >= 1) vis = false;
      const e = ease(q);
      off = [off[0], off[1], off[2] + e * 180];
      op *= 1 - e;
    }
    const base = p.obj.userData.base || (p.obj.userData.base = p.obj.position.clone());
    p.obj.position.set(base.x + off[0], base.y + off[1], base.z + off[2]);
    p.obj.visible = vis && op > 0.01;
    p.mats.forEach(m => { m.opacity = op; m.depthWrite = op > 0.98; });
  }
  // LEDs: glühen am Ende
  const glow = now >= S.length - 1 ? ease(clamp((t - 0.5) / 0.5)) * (step === S.length - 1 ? 1 : 0) : 0;
  schein.material.opacity = glow * 0.28; schein.visible = glow > 0;
  parts.ring.obj.userData.leds.forEach((l, i) => { l.material.emissiveIntensity = glow * (1.2 + 0.3 * Math.sin(perf / 300 + i)); });
}

// ------------------------------------------------------------------ Bedienung
const ui = {
  title: document.getElementById('st'), text: document.getElementById('sx'), nr: document.getElementById('sn'),
  play: document.getElementById('play'), list: document.getElementById('liste'), bar: document.getElementById('bar'),
};
ui.list.innerHTML = S.map((s, i) => `<li><button data-i="${i}">${s.t}</button></li>`).join('');
let step = 0, t = 0, playing = true, perf = 0, flug = null;
function view(i, sofort) {
  const [pos, tgt] = S[i].v;
  const p1 = new THREE.Vector3(...pos), t1 = new THREE.Vector3(...tgt);
  if (sofort) { cam.position.copy(p1); controls.target.copy(t1); return; }
  flug = { p0: cam.position.clone(), t0: controls.target.clone(), p1, t1, k: 0 };
}
function go(i, keepT) {
  step = Math.max(0, Math.min(S.length - 1, i)); if (!keepT) t = 0;
  ui.title.textContent = S[step].t; ui.text.textContent = S[step].x;
  ui.nr.textContent = `Schritt ${step + 1} von ${S.length}`;
  ui.list.querySelectorAll('button').forEach((b, j) => b.classList.toggle('on', j === step));
  const on = ui.list.querySelector('.on');
  if (on && ui.list.scrollWidth > ui.list.clientWidth + 4) ui.list.scrollTo({ left: on.parentElement.offsetLeft - 16, behavior: 'smooth' });
  view(step);
}
function setPlay(p) { playing = p; ui.play.textContent = p ? 'Pause' : 'Abspielen'; ui.play.setAttribute('aria-pressed', p); }
ui.list.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { go(+b.dataset.i); setPlay(true); } });
document.getElementById('vor').onclick = () => { go(step + 1); };
document.getElementById('zur').onclick = () => { go(step - 1); };
ui.play.onclick = () => { if (step === S.length - 1 && t >= 1) { go(0); } setPlay(!playing); };
document.getElementById('neu').onclick = () => { go(step); setPlay(true); };
addEventListener('keydown', e => {
  if (e.key === 'ArrowRight') go(step + 1); else if (e.key === 'ArrowLeft') go(step - 1);
  else if (e.key === ' ') { e.preventDefault(); ui.play.click(); }
});
controls.addEventListener('start', () => { flug = null; });

function resize() {
  const w = host.clientWidth, h = host.clientHeight;
  renderer.setSize(w, h, false); cam.aspect = w / h;
  cam.fov = w < h ? 50 : 35; cam.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(host); resize();
const ruhig = matchMedia('(prefers-reduced-motion: reduce)').matches;
go(0); view(0, true);
let last = performance.now();
renderer.setAnimationLoop(now => {
  const dt = Math.min(0.1, (now - last) / 1000); last = now; perf = now;
  if (playing) {
    t += ruhig ? 1 : dt / S[step].dauer;
    if (t >= 1) {
      if (step < S.length - 1 && t >= 1.25) { go(step + 1); }
      else if (step === S.length - 1) { t = 1; setPlay(false); }
    }
  }
  if (flug) {
    flug.k = Math.min(1, flug.k + dt / 1.4); const e = ease(flug.k);
    cam.position.lerpVectors(flug.p0, flug.p1, e); controls.target.lerpVectors(flug.t0, flug.t1, e);
    if (flug.k >= 1) flug = null;
  }
  ui.bar.style.width = `${((step + Math.min(1, t)) / S.length) * 100}%`;
  apply(step, Math.min(1, t));
  controls.update();
  renderer.render(scene, cam);
});
document.getElementById('lade').remove();
