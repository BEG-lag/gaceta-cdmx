/* gaceta-cdmx · static search and stats over the Gaceta Oficial de la Ciudad de México index.
   No build step and no dependencies: plain ES2020 that runs on GitHub Pages. */
(() => {
  "use strict";

  const REPO = "https://github.com/BEG-lag/gaceta-cdmx";
  const PDF_BASE = "https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/";

  const I18N = {
    es: {
      "doc.title": "gaceta-cdmx · el índice de la Gaceta Oficial de la CDMX, archivado cada día",
      "nav.search": "Buscar",
      "nav.stats": "Estadísticas",
      "nav.data": "Datos",
      "hero.kicker": "Dataset abierto · actualizado dos veces al día",
      "hero.title": "La Gaceta Oficial de la Ciudad de México, <em>archivada cada día.</em>",
      "hero.lede":
        "Cada documento listado en el índice de la <strong>Gaceta Oficial de la Ciudad de México</strong> desde enero de 2025: número, fecha, dependencia, título y liga a la página exacta del PDF oficial. Un robot de GitHub Actions consulta el buscador de la Consejería Jurídica dos veces al día y guarda lo nuevo en este repositorio.",
      "tile.entries": "documentos indexados",
      "tile.days": "días con Gaceta",
      "tile.issuers": "dependencias y órganos",
      "tile.last": "última Gaceta archivada",
      "search.heading": "Buscar en el índice",
      "search.label": "Palabras clave",
      "search.placeholder": 'arrendamiento, "uso de suelo", notario | notaría…',
      "search.hint":
        'Sin acentos ni mayúsculas: <code>alcaldia</code> encuentra <code>Alcaldía</code>. Las palabras son prefijos (<code>notar</code>), usa <code>"comillas"</code> para frases y <code>|</code> para alternativas.',
      "filter.agency": "Dependencia",
      "filter.section": "Sección",
      "filter.all": "Todas",
      "filter.from": "Desde",
      "filter.to": "Hasta",
      "filter.reset": "Limpiar",
      "status.loading": "Cargando el índice…",
      "status.error": "No se pudo cargar el índice. Intenta de nuevo más tarde.",
      "status.count": (n, ms) => `<b>${n}</b> ${n === "1" ? "documento" : "documentos"} · ${ms} ms`,
      "status.note": "Cada título abre el PDF oficial en su página.",
      "results.more": "Ver más",
      "results.empty": "Sin resultados. Prueba con un prefijo más corto, alternativas con | o un rango más amplio.",
      "results.page": "p.",
      "results.number": "No.",
      "results.filter": "Filtrar por esta dependencia",
      "stats.heading": "Estadísticas",
      "stats.month": "Documentos por mes",
      "stats.monthNote": "Entradas del índice de cada Gaceta. Haz clic en un mes para buscarlo.",
      "stats.top": "Dependencias y órganos con más publicaciones",
      "stats.topNote": "Haz clic para filtrar la búsqueda.",
      "stats.bar": (month, n, issues) => `${month}: ${n} documentos en ${issues} ejemplares`,
      "stats.partial": "(mes en curso)",
      "data.heading": "Usa los datos",
      "data.day": "Un archivo por día",
      "data.dayNote": "JSON normalizado con cada ejemplar (número, PDF) y cada entrada de su índice.",
      "data.schema": "Esquema documentado",
      "data.schemaNote": `Cada archivo cumple el <a href="${REPO}/blob/main/schema/day.schema.json">JSON Schema</a> y se valida en cada actualización.`,
      "data.terms": "Fuente y licencia",
      "data.termsNote": `Revisamos <a href="${REPO}/blob/main/docs/terminos.md">términos de uso y robots.txt</a> de la fuente. Los datos se redistribuyen bajo la Licencia de Gobierno Abierto CDMX, con atribución.`,
      "footer.disclaimer":
        "No oficial y no constituye opinión legal: la versión oficial es la publicada en la Gaceta Oficial de la Ciudad de México.",
      "footer.source": `Datos de la Gaceta Oficial de la Ciudad de México, publicada por la Consejería Jurídica y de Servicios Legales del Gobierno de la Ciudad de México (<a href="https://www.consejeria.cdmx.gob.mx/terminos-y-condiciones">Licencia de Gobierno Abierto CDMX</a>). Proyecto independiente, sin afiliación con el Gobierno de la Ciudad de México. <a href="${REPO}">Código y datos en GitHub</a>.`,
      "footer.portfolio": "portafolio",
      "lang.other": "EN",
      "lang.label": "Change language to English",
    },
    en: {
      "doc.title": "gaceta-cdmx · Mexico City's official gazette, archived every day",
      "nav.search": "Search",
      "nav.stats": "Stats",
      "nav.data": "Data",
      "hero.kicker": "Open dataset · updated twice a day",
      "hero.title": "Mexico City's official gazette, <em>archived every day.</em>",
      "hero.lede":
        "Every document listed in the table of contents of the <strong>Gaceta Oficial de la Ciudad de México</strong> since January 2025: issue number, date, issuing body, title and a link to the exact page of the official PDF. A GitHub Actions robot checks the Consejería Jurídica search app twice a day and commits what is new to this repository.",
      "tile.entries": "documents indexed",
      "tile.days": "days with a Gaceta",
      "tile.issuers": "issuing bodies",
      "tile.last": "latest Gaceta archived",
      "search.heading": "Search the table of contents",
      "search.label": "Keywords",
      "search.placeholder": 'arrendamiento, "uso de suelo", notario | notaría…',
      "search.hint":
        'Accent and case insensitive: <code>alcaldia</code> finds <code>Alcaldía</code>. Words are prefixes (<code>notar</code>); use <code>"quotes"</code> for phrases and <code>|</code> for alternatives. Titles are in Spanish.',
      "filter.agency": "Issuing body",
      "filter.section": "Section",
      "filter.all": "All",
      "filter.from": "From",
      "filter.to": "To",
      "filter.reset": "Reset",
      "status.loading": "Loading the index…",
      "status.error": "The index could not be loaded. Please try again later.",
      "status.count": (n, ms) => `<b>${n}</b> ${n === "1" ? "document" : "documents"} · ${ms} ms`,
      "status.note": "Each title opens the official PDF at its page.",
      "results.more": "Show more",
      "results.empty": "No results. Try a shorter prefix, alternatives with | or a wider date range.",
      "results.page": "p.",
      "results.number": "No.",
      "results.filter": "Filter by this issuing body",
      "stats.heading": "Statistics",
      "stats.month": "Documents per month",
      "stats.monthNote": "Entries of each Gaceta's table of contents. Click a month to search it.",
      "stats.top": "Most active issuing bodies",
      "stats.topNote": "Click to filter the search.",
      "stats.bar": (month, n, issues) => `${month}: ${n} documents in ${issues} issues`,
      "stats.partial": "(month in progress)",
      "data.heading": "Use the data",
      "data.day": "One file per day",
      "data.dayNote": "Normalized JSON with every issue (number, PDF) and every entry of its table of contents.",
      "data.schema": "Documented schema",
      "data.schemaNote": `Every file follows the <a href="${REPO}/blob/main/schema/day.schema.json">JSON Schema</a> and is validated on each update.`,
      "data.terms": "Source and license",
      "data.termsNote": `We reviewed the source's <a href="${REPO}/blob/main/docs/terminos.md">terms of use and robots.txt</a> (in Spanish). The data is redistributed under Mexico City's open government license, with attribution.`,
      "footer.disclaimer":
        "Unofficial and not legal advice: the official version is the one published in the Gaceta Oficial de la Ciudad de México.",
      "footer.source": `Data from the Gaceta Oficial de la Ciudad de México, published by the Consejería Jurídica y de Servicios Legales of the Mexico City Government (<a href="https://www.consejeria.cdmx.gob.mx/terminos-y-condiciones">Licencia de Gobierno Abierto CDMX</a>). Independent project, not affiliated with the Mexico City Government. <a href="${REPO}">Code and data on GitHub</a>.`,
      "footer.portfolio": "portfolio",
      "lang.other": "ES",
      "lang.label": "Cambiar el idioma a español",
    },
  };

  const PAGE = 50;
  const $ = (selector) => document.querySelector(selector);

  const state = {
    lang: "es",
    summary: null,
    entries: [], // {id, date, number, section, issuer, page, title, pdf, folded}
    issuers: [],
    sections: [],
    matches: [],
    shown: 0,
    regexes: [],
  };

  // ------------------------------------------------------------------ i18n

  const pickDefaultLang = () => ((navigator.language || "es").toLowerCase().startsWith("es") ? "es" : "en");

  function pickLanguage() {
    const fromUrl = new URLSearchParams(location.search).get("lang");
    if (fromUrl && I18N[fromUrl]) return fromUrl;
    try {
      const saved = localStorage.getItem("gaceta-cdmx-lang");
      if (saved && I18N[saved]) return saved;
    } catch (_) {
      /* storage can be blocked; fall through */
    }
    return pickDefaultLang();
  }

  const t = (key) => I18N[state.lang][key] ?? I18N.es[key] ?? key;

  function applyLanguage() {
    document.documentElement.lang = state.lang;
    document.title = t("doc.title");
    document.querySelectorAll("[data-i18n]").forEach((el) => (el.textContent = t(el.dataset.i18n)));
    document.querySelectorAll("[data-i18n-html]").forEach((el) => (el.innerHTML = t(el.dataset.i18nHtml)));
    document
      .querySelectorAll("[data-i18n-placeholder]")
      .forEach((el) => (el.placeholder = t(el.dataset.i18nPlaceholder)));
    const button = $("#lang");
    button.textContent = t("lang.other");
    button.setAttribute("aria-label", t("lang.label"));
    if (state.summary) {
      renderTiles();
      renderCharts();
      renderResults(false);
    }
  }

  // ------------------------------------------------------------- formatting

  const nf = () => new Intl.NumberFormat(state.lang === "es" ? "es-MX" : "en-US");
  const fmtDate = (iso, opts = { day: "numeric", month: "short", year: "numeric" }) =>
    new Intl.DateTimeFormat(state.lang === "es" ? "es-MX" : "en-US", { ...opts, timeZone: "UTC" }).format(
      new Date(`${iso}T12:00:00Z`),
    );
  const escapeHtml = (s) =>
    String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const pdfUrl = (entry) => `${PDF_BASE}${state.pdfs[entry.pdf]}.pdf${entry.page ? `#page=${entry.page}` : ""}`;
  const titleCase = (s) => s.charAt(0) + s.slice(1).toLowerCase();

  // --------------------------------------------------------------- matching
  // Same semantics as dof-diario: accent and case insensitive, words are prefixes,
  // "quoted phrases", | (or OR) for alternatives, short ALL-CAPS acronyms are whole words.

  const foldCache = new Map();
  function foldChar(c) {
    let f = foldCache.get(c);
    if (f === undefined) {
      f = c.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().charAt(0) || c;
      foldCache.set(c, f);
    }
    return f;
  }
  // Folding char by char keeps the folded string aligned with the original,
  // so match offsets can be used to highlight the original title.
  const fold = (s) => Array.from(s, foldChar).join("");
  const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  function parseQuery(raw) {
    const alternatives = [];
    for (const chunk of raw.split(/\s*\|\s*|\s+OR\s+/)) {
      const terms = [];
      for (const match of chunk.matchAll(/"([^"]+)"|(\S+)/g)) {
        const token = (match[1] || match[2] || "").trim();
        if (!token) continue;
        const acronym = /^[A-ZÑ0-9]{1,6}$/.test(token) && /[A-ZÑ]/.test(token);
        const body = fold(token).split(/\s+/).map(escapeRe).join("\\s+");
        terms.push(new RegExp(`(?<![\\p{L}\\p{N}])${body}${acronym ? "(?![\\p{L}\\p{N}])" : ""}`, "gu"));
      }
      if (terms.length) alternatives.push(terms);
    }
    return alternatives;
  }

  function matches(entry, alternatives) {
    return alternatives.some((terms) =>
      terms.every((re) => {
        re.lastIndex = 0;
        return re.test(entry.folded);
      }),
    );
  }

  function highlight(entry) {
    const ranges = [];
    for (const re of state.regexes) {
      re.lastIndex = 0;
      for (const m of entry.folded.matchAll(re)) ranges.push([m.index, m.index + m[0].length]);
    }
    if (!ranges.length) return escapeHtml(entry.title);
    ranges.sort((a, b) => a[0] - b[0]);
    let html = "";
    let cursor = 0;
    for (const [start, end] of ranges) {
      if (start < cursor) continue;
      html += escapeHtml(entry.title.slice(cursor, start));
      html += `<mark>${escapeHtml(entry.title.slice(start, end))}</mark>`;
      cursor = end;
    }
    return html + escapeHtml(entry.title.slice(cursor));
  }

  // ----------------------------------------------------------------- search

  function readForm() {
    return {
      q: $("#q").value.trim(),
      agency: $("#agency").value,
      section: $("#section").value,
      from: $("#from").value,
      to: $("#to").value,
    };
  }

  function writeUrl(filters) {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(filters)) if (value) params.set(key, value);
    if (state.lang !== pickDefaultLang()) params.set("lang", state.lang);
    const query = params.toString();
    history.replaceState(null, "", query ? `?${query}${location.hash}` : location.pathname + location.hash);
  }

  function runSearch() {
    const started = performance.now();
    const filters = readForm();
    const alternatives = filters.q ? parseQuery(filters.q) : [];
    state.regexes = alternatives.flat();
    const issuer = filters.agency === "" ? null : Number(filters.agency);
    const section = filters.section === "" ? null : Number(filters.section);
    state.matches = state.entries.filter(
      (entry) =>
        (issuer === null || entry.issuer === issuer) &&
        (section === null || entry.section === section) &&
        (!filters.from || entry.date >= filters.from) &&
        (!filters.to || entry.date <= filters.to) &&
        (!alternatives.length || matches(entry, alternatives)),
    );
    state.elapsed = Math.max(1, Math.round(performance.now() - started));
    state.shown = 0;
    writeUrl(filters);
    renderResults(true);
  }

  function entryHtml(entry) {
    const page = entry.page ? ` · ${t("results.page")} ${entry.page}` : "";
    const kind = /bis|ter/i.test(entry.number) ? " bis" : "";
    return `<li class="note">
      <div class="meta">
        <time datetime="${entry.date}">${fmtDate(entry.date)}</time>
        <span class="badge num${kind}">${t("results.number")} ${escapeHtml(entry.number)}</span>
        <span class="badge section">${escapeHtml(titleCase(state.sections[entry.section]))}</span>
        <button class="agency-link" type="button" data-agency="${entry.issuer}" title="${escapeHtml(t("results.filter"))}">${escapeHtml(state.issuers[entry.issuer])}</button>
        <span class="id">${escapeHtml(entry.id)}${page}</span>
      </div>
      <h3><a href="${pdfUrl(entry)}" target="_blank" rel="noopener">${highlight(entry)}</a></h3>
    </li>`;
  }

  function renderResults(reset) {
    const list = $("#results");
    if (!state.entries.length) return;
    if (reset || state.shown === 0) state.shown = Math.min(PAGE, state.matches.length);
    list.innerHTML = state.matches.slice(0, state.shown).map(entryHtml).join("");
    if (!state.matches.length) list.innerHTML = `<li class="empty">${escapeHtml(t("results.empty"))}</li>`;
    const count = $("#count");
    count.classList.remove("loading");
    count.innerHTML = t("status.count")(nf().format(state.matches.length), state.elapsed ?? 1);
    $("#share").textContent = t("status.note");
    $("#more").hidden = state.shown >= state.matches.length;
  }

  function showMore() {
    const next = Math.min(state.shown + PAGE, state.matches.length);
    $("#results").insertAdjacentHTML("beforeend", state.matches.slice(state.shown, next).map(entryHtml).join(""));
    state.shown = next;
    $("#more").hidden = state.shown >= state.matches.length;
  }

  // ------------------------------------------------------------ stats/tiles

  function renderTiles() {
    const s = state.summary;
    $("#t-entries").textContent = nf().format(s.entries);
    $("#t-days").textContent = nf().format(s.days_with_publications);
    $("#t-issuers").textContent = nf().format(s.issuers_count);
    $("#t-last").textContent = `${fmtDate(s.last_publication)} · ${t("results.number")} ${s.last_number}`;
  }

  function renderCharts() {
    renderMonths();
    renderTopIssuers();
  }

  function niceMax(value) {
    const step = 10 ** Math.floor(Math.log10(Math.max(1, value)));
    return Math.ceil(value / step) * step || 1;
  }

  function renderMonths() {
    const months = state.summary.by_month;
    const width = 640;
    const height = 220;
    const pad = { top: 10, right: 6, bottom: 28, left: 34 };
    const max = niceMax(Math.max(...months.map((m) => m.entries)));
    const innerW = width - pad.left - pad.right;
    const innerH = height - pad.top - pad.bottom;
    const slot = innerW / months.length;
    const barW = Math.max(4, slot * 0.68);
    const y = (v) => pad.top + innerH - (v / max) * innerH;
    let svg = `<svg viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">`;
    for (let i = 0; i <= 4; i++) {
      const value = (max / 4) * i;
      svg += `<line class="gridline" x1="${pad.left}" x2="${width - pad.right}" y1="${y(value)}" y2="${y(value)}"/>`;
      svg += `<text x="${pad.left - 6}" y="${y(value) + 3}" text-anchor="end">${nf().format(value)}</text>`;
    }
    const current = new Date().toISOString().slice(0, 7);
    months.forEach((m, i) => {
      const x = pad.left + slot * i + (slot - barW) / 2;
      const partial = m.month === current;
      const label =
        fmtDate(`${m.month}-01`, { month: "short", year: "numeric" }) + (partial ? ` ${t("stats.partial")}` : "");
      svg += `<g class="month" data-month="${m.month}" style="cursor:pointer">`;
      svg += `<rect x="${pad.left + slot * i}" y="${pad.top}" width="${slot}" height="${innerH}" fill="transparent"/>`;
      svg += `<rect class="bar${partial ? " partial" : ""}" x="${x}" y="${y(m.entries)}" width="${barW}" height="${pad.top + innerH - y(m.entries)}" rx="2"/>`;
      svg += `<title>${escapeHtml(t("stats.bar")(label, nf().format(m.entries), nf().format(m.issues)))}</title></g>`;
      if (i % 3 === 0) {
        const short = fmtDate(`${m.month}-01`, { month: "short", year: "2-digit" });
        svg += `<text x="${x + barW / 2}" y="${height - 8}" text-anchor="middle">${escapeHtml(short)}</text>`;
      }
    });
    svg += "</svg>";
    const box = $("#by-month");
    box.innerHTML = svg;
    box.setAttribute("aria-label", t("stats.month"));
  }

  function renderTopIssuers() {
    const top = state.summary.top_issuers;
    const max = top[0]?.entries || 1;
    $("#top-agencies").innerHTML = top
      .map(
        (a) => `<li><button type="button" data-agency-name="${escapeHtml(a.name)}">
          <span class="name" title="${escapeHtml(a.name)}">${escapeHtml(a.name)}</span>
          <span class="count">${nf().format(a.entries)}</span>
          <span class="track"><span class="fill" style="width:${((a.entries / max) * 100).toFixed(1)}%"></span></span>
        </button></li>`,
      )
      .join("");
  }

  // ------------------------------------------------------------------- load

  function lookup(table, names, counts) {
    return (name) => {
      if (!names.has(name)) {
        names.set(name, table.length);
        table.push(name);
        if (counts) counts.push(0);
      }
      return names.get(name);
    };
  }

  function buildIndex(parts) {
    const issuers = [];
    const sections = [];
    const pdfs = [];
    const issuerCounts = [];
    const sectionCounts = [];
    const issuerOf = lookup(issuers, new Map(), issuerCounts);
    const sectionOf = lookup(sections, new Map(), sectionCounts);
    const pdfOf = lookup(pdfs, new Map(), null);
    const entries = [];
    for (const part of parts) {
      const localIssuers = part.issuers.map(issuerOf);
      const localSections = part.sections.map(sectionOf);
      const localPdfs = part.pdfs.map(pdfOf);
      for (const [id, date, number, section, issuer, page, title, pdf] of part.entries) {
        const i = localIssuers[issuer];
        const s = localSections[section];
        issuerCounts[i] += 1;
        sectionCounts[s] += 1;
        entries.push({ id, date, number, section: s, issuer: i, page, title, pdf: localPdfs[pdf], folded: fold(title) });
      }
    }
    entries.sort((x, y) => (x.date === y.date ? (x.id < y.id ? -1 : 1) : x.date < y.date ? 1 : -1));
    Object.assign(state, { entries, issuers, sections, pdfs });
    const option = (name, i, n, label = name) => `<option value="${i}">${escapeHtml(label)} (${n})</option>`;
    $("#agency").insertAdjacentHTML(
      "beforeend",
      issuers
        .map((name, i) => ({ name, i, n: issuerCounts[i] }))
        .sort((x, y) => x.name.localeCompare(y.name, "es"))
        .map((a) => option(a.name, a.i, a.n))
        .join(""),
    );
    $("#section").insertAdjacentHTML(
      "beforeend",
      sections
        .map((name, i) => ({ name, i, n: sectionCounts[i] }))
        .sort((x, y) => y.n - x.n)
        .map((s) => option(s.name, s.i, s.n, titleCase(s.name)))
        .join(""),
    );
  }

  function restoreFromUrl() {
    const params = new URLSearchParams(location.search);
    $("#q").value = params.get("q") || "";
    $("#from").value = params.get("from") || "";
    $("#to").value = params.get("to") || "";
    for (const key of ["agency", "section"]) {
      const value = params.get(key);
      if (value && $(`#${key} option[value="${CSS.escape(value)}"]`)) $(`#${key}`).value = value;
    }
  }

  function scrollToSearch() {
    $("#buscar").scrollIntoView({ block: "start" });
  }

  function wireEvents() {
    let timer;
    const debounced = () => {
      clearTimeout(timer);
      timer = setTimeout(runSearch, 120);
    };
    $("#q").addEventListener("input", debounced);
    for (const id of ["#agency", "#section", "#from", "#to"]) $(id).addEventListener("change", runSearch);
    $("#search-form").addEventListener("submit", (event) => {
      event.preventDefault();
      runSearch();
    });
    $("#search-form").addEventListener("reset", () => setTimeout(runSearch, 0));
    $("#more").addEventListener("click", showMore);
    $("#results").addEventListener("click", (event) => {
      const button = event.target.closest("[data-agency]");
      if (!button) return;
      $("#agency").value = button.dataset.agency;
      runSearch();
    });
    $("#top-agencies").addEventListener("click", (event) => {
      const button = event.target.closest("[data-agency-name]");
      if (!button) return;
      const index = state.issuers.indexOf(button.dataset.agencyName);
      if (index < 0) return;
      $("#agency").value = String(index);
      runSearch();
      scrollToSearch();
    });
    $("#by-month").addEventListener("click", (event) => {
      const group = event.target.closest("[data-month]");
      if (!group) return;
      const [y, m] = group.dataset.month.split("-").map(Number);
      const last = new Date(Date.UTC(y, m, 0)).getUTCDate();
      $("#from").value = `${group.dataset.month}-01`;
      $("#to").value = `${group.dataset.month}-${String(last).padStart(2, "0")}`;
      runSearch();
      scrollToSearch();
    });
    $("#lang").addEventListener("click", () => {
      state.lang = state.lang === "es" ? "en" : "es";
      try {
        localStorage.setItem("gaceta-cdmx-lang", state.lang);
      } catch (_) {
        /* ignore */
      }
      applyLanguage();
      writeUrl(readForm());
    });
  }

  async function getJson(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    return response.json();
  }

  async function main() {
    state.lang = pickLanguage();
    applyLanguage();
    wireEvents();
    try {
      const summary = await getJson("data/summary.json");
      state.summary = summary;
      renderTiles();
      renderCharts();
      const parts = await Promise.all(summary.years.map((year) => getJson(`data/index-${year}.json`)));
      buildIndex(parts);
      restoreFromUrl();
      runSearch();
    } catch (error) {
      console.error(error);
      const count = $("#count");
      count.classList.remove("loading");
      count.textContent = t("status.error");
    }
  }

  main();
})();
