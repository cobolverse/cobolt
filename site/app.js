// SPDX-License-Identifier: MIT
// cobolt's page. data/explorer.json (explorer/build.py) holds every
// example's source, each compiler's output, its line map (from
// build/cobolt-map, the COBOL program in src/) and each program's run.
// cobol2rust can also run here, in Pyodide, to translate an edit.
"use strict";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const LH = 18;                          // line height in px (style.css --lh)
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => s.replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let DATA = null;
let ex = null;                          // the example on show
let edited = false;                     // the source differs from ex.source
const live = {};                        // compiler id -> {src, ok, text, error}
const panes = [];                       // {el, cid}
let hot = 0;                            // hovered COBOL line, 0 for none

// ---- colours: one hue per COBOL line, as Compiler Explorer does ----
const hue = (n) => Math.round((n * 137.508) % 360);
const tint = (n) => `hsla(${hue(n)}, 60%, 50%, .17)`;

// ---- syntax colouring (enough to read, not a parser) ----
const COBOL_KW = new Set(("ACCEPT ADD ALL AND AT BY CALL CLOSE COMPUTE CONTINUE COPY DATA DELIMITED " +
  "DISPLAY DIVIDE DIVISION ELSE END-EVALUATE END-IF END-PERFORM END-READ END-STRING END-UNSTRING " +
  "ENVIRONMENT EVALUATE EXIT FD FILE FILE-CONTROL FOR FROM FUNCTION GIVING GO GOBACK IDENTIFICATION " +
  "IF INITIALIZE INPUT INPUT-OUTPUT INSPECT INTO IS LINKAGE MOVE MULTIPLY NOT OCCURS OF OPEN OR " +
  "OTHER OUTPUT PERFORM PIC PICTURE PROCEDURE PROGRAM-ID READ REDEFINES REMAINDER ROUNDED RUN " +
  "SECTION SELECT SET SIZE SPACE SPACES STOP STRING SUBTRACT TALLYING THRU THROUGH TIMES TO TRUE " +
  "UNSTRING UNTIL USING VALUE VARYING WHEN WORKING-STORAGE WRITE ZERO ZEROS COMP-3 USAGE " +
  "END-COMPUTE END-ADD END-SUBTRACT END-MULTIPLY END-DIVIDE THEN UPON").split(" "));
const C_KW = new Set(("auto break case char const continue default do double else enum extern float for " +
  "goto if int long register return short signed sizeof static struct switch typedef union unsigned " +
  "void volatile while cob_u8_t cob_field cob_module fn let mut pub use impl match loop as in " +
  "true false self Self struct mod const static i32 i64 u8 u32 u64 usize f64 String Vec Option " +
  "Some None Ok Err").split(" "));

function hlCobol(line) {
  if (line.length > 6 && (line[6] === "*" || line[6] === "/"))
    return `<span class="c">${esc(line)}</span>`;
  const m = line.indexOf("*>");
  let code = line, tail = "";
  if (m >= 0) { code = line.slice(0, m); tail = `<span class="c">${esc(line.slice(m))}</span>`; }
  return code.replace(/("[^"]*"?|'[^']*'?)|([A-Za-z][A-Za-z0-9-]*)|(\d+(?:\.\d+)?)|([^"'A-Za-z\d]+)/g,
    (all, str, word, num, other) => {
      if (str) return `<span class="s">${esc(str)}</span>`;
      if (word) return COBOL_KW.has(word.toUpperCase()) ? `<span class="k">${esc(word)}</span>` : esc(word);
      if (num) return `<span class="n">${esc(num)}</span>`;
      return esc(other);
    }) + tail;
}

function hlCode(line, lang) {
  if (lang === "asm") {
    const c = line.search(/\s#|^#/);
    let code = line, tail = "";
    if (c >= 0) { code = line.slice(0, c); tail = `<span class="c">${esc(line.slice(c))}</span>`; }
    if (/^\S.*:\s*$/.test(code)) return `<span class="l">${esc(code)}</span>${tail}`;
    return code.replace(/^(\s*)(\.[\w.]+)/, (a, sp, d) => `${sp}\u0000${d}\u0001`)
      .split(/(\u0000[^\u0001]*\u0001)/).map((p) => p.startsWith("\u0000")
        ? `<span class="d">${esc(p.slice(1, -1))}</span>` : esc(p)).join("") + tail;
  }
  return line.replace(/(\/\*.*?(?:\*\/|$)|\/\/.*$)|("(?:[^"\\]|\\.)*"?)|([A-Za-z_][A-Za-z0-9_]*)|(\d+)|([^"/A-Za-z_\d]+|\/)/g,
    (all, cmt, str, word, num, other) => {
      if (cmt) return `<span class="c">${esc(cmt)}</span>`;
      if (str) return `<span class="s">${esc(str)}</span>`;
      if (word) return C_KW.has(word) ? `<span class="k">${esc(word)}</span>` : esc(word);
      if (num) return `<span class="n">${esc(num)}</span>`;
      return esc(other);
    });
}

// ---- assembly filter: hide directives, like Compiler Explorer's default ----
function isDirective(line) {
  if (/^\s+\./.test(line)) return true;                // .loc, .cfi_*, .section ...
  return /^\.L[A-Za-z]\w*:/.test(line);                // .LFB0: .LC3: (keep .L12: jump labels)
}

// ---- the source editor ----
function lines(text) {
  const ls = text.split("\n");
  if (ls.length > 1 && ls[ls.length - 1] === "") ls.pop();
  return ls;
}

function mappedLines() {
  // COBOL lines that some visible pane maps output to.
  const set = new Set();
  if (edited) return set;
  for (const p of panes) {
    const o = ex.outputs[p.cid];
    if (o && o.map) for (const n of o.map) if (n) set.add(n);
  }
  return set;
}

function renderSource() {
  const src = $("#src").value;
  const ls = lines(src);
  const mapped = mappedLines();
  $("#src-hl").innerHTML = ls.map((l, i) => {
    const n = i + 1;
    const bg = mapped.has(n) ? ` style="background:${tint(n)}"` : "";
    return `<div data-l="${n}"${bg}>${hlCobol(l) || " "}</div>`;
  }).join("");
  $("#src-gutter").innerHTML = ls.map((_, i) => `<div>${i + 1}</div>`).join("");
  const ta = $("#src");
  ta.style.height = (ls.length * LH + 12) + "px";
  $("#src-hl").style.minHeight = ta.style.height;
}

// ---- compiler output panes ----
function compiler(cid) { return DATA.compilers.find((c) => c.id === cid); }

function outputFor(cid) {
  // [output, fromLiveRun]
  if (edited && live[cid] && live[cid].src === $("#src").value) return [live[cid], true];
  return [ex.outputs[cid], false];
}

function buildPane(el, cid) {
  el.appendChild($("#out-pane").content.cloneNode(true));
  const sel = $(".which", el);
  for (const c of DATA.compilers) {
    const o = document.createElement("option");
    o.value = c.id;
    o.textContent = `${c.name} (${c.lang === "asm" ? "assembly" : c.lang === "c" ? "C" : "Rust"})`;
    sel.appendChild(o);
  }
  const p = { el, cid };
  panes.push(p);
  sel.value = cid;
  sel.addEventListener("change", () => { p.cid = sel.value; renderPane(p); renderSource(); saveHash(); });
  $(".f-dir", el).addEventListener("change", () => renderPane(p));
  $(".f-map", el).addEventListener("change", () => renderPane(p));
  $(".live", el).addEventListener("click", () => translateLive(p));
  const code = $(".code", el);
  code.addEventListener("mouseover", (e) => {
    const d = e.target.closest("div[data-l]");
    setHot(d ? +d.dataset.l : 0, "out");
  });
  code.addEventListener("mouseleave", () => setHot(0));
  return p;
}

function renderPane(p) {
  const el = p.el, c = compiler(p.cid);
  if (!c) return;
  const [o, isLive] = outputFor(p.cid);
  const lang = c.lang;
  $(".filter-dir", el).hidden = lang !== "asm";
  $(".filter-map", el).hidden = !c.mapped;
  const liveBtn = $(".live", el);
  liveBtn.hidden = !(c.live && edited && !isLive);
  $(".info", el).textContent = c.version || "";
  const banner = $(".banner", el);
  banner.hidden = true;
  banner.classList.remove("err");
  if (edited && !isLive) {
    banner.hidden = false;
    banner.textContent = c.live
      ? "This is the example's output. Press \u201cTranslate my edit\u201d to run cobol2rust on your edit, here in the browser."
      : `This is the example's output: ${c.name} ran when the page was built and can't run in a browser. ` +
        "Run make explore SRC=your.cbl in a clone to see your program.";
  }
  const code = $(".code", el), gut = $(".gutter", el);
  if (!o || !o.ok) {
    const msg = (o && (o.messages || o.error)) || "no output";
    banner.hidden = false;
    banner.classList.add("err");
    banner.textContent = `${c.name} did not compile this program.`;
    code.innerHTML = `<div class="err">${esc(msg)}</div>`;
    gut.innerHTML = "";
    return;
  }
  const map = isLive || edited ? null : o.map;
  const ls = lines(o.text);
  const hideDir = lang === "asm" && $(".f-dir", el).checked;
  const onlyMapped = map && $(".f-map", el).checked;
  const rows = [], nums = [];
  ls.forEach((l, i) => {
    const n = map ? map[i] : 0;
    if (hideDir && isDirective(l)) return;
    if (onlyMapped && !n) return;
    const bg = n ? ` style="background:${tint(n)}"` : "";
    rows.push(`<div data-l="${n}"${bg}>${hlCode(l, lang) || " "}</div>`);
    nums.push(`<div>${i + 1}</div>`);
  });
  code.innerHTML = rows.join("");
  gut.innerHTML = nums.join("");
  if (hot) setHot(hot, "src");
}

function renderAll() { panes.forEach(renderPane); renderSource(); renderRuns(); }

// ---- hovering: light up a COBOL line and everything made from it ----
function setHot(n, from) {
  hot = n;
  document.querySelectorAll(".hot").forEach((d) => d.classList.remove("hot"));
  if (!n || edited) return;
  const srcLine = $(`#src-hl > div[data-l="${n}"]`);
  if (srcLine) {
    srcLine.classList.add("hot");
    if (from === "out") nearest(srcLine);
  }
  for (const p of panes) {
    const ds = p.el.querySelectorAll(`.code > div[data-l="${n}"]`);
    ds.forEach((d) => d.classList.add("hot"));
    if (from === "src" && ds.length) {
      const wrap = $(".code-wrap", p.el);
      const vis = [...ds].some((d) => {
        const r = d.getBoundingClientRect(), w = wrap.getBoundingClientRect();
        return r.top >= w.top && r.bottom <= w.bottom;
      });
      if (!vis) wrap.scrollTop = ds[0].offsetTop - wrap.clientHeight / 3;
    }
  }
}

function nearest(el) {
  const wrap = el.closest(".code-wrap");
  const r = el.getBoundingClientRect(), w = wrap.getBoundingClientRect();
  if (r.top < w.top || r.bottom > w.bottom) wrap.scrollTop += r.top - w.top - wrap.clientHeight / 3;
}

// ---- runs: what each program printed, against GnuCOBOL's ----
function renderRuns() {
  const rows = DATA.compilers.map((c) => {
    const r = ex.runs[c.id] || {};
    let verdict;
    if (c.id === "gnucobol") verdict = `<span class="ref">reference</span>`;
    else if (!r.ok) verdict = `<span class="no">did not run</span>`;
    else if (r.agrees === true) verdict = `<span class="yes">same as GnuCOBOL</span>`;
    else if (r.agrees === false) verdict = `<span class="no">differs from GnuCOBOL</span>`;
    else verdict = "";
    const body = r.ok
      ? `<pre>${esc(r.stdout || "")}${r.stderr ? `<span class="c">${esc(r.stderr)}</span>` : ""}</pre>`
      : `<pre class="err">${esc(r.error || "")}</pre>`;
    return `<div class="run"><h3>${esc(c.name)}<span class="v">${r.ok ? "exit " + r.rc : ""}</span></h3>
      <div class="note">${verdict}${verdict ? " \u00b7 " : ""}${esc(c.note)}</div>${body}</div>`;
  });
  const note = edited ? `<div class="banner">These are the example's runs, not your edit's.</div>` : "";
  $("#runs").innerHTML = note + rows.join("");
}

// ---- cobol2rust, live, in Pyodide ----
let py = null, pyLoading = null;

function loadScript(src) {
  return new Promise((ok, fail) => {
    const s = document.createElement("script");
    s.src = src; s.onload = ok; s.onerror = () => fail(new Error("could not load " + src));
    document.head.appendChild(s);
  });
}

async function ensurePy(say) {
  if (py) return py;
  if (!pyLoading) pyLoading = (async () => {
    say("Loading Python (about 10 MB, once)\u2026");
    await loadScript(PYODIDE + "pyodide.js");
    const p = await loadPyodide({ indexURL: PYODIDE });
    say("Loading cobol2rust\u2026");
    const r = await fetch("py/cobol2rust.py");
    if (!r.ok) throw new Error("py/cobol2rust.py: HTTP " + r.status);
    p.FS.mkdirTree("/c2r");
    p.FS.writeFile("/c2r/cobol2rust.py", await r.text());
    p.runPython("import sys\nsys.path.insert(0, '/c2r')\nimport cobol2rust");
    py = p;
    return p;
  })();
  try { return await pyLoading; } catch (e) { pyLoading = null; throw e; }
}

const TRANSLATE = `
import json, cobol2rust
try:
    rust, _ = cobol2rust.compile_file(SRC, "PLAYGROUND")
    out = {"ok": True, "text": rust}
except cobol2rust.CobolError as e:
    out = {"ok": False, "error": "cobol2rust: " + str(e)}
except Exception as e:
    out = {"ok": False, "error": "cobol2rust crashed (please open an issue): %s: %s" % (type(e).__name__, e)}
json.dumps(out)
`;

async function translateLive(p) {
  const btn = $(".live", p.el), info = $(".info", p.el);
  const src = $("#src").value;
  btn.disabled = true;
  try {
    const pyo = await ensurePy((m) => { info.textContent = m; });
    info.textContent = "Translating\u2026";
    pyo.globals.set("SRC", src);
    const t0 = performance.now();
    const r = JSON.parse(pyo.runPython(TRANSLATE));
    live[p.cid] = { src, ok: r.ok, text: r.text || "", error: r.error || "" };
    renderPane(p);
    $(".info", p.el).textContent = `translated live in ${Math.round(performance.now() - t0)} ms`;
  } catch (e) {
    info.textContent = "";
    const b = $(".banner", p.el);
    b.hidden = false; b.classList.add("err");
    b.textContent = "Could not start Python here (" + e.message + "). The example's output is shown.";
  } finally {
    btn.disabled = false;
  }
}

// ---- examples, edits and links ----
function setExample(name, source) {
  ex = DATA.examples.find((e) => e.name === name) || DATA.examples[0];
  $("#example").value = ex.name;
  $("#src").value = source != null ? source : ex.source;
  $("#src-name").textContent = ex.name + ".cbl";
  onEdit(false);
}

function onEdit(save = true) {
  const was = edited;
  edited = $("#src").value !== ex.source;
  $("#reset").hidden = !edited;
  if (edited !== was || !save) renderAll(); else renderSource();
  // A live translation is for the text it was made from: redo it as you
  // type once Python is loaded (as Compiler Explorer does), else show the
  // pane as stale until you ask.
  clearTimeout(editTimer);
  editTimer = setTimeout(() => panes.forEach((p) => {
    if (py && edited && compiler(p.cid).live) translateLive(p);
    else renderPane(p);
  }), 400);
  if (save) saveHash();
}
let editTimer = 0;

function b64encode(s) {
  const bytes = new TextEncoder().encode(s);
  let bin = "";
  bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function b64decode(s) {
  const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/"));
  return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
}

function hashParams() { return new URLSearchParams(location.hash.slice(1)); }

function saveHash() {
  const h = new URLSearchParams();
  h.set("ex", ex.name);
  panes.forEach((p, i) => h.set("p" + i, p.cid));
  if (edited) h.set("src", b64encode($("#src").value));
  history.replaceState(null, "", "#" + h.toString());
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  setTimeout(() => { if (t.textContent === msg) t.textContent = ""; }, 2500);
}

async function main() {
  const r = await fetch("data/explorer.json");
  DATA = await r.json();
  const pick = $("#example");
  for (const e of DATA.examples) {
    const o = document.createElement("option");
    o.value = e.name;
    o.textContent = e.title.length > 60 ? e.title.slice(0, 57) + "\u2026" : e.title;
    pick.appendChild(o);
  }
  const h = hashParams();
  const defaults = ["gnucobol", "gcobol", "cobol2rust", "ourobol"]
    .filter((id) => compiler(id));
  document.querySelectorAll(".pane.out").forEach((el, i) => {
    const want = h.get("p" + i);
    buildPane(el, compiler(want) ? want : defaults[i % defaults.length] || DATA.compilers[0].id);
  });
  let src = null;
  if (h.get("src")) { try { src = b64decode(h.get("src")); } catch (e) { src = null; } }
  setExample(h.get("ex") || "sum-loop", src);

  pick.addEventListener("change", () => { setExample(pick.value); saveHash(); });
  $("#reset").addEventListener("click", () => { setExample(ex.name); saveHash(); });
  const ta = $("#src");
  ta.addEventListener("input", () => onEdit());
  ta.addEventListener("keydown", (e) => {
    if (e.key === "Tab" && !e.shiftKey) {        // COBOL wants spaces, never tabs
      e.preventDefault();
      const s = ta.selectionStart;
      ta.setRangeText("    ", s, ta.selectionEnd, "end");
      onEdit();
    }
  });
  ta.addEventListener("mousemove", (e) => {
    const n = Math.floor((e.offsetY - 6) / LH) + 1;
    if (n !== hot) setHot(n >= 1 ? n : 0, "src");
  });
  ta.addEventListener("mouseleave", () => setHot(0));
  $("#share").addEventListener("click", async () => {
    saveHash();
    try { await navigator.clipboard.writeText(location.href); toast("Link copied"); }
    catch (e) { toast("Copy the address bar to share"); }
  });
  $("#built").textContent = `${DATA.built}${DATA.commit ? ", commit " + DATA.commit : ""}`;
  $("#compilers").innerHTML = "Compilers in this build: " + DATA.compilers.map((c) =>
    `<b>${esc(c.name)}</b> <span class="muted">${esc(c.version)}</span>`).join(" \u00b7 ");
}

main().catch((e) => {
  document.body.insertAdjacentHTML("afterbegin",
    `<div class="banner err">cobolt could not load its data: ${esc(e.message)}</div>`);
});
