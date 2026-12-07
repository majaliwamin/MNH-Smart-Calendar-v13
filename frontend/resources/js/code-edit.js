/* MNH shared Resources code editor.
 * Central cloud storage is authoritative. localStorage is used only as a
 * recoverable migration/backup source for legacy browser-only edits.
 */
(function () {
  "use strict";
  var PREFIX = "mnh.codeedit.v1";
  var BACKUP_PREFIX = "mnh.codeedit.backup.v1";
  var STYLE_ID = "mnh-code-edit-styles";
  var POLL_MS = 20000;
  var dirtyBlocks = [];
  var refreshers = [];
  var cloudBlocks = {};
  var cloudLoaded = false;
  var cloudRequest = null;
  var PAGE_SELECTORS = [
    { match: /python-command-library\.html$/i, selector: ".c > pre:not(.o)" },
    { match: /python-statistical-tests-glossary\.html$/i, selector: 'pre[id^="code-"] > code' },
    { match: /chi-square-test-lab\.html$/i, selector: ".code-wrap pre > code" },
    { match: /hypothesis-testing-lab\.html$/i, selector: ".code-wrap pre > code" },
    { match: /python-jupyter-windows-setup-simulation\.html$/i, selector: ".cmd pre > code" },
    { match: /stat8100_practical_companion\.html$/i, selector: ".code-wrap pre > code" },
    { match: /stat-8100-biostatistics-python-workbook\.html$/i, selector: ".card > pre" },
    { match: /alternative-python-guide-must-teaching-slides\.html$/i, selector: ".card > pre" }
  ];
  function pageKey() {
    var parts = String(window.location.pathname || "").replace(/\/+$/, "").split("/");
    return parts[parts.length - 1] || "resources";
  }
  function apiBase() {
    var meta = document.querySelector('meta[name="mnh-api-base-url"]');
    var configured = window.MNH_API_BASE_URL || (meta && meta.content) || "";
    if (!configured && /(^|\.)github\.io$/i.test(window.location.hostname)) return "";
    return String(configured || window.location.origin).replace(/\/+$/, "");
  }
  function baseUrl() {
    var base = apiBase();
    if (!base) throw new Error("Configure MNH_API_BASE_URL for GitHub Pages Resources.");
    if (window.location.protocol === "https:" && /^http:/i.test(base)) throw new Error("The cloud API must use HTTPS.");
    return base;
  }
  function editorIdentity() {
    var user = window.MNH_USER || {};
    return String(user.email || user.username || user.name || "").slice(0, 120);
  }
  function pageEndpoint() { return baseUrl() + "/api/resource-code/" + encodeURIComponent(pageKey()); }
  function blockEndpoint(id) { return pageEndpoint() + "/" + encodeURIComponent(id); }
  function textOf(node) {
    if (!node) return "";
    var out = "";
    function walk(parent) {
      for (var child = parent.firstChild; child; child = child.nextSibling) {
        if (child.nodeType === 3) out += child.nodeValue;
        else if (child.nodeType === 1) {
          var tag = String(child.nodeName).toUpperCase();
          if (tag === "BR") out += "\n";
          else { walk(child); if (tag === "DIV" || tag === "P") out += "\n"; }
        }
      }
    }
    walk(node);
    return out;
  }
  function blockId(el, index, original) {
    if (el.id) return el.id;
    var pre = el.closest ? el.closest("pre") : null;
    if (pre && pre.id) return pre.id;
    var cell = el.closest ? el.closest("[data-cell]") : null;
    if (cell && cell.getAttribute("data-cell")) return "cell-" + cell.getAttribute("data-cell");
    var hash = 2166136261;
    for (var i = 0; i < original.length; i++) { hash ^= original.charCodeAt(i); hash = Math.imul(hash, 16777619); }
    return "block-" + index + "-" + (hash >>> 0).toString(36);
  }
  function storageKey(id) { return PREFIX + ":" + pageKey() + ":" + id; }
  function backupKey(id) { return BACKUP_PREFIX + ":" + pageKey() + ":" + id; }
  function localGet(key) { try { return localStorage.getItem(key); } catch (_) { return null; } }
  function localSet(key, value) { try { localStorage.setItem(key, value); return true; } catch (_) { return false; } }
  function localRemove(key) { try { localStorage.removeItem(key); } catch (_) {} }
  function request(url, method, payload) {
    return fetch(url, {
      method: method || "GET",
      headers: payload ? { "Content-Type": "application/json" } : {},
      credentials: "omit", cache: "no-store",
      body: payload ? JSON.stringify(payload) : undefined
    }).then(function (response) {
      return response.text().then(function (raw) {
        var data = {};
        try { data = raw ? JSON.parse(raw) : {}; } catch (_) {}
        if (!response.ok) {
          var error = new Error(data.error || data.detail || ("Request failed (" + response.status + ")"));
          error.status = response.status; error.data = data; throw error;
        }
        return data;
      });
    });
  }
  function fetchPageCloud() {
    if (cloudRequest) return cloudRequest;
    cloudRequest = request(pageEndpoint(), "GET").then(function (data) {
      cloudBlocks = data.blocks || {};
      cloudLoaded = true;
      for (var i = 0; i < refreshers.length; i++) refreshers[i]();
      return cloudBlocks;
    }).finally(function () { cloudRequest = null; });
    return cloudRequest;
  }
  function showDialog(options) {
    return new Promise(function (resolve) {
      var overlay = document.createElement("div");
      overlay.className = "mnh-code-edit-modal";
      var card = document.createElement("div");
      card.className = "mnh-code-edit-card";
      card.setAttribute("role", "dialog");
      card.setAttribute("aria-modal", "true");
      var title = document.createElement("h2"); title.textContent = options.title;
      var message = document.createElement("p"); message.textContent = options.message;
      var form = document.createElement("form"); form.noValidate = true;
      var input = null;
      if (options.password) {
        var label = document.createElement("label"); label.textContent = "Editing password";
        input = document.createElement("input"); input.type = "password";
        input.autocomplete = "off"; input.autocapitalize = "off"; input.spellcheck = false;
        form.appendChild(label); form.appendChild(input);
      }
      var actions = document.createElement("div"); actions.className = "mnh-code-edit-actions";
      var cancel = document.createElement("button"); cancel.type = "button"; cancel.textContent = "Cancel";
      var submit = document.createElement("button"); submit.type = "submit";
      submit.textContent = options.submitLabel || "Continue";
      actions.appendChild(cancel); actions.appendChild(submit); form.appendChild(actions);
      card.appendChild(title); card.appendChild(message); card.appendChild(form); overlay.appendChild(card);
      document.body.appendChild(overlay);
      var settled = false;
      function finish(value) {
        if (settled) return;
        settled = true;
        if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
        document.documentElement.classList.remove("mnh-code-edit-modal-open");
        resolve(value);
      }
      form.addEventListener("submit", function (event) {
        event.preventDefault(); finish(options.password ? input.value : true);
      });
      cancel.addEventListener("click", function () { finish(null); });
      overlay.addEventListener("click", function (event) { if (event.target === overlay) finish(null); });
      overlay.addEventListener("keydown", function (event) {
        if (event.key === "Escape") { event.preventDefault(); finish(null); }
      });
      document.documentElement.classList.add("mnh-code-edit-modal-open");
      if (input) input.focus(); else submit.focus();
    });
  }
  function passwordPrompt() {
    return showDialog({
      title: "Enable code editing",
      message: "Enter the editing password. The MNH server validates it; this page does not store it.",
      password: true, submitLabel: "Unlock editing"
    }).then(function (value) {
      if (value === null) throw new Error("Editing cancelled.");
      return value;
    });
  }
  function confirmDialog(title, message, submitLabel) {
    return showDialog({ title: title, message: message, password: false, submitLabel: submitLabel || "Continue" })
      .then(function (value) { return value === true; });
  }
  function authorize(password) {
    return request(baseUrl() + "/api/resource-code/authorize", "POST", { password: password });
  }
  function setStatus(node, value) { node.textContent = value; }
  function setBadge(node, state, label) {
    node.textContent = state === "saved" ? "✓" : state === "editing" ? "✎" : "▣";
    node.title = label; node.setAttribute("aria-label", label); node.setAttribute("data-state", state);
  }
  function highlightCode(pre) {
    if (!pre) return;
    var code = pre.querySelector && pre.querySelector("code");
    if (!code) {
      code = document.createElement("code");
      code.textContent = pre.textContent || "";
      pre.textContent = "";
      pre.appendChild(code);
    }
    var source = code.textContent || "";
    if (!source.trim()) return;
    var langClass = ((code.className || "") + " " + (pre.className || "")).toLowerCase();
    var isR = /language-r|lang-r|r-code/.test(langClass);
    var isSql = /language-sql|lang-sql/.test(langClass);
    var keywords = isR
      ? "if else repeat while function for in next break TRUE FALSE NULL NA NaN Inf return library require data.frame tibble mutate filter select summarise group_by ggplot aes"
      : isSql
      ? "SELECT FROM WHERE AND OR NOT NULL AS JOIN LEFT RIGHT INNER OUTER ON GROUP BY ORDER HAVING COUNT SUM AVG MIN MAX DISTINCT INSERT INTO VALUES UPDATE SET DELETE CREATE TABLE PRIMARY KEY"
      : "and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield False None True";
    var builtins = isR ? "c seq mean median sd var sum min max range length table factor as.factor as.numeric as.character read.csv read.table glm lm summary plot hist library require" :
      isSql ? "COUNT SUM AVG MIN MAX COALESCE CAST ROUND" :
      "print len range int float str bool list dict set tuple sum min max abs round sorted enumerate zip isinstance type open super input map filter any all pandas numpy";
    var keyword = new RegExp("^(?:" + keywords.split(/\\s+/).join("|") + ")$", isSql ? "i" : "");
    var builtin = new RegExp("^(?:" + builtins.split(/\\s+/).join("|") + ")$", isSql ? "i" : "");
    var identifier = /^[A-Za-z_$][\\w$]*$/;
    var number = /^\\d/;
    var tokenPattern = new RegExp('#[^\\n]*|--[^\\n]*|\\/\\/[^\\n]*|\\/\\*.*?\\*\\*\\/|(?:[furbFURB]{0,2})?(?:"(?:\\\\.|[^"\\\\])*"|\\x27(?:\\\\.|[^\\x27\\\\])*\\x27)|\\b\\d+(?:\\.\\d+)?(?:[eE][+-]?\\d+)?\\b|[A-Za-z_$][\\\\w$]*|[-+*/%=<>!&|^~]+', "g");
    var lines = source.split("\\n");
    var fragment = document.createDocumentFragment();
    function addLineTokens(line, lineNode) {
      tokenPattern.lastIndex = 0;
      var last = 0, match;
      while ((match = tokenPattern.exec(line)) !== null) {
        if (match.index > last) lineNode.appendChild(document.createTextNode(line.slice(last, match.index)));
        var token = match[0], cls = "";
        if (token.charAt(0) === "#" || token.indexOf("--") === 0 || token.indexOf("//") === 0 || token.indexOf("/*") === 0) cls = "tok-comment";
        else if (token.charAt(0) === '"' || token.charAt(0) === "'" || /^[furbFURB]{1,2}["']/.test(token)) cls = "tok-string";
        else if (number.test(token)) cls = "tok-number";
        else if (keyword.test(token)) cls = "tok-keyword";
        else if (builtin.test(token)) cls = "tok-builtin";
        else if (identifier.test(token)) cls = line.slice(tokenPattern.lastIndex).trim().charAt(0) === "(" ? "tok-function" : "tok-variable";
        else cls = "tok-operator";
        var span = document.createElement("span");
        span.className = cls;
        span.textContent = token;
        lineNode.appendChild(span);
        last = tokenPattern.lastIndex;
      }
      if (last < line.length) lineNode.appendChild(document.createTextNode(line.slice(last)));
      if (!line.length) lineNode.appendChild(document.createTextNode(" "));
    }
    for (var i = 0; i < lines.length; i++) {
      var lineNode = document.createElement("div");
      lineNode.className = "mnh-code-line";
      lineNode.setAttribute("data-line", String(i + 1));
      addLineTokens(lines[i], lineNode);
      fragment.appendChild(lineNode);
    }
    code.replaceChildren(fragment);
    code.classList.add("mnh-syntax-highlighted");
    pre.setAttribute("data-mnh-highlighted", "1");
  }
  window.highlightCode = highlightCode;
  function rehighlight(el) {
    var pre = el.tagName === "PRE" ? el : (el.closest ? el.closest("pre") : null);
    if (pre && typeof window.highlightCode === "function") {
      try { pre.removeAttribute("data-highlighted"); window.highlightCode(pre); } catch (_) {}
    }
  }
  function applyCode(el, code) { el.textContent = code; rehighlight(el); }
  function styles() {
    if (document.getElementById(STYLE_ID)) return;
    var style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = ".mnh-code-edit-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:7px 9px;margin:6px 0 0;border:1px solid rgba(120,140,170,.55);border-radius:7px;background:rgba(127,140,160,.10);color:inherit;font:600 12px/1.35 system-ui,sans-serif}.mnh-code-edit-bar button{cursor:pointer;border:1px solid rgba(127,140,160,.8);border-radius:6px;padding:6px 9px;background:rgba(127,140,160,.12);color:inherit;font:inherit}.mnh-code-edit-button{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;padding:0}.mnh-code-edit-icon{display:block;width:16px;height:16px;pointer-events:none}.mnh-code-edit-sr{position:absolute!important;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}.mnh-code-edit-bar button:disabled{opacity:.45;cursor:not-allowed}.mnh-code-edit-status{margin-left:auto;font-size:11.5px}.mnh-code-edit-modal{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:18px;background:rgba(4,12,20,.68);font:15px/1.5 system-ui,sans-serif}.mnh-code-edit-card{width:min(440px,100%);background:#fff;color:#172033;border:1px solid #c7d2e0;border-radius:14px;padding:20px;box-shadow:0 24px 70px rgba(0,0,0,.35)}.mnh-code-edit-card h2{margin:0 0 8px;font-size:1.2rem}.mnh-code-edit-card p{margin:0 0 12px}.mnh-code-edit-card label{display:block;margin-bottom:6px;font-weight:700}.mnh-code-edit-card input{width:100%;box-sizing:border-box;padding:9px 10px;border:1px solid #8fa1b8;border-radius:8px;font:inherit}.mnh-code-edit-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:16px}.mnh-code-edit-actions button{cursor:pointer;border:1px solid #6f8198;border-radius:8px;padding:8px 13px;background:#eef3f9;color:#172033;font:700 14px/1.2 system-ui,sans-serif}.mnh-code-edit-actions button[type=submit]{background:#0b5d7a;color:#fff}.mnh-code-edit-modal-open,.mnh-code-edit-modal-open body{overflow:hidden}.mnh-code-edit-badge{display:inline-grid;place-items:center;width:28px;height:28px;border:1px solid currentColor;border-radius:50%}[data-mnh-code-editing=true]{display:block;min-width:100%;box-sizing:border-box;outline:2px solid #0b7a5a;outline-offset:2px;cursor:text;background:rgba(20,150,105,.07)}@media(max-width:640px){.mnh-code-edit-bar button{min-height:40px;touch-action:manipulation}.mnh-code-edit-status{width:100%;margin-left:0}}";
    style.textContent +=
      ".mnh-code-edit-button[data-action='enable-editing'] .mnh-code-edit-icon{stroke:#8b5cf6}.mnh-code-edit-button[data-action='save-changes'] .mnh-code-edit-icon{stroke:#16a34a}.mnh-code-edit-button[data-action='copy-code'] .mnh-code-edit-icon{stroke:#0891b2}.mnh-code-edit-button[data-action='download-code'] .mnh-code-edit-icon{stroke:#2563eb}.mnh-code-edit-button[data-action='restore-original'] .mnh-code-edit-icon{stroke:#ea580c}.mnh-code-edit-button[data-action='review-cloud-version'] .mnh-code-edit-icon{stroke:#0d9488}.mnh-code-edit-button[data-action='review-local-edit'] .mnh-code-edit-icon{stroke:#9333ea}.mnh-code-edit-bar .mnh-code-theme-controls{display:inline-flex;gap:5px;margin-left:4px}.mnh-code-edit-bar .mnh-code-theme-controls button{border-radius:999px;padding:5px 10px;background:#e2e8f0;color:#1e293b;border:1px solid #94a3b8;font-weight:700}.mnh-code-edit-bar .mnh-code-theme-controls button[aria-pressed='true']{background:#1d4ed8;color:#fff;border-color:#1d4ed8}.mnh-code-edit-bar .mnh-code-theme-controls button[data-theme='light'][aria-pressed='true']{background:#f8fafc;color:#0f172a;border-color:#64748b}";
    style.textContent +=
      "pre[data-mnh-code-theme='dark']{background:#0f172a!important;color:#dbeafe!important;border:1px solid #334155;border-radius:9px;padding:14px 12px 14px 0;overflow:auto;line-height:1.65;font:500 13px/1.65 Consolas,'Cascadia Code','Fira Code',monospace;tab-size:4}pre[data-mnh-code-theme='dark'] code{display:block;min-width:max-content;background:transparent!important;color:#dbeafe!important;white-space:pre}" +
      "pre[data-mnh-code-theme='light']{background:#fff!important;color:#172033!important;border:1px solid #cbd5e1;border-radius:9px;padding:14px 12px 14px 0;overflow:auto;line-height:1.65;font:500 13px/1.65 Consolas,'Cascadia Code','Fira Code',monospace;tab-size:4}pre[data-mnh-code-theme='light'] code{display:block;min-width:max-content;background:transparent!important;color:#172033!important;white-space:pre}" +
      "pre[data-mnh-code-theme] .mnh-code-line{display:block;position:relative;min-height:1.65em;padding-left:4.2em;padding-right:1em;counter-increment:mnh-code-line}pre[data-mnh-code-theme] code{counter-reset:mnh-code-line}pre[data-mnh-code-theme] .mnh-code-line:before{content:attr(data-line);position:absolute;left:0;top:0;width:3.1em;padding-right:.8em;text-align:right;color:#64748b;user-select:none;border-right:1px solid rgba(148,163,184,.22)}" +
      "pre[data-mnh-code-theme='dark'] .tok-keyword{color:#60a5fa!important;font-weight:700}pre[data-mnh-code-theme='dark'] .tok-string{color:#fbbf24!important}pre[data-mnh-code-theme='dark'] .tok-comment{color:#94a3b8!important;font-style:italic}pre[data-mnh-code-theme='dark'] .tok-number{color:#c4b5fd!important}pre[data-mnh-code-theme='dark'] .tok-function{color:#93c5fd!important;font-weight:600}pre[data-mnh-code-theme='dark'] .tok-builtin{color:#a5f3fc!important}pre[data-mnh-code-theme='dark'] .tok-variable{color:#e2e8f0!important}pre[data-mnh-code-theme='dark'] .tok-operator{color:#f0abfc!important}" +
      "pre[data-mnh-code-theme='light'] .tok-keyword{color:#0756a5!important;font-weight:700}pre[data-mnh-code-theme='light'] .tok-string{color:#a16207!important}pre[data-mnh-code-theme='light'] .tok-comment{color:#64748b!important;font-style:italic}pre[data-mnh-code-theme='light'] .tok-number{color:#7c3aed!important}pre[data-mnh-code-theme='light'] .tok-function{color:#1d4ed8!important;font-weight:600}pre[data-mnh-code-theme='light'] .tok-builtin{color:#0f766e!important}pre[data-mnh-code-theme='light'] .tok-variable{color:#172033!important}pre[data-mnh-code-theme='light'] .tok-operator{color:#be185d!important}";
    document.head.appendChild(style);
  }
  function extensionFor(el) {
    var page = pageKey();
    if (/python-command-library\.html$/i.test(page)) {
      var card = el.closest ? el.closest(".c") : null;
      return card && card.getAttribute("data-exec-type") === "terminal" ? "txt" : "py";
    }
    if (/python-jupyter-windows-setup-simulation\.html$/i.test(page)) {
      var command = el.closest ? el.closest(".cmd") : null;
      var badge = command ? command.querySelector(".badge") : null;
      return badge && /powershell|\bps\b/i.test(badge.textContent || "") ? "ps1" : "py";
    }
    var first = String(textOf(el) || "").split("\n")[0].trim();
    return /^(?:python\s+-m\s+(?:pip|jupyter)|py\s+-m\s+pip|pip\s+install|conda\s+install|jupyter\s+)/i.test(first) ? "txt" : "py";
  }
  function download(el, id) {
    var blob = new Blob([textOf(el)], { type: "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob), a = document.createElement("a");
    a.href = url; a.download = pageKey().replace(/\.html?$/i, "") + "-" + id.replace(/[^a-z0-9._-]/gi, "-") + ".txt";
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(url); }, 0);
  }
  function setup(el, index) {
    var original = textOf(el), id = blockId(el, index, original);
    var legacy = localGet(storageKey(id));
    var revision = 0, password = null, unlocked = false, dirty = false;
    var pendingCloud = null, firstCloudApply = false;

    var bar = document.createElement("div");
    bar.className = "mnh-code-edit-bar";
    bar.setAttribute("role", "group"); bar.setAttribute("aria-label", "Shared resource code controls");
    var state = document.createElement("span"); state.className = "mnh-code-edit-badge";
    setBadge(state, "read-only", "Read-only");
    var status = document.createElement("span"); status.className = "mnh-code-edit-status";
    status.setAttribute("role", "status"); status.setAttribute("aria-live", "polite");
    setStatus(status, "Loading shared cloud version…");
    var ICON_PATHS = {
      "Enable Editing": '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
      "Save Changes": '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z"/><path d="M17 21v-8H7v8"/><path d="M7 3v5h8"/>',
      "Copy Code": '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
      "Download Code": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
      "Restore Original": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
      "Review Cloud Version": '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/>',
      "Review Local Edit": '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/>'
    };
    function button(label, fn) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "mnh-code-edit-button";
      b.setAttribute("aria-label", label); b.setAttribute("title", label); b.setAttribute("data-action", label.toLowerCase().replace(/\s+/g, "-"));
      b.innerHTML = '<svg class="mnh-code-edit-icon" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + (ICON_PATHS[label] || ICON_PATHS["Enable Editing"]) + '</svg><span class="mnh-code-edit-sr">' + label + '</span>';
      b.addEventListener("click", fn); bar.appendChild(b); return b;
    }
    var enable = button("Enable Editing", function () {
      if (unlocked) return;
      passwordPrompt().then(function (p) {
        return authorize(p).then(function () { password = p; });
      }).then(function () {
        unlocked = true; el.textContent = textOf(el);
        el.setAttribute("contenteditable", "true"); el.setAttribute("spellcheck", "false");
        el.setAttribute("autocapitalize", "off"); el.setAttribute("autocomplete", "off");
        el.setAttribute("data-mnh-code-editing", "true");
        setBadge(state, "editing", "Editing"); enable.disabled = true;
        save.disabled = false; setStatus(status, "Editing · save to publish the shared version."); el.focus();
      }).catch(function (error) { setStatus(status, error.message || "Authorisation failed."); });
    });
    var save = button("Save Changes", function () {
      if (!password) { setStatus(status, "Enable editing and authenticate first."); return; }
      var code = textOf(el); save.disabled = true; setStatus(status, "Saving to cloud…");
      request(blockEndpoint(id), "PUT", {
        code: code, original_code: original, revision: revision, password: password,
        editor_identity: editorIdentity(), action: "save"
      }).then(function (data) {
        revision = Number(data.revision || 0); cloudBlocks[id] = data; dirty = false; pendingCloud = null;
        localSet(backupKey(id), code); localRemove(storageKey(id)); applyCode(el, code);
        setBadge(state, "saved", "Saved to cloud"); setStatus(status, "Saved to cloud · revision " + revision);
        bar.setAttribute("data-dirty", "false");
      }).catch(function (error) {
        if (error.status === 409) {
          fetchPageCloud().then(function () { setStatus(status, "Newer cloud version available · your unsaved draft is protected. Use Review Cloud Version to reconcile."); })
            .catch(function () { setStatus(status, "Conflict detected; your unsaved draft is preserved. Cloud refresh failed."); });
        } else setStatus(status, "Synchronisation failed: " + (error.message || "cloud save failed"));
        save.disabled = false;
      });
    });
    save.disabled = true;
    button("Copy Code", function () {
      var code = textOf(el);
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(code).then(function () { setStatus(status, "Code copied."); }).catch(function () { setStatus(status, "Copy failed; select and copy manually."); });
      else {
        var t = document.createElement("textarea"); t.value = code; document.body.appendChild(t); t.select();
        try { document.execCommand("copy"); setStatus(status, "Code copied."); } catch (_) { setStatus(status, "Copy failed."); } t.remove();
      }
    });
    button("Download Code", function () { download(el, id); setStatus(status, "Code downloaded."); });
    var restore = button("Restore Original", function () {
      function runRestore() {
        confirmDialog("Restore the original code?", "Restore the canonical original code for every user? This creates a new cloud revision.", "Restore original").then(function (confirmed) {
          if (!confirmed) return;
          restore.disabled = true; setStatus(status, "Restoring canonical original in cloud…");
          request(blockEndpoint(id), "PUT", {
            code: original, original_code: original, revision: revision, password: password,
            action: "restore", editor_identity: editorIdentity()
          }).then(function (data) {
            revision = Number(data.revision || 0); cloudBlocks[id] = data; dirty = false; pendingCloud = null;
            original = data.original_code || data.current_code || original;
          applyCode(el, data.current_code || original); setBadge(state, "saved", "Original restored in cloud");
            setStatus(status, "Canonical original restored · revision " + revision);
            localRemove(storageKey(id)); localSet(backupKey(id), original);
            if (unlocked) save.disabled = false;
          }).catch(function (error) {
            if (error.status === 409) fetchPageCloud().then(function () { setStatus(status, "Restore conflict · newer cloud version is available for review."); });
            else setStatus(status, "Restore failed: " + (error.message || "cloud error"));
          }).finally(function () { restore.disabled = false; });
        });
      }
      if (password) runRestore();
      else passwordPrompt().then(function (p) { return authorize(p).then(function () { password = p; runRestore(); }); })
        .catch(function (error) { setStatus(status, error.message || "Authorisation failed."); });
    });
    var review = button("Review Cloud Version", function () {
      if (!pendingCloud) { setStatus(status, "There is no newer cloud version to review."); return; }
      var cloudCode = pendingCloud.current_code;
      confirmDialog("Review cloud version", "A newer cloud revision is available. Replace your current draft with it? Your current draft will first be backed up in this browser.", "Load cloud version").then(function (confirmed) {
        if (confirmed) {
          localSet(backupKey(id), textOf(el)); applyCode(el, cloudCode);
          revision = Number(pendingCloud.revision || revision); pendingCloud = null; dirty = false;
          bar.setAttribute("data-dirty", "false"); save.disabled = !unlocked;
          setBadge(state, "saved", "Cloud version loaded");
          setStatus(status, "Latest cloud version loaded · your previous draft is backed up locally.");
        } else setStatus(status, "Your draft was kept. No changes were applied.");
      });
    });
    review.hidden = true;
    var migrate = button("Review Local Edit", function () {
      if (legacy === null) return;
      confirmDialog("Review previous local edit", "A previous browser-only edit was found. Publish it to the shared cloud version? A recoverable browser backup will be retained.", "Publish local edit").then(function (confirmed) {
        if (!confirmed) return;
        passwordPrompt().then(function (p) {
        return authorize(p).then(function () {
          password = p;
          return request(blockEndpoint(id), "PUT", {
            code: legacy, original_code: original, revision: revision, password: password,
            action: "save", editor_identity: editorIdentity()
          });
        });
      }).then(function (data) {
        revision = Number(data.revision || 0); cloudBlocks[id] = data;
        localSet(backupKey(id), legacy); localRemove(storageKey(id)); legacy = null;
        applyCode(el, data.current_code); setBadge(state, "saved", "Migrated to cloud");
        setStatus(status, "Previous local edit published to cloud · revision " + revision);
        migrate.hidden = true;
        }).catch(function (error) {
          if (error.status === 409) fetchPageCloud().then(function () { setStatus(status, "Migration conflict · local backup retained. Review the cloud version before retrying."); });
          else setStatus(status, "Migration failed; local edit retained: " + (error.message || "cloud error"));
        });
      });
    });
    if (legacy === null || legacy === original) migrate.hidden = true;

    function refresh() {
      if (!cloudLoaded) return;
      var data = cloudBlocks[id];
      if (legacy !== null && legacy !== original) {
        migrate.hidden = !!(data && data.exists && legacy === data.current_code);
      }
      if (!data || !data.exists) {
        if (!firstCloudApply && !dirty) { revision = 0; applyCode(el, original); firstCloudApply = true; }
        if (!dirty && !pendingCloud) setStatus(status, "Read-only · canonical resource version");
        return;
      }
      if (!firstCloudApply && typeof data.original_code === "string") original = data.original_code;
      var incomingRevision = Number(data.revision || 0);
      if (dirty && incomingRevision > revision) {
        pendingCloud = data; review.hidden = false;
        setStatus(status, "Newer cloud version available · your unsaved draft is protected");
        return;
      }
      if (!dirty && (!firstCloudApply || incomingRevision > revision)) {
        revision = incomingRevision; applyCode(el, data.current_code); firstCloudApply = true;
        setBadge(state, "saved", "Shared cloud version");
        setStatus(status, "Shared cloud version · revision " + revision);
      }
      if (!pendingCloud) review.hidden = true;
    }
    function markDirty() {
      if (!unlocked) return;
      dirty = true; bar.setAttribute("data-dirty", "true"); save.disabled = false;
      setStatus(status, "Unsaved edits · not yet shared with other users");
    }
    el.addEventListener("input", markDirty);
    el.addEventListener("keydown", function (event) {
      if (!unlocked) return;
      if (event.key === "Enter") { event.preventDefault(); document.execCommand("insertText", false, "\n"); }
      if (event.key === "Tab") { event.preventDefault(); document.execCommand("insertText", false, "    "); }
    });
    el.addEventListener("paste", function (event) {
      if (!unlocked) return;
      event.preventDefault(); var clip = event.clipboardData || window.clipboardData;
      document.execCommand("insertText", false, clip ? clip.getData("text/plain") : "");
    });
    var themeTarget = el.tagName === "PRE" ? el : (el.closest ? el.closest("pre") : null);
    if (themeTarget) {
      var themeControls = document.createElement("span");
      themeControls.className = "mnh-code-theme-controls";
      themeControls.setAttribute("role", "group");
      themeControls.setAttribute("aria-label", "Code colour theme");
      var themeKey = "mnh.code.theme.v1:" + pageKey() + ":" + id;
      var savedTheme = localGet(themeKey);
      var activeTheme = savedTheme === "light" ? "light" : "dark";
      function applyTheme(theme) {
        activeTheme = theme;
        themeTarget.setAttribute("data-mnh-code-theme", theme);
        localSet(themeKey, theme);
        darkThemeButton.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
        lightThemeButton.setAttribute("aria-pressed", theme === "light" ? "true" : "false");
      }
      var darkThemeButton = document.createElement("button");
      darkThemeButton.type = "button"; darkThemeButton.textContent = "Dark"; darkThemeButton.setAttribute("data-theme", "dark");
      darkThemeButton.addEventListener("click", function () { applyTheme("dark"); });
      var lightThemeButton = document.createElement("button");
      lightThemeButton.type = "button"; lightThemeButton.textContent = "White"; lightThemeButton.setAttribute("data-theme", "light");
      lightThemeButton.addEventListener("click", function () { applyTheme("light"); });
      themeControls.appendChild(darkThemeButton);
      themeControls.appendChild(lightThemeButton);
      applyTheme(activeTheme);
      bar.appendChild(themeControls);
    }
    bar.appendChild(state); bar.appendChild(status);
    var anchor = el.tagName === "CODE" ? (el.closest("pre") || el) : el;
    if (anchor.parentNode) anchor.parentNode.insertBefore(bar, anchor);
    dirtyBlocks.push({ get dirty() { return dirty; } });
    refreshers.push(refresh);
    if (legacy !== null && legacy !== original) {
      localSet(backupKey(id), legacy);
      migrate.hidden = false;
    }
  }
  function refreshAll() {
    fetchPageCloud().catch(function (error) {
      for (var i = 0; i < refreshers.length; i++) {
        try { refreshers[i](); } catch (_) {}
      }
      var statuses = document.querySelectorAll(".mnh-code-edit-status");
      for (var j = 0; j < statuses.length; j++) if (!cloudLoaded) statuses[j].textContent = "Synchronisation failed: " + (error.message || "cloud unavailable");
    });
  }
  function init() {
    var path = String(window.location.pathname || ""), selector = "";
    for (var i = 0; i < PAGE_SELECTORS.length; i++) if (PAGE_SELECTORS[i].match.test(path)) { selector = PAGE_SELECTORS[i].selector; break; }
    if (!selector || !document.body) return;
    styles();
    var nodes = document.querySelectorAll(selector);
    for (var n = 0; n < nodes.length; n++) {
      if (nodes[n].getAttribute("data-mnh-code-edit") === "1") continue;
      nodes[n].setAttribute("data-mnh-code-edit", "1"); rehighlight(nodes[n]); setup(nodes[n], n);
    }
    refreshAll();
    window.setInterval(refreshAll, POLL_MS);
    window.addEventListener("focus", refreshAll);
    document.addEventListener("visibilitychange", function () { if (document.visibilityState === "visible") refreshAll(); });
  }
  window.addEventListener("beforeunload", function (event) {
    for (var i = 0; i < dirtyBlocks.length; i++) if (dirtyBlocks[i].dirty) {
      event.preventDefault(); event.returnValue = "You have unsaved code changes."; return event.returnValue;
    }
  });
  window.MNHCodeEdit = { version: "3-cloud", pageKey: pageKey, apiBase: apiBase };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
