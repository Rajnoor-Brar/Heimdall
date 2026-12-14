// The docs browser (docs/docs.html): contents, pages rendered from their Markdown, search, the page's headings.
// Its pages are window.HEIMDALL_DOCS, from html/pages.js, which `heimdall utils build --framework docs` writes.
// An address is #/<page under docs/>#<heading's anchor>, the anchor as GitHub makes it, so a link works in both.
"use strict";
(() => {
  const DOCS = window.HEIMDALL_DOCS;
  const $ = id => document.getElementById(id);
  const main = $("main"), side = $("side"), toc = $("toc"), q = $("q");
  if (!DOCS) { main.innerHTML = "<p>html/pages.js is missing: run <code>heimdall utils build --framework docs</code>.</p>"; return; }
  const pages = DOCS.pages, byRel = new Map(pages.map(p => [p.rel, p]));
  for (const p of pages) p.text = p.body.join("\n");

  const store = {
    get: k => { try { return localStorage.getItem("heimdall-docs:" + k); } catch { return null; } },
    set: (k, v) => { try { localStorage.setItem("heimdall-docs:" + k, v); } catch { /* private window: not kept */ } },
  };
  const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const href = (rel, anchor) => "#/" + rel + (anchor ? "#" + anchor : "");

  // ── Paths and anchors ─────────────────────────────────────────────────────────────────────────

  // A link's target from the page holding it, as a path under docs/ (`../framework/…` when outside it).
  function resolve(from, url) {
    const out = from.split("/").slice(0, -1);
    for (const part of url.split("/")) {
      if (part === "..") { if (out.length && out[out.length - 1] !== "..") out.pop(); else out.push(".."); }
      else if (part && part !== ".") out.push(part);
    }
    return out.join("/");
  }
  // GitHub's anchor, as docs._slug makes it: lower case, only letters, digits, _, - and spaces, each space a dash.
  const slug = title => title.toLowerCase().replace(/[^\p{L}\p{M}\p{N}_\- ]/gu, "").trim().replace(/ /g, "-");

  // ── Inline Markdown ───────────────────────────────────────────────────────────────────────────

  function link(text, url, from) {
    if (/^[a-z][a-z+.-]*:/i.test(url)) return `<a class="ext" href="${esc(url)}" target="_blank" rel="noopener">${text}</a>`;
    if (url.startsWith("#")) return `<a href="${esc(href(from, url.slice(1)))}">${text}</a>`;
    const [path, anchor] = url.split("#");
    const rel = resolve(from, path);
    if (byRel.has(rel)) return `<a href="${esc(href(rel, anchor))}">${text}</a>`;
    if (rel.startsWith("live/")) return `<span class="nolink" title="a live doc: read it in docs/${esc(rel)}">${text}</span>`;
    if (rel.endsWith(".md") && !rel.startsWith("..")) return `<span class="nolink" title="no such page: docs/${esc(rel)}">${text}</span>`;
    return `<a href="${esc(rel || ".")}" title="opens the file">${text}</a>`;
  }

  function inline(src, from) {
    const held = [];
    const hold = html => `\u0000${held.push(html) - 1}\u0000`;
    let s = src.replace(/(`+)([^`]|[^`][\s\S]*?[^`])\1(?!`)/g, (_, ticks, code) => hold(`<code>${esc(code.trim() || code)}</code>`));
    s = s.replace(/\\([\\`*_{}\[\]()#+\-.!|<>~])/g, (_, ch) => hold(esc(ch)));
    s = esc(s);
    s = s.replace(/!?\[((?:[^\[\]]|\[[^\]]*\])+)\]\(([^)\s]+)\)/g, (_, text, url) => hold(link(text, url.replace(/&amp;/g, "&"), from)));
    s = s.replace(/&lt;(https?:\/\/[^\s&]+)&gt;/g, (_, url) => hold(`<a class="ext" href="${url}" target="_blank" rel="noopener">${url}</a>`));
    s = s.replace(/\*\*(?=\S)([\s\S]*?\S)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/(^|[\s(“])\*(?=[^\s*])([^*\n]*?[^\s*])\*(?![\w*])/g, "$1<em>$2</em>");
    s = s.replace(/~~(?=\S)([\s\S]*?\S)~~/g, "<del>$1</del>");
    for (let round = 0; round < 3 && s.includes("\u0000"); round++) s = s.replace(/\u0000(\d+)\u0000/g, (_, i) => held[+i]);
    return s;
  }

  // ── Code ──────────────────────────────────────────────────────────────────────────────────────

  function highlight(code, lang) {
    const mark = lang === "cpp" || lang === "c" ? "//" : ["toml", "bash", "sh", "python", "py"].includes(lang) ? "#" : null;
    if (!mark) return esc(code);
    return code.split("\n").map(line => {
      let body = line, note = "";
      if (mark) {
        let quote = null;
        for (let k = 0; k < line.length; k++) {
          const ch = line[k];
          if (quote) { if (ch === "\\" && quote === '"') k++; else if (ch === quote) quote = null; continue; }
          if (ch === '"' || (ch === "'" && lang !== "bash" && lang !== "sh")) { quote = ch; continue; }
          if (line.startsWith(mark, k) && (k === 0 || /\s/.test(line[k - 1]))) { body = line.slice(0, k); note = line.slice(k); break; }
        }
      }
      let html;
      if (lang === "toml" && /^\s*\[/.test(body)) html = `<span class="t-h">${esc(body)}</span>`;
      else html = body.split(/("(?:[^"\\]|\\.)*"|'[^'\n]*')/).map((part, i) => {
        if (i % 2) return `<span class="t-s">${esc(part)}</span>`;
        let out = esc(part);
        if (lang === "toml") {
          out = out.replace(/(^\s*|[{,]\s*)([A-Za-z0-9_.\-@]+)(\s*=)/g, '$1<span class="t-k">$2</span>$3')
                   .replace(/(^|[^\w.\-])(true|false|[-+]?\d[\d_]*(?:\.\d+)?(?:[eE][-+]?\d+)?)(?![\w.\-])/g, '$1<span class="t-n">$2</span>');
        } else if (lang === "bash" || lang === "sh") {
          out = out.replace(/(\$\{?[A-Za-z_][A-Za-z0-9_]*\}?)/g, '<span class="t-k">$1</span>');
        }
        return out;
      }).join("");
      return html + (note ? `<span class="t-c">${esc(note)}</span>` : "");
    }).join("\n");
  }

  // ── Blocks ────────────────────────────────────────────────────────────────────────────────────

  const FENCE = /^(\s*)(`{3,}|~{3,})\s*([\w+-]*)/;
  const HEADING = /^(#{1,6}) +(.+?)\s*#*\s*$/;
  const ITEM = /^(\s*)([-*+]|\d{1,9}[.)])(\s+)(.*)$/;
  const RULE = /^ {0,3}([-*_])(\s*\1){2,}\s*$/;
  const DIVIDER = /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/;
  const indent = line => line.match(/^\s*/)[0].replace(/\t/g, "    ").length;
  const isTable = (lines, i) => /^\s*\|/.test(lines[i]) && i + 1 < lines.length && DIVIDER.test(lines[i + 1]) && lines[i + 1].includes("-");
  const starts = (lines, i) => FENCE.test(lines[i]) || HEADING.test(lines[i]) || ITEM.test(lines[i]) || RULE.test(lines[i])
    || /^\s*>/.test(lines[i]) || isTable(lines, i);

  function cells(row) {
    const parts = row.trim().replace(/^\|/, "").replace(/(?<!\\)\|$/, "").split(/(?<!\\)\|/);
    return parts.map(c => c.trim().replace(/\\\|/g, "|"));
  }

  function blocks(lines, page, tight) {
    let html = "", i = 0;
    const n = lines.length;
    while (i < n) {
      const line = lines[i];
      if (!line.trim()) { i++; continue; }
      const fence = line.match(FENCE);
      if (fence) {
        const close = new RegExp("^\\s*" + fence[2][0] + "{" + fence[2].length + ",}\\s*$"), cut = fence[1].length, code = [];
        for (i++; i < n && !close.test(lines[i]); i++) code.push(lines[i].slice(Math.min(cut, indent(lines[i]))));
        i++;
        const lang = fence[3].toLowerCase();
        html += `<div class="codebox"><pre><code>${highlight(code.join("\n"), lang)}</code></pre>`
              + `<button class="copy" type="button">Copy</button>${lang ? `<span class="lang">${esc(lang)}</span>` : ""}</div>`;
        continue;
      }
      const heading = line.match(HEADING);
      if (heading && !/^\s/.test(line)) {
        const level = heading[1].length, base = slug(heading[2]);
        const seen = page.seen.get(base) || 0, anchor = seen ? `${base}-${seen}` : base;
        page.seen.set(base, seen + 1);
        if (level <= 3) page.headings.push({level, anchor, text: heading[2]});
        html += `<h${level} id="h-${esc(anchor)}"><a class="anchor" href="${esc(href(page.rel, anchor))}" aria-hidden="true">#</a>`
              + `${inline(heading[2], page.rel)}</h${level}>`;
        i++; continue;
      }
      if (isTable(lines, i)) {
        const head = cells(line), align = cells(lines[i + 1]).map(c => c.startsWith(":") && c.endsWith(":") ? "center" : c.endsWith(":") ? "right" : "");
        const cell = (tag, text, k) => `<${tag}${align[k] ? ` style="text-align:${align[k]}"` : ""}>${inline(text, page.rel)}</${tag}>`;
        html += `<div class="table"><table><thead><tr>${head.map((c, k) => cell("th", c, k)).join("")}</tr></thead><tbody>`;
        for (i += 2; i < n && /^\s*\|/.test(lines[i]); i++) html += `<tr>${cells(lines[i]).map((c, k) => cell("td", c, k)).join("")}</tr>`;
        html += "</tbody></table></div>";
        continue;
      }
      if (RULE.test(line)) { html += "<hr>"; i++; continue; }
      if (/^\s*>/.test(line)) {
        const quoted = [];
        for (; i < n && /^\s*>/.test(lines[i]); i++) quoted.push(lines[i].replace(/^\s*> ?/, ""));
        html += `<blockquote>${blocks(quoted, page, false)}</blockquote>`;
        continue;
      }
      const item = line.match(ITEM);
      if (item) { const [list, next] = listAt(lines, i, page); html += list; i = next; continue; }
      const para = [line.trim()];
      for (i++; i < n && lines[i].trim() && !starts(lines, i); i++) para.push(lines[i].trim());
      html += tight ? inline(para.join(" "), page.rel) : `<p>${inline(para.join(" "), page.rel)}</p>`;
    }
    return html;
  }

  // A list from its first item: each item's lines, those indented past its marker included, rendered as blocks.
  function listAt(lines, i, page) {
    const first = lines[i].match(ITEM), base = indent(lines[i]), ordered = /\d/.test(first[2]);
    const items = [];
    let loose = false;
    while (i < lines.length) {
      const m = lines[i].match(ITEM);
      if (!m || indent(lines[i]) !== base || /\d/.test(m[2]) !== ordered) break;
      const column = m[1].length + m[2].length + m[3].length, body = [m[4]];
      let fenced = FENCE.test(m[4]);
      for (i++; i < lines.length; i++) {
        const line = lines[i];
        if (!line.trim()) {
          let j = i;
          while (j < lines.length && !lines[j].trim()) j++;
          if (j < lines.length && indent(lines[j]) > base) { while (i < j) { body.push(""); i++; } loose = loose || !fenced; i--; continue; }
          if (j < lines.length && indent(lines[j]) === base && ITEM.test(lines[j]) && /\d/.test(lines[j].match(ITEM)[2]) === ordered) loose = true;
          break;
        }
        const at = indent(line);
        if (at > base) {
          body.push(line.slice(Math.min(at, column)));
          if (FENCE.test(line)) fenced = !fenced;
          continue;
        }
        if (!fenced && !starts(lines, i) && body[body.length - 1].trim()) { body.push(line.trim()); continue; }
        break;
      }
      while (i < lines.length && !lines[i].trim()) {
        let j = i;
        while (j < lines.length && !lines[j].trim()) j++;
        if (j < lines.length && indent(lines[j]) === base && ITEM.test(lines[j])) { i = j; break; }
        break;
      }
      items.push(body);
    }
    const start = ordered && parseInt(first[2], 10) !== 1 ? ` start="${parseInt(first[2], 10)}"` : "";
    const tag = ordered ? "ol" : "ul";
    return [`<${tag}${start}>${items.map(body => `<li>${blocks(body, page, !loose)}</li>`).join("")}</${tag}>`, i];
  }

  function render(page) {
    const state = {rel: page.rel, seen: new Map(), headings: []};
    const html = blocks(page.body, state, false);
    return {html, headings: state.headings};
  }

  // ── The contents ──────────────────────────────────────────────────────────────────────────────

  const DEFAULT_OPEN = new Set(["Home", "Start", "Examples", "Guide"]);
  let openShelves;
  try { openShelves = new Set(JSON.parse(store.get("open") || "null") || DEFAULT_OPEN); } catch { openShelves = new Set(DEFAULT_OPEN); }

  function drawContents() {
    let html = "";
    DOCS.shelves.forEach((title, k) => {
      const list = pages.filter(p => p.shelf === k);
      if (!list.length) return;
      if (list.length === 1 && (title === "Home" || title === "Map")) {
        html += `<details class="shelf" open data-shelf="${esc(title)}"><summary>${esc(title)}</summary><ul>`
              + `<li><a href="${esc(href(list[0].rel))}" data-rel="${esc(list[0].rel)}">${inline(list[0].title, list[0].rel)}</a></li></ul></details>`;
        return;
      }
      html += `<details class="shelf" ${openShelves.has(title) ? "open" : ""} data-shelf="${esc(title)}"><summary>${esc(title)}`
            + `<span class="count">${list.length}</span></summary><ul>`;
      for (const p of list) html += `<li><a href="${esc(href(p.rel))}" data-rel="${esc(p.rel)}" title="${esc(p.summary)}">${inline(p.title, p.rel)}</a></li>`;
      html += "</ul></details>";
    });
    side.innerHTML = html;
    side.querySelectorAll("details").forEach(d => d.addEventListener("toggle", () => {
      d.open ? openShelves.add(d.dataset.shelf) : openShelves.delete(d.dataset.shelf);
      store.set("open", JSON.stringify([...openShelves]));
    }));
  }

  function markContents(rel) {
    let here = null;
    side.querySelectorAll("a[data-rel]").forEach(a => { const on = a.dataset.rel === rel; a.classList.toggle("here", on); if (on) here = a; });
    if (here) {
      here.closest("details").open = true;
      const box = side.getBoundingClientRect(), r = here.getBoundingClientRect();
      if (r.top < box.top || r.bottom > box.bottom) here.scrollIntoView({block: "center"});
    }
  }

  // ── A page ────────────────────────────────────────────────────────────────────────────────────

  let shown = null, headings = [];

  function showPage(rel, anchor, terms) {
    const page = byRel.get(rel);
    if (!page) {
      shown = null;
      main.innerHTML = `<div class="doc"><h1>No such page</h1><p><code>docs/${esc(rel)}</code> is not in the browser. Live docs are left out; `
                     + `read them in <code>docs/live/</code>. <a href="${href("README.md")}">The index</a>.</p></div>`;
      toc.innerHTML = "";
      return;
    }
    if (shown !== rel || terms) {
      const {html, headings: found} = render(page);
      // The page's own outline: its H2s and H3s, or its H1s and H2s where several H1s are its parts (a settings page's tables).
      const top = found.filter(h => h.level === 1).length > 1 ? 1 : 2;
      headings = found.filter(h => h.level === top || h.level === top + 1).map(h => ({...h, sub: h.level > top}));
      const at = pages.indexOf(page), prev = pages[at - 1], next = pages[at + 1];
      const shelf = DOCS.shelves[page.shelf] || "";
      const code = page.code.length ? `<div>Its code: ${page.code.map(c => `<a href="../${esc(c)}"><code>${esc(c)}</code></a>`).join(", ")}</div>` : "";
      main.innerHTML = `<div class="doc">
        <div class="crumb">${esc(shelf)} · <a href="${esc(rel)}" title="the Markdown file">docs/${esc(rel)}</a></div>
        ${page.summary ? `<p class="lede">${inline(page.summary, rel)}</p>` : ""}
        <article>${html}</article>
        <div class="facts">${code}<div>Edit <code>docs/${esc(rel)}</code>${page.rel.startsWith("reference/") || rel === "MAP.md" || rel.startsWith("client/")
          ? ": generated, so change its source and run <code>heimdall utils build --framework docs</code>" : ""}.</div></div>
        <nav class="pager" aria-label="Neighbouring pages">
          ${prev ? `<a class="prev" href="${esc(href(prev.rel))}"><small>← Previous</small>${inline(prev.title, prev.rel)}</a>` : ""}
          ${next ? `<a class="next" href="${esc(href(next.rel))}"><small>Next →</small>${inline(next.title, next.rel)}</a>` : ""}
        </nav></div>`;
      toc.innerHTML = headings.length ? `<div class="head">On this page</div>` + headings.map(h =>
        `<a class="${h.sub ? "sub" : "top"}" href="${esc(href(rel, h.anchor))}" data-anchor="${esc(h.anchor)}">${inline(h.text, rel)}</a>`).join("") : "";
      document.title = `${page.title.replace(/`/g, "")} · Heimdall docs`;
      shown = rel;
      markContents(rel);
      if (terms) markTerms(main.querySelector("article"), terms);
    }
    const target = anchor && document.getElementById("h-" + anchor);
    const first = !anchor && terms && main.querySelector("article mark");
    if (target) target.scrollIntoView();
    else if (first) first.scrollIntoView({block: "center"});
    else window.scrollTo(0, 0);
    spy();
  }

  function markTerms(root, terms) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    const re = new RegExp("(" + terms.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "gi");
    for (const node of nodes) {
      if (!re.test(node.nodeValue)) continue;
      re.lastIndex = 0;
      const span = document.createElement("span");
      span.innerHTML = esc(node.nodeValue).replace(re, "<mark>$1</mark>");
      node.replaceWith(...span.childNodes);
    }
  }

  // The heading being read: the last one above the bar's edge.
  function spy() {
    const links = toc.querySelectorAll("a[data-anchor]");
    if (!links.length) return;
    let current = headings[0] && headings[0].anchor;
    for (const h of headings) {
      const el = document.getElementById("h-" + h.anchor);
      if (el && el.getBoundingClientRect().top < 100) current = h.anchor;
    }
    links.forEach(a => a.classList.toggle("on", a.dataset.anchor === current));
  }
  let ticking = false;
  window.addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(() => { ticking = false; spy(); }); } }, {passive: true});

  // ── Search ────────────────────────────────────────────────────────────────────────────────────

  for (const p of pages) {
    p.plain = p.text.replace(/^```.*$/gm, "").replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/[`*]|^#+ |^\|[-| :]+\|$/gm, "")
      .replace(/\s*\|\s*/g, " · ").replace(/[ \t]+/g, " ");
    p.lower = p.plain.toLowerCase();
    p.heads = p.body.filter(l => /^#{1,3} /.test(l)).map(l => l.replace(/^#+ /, ""));
  }

  let hits = [], picked = 0;
  function search(query) {
    const terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    hits = [];
    for (const p of pages) {
      const title = p.title.toLowerCase(), meta = (p.summary + " " + p.rel + " " + p.id).toLowerCase();
      let score = 0, all = true;
      for (const t of terms) {
        const inBody = p.lower.split(t).length - 1;
        if (!inBody && !title.includes(t) && !meta.includes(t)) { all = false; break; }
        score += (title.includes(t) ? 12 : 0) + (meta.includes(t) ? 5 : 0) + Math.min(inBody, 8)
               + (p.heads.some(h => h.toLowerCase().includes(t)) ? 4 : 0);
      }
      if (all) hits.push({p, score});
    }
    hits.sort((a, b) => b.score - a.score || a.p.rel.localeCompare(b.p.rel));
    picked = 0;
    const re = new RegExp("(" + terms.map(t => esc(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "gi");
    const lit = s => esc(s).replace(re, "<mark>$1</mark>");
    const shownHits = hits.slice(0, 60).map(({p}, k) => {
      const at = Math.max(0, p.lower.indexOf(terms[0]));
      const from = Math.max(0, at - 70), snippet = (from ? "…" : "") + p.plain.slice(from, at + 150).replace(/\n+/g, " ") + "…";
      const heads = [...new Set(p.heads.filter(h => terms.some(t => h.toLowerCase().includes(t))))].slice(0, 3);
      const sub = heads.map(h => `<a href="${esc(href(p.rel, slug(h)))}">${lit(h.replace(/`/g, ""))}</a>`).join(" · ");
      return `<a class="hit${k ? "" : " on"}" href="${esc(href(p.rel))}" data-rel="${esc(p.rel)}"><b>${lit(p.title.replace(/`/g, ""))}</b>`
           + `<span class="where">${esc(DOCS.shelves[p.shelf] || "")} · ${esc(p.rel)}</span><p>${lit(snippet)}</p></a>`
           + (sub ? `<p class="where" style="margin:-4px 0 8px 12px">Sections: ${sub}</p>` : "");
    }).join("");
    main.innerHTML = `<div class="doc results"><h1>${hits.length} page${hits.length === 1 ? "" : "s"} with “${esc(query)}”</h1>`
                   + (shownHits || `<p class="none">Nothing matches. Every word must appear in the page.</p>`) + "</div>";
    toc.innerHTML = "";
    shown = null;
    main.querySelectorAll("a.hit").forEach(a => a.addEventListener("click", e => { e.preventDefault(); openHit(a.dataset.rel, terms); }));
  }
  // A hit opens its page with the words marked; pushState moves the address without a hashchange redrawing it.
  function openHit(rel, terms) {
    q.value = "";
    history.pushState(null, "", href(rel));
    showPage(rel, "", terms);
  }

  let typing;
  q.addEventListener("input", () => {
    clearTimeout(typing);
    typing = setTimeout(() => { if (q.value.trim().length >= 2) search(q.value.trim()); else if (!q.value.trim()) route(); }, 120);
  });
  q.addEventListener("keydown", e => {
    const list = main.querySelectorAll("a.hit");
    if (e.key === "Escape") { q.value = ""; q.blur(); route(); }
    else if (e.key === "Enter" && list[picked]) { e.preventDefault(); openHit(list[picked].dataset.rel, q.value.toLowerCase().split(/\s+/).filter(Boolean)); }
    else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && list.length) {
      e.preventDefault();
      picked = (picked + (e.key === "ArrowDown" ? 1 : list.length - 1)) % list.length;
      list.forEach((a, k) => a.classList.toggle("on", k === picked));
      list[picked].scrollIntoView({block: "nearest"});
    }
  });
  document.addEventListener("keydown", e => {
    if (e.key === "/" && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); q.select(); }
  });

  // ── Copying code, the theme, the menu ─────────────────────────────────────────────────────────

  main.addEventListener("click", e => {
    const button = e.target.closest(".copy");
    if (!button) return;
    const text = button.parentElement.querySelector("code").innerText;
    const done = () => { button.textContent = "Copied"; setTimeout(() => { button.textContent = "Copy"; }, 1200); };
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, () => { button.textContent = "Select it"; });
  });

  const root = document.documentElement;
  const saved = store.get("theme");
  if (saved) root.dataset.theme = saved;
  $("theme").addEventListener("click", () => {
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    store.set("theme", root.dataset.theme);
  });

  const menu = $("menu");
  const openMenu = on => { side.classList.toggle("open", on); menu.setAttribute("aria-expanded", String(on)); };
  menu.addEventListener("click", () => openMenu(!side.classList.contains("open")));
  side.addEventListener("click", e => { if (e.target.closest("a")) openMenu(false); });

  // ── The address ───────────────────────────────────────────────────────────────────────────────

  function route() {
    let address = location.hash.slice(1);
    try { address = decodeURIComponent(address); } catch { /* a hand-typed %: read as it is */ }
    if (!address.startsWith("/")) { showPage(shown || "README.md", address, null); return; }
    const cut = address.indexOf("#", 1);
    const rel = (cut < 0 ? address.slice(1) : address.slice(1, cut)) || "README.md";
    showPage(rel, cut < 0 ? "" : address.slice(cut + 1), null);
  }
  window.addEventListener("hashchange", route);
  drawContents();
  route();
})();
