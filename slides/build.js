// Ghost Readers final presentation, Dec 10, 2026. Build: node build.js
const pptxgen = require("pptxgenjs");
// apply_theme.js comes from the pptx skill; point PPTX_SKILL at its folder.
const { applyTheme } = require((process.env.PPTX_SKILL || "/root/.claude/skills/synced/dab1f68b-34fe-4010-ad37-99317491ec7b_c221c6b1-88e3-4614-a3af-1a58d75bd5a8/pptx") + "/scripts/apply_theme.js");
const DATA = require("./deck_data.json");

// Design: every slide is a Wikipedia page. Page tabs above a serif title and rule;
// article furniture for the content: infobox and taxobox, table of contents, hatnotes,
// [citation needed], superscript references with a numbered list in the footer,
// wikitables with the Yes / Partial cells of comparison tables, article message boxes,
// a revision history, a guideline page, a talk page and a Main Page.
// Colors are Wikipedia's interface colors: link blue, red-link red for bots and ghost
// views, Main Page green and blue boxes. No Wikipedia logo or wordmark.
const THEME = {
  name: "Ghost Readers",
  headFontFace: "Cambria",
  bodyFontFace: "Arial",
  colors: {
    dk1: "202122", lt1: "FFFFFF", dk2: "54595D", lt2: "F8F9FA",
    accent1: "D73333", accent2: "3366CC", accent3: "EDAB00", accent4: "A2A9B1",
    accent5: "14866D", accent6: "C8CCD1", hlink: "3366CC", folHlink: "795CB2",
  },
};
const HEX = THEME.colors;
const HDR = "EAECF0", LINK = HEX.accent2, RED = HEX.accent1;
// Wikipedia's comparison-table cells ({{Yes}}, {{Partial}}) and Main Page boxes.
const YES = "9EFF9E", PARTIAL = "FFFFBB";
const MP = { green: { line: "CEF2E0", fill: "F5FFFA", head: "CEF2E0" }, blue: { line: "CEDFF2", fill: "F5FAFF", head: "CEDFF2" } };
const TAXO = "F3D6D6"; // taxobox band
const OUT = "ghost_readers_final.pptx"; // run from slides/: node build.js

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
  pres.title = "Ghost Readers: how much of Wikipedia's attention to cities is real?";
  pres.author = "Kevin Lin, Haozheng Liu, Haoyi Liu";
  pres.subject = "NYU Big Data Management and Analysis, final presentation, Dec 10, 2026";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------- layouts ----------
  // A Wikipedia page: tabs (added per slide) above a serif title and rule; a footer rule,
  // "References" and the slide's numbered references (REF below).
  const pageLayout = (title, footText) => pres.defineSlideMaster({
    title,
    background: { color: C.background1 },
    margin: [0.5, 0.5, 0.55, 0.5],
    slideNumber: { x: 9.0, y: 5.16, w: 0.5, h: 0.3, fontSize: 9, color: C.text2, align: "right" },
    objects: [
      { line: { x: 0.5, y: 0.92, w: 9.0, h: 0, line: { color: HEX.accent4, width: 0.75 } } },
      { line: { x: 0.5, y: 5.1, w: 9.0, h: 0, line: { color: HEX.accent6, width: 0.5 } } },
      { text: { text: footText, options: { x: 0.5, y: 5.16, w: 1.5, h: 0.3, fontSize: 9, bold: true, color: C.text1, margin: 0, valign: "middle" } } },
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.58, fontSize: 26, bold: false, color: C.text1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    ],
  });
  pageLayout("Content", "References");
  pageLayout("Content backup", "Backup · References");

  const chartText = {
    catAxisLabelColor: HEX.dk2, valAxisLabelColor: HEX.dk2, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: HEX.dk1,
    titleFontFace: "+mn-lt", titleFontSize: 12, titleColor: HEX.dk2,
  };
  const quietGrid = () => ({ valGridLine: { color: HDR, size: 0.5 }, catGridLine: { style: "none" } });
  const RECT = pres.shapes.RECTANGLE;
  let n = 0;

  // ---------- Wikipedia page furniture ----------
  // Page tabs, as above a Wikipedia article: namespace tabs on the left, views on the right.
  const tabW = t => 0.075 * t.length + 0.16;
  const tabs = (slide, { left = ["Article", "Talk"], sel, right = ["Read", "Edit", "View history"], view = "Read" } = {}) => {
    const on = sel || left[0];
    const put = (t, x, selected) => {
      slide.addText(t, { x, y: 0.04, w: tabW(t), h: 0.22, fontSize: 10, color: selected ? HEX.dk1 : LINK, margin: 0, valign: "middle", isTextBox: true, objectName: `tab ${t}` });
      if (selected) slide.addShape(pres.shapes.LINE, { x, y: 0.27, w: tabW(t) - 0.05, h: 0, line: { color: HEX.dk1, width: 1.5 }, objectName: `tab ${t} selected` });
    };
    let x = 0.5;
    left.forEach(t => { put(t, x, t === on); x += tabW(t) + 0.2; });
    let rx = 9.5;
    [...right].reverse().forEach(t => { rx -= tabW(t); put(t, rx, t === view); rx -= 0.2; });
  };
  const T = (slide, text, tabOpts) => { tabs(slide, tabOpts); slide.addText(text, { placeholder: "title" }); };
  // Inline runs: bold, link, superscript reference.
  const b = (t, o = {}) => ({ text: t, options: { bold: true, ...o } });
  const link = (t, o = {}) => ({ text: t, options: { color: LINK, ...o } });
  const sup = (t, o = {}) => ({ text: t, options: { superscript: true, color: LINK, ...o } });
  const txt = (t, o = {}) => ({ text: t, options: o });
  // Hatnote: indented italic line under a heading ("Main article: …", "For …, see …").
  const hatnote = (slide, runs, { x = 0.8, y = 0.98, w = 8.7, h = 0.26, fs = 11 } = {}) =>
    slide.addText(runs.map(r => typeof r === "string" ? { text: r, options: { italic: true, color: HEX.dk2 } } : { text: r.text, options: { italic: true, ...r.options } }),
      { x, y, w, h, fontSize: fs, margin: 0, valign: "middle", isTextBox: true, objectName: "hatnote" });
  // Plain Wikipedia box: light grey, grey border, square corners.
  const box = (slide, x, y, w, h, fill, name) => slide.addShape(RECT, {
    x, y, w, h, fill: { color: fill || HEX.lt2 }, line: { color: HEX.accent4, width: 0.75 }, objectName: name || `box ${++n}` });
  // Article message box: light panel with a colored bar on the left
  // (red = problem with the content, blue = notice).
  const ambox = (slide, x, y, w, h, color, name) => {
    slide.addShape(RECT, { x, y, w, h, fill: { color: HEX.lt2 }, line: { color: HEX.accent4, width: 0.75 }, objectName: name });
    slide.addShape(RECT, { x, y, w: 0.09, h, fill: { color }, line: { color, width: 0 }, objectName: name + " bar" });
  };
  // Infobox: title band, then label / value rows. Returns the bottom edge.
  const infobox = (slide, { x, y, w, title, rows, rowH = 0.3, labelW, fs = 12, name, band = HDR }) => {
    const lw = labelW || w * 0.46, h = 0.44 + rows.length * rowH + 0.06;
    slide.addShape(RECT, { x, y, w, h, fill: { color: HEX.lt2 }, line: { color: HEX.accent4, width: 0.75 }, objectName: name });
    slide.addShape(RECT, { x: x + 0.05, y: y + 0.05, w: w - 0.1, h: 0.32, fill: { color: band }, line: { color: band, width: 0 }, objectName: name + " title" });
    slide.addText(title, { x: x + 0.05, y: y + 0.05, w: w - 0.1, h: 0.32, fontSize: fs + 1, bold: true, align: "center", valign: "middle", color: C.text1, margin: 0, isTextBox: true });
    rows.forEach((r, i) => {
      const ry = y + 0.42 + i * rowH;
      if (i > 0) slide.addShape(pres.shapes.LINE, { x: x + 0.12, y: ry, w: w - 0.24, h: 0, line: { color: HDR, width: 0.75 }, objectName: `${name} rule ${i}` });
      slide.addText(r[0], { x: x + 0.12, y: ry, w: lw - 0.05, h: rowH, fontSize: fs, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
      slide.addText(r[1], { x: x + 0.12 + lw, y: ry, w: w - 0.24 - lw, h: rowH, fontSize: fs, color: r[2] || HEX.dk1, bold: !!r[3], valign: "middle", margin: 0, isTextBox: true });
    });
    return y + h;
  };
  // Wikitable: grey header row, light body, grey borders.
  const wikiHead = (cells) => cells.map(c => ({ text: c, options: { bold: true, color: HEX.dk1, fill: { color: HDR } } }));
  const wikiTable = (slide, rows, opts) => slide.addTable(rows, { fontSize: 12, color: HEX.dk1, fill: { color: HEX.lt2 }, border: { type: "solid", pt: 0.75, color: HEX.accent4 }, valign: "middle", ...opts });
  // Footer reference list: "1. ^ source   2. ^ source". raw = plain footer text instead.
  const REF = (slide, text, raw = false) => {
    const runs = raw ? [txt(text, { color: HEX.dk2 })] : text.split(" · ").flatMap((p, i, a) => [
      txt(`${i + 1}. `, { color: HEX.dk2 }), txt("^ ", { color: LINK, bold: true }), txt(p + (i < a.length - 1 ? "     " : ""), { color: HEX.dk2 })]);
    slide.addText(runs, { x: 2.05, y: 5.16, w: 6.85, h: 0.3, fontSize: 8.5, margin: 0, valign: "middle", isTextBox: true, objectName: "references" });
  };
  // Section heading as on an article: serif with a rule under it.
  const h2 = (slide, text, x, y, w) => {
    slide.addText(text, { x, y, w, h: 0.36, fontSize: 17, fontFace: THEME.headFontFace, color: HEX.dk1, valign: "bottom", margin: 0, isTextBox: true, objectName: `heading ${text}` });
    slide.addShape(pres.shapes.LINE, { x, y: y + 0.4, w, h: 0, line: { color: HEX.accent4, width: 0.75 }, objectName: `heading rule ${text}` });
  };
  // Main Page box: colored border, header band, content.
  const mpBox = (slide, { x, y, w, h, kind, title, runs, fs = 11 }) => {
    const k = MP[kind];
    slide.addShape(RECT, { x, y, w, h, fill: { color: k.fill }, line: { color: k.line, width: 1 }, objectName: title });
    slide.addShape(RECT, { x: x + 0.04, y: y + 0.04, w: w - 0.08, h: 0.28, fill: { color: k.head }, line: { color: k.line, width: 0.75 }, objectName: title + " header" });
    slide.addText(title, { x: x + 0.12, y: y + 0.04, w: w - 0.24, h: 0.28, fontSize: 12.5, bold: true, fontFace: THEME.headFontFace, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
    slide.addText(runs, { x: x + 0.12, y: y + 0.4, w: w - 0.24, h: h - 0.46, fontSize: fs, color: HEX.dk1, valign: "top", margin: 0, paraSpaceAfter: 3, isTextBox: true });
  };
  const bullets = (items, o = {}) => items.flatMap((it, i) => {
    const runs = Array.isArray(it) ? it : [txt(it)];
    // pptxgenjs writes paragraph properties per run and starts a new paragraph at every run
    // with a bullet, unless the runs carry an alignment: so every run gets both.
    return runs.map((r, j) => ({ text: r.text, options: { ...r.options, align: "left", bullet: o.number ? { type: "number" } : true, ...(j === runs.length - 1 && i < items.length - 1 ? { breakLine: true } : {}) } }));
  });

  // ---------- notes ----------
  const NOTE = (slide, backup, override, text) =>
    slide.addNotes(override || (backup ? text.replace(/^\[Speaker [^\]]*\]\s*/, "[Backup slide for questions] ") : text));

  // ---------- 1. Article page ----------
  const slide_title = (SEC, N) => {
    const s = pres.addSlide({ masterName: "Content", sectionTitle: SEC });
    T(s, "Ghost readers");
    s.addText("From Ghost Readers, an NYU Big Data study of Wikipedia pageviews", { x: 0.5, y: 0.97, w: 5.7, h: 0.24, fontSize: 10.5, color: HEX.dk2, margin: 0, valign: "middle", isTextBox: true });
    hatnote(s, ["This article is about automated visits counted as human readers. For readers of ghost stories, see ", link("Ghost story"), "."], { x: 0.8, y: 1.27, w: 5.4, h: 0.4 });
    s.addText([b("Ghost readers"), txt(" are automated visits that Wikipedia's bot filter labels as human. Studies of tourism and city attention count these views as people."),
      sup("[citation needed]", { italic: true }), txt(" We measure how many there are on 47,558 city, landmark, neighborhood and transit pages in five Wikipedias.")],
      { x: 0.5, y: 1.78, w: 5.65, h: 1.15, fontSize: 14, color: HEX.dk1, valign: "top", margin: 0, isTextBox: true });
    // Contents
    box(s, 0.5, 3.05, 2.85, 1.95, HEX.lt2, "contents");
    s.addText("Contents", { x: 0.5, y: 3.1, w: 2.85, h: 0.28, fontSize: 12, bold: true, align: "center", color: HEX.dk1, margin: 0, isTextBox: true });
    ["The 2025 relabel", "Data and method", "Result", "When you train matters", "Checks", "When the labels change", "Takeaways"].forEach((t, i) =>
      s.addText([txt(`${i + 1}`, { color: HEX.dk2 }), link("   " + t)], { x: 0.7, y: 3.42 + i * 0.22, w: 2.6, h: 0.22, fontSize: 11, margin: 0, valign: "middle", isTextBox: true }));
    // Cite this page
    s.addText([b("Cite this study", { breakLine: true }), txt("Lin, K., Liu, H., & Liu, H. (2026). ", { breakLine: false }), txt("Ghost readers: how much of Wikipedia's attention to cities is real?", { italic: true }),
      txt(" NYU Big Data Management and Analysis, final presentation, Dec 10, 2026. "), link("github.com/k4ju1/ghost-readers")],
      { x: 3.55, y: 3.08, w: 2.6, h: 1.9, fontSize: 10.5, color: HEX.dk1, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
    // Taxobox
    const tx = 6.35, tw = 3.15;
    box(s, tx, 0.97, tw, 3.98, HEX.lt2, "taxobox");
    s.addShape(RECT, { x: tx + 0.05, y: 1.02, w: tw - 0.1, h: 0.34, fill: { color: TAXO }, line: { color: TAXO, width: 0 }, objectName: "taxobox title" });
    s.addText("Ghost reader", { x: tx + 0.05, y: 1.02, w: tw - 0.1, h: 0.34, fontSize: 15, bold: true, align: "center", valign: "middle", color: HEX.dk1, margin: 0, isTextBox: true });
    s.addShape(RECT, { x: tx + 0.1, y: 1.43, w: tw - 0.2, h: 1.15, fill: { color: HEX.lt1 }, line: { color: HEX.accent6, width: 0.75 }, objectName: "taxobox image frame" });
    s.addChart(pres.charts.LINE, [
      { name: "As published", labels: DATA.daily.labels, values: DATA.daily.published },
      { name: "Estimated under the 2025 filter", labels: DATA.daily.labels, values: DATA.daily.detector },
    ], {
      x: tx + 0.12, y: 1.45, w: tw - 0.24, h: 1.11, chartColors: [HEX.accent4, RED], lineSize: 1.25, lineDataSymbol: "none",
      catAxisHidden: true, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 30,
      showLegend: false, objectName: "taxobox image: daily automated share",
      altText: "Line chart: daily automated share of the study's pages, Jan 1 to May 31, 2025, as published and as estimated under the new filter",
    });
    s.addText([txt("Automated share of the study's pages by day, Jan–May 2025: as published "), txt("(grey)", { color: HEX.dk2 }), txt(" and estimated under the 2025 filter "), txt("(red)", { color: RED })],
      { x: tx + 0.1, y: 2.62, w: tw - 0.2, h: 0.4, fontSize: 8.5, color: HEX.dk1, align: "center", valign: "top", margin: 0, isTextBox: true });
    s.addShape(RECT, { x: tx + 0.05, y: 3.07, w: tw - 0.1, h: 0.24, fill: { color: TAXO }, line: { color: TAXO, width: 0 }, objectName: "classification band" });
    s.addText("Scientific classification", { x: tx + 0.05, y: 3.07, w: tw - 0.1, h: 0.24, fontSize: 10.5, bold: true, align: "center", valign: "middle", color: HEX.dk1, margin: 0, isTextBox: true });
    [["Kingdom:", "Web traffic"], ["Class:", "Automated"], ["Order:", "Labeled human"], ["Habitat:", "Landmark and transit pages"], ["Detected by:", "The 2025 bot filter"], ["Population:", "1.3% of “human” views"]].forEach((r, i) => {
      const y = 3.36 + i * 0.255;
      s.addText(r[0], { x: tx + 0.15, y, w: 0.95, h: 0.25, fontSize: 10, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
      s.addText(r[1], { x: tx + 1.1, y, w: tw - 1.2, h: 0.25, fontSize: 10, color: i === 5 ? RED : HEX.dk1, bold: i === 5, valign: "middle", margin: 0, isTextBox: true });
    });
    REF(s, "results/trend_daily.csv · results/detector_metrics.json");
    s.addNotes(N);
  };

  // ---------- 2. Revision history ----------
  const slide_relabel = (SEC, N) => {
    const s = pres.addSlide({ masterName: "Content", sectionTitle: SEC });
    T(s, "In 2025 Wikimedia overwrote its own labels", { view: "View history" });
    s.addText("Revision history of the bot labels in the pageview dumps, newest first", { x: 0.5, y: 0.98, w: 6.1, h: 0.26, fontSize: 11, color: HEX.dk2, margin: 0, valign: "middle", isTextBox: true });
    const cp = [txt("(", { color: HEX.dk2 }), link("cur"), txt(" | ", { color: HEX.dk2 }), link("prev"), txt(")  ", { color: HEX.dk2 })];
    const dots = txt("  . .  ", { color: HEX.dk2 });
    const rev = [
      [link("Nov 2026"), dots, txt("(relabeled Jun 20 – Sep 7, 2026, 80 days; announced Nov 19)", { italic: true, color: HEX.dk2 })],
      [link("May 2026"), dots, txt("(relabeled Jan 1 – Apr 6, 2026, 96 days; no announcement found)", { italic: true, color: HEX.dk2 })],
      [link("Apr 2026"), dots, txt("(relabeled Dec 1–31, 2025, 31 days; no announcement found)", { italic: true, color: HEX.dk2 })],
      [link("Sep 26 – Oct 7, 2025", { bold: true }), dots, txt("(+48.7% automated on Mar 21)", { bold: true, color: "006400" }), dots,
        txt("(new bot filter: relabeled Mar 21 – Aug 28, 2025, 161 days; announced Oct 17)", { italic: true, color: HEX.dk2 })],
      "deleted",
      [link("Jan 2025"), dots, txt("(relabeled Jul 5 – Dec 4, 2024, 153 days; no announcement found)", { italic: true, color: HEX.dk2 })],
    ];
    let y = 1.32;
    rev.forEach((r, i) => {
      const h = i === 3 ? 0.5 : 0.34;
      if (i === 3) s.addShape(RECT, { x: 0.45, y: y - 0.03, w: 6.2, h: h + 0.06, fill: { color: "FEF6E7" }, line: { color: "FEF6E7", width: 0 }, objectName: "the 2025 relabel" });
      const runs = r === "deleted"
        ? [txt("(cur | prev)  ", { color: HEX.accent4 }), txt("Mar 21 – Aug 28, 2025, as labeled by the old filter", { strike: "sngStrike", color: HEX.accent4 }), txt("  (revision deleted)", { italic: true, color: HEX.dk2 })]
        : [...cp, ...r];
      s.addText(runs, { x: 0.5, y, w: 6.1, h, fontSize: 10.5, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true, objectName: `revision ${i + 1}` });
      y += h + 0.08;
    });
    s.addChart(pres.charts.LINE, [{ name: "Automated share (%)", labels: DATA.monthly.labels, values: DATA.monthly.share }], {
      x: 6.75, y: 1.0, w: 2.85, h: 2.85, ...chartText, ...quietGrid(), catAxisLabelFontSize: 9, valAxisLabelFontSize: 9, titleFontSize: 10,
      chartColors: [RED], lineSize: 1.75, lineDataSymbol: "none", showTitle: true, title: "Automated share of all Wikipedia views, monthly (%)",
      showLegend: false, catAxisLabelFrequency: 12, valAxisMinVal: 0, valAxisMaxVal: 50, valAxisMajorUnit: 10, objectName: "monthly automated share chart",
    });
    ambox(s, 0.5, 4.02, 9.0, 0.95, LINK, "notice: our way in");
    s.addText([txt("The old labels for Mar 21 – Aug 28, 2025 are gone, so old and new labels cannot be compared on the same traffic. "),
      b("Our way in:", { color: LINK }), txt(" learn the new filter on Mar 21 – Apr 3, 2025, and apply it to Jan 1 – Mar 20, the last days with old labels.")],
      { x: 0.75, y: 4.07, w: 8.6, h: 0.85, fontSize: 13, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
    REF(s, "results/dump_regeneration_windows.csv · Pageviews API, monthly · Diff, Oct 17, 2025 · Diff, Nov 19, 2026");
    s.addNotes(N);
  };

  // ---------- 3. Data and method ----------
  const slide_dataMethod = (SEC, N) => {
    const s = pres.addSlide({ masterName: "Content", sectionTitle: SEC });
    T(s, "14.6 billion lines, one model that translates labels");
    hatnote(s, ["Main articles: ", link("Method"), " and ", link("Pipeline"), " (report, sections 4 and 5)"], { w: 5.3 });
    s.addText([txt("We read every line of 302 daily dump files and kept the 0.19% that belong to our pages."), sup("[1]"),
      txt(" A relabel moves views between "), b("user"), txt(" and "), b("automated"), txt(" but leaves their sum alone, so the model learns only from the total."), sup("[2]")],
      { x: 0.5, y: 1.32, w: 5.6, h: 0.85, fontSize: 13, color: HEX.dk1, valign: "top", margin: 0, isTextBox: true });
    s.addText(bullets([
      [b("Features from the total: "), txt("hourly shape, devices, spikes, other languages; 12 per page and day.")],
      [b("Learn the new filter: "), txt("gradient-boosted trees predict each page-day's automated share, trained on Mar 21 – Apr 3, 2025.")],
      [b("Translate Jan 1 – Mar 20:")],
    ], { number: true }), { x: 0.5, y: 2.28, w: 5.6, h: 1.45, fontSize: 13, color: HEX.dk1, valign: "top", margin: 0, paraSpaceAfter: 6, isTextBox: true });
    s.addText("ghost views = predicted share × total views − old automated views", { x: 0.5, y: 3.8, w: 5.6, h: 0.45, fontSize: 14, italic: true, fontFace: THEME.headFontFace, color: HEX.dk1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "formula" });
    s.addText("Net over all page-days. A lower bound: bots the 2025 filter also misses stay invisible.", { x: 0.5, y: 4.3, w: 5.6, h: 0.35, fontSize: 11, color: HEX.dk2, align: "center", valign: "middle", margin: 0, isTextBox: true });
    infobox(s, { x: 6.3, y: 1.0, w: 3.2, title: "Ghost Readers pipeline", name: "pipeline infobox", labelW: 1.1, rowH: 0.3, fs: 11, rows: [
      ["Period", "Jan 1 – May 31, 2025"],
      ["Days", "151"],
      ["Dump files", "302 (162.9 GB)"],
      ["Lines read", "14.58 B, 0 malformed"],
      ["Kept", "27.6 M lines (0.19%)"],
      ["Pages", "47,558 (5 Wikipedias)"],
      ["Model", "Spark MLlib GBT"],
      ["Size", "80 trees, depth 5"],
      ["Trained on", "Mar 21 – Apr 3, 2025"],
      ["Scores", "Jan 1 – Mar 20, 2025", RED, true],
    ] });
    REF(s, "results/prefilter_report.csv · pipeline/train_detector.py");
    s.addNotes(N);
  };

  // ---------- 4. Result ----------
  const slide_resultMain = (SEC, N) => {
    const s = pres.addSlide({ masterName: "Content", sectionTitle: SEC });
    T(s, "1.3% of “human” views were bots by the 2025 rule");
    s.addText([txt("1.3%", { fontSize: 60, bold: true, color: RED, fontFace: THEME.headFontFace }), sup("[1]", { fontSize: 22 })],
      { x: 0.5, y: 1.0, w: 3.7, h: 1.0, valign: "middle", margin: 0, isTextBox: true });
    s.addText("3.69 M of 289.3 M reported human views\nJan 1 – Mar 20, 2025", { x: 0.5, y: 2.02, w: 3.7, h: 0.48, fontSize: 13, color: HEX.dk1, valign: "top", margin: 0, isTextBox: true });
    infobox(s, { x: 0.5, y: 2.6, w: 3.7, title: "Ghost share, by Wikipedia", name: "wiki infobox", labelW: 1.6, rowH: 0.27, fs: 12, rows: [
      ["Portuguese", "2.6%", RED, true], ["English", "1.5%"], ["German", "1.3%"], ["Spanish", "0.2%"], ["French", "−0.1%"], ["Jan → Mar", "0.9 → 1.4 → 1.7%"],
    ] });
    s.addChart(pres.charts.BAR, [{ name: "Ghost share (%)", labels: ["Landmarks", "Transit stations", "Cities", "Neighborhoods"], values: [2.7, 2.2, 0.65, 0.2] }], {
      x: 4.55, y: 1.05, w: 5.0, h: 3.3, barDir: "bar", ...chartText, ...quietGrid(), chartColors: [RED], showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0.0#\"%\"", showTitle: true, title: "Ghost share by page type (%)", showLegend: false, catAxisOrientation: "maxMin",
      valAxisMinVal: 0, valAxisMaxVal: 3.5, valAxisMajorUnit: 1, valAxisLabelFormatCode: "0", barGapWidthPct: 60, objectName: "ghost share by type chart",
    });
    s.addText([txt("95% intervals: landmarks 2.5–2.9%, transit 1.2–2.8%, cities 0.46–0.82%; neighborhoods −3.6–2.4%, too uncertain to rank."), sup("[3]")],
      { x: 4.6, y: 4.42, w: 4.9, h: 0.55, fontSize: 11, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/detector_metrics.json · results/ghost_by_wiki.csv · results/ghost_by_type.csv");
    s.addNotes(N);
  };

  // ---------- 5. Training window ----------
  const slide_window = (SEC, MC = "Content", BACKUP = false, N = null) => {
    const s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Bots kept growing, so when you train matters");
    hatnote(s, ["Main article: ", link("Validation: training window"), " (report, section 7)"]);
    const wkLabels = ["3/21", "3/28", "4/4", "4/11", "4/18", "4/25", "5/2", "5/9", "5/16", "5/23"];
    s.addChart(pres.charts.LINE, [{ name: "Automated share (%)", labels: wkLabels, values: DATA.weekly.share.slice(0, 10) }], {
      x: 0.4, y: 1.3, w: 4.6, h: 3.65, ...chartText, ...quietGrid(), chartColors: [RED], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 6,
      showValue: true, dataLabelPosition: "t", dataLabelFormatCode: "0.0", showTitle: true, title: "Our pages, new filter: automated share by week starting (%)",
      showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 25, valAxisMajorUnit: 5, catAxisLabelFrequency: 1, objectName: "weekly automated share chart",
    });
    const rows = [
      wikiHead(["Training days", "Next-week error", "Ghost share"]),
      ["Mar 21–27 (7)", "+0.5%", "1.3%"],
      [{ text: "Mar 21 – Apr 3 (14, used)", options: { bold: true } }, { text: "−18.9%", options: { bold: true } }, { text: "1.3%", options: { bold: true } }],
      ["Mar 21 – Apr 17 (28)", "−12.4%", "2.1%"],
      ["Mar 21 – May 24 (65)", "−40.1%", { text: "5.7%", options: { bold: true, color: RED } }],
    ];
    wikiTable(s, rows, { x: 5.25, y: 1.35, w: 4.25, colW: [2.2, 1.1, 0.95], rowH: 0.36, objectName: "training window table" });
    s.addText("Trained on April–May, the detector carries the peak's bot level back into January–March: the estimate quadruples, and its error on the Mar 20 → 21 comparison doubles.",
      { x: 5.25, y: 3.5, w: 4.25, h: 1.45, fontSize: 13, color: HEX.dk1, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/trend_daily.csv · results/training_window_sensitivity.csv");
    NOTE(s, BACKUP, N, "[Speaker 3, about 1.5 min] This was our biggest surprise. Under the same new filter, the automated share of our pages nearly tripled in ten weeks, from 7.4 percent in the first week after the switch to 21.5 percent in the week of May 23. A detector learns how often a page-day like this one was a bot, so it carries the bot level of its training period into the days it scores. If we train on all of April and May, the estimate for January to March becomes 5.7 percent, four times higher, and it fails the natural experiment. Training on the one or two weeks next to the switch gives 1.3 percent either way. That is the number we report, and we show the whole table so you can see the dependence. Every window also underestimates the following week, because bots kept growing.");
  };

  // ---------- 6. Checks as a comparison table ----------
  const slide_checks = (SEC, MC = "Content", BACKUP = false, N = null) => {
    const s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Does it hold up? Four checks, one tie");
    const v = (t, fill) => ({ text: t, options: { bold: true, align: "center", fill: { color: fill } } });
    const rows = [
      wikiHead(["Check", "What we found", "Passed?"]),
      [b("Held-out week, Apr 4–10"), "Error 0.042 vs. 0.060 for the baseline; automated views 19% too low, because bots kept growing", v("Yes", YES)],
      [b("Natural experiment, 19,204 pages"), "Correlates 0.725 with the next week, the same as the raw old labels", v("Tie", PARTIAL)],
      [b("Invariance at the switch"), "User + automated changed 1.02× a normal day; automated alone 1.14×", v("Yes", YES)],
      [b("Injected fake bots"), "Found 24–52% of bursts and 7–29% of flat traffic; none that copy the human rhythm", v("Partial", PARTIAL)],
    ];
    wikiTable(s, rows, { x: 0.5, y: 1.12, w: 9.0, colW: [2.35, 5.4, 1.25], fontSize: 14, rowH: [0.4, 0.72, 0.72, 0.72, 0.72], objectName: "checks comparison table" });
    hatnote(s, ["See also: ", link("Some bots slip past both filters"), " (slide 9) · ", link("Talk:Ghost readers"), " for limits (slide 10)"], { x: 0.5, y: 4.55, w: 9.0, h: 0.3 });
    REF(s, "results/detector_metrics.json · results/invariance_check_pages.csv · results/injection_test.csv");
    NOTE(s, BACKUP, N, "[Speaker 3, about 1.5 min] We have no ground truth for bots, so we check four ways. One: on the week after the training window, the detector beats a simple per-language baseline, but it underestimates automated views by 19 percent, again because bots were growing. Two, the natural experiment: the last week before the switch and the first week after are the same season, different filter. Our predicted share for the old week should match the actual share of the new week. It correlates 0.725, exactly as well as the raw old labels. On cities alone it won, 0.70 against 0.65; on the full page set it is a tie, and we report that. Three: the total is stable across the switch, which the method assumes. Four: we inject fake bot traffic. Bursts are found, flat traffic partly, and bots that copy human rhythm not at all.");
  };

  // ---------- 7. Guideline page ----------
  const slide_labels = (SEC, MC = "Content", BACKUP = false, N = null) => {
    const s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Ghost Readers:When the labels change", { left: ["Project page", "Talk"] });
    box(s, 0.5, 1.03, 6.6, 0.62, HEX.lt2, "guideline notice");
    s.addText([txt("This page documents a "), b("Ghost Readers guideline"), txt(". Wikimedia announced label changes in 2020, 2025 and 2026, and both recent changes reached the files before the announcement.")],
      { x: 0.65, y: 1.06, w: 6.35, h: 0.56, fontSize: 11.5, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
    box(s, 0.5, 1.75, 6.6, 0.52, HEX.lt2, "nutshell");
    s.addText([b("This page in a nutshell: "), txt("never mix days labeled by different filters; compare them only through a model of the total.")],
      { x: 0.65, y: 1.78, w: 6.35, h: 0.46, fontSize: 12, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
    box(s, 7.3, 1.03, 2.2, 1.24, HEX.lt2, "shortcuts");
    s.addText("Shortcuts", { x: 7.3, y: 1.07, w: 2.2, h: 0.24, fontSize: 10.5, bold: true, align: "center", color: HEX.dk1, margin: 0, isTextBox: true });
    ["GR:DETECT", "GR:KEEP", "GR:NOMIX", "GR:TRANSLATE"].forEach((t, i) =>
      s.addText(t, { x: 7.3, y: 1.32 + i * 0.22, w: 2.2, h: 0.22, fontSize: 10.5, align: "center", color: LINK, margin: 0, isTextBox: true }));
    s.addText(bullets([
      [b("Detect."), txt(" Check every file's date, size and checksum before each run; count every line by format.")],
      [b("Keep versions."), txt(" Never overwrite a file; every row records its file and parser version.")],
      [b("Never mix regimes."), txt(" Tag each day with the filter that labeled it; train within one.")],
      [b("Translate."), txt(" Compare regimes only through the model built on total traffic.")],
    ], { number: true }), { x: 0.5, y: 2.42, w: 9.0, h: 1.75, fontSize: 14, color: HEX.dk1, valign: "top", margin: 0, paraSpaceAfter: 5, isTextBox: true });
    s.addText(bullets([
      "2026: we saw rewritten files on Nov 17; Wikimedia posted on Nov 19.",
      "The format check found 10.4% of lines with page ID “null”; 296 of 302 file totals equal the API exactly.",
    ]), { x: 0.5, y: 4.0, w: 9.0, h: 0.72, fontSize: 12, color: HEX.dk2, valign: "top", margin: 0, paraSpaceAfter: 3, isTextBox: true });
    REF(s, "results/dump_regeneration_windows.csv · results/prefilter_report.csv · Diff, Nov 19, 2026");
    NOTE(s, BACKUP, N, "[Speaker 1, about 1 min. Danny asked for this.] What if new labels or format changes make new data look different from old data? It already happened three times: the automated label in 2020, the 2025 reclassification, and a new system called KAPOW in 2026. In both recent cases the files changed before the announcement, so we do not wait for announcements. Four rules. Detect: a manifest of every file's date, size and checksum, checked before each run, and every line counted by format check, so a new format shows up as a jump. That is how we found 10 percent of lines with a page ID of null. Keep every version. Never mix label regimes. And translate between regimes only through our model, built on the total that both labels agree on.");
  };

  // ---------- 8. Main Page ----------
  const slide_takeaways = (SEC, N) => {
    const s = pres.addSlide({ masterName: "Content", sectionTitle: SEC });
    T(s, "Main Page", { left: ["Main Page", "Talk"] });
    s.addShape(RECT, { x: 0.5, y: 1.0, w: 9.0, h: 0.56, fill: { color: "F6F6F6" }, line: { color: "DDDDDD", width: 0.75 }, objectName: "welcome banner" });
    s.addText([txt("Welcome to ", { fontFace: THEME.headFontFace, fontSize: 20 }), link("Ghost Readers", { fontFace: THEME.headFontFace, fontSize: 20 }), txt(",", { fontFace: THEME.headFontFace, fontSize: 20, breakLine: true }),
      txt("the study of Wikipedia's readers that anyone can check · 14.58 billion lines · 47,558 pages", { fontSize: 11, color: HEX.dk2 })],
      { x: 0.5, y: 1.0, w: 9.0, h: 0.56, align: "center", valign: "middle", color: HEX.dk1, margin: 0, isTextBox: true });
    const L = 0.5, R = 5.08, W = 4.42;
    mpBox(s, { x: L, y: 1.65, w: W, h: 1.6, kind: "green", title: "From today's featured article", runs: [
      b("Ghost readers"), txt(" are bots that Wikipedia's filter counts as human. By the 2025 filter, "), b("1.3%"),
      txt(" of the “human” views on 47,558 city-related pages from Jan 1 to Mar 20, 2025 were bots, and "), b("2.7%"),
      txt(" on landmark pages. Some bots pass both filters, so this is a lower bound. ("), link("Full article…"), txt(")"),
    ] });
    mpBox(s, { x: L, y: 3.33, w: W, h: 1.7, kind: "green", title: "Did you know …", fs: 10.5, runs: bullets([
      [txt("… that on Mar 23, 2025, "), link("Angkor Wat"), txt(" and "), link("Petra"), txt(" got 302,547 “human” views whose hourly curves moved together (r = 0.990)?")],
      [txt("… that ranking cities by corrected views changes almost nothing (Spearman ≥ 0.9985)?")],
      [txt("… that three obscure "), link("redirects"), txt(" got 106,032 views in March 2025 and almost none in any other month?")],
    ]) });
    mpBox(s, { x: R, y: 1.65, w: W, h: 1.6, kind: "blue", title: "In the news", runs: bullets([
      [b("Bots outgrow the filter: "), txt("under one filter, the automated share of the study's pages rose ×2.9 in ten weeks (7.4% to 21.5% a week), so the training period decides the estimate.")],
      [b("Wikimedia relabels again: "), txt("files for Jun 20 – Sep 7, 2026 were rewritten in November 2026.")],
    ]) });
    mpBox(s, { x: R, y: 3.33, w: W, h: 1.7, kind: "blue", title: "On this day: March 21", fs: 10.5, runs: bullets([
      [b("2025", { color: LINK }), txt(" – Wikimedia's new bot filter starts labeling pageviews; the old labels for Mar 21 – Aug 28 are overwritten that autumn.")],
      [b("2025", { color: LINK }), txt(" – The equinox sunrise draws 85,453 visitors to "), link("Angkor Wat"), txt(" over Mar 21–23.")],
    ]) });
    REF(s, "Code, data and results: github.com/k4ju1/ghost-readers · Questions? Backup slides follow.", true);
    s.addNotes(N);
  };

  // ---------- backup: pipeline, method, limits (talk page) ----------
  const slide_pipeline = (SEC, MC = "Content", BACKUP = false, N = null) => {
    const s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "14.6 billion lines in, 42,915 pages out");
    [["151", "days, Jan 1 – May 31, 2025"], ["162.9 GB", "302 compressed dump files"], ["14.58 B", "lines read, none malformed"], ["47,558", "pages in 5 Wikipedias"]].forEach((st, i) => {
      const x = 0.5 + i * 2.3;
      s.addText(st[0], { x, y: 1.05, w: 2.1, h: 0.55, fontSize: 28, bold: true, color: LINK, fontFace: THEME.headFontFace, valign: "middle", margin: 0, isTextBox: true });
      s.addText(st[1], { x, y: 1.62, w: 2.05, h: 0.5, fontSize: 13, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    });
    [["Wikidata", "Cities ≥ 100k people, landmarks, neighborhoods, transit"], ["Laptop scan", "Count every line, keep listed pages (0.19%)"],
      ["Spark parse", "Broadcast join on page ID: 27.3 M rows"], ["Features", "Hourly shape, devices, spikes, languages"], ["Detector", "Gradient-boosted trees, then checks"]].forEach((st, i) => {
      const x = 0.5 + i * 1.84;
      box(s, x, 2.5, 1.66, 2.45, HEX.lt2, `pipeline step ${i + 1}`);
      s.addText(`${i + 1}`, { x, y: 2.6, w: 1.66, h: 0.55, fontSize: 28, bold: true, color: i === 4 ? RED : LINK, fontFace: THEME.headFontFace, align: "center", valign: "middle", margin: 0, isTextBox: true });
      s.addText([b(st[0], { fontSize: 15, breakLine: true }), txt(st[1], { fontSize: 12, color: HEX.dk2 })],
        { x: x + 0.12, y: 3.25, w: 1.42, h: 1.6, color: HEX.dk1, valign: "top", align: "center", margin: 0, isTextBox: true });
      if (i < 4) s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: x + 1.69, y: 3.62, w: 0.13, h: 0.2, rotate: 90, fill: { color: HEX.accent4 }, line: { color: HEX.accent4 }, objectName: `arrow ${i + 1}` });
    });
    REF(s, "results/prefilter_report.csv · data/city_pages_v2.csv · pipeline/run_filtered.sh");
    NOTE(s, BACKUP, N, "[Speaker 2, about 1.5 min] Here is the scale. 151 days, 302 dump files, 163 gigabytes compressed, 14.6 billion lines. The page list comes from Wikidata: cities with at least 100,000 people, landmarks, neighborhoods and transit stations, 47,558 pages in English, Portuguese, Spanish, French and German. Our cloud workspace cannot reach Wikimedia, so the first pass ran on Kevin's laptop: it reads every line, counts it by format check, and keeps the 0.19 percent that belong to our pages. Spark then parses the kept lines, joins them to the page list on page ID with a broadcast join, builds hourly features per page and day, and trains the detector. We checked that parsing the filtered files gives exactly the same tables as parsing the full files.");
  };
  const slide_method = (SEC, MC = "Content", BACKUP = false, N = null) => {
    const s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "The detector learns the new filter from total traffic");
    [["1", "Use what both filters agree on", "Features are built from user + automated views, which a relabel does not change: hourly shape, desktop share, spikes, sync across languages, page size."],
      ["2", "Learn the new labels", "Spark MLlib gradient-boosted trees predict each page-day's automated share. Trained on the first 14 new-label days, Mar 21 – Apr 3, 2025."],
      ["3", "Translate the old days", "For Jan 1 – Mar 20: ghost views = predicted share × total − automated views the old filter reported."]].forEach((m, i) => {
      const x = 0.5 + i * 3.07;
      box(s, x, 1.15, 2.85, 3.0, HEX.lt2, `method step ${m[0]}`);
      s.addText(m[0], { x: x + 0.2, y: 1.25, w: 0.8, h: 0.75, fontSize: 36, bold: true, color: i === 2 ? RED : LINK, margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
      s.addText([b(m[1], { fontSize: 16, breakLine: true }), txt(m[2], { fontSize: 13 })],
        { x: x + 0.2, y: 2.0, w: 2.45, h: 2.05, color: HEX.dk1, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
    });
    ambox(s, 0.5, 4.35, 9.0, 0.6, RED, "lower bound notice");
    s.addText([b("A lower bound: "), txt("bots that the 2025 filter also misses stay invisible to the detector.")],
      { x: 0.75, y: 4.35, w: 8.6, h: 0.6, fontSize: 14, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
    REF(s, "pipeline/build_features.py · pipeline/train_detector.py");
    NOTE(s, BACKUP, N, "[Speaker 2, about 1.5 min] The key idea. A relabel moves views between user and automated, but it should not change their sum. So every feature is built from the total, which both filters agree on: the hourly shape, desktop share, spikes, whether other languages spike at the same time, page size. We train gradient-boosted trees in Spark MLlib to predict the automated share under the new labels, using the first two weeks after the switch. Then we apply the model to January through March 20. Ghost views are the predicted automated share times the total, minus what the old filter already called automated. Note this is a lower bound: any bot the new filter also misses, we cannot see.");
  };
  const slide_limits = (SEC, MC = "Content", BACKUP = false, N = null) => {
    const s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Talk:Ghost readers", { sel: "Talk", right: ["Read", "Edit", "Add topic", "View history"] });
    box(s, 0.5, 1.02, 9.0, 0.4, HEX.lt2, "talk header");
    s.addText("This is the talk page for discussing what the Ghost readers study can and cannot claim.", { x: 0.5, y: 1.02, w: 9.0, h: 0.4, fontSize: 11.5, align: "center", valign: "middle", color: HEX.dk1, margin: 0, isTextBox: true });
    const sig = [txt("— "), link("Ghost Readers team"), txt(" ("), link("talk"), txt(") 8 December 2026")];
    const section = (x, title, items) => {
      h2(s, title, x, 1.5, 4.3);
      s.addText(bullets(items), { x, y: 2.02, w: 4.3, h: 2.5, fontSize: 12.5, color: HEX.dk1, valign: "top", margin: 0, paraSpaceAfter: 5, isTextBox: true });
      s.addText(sig, { x, y: 4.6, w: 4.3, h: 0.3, fontSize: 10.5, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
    };
    section(0.5, "Limits", ["A lower bound: bots the 2025 filter misses are invisible to the detector",
      "We cannot test whether Jan–Mar bot levels resemble late March",
      "Page by page, the detector ties the raw labels on the natural experiment",
      "Neighborhood estimates are too uncertain to use",
      "The laptop scan missed some redirect views (fixed in its next version)"]);
    section(5.2, "Next steps", ["Check the other 306 flagged pages; find the shared source behind Angkor Wat and Petra on Mar 23",
      "Score 2024 to see whether the ghost share changes over a longer period",
      "Use March 2025 clickstream data to see where the redirect traffic came from",
      "Rerun with every new Wikimedia rewrite; the pipeline flags changed files"]);
    REF(s, "README.md, Limits and Next steps");
    NOTE(s, BACKUP, N, "[Speaker 3, about 1 min] Limits first, as Danny asks. Our estimate is a lower bound. We assume the bot level of January to March looked like late March; we cannot test that. Page by page, the detector does not beat the raw labels on the natural experiment. Neighborhood numbers are too noisy. Next: check the 309 flagged pages by hand, score 2024, and use clickstream data to see where the suspicious redirect traffic came from.");
  };

  // ---------- backup slides kept from the earlier design ----------
  const slide_question = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Studies count Wikipedia views as human interest");
    const works = [
      ["2015", "Alis et al.", "Nowcast UK outbound tourism"],
      ["2016", "Khadivi & Ramakrishnan", "Forecast tourism demand in Hawaii"],
      ["2017", "Donovan et al.", "City views track later tourism figures"],
      ["2026", "Eustache & Favier", "704 French cities vs. hotel room-nights"],
    ];
    works.forEach((wk, i) => {
      const y = 1.2 + i * 0.85;
      box(s, 0.5, y, 4.6, 0.72, C.background2, `prior work ${wk[0]}`);
      s.addText(wk[0], { x: 0.65, y, w: 0.8, h: 0.72, fontSize: 18, bold: true, color: C.accent2, valign: "middle", margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
      s.addText([{ text: wk[1], options: { bold: true, breakLine: true } }, { text: wk[2] }], { x: 1.5, y, w: 3.5, h: 0.72, fontSize: 14, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
    });
    ambox(s, 5.5, 1.2, 4.0, 1.55, HEX.accent1, "label callout");
    s.addText([{ text: "All of them count only the views Wikimedia labels ", options: {} }, { text: "user", options: { bold: true, color: HEX.accent2 } }, { text: " (human). Wikimedia's engineers estimated bot traffic was 5–8% higher than measured (Phabricator T238357)." }],
      { x: 5.75, y: 1.3, w: 3.6, h: 1.35, fontSize: 14, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
    REF(s, "Alis 2015 · Khadivi 2016 · Donovan 2017 · Eustache 2026 · Phabricator T238357");
    s.addText([{ text: "Our question", options: { bold: true, color: HEX.accent1, breakLine: true } },
      { text: "How much of the human traffic to city, landmark, neighborhood and transit pages is undetected bots, and does it change rankings and trends?" }],
      { x: 5.5, y: 3.0, w: 4.0, h: 1.6, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    NOTE(s, BACKUP, N, "[Speaker 1, about 1 min] Four lines of work use city pageviews as attention data: tourism nowcasting in 2015, demand forecasting in 2016, a 2017 study showing city views track later official tourism figures, and a 2026 study matching hotel room-nights in 704 French cities. All of them use the views labeled user. That label comes from Wikimedia's bot filter, and Wikimedia's own engineers wrote that bots were probably 5 to 8 percent higher than measured. We found no study that measures this on city pages. That is our question.");

  };
  const slide_result = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "1.3% of “human” views were bots by the 2025 rule");
    s.addText([{ text: "1.3%", options: { fontSize: 66, bold: true, color: HEX.accent1, breakLine: true, fontFace: THEME.headFontFace } },
      { text: "3.69 M of 289.3 M reported human views, Jan 1 – Mar 20, 2025", options: { fontSize: 14, color: HEX.dk1, breakLine: true } },
      { text: " ", options: { fontSize: 8, breakLine: true } },
      { text: "By month: Jan 0.9%, Feb 1.4%, Mar 1–20 1.7%", options: { fontSize: 14, color: HEX.dk2, breakLine: true } },
      { text: "Counting only page-days where the detector predicts more bots: 2.7%", options: { fontSize: 14, color: HEX.dk2 } }],
      { x: 0.5, y: 1.15, w: 4.0, h: 3.7, valign: "top", margin: 0, isTextBox: true });
    s.addChart(pres.charts.BAR, [{ name: "Ghost share (%)", labels: ["Portuguese", "English", "German", "Spanish", "French"], values: [2.6, 1.5, 1.3, 0.2, -0.1] }], {
      x: 4.8, y: 1.1, w: 4.7, h: 3.9, barDir: "bar", ...chartText, ...quietGrid(), chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0.0\"%\"", showTitle: true, title: "Ghost share of reported human views, by Wikipedia", showLegend: false,
      catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisMinVal: -0.5, valAxisMaxVal: 3.0, valAxisMajorUnit: 0.5, valAxisLabelFormatCode: "0.0", barGapWidthPct: 60,
      objectName: "ghost share by wiki chart",
    });
    REF(s, "results/detector_metrics.json · results/ghost_by_wiki.csv");
    NOTE(s, BACKUP, N, "[Speaker 2, about 1 min] Main result. Under the 2025 rule, about 1.3 percent of the views labeled human on our pages from January 1 to March 20 would have been labeled automated: 3.7 million of 289 million. Portuguese Wikipedia is highest at 2.6 percent, which fits the Brazil wave Wikimedia reported; French is at zero. The share rises over the period, 0.9 percent in January to 1.7 percent in March. The 1.3 is a net number: page-days where the detector predicts fewer bots than the old filter count against it. Counting only the other direction gives 2.7 percent.");

  };
  const slide_types = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Landmarks and stations carry four times more");
    s.addChart(pres.charts.BAR, [{ name: "Ghost share (%)", labels: ["Landmarks", "Transit stations", "Cities", "Neighborhoods"], values: [2.7, 2.2, 0.65, 0.2] }], {
      x: 0.4, y: 1.1, w: 4.6, h: 3.2, barDir: "bar", ...chartText, ...quietGrid(), chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0.0#\"%\"", showTitle: true, title: "By page type (%)", showLegend: false, catAxisOrientation: "maxMin",
      valAxisMinVal: 0, valAxisMaxVal: 3.5, valAxisMajorUnit: 1, valAxisLabelFormatCode: "0", barGapWidthPct: 60, objectName: "ghost share by type chart",
    });
    s.addChart(pres.charts.BAR, [{ name: "Ghost share (%)", labels: ["100k–250k", "250k–500k", "500k–1M", "1M–5M", "over 5M"], values: [0.9, 0.7, 0.6, 0.1, 1.0] }], {
      x: 5.2, y: 1.1, w: 4.4, h: 3.2, barDir: "col", ...chartText, ...quietGrid(), chartColors: [HEX.accent2], showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0.0\"%\"", showTitle: true, title: "Cities, by population (%)", showLegend: false,
      valAxisMinVal: 0, valAxisMaxVal: 1.5, valAxisMajorUnit: 0.5, valAxisLabelFormatCode: "0.0", barGapWidthPct: 60, objectName: "ghost share by city size chart",
    });
    s.addText("95% intervals (resampling pages): landmarks 2.5–2.9%, transit 1.2–2.8%, cities 0.46–0.82%, neighborhoods −3.6–2.4% (too uncertain to rank); cities 1M–5M −0.6–0.6%.",
      { x: 0.5, y: 4.4, w: 9.0, h: 0.6, fontSize: 11, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/ghost_by_type.csv · results/ghost_by_size.csv · 95% intervals from resampling pages");
    NOTE(s, BACKUP, N, "[Speaker 2, about 1 min] The proposal promised a breakdown by page type and city size. Landmark pages, 2.7 percent, and transit stations, 2.2, carry about four times the share of city pages at 0.65, and the intervals do not overlap. Neighborhood pages are too noisy to say anything. Among cities it is not simply 'smaller is worse': the smallest group is at 0.9 and the largest at 1.0, with the 1 to 5 million group near zero. By country, among countries with at least 20 page entries, Japan and China are highest at about 3 percent and the United States lowest at 0.4; that is in the appendix.");

  };
  const slide_trends = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "No jump at the switch, and rankings hold");
    s.addChart(pres.charts.LINE, [
      { name: "As published", labels: DATA.daily.labels, values: DATA.daily.published },
      { name: "Detector: new-filter share", labels: DATA.daily.labels, values: DATA.daily.detector },
    ], {
      x: 0.4, y: 1.1, w: 6.1, h: 3.85, ...chartText, ...quietGrid(), chartColors: [HEX.accent4, HEX.accent1], lineSize: 1.75, lineDataSymbol: "none",
      showTitle: true, title: "Automated share of our pages, all five Wikipedias, daily (%)", showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.dk2,
      valAxisMinVal: 0, valAxisMaxVal: 30, valAxisMajorUnit: 5, catAxisLabelFrequency: 21, catAxisMajorTickMark: "none", objectName: "daily published vs detector chart",
    });
    const call = [["6.2% to 7.4%", "published share, Mar 20 to 21"], ["8.2% to 7.4%", "detector, same two days"], ["≥ 0.9985", "Spearman, rankings before vs. after"], ["≤ 4", "pages leave a wiki's weekly top 100"]];
    call.forEach((c, i) => {
      s.addText([{ text: c[0], options: { fontSize: 22, bold: true, color: i < 2 ? (i === 0 ? HEX.dk2 : HEX.accent1) : HEX.accent2, breakLine: true, fontFace: THEME.headFontFace } }, { text: c[1], options: { fontSize: 12, color: HEX.dk2 } }],
        { x: 6.8, y: 1.15 + i * 0.95, w: 2.8, h: 0.85, valign: "top", margin: 0, isTextBox: true });
    });
    REF(s, "results/trend_daily.csv · results/ranking_change.csv · results/trend_weekly_rank.csv");
    NOTE(s, BACKUP, N, "[Speaker 3, about 1 min] Trends. The gray line is the automated share as published; it jumps on March 21 when the filter changes, from 6.2 to 7.4 percent. The red line is our detector's estimate of the new-filter share: 8.2 to 7.4, no upward jump, so a time series built on corrected views does not get an artificial break at the switch. After mid-April the published line climbs far above ours, because our detector only knows late-March bots. Rankings, the other thing the proposal asked about, barely move: Spearman correlation of at least 0.9985 within each Wikipedia and page type, and at most four pages enter or leave a weekly top 100. Single pages do move, up to 555 places among English city pages.");

  };
  const slide_manual = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Some bots slip past both filters");
    const mc = [
      ["1", "our own bug", "Ahuachapán carried 36,000–104,000 views a day of the article Mukbang through a wrong page ID. Fixed."],
      ["5", "automated", "3 obscure redirects with traffic only in March 2025; 2 pages with two-day bursts every 5 days."],
      ["8", "likely automated", "Mobile-only spikes, no edits that day, one language."],
      ["1", "unclear", ""],
    ];
    s.addText("Manual check of the first 15 flagged pages", { x: 0.5, y: 1.1, w: 4.6, h: 0.35, fontSize: 14, bold: true, color: HEX.dk2, margin: 0, isTextBox: true });
    mc.forEach((m, i) => {
      const y = 1.55 + i * 0.82;
      s.addText(m[0], { x: 0.5, y, w: 0.6, h: 0.7, fontSize: 30, bold: true, color: i === 0 ? HEX.accent3 : HEX.accent1, valign: "top", margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
      s.addText(m[2] ? [{ text: m[1], options: { bold: true, breakLine: true } }, { text: m[2], options: { fontSize: 12, color: HEX.dk2 } }] : [{ text: m[1], options: { bold: true } }],
        { x: 1.15, y, w: 3.9, h: 0.75, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    });
    s.addChart(pres.charts.BAR, [
      { name: "Usual day", labels: ["Townsville", "Naypyidaw"], values: [45, 44] },
      { name: "Real event", labels: ["Townsville", "Naypyidaw"], values: [34, 40] },
      { name: "Suspect spike", labels: ["Townsville", "Naypyidaw"], values: [1, 10] },
    ], {
      x: 5.3, y: 1.0, w: 4.3, h: 1.95, barDir: "col", ...chartText, ...quietGrid(), chartColors: [HEX.accent4, HEX.accent2, HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0\"%\"", showTitle: true, title: "Share of views from desktop (%)", showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.dk2,
      valAxisMinVal: 0, valAxisMaxVal: 60, valAxisMajorUnit: 20, barGapWidthPct: 50, objectName: "desktop share real vs suspect chart",
    });
    const v = (t, fill) => ({ text: t, options: { bold: true, align: "center", fill: { color: fill } } });
    wikiTable(s, [
      wikiHead(["Largest flags", "Views", "Desktop", "Verdict"]),
      ["Angkor Wat, 3/23", "191,145", "1.5% (34)", v("Unclear", PARTIAL)],
      ["Lagos, 3/22", "111,594", "0.6% (38)", v("Likely bot", "FFC7C7")],
      ["Petra, 3/23", "111,402", "0.8% (30)", v("Unclear", PARTIAL)],
    ], { x: 5.3, y: 3.05, w: 4.3, colW: [1.45, 0.8, 0.95, 1.1], fontSize: 10.5, rowH: 0.27, objectName: "three largest flags table" });
    s.addText("Chart: usual day, a real event (Townsville floods, Feb 2, 2025; Myanmar earthquake, Mar 28, 2025) and the suspect spike. Table: en pages, 2025; desktop share on the spike day (usual share). Angkor Wat and Petra moved together hour by hour (r = 0.990); the equinox sunrise, Mar 21–23, may explain part of Angkor Wat.",
      { x: 5.3, y: 4.25, w: 4.3, h: 0.8, fontSize: 9.5, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/manual_check.csv · results/anomaly_flags.csv · APSARA National Authority, Mar 2025");
    NOTE(s, BACKUP, N, "[Speaker 1, about 1.5 min] The detector cannot see bots the new filter also misses, so we flagged suspicious spikes with a rule that does not use Wikimedia's labels and checked 15 pages by hand. The clearest case turned out to be our own bug: a wrong page ID put 36,000 to 104,000 views a day of the article Mukbang on a town of 127,000 people. We fixed the parser. Five pages are clearly automated: three obscure redirect titles that got tens of thousands of views in March 2025 and almost none in any other month, and two pages with two-day bursts every five days. Eight more are likely automated. The chart shows the signal that worked: real news, like the Townsville floods or the Myanmar earthquake, keeps the page's usual desktop share; the suspect spikes are almost all mobile. On the full run the rule flags 309 pages. We checked the three largest: Angkor Wat and Petra on March 23, Lagos on March 22. Each was that page's biggest day since January 2024, almost all mobile web, in one language. Angkor Wat and Petra rose and fell together hour by hour, correlation 0.99, which suggests one shared source. But Angkor Wat also had its equinox sunrise that weekend, with 85,000 visitors, so we leave its cause open. The other 306 pages are next.");

  };
  const slide_appendix = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
    s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Appendix: ghost share by country");
    const cs = DATA.countries;
    s.addChart(pres.charts.BAR, [{ name: "Ghost share (%)", labels: cs.map(c => `${c.c} (${c.n.toLocaleString("en-US")})`), values: cs.map(c => c.s) }], {
      x: 0.4, y: 1.05, w: 6.2, h: 4.0, barDir: "bar", ...chartText, ...quietGrid(), chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0.0\"%\"", showTitle: true, title: "Selected countries, page entries in brackets (%)", showLegend: false, catAxisOrientation: "maxMin",
      valAxisMinVal: 0, valAxisMaxVal: 4, valAxisMajorUnit: 1, valAxisLabelFormatCode: "0", barGapWidthPct: 50, objectName: "ghost share by country chart",
    });
    s.addText("151 countries have at least 20 page entries (one place in one language). Intervals: Japan 2.4–4.5%, China 2.8–3.5%, United States −0.8–1.3%. The highest shares are in small groups, such as Greenland (7.7%, 47 entries). Source: results/ghost_by_country.csv.",
      { x: 6.85, y: 1.15, w: 2.65, h: 3.8, fontSize: 12, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/ghost_by_country.csv");
    NOTE(s, BACKUP, N, "Backup slide for questions about geography.");

    s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Appendix: page IDs are harder than they look");
    [["Wrong pairing", "Lines titled “Ahuachapán” also carried the page ID of “Mukbang”. On one day the wrong ID had more views (40 vs. 33)."],
      ["Renamed pages", "The list holds today's titles. en “Klagenfurt” was a redirect to “Klagenfurt_am_Wörthersee” in 2025."],
      ["Two IDs, one title", "es “Ámsterdam” appears under two page IDs, each carrying almost only that title."]].forEach((p, i) => {
      const y = 1.12 + i * 1.07;
      ambox(s, 0.5, y, 9.0, 0.92, RED, `page ID problem ${i + 1}`);
      s.addText([b(p[0], { fontSize: 15, breakLine: true }), txt(p[1], { fontSize: 13 })], { x: 0.75, y, w: 8.6, h: 0.92, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
    });
    s.addText("Rule (parser v4): a title keeps every page ID where it has at least 50% of the views, plus its most-viewed ID if its share there is at least 1% (0.1% if no ID reaches 50%). Page IDs looked up on Mar 14, Apr 15 and May 15, 2025.",
      { x: 0.5, y: 4.4, w: 9.0, h: 0.65, fontSize: 12, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    REF(s, "pipeline/parse_dumps.py · pipeline/fix_id_map.py");
    NOTE(s, BACKUP, N, "Backup slide for questions about the join on page ID.");

    s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Appendix: training windows in full");
    const tw = [
      ["Training days", "Held-out week", "Error (baseline)", "Next-week automated views", "Natural exp. corr / MAE", "Ghost share net / clipped"],
      ["Mar 21–27", "Mar 28 – Apr 3", "0.032 (0.046)", "+0.5%", "0.716 / 0.036", "1.3% / 2.7%"],
      ["Mar 21 – Apr 3 (used)", "Apr 4–10", "0.042 (0.060)", "−18.9%", "0.725 / 0.036", "1.3% / 2.7%"],
      ["Mar 21 – Apr 17", "Apr 18–24", "0.033 (0.054)", "−12.4%", "0.723 / 0.038", "2.1% / 3.2%"],
      ["Mar 21 – May 24", "May 25–31", "0.099 (0.114)", "−40.1%", "0.676 / 0.068", "5.7% / 6.4%"],
      ["Old labels as they are", "", "", "", "0.725 / 0.037", ""],
    ].map((r, i) => i === 0 ? wikiHead(r) : r);
    wikiTable(s, tw, { x: 0.5, y: 1.15, w: 9.0, colW: [1.85, 1.35, 1.35, 1.5, 1.5, 1.45], rowH: 0.42, objectName: "training window full table" });
    s.addText("Error: weighted mean absolute error of the predicted automated share on the held-out week. Natural experiment: predicted share of the last old-label week vs. actual share of the first new-label week, same pages. Source: results/training_window_sensitivity.csv.",
      { x: 0.5, y: 3.95, w: 9.0, h: 0.9, fontSize: 11, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/training_window_sensitivity.csv");
    NOTE(s, BACKUP, N, "Backup slide for questions about the choice of training window.");

  };
  // ---------- order: 5-minute talk, then backup ----------
  const MAIN = "5-minute talk", BK = "Backup for questions";
  pres.addSection({ title: MAIN });
  slide_title(MAIN,
    "[Speaker 1 · 0:00–0:15] We are Ghost Readers. Studies use Wikipedia pageviews of cities to measure attention, counting only the views labeled human. Our question: how many of those are bots?");
  slide_relabel(MAIN,
    "[Speaker 1 · 0:15–1:05] Tourism and attention studies from 2015 to 2026 count only views labeled user. This is the revision history of those labels. On March 21, 2025 Wikimedia switched to a new bot filter and rewrote every file from March 21 to August 28, so the old labels are gone; the chart shows how much the automated share moves. We cannot compare two labels on the same traffic. So we learn what the new filter does and apply it to January 1 to March 20, the last days that still carry the old labels.");
  slide_dataMethod(MAIN,
    "[Speaker 1 · 1:05–1:55] The data: 151 days, 302 dump files, 163 gigabytes, 14.6 billion lines, every line checked, for 47,558 city, landmark, neighborhood and transit pages in five Wikipedias. A laptop scan keeps the lines of our pages; Spark joins them on page ID and builds hourly features. The idea: a relabel moves views between user and automated but not their sum, so features use the total. Gradient-boosted trees learn the new filter on the first two weeks after the switch, and ghost views for the old days are the predicted bot share times the total, minus what the old filter already called bots.");
  slide_resultMain(MAIN,
    "[Speaker 2 · 1:55–2:35] Result: 1.3 percent of the human views from January to March 20 would be bots under the 2025 rule, 3.7 million of 289 million. Portuguese is highest, which fits the Brazil wave Wikimedia reported. By page type, landmarks at 2.7 percent and transit stations at 2.2 carry about four times the share of city pages, and the intervals do not overlap. City rankings barely change: Spearman above 0.998.");
  slide_window(MAIN, "Content", false,
    "[Speaker 2 · 2:35–3:20] Our biggest surprise: under the same new filter, the automated share of our pages nearly tripled in ten weeks. A detector carries the bot level of its training period into the days it scores. Trained on all of April and May, it says 5.7 percent, four times higher, and fails our check across the switch. Trained on the one or two weeks next to the switch, it says 1.3 percent either way. That is our number, and anyone using these labels should say which period they rely on.");
  slide_checks(MAIN, "Content", false,
    "[Speaker 3 · 3:20–4:05] There is no ground truth for bots, so four checks. It beats a baseline on the next week. Across the switch, the same season with a different filter, it ties the raw old labels page by page; we report that. The total is stable at the switch, as the method assumes. Injected fake bots: bursts are found, bots that copy human rhythm are not. Manual checks also found bots that pass both filters, and one bug of our own, now fixed; details are on slide 9.");
  slide_labels(MAIN, "Content", false,
    "[Speaker 3 · 4:05–4:35] Danny asked what happens when labels or formats change. They already did, three times, and the files changed before the announcements. So the pipeline checks every file's version and format before each run, keeps old versions, never mixes label regimes, and compares regimes only through the model built on the total.");
  slide_takeaways(MAIN,
    "[Speaker 3 · 4:35–5:00] Three takeaways. 1.3 percent of human views on city-related pages were bots by the 2025 rule, 2.7 on landmarks. The training period decides the answer. Rankings hold, but single pages need care. Code and results are on GitHub. Thank you.");

  // Backup kept to two slides so the deck stays within 10. The other backup slides
  // (question, pipeline, method, result, types, trends, appendix) are still defined above;
  // add them back here if needed. Their content is in the final report.
  pres.addSection({ title: BK });
  slide_manual(BK, "Content backup", true);
  slide_limits(BK, "Content backup", true);

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})().catch(e => { console.error(e); process.exit(1); });
