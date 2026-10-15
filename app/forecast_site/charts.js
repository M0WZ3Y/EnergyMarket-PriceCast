"use strict";
// Shared by index.html and guide.html. Expects the page to define `lang` and `t(key)`.
const FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
// Thesis numeral convention: integers in Persian digits, decimals Latin and LTR-isolated.
const int = n => lang === "fa" ? String(n).replace(/\d/g, d => FA_DIGITS[d]) : String(n);
const dec = (n, d = 2) => {
  if (n == null || isNaN(n)) return "–";
  // whole numbers follow the integer rule (Persian digits in fa); decimals stay Latin, LTR-isolated
  if (d === 0 && lang === "fa") { const r = Math.round(n); return `<span class="num">${r < 0 ? "−" : ""}${int(Math.abs(r))}</span>`; }
  return `<span class="num">${Number(n).toFixed(d)}</span>`;
};
const pct = (n, d = 1) => `<span class="num">${Number(n).toFixed(d)}%</span>`;
const hh = h => lang === "fa" ? int(String(h).padStart(2, "0")) + ":۰۰" : String(h).padStart(2, "0") + ":00";
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
function dayLabel(iso) {
  const d = new Date(iso + "T12:00:00");
  return d.toLocaleDateString(lang === "fa" ? "fa-IR-u-ca-gregory" : "en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
}

// ---- SVG line chart with crosshair tooltip -------------------------------------------
function lineChart(el, { x, series, band, yFmt = v => v.toFixed(0), xFmt = v => v, height = 300, xTicks, yDomain, width = 760 }) {
  const W = width, H = height, m = { l: 48, r: 14, t: 10, b: 28 };
  const vals = series.flatMap(s => s.values.filter(v => v != null));
  if (band) vals.push(...band.lo.filter(v => v != null), ...band.hi.filter(v => v != null));
  let lo = yDomain ? yDomain[0] : Math.min(...vals), hi = yDomain ? yDomain[1] : Math.max(...vals); const pad = (hi - lo) * .08 || 1; lo -= pad; hi += pad;
  const X = i => m.l + (i / Math.max(1, x.length - 1)) * (W - m.l - m.r);
  const Y = v => m.t + (1 - (v - lo) / (hi - lo)) * (H - m.t - m.b);
  const ticks = niceTicks(lo, hi, 5);
  const path = vs => vs.map((v, i) => v == null ? null : `${X(i).toFixed(1)},${Y(v).toFixed(1)}`)
    .reduce((acc, p, i, arr) => p == null ? acc : acc + (i === 0 || arr[i - 1] == null ? "M" : "L") + p, "");
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img">`;
  for (const v of ticks) svg += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/>` +
    `<text x="${m.l - 8}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="var(--text-muted)">${esc(yFmt(v))}</text>`;
  if (lo < 0 && hi > 0) svg += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--axis)"/>`;
  const xt = xTicks || x.map((_, i) => i).filter(i => i % Math.ceil(x.length / 8) === 0);
  for (const i of xt) svg += `<text x="${X(i)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="var(--text-muted)">${esc(xFmt(x[i]))}</text>`;
  if (band) {
    const up = band.hi.map((v, i) => `${X(i)},${Y(v)}`).join("L"), dn = band.lo.map((v, i) => `${X(i)},${Y(v)}`).reverse().join("L");
    svg += `<path d="M${up}L${dn}Z" fill="var(--series-1-band)"/>`;
  }
  for (const s of series) svg += `<path d="${path(s.values)}" fill="none" stroke="${s.color}" stroke-width="2" ${s.dash ? 'stroke-dasharray="5 4"' : ""} stroke-linejoin="round" stroke-linecap="round"/>`;
  svg += `<line class="xh" y1="${m.t}" y2="${H - m.b}" stroke="var(--axis)" stroke-dasharray="3 3" visibility="hidden"/>`;
  for (const [k, s] of series.entries()) svg += `<circle class="dot d${k}" r="4.5" fill="${s.color}" stroke="var(--surface-1)" stroke-width="2" visibility="hidden"/>`;
  svg += `<rect x="${m.l}" y="0" width="${W - m.l - m.r}" height="${H}" fill="transparent"/></svg><div class="tip"></div>`;
  el.innerHTML = svg;
  const sv = el.querySelector("svg"), tip = el.querySelector(".tip"), xh = el.querySelector(".xh");
  const show = evt => {
    const r = sv.getBoundingClientRect(), px = (evt.clientX - r.left) * W / r.width;
    const i = Math.max(0, Math.min(x.length - 1, Math.round((px - m.l) / (W - m.l - m.r) * (x.length - 1))));
    xh.setAttribute("x1", X(i)); xh.setAttribute("x2", X(i)); xh.setAttribute("visibility", "visible");
    let rows = "";
    series.forEach((s, k) => {
      const dot = el.querySelector(`.d${k}`), v = s.values[i];
      if (v == null) { dot.setAttribute("visibility", "hidden"); return; }
      dot.setAttribute("cx", X(i)); dot.setAttribute("cy", Y(v)); dot.setAttribute("visibility", "visible");
      rows += `<div class="row"><span class="k">${esc(s.name)}</span><span>${dec(v)}</span></div>`;
    });
    if (band && band.lo[i] != null) rows += `<div class="row"><span class="k">${esc(t("band"))}</span><span>${dec(band.lo[i], 0)}–${dec(band.hi[i], 0)}</span></div>`;
    tip.innerHTML = `<b>${esc(xFmt(x[i]))}</b>${rows}`; tip.style.display = "block";
    const left = X(i) / W * r.width; tip.style.left = Math.min(r.width - tip.offsetWidth - 4, Math.max(0, left + 12)) + "px"; tip.style.top = "8px";
  };
  sv.addEventListener("mousemove", show);
  sv.addEventListener("mouseleave", () => { tip.style.display = "none"; xh.setAttribute("visibility", "hidden"); el.querySelectorAll(".dot").forEach(d => d.setAttribute("visibility", "hidden")); });
}
function niceTicks(lo, hi, n) {
  const step0 = (hi - lo) / n, mag = 10 ** Math.floor(Math.log10(step0)), f = step0 / mag;
  const step = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * mag, out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) out.push(+v.toFixed(6));
  return out;
}
const legend = items => `<div class="legend">${items.map(([cls, color, label]) => `<span><i class="${cls}" style="border-color:${color}"></i>${esc(label)}</span>`).join("")}</div>`;

