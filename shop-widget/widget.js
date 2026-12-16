{ const call = connector.call, json = t => { try { const x = typeof t === "string" ? JSON.parse(t) : t; return typeof x === "object" ? x : null; } catch {} }, inner = d => (d && Object.keys(d).join() === "result" ? json(d.result) : null); connector.call = async (tool, input) => { const r = await call(tool, input), d = inner(r.data) ?? json(r.text) ?? (r.text[0] === "{" ? json("[" + r.text.replace(/\}\s*\n\{/g, "},{") + "]") : null) ?? r.data; return { text: r.text, data: d?.result === null && Object.keys(d).length === 1 ? null : inner(d) ?? d }; }; }

const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const system = ({ ground = { light: "#FFFFFF", dark: "#1F1F1F" }, well = { light: "#F4F4F4", dark: "#2C2C2C" }, ink = { light: "#1A1A1A", dark: "#EFEFEF" }, gray = { light: "#1A1A1AB3", dark: "#EFEFEFB3" }, accent = ink, muted = { light: "#1A1A1A9E", dark: "#EFEFEF8C" } } = {}) => {
  const t = (s, font, weight, o = {}) => Text(String(s), { font, weight, color: ink, lineLimit: 1, ...o });
  return { ground, well, ink, gray, accent, muted, t, second: (s, font = 15, o = {}) => t(s, font, "regular", { color: gray, ...o }),
    round: (icon, label, action, args, o = {}) => Button({ action, args }, Icon(icon, { label, font: 17, color: gray, width: 32, height: 32, ...o })),
    root: { containerBackground: { linear: [ground, ground] }, tint: accent, color: ink, lineGap: 3, padding: 4, ...FULL } }; };
const P = (light, dark) => ({ light, dark });
const GOLD = "#FFD57B", TRACK = "#FFFFFF2E", LEFT = { maxWidth: "infinity", frameAlign: "leading" };
const S = system({ ground: P("#9E0117", "#69040D"), well: P("#810010", "#4F0107"), ink: "#FFFFFF", gray: P("#FFFFFFC7", "#FFFFFFB8"), accent: GOLD, muted: P("#FFFFFFBF", "#FFFFFF9E") });
const { t, second, round, root } = S;

const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
// local parts of a moment in the zone: "2026-12-16", hour, minute
const local = (ms, zone) => { const p = {}; for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date(ms))) p[type] = value; return { day: p.year + "-" + p.month + "-" + p.day, h: +p.hour % 24, m: +p.minute }; };
const num = (v, d = 0) => new Intl.NumberFormat("de-DE", { maximumFractionDigits: d, minimumFractionDigits: d }).format(v);
const euro = v => num(Math.round(v)) + " €";
const club = s => String(s || "").replace(/\s*FanBox$/i, "").trim();
const rowsOf = (d, k) => { const r = d?.[k]?.tableData?.rows; if (!Array.isArray(r)) throw new Error("Shopify: no table " + k); return r; };
const q = s => 'shopifyqlQuery(query: "' + s + '") { tableData { rows } parseErrors }';

// The mechanism of the scheduled task "FanBox Tages-Hochrechnung": share of the day's sales that is usually reached by now,
// from the curve by weekday and hour since 2026-10-15, once for today's weekday and once for all days
const shareAt = (C, dow, h, m) => { const by = Array(24).fill(0); for (const r of C) if (dow == null || +r.day_of_week === dow) by[+r.hour_of_day] += +r.total_sales || 0;
  const all = by.reduce((x, y) => x + y, 0); if (!(all > 0)) return 0; let done = 0; for (let i = 0; i < h; i++) done += by[i]; return (done + by[h] * m / 60) / all; };
const META = ["facebook", "instagram"];
const metaBy = R => { const by = Array(24).fill(0); for (const r of R) if (META.includes(String(r.referrer_name).toLowerCase())) by[+r.hour_of_day] += +r.sessions || 0; return by; };

widget = {
  layout: 2,
  initialState: { at: 0, u: 0, g: 0, yu: 0, yg: 0, fu: 0, fg: 0, fl: 0, fh: 0, low: false, meta: null, cut: "", clubs: [], today: [], yest: [] },
  refreshMinutes: 15,
  async load(ctx) {
    const z = ctx.timeZone, n = local(ctx.now, z), y = local(ctx.now - 86400000, z), hm = String(n.h).padStart(2, "0") + ":" + String(n.m).padStart(2, "0");
    const query = "{ t: " + q("FROM sales SHOW total_sales, net_items_sold SINCE today UNTIL today") +
      " y: " + q("FROM sales SHOW total_sales, net_items_sold SINCE " + y.day + "T00:00:00 UNTIL " + y.day + "T" + hm + ":00") +
      " w: " + q("FROM sales SHOW net_items_sold TIMESERIES hour SINCE yesterday UNTIL today") +
      " p: " + q("FROM sales SHOW net_items_sold GROUP BY product_title SINCE today UNTIL today") +
      " h: " + q("FROM sales SHOW net_items_sold GROUP BY product_title SINCE -14d UNTIL yesterday") +
      " c: " + q("FROM sales SHOW total_sales GROUP BY day_of_week, hour_of_day SINCE 2026-10-15 UNTIL yesterday LIMIT 200") +
      " m: " + q("FROM sessions SHOW sessions WHERE referrer_source = 'social' GROUP BY referrer_name, hour_of_day SINCE today UNTIL today") +
      " v: " + q("FROM sessions SHOW sessions WHERE referrer_source = 'social' GROUP BY referrer_name, hour_of_day SINCE -7d UNTIL yesterday") + " }";
    const r = await connector.call("graphql_query", { query }), d = r.data?.data;
    if (!d || typeof d !== "object") throw new Error("Shopify: unexpected reply " + String(r.text).slice(0, 120));
    const T = rowsOf(d, "t")[0] || {}, Y = rowsOf(d, "y")[0] || {}, W = rowsOf(d, "w"), Pr = rowsOf(d, "p"), C = rowsOf(d, "c");
    const u = +T.net_items_sold || 0, g = +T.total_sales || 0, today = Array(24).fill(0), yest = Array(24).fill(0);
    for (const row of W) { const ms = Date.parse(row.hour); if (isNaN(ms)) continue; const L = local(ms, z), v = +row.net_items_sold || 0;
      if (L.day === n.day) today[L.h] += v; else if (L.day === y.day) yest[L.h] += v; }
    // 1) the 2 curves and the range
    const dow = new Date(n.day + "T12:00:00Z").getUTCDay(), sW = shareAt(C, dow, n.h, n.m), sA = shareAt(C, null, n.h, n.m), sM = (sW + sA) / 2;
    let H14 = []; try { H14 = rowsOf(d, "h"); } catch (e) {}
    const avg14 = H14.reduce((a, x) => a + (+x.net_items_sold || 0), 0) / 14;
    const early = !(Math.min(sW, sA) >= 0.1), by = s => (early ? u + (1 - s) * avg14 : u / s);   // before about 10% of the day the curve says too little
    const fW = by(sW || sM), fA = by(sA || sM), fl = Math.min(fW, fA), fh = Math.max(fW, fA);
    let fu = (fW + fA) / 2, low = false;
    // 2) the last 2 full hours clearly under the curve: the lower end
    if (!early && n.h >= 2) { const s2 = (shareAt(C, dow, n.h - 2, 0) + shareAt(C, null, n.h - 2, 0)) / 2, s0 = (shareAt(C, dow, n.h, 0) + shareAt(C, null, n.h, 0)) / 2;
      const want = fu * (s0 - s2), got = today[n.h - 1] + today[n.h - 2]; if (want >= 3 && got < 0.7 * want) { fu = fl; low = true; } }
    // 3) Meta check by the traffic from facebook and instagram against the normal of the last 7 days
    let meta = null;
    try { const now = metaBy(rowsOf(d, "m")), norm = metaBy(rowsOf(d, "v")).map(x => x / 7), ok = i => i >= 0 && norm[i] >= 20, ratio = i => now[i] / norm[i];
      const full = [n.h - 1, n.h - 2].filter(ok), pct = full.length ? Math.round(100 * full.reduce((a, i) => a + now[i], 0) / full.reduce((a, i) => a + norm[i], 0)) : null;
      const base = sM > 0 && !early ? u + (u / 0.65) * (1 - sM) / sM : null;   // the rest of the day at the normal level with ads
      if (full.length === 2 && full.every(i => ratio(i) < 0.5)) { let since = n.h - 2; while (ok(since - 1) && ratio(since - 1) < 0.5) since--;
        meta = { st: "down", pct, since, alt: base }; }
      else { let was = null; for (let i = 0; i < n.h - 1; i++) if (ok(i) && ok(i + 1) && ratio(i) < 0.5 && ratio(i + 1) < 0.5) was = i;
        if (was != null && full.length && ratio(full[0]) >= 0.7) { meta = { st: "was", pct, since: was }; if (base) fu = base; }
        else if (pct != null) meta = { st: "ok", pct }; } } catch (e) { meta = null; }
    fu = Math.max(u, Math.round(fu));
    // 4) clubs: rest of the day by 50 % today's share and 50 % the share of the last 14 days
    const tot = Pr.reduce((a, p) => a + (p.product_title ? +p.net_items_sold || 0 : 0), 0), tot14 = H14.reduce((a, p) => a + (p.product_title ? +p.net_items_sold || 0 : 0), 0);
    const names = [...new Set(Pr.concat(H14).filter(p => p.product_title).map(p => p.product_title))], rest = Math.max(0, fu - u);
    const clubs = names.map(nm => { const a = +(Pr.find(p => p.product_title === nm)?.net_items_sold) || 0, b = +(H14.find(p => p.product_title === nm)?.net_items_sold) || 0;
      const w = 0.5 * (tot > 0 ? a / tot : 0) + 0.5 * (tot14 > 0 ? b / tot14 : 0) + (tot > 0 || tot14 > 0 ? 0 : 1 / names.length); return [club(nm), a, Math.round(a + rest * w)]; })
      .filter(c => c[1] > 0 || c[2] > 0).sort((x, y) => y[2] - x[2] || y[1] - x[1]).slice(0, 8);
    Object.assign(ctx.state, { at: ctx.now, u, g, yu: +Y.net_items_sold || 0, yg: +Y.total_sales || 0, fu, fg: u > 0 ? g * fu / u : 0, fl: Math.round(Math.max(u, fl)), fh: Math.round(Math.max(u, fh)), low, meta, cut: hm, clubs,
      today: today.slice(0, n.h + 1), yest });
  },
  actions: { async refresh(ctx) { await widget.load(ctx); } },
  leftOut: { small: ["refresh"] },
  render(ctx) {
    const s = ctx.state, f = ctx.family, W = ctx.width, H = ctx.height, col = { ...root, align: "leading", spacing: 0 }, has = s.at > 0;
    const up = s.u > s.yu, fewer = s.u < s.yu, stale = has && ctx.now - s.at > 30 * 60000;
    const arrow = Icon(up ? "trend-up" : fewer ? "trend-down" : "equals", { font: 17, style: "bold", color: up ? GOLD : "#FFFFFF", label: up ? "Mehr als gestern" : fewer ? "Weniger als gestern" : "Wie gestern", hidden: !has });
    const label = (o = {}) => stale ? HStack({ spacing: 4, ...o }, second("Stand", 15, { fixedSize: true }), Text({ date: s.at, style: "relative", font: 15, color: S.gray, lineLimit: 1 })) : second("Webshop heute", 15, o);
    const heroNum = (font, unit) => t(has ? num(s.u) + (unit ? " Stück" : "") : "–", font, "bold", { contentTransition: "numericText", accentable: true, privacy: true });
    const ylast = (font = 15) => second(has ? "Gestern bis " + s.cut + ": " + num(s.yu) : "Wartet auf Shopify", font, { privacy: true, ...LEFT });
    const again = Button({ action: "refresh" }, Icon("arrow-clockwise", { label: "Aktualisieren", font: 17, style: "bold", color: S.gray, width: 32, height: 32, frameAlign: "topTrailing" }));
    // the motif: a track from 0 to the forecast, today's units fill it
    const bar = w => ZStack({ align: "leading", width: w, height: 10 }, Capsule({ fill: TRACK, width: w, height: 10 }),
      Capsule({ fill: GOLD, accentable: true, privacy: true, height: 10, width: Math.max(10, w * (has && s.fu > 0 ? Math.min(1, s.u / s.fu) : 0)) }));
    const range = s.fh > s.fl ? " (" + num(s.fl) + "–" + num(s.fh) + ")" : "";
    const foot = (font = 13) => HStack({ spacing: 8, maxWidth: "infinity" }, second(has ? "Prognose ~" + num(s.fu) + " Stk" + range : "Prognose ab den ersten Daten", font, { privacy: true, ...LEFT }), t(has ? euro(s.g) : "", font, "semibold", { privacy: true, fixedSize: true }));
    const M = s.meta, down = M?.st === "down", hh = i => String(i).padStart(2, "0") + ":00";
    const metaText = !M ? "Meta-Traffic: n/a" : down ? "Meta-Traffic eingebrochen seit " + hh(M.since) + " (" + M.pct + " %)" : M.st === "was" ? "Meta wieder normal (" + M.pct + " %), Einbruch ab " + hh(M.since) : "Meta-Traffic ok (" + M.pct + " % vom Normal)";
    const metaLine = (font = 13) => HStack({ spacing: 4, maxWidth: "infinity", hidden: !has }, Icon(down ? "warning" : "check-circle", { font: 17, color: down ? GOLD : S.gray, label: down ? "Warnung" : "In Ordnung" }), second(metaText, font, { ...LEFT, color: down ? GOLD : S.gray }), down && M.alt ? t("mit Anzeigen ~" + num(Math.round(M.alt)), font, "semibold", { privacy: true, fixedSize: true, color: GOLD }) : null);
    if (f === "small") return VStack({ ...col, spacing: 2 }, label({ ...LEFT, height: 18 }), HStack({ spacing: 6, height: 58, align: "center" }, heroNum(48), arrow), second(has ? "Stück · gest. " + num(s.yu) : "Stück heute", 13, { privacy: true, ...LEFT }), Spacer({ minLength: 0 }), down ? t("Meta ⚠ " + M.pct + " %", 13, "semibold", { color: GOLD, ...LEFT }) : second(has ? "Prognose ~" + num(s.fu) : "Prognose: –", 13, { privacy: true, ...LEFT }));
    const gap = n => Spacer({ minLength: n, maxHeight: n });
    const top = (w, tight, btn = true) => VStack({ align: "leading", spacing: 0, width: w },
      HStack({ spacing: 8, height: 32, maxWidth: "infinity" }, label({ ...LEFT }), btn ? again : null),
      HStack({ spacing: 8, height: 41, align: "center" }, heroNum(34, true), arrow), tight ? null : gap(4), tight && down ? metaLine() : ylast(), Spacer({ minLength: 0 }), bar(w), gap(tight ? 3 : 6), foot(), tight ? null : gap(6), tight ? null : metaLine());
    if (f === "medium") return VStack(col, top(W - 40, true));
    const cw = f === "extraWide" ? (W - 72) / 2 : W - 40, HD = 160, rh = f === "extraWide" ? (H - 72) / 7 : f === "extraLarge" ? (H - 72 - HD - 16 - 130 - 16) / 5 : (H - 72 - HD - 16) / 3;
    const head = (w, h, btn) => VStack({ align: "leading", spacing: 0, width: w, height: h }, top(w, false, btn));
    const list = List({ id: "clubs", spacing: 0 }, Header({ height: 32, padding: { trailing: f === "extraWide" ? 32 : 0 } }, t("Vereine: Stand → 24 Uhr", 17, "semibold", { minScale: 0.8, ...LEFT })),
      s.clubs.length ? s.clubs.map(([name, n, fc], i) => HStack({ spacing: 12, height: rh, maxWidth: "infinity" }, t(i + 1 + ".", 15, "semibold", { width: 24, color: i ? S.gray : GOLD, monospacedDigit: true }), t(name, 15, i ? "regular" : "semibold", { privacy: true, ...LEFT }), t(num(n), 15, "semibold", { privacy: true, monospacedDigit: true, fixedSize: true, color: i ? "#FFFFFF" : GOLD }), second("→ ~" + num(fc), 15, { privacy: true, monospacedDigit: true, width: 64, frameAlign: "trailing" }))) : []);
    const empty = VStack({ align: "leading", spacing: 4, ...FULL, frameAlign: "topLeading" }, t("Vereine heute", 17, "semibold"), second("Noch kein Verkauf heute"));
    const chart = (w, h) => VStack({ align: "leading", spacing: 6, width: w, height: h }, second("Stück pro Stunde: heute und gestern", 13, LEFT),
      Chart({ type: "line", lineWidth: 2.5, data: s.yest.map((v, i) => ({ x: String(i), y: Math.max(0, v), series: "Gestern", color: TRACK })).concat(s.today.map((v, i) => ({ x: String(i), y: Math.max(0, v), series: "Heute", color: GOLD }))), xAxis: false, yAxis: false, legend: false, privacy: true, height: h - 24, maxWidth: "infinity" }));
    const rows = s.clubs.length ? list : empty;
    if (f === "extraWide") return HStack({ ...root, spacing: 32, align: "top" }, VStack({ align: "leading", spacing: 16, width: cw, maxHeight: "infinity" }, head(cw, HD, false), chart(cw, H - 40 - HD - 16)), ZStack({ align: "topTrailing", width: cw, maxHeight: "infinity" }, rows, again));
    if (f === "extraLarge") return VStack({ ...col, spacing: 16 }, head(cw, HD), chart(cw, 130), rows);
    return VStack({ ...col, spacing: 16 }, head(cw, HD), rows);
  },
  extraWide: ctx => widget.render(ctx),
  lockScreen: {
    circular: ctx => VStack({ spacing: 0 }, Text("Shop", { font: 13, color: "secondary" }), Text(ctx.state.at ? num(ctx.state.u) : "–", { font: 20, weight: "bold", lineLimit: 1, minScale: 0.6, privacy: true })),
    rectangular: ctx => { const s = ctx.state, has = s.at > 0; return VStack({ align: "leading", spacing: 0, maxWidth: "infinity", frameAlign: "leading" },
      Text("Webshop heute", { font: 15, weight: "semibold", lineLimit: 1 }),
      Text(has ? num(s.u) + " Stück " + (s.u > s.yu ? "↑" : s.u < s.yu ? "↓" : "=") + " gest. " + num(s.yu) : "Wartet auf Daten", { font: 15, lineLimit: 1, minScale: 0.6, privacy: true }),
      Text(!has ? "Prognose: –" : s.meta?.st === "down" ? "Meta-Traffic ⚠ " + s.meta.pct + " %" : "Prognose ~" + num(s.fu) + " Stück", { font: 15, lineLimit: 1, minScale: 0.6, color: "secondary", privacy: true })); },
    inline: ctx => Text(ctx.state.at ? "Shop " + num(ctx.state.u) + " Stk · ~" + num(ctx.state.fu) : "Webshop heute", { lineLimit: 1, privacy: true }),
  },
};
