/* MNH shared Resources code editor.
 * The cloud API is authoritative. localStorage is retained only as a recovery
 * source for edits created by the previous browser-only editor.
 */
(function () {
  "use strict";
  var PREFIX = "mnh.codeedit.v1";
  var BACKUP_PREFIX = "mnh.codeedit.backup.v1";
  var STYLE_ID = "mnh-code-edit-styles";
  var POLL_MS = 20000;
  var dirtyBlocks = [];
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
    var parts = String(location.pathname || "").replace(/\/+$/, "").split("/");
    return parts[parts.length - 1] || "resources";
  }
  function apiBase() {
    var meta = document.querySelector('meta[name="mnh-api-base-url"]');
    var configured = window.MNH_API_BASE_URL || (meta && meta.content) || "";
    if (!configured && /(^|\.)github\.io$/i.test(location.hostname)) return "";
    return String(configured || location.origin).replace(/\/+$/, "");
  }
  function apiUrl(path) {
    var base = apiBase();
    if (!base) throw new Error("Configure MNH_API_BASE_URL for GitHub Pages Resources.");
    if (location.protocol === "https:" && /^http:/i.test(base)) throw new Error("The cloud API must use HTTPS.");
    return base + "/api/resource-code/" + encodeURIComponent(pageKey()) + "/" + encodeURIComponent(path);
  }
  function textOf(node) {
    if (!node) return "";
    var out = "";
    function walk(parent) {
      for (var child = parent.firstChild; child; child = child.nextSibling) {
        if (child.nodeType === 3) out += child.nodeValue;
        else if (child.nodeType === 1) {
          var tag = String(child.nodeName).toUpperCase();
          if (tag === "BR") out += "\n";
          else {
            walk(child);
            if (tag === "DIV" || tag === "P") out += "\n";
          }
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
  function escapeHtml(s) { return String(s).replace(/[&<>"']/g, function (c) { return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]; }); }
  function request(path, method, payload) {
    return fetch(path, {
      method: method || "GET",
      headers: payload ? { "Content-Type": "application/json" } : {},
      credentials: "omit",
      cache: "no-store",
      body: payload ? JSON.stringify(payload) : undefined
    }).then(function (response) {
      return response.text().then(function (raw) {
        var data = {};
        try { data = raw ? JSON.parse(raw) : {}; } catch (_) {}
        if (!response.ok) {
          var error = new Error(data.error || data.detail || ("Request failed (" + response.status + ")"));
          error.status = response.status;
          error.data = data;
          throw error;
        }
        return data;
      });
    });
  }
  function endpoint(id) { return apiUrl(id); }
  function setStatus(node, value) { node.textContent = value; }
  function badge(node, state, label) {
    node.textContent = state === "saved" ? "✓" : state === "editing" ? "✎" : "▣";
    node.title = label;
    node.setAttribute("aria-label", label);
    node.setAttribute("data-state", state);
  }
  function rehighlight(el) {
    var pre = el.tagName === "PRE" ? el : (el.closest ? el.closest("pre") : null);
    if (pre && typeof window.highlightCode === "function") {
      try { pre.removeAttribute("data-highlighted"); window.highlightCode(pre); } catch (_) {}
    }
  }
  function styles() {
    if (document.getElementById(STYLE_ID)) return;
    var style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = ".mnh-code-edit-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:7px 9px;margin:6px 0 0;border:1px solid rgba(120,140,170,.55);border-radius:7px;background:rgba(127,140,160,.10);color:inherit;font:600 12px/1.35 system-ui,sans-serif}.mnh-code-edit-bar button{cursor:pointer;border:1px solid rgba(127,140,160,.8);border-radius:6px;padding:6px 9px;background:rgba(127,140,160,.12);color:inherit;font:inherit}.mnh-code-edit-bar button:disabled{opacity:.45;cursor:not-allowed}.mnh-code-edit-status{margin-left:auto;font-size:11.5px}.mnh-code-edit-badge{display:inline-grid;place-items:center;width:28px;height:28px;border:1px solid currentColor;border-radius:50%}[data-mnh-code-editing=true]{display:block;min-width:100%;box-sizing:border-box;outline:2px solid #0b7a5a;outline-offset:2px;cursor:text;background:rgba(20,150,105,.07)}@media(max-width:640px){.mnh-code-edit-bar button{min-height:38px}.mnh-code-edit-status{width:100%;margin-left:0}}";
    document.head.appendChild(style);
  }
  function passwordPrompt() {
    var value = window.prompt("Enter the resource editing password. It is checked securely by the MNH server.");
    return value === null ? Promise.reject(new Error("Editing cancelled.")) : Promise.resolve(value);
  }
  function authorize(password) {
    var base = apiBase();
    if (!base) return Promise.reject(new Error("Configure MNH_API_BASE_URL for GitHub Pages Resources."));
    if (location.protocol === "https:" && /^http:/i.test(base)) return Promise.reject(new Error("The cloud API must use HTTPS."));
    return request(base + "/api/resource-code/authorize", "POST", { password: password });
  }
  function applyCloud(el, code) {
    el.textContent = code;
    rehighlight(el);
  }
  function download(el, id) {
    var text = textOf(el);
    var blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = pageKey().replace(/\.html?$/i, "") + "-" + id.replace(/[^a-z0-9._-]/gi, "-") + ".txt";
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 0);
  }
  function setup(el, index) {
    var original = textOf(el);
    var id = blockId(el, index, original);
    var key = storageKey(id);
    var legacy = localGet(key);
    var revision = 0;
    var password = null;
    var unlocked = false;
    var dirty = false;
    var cloudAvailable = false;
    var pendingCloud = null;

    var bar = document.createElement("div");
    bar.className = "mnh-code-edit-bar";
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Shared resource code controls");
    var state = document.createElement("span");
    state.className = "mnh-code-edit-badge";
    badge(state, "read-only", "Read-only");
    var status = document.createElement("span");
    status.className = "mnh-code-edit-status";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    setStatus(status, "Loading shared cloud version…");
    function button(label, fn) {
      var b = document.createElement("button");
      b.type = "button"; b.textContent = label; b.addEventListener("click", fn); bar.appendChild(b);
      return b;
    }
    var enable = button("Enable Editing", function () {
      if (unlocked) return;
      passwordPrompt().then(authorize).then(function () {
        return passwordPrompt().then(function (value) { password = value; });
      }).then(function () {
        unlocked = true;
        el.textContent = textOf(el);
        el.setAttribute("contenteditable", "true");
        el.setAttribute("spellcheck", "false");
        el.setAttribute("autocapitalize", "off");
        el.setAttribute("autocomplete", "off");
        el.setAttribute("data-mnh-code-editing", "true");
        badge(state, "editing", "Editing");
        enable.disabled = true;
        save.disabled = false;
        setStatus(status, "Editing. Save publishes this version to every user.");
        el.focus();
      }).catch(function (error) { setStatus(status, error.message || "Authorisation failed."); });
    });
    var save = button("Save Changes", function () {
      if (!password) { setStatus(status, "Enable editing and authenticate first."); return; }
      var code = textOf(el);
      save.disabled = true;
      setStatus(status, "Saving to cloud…");
      request(endpoint(id), "PUT", {
        code: code, original_code: original, revision: revision, password: password,
        editor_identity: "authorised-resource-editor", action: "save"
      }).then(function (data) {
        revision = data.revision || 0;
        cloudAvailable = true;
        dirty = false;
        localSet(backupKey(id), code);
        localRemove(key);
        el.textContent = code; rehighlight(el);
        badge(state, "saved", "Saved to cloud");
        setStatus(status, "Saved to cloud · revision " + revision);
        bar.setAttribute("data-dirty", "false");
      }).catch(function (error) {
        if (error.status === 409) {
          return refresh(true).then(function () {
            setStatus(status, "Newer cloud version available. Your unsaved edit is preserved; review and reconcile before saving.");
          });
        }
        setStatus(status, "Synchronisation failed: " + (error.message || "cloud save failed"));
        save.disabled = false;
      });
    });
    save.disabled = true;
    button("Copy Code", function () {
      var code = textOf(el);
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(code).then(function () { setStatus(status, "Code copied."); }).catch(function () { setStatus(status, "Copy failed; select and copy manually."); });
      else { var t = document.createElement("textarea"); t.value = code; document.body.appendChild(t); t.select(); try { document.execCommand("copy"); setStatus(status, "Code copied."); } catch (_) { setStatus(status, "Copy failed."); } t.remove(); }
    });
    button("Download Code", function () { download(el, id); setStatus(status, "Code downloaded."); });
    var restore = button("Restore Original", function () {
      if (!password) {
        passwordPrompt().then(function (p) { return authorize(p).then(function () { password = p; doRestore(); }); })
          .catch(function (error) { setStatus(status, error.message || "Authorisation failed."); });
      } else doRestore();
    });
    function doRestore() {
      if (!window.confirm("Restore the canonical original code for every user? This creates a new cloud revision.")) return;
      restore.disabled = true;
      setStatus(status, "Restoring canonical original in cloud…");
      request(endpoint(id), "PUT", { code: original, original_code: original, revision: revision, password: password, action: "restore", editor_identity: "authorised-resource-editor" })
        .then(function (data) {
          revision = data.revision || 0; dirty = false; cloudAvailable = true;
          applyCloud(el, original); badge(state, "saved", "Original restored in cloud");
          setStatus(status, "Canonical original restored · revision " + revision);
          localRemove(key); localSet(backupKey(id), original);
          if (unlocked) save.disabled = false;
        }).catch(function (error) {
          if (error.status === 409) refresh(true).then(function () { setStatus(status, "Restore conflict: newer cloud version loaded for review."); });
          else setStatus(status, "Restore failed: " + (error.message || "cloud error"));
        }).finally(function () { restore.disabled = false; });
    }
    var migrate = button("Review Local Edit", function () {
      var localCode = legacy;
      if (localCode === null) { migrate.disabled = true; return; }
      if (!window.confirm("A previous browser-only edit was found. Keep a backup and publish it to the shared cloud version?")) return;
      passwordPrompt().then(authorize).then(function () {
        return passwordPrompt().then(function (p) { password = p; return request(endpoint(id), "PUT", { code: localCode, original_code: original, revision: revision, password: password, action: "save", editor_identity: "local-edit-migration" }); });
      }).then(function (data) {
        revision = data.revision || 0; cloudAvailable = true;
        localSet(backupKey(id), localCode); localRemove(key); legacy = null;
        applyCloud(el, data.current_code); badge(state, "saved", "Migrated to cloud");
        setStatus(status, "Previous local edit published to cloud · revision " + revision);
        migrate.disabled = true;
      }).catch(function (error) {
        if (error.status === 409) refresh(true).then(function () { setStatus(status, "Migration conflict. Local backup retained; review the latest cloud version first."); });
        else setStatus(status, "Migration failed; local edit retained: " + (error.message || "cloud error"));
      });
    });
    if (legacy === null || legacy === original) migrate.hidden = true;

    function refresh(notifyConflict) {
      return request(endpoint(id), "GET").then(function (data) {
        if (!data.exists) {
          revision = 0; cloudAvailable = true;
          if (!dirty) applyCloud(el, original);
          if (legacy === null || legacy === original) setStatus(status, "Read-only · using canonical resource version");
          return data;
        }
        revision = Math.max(revision, Number(data.revision || 0));
        cloudAvailable = true;
        var incoming = data.current_code;
        if (dirty) {
          pendingCloud = data;
          setStatus(status, "Newer cloud version available · your unsaved changes are protected");
          return data;
        }
        applyCloud(el, incoming);
        badge(state, "saved", "Shared cloud version");
        setStatus(status, "Shared cloud version · revision " + revision);
        return data;
      }).catch(function (error) {
        cloudAvailable = false;
        setStatus(status, "Synchronisation failed: " + (error.message || "cloud unavailable"));
        throw error;
      });
    }
    function markDirty() {
      if (!unlocked) return;
      dirty = true;
      bar.setAttribute("data-dirty", "true");
      save.disabled = false;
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
      event.preventDefault();
      var clip = event.clipboardData || window.clipboardData;
      document.execCommand("insertText", false, clip ? clip.getData("text/plain") : "");
    });
    bar.appendChild(state); bar.appendChild(status);
    var anchor = el.tagName === "CODE" ? (el.closest("pre") || el) : el;
    if (anchor.parentNode) anchor.parentNode.insertBefore(bar, anchor);
    var item = { get dirty() { return dirty; } };
    dirtyBlocks.push(item);
    refresh(false).then(function (data) {
      if (legacy !== null && legacy !== original && (!data.exists || legacy !== data.current_code)) {
        localSet(backupKey(id), legacy);
        migrate.hidden = false;
        setStatus(status, "Previous local-only edit detected · review it to migrate safely");
      }
    }).catch(function () {
      if (legacy !== null && legacy !== original) {
        localSet(backupKey(id), legacy);
        migrate.hidden = false;
        setStatus(status, "Cloud unavailable · previous local edit backed up; do not overwrite it");
      }
    });
    function poll() {
      if (document.visibilityState === "visible") refresh(false).catch(function () {});
    }
    document.addEventListener("visibilitychange", poll);
    window.addEventListener("focus", poll);
    window.setInterval(poll, POLL_MS);
  }
  function init() {
    var path = String(location.pathname || "");
    var selector = "";
    for (var i = 0; i < PAGE_SELECTORS.length; i++) if (PAGE_SELECTORS[i].match.test(path)) { selector = PAGE_SELECTORS[i].selector; break; }
    if (!selector || !document.body) return;
    styles();
    var nodes = document.querySelectorAll(selector);
    for (var n = 0; n < nodes.length; n++) {
      if (nodes[n].getAttribute("data-mnh-code-edit") === "1") continue;
      nodes[n].setAttribute("data-mnh-code-edit", "1");
      setup(nodes[n], n);
    }
  }
  window.addEventListener("beforeunload", function (event) {
    for (var i = 0; i < dirtyBlocks.length; i++) if (dirtyBlocks[i].dirty) {
      event.preventDefault(); event.returnValue = "You have unsaved code changes."; return event.returnValue;
    }
  });
  window.MNHCodeEdit = { version: "2-cloud", pageKey: pageKey, apiBase: apiBase };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
