// Ghost Readers final presentation, Dec 10, 2026. Build: node build.js
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
// apply_theme.js comes from the pptx skill; point PPTX_SKILL at its folder.
const { applyTheme } = require((process.env.PPTX_SKILL || "/root/.claude/skills/synced/dab1f68b-34fe-4010-ad37-99317491ec7b_c221c6b1-88e3-4614-a3af-1a58d75bd5a8/pptx") + "/scripts/apply_theme.js");
const DATA = require("./deck_data.json");

// Design: a Wikipedia article page haunted by ghost readers. Serif article titles over a
// hairline rule, infoboxes and "wikitable" tables for facts, article message boxes for
// warnings, reference lines in the footer. Colors follow Wikipedia's interface palette:
// link blue for human views and structure, red-link red for bots and ghost views,
// green / yellow for checks. Big numbers carry a faint offset "ghost" copy.
// No Wikipedia logo, wordmark or tagline is used.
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
const NIGHT = "101418", HDR = "EAECF0", ECHO = "DCDFE3", ECHO_NIGHT = "2A3039";
const RED_NIGHT = "FD7865", BLUE_NIGHT = "88A3E8";
const OUT = "ghost_readers_final.pptx"; // run from slides/: node build.js

async function icon(name, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + color, size }));
  const buf = await sharp(Buffer.from(svg)).resize(size, size).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
  pres.title = "Ghost Readers: how much of Wikipedia's attention to cities is real?";
  pres.author = "Kevin Lin, Haozheng Liu, Haoyi Liu";
  pres.subject = "NYU Big Data Management and Analysis, final presentation, Dec 10, 2026";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------- layouts ----------
  // Article pages: serif title over a hairline rule, a footer rule, and a footer line
  // that slides extend with their own sources (REF below).
  const articleLayout = (title, footText) => pres.defineSlideMaster({
    title,
    background: { color: C.background1 },
    margin: [0.5, 0.5, 0.55, 0.5],
    slideNumber: { x: 9.0, y: 5.16, w: 0.5, h: 0.3, fontSize: 9, color: C.text2, align: "right" },
    objects: [
      { line: { x: 0.5, y: 0.92, w: 9.0, h: 0, line: { color: HEX.accent4, width: 0.75 } } },
      { line: { x: 0.5, y: 5.1, w: 9.0, h: 0, line: { color: HEX.accent6, width: 0.5 } } },
      { text: { text: footText, options: { x: 0.5, y: 5.16, w: 1.6, h: 0.3, fontSize: 9, color: C.text2, margin: 0, valign: "middle" } } },
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.22, w: 9.0, h: 0.66, fontSize: 26, bold: false, color: C.text1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "Title dark",
    background: { color: NIGHT },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.05, w: 7.4, h: 1.0, fontSize: 48, bold: false, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { line: { x: 0.6, y: 2.15, w: 8.8, h: 0, line: { color: "3A4048", width: 0.75 } } },
      { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.25, w: 8.8, h: 0.5, fontSize: 20, italic: true, color: HEX.accent6, valign: "top", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "byline", type: "body", x: 0.6, y: 4.6, w: 8.8, h: 0.6, fontSize: 12, color: HEX.accent4, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  articleLayout("Content", "Ghost Readers");
  pres.defineSlideMaster({
    title: "Closing dark",
    background: { color: NIGHT },
    slideNumber: { x: 9.0, y: 5.16, w: 0.5, h: 0.3, fontSize: 9, color: HEX.accent4, align: "right" },
    objects: [
      { line: { x: 0.5, y: 0.92, w: 9.0, h: 0, line: { color: "3A4048", width: 0.75 } } },
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.22, w: 9.0, h: 0.66, fontSize: 26, bold: false, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    ],
  });

  const chartText = {
    catAxisLabelColor: HEX.dk2, valAxisLabelColor: HEX.dk2, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: HEX.dk1,
    titleFontFace: "+mn-lt", titleFontSize: 12, titleColor: HEX.dk2,
  };
  const quietGrid = () => ({ valGridLine: { color: HDR, size: 0.5 }, catGridLine: { style: "none" } });
  const T = (slide, text) => slide.addText(text, { placeholder: "title" });
  let n = 0;
  const RECT = pres.shapes.RECTANGLE;
  // A square, bordered panel in the style of Wikipedia's boxes. A dark fill becomes a
  // light panel; callers put ink text on it.
  const box = (slide, x, y, w, h, fill, name) => slide.addShape(RECT, {
    x, y, w, h, fill: { color: fill === C.text1 ? HEX.lt2 : fill }, line: { color: HEX.accent4, width: 0.75 }, objectName: name || `card ${++n}` });
  // Article message box: light panel with a colored bar on the left (red = warning about
  // bots, blue = notice, yellow = caution).
  const ambox = (slide, x, y, w, h, color, name) => {
    slide.addShape(RECT, { x, y, w, h, fill: { color: HEX.lt2 }, line: { color: HEX.accent4, width: 0.75 }, objectName: name });
    slide.addShape(RECT, { x, y, w: 0.09, h, fill: { color }, line: { color, width: 0 }, objectName: name + " bar" });
  };
  // Infobox: header band, then label / value rows. Returns the bottom edge.
  const infobox = (slide, { x, y, w, title, rows, rowH = 0.3, labelW, fs = 12, name }) => {
    const lw = labelW || w * 0.46, h = 0.44 + rows.length * rowH + 0.06;
    slide.addShape(RECT, { x, y, w, h, fill: { color: HEX.lt2 }, line: { color: HEX.accent4, width: 0.75 }, objectName: name });
    slide.addShape(RECT, { x: x + 0.05, y: y + 0.05, w: w - 0.1, h: 0.32, fill: { color: HDR }, line: { color: HDR, width: 0 }, objectName: name + " header" });
    slide.addText(title, { x: x + 0.05, y: y + 0.05, w: w - 0.1, h: 0.32, fontSize: fs + 1, bold: true, align: "center", valign: "middle", color: C.text1, margin: 0, isTextBox: true });
    rows.forEach((r, i) => {
      const ry = y + 0.42 + i * rowH;
      if (i > 0) slide.addShape(pres.shapes.LINE, { x: x + 0.12, y: ry, w: w - 0.24, h: 0, line: { color: HDR, width: 0.75 }, objectName: `${name} rule ${i}` });
      slide.addText(r[0], { x: x + 0.12, y: ry, w: lw - 0.05, h: rowH, fontSize: fs, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
      slide.addText(r[1], { x: x + 0.12 + lw, y: ry, w: w - 0.24 - lw, h: rowH, fontSize: fs, color: r[2] || HEX.dk1, bold: !!r[3], valign: "middle", margin: 0, isTextBox: true });
    });
    return y + h;
  };
  // A big number with its ghost: a faint copy floats up and to the right behind it.
  const ghostNum = (slide, text, { x, y, w, h, fontSize, color, echo = ECHO, align = "left", dx = 0.06, dy = -0.05 }) => {
    slide.addText(text, { x: x + dx, y: y + dy, w, h, fontSize, bold: true, color: echo, fontFace: THEME.headFontFace, align, valign: "middle", margin: 0, isTextBox: true, objectName: `ghost of ${text}` });
    slide.addText(text, { x, y, w, h, fontSize, bold: true, color, fontFace: THEME.headFontFace, align, valign: "middle", margin: 0, isTextBox: true, objectName: text });
  };
  // Table in the "wikitable" style: grey header row, light body, grey borders.
  const wikiHead = (cells) => cells.map(c => ({ text: c, options: { bold: true, color: HEX.dk1, fill: { color: HDR } } }));
  const wikiTable = (slide, rows, opts) => slide.addTable(rows, { fontSize: 12, color: HEX.dk1, fill: { color: HEX.lt2 }, border: { type: "solid", pt: 0.75, color: HEX.accent4 }, valign: "middle", ...opts });
  // Footer references, after "Ghost Readers" on the footer line.
  const REF = (slide, text, night = false) => slide.addText(text, { x: 2.05, y: 5.16, w: 6.85, h: 0.3, fontSize: 9, color: night ? HEX.accent4 : HEX.dk2, margin: 0, valign: "middle", isTextBox: true, objectName: "references" });
  // Contents box in the style of an article's table of contents.
  const toc = (slide, { x, y, w, h, title, items, step = 0.78, name }) => {
    slide.addShape(RECT, { x, y, w, h, fill: { color: HEX.lt2 }, line: { color: HEX.accent4, width: 0.75 }, objectName: name });
    slide.addText(title, { x, y: y + 0.08, w, h: 0.3, fontSize: 13, bold: true, align: "center", color: C.text1, margin: 0, isTextBox: true });
    items.forEach((it, i) => {
      const iy = y + 0.48 + i * step;
      slide.addText([{ text: `${i + 1}`, options: { color: HEX.dk2 } }, { text: "   " + it[0], options: { color: HEX.accent2 } }],
        { x: x + 0.22, y: iy, w: w - 0.44, h: 0.28, fontSize: 15, valign: "middle", margin: 0, isTextBox: true });
      slide.addText(it[1], { x: x + 0.52, y: iy + 0.28, w: w - 0.74, h: step - 0.3, fontSize: 12, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    });
  };

  const ic = {
    ghost: await icon("FaGhost", HEX.lt1), ghostRed: await icon("FaGhost", HEX.accent1), ghostNight: await icon("FaGhost", RED_NIGHT),
    db: await icon("FaDatabase", HEX.lt1), filter: await icon("FaFilter", HEX.lt1), spark: await icon("FaBolt", HEX.lt1),
    chart: await icon("FaChartLine", HEX.lt1), tree: await icon("FaProjectDiagram", HEX.lt1),
    eye: await icon("FaSearch", HEX.lt1), shield: await icon("FaShieldAlt", HEX.lt1), swap: await icon("FaExchangeAlt", HEX.lt1),
    archive: await icon("FaArchive", HEX.lt1), split: await icon("FaCodeBranch", HEX.lt1), lang: await icon("FaLanguage", HEX.lt1),
    check: await icon("FaCheck", HEX.lt1), equal: await icon("FaEquals", HEX.lt1), warn: await icon("FaExclamation", HEX.lt1),
    book: await icon("FaBookOpen", HEX.lt1), bug: await icon("FaBug", HEX.lt1),
  };
  const dot = (slide, x, y, d, color, img, name) => {
    slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color }, line: { color }, objectName: name + " circle" });
    slide.addImage({ data: img, x: x + d * 0.25, y: y + d * 0.25, w: d * 0.5, h: d * 0.5, objectName: name + " icon", altText: name });
  };

  // ---------- helpers for the 5-minute version ----------
  const NOTE = (slide, backup, override, text) =>
    slide.addNotes(override || (backup ? text.replace(/^\[Speaker [^\]]*\]\s*/, "[Backup slide for questions] ") : text));
  articleLayout("Content backup", "Ghost Readers · backup");

  const slide_title = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: "Title dark", sectionTitle: SEC });
    // The title's ghost: the same words, offset and barely visible, behind the title.
    s.addText("Ghost Readers", { x: 0.68, y: 0.98, w: 7.4, h: 1.0, fontSize: 48, color: ECHO_NIGHT, fontFace: THEME.headFontFace, valign: "bottom", margin: 0, isTextBox: true, objectName: "ghost of the title" });
    s.addText("Ghost Readers", { placeholder: "title" });
    s.addText("How much of Wikipedia's attention to cities is real?", { placeholder: "body" });
    s.addText("Kevin Lin · Haozheng Liu · Haoyi Liu\nNYU Big Data Management and Analysis · Fall 2026 · Final presentation, Dec 10, 2026", { placeholder: "byline" });
    s.addImage({ data: ic.ghostNight, x: 8.55, y: 1.12, w: 0.8, h: 0.8, objectName: "ghost icon", altText: "Ghost icon" });
    // Real data as the backdrop: daily automated share of the 47,558 page entries,
    // as published (grey) and as the detector estimates it under the new filter (red).
    s.addChart(pres.charts.LINE, [
      { name: "As published", labels: DATA.daily.labels, values: DATA.daily.published },
      { name: "Estimated under the new filter", labels: DATA.daily.labels, values: DATA.daily.detector },
    ], {
      x: 0.45, y: 2.9, w: 9.1, h: 1.35, chartColors: ["5A626C", RED_NIGHT], lineSize: 1.5, lineDataSymbol: "none",
      catAxisHidden: true, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
      valAxisMinVal: 0, valAxisMaxVal: 30, showLegend: false, objectName: "daily automated share backdrop",
      altText: "Line chart: daily automated share of the study's pages, Jan 1 to May 31, 2025, as published and as estimated under the new filter",
    });
    s.addText([{ text: "Automated share of our pages, Jan 1 – May 31, 2025: ", options: { color: HEX.accent4 } },
      { text: "as published", options: { color: HEX.accent6 } }, { text: " and ", options: { color: HEX.accent4 } },
      { text: "estimated under the 2025 filter", options: { color: RED_NIGHT } }],
      { x: 0.6, y: 4.22, w: 8.8, h: 0.25, fontSize: 9, margin: 0, isTextBox: true, objectName: "backdrop caption" });
    NOTE(s, BACKUP, N, "[Speaker 1, about 30 s] We are Ghost Readers. Researchers and city agencies read Wikipedia pageviews as a measure of how much people care about a place. Wikipedia labels each view as human or bot. Our question: how many of the views labeled human on city-related pages are actually bots, and does that change what those studies would conclude?");

  };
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
    REF(s, "Alis et al. 2015 · Khadivi & Ramakrishnan 2016 · Donovan et al. 2017 · Eustache & Favier 2026 · Phabricator T238357");
    s.addText([{ text: "Our question", options: { bold: true, color: HEX.accent1, breakLine: true } },
      { text: "How much of the human traffic to city, landmark, neighborhood and transit pages is undetected bots, and does it change rankings and trends?" }],
      { x: 5.5, y: 3.0, w: 4.0, h: 1.6, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    NOTE(s, BACKUP, N, "[Speaker 1, about 1 min] Four lines of work use city pageviews as attention data: tourism nowcasting in 2015, demand forecasting in 2016, a 2017 study showing city views track later official tourism figures, and a 2026 study matching hotel room-nights in 704 French cities. All of them use the views labeled user. That label comes from Wikimedia's bot filter, and Wikimedia's own engineers wrote that bots were probably 5 to 8 percent higher than measured. We found no study that measures this on city pages. That is our question.");

  };
  const slide_relabel = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "In 2025 Wikimedia overwrote its own labels");
    s.addChart(pres.charts.LINE, [{ name: "Automated share, all Wikipedia projects (%)", labels: DATA.monthly.labels, values: DATA.monthly.share }], {
      x: 0.4, y: 1.1, w: 5.4, h: 3.9, ...chartText, ...quietGrid(), chartColors: [HEX.accent1], lineSize: 2, lineDataSymbol: "none",
      showTitle: true, title: "Automated share of all Wikipedia views, by month (%)", showLegend: false, catAxisLabelFrequency: 6,
      valAxisMinVal: 0, valAxisMaxVal: 50, valAxisMajorUnit: 10, objectName: "monthly automated share chart",
    });
    const ib = infobox(s, { x: 6.05, y: 1.15, w: 3.45, title: "The 2025 relabel", name: "relabel infobox", labelW: 1.45, rowH: 0.34, rows: [
      ["New filter from", "Mar 21, 2025", HEX.accent1, true],
      ["Days relabeled", "Mar 21 – Aug 28, 2025"],
      ["Files rewritten", "Sep 26 – Oct 7, 2025"],
      ["Announced", "Oct 17, 2025"],
      ["Old labels left", "Jan 1 – Mar 20, 2025", HEX.accent2, true],
    ] });
    s.addText([{ text: "Our way in", options: { bold: true, color: HEX.accent2, fontSize: 16, breakLine: true, fontFace: THEME.headFontFace } },
      { text: "Learn what the new filter does, then apply it to the days that still have old labels.", options: { fontSize: 14 } }],
      { x: 6.05, y: ib + 0.2, w: 3.45, h: 1.05, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    REF(s, "Pageviews API, monthly, all projects · results/dump_regeneration_windows.csv · Diff, Oct 17, 2025");
    NOTE(s, BACKUP, N, "[Speaker 1, about 1 min] Our original plan was to compare old and new labels on the same traffic. It failed in an interesting way. On March 21, 2025 Wikimedia switched to a new bot filter, and every daily file from March 21 to August 28 was rewritten in September and October. The public data simply no longer has the old labels. The chart shows how much the labels move: the automated share of all Wikipedia views went from 13.5 percent in March to 28.9 percent in May 2025. So we changed the design: learn the new filter, and apply it to January 1 to March 20, the last days that still carry the old labels.");

  };
  const slide_pipeline = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "14.6 billion lines in, 42,915 pages out");
    const stats = [["151", "days, Jan 1 – May 31, 2025"], ["162.9 GB", "302 compressed dump files"], ["14.58 B", "lines read, none malformed"], ["47,558", "pages in 5 Wikipedias"]];
    stats.forEach((st, i) => {
      const x = 0.5 + i * 2.3;
      ghostNum(s, st[0], { x, y: 1.08, w: 2.1, h: 0.55, fontSize: 28, color: HEX.accent2 });
      s.addText(st[1], { x, y: 1.66, w: 2.05, h: 0.5, fontSize: 13, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    });
    const steps = [
      [ic.book, "Wikidata", "Cities ≥ 100k people, landmarks, neighborhoods, transit"],
      [ic.filter, "Laptop scan", "Count every line, keep listed pages (0.19%)"],
      [ic.spark, "Spark parse", "Broadcast join on page ID: 27.3 M rows"],
      [ic.chart, "Features", "Hourly shape, devices, spikes, languages"],
      [ic.tree, "Detector", "Gradient-boosted trees, then checks"],
    ];
    steps.forEach((st, i) => {
      const x = 0.5 + i * 1.84;
      box(s, x, 2.5, 1.66, 2.45, C.background2, `pipeline step ${i + 1}`);
      dot(s, x + 0.53, 2.65, 0.6, i === 4 ? HEX.accent1 : HEX.accent2, st[0], st[1]);
      s.addText([{ text: st[1], options: { bold: true, fontSize: 15, breakLine: true } }, { text: st[2], options: { fontSize: 12, color: HEX.dk2 } }],
        { x: x + 0.12, y: 3.35, w: 1.42, h: 1.5, color: C.text1, valign: "top", align: "center", margin: 0, isTextBox: true });
      if (i < 4) s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: x + 1.69, y: 3.62, w: 0.13, h: 0.2, rotate: 90, fill: { color: HEX.accent4 }, line: { color: HEX.accent4 }, objectName: `arrow ${i + 1}` });
    });
    REF(s, "results/prefilter_report.csv · data/city_pages_v2.csv · pipeline/run_filtered.sh");
    NOTE(s, BACKUP, N, "[Speaker 2, about 1.5 min] Here is the scale. 151 days, 302 dump files, 163 gigabytes compressed, 14.6 billion lines. The page list comes from Wikidata: cities with at least 100,000 people, landmarks, neighborhoods and transit stations, 47,558 pages in English, Portuguese, Spanish, French and German. Our cloud workspace cannot reach Wikimedia, so the first pass ran on Kevin's laptop: it reads every line, counts it by format check, and keeps the 0.19 percent that belong to our pages. Spark then parses the kept lines, joins them to the page list on page ID with a broadcast join, builds hourly features per page and day, and trains the detector. We checked that parsing the filtered files gives exactly the same tables as parsing the full files.");

  };
  const slide_method = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "The detector learns the new filter from total traffic");
    const mth = [
      ["1", "Use what both filters agree on", "Features are built from user + automated views, which a relabel does not change: hourly shape, desktop share, spikes, sync across languages, page size."],
      ["2", "Learn the new labels", "Spark MLlib gradient-boosted trees predict each page-day's automated share. Trained on the first 14 new-label days, Mar 21 – Apr 3, 2025."],
      ["3", "Translate the old days", "For Jan 1 – Mar 20: ghost views = predicted share × total − automated views the old filter reported."],
    ];
    mth.forEach((m, i) => {
      const x = 0.5 + i * 3.07;
      if (i === 2) ambox(s, x, 1.2, 2.85, 3.0, HEX.accent1, `method step ${m[0]}`); else box(s, x, 1.2, 2.85, 3.0, C.background2, `method step ${m[0]}`);
      s.addText(m[0], { x: x + 0.2, y: 1.3, w: 0.8, h: 0.75, fontSize: 36, bold: true, color: i === 2 ? HEX.accent1 : HEX.accent2, margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
      s.addText([{ text: m[1], options: { bold: true, fontSize: 16, breakLine: true } }, { text: m[2], options: { fontSize: 13 } }],
        { x: x + 0.2, y: 2.05, w: 2.45, h: 2.05, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
    });
    s.addImage({ data: ic.ghostRed, x: 0.5, y: 4.45, w: 0.4, h: 0.4, objectName: "lower bound icon", altText: "Ghost icon" });
    s.addText("A lower bound: bots that the 2025 filter also misses stay invisible to the detector.", { x: 1.05, y: 4.4, w: 8.4, h: 0.5, fontSize: 14, italic: true, color: HEX.dk2, valign: "middle", margin: 0, isTextBox: true });
    REF(s, "pipeline/build_features.py · pipeline/train_detector.py");
    NOTE(s, BACKUP, N, "[Speaker 2, about 1.5 min] The key idea. A relabel moves views between user and automated, but it should not change their sum. So every feature is built from the total, which both filters agree on: the hourly shape, desktop share, spikes, whether other languages spike at the same time, page size. We train gradient-boosted trees in Spark MLlib to predict the automated share under the new labels, using the first two weeks after the switch. Then we apply the model to January through March 20. Ghost views are the predicted automated share times the total, minus what the old filter already called automated. Note this is a lower bound: any bot the new filter also misses, we cannot see.");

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
  const slide_window = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Bots kept growing, so when you train matters");
    const wk = DATA.weekly; const nW = 10;
    const wkLabels = ["3/21","3/28","4/4","4/11","4/18","4/25","5/2","5/9","5/16","5/23"];
    s.addChart(pres.charts.LINE, [{ name: "Automated share (%)", labels: wkLabels, values: wk.share.slice(0, nW) }], {
      x: 0.4, y: 1.1, w: 4.6, h: 3.8, ...chartText, ...quietGrid(), chartColors: [HEX.accent1], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 6,
      showValue: true, dataLabelPosition: "t", dataLabelFormatCode: "0.0", showTitle: true, title: "Our pages, new filter: automated share by week starting (%)",
      showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 25, valAxisMajorUnit: 5, catAxisLabelFrequency: 1, objectName: "weekly automated share chart",
    });
    const rows = [
      wikiHead(["Training days", "Next-week error", "Ghost share"]),
      ["Mar 21–27 (7)", "+0.5%", "1.3%"],
      [{ text: "Mar 21 – Apr 3 (14, used)", options: { bold: true } }, { text: "−18.9%", options: { bold: true } }, { text: "1.3%", options: { bold: true } }],
      ["Mar 21 – Apr 17 (28)", "−12.4%", "2.1%"],
      ["Mar 21 – May 24 (65)", "−40.1%", { text: "5.7%", options: { bold: true, color: HEX.accent1 } }],
    ];
    wikiTable(s, rows, { x: 5.25, y: 1.15, w: 4.25, colW: [2.2, 1.1, 0.95], rowH: 0.36, objectName: "training window table" });
    s.addText("Trained on April–May, the detector carries the peak's bot level back into January–March: the estimate quadruples, and its error on the Mar 20 → 21 comparison doubles.",
      { x: 5.25, y: 3.4, w: 4.25, h: 1.5, fontSize: 13, color: HEX.dk1, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/trend_daily.csv · results/training_window_sensitivity.csv");
    NOTE(s, BACKUP, N, "[Speaker 3, about 1.5 min] This was our biggest surprise. Under the same new filter, the automated share of our pages nearly tripled in ten weeks, from 7.4 percent in the first week after the switch to 21.5 percent in the week of May 23. A detector learns how often a page-day like this one was a bot, so it carries the bot level of its training period into the days it scores. If we train on all of April and May, the estimate for January to March becomes 5.7 percent, four times higher, and it fails the natural experiment. Training on the one or two weeks next to the switch gives 1.3 percent either way. That is the number we report, and we show the whole table so you can see the dependence. Every window also underestimates the following week, because bots kept growing.");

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
  const slide_checks = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "Does it hold up? Four checks, one tie");
    const checks = [
      [ic.check, HEX.accent5, "Held-out week (Apr 4–10)", "Error 0.042 vs. 0.060 for the baseline; automated views 19% too low, because bots kept growing."],
      [ic.equal, HEX.accent3, "Natural experiment", "On 19,204 pages it correlates 0.725 with the next week, the same as the raw old labels: a tie."],
      [ic.check, HEX.accent5, "Invariance at the switch", "User + automated changed 1.02× a normal day; automated alone 1.14×."],
      [ic.warn, HEX.accent1, "Injected fake bots", "Found: 24 to 52% of bursts, 7 to 29% of flat traffic, none that copy the human rhythm."],
    ];
    checks.forEach((c, i) => {
      const x = 0.5 + (i % 2) * 4.6, y = 1.15 + Math.floor(i / 2) * 1.95;
      box(s, x, y, 4.4, 1.8, C.background2, `check ${i + 1}`);
      dot(s, x + 0.2, y + 0.22, 0.55, c[1], c[0], c[2]);
      s.addText([{ text: c[2], options: { bold: true, fontSize: 17, breakLine: true } }, { text: c[3], options: { fontSize: 16 } }],
        { x: x + 0.95, y: y + 0.15, w: 3.3, h: 1.55, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
    });
    REF(s, "results/detector_metrics.json · results/invariance_check_pages.csv · results/injection_test.csv");
    NOTE(s, BACKUP, N, "[Speaker 3, about 1.5 min] We have no ground truth for bots, so we check four ways. One: on the week after the training window, the detector beats a simple per-language baseline, but it underestimates automated views by 19 percent, again because bots were growing. Two, the natural experiment: the last week before the switch and the first week after are the same season, different filter. Our predicted share for the old week should match the actual share of the new week. It correlates 0.725, exactly as well as the raw old labels. On cities alone it won, 0.70 against 0.65; on the full page set it is a tie, and we report that. Three: the total is stable across the switch, which the method assumes. Four: we inject fake bot traffic. Bursts are found, flat traffic partly, and bots that copy human rhythm not at all.");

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
      x: 5.3, y: 1.05, w: 4.3, h: 2.55, barDir: "col", ...chartText, ...quietGrid(), chartColors: [HEX.accent4, HEX.accent2, HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0\"%\"", showTitle: true, title: "Share of views from desktop (%)", showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.dk2,
      valAxisMinVal: 0, valAxisMaxVal: 50, valAxisMajorUnit: 10, barGapWidthPct: 50, objectName: "desktop share real vs suspect chart",
    });
    s.addText("Real events: Townsville floods (Feb 2), Myanmar earthquake (Mar 28, 2025). Full run: 309 pages flagged; the 3 largest checked on Dec 8. Each is that page's biggest day from Jan 2024 to Oct 2026, 98–99% mobile web, in one language. Angkor Wat and Petra rose and fell together on Mar 23 (hourly correlation 0.990), suggesting one shared source; Angkor Wat's equinox sunrise (Mar 21–23) leaves its cause open.",
      { x: 5.3, y: 3.7, w: 4.3, h: 1.3, fontSize: 11, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/manual_check.csv · results/anomaly_flags.csv · APSARA National Authority, Mar 2025");
    NOTE(s, BACKUP, N, "[Speaker 1, about 1.5 min] The detector cannot see bots the new filter also misses, so we flagged suspicious spikes with a rule that does not use Wikimedia's labels and checked 15 pages by hand. The clearest case turned out to be our own bug: a wrong page ID put 36,000 to 104,000 views a day of the article Mukbang on a town of 127,000 people. We fixed the parser. Five pages are clearly automated: three obscure redirect titles that got tens of thousands of views in March 2025 and almost none in any other month, and two pages with two-day bursts every five days. Eight more are likely automated. The chart shows the signal that worked: real news, like the Townsville floods or the Myanmar earthquake, keeps the page's usual desktop share; the suspect spikes are almost all mobile. On the full run the rule flags 309 pages. We checked the three largest: Angkor Wat and Petra on March 23, Lagos on March 22. Each was that page's biggest day since January 2024, almost all mobile web, in one language. Angkor Wat and Petra rose and fell together hour by hour, correlation 0.99, which suggests one shared source. But Angkor Wat also had its equinox sunrise that weekend, with 85,000 visitors, so we leave its cause open. The other 306 pages are next.");

  };
  const slide_labels = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "When labels or formats change, the data tells us");
    const stp = [
      [ic.eye, "Detect", "Check every file's date, size and checksum before each run; count every line by format."],
      [ic.archive, "Keep versions", "Never overwrite a file; every row records file and parser version."],
      [ic.split, "Never mix regimes", "Tag each day with the filter that labeled it; train within one."],
      [ic.swap, "Translate", "Compare regimes only through the model built on total traffic."],
    ];
    stp.forEach((st, i) => {
      const x = 0.5 + i * 2.3;
      box(s, x, 1.15, 2.15, 2.0, C.background2, `process step ${i + 1}`);
      dot(s, x + 0.15, 1.3, 0.55, HEX.accent2, st[0], st[1]);
      s.addText(st[1], { x: x + 0.8, y: 1.3, w: 1.3, h: 0.55, fontSize: 15, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
      s.addText(st[2], { x: x + 0.15, y: 1.95, w: 1.9, h: 1.15, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    });
    const ev = [
      "Both recent relabels changed the files before the announcement (2026: we saw it Nov 17, Wikimedia posted Nov 19).",
      "The format check found 10.4% of lines with page ID “null”; 296 of 302 file totals equal the API exactly.",
    ];
    s.addText(ev.map((e, i) => ({ text: e, options: { bullet: true, breakLine: i < ev.length - 1 } })),
      { x: 0.5, y: 3.45, w: 9.0, h: 1.2, fontSize: 15, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 6, isTextBox: true });
    REF(s, "results/dump_regeneration_windows.csv · results/prefilter_report.csv · Diff, Nov 19, 2026");
    NOTE(s, BACKUP, N, "[Speaker 1, about 1 min. Danny asked for this.] What if new labels or format changes make new data look different from old data? It already happened three times: the automated label in 2020, the 2025 reclassification, and a new system called KAPOW in 2026. In both recent cases the files changed before the announcement, so we do not wait for announcements. Four rules. Detect: a manifest of every file's date, size and checksum, checked before each run, and every line counted by format check, so a new format shows up as a jump. That is how we found 10 percent of lines with a page ID of null. Keep every version. Never mix label regimes. And translate between regimes only through our model, built on the total that both labels agree on.");

  };
  const slide_limits = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: MC, sectionTitle: SEC });
    T(s, "What we can and cannot claim");
    box(s, 0.5, 1.15, 4.4, 3.4, C.background2, "limits card");
    s.addText("Limits", { x: 0.7, y: 1.25, w: 4.0, h: 0.4, fontSize: 16, bold: true, color: HEX.accent1, margin: 0, isTextBox: true });
    const lim = ["A lower bound: bots the 2025 filter misses are invisible to the detector",
      "We cannot test whether Jan–Mar bot levels resemble late March",
      "Page by page, the detector ties the raw labels on the natural experiment",
      "Neighborhood estimates are too uncertain to use",
      "The laptop scan missed some redirect views (fixed in its next version)"];
    s.addText(lim.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < lim.length - 1 } })), { x: 0.7, y: 1.75, w: 4.0, h: 3.1, fontSize: 13, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 5, isTextBox: true });
    box(s, 5.1, 1.15, 4.4, 3.4, C.background2, "next steps card");
    s.addText("Next", { x: 5.3, y: 1.25, w: 4.0, h: 0.4, fontSize: 16, bold: true, color: HEX.accent2, margin: 0, isTextBox: true });
    const nxt = ["Check the other 306 flagged pages; find the shared source behind Angkor Wat and Petra on Mar 23",
      "Score 2024 to see whether the ghost share changes over a longer period",
      "Use March 2025 clickstream data to see where the redirect traffic came from",
      "Rerun with every new Wikimedia rewrite; the pipeline flags changed files"];
    s.addText(nxt.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < nxt.length - 1 } })), { x: 5.3, y: 1.75, w: 4.0, h: 3.1, fontSize: 13, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 5, isTextBox: true });
    REF(s, "README.md, Limits and Next steps");
    NOTE(s, BACKUP, N, "[Speaker 3, about 1 min] Limits first, as Danny asks. Our estimate is a lower bound. We assume the bot level of January to March looked like late March; we cannot test that. Page by page, the detector does not beat the raw labels on the natural experiment. Neighborhood numbers are too noisy. Next: check the 309 flagged pages by hand, score 2024, and use clickstream data to see where the suspicious redirect traffic came from.");

  };
  const slide_takeaways = (SEC, MC = "Content", BACKUP = false, N = null) => {
    let s;
  s = pres.addSlide({ masterName: "Closing dark", sectionTitle: SEC });
    T(s, "Three takeaways");
    const tk0 = [
      ["1.3%", "of “human” views on city-related pages, Jan–Mar 2025, were bots by the 2025 rule; 2.7% on landmark pages"],
      ["×2.9", "growth in the automated share in ten weeks under one filter: when you train decides the answer"],
      ["Rankings hold", "but single pages, landmarks and transit stations need care, and some bots pass every filter"],
    ];
    const tk = tk0;
    tk.forEach((t, i) => {
      const y = 1.12 + i * 1.08;
      if (i < 2) ghostNum(s, t[0], { x: 0.5, y, w: 3.2, h: 0.9, fontSize: 30, color: RED_NIGHT, echo: ECHO_NIGHT });
      else s.addText(t[0], { x: 0.5, y, w: 3.2, h: 0.9, fontSize: 30, bold: true, color: BLUE_NIGHT, fontFace: THEME.headFontFace, valign: "middle", margin: 0, isTextBox: true });
      s.addText(t[1], { x: 3.8, y, w: 5.7, h: 0.9, fontSize: 16, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
      if (i < 2) s.addShape(pres.shapes.LINE, { x: 0.5, y: y + 1.0, w: 9.0, h: 0, line: { color: "2A3039", width: 0.75 }, objectName: `takeaway rule ${i + 1}` });
    });
    s.addImage({ data: ic.ghostNight, x: 0.5, y: 4.47, w: 0.32, h: 0.32, objectName: "lower bound ghost", altText: "Ghost icon" });
    s.addText("Limits: a lower bound; January–March bot levels cannot be tested; page by page the detector ties the raw labels.", { x: 0.95, y: 4.45, w: 8.55, h: 0.35, fontSize: 13, italic: true, color: HEX.accent6, margin: 0, valign: "middle", isTextBox: true });
    s.addText("github.com/k4ju1/ghost-readers · Questions? Backup slides follow.", { x: 0.5, y: 4.95, w: 8.4, h: 0.35, fontSize: 14, color: BLUE_NIGHT, margin: 0, isTextBox: true });
    NOTE(s, BACKUP, N, "[Speaker 3, about 30 s] Three takeaways. About 1.3 percent of human views on city-related pages in early 2025 were bots by Wikimedia's own newer rule, 2.7 percent on landmarks. The bot load nearly tripled in ten weeks under one filter, so the training period decides the answer, and anyone using these labels should say which period they rely on. And city rankings are robust, but single pages, landmarks and transit stations need care. Everything, including every intermediate file, is on GitHub. Thank you.");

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
    const pid = [
      [ic.bug, "Wrong pairing", "Lines titled “Ahuachapán” also carried the page ID of “Mukbang”. On one day the wrong ID had more views (40 vs. 33)."],
      [ic.swap, "Renamed pages", "The list holds today's titles. en “Klagenfurt” was a redirect to “Klagenfurt_am_Wörthersee” in 2025."],
      [ic.split, "Two IDs, one title", "es “Ámsterdam” appears under two page IDs, each carrying almost only that title."],
    ];
    pid.forEach((p, i) => {
      const y = 1.15 + i * 1.1;
      dot(s, 0.5, y + 0.1, 0.6, HEX.accent1, p[0], p[1]);
      s.addText([{ text: p[1], options: { bold: true, fontSize: 15, breakLine: true } }, { text: p[2], options: { fontSize: 13 } }], { x: 1.3, y, w: 8.2, h: 0.95, color: C.text1, valign: "top", margin: 0, isTextBox: true });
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
  // ---------- combined slides for the 5-minute talk ----------
  const slide_dataMethod = (SEC, N) => {
    const s = pres.addSlide({ masterName: "Content", sectionTitle: SEC });
    T(s, "14.6 billion lines, one model that translates labels");
    const st4 = [["151", "days, Jan 1 – May 31, 2025"], ["162.9 GB", "302 compressed dump files"], ["14.58 B", "lines read, none malformed"], ["47,558", "city-related pages in 5 Wikipedias"]];
    st4.forEach((st, i) => {
      const x = 0.5 + i * 2.3;
      ghostNum(s, st[0], { x, y: 1.08, w: 2.15, h: 0.55, fontSize: 28, color: HEX.accent2 });
      s.addText(st[1], { x, y: 1.66, w: 2.05, h: 0.45, fontSize: 12, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
      if (i > 0) s.addShape(pres.shapes.LINE, { x: x - 0.12, y: 1.15, w: 0, h: 0.9, line: { color: HEX.accent6, width: 0.75 }, objectName: `stat rule ${i}` });
    });
    toc(s, { x: 0.5, y: 2.35, w: 5.5, h: 2.62, title: "Method", name: "method contents", step: 0.7, items: [
      ["Features from the total", "user + automated views, which a relabel does not change"],
      ["Learn the new filter", "predict each page-day's automated share under the new labels"],
      ["Translate Jan 1 – Mar 20", "ghost views = predicted share × total − automated views the old filter reported"],
    ] });
    infobox(s, { x: 6.25, y: 2.35, w: 3.25, title: "Detector", name: "detector infobox", labelW: 1.2, rowH: 0.36, fs: 12, rows: [
      ["Model", "Spark MLlib GBT"],
      ["Size", "depth 5, 80 trees"],
      ["Features", "12, from total traffic"],
      ["Trained on", "Mar 21 – Apr 3, 2025"],
      ["Scores", "Jan 1 – Mar 20, 2025", HEX.accent1, true],
    ] });
    REF(s, "results/prefilter_report.csv · results/detector_metrics.json · pipeline/train_detector.py");
    s.addNotes(N);
  };
  const slide_resultMain = (SEC, N) => {
    const s = pres.addSlide({ masterName: "Content", sectionTitle: SEC });
    T(s, "1.3% of “human” views were bots by the 2025 rule");
    ghostNum(s, "1.3%", { x: 0.5, y: 1.05, w: 3.6, h: 1.0, fontSize: 60, color: HEX.accent1 });
    s.addText("3.69 M of 289.3 M reported human views\nJan 1 – Mar 20, 2025", { x: 0.5, y: 2.05, w: 3.7, h: 0.45, fontSize: 13, color: HEX.dk1, valign: "top", margin: 0, isTextBox: true });
    infobox(s, { x: 0.5, y: 2.6, w: 3.7, title: "Ghost share, by Wikipedia", name: "wiki infobox", labelW: 1.6, rowH: 0.27, fs: 12, rows: [
      ["Portuguese", "2.6%", HEX.accent1, true],
      ["English", "1.5%"],
      ["German", "1.3%"],
      ["Spanish", "0.2%"],
      ["French", "−0.1%"],
      ["Jan → Mar", "0.9 → 1.4 → 1.7%"],
    ] });
    s.addChart(pres.charts.BAR, [{ name: "Ghost share (%)", labels: ["Landmarks", "Transit stations", "Cities", "Neighborhoods"], values: [2.7, 2.2, 0.65, 0.2] }], {
      x: 4.55, y: 1.1, w: 5.0, h: 3.25, barDir: "bar", ...chartText, ...quietGrid(), chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0.0#\"%\"", showTitle: true, title: "Ghost share by page type (%)", showLegend: false, catAxisOrientation: "maxMin",
      valAxisMinVal: 0, valAxisMaxVal: 3.5, valAxisMajorUnit: 1, valAxisLabelFormatCode: "0", barGapWidthPct: 60, objectName: "ghost share by type chart",
    });
    s.addText("95% intervals: landmarks 2.5–2.9%, transit 1.2–2.8%, cities 0.46–0.82%; neighborhoods −3.6–2.4%, too uncertain to rank.",
      { x: 4.6, y: 4.42, w: 4.9, h: 0.55, fontSize: 11, color: HEX.dk2, valign: "top", margin: 0, isTextBox: true });
    REF(s, "results/detector_metrics.json · results/ghost_by_wiki.csv · results/ghost_by_type.csv");
    s.addNotes(N);
  };

  // ---------- order: 5-minute talk, then backup ----------
  const MAIN = "5-minute talk", BK = "Backup for questions";
  pres.addSection({ title: MAIN });
  slide_title(MAIN, "Content", false,
    "[Speaker 1 · 0:00–0:15] We are Ghost Readers. Studies use Wikipedia pageviews of cities to measure attention, counting only the views labeled human. Our question: how many of those are bots?");
  slide_relabel(MAIN, "Content", false,
    "[Speaker 1 · 0:15–0:55] Tourism and attention studies from 2015 to 2026 count only views labeled user. On March 21, 2025 Wikimedia switched to a new bot filter and rewrote every file from March 21 to August 28, so the old labels are gone; the chart shows how much the automated share moves. We cannot compare two labels on the same traffic. So we learn what the new filter does and apply it to January 1 to March 20, the last days that still carry the old labels.");
  slide_dataMethod(MAIN,
    "[Speaker 1 · 0:55–1:55] The data: 151 days, 302 dump files, 163 gigabytes, 14.6 billion lines, every line checked, for 47,558 city, landmark, neighborhood and transit pages in five Wikipedias. A laptop scan keeps the lines of our pages; Spark joins them on page ID and builds hourly features. The idea: a relabel moves views between user and automated but not their sum, so features use the total. Gradient-boosted trees learn the new filter on the first two weeks after the switch, and ghost views for the old days are the predicted bot share times the total, minus what the old filter already called bots.");
  slide_resultMain(MAIN,
    "[Speaker 2 · 1:55–2:45] Result: 1.3 percent of the human views from January to March 20 would be bots under the 2025 rule, 3.7 million of 289 million. Portuguese is highest, which fits the Brazil wave Wikimedia reported. By page type, landmarks at 2.7 percent and transit stations at 2.2 carry about four times the share of city pages, and the intervals do not overlap. City rankings barely change: Spearman above 0.998.");
  slide_window(MAIN, "Content", false,
    "[Speaker 2 · 2:45–3:30] Our biggest surprise: under the same new filter, the automated share of our pages nearly tripled in ten weeks. A detector carries the bot level of its training period into the days it scores. Trained on all of April and May, it says 5.7 percent, four times higher, and fails our check across the switch. Trained on the one or two weeks next to the switch, it says 1.3 percent either way. That is our number, and anyone using these labels should say which period they rely on.");
  slide_checks(MAIN, "Content", false,
    "[Speaker 3 · 3:30–4:10] There is no ground truth for bots, so four checks. It beats a baseline on the next week. Across the switch, the same season with a different filter, it ties the raw old labels page by page; we report that. The total is stable at the switch, as the method assumes. Injected fake bots: bursts are found, bots that copy human rhythm are not. Manual checks also found bots that pass both filters, and one bug of our own, now fixed; details are in the backup slides.");
  slide_labels(MAIN, "Content", false,
    "[Speaker 3 · 4:10–4:40] Danny asked what happens when labels or formats change. They already did, three times, and the files changed before the announcements. So the pipeline checks every file's version and format before each run, keeps old versions, never mixes label regimes, and compares regimes only through the model built on the total.");
  slide_takeaways(MAIN, "Closing dark", false,
    "[Speaker 3 · 4:40–5:00] Three takeaways. 1.3 percent of human views on city-related pages were bots by the 2025 rule, 2.7 on landmarks. The training period decides the answer. Rankings hold, but single pages need care. Code and results are on GitHub. Thank you.");

  pres.addSection({ title: BK });
  slide_question(BK, "Content backup", true);
  slide_pipeline(BK, "Content backup", true);
  slide_method(BK, "Content backup", true);
  slide_result(BK, "Content backup", true);
  slide_types(BK, "Content backup", true);
  slide_trends(BK, "Content backup", true);
  slide_manual(BK, "Content backup", true);
  slide_limits(BK, "Content backup", true);
  slide_appendix(BK, "Content backup", true);

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})().catch(e => { console.error(e); process.exit(1); });
