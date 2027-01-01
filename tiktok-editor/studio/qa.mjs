// Automatische eindcontrole (Wes 2026-11-10, systeemanalyse A1/A2): schat per beat waar hij in beeld staat en
// verschuift hem als hij buiten beeld valt, over de ondertitels, achter de TikTok-knoppen of midden over het gezicht.
// Schattingen (geen pixelmeting): liever een beat te veel melden dan een fout missen.
const W = 1080, H = 1920;
const UI = [
  { n: "TikTok-knoppen rechts", x0: 950, y0: 880, x1: 1080, y1: 1680 },
  { n: "TikTok-beschrijving onderin", x0: 0, y0: 1690, x1: 1080, y1: 1920 },
  { n: "TikTok-tabs bovenin", x0: 0, y0: 0, x1: 1080, y1: 205 },
];
const inter = (a, b) => Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));
const area = (a) => Math.max(1, (a.x1 - a.x0) * (a.y1 - a.y0));
const len = (s) => String(s ?? "").length;

function box(b) {
  const sz = b.size;
  if (b.type === "pop") {
    const look = b.look ?? "sticker";
    const s = sz ?? (look === "impact" ? 170 : look === "big" ? 150 : look === "stamp" ? 120 : 46);
    const mono = look === "label";
    const w = len(b.text) * s * (mono ? 0.62 : 0.56) + (mono ? 90 : 40);
    const h = s * (mono ? 1.5 : 1.15) + (mono ? 36 : 0) + (b.sub ? 50 : 0);
    const x = b.x ?? 540, y = b.y ?? (look === "big" || look === "impact" ? 1040 : 1120);
    return { x0: x - w / 2, x1: x + w / 2, y0: y - h / 2, y1: y + h / 2, center: true };
  }
  if (b.type === "kinetic") { // 2026-12-01: schermbreed woord kon rechts buiten beeld vallen (Slimmer 27)
    const s = sz ?? 200, w = len(b.text) * s * 0.5 + 40, y = b.y ?? 560;
    return { x0: 540 - w / 2, x1: 540 + w / 2, y0: y - s * 0.55, y1: y + s * 0.55, center: true };
  }
  if (b.type === "stack") {
    const s = sz ?? 44, n = (b.items ?? []).length;
    const w = Math.max(...(b.items ?? [{ text: "" }]).map((i) => len(i.text))) * s * 0.62 + 52;
    const x = b.x ?? 70, y = b.y ?? 380;
    return { x0: x, x1: x + w, y0: y, y1: y + n * (s * 1.5 + 28) + (n - 1) * 16 };
  }
  if (b.type === "emoji") { const s = sz ?? 280, x = b.x ?? 780, y = b.y ?? 520; return { x0: x - s * 0.32, x1: x + s * 0.32, y0: y - s / 2, y1: y + s / 2, center: true, soft: true }; }
  if (b.type === "image") { const w = b.w ?? 560, x = b.x ?? 470, y = b.y ?? 300; return { x0: x - w / 2, x1: x + w / 2, y0: y, y1: y + w * 0.75 + 28, soft: true }; }
  if (b.type === "volgstempel") { const w = b.width ?? 900, x = b.x ?? 540, y = b.y ?? 980; return { x0: x - w / 2, x1: x + w / 2, y0: y - w * 0.28, y1: y + w * 0.28, center: true }; }
  if (b.type === "prompt") { const y = b.y ?? 230; return { x0: 50, x1: 1030, y0: y, y1: y + 190 }; }
  if (b.type === "checklist") { const w = b.w ?? 560, x = b.x ?? 540 - w / 2, y = b.y ?? 230; return { x0: x, x1: x + w, y0: y, y1: y + 90 + (b.items ?? []).length * 70 }; }
  if (b.type === "search") { const y = b.y ?? 250; return { x0: 60, x1: 1020, y0: y, y1: y + 118 + (b.suggestions?.length ? 50 + b.suggestions.length * 70 : 0) }; }
  if (b.type === "counter") { const s = b.size ?? 230, y = b.y ?? 330; return { x0: 160, x1: 920, y0: y, y1: y + s * 1.18 + 24 + (b.unit ? s * 0.5 : 0) + (b.sub ? 60 : 0) }; }
  if (b.type === "notes") { const y = b.y ?? 240, k = b.scale ?? 1, w = 920 * k; return { x0: 540 - w / 2, x1: 540 + w / 2, y0: y, y1: y + (170 + (b.items ?? []).length * 92) * k }; }
  return null;
}

function move(b, dx, dy) {
  if (dx) b.x = Math.round((b.x ?? (b.type === "stack" ? 70 : b.type === "emoji" ? 780 : b.type === "image" ? 470 : 540)) + dx);
  if (dy) b.y = Math.round((b.y ?? (b.type === "pop" ? ((b.look === "big" || b.look === "impact") ? 1040 : 1120) : b.type === "volgstempel" ? 980 : b.type === "stack" ? 380 : 230)) + dy);
}

export function qa(sb) {
  const report = [];
  const faces = sb.layout?.faces ?? [];
  const lfps = sb.layout?.fps ?? 4;
  const split = sb.split ?? [];
  const inSplit = (t) => split.some((c) => t >= c.start && t < c.end);
  const capY = (t) => (inSplit(t) ? 925 : typeof sb.captions?.y === "number" ? sb.captions.y : 1264);
  const faceAt = (t) => {
    const i = Math.max(0, Math.min(faces.length - 1, Math.floor(t * lfps)));
    for (let d = 0; d < 12; d++) { const f = faces[i - d] ?? faces[i + d]; if (f) return f; }
    return null;
  };
  const hidesCaps = (b) => b.type === "follow" || b.type === "chart" || (b.type === "volgstempel" && (b.y ?? 980) > 900);
  for (const b of sb.beats) {
    if (b.qa === false || b.type === "hook") continue;
    let bx = box(b);
    if (!bx) continue;
    const t = (b.start + b.end) / 2;
    const tag = `${b.type}${b.text ? ` '${b.text}'` : b.name ? ` '${b.name}'` : ""} @${b.start}s`;
    // 1a. te breed voor het beeld (gecentreerde tekst): kleiner maken i.p.v. verschuiven
    if ((b.type === "pop" || b.type === "kinetic") && bx.x1 - bx.x0 > W - 32) {
      const k = (W - 40) / (bx.x1 - bx.x0), old = b.size ?? 170;
      b.size = Math.floor(old * k); b.x = 540;
      report.push(`${tag}: te breed → letter ${old} → ${b.size}`); bx = box(b);
    }
    // 1. buiten beeld
    const dx = bx.x0 < 16 ? 16 - bx.x0 : bx.x1 > W - 16 ? W - 16 - bx.x1 : 0;
    if (dx && !bx.soft) { move(b, dx, 0); report.push(`${tag}: viel ${Math.round(Math.abs(dx))} px buiten beeld → verschoven`); bx = box(b); }
    // 2. over de ondertitels (alleen als die op dat moment zichtbaar zijn)
    const capsVisible = !sb.beats.some((o) => o !== b && hidesCaps(o) && t >= o.start && t < o.end) && !hidesCaps(b);
    if (capsVisible) {
      const cy = capY(t), cap = { x0: 60, x1: 1020, y0: cy - 10, y1: cy + 105 };
      if (inter(bx, cap) > 0.05 * area(bx)) {
        const dy = cap.y0 - 16 - bx.y1;
        move(b, 0, dy); report.push(`${tag}: stond over de ondertitels → ${Math.round(-dy)} px omhoog`); bx = box(b);
      }
    }
    // 3. achter TikTok-knoppen
    for (const z of UI) if (inter(bx, z) > 0.2 * area(bx)) report.push(`${tag}: valt deels achter ${z.n} (controleer)`);
    // 4. midden over het gezicht (niet tijdens split-screen; figuurtjes en foto's alleen melden)
    const f = !inSplit(t) && faceAt(t);
    if (f) {
      const [fx, fy, fw, fh] = f;
      const core = { x0: fx + fw * 0.15, x1: fx + fw * 0.85, y0: fy + fh * 0.2, y1: fy + fh * 1.0 };
      if (inter(bx, core) > 0.3 * area(bx)) {
        const h = bx.y1 - bx.y0, room = fy - 30 - h;
        // label dat bij een figuurtje/foto hoort (zelfde moment, raakt elkaar): niet wegzetten, alleen melden
        const attached = sb.beats.some((o) => o !== b && (o.type === "emoji" || o.type === "image") && o.start < b.end && o.end > b.start && box(o) && inter(bx, { ...box(o), y1: box(o).y1 + 140 }) > 0);
        if (!bx.soft && !attached && room >= 215) { move(b, 0, room - bx.y0); report.push(`${tag}: stond over je gezicht → boven je hoofd gezet`); }
        else report.push(`${tag}: raakt je gezicht (controleer in de stills)`);
      }
    }
  }
  // 1% #15 (2026-12-27, zeldzaam soort mens: notitie-kaart viel over de ogen, QA zei "alles vrij"):
  // de hele beat door (elke 0,25 s) meten of iets over je OGEN valt, met de echte gezichtspositie
  // (+10% marge voor jump-zooms en naar voren leunen). Alleen melden, niet verschuiven.
  if (faces.length) for (const b of sb.beats) {
    if (b.qa === false || ["hook", "volgstempel"].includes(b.type) || b.toestaan) continue;
    const bx = box(b); if (!bx) continue;
    let hit = null;
    for (let t = b.start + 0.05; t < b.end && !hit; t += 0.25) {
      if (inSplit(t)) continue;
      const f = faceAt(t); if (!f) continue;
      const [fx, fy, fw, fh] = f, cx = fx + fw / 2, cy = fy + fh / 2, g = 1.1;
      const eyes = { x0: cx - fw * 0.38 * g, x1: cx + fw * 0.38 * g, y0: cy - fh * 0.28 * g, y1: cy + fh * 0.02 * g };
      if (inter(bx, eyes) > 0.12 * area(eyes)) hit = t;
    }
    if (hit !== null) report.push(`${b.type}${b.text ? ` '${b.text}'` : b.title ? ` '${b.title}'` : ""} @${b.start}s: valt over je OGEN rond ${hit.toFixed(1)} s → hoger zetten, kleiner maken (scale) of korter laten staan`);
  }
  // overlays die elkaar raken op hetzelfde moment (melden)
  const vis = sb.beats.filter((b) => b.type !== "hook" && b.qa !== false && box(b));
  for (let i = 0; i < vis.length; i++) for (let j = i + 1; j < vis.length; j++) {
    const a = vis[i], c = vis[j];
    if (a.start < c.end && c.start < a.end) {
      const A = box(a), C = box(c);
      if (!A.soft && !C.soft && inter(A, C) > 0.15 * Math.min(area(A), area(C)))
        report.push(`${a.type} '${a.text ?? ""}' @${a.start}s en ${c.type} '${c.text ?? ""}' @${c.start}s overlappen elkaar (controleer)`);
    }
  }
  // A2: ondertitels – verborgen woorden en 'één'
  const hidden = sb.beats.filter(hidesCaps);
  const lost = (sb.words ?? []).filter((w) => hidden.some((h) => w.s >= h.start && w.s < h.end)).map((w) => w.w);
  if (lost.length) report.push(`ondertitels verborgen bij: "${lost.join(" ")}" (door ${hidden.map((h) => h.type).join(", ")})`);
  for (const w of sb.words ?? []) if (/^(één|eén|éen)\b/i.test(w.w)) report.push(`'${w.w}' @${w.s}s wordt 'een' in de ondertitels`);
  // Wes 2026-12-23: "typ nooit meer met streepjes op de e" -> geen é/è/ë/ê in tekst in beeld (Weer, niet Wéér)
  { const keys = ["text","sub","headline","comment","title","label","value","unit"];
    for (const b of sb.beats ?? []) { for (const k of keys) { const v = b[k]; if (typeof v === "string" && /[éèëê]/i.test(v)) report.push(`Accent op de e in ${b.type}.${k} "${v}" — Wes wil geen streepjes op de e: schrijf zonder accent`); }
      for (const it of b.items ?? []) if (/[éèëê]/i.test(it.text ?? "")) report.push(`Accent op de e in ${b.type}-item "${it.text}" — schrijf zonder accent`); } }
  // 1% #12 (2026-12-23): standaard 10–15 s (kortste video's houden 70–78% vast, 22–34 s maar ±20%) en max 3 effectmomenten
  { const ws = sb.words ?? []; const dur = ws.length ? ws[ws.length - 1].e : 0;
    // 1% #14 (2026-12-27, kijkcijfers: "Wat verbrandt het meest?" 25 s won van 17-18 s-video's): open vraag als hook, antwoord in de laatste 3 s; vraag-video mag 20-25 s
    const hook = (sb.beats ?? []).find(b => b.type === "hook"); const vraag = /\?/.test(hook?.text ?? "");
    if (hook && !vraag) report.push(`Hook "${hook.text}" is geen open vraag (1% #14): liever een vraag waarvan het antwoord pas in de laatste 3 s komt`);
    if (hook && /\btips?\b/i.test(hook.text ?? "") && !vraag) report.push(`Tip-lijst zonder vraag scoorde het laagst (5 tips kerstavond: 4,8 s kijktijd) — maak er een vraag van (1% #14)`);
    const max = vraag ? 25 : 16;
    if (dur > max) report.push(`Lengte ${dur.toFixed(1)} s — standaard is 10–15 s, vraag-video max 25 s (1% #12/#14): knip naar één punt`);
    const fx = (sb.beats ?? []).filter(b => !["hook","volgstempel"].includes(b.type)).length;
    if (fx > 4) report.push(`${fx} effectmomenten — max 3–4 in een korte video (1% #12): liever één sterk beeldmoment`); }
  // 1% (2026-12-15, kerst deel 3): kilogetal in de ondertitels = FYP-risico (TikTok leest ondertitels mee)
  {
    const ws = sb.words ?? [];
    for (let i = 0; i < ws.length; i++) {
      const a = (ws[i].w ?? "").toLowerCase(), b = (ws[i + 1]?.w ?? "").toLowerCase();
      if (/\d+\s*(kg|kilo)/.test(a) || (/^\d+[.,]?$/.test(a.replace(/[.,]$/, "")) && /^(kg|kilo|kilo's)/.test(b)) || /^(afvallen|afgevallen|gewichtsverlies)/.test(a))
        report.push(`FYP-risico: '${ws[i].w}${/^(kg|kilo)/.test(b) ? " " + ws[i + 1].w : ""}' @${ws[i].s}s staat in de ondertitels — leg aan Wes voor (weghalen of bewust laten staan)`);
    }
  }
  // 1% #2 (2026-12-01, kijkcijfers 9 video's: iedereen haakt af op 0:01): in seconde 0–1 maar één korte tekst
  const early = [];
  for (const b of sb.beats) {
    if (b.start >= 1.0 || b.end <= 0) continue;
    const txt = b.text ?? (b.words ?? []).join(" ");
    if (b.type === "hook") {
      if (txt) early.push(`hook '${txt}'`);
      if (b.sub && (b.subAt ?? b.start + 1.1) < 1.0) early.push(`serie-pil '${b.sub}'`);
      const n = String(txt).replace(/[\[\]*]/g, "").trim().split(/\s+/).filter(Boolean).length;
      if (b.end - b.start < 3) report.push(`hook '${txt}' staat maar ${(b.end - b.start).toFixed(1)} s in beeld — min 3 s (onderwerp moet blijven staan tot voorbij het afhaakmoment)`);
      if (n > 5) report.push(`hook '${txt}' heeft ${n} woorden — max 5, in 1 s te lezen`);
    } else if (txt && !["emoji", "mini"].includes(b.type)) early.push(`${b.type} '${txt}'`);
  }
  if (early.length > 1) report.push(`${early.length} teksten in de eerste seconde (${early.join(", ")}) — max 1: laat de rest na 1 s komen`);
  // 1%-verbetering 2026-11-30 (Wes: "elke keer 1% beter"): max 2 grote woorden per video, anders wordt het voorspelbaar
  const big = sb.beats.filter((b) => (b.type === "pop" && (b.look === "impact" || b.look === "big")) || b.type === "kinetic" || (b.type === "flyin" && b.text));
  if (big.length > 2 && sb.maxBig !== false) report.push(`${big.length} grote woorden (${big.map((b) => `'${b.text ?? (b.words ?? []).join(" ")}'`).join(", ")}) — regel is max 2; laat de rest dragen door je acties/knippen`);
  console.log(report.length ? "QA:\n  " + report.join("\n  ") : "QA: alles vrij (gezicht, ondertitels, randen, TikTok-knoppen)");
  return report;
}
