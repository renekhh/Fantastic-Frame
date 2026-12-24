// The Mac app "Verkaufsmonitor" writes this file every 5 minutes, its forecast once an hour (SharePoint: General Management > Verkaufsmonitor)
const FILE = "file:///b!LvTDRTIs4kaYQxWUgP3y8qvWOTmbmdpIocKnXpRUxT5shM5ke8ZvRoa9BWlGiRD5/Verkaufsmonitor/verkaufsmonitor.json";
const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const system = ({ ground = { light: "#FFFFFF", dark: "#1F1F1F" }, well = { light: "#F4F4F4", dark: "#2C2C2C" }, ink = { light: "#1A1A1A", dark: "#EFEFEF" }, gray = { light: "#1A1A1AB3", dark: "#EFEFEFB3" }, accent = ink, muted = { light: "#1A1A1A9E", dark: "#EFEFEF8C" } } = {}) => {
  const t = (s, font, weight, o = {}) => Text(String(s), { font, weight, color: ink, lineLimit: 1, ...o });
  return { ground, well, ink, gray, accent, muted, t, second: (s, font = 15, o = {}) => t(s, font, "regular", { color: gray, ...o }),
    root: { containerBackground: { linear: [ground, ground] }, tint: accent, color: ink, lineGap: 3, padding: 4, ...FULL } }; };
const P = (light, dark) => ({ light, dark });
// Fantastic Frames design system, cover look (asked): black, white, cover-muted, cover-accent blue; club colors as accents in the ranking; green and red for the trend
const INK = "#FFFFFF", BLUE = "#2F8FE5", GOLD = "#5AA8F0", UP = "#34C759", DOWN = "#FF6B5E", WARN = "#FF9F8A", TRACK = "#FFFFFF2E", LEFT = { maxWidth: "infinity", frameAlign: "leading" };
// chart on black: forecast in dim gray, the count in white
const C_FC = "#5C6676", C_NOW = "#2F8FE5";
// a tap anywhere opens the Shopify Live View of the shop (asked), so no refresh button
const GO = "https://admin.shopify.com/store/szda8q-gu/dashboards/live", go = n => Link(GO, n);
const CLUB = [["hsv", "#5B8FD6"], ["schalke", "#1F5FD1"], ["bvb", "#FDE100"], ["dortmund", "#FDE100"], ["bayern", "#DC052D"], ["gladbach", "#00A04F"]];
const clubColor = n => (CLUB.find(([k]) => n.toLowerCase().includes(k)) || [0, "#A8B0BC"])[1];
const S = system({ ground: "#000000", well: "#16181C", ink: INK, gray: "#A8B0BC", accent: INK, muted: "#A8B0BC" });
const { t, second, root } = S;

const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayKey = (ms, zone) => { const p = {}; for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date(ms))) p[type] = value; return p.year + "-" + p.month + "-" + p.day; };
const hm = (ms, zone) => formatOf("de-DE", { timeZone: zone, hour: "2-digit", minute: "2-digit" }).format(new Date(ms));
const num = v => new Intl.NumberFormat("de-DE", { maximumFractionDigits: 0 }).format(v);
const euro = v => num(Math.round(v)) + " €";
const n0 = v => (typeof v === "number" && isFinite(v) ? v : 0);
const chan = (c, f) => (c && typeof c === "object" ? { u: n0(c.u), yu: n0(c.yu), g: n0(c.g), fu: f && typeof f.u === "number" ? f.u : null, fg: f ? n0(f.g) : 0, ly: c.ly && typeof c.ly.est === "number" ? c.ly.est : null } : null);

widget = {
  layout: 2,
  initialState: { at: 0, day: "", sh: null, am: null, fh: null, hist: [], clubs: [], meta: null, mpct: null, ads: null },
  refreshMinutes: 5,
  async load(ctx) {
    const r = await connector.call("read_resource", { uri: FILE });
    let o = r.data && typeof r.data === "object" && !Array.isArray(r.data) ? r.data : null;
    if (!o || o.v == null) { try { o = JSON.parse(r.text); } catch (e) { o = null; } }
    if (!o || o.v !== 1 || typeof o.at !== "number") throw new Error("Verkaufsmonitor-Datei: unerwarteter Inhalt " + String(r.text).slice(0, 120));
    const fc = o.fc && typeof o.fc === "object" ? o.fc : null;
    Object.assign(ctx.state, { at: o.at, day: String(o.day || ""), sh: chan(o.shop, fc && fc.shop), am: chan(o.amz, fc && fc.amz), fh: fc && typeof fc.h === "number" ? fc.h : null,
      hist: (Array.isArray(fc && fc.hist) ? fc.hist : []).filter(Array.isArray).slice(-24).map(x => [n0(x[0]), n0(x[1]) + n0(x[2]), n0(x[3])]),
      clubs: (Array.isArray(o.clubs) ? o.clubs : []).filter(c => Array.isArray(c) && c[0] && c[0] !== "null" && n0(c[1]) + n0(c[2]) > 0).slice(0, 8).map(c => [String(c[0]), n0(c[1]), n0(c[2])]),
      meta: o.meta && o.meta.st ? String(o.meta.st) : null, mpct: o.meta && typeof o.meta.pct === "number" ? o.meta.pct : null,
      ads: o.ads && typeof o.ads.tot === "number" ? { tot: o.ads.tot, roas: typeof o.ads.roas === "number" ? o.ads.roas : null, rs: typeof o.ads.roasShop === "number" ? o.ads.roasShop : null, ra: typeof o.ads.roasAmz === "number" ? o.ads.roasAmz : null } : null });
  },
  actions: { async refresh(ctx) { await widget.load(ctx); } },
  leftOut: { small: ["refresh"], medium: ["refresh"], large: ["refresh"], extraLarge: ["refresh"] },
  render(ctx) {
    const s = ctx.state, f = ctx.family, W = ctx.width, H = ctx.height, z = ctx.timeZone, col = { ...root, align: "leading", spacing: 0 };
    const has = s.at > 0 && (s.sh || s.am), sh = s.sh || { u: 0, yu: 0, g: 0, fu: null, fg: 0 }, am = s.am || { u: 0, yu: 0, g: 0, fu: null, fg: 0 };
    const u = sh.u + am.u, yu = sh.yu + am.yu, fu = sh.fu != null || am.fu != null ? (sh.fu ?? sh.u) + (am.fu ?? am.u) : null, g = sh.g + am.g;
    const old = has && dayKey(s.at, z) !== dayKey(ctx.now, z), stale = has && ctx.now - s.at > 20 * 60000;
    const arrowOf = (a, b, font = 17) => Icon(a > b ? "trend-up" : a < b ? "trend-down" : "equals", { font, style: "bold", color: a > b ? UP : a < b ? DOWN : S.gray, label: a > b ? "Mehr als gestern" : a < b ? "Weniger als gestern" : "Wie gestern", hidden: !has });
    const label = (o = {}) => old ? second("Stand " + formatOf("de-DE", { timeZone: z, day: "numeric", month: "numeric" }).format(new Date(s.at)) + (f === "small" ? "" : ", " + hm(s.at, z)), 15, o)
      : stale ? second("Stand " + hm(s.at, z) + " Uhr", 15, o) : second(o.words || "FanBox heute", 15, o);
    const hero = (font, unit) => HStack({ spacing: 8, height: font * 1.2, align: "center" }, t(has ? num(u) + (unit ? " Stück" : "") : "–", font, "heavy", { contentTransition: "numericText", accentable: true, privacy: true, minScale: 0.7 }), arrowOf(u, yu));
    const fcText = (short) => fu == null ? (has ? "Prognose ab der nächsten vollen Stunde" : "Wartet auf die Mac-App") : (short ? "Prognose ~" : "Prognose bis 24 Uhr ~") + num(fu) + (s.fh != null ? " (Stand " + s.fh + " Uhr)" : "");
    const again = Button({ action: "refresh" }, Icon("arrow-clockwise", { label: "Aktualisieren", font: 17, style: "bold", color: S.gray, width: 32, height: 32, frameAlign: "topTrailing" }));
    // the motif: a track from 0 to the forecast, today's units fill it
    const bar = w => ZStack({ align: "leading", width: w, height: 10 }, Capsule({ fill: TRACK, width: w, height: 10 }),
      Capsule({ fill: BLUE, accentable: true, privacy: true, height: 10, width: Math.max(10, w * (has && fu > 0 ? Math.min(1, u / fu) : 0)) }));
    // the board: 1 row per channel, like a departure board
    // the board: 1 row per channel, like a departure board: name, today with its arrow, yesterday, the forecast in gold
    const board = w => VStack({ align: "leading", spacing: 2, width: w }, [["Webshop", s.sh], ["Amazon", s.am]].map(([name, c]) => HStack({ spacing: 8, height: 22, width: w },
      t(name, 15, "semibold", { ...LEFT }), HStack({ spacing: 4, width: 64, frameAlign: "trailing" }, t(has && c ? num(c.u) : "–", 15, "semibold", { privacy: true, monospacedDigit: true }), arrowOf(c ? c.u : 0, c ? c.yu : 0)),
      second(has && c ? "gest. " + num(c.yu) : "", 15, { privacy: true, monospacedDigit: true, width: 84, frameAlign: "trailing" }),
      t(has && c && c.fu != null ? "~" + num(c.fu) : "–", 15, "semibold", { color: GOLD, privacy: true, monospacedDigit: true, width: 48, frameAlign: "trailing" }))),
      // ad spend today and ROAS (revenue / spend), from the Mac app every 30 minutes
      HStack({ spacing: 8, height: 22, width: w }, t("Werbung", 15, "semibold", { ...LEFT }), t(ad ? euro(ad.tot) : "–", 15, "semibold", { privacy: true, monospacedDigit: true, width: 64, frameAlign: "trailing" }),
        second("ROAS", 15, { width: 84, frameAlign: "trailing" }), t(ad && ad.roas != null ? dec(ad.roas) : "–", 15, "semibold", { color: GOLD, privacy: true, monospacedDigit: true, width: 48, frameAlign: "trailing" })));
    const metaWarn = s.meta === "down", ad = s.ads && s.day === dayKey(ctx.now, z) ? s.ads : null;
    const euro = n => Math.round(n).toLocaleString("de-DE") + " €", dec = n => n.toLocaleString("de-DE", { maximumFractionDigits: 1 });
    if (f === "small") return VStack(col, go(VStack({ align: "leading", spacing: 2, maxWidth: "infinity", maxHeight: "infinity" }, label({ ...LEFT, height: 18 }), hero(48), second(has ? "Shop " + num(sh.u) + " · AMZ " + num(am.u) : "Stück heute", 13, { privacy: true, ...LEFT }), Spacer({ minLength: 0 }),
      metaWarn ? t("Meta-Traffic ⚠ " + s.mpct + " %", 13, "semibold", { color: WARN, ...LEFT }) : second(fu != null ? "Prognose ~" + num(fu) : "Prognose: –", 13, { privacy: true, ...LEFT }))));
    const gap = n => Spacer({ minLength: n, maxHeight: n });
    if (f === "medium") { const lw = W - 40 - 150 - 16;
      return VStack(col, go(VStack({ align: "leading", spacing: 0, maxWidth: "infinity", maxHeight: "infinity" }, HStack({ spacing: 8, height: 32, maxWidth: "infinity" }, label({ ...LEFT })),
        HStack({ spacing: 16, align: "top", maxWidth: "infinity" },
          VStack({ align: "leading", spacing: 0, width: lw }, hero(34, false), second(has ? "Stück, gest. " + num(yu) : "Stück heute", 15, { privacy: true, ...LEFT })),
          VStack({ align: "leading", spacing: 4, width: 150 }, [["Webshop", s.sh], ["Amazon", s.am]].map(([n, c]) => HStack({ spacing: 4, width: 150, height: 18 }, t(n, 13, "semibold", { ...LEFT }), t(has && c ? num(c.u) : "–", 13, "semibold", { privacy: true, monospacedDigit: true, fixedSize: true }), t(has && c && c.fu != null ? "~" + num(c.fu) : "", 13, "semibold", { color: GOLD, privacy: true, monospacedDigit: true, width: 40, frameAlign: "trailing" }))))),
        Spacer({ minLength: 0 }), bar(W - 40), gap(3), second(metaWarn ? "Meta-Traffic eingebrochen (" + s.mpct + " % vom Normal)" : ad ? "Werbung " + euro(ad.tot) + " · ROAS " + (ad.roas != null ? dec(ad.roas) : "–") + (fu != null ? " · Progn. ~" + num(fu) : "") : fcText(false), 13, { privacy: true, ...LEFT, color: metaWarn ? WARN : S.gray })))); }
    const top = (w, btn) => VStack({ align: "leading", spacing: 0, width: w },
      HStack({ spacing: 8, height: 32, maxWidth: "infinity" }, label({ ...LEFT, words: "FanBox-Stück heute" })),
      HStack({ spacing: 12, height: 41, maxWidth: "infinity" }, hero(34, false), Spacer({ minLength: 0 }),
        VStack({ align: "trailing", spacing: 1 }, t(fu != null ? "~" + num(fu) + " bis 24 Uhr" : "Prognose: –", 15, "bold", { color: "#000000", background: BLUE, cornerRadius: 6, padding: { horizontal: 8 }, height: 24, privacy: true }),
          second(metaWarn ? "Meta-Traffic ⚠ " + s.mpct + " %" : fu != null && s.fh != null ? "Prognose von " + s.fh + " Uhr" : has ? "ab der vollen Stunde" : "", 13, { color: metaWarn ? WARN : S.gray }))),
      gap(6), bar(w));
    const TOP = 32 + 41 + 6 + 10, BOARD = 3 * 22 + 4;
    const clubList = (rh, btnPad) => s.clubs.length ? List({ id: "clubs", spacing: 0 }, Header({ height: 32, padding: { trailing: btnPad ? 32 : 0 } }, go(t("Vereine: Stand → 24 Uhr", 17, "semibold", { minScale: 0.8, ...LEFT, height: 32 }))),
      s.clubs.map(([name, n, fc], i) => go(HStack({ spacing: 12, height: rh, maxWidth: "infinity" }, t(i + 1 + ".", 15, "semibold", { width: 24, color: i ? S.gray : GOLD, monospacedDigit: true }), Capsule({ fill: clubColor(name), width: 5, height: 18 }), t(name, 15, i ? "regular" : "semibold", { privacy: true, ...LEFT }),
        t(num(n), 15, "semibold", { privacy: true, monospacedDigit: true, fixedSize: true, color: INK }), second("→ ~" + num(fc), 15, { privacy: true, monospacedDigit: true, width: 64, frameAlign: "trailing" })))))
      : VStack({ align: "leading", spacing: 4, ...FULL, frameAlign: "topLeading" }, t("Vereine heute", 17, "semibold"), second(has ? "Noch kein Verkauf heute" : "Kommt mit den ersten Zahlen"));
    // forecast of each hour against the count at that hour
    const chart = (w, h) => s.hist.length >= 2 ? VStack({ align: "leading", spacing: 6, width: w, height: h }, HStack({ spacing: 6, height: 16 }, Capsule({ fill: C_FC, width: 14, height: 4 }), second("Prognose", 13, { fixedSize: true }), Spacer({ minLength: 6, maxWidth: 6 }), Capsule({ fill: C_NOW, width: 14, height: 4 }), second("Stand zur vollen Stunde", 13, { ...LEFT })),
        Chart({ type: "line", lineWidth: 2.5, data: s.hist.map(x => ({ x: String(x[0]), y: x[1], series: "Prognose", color: C_FC })).concat(s.hist.map(x => ({ x: String(x[0]), y: x[2], series: "Stand", color: C_NOW }))), yAxis: false, legend: false, axisColor: S.gray, privacy: true, height: h - 22, maxWidth: "infinity" }))
      : VStack({ align: "leading", spacing: 4, width: w, height: h }, t("Prognose und Stand je Stunde", 15, "semibold"), second("Der Verlauf füllt sich mit jeder vollen Stunde.", 13, { lineLimit: 2 }));
    if (f === "extraWide") { const cw = (W - 72) / 2;
      return HStack({ ...root, spacing: 32, align: "top" }, go(VStack({ align: "leading", spacing: 12, width: cw, maxHeight: "infinity" }, top(cw, false), board(cw), chart(cw, H - 40 - TOP - BOARD - 24))),
        VStack({ align: "leading", spacing: 0, width: cw, maxHeight: "infinity" }, clubList((H - 72) / 7, false))); }
    const cw = W - 40, xl = f === "extraLarge", CH = 150, rest = H - 40 - TOP - 12 - BOARD - 12 - (xl ? CH + 12 : 0) - 32, rh = rest / (xl ? 6 : 4);
    return VStack({ ...col, spacing: 12 }, go(VStack({ align: "leading", spacing: 12, width: cw }, top(cw, true), board(cw), xl ? chart(cw, CH) : null)), clubList(rh, false));
  },
  extraWide: ctx => widget.render(ctx),
  lockScreen: {
    circular: ctx => { const s = ctx.state, u = (s.sh ? s.sh.u : 0) + (s.am ? s.am.u : 0); return VStack({ spacing: 0 }, Text("FanBox", { font: 13, color: "secondary" }), Text(s.at ? num(u) : "–", { font: 20, weight: "bold", lineLimit: 1, minScale: 0.6, privacy: true })); },
    rectangular: ctx => { const s = ctx.state, has = s.at > 0, sh = s.sh || { u: 0, fu: null }, am = s.am || { u: 0, fu: null }, fu = sh.fu != null || am.fu != null ? (sh.fu ?? sh.u) + (am.fu ?? am.u) : null;
      return VStack({ align: "leading", spacing: 0, maxWidth: "infinity", frameAlign: "leading" }, Text("FanBox heute", { font: 15, weight: "semibold", lineLimit: 1 }),
        Text(has ? "Shop " + num(sh.u) + " · AMZ " + num(am.u) : "Wartet auf Daten", { font: 15, lineLimit: 1, minScale: 0.6, privacy: true }),
        Text(!has ? "Prognose: –" : s.meta === "down" ? "Meta-Traffic ⚠ " + s.mpct + " %" : fu != null ? "Prognose ~" + num(fu) + " Stück" : "Prognose: –", { font: 15, lineLimit: 1, minScale: 0.6, color: "secondary", privacy: true })); },
    inline: ctx => { const s = ctx.state, u = (s.sh ? s.sh.u : 0) + (s.am ? s.am.u : 0), fu = s.sh || s.am ? ((s.sh && s.sh.fu) ?? (s.sh ? s.sh.u : 0)) + ((s.am && s.am.fu) ?? (s.am ? s.am.u : 0)) : 0;
      return Text(s.at ? "FanBox " + num(u) + " · ~" + num(fu) : "FanBox heute", { lineLimit: 1, privacy: true }); },
  },
};
