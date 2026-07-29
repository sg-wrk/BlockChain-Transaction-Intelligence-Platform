/* =========================================================================
   Docs site interactivity: routing, theme, search, copy, mermaid, changelog.
   No build step — plain ES. Works when opened directly (file://) or served.
   ========================================================================= */
(function () {
  "use strict";

  var THEME_KEY = "bti-docs-theme";
  var html = document.documentElement;

  /* ---------- Theme ---------- */
  function applyTheme(t) {
    html.setAttribute("data-theme", t);
    try { localStorage.setItem(THEME_KEY, t); } catch (e) {}
    if (window.mermaid) resetAndRerenderMermaid();
  }
  (function initTheme() {
    var saved;
    try { saved = localStorage.getItem(THEME_KEY); } catch (e) {}
    applyTheme(saved || "dark");
  })();
  document.getElementById("themeToggle").addEventListener("click", function () {
    applyTheme(html.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  /* ---------- Mermaid ---------- */
  function configureMermaid() {
    if (!window.mermaid) return;
    var dark = html.getAttribute("data-theme") === "dark";
    window.mermaid.initialize({
      startOnLoad: false,
      securityLevel: "loose",
      flowchart: { htmlLabels: true, curve: "basis", useMaxWidth: true },
      theme: dark ? "dark" : "neutral",
      themeVariables: {
        fontFamily: "Inter, system-ui, sans-serif",
        primaryColor: dark ? "#1b2a52" : "#eaf0ff",
        primaryTextColor: dark ? "#e6ecff" : "#16203a",
        primaryBorderColor: "#6d8bff",
        lineColor: dark ? "#6d8bff" : "#4f6ff0",
        secondaryColor: dark ? "#123b34" : "#e6fbf6",
        tertiaryColor: dark ? "#17203a" : "#f5f7fc"
      }
    });
  }

  // Render each diagram with mermaid.render(): it renders in an isolated,
  // correctly-sized sandbox and returns SVG, so it works even when the target
  // section is display:none (avoids the "translate(undefined, NaN)" layout bug).
  // NOTE: mermaid.render() shares internal state and is NOT concurrency-safe,
  // so diagrams must be rendered strictly one-at-a-time.
  var mmdSeq = 0;
  var mmdRunning = false;
  function renderAllMermaid() {
    if (!window.mermaid || !window.mermaid.render || mmdRunning) return;
    var nodes = Array.prototype.slice.call(document.querySelectorAll(".mermaid"))
      .filter(function (el) { return el.getAttribute("data-done") !== "1"; });
    if (!nodes.length) return;
    mmdRunning = true;
    var i = 0;
    function next() {
      if (i >= nodes.length) { mmdRunning = false; return; }
      var el = nodes[i++];
      if (!el.dataset.src) el.dataset.src = el.textContent.trim();
      var id = "mmd-" + (mmdSeq++);
      Promise.resolve()
        .then(function () { return window.mermaid.render(id, el.dataset.src); })
        .then(function (out) {
          if (out && out.svg) { el.innerHTML = out.svg; el.setAttribute("data-done", "1"); }
          setupDiagramZoom(el);
        })
        .catch(function (e) { console.warn("mermaid:", e && e.message); })
        .then(next);
    }
    next();
  }

  function resetAndRerenderMermaid() {
    if (!window.mermaid) return;
    document.querySelectorAll(".mermaid").forEach(function (el) {
      if (el.dataset.src) { el.innerHTML = el.dataset.src; el.removeAttribute("data-done"); }
    });
    configureMermaid();
    renderAllMermaid();
  }

  window.addEventListener("load", function () {
    configureMermaid();
    var go = function () { renderAllMermaid(); };
    // Rendering before the web font is ready causes text-measurement NaN warnings,
    // so wait for fonts first when the browser supports the Font Loading API.
    if (document.fonts && document.fonts.ready && document.fonts.ready.then) {
      document.fonts.ready.then(function () { setTimeout(go, 30); });
      setTimeout(go, 1500); // fallback if fonts.ready never settles
    } else {
      setTimeout(go, 150);
    }
  });

  /* ---------- Routing (tab sections) ---------- */
  var sections = Array.prototype.slice.call(document.querySelectorAll(".section"));
  var navLinks = Array.prototype.slice.call(document.querySelectorAll("[data-nav]"));
  var content = document.getElementById("content");

  function show(id, push) {
    var target = document.getElementById(id);
    if (!target) id = "overview";
    sections.forEach(function (s) { s.classList.toggle("active", s.id === id); });
    document.querySelectorAll(".nav-link").forEach(function (l) {
      l.classList.toggle("active", l.getAttribute("data-nav") === id);
    });
    if (push) {
      if (history.pushState) history.pushState(null, "", "#" + id);
      else location.hash = id;
    }
    content.scrollTop = 0;
    window.scrollTo({ top: 0, behavior: "auto" });
    closeSidebar();
    // Diagrams are pre-rendered to SVG at load, so nothing to do per-section.
    // Safety net in case the library loaded late:
    if (window.mermaid && document.querySelector('.mermaid:not([data-done])')) {
      setTimeout(renderAllMermaid, 30);
    }
  }

  navLinks.forEach(function (l) {
    l.addEventListener("click", function (e) {
      e.preventDefault();
      show(l.getAttribute("data-nav"), true);
    });
  });

  // Support inline links like <a data-nav="setup"> inside content
  content.addEventListener("click", function (e) {
    var a = e.target.closest("[data-nav]");
    if (a) { e.preventDefault(); show(a.getAttribute("data-nav"), true); }
  });

  window.addEventListener("popstate", function () {
    show((location.hash || "#overview").slice(1), false);
  });

  /* ---------- Sidebar (mobile) ---------- */
  var sidebar = document.getElementById("sidebar");
  var backdrop = document.getElementById("backdrop");
  function closeSidebar() { sidebar.classList.remove("open"); backdrop.classList.remove("show"); }
  document.getElementById("menuToggle").addEventListener("click", function () {
    sidebar.classList.toggle("open");
    backdrop.classList.toggle("show");
  });
  backdrop.addEventListener("click", closeSidebar);

  /* ---------- Copy buttons ---------- */
  document.querySelectorAll(".copy-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var code = btn.closest(".code").querySelector("code");
      var text = code ? code.innerText : "";
      var done = function () {
        var old = btn.textContent;
        btn.textContent = "Copied ✓"; btn.classList.add("done");
        setTimeout(function () { btn.textContent = old; btn.classList.remove("done"); }, 1400);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(function () { fallbackCopy(text); done(); });
      } else { fallbackCopy(text); done(); }
    });
  });
  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text; document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
  }

  /* ---------- Search (filter nav + jump) ---------- */
  var search = document.getElementById("search");
  var noResults = document.getElementById("noResults");
  if (search) {
    search.addEventListener("input", function () {
      var q = search.value.trim().toLowerCase();
      var anyVisible = false;
      document.querySelectorAll(".nav-link").forEach(function (l) {
        var id = l.getAttribute("data-nav");
        var sec = document.getElementById(id);
        var hay = (l.textContent + " " + (sec ? sec.textContent : "")).toLowerCase();
        var match = !q || hay.indexOf(q) !== -1;
        l.style.display = match ? "" : "none";
        if (match) anyVisible = true;
      });
      noResults.style.display = anyVisible ? "none" : "block";
    });
    search.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        var first = document.querySelector('.nav-link:not([style*="display: none"])');
        var visible = Array.prototype.slice.call(document.querySelectorAll(".nav-link"))
          .filter(function (l) { return l.style.display !== "none"; });
        if (visible.length) { show(visible[0].getAttribute("data-nav"), true); search.blur(); }
      }
    });
  }

  /* ---------- Version + changelog ---------- */
  var version = window.DOCS_VERSION || "0.0.0";
  var badge = document.getElementById("versionBadge");
  if (badge) badge.textContent = "v" + version;
  var fv = document.getElementById("footerVersion");
  if (fv) fv.textContent = "v" + version + (window.DOCS_UPDATED ? " · updated " + window.DOCS_UPDATED : "");

  var list = document.getElementById("changelogList");
  var log = window.DOCS_CHANGELOG || [];
  if (list && log.length) {
    var typeColor = { major: "var(--critical)", minor: "var(--medium)", patch: "var(--low)" };
    list.innerHTML = log.map(function (e) {
      var col = typeColor[e.type] || "var(--primary)";
      var items = (e.changes || []).map(function (c) { return "<li>" + escapeHtml(c) + "</li>"; }).join("");
      return '<div class="card" style="margin:14px 0;border-left:4px solid ' + col + '">' +
        '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">' +
        '<span class="version-badge" style="color:' + col + ';border-color:' + col + '">v' + escapeHtml(e.version) + '</span>' +
        '<span class="pill" style="text-transform:uppercase;font-size:11px">' + escapeHtml(e.type) + '</span>' +
        '<strong style="font-size:15.5px">' + escapeHtml(e.title) + '</strong>' +
        '<span style="margin-left:auto;color:var(--text-mute);font-size:13px">' + escapeHtml(e.date) + '</span>' +
        '</div><ul style="margin:12px 0 0">' + items + '</ul></div>';
    }).join("");
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c];
    });
  }

  /* ---------- Diagram zoom (lightbox) ---------- */
  var ZOOM_MIN = 0.3, ZOOM_MAX = 5, ZOOM_STEP = 1.25;
  var dmModal = document.getElementById("diagramModal");
  var dmViewport = document.getElementById("dmViewport");
  var dmStage = document.getElementById("dmStage");
  var dmTitle = document.getElementById("dmTitle");
  var dmZoomLevel = document.getElementById("dmZoomLevel");
  var dmScale = 1, dmTx = 0, dmTy = 0, dmDragging = false, dmLastX = 0, dmLastY = 0;

  function dmApply() {
    dmStage.style.transform = "translate(" + dmTx + "px, " + dmTy + "px) scale(" + dmScale + ")";
    dmZoomLevel.textContent = Math.round(dmScale * 100) + "%";
  }
  function dmSetScale(next) {
    dmScale = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, next));
    dmApply();
  }
  function dmReset() { dmScale = 1; dmTx = 0; dmTy = 0; dmApply(); }

  // Give every rendered diagram a "click to zoom" hint badge and open handler.
  function setupDiagramZoom(mermaidEl) {
    if (!dmModal || !mermaidEl) return;
    var wrap = mermaidEl.closest(".diagram");
    if (!wrap || wrap.dataset.zoomReady === "1") return;
    wrap.dataset.zoomReady = "1";
    var hint = document.createElement("span");
    hint.className = "zoom-hint";
    hint.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3M11 8v6M8 11h6"/></svg>Click to zoom';
    wrap.appendChild(hint);
    wrap.addEventListener("click", function () {
      var svg = mermaidEl.querySelector("svg");
      if (!svg) return;
      dmStage.innerHTML = svg.outerHTML;
      var section = wrap.closest(".section");
      var h1 = section && section.querySelector("h1");
      dmTitle.textContent = h1 ? h1.textContent.trim() : "Diagram";
      dmReset();
      dmModal.classList.add("open");
      document.body.style.overflow = "hidden";
    });
  }

  function dmClose() {
    dmModal.classList.remove("open");
    document.body.style.overflow = "";
  }

  if (dmModal) {
    document.getElementById("dmClose").addEventListener("click", dmClose);
    document.getElementById("dmZoomIn").addEventListener("click", function () { dmSetScale(dmScale * ZOOM_STEP); });
    document.getElementById("dmZoomOut").addEventListener("click", function () { dmSetScale(dmScale / ZOOM_STEP); });
    document.getElementById("dmReset").addEventListener("click", dmReset);

    // Click outside the diagram (on the dark backdrop/toolbar) closes; clicking the diagram itself must not.
    dmModal.addEventListener("click", function (e) {
      if (e.target === dmModal || e.target === dmViewport) dmClose();
    });

    dmViewport.addEventListener("wheel", function (e) {
      e.preventDefault();
      dmSetScale(dmScale * (e.deltaY < 0 ? ZOOM_STEP : 1 / ZOOM_STEP));
    }, { passive: false });

    dmViewport.addEventListener("dblclick", dmReset);

    dmViewport.addEventListener("pointerdown", function (e) {
      dmDragging = true;
      dmLastX = e.clientX; dmLastY = e.clientY;
      dmViewport.classList.add("grabbing");
      dmViewport.setPointerCapture(e.pointerId);
    });
    dmViewport.addEventListener("pointermove", function (e) {
      if (!dmDragging) return;
      dmTx += e.clientX - dmLastX;
      dmTy += e.clientY - dmLastY;
      dmLastX = e.clientX; dmLastY = e.clientY;
      dmApply();
    });
    ["pointerup", "pointercancel", "pointerleave"].forEach(function (evt) {
      dmViewport.addEventListener(evt, function () {
        dmDragging = false;
        dmViewport.classList.remove("grabbing");
      });
    });

    document.addEventListener("keydown", function (e) {
      if (!dmModal.classList.contains("open")) return;
      if (e.key === "Escape") dmClose();
      else if (e.key === "+" || e.key === "=") dmSetScale(dmScale * ZOOM_STEP);
      else if (e.key === "-" || e.key === "_") dmSetScale(dmScale / ZOOM_STEP);
      else if (e.key === "0") dmReset();
    });
  }

  /* ---------- Initial route ---------- */
  show((location.hash || "#overview").slice(1), false);
})();
