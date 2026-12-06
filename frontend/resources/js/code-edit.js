/* MNH reusable code editing controller for Resources pages.
 *
 * This is a convenience gate, not security. The editing password is present in
 * client-side JavaScript and can be discovered by anyone who inspects the page.
 * Genuine access control must be enforced by the server.
 *
 * Every matching code block starts read-only. Clicking "Enable Editing" asks
 * for the password and unlocks only that block. Saved changes live in
 * localStorage; the resource HTML is never modified.
 */
(function () {
  "use strict";

  var PASSWORD = "mnh";
  var STORAGE_PREFIX = "mnh.codeedit.v1";
  var STYLE_ID = "mnh-code-edit-styles";
  var ICON_PATHS = {
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    save: '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z"/><path d="M17 21v-8H7v8"/><path d="M7 3v5h8"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
    restore: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
    lock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    unlock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/>',
    check: '<path d="M20 6 9 17l-5-5"/>'
  };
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

  var dirtyBlocks = [];
  var dialogState = null;
  var dialogNode = null;

  function pagePath() {
    return String(window.location.pathname || "").replace(/\/+$/, "");
  }

  function pageKey() {
    var parts = pagePath().split("/");
    return parts[parts.length - 1] || "resources";
  }

  function selectorForPage() {
    var path = pagePath();
    for (var i = 0; i < PAGE_SELECTORS.length; i += 1) {
      if (PAGE_SELECTORS[i].match.test(path)) return PAGE_SELECTORS[i].selector;
    }
    return "";
  }

  function hashText(value) {
    var text = String(value || "");
    var hash = 2166136261;
    for (var i = 0; i < text.length; i += 1) {
      hash ^= text.charCodeAt(i);
      hash = (hash * 16777619) >>> 0;
    }
    return hash.toString(36);
  }

  function collectText(node) {
    var out = "";
    if (!node) return out;
    for (var child = node.firstChild; child; child = child.nextSibling) {
      if (child.nodeType === 3) {
        out += child.nodeValue;
      } else if (child.nodeType === 1) {
        var tag = String(child.nodeName || "").toUpperCase();
        if (tag === "BR") {
          out += "\n";
        } else {
          out += collectText(child);
          if (tag === "DIV" || tag === "P") out += "\n";
        }
      }
    }
    return out;
  }

  function readCode(element) {
    return collectText(element);
  }

  function codeHost(element) {
    if (!element) return null;
    if (String(element.tagName || "").toUpperCase() === "PRE") return element;
    return element.closest ? element.closest("pre") : null;
  }

  function rehighlight(element) {
    var host = codeHost(element);
    if (!host) return;
    if (typeof window.highlightCode !== "function") return;
    try {
      host.removeAttribute("data-highlighted");
      window.highlightCode(host);
    } catch (error) {
      /* Highlighting is decorative; editing must keep working without it. */
    }
  }

  function acceptsPassword(value) {
    return String(value == null ? "" : value).trim().toLowerCase() === PASSWORD;
  }

  function storageKey(page, id) {
    return STORAGE_PREFIX + ":" + page + ":" + id;
  }

  function stableId(element, index, originalText, wrap) {
    if (element.id) return element.id;
    var pre = element.closest ? element.closest("pre") : null;
    if (pre && pre.id) return pre.id;
    if (wrap && wrap.getAttribute("data-cell")) {
      return "cell-" + wrap.getAttribute("data-cell");
    }
    return "block-" + index + "-" + hashText(originalText);
  }

  function safeGet(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (error) {
      return null;
    }
  }

  function safeSet(key, value) {
    try {
      window.localStorage.setItem(key, value);
      return true;
    } catch (error) {
      return false;
    }
  }

  function safeRemove(key) {
    try {
      window.localStorage.removeItem(key);
    } catch (error) {
      /* Storage is optional; restore still works for this page view. */
    }
  }

  function setStatus(node, message) {
    node.textContent = message;
  }

  function iconMarkup(name) {
    var path = ICON_PATHS[name] || ICON_PATHS.edit;
    return '<svg class="mnh-code-edit-icon" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + path + "</svg>";
  }

  function setIconButton(button, icon, label) {
    button.innerHTML = iconMarkup(icon) + '<span class="mnh-code-edit-sr">' + label + "</span>";
    button.setAttribute("aria-label", label);
    button.setAttribute("title", label);
    button.setAttribute("data-icon", icon);
  }

  function setBadge(badge, icon, label, state) {
    badge.innerHTML = iconMarkup(icon) + '<span class="mnh-code-edit-sr">' + label + "</span>";
    badge.setAttribute("aria-label", label);
    badge.setAttribute("title", label);
    badge.setAttribute("data-state", state);
  }

  function makeButton(icon, label, action, className) {
    var button = document.createElement("button");
    button.type = "button";
    button.className = "mnh-code-edit-button" + (className ? " " + className : "");
    setIconButton(button, icon, label);
    button.addEventListener("click", action);
    return button;
  }

  function ensureStyles() {
    if (document.getElementById(STYLE_ID)) return;
    var style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = [
      ".mnh-code-edit-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:7px 9px;margin:6px 0 0;border:1px solid rgba(120,140,170,.55);border-radius:7px;background:rgba(127,140,160,.10);color:inherit;font:600 12px/1.35 system-ui,-apple-system,'Segoe UI',sans-serif}",
      ".mnh-code-edit-bar[data-editing='true']{border-color:#0b7a5a;background:rgba(20,150,105,.14)}",
      ".mnh-code-edit-bar[data-dirty='true']{border-color:#b7791f;background:rgba(183,121,31,.16)}",
      ".mnh-code-edit-badge{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;padding:0;border-radius:999px;border:1px solid currentColor;flex:0 0 auto}",
      ".mnh-code-edit-badge[data-state='editing']{color:#0b7a5a}",
      ".mnh-code-edit-badge[data-state='saved']{color:#b7791f}",
      ".mnh-code-edit-badge[data-state='read-only']{opacity:.8}",
      ".mnh-code-edit-icon{display:block;width:16px;height:16px;pointer-events:none}",
      ".mnh-code-edit-sr{position:absolute!important;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}",
      ".mnh-code-edit-button{appearance:none;cursor:pointer;touch-action:manipulation;display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;padding:0;border:1px solid rgba(127,140,160,.8);border-radius:6px;background:rgba(127,140,160,.12);color:inherit}",
      ".mnh-code-edit-button:hover:not([disabled]),.mnh-code-edit-button:focus-visible{border-color:currentColor;outline:2px solid currentColor;outline-offset:1px}",
      ".mnh-code-edit-button[disabled]{opacity:.48;cursor:not-allowed}",
      ".mnh-code-edit-status{margin-left:auto;font-weight:600;font-size:11.5px;opacity:.9}",
      "[data-mnh-code-editing='true']{display:block;min-width:100%;min-height:1.5em;box-sizing:border-box;border-radius:4px;background:rgba(20,150,105,.07);outline:2px solid #0b7a5a;outline-offset:2px;cursor:text;caret-color:currentColor}",
      "[data-mnh-code-editing='true']:focus{outline:3px solid #0b7a5a;outline-offset:2px}",
      ".mnh-code-edit-modal{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:18px;background:rgba(4,12,20,.68);font:15px/1.5 system-ui,-apple-system,'Segoe UI',sans-serif}",
      ".mnh-code-edit-modal[hidden]{display:none}",
      ".mnh-code-edit-card{width:min(440px,100%);background:#fff;color:#172033;border:1px solid #c7d2e0;border-radius:14px;padding:20px;box-shadow:0 24px 70px rgba(0,0,0,.35)}",
      ".mnh-code-edit-card h2{margin:0 0 8px;font-size:1.2rem;color:#172033}",
      ".mnh-code-edit-card p{margin:0 0 12px;color:#3a4a61}",
      ".mnh-code-edit-card label{display:block;margin:0 0 6px;font-weight:700;color:#172033}",
      ".mnh-code-edit-card label[hidden]{display:none}",
      ".mnh-code-edit-card input{width:100%;box-sizing:border-box;padding:9px 10px;border:1px solid #8fa1b8;border-radius:8px;background:#fff;color:#172033;font:inherit}",
      ".mnh-code-edit-error{margin:8px 0 0!important;color:#a4161a!important;font-weight:700}",
      ".mnh-code-edit-error[hidden]{display:none}",
      ".mnh-code-edit-actions{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:8px;margin-top:16px}",
      ".mnh-code-edit-actions button{appearance:none;cursor:pointer;border:1px solid #6f8198;border-radius:8px;background:#eef3f9;color:#172033;padding:8px 13px;font:700 14px/1.2 system-ui,-apple-system,'Segoe UI',sans-serif}",
      ".mnh-code-edit-actions button[type='submit']{background:#0b5d7a;border-color:#0b5d7a;color:#fff}",
      ".mnh-code-edit-actions button:focus-visible{outline:3px solid #0b5d7a;outline-offset:2px}",
      "html.mnh-code-edit-modal-open,html.mnh-code-edit-modal-open body{overflow:hidden}",
      "@media (max-width:640px){.mnh-code-edit-bar{gap:5px;padding:6px}.mnh-code-edit-button{width:40px;height:40px;min-height:40px}.mnh-code-edit-badge{width:36px;height:36px}.mnh-code-edit-status{width:100%;margin-left:0;order:9}}",
      "@media (forced-colors:active){.mnh-code-edit-bar,.mnh-code-edit-button,.mnh-code-edit-card{border:1px solid ButtonText}}"
    ].join("\n");
    document.head.appendChild(style);
  }

  function ensureDialog() {
    if (dialogNode) return dialogNode;
    ensureStyles();
    dialogNode = document.createElement("div");
    dialogNode.className = "mnh-code-edit-modal";
    dialogNode.hidden = true;
    dialogNode.innerHTML = [
      "<div class='mnh-code-edit-card' role='dialog' aria-modal='true' aria-labelledby='mnh-code-edit-title' aria-describedby='mnh-code-edit-message'>",
      "<h2 id='mnh-code-edit-title'></h2>",
      "<p id='mnh-code-edit-message'></p>",
      "<form class='mnh-code-edit-form' novalidate>",
      "<label for='mnh-code-edit-input'>Editing password</label>",
      "<input id='mnh-code-edit-input' type='password' autocomplete='off' autocapitalize='off' spellcheck='false'>",
      "<p class='mnh-code-edit-error' role='alert' hidden></p>",
      "<div class='mnh-code-edit-actions'>",
      "<button type='button' class='mnh-code-edit-cancel'>Cancel</button>",
      "<button type='submit' class='mnh-code-edit-submit'>Unlock</button>",
      "</div></form></div>"
    ].join("");
    document.body.appendChild(dialogNode);

    var form = dialogNode.querySelector(".mnh-code-edit-form");
    var input = dialogNode.querySelector("#mnh-code-edit-input");
    var error = dialogNode.querySelector(".mnh-code-edit-error");
    var cancel = dialogNode.querySelector(".mnh-code-edit-cancel");

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      if (!dialogState) return;
      error.hidden = true;
      error.textContent = "";
      var result;
      try {
        result = dialogState.onSubmit(input.value, error);
      } catch (problem) {
        error.textContent = "The action could not be completed. Try again.";
        error.hidden = false;
        return;
      }
      if (result === false) {
        input.focus();
        input.select();
        return;
      }
      closeDialog();
    });
    cancel.addEventListener("click", closeDialog);
    dialogNode.addEventListener("click", function (event) {
      if (event.target === dialogNode) closeDialog();
    });
    dialogNode.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") return;
      event.preventDefault();
      closeDialog();
    });
    return dialogNode;
  }

  function openDialog(options) {
    var node = ensureDialog();
    options.returnFocus = document.activeElement;
    dialogState = options;
    node.querySelector("#mnh-code-edit-title").textContent = options.title;
    node.querySelector("#mnh-code-edit-message").textContent = options.message;
    var label = node.querySelector("label");
    var input = node.querySelector("#mnh-code-edit-input");
    var error = node.querySelector(".mnh-code-edit-error");
    var submit = node.querySelector(".mnh-code-edit-submit");
    label.hidden = !options.password;
    input.hidden = !options.password;
    input.value = "";
    input.required = !!options.password;
    error.hidden = true;
    error.textContent = "";
    submit.textContent = options.submitLabel;
    node.hidden = false;
    document.documentElement.classList.add("mnh-code-edit-modal-open");
    window.setTimeout(function () {
      if (options.password) input.focus();
      else submit.focus();
    }, 0);
  }

  function closeDialog() {
    var prior = dialogState && dialogState.returnFocus;
    var restoreFocus = !!dialogNode && dialogNode.contains(document.activeElement);
    dialogState = null;
    if (!dialogNode) return;
    dialogNode.hidden = true;
    document.documentElement.classList.remove("mnh-code-edit-modal-open");
    if (restoreFocus && prior && typeof prior.focus === "function") {
      try { prior.focus(); } catch (error) { /* focus is best effort */ }
    }
  }

  function requestPassword(onSuccess) {
    openDialog({
      title: "Enable code editing",
      message: "Enter the editing password to unlock this code block. Only this block is unlocked; other blocks stay read-only. This is a convenience lock for local editing, not secure access control.",
      password: true,
      submitLabel: "Unlock editing",
      onSubmit: function (value, error) {
        if (!acceptsPassword(value)) {
          error.textContent = "Incorrect password. Editing stays locked.";
          error.hidden = false;
          return false;
        }
        onSuccess();
        return true;
      }
    });
  }

  function requestRestore(onConfirm) {
    openDialog({
      title: "Restore the original code?",
      message: "This removes saved changes for this block and restores the code supplied with the resource. Any unsaved edits will be discarded.",
      password: false,
      submitLabel: "Restore original",
      onSubmit: function () {
        onConfirm();
        return true;
      }
    });
  }

  function insertPlainText(element, text, onInput) {
    var value = String(text == null ? "" : text).replace(/\r\n?/g, "\n");
    if (!value) return;
    var selection = window.getSelection && window.getSelection();
    if (!selection || !selection.rangeCount) {
      element.appendChild(document.createTextNode(value));
      onInput();
      return;
    }
    var range = selection.getRangeAt(0);
    range.deleteContents();
    var node = document.createTextNode(value);
    range.insertNode(node);
    range.setStartAfter(node);
    range.collapse(true);
    selection.removeAllRanges();
    selection.addRange(range);
    onInput();
  }

  function extensionFor(element) {
    var page = pageKey();
    if (/python-command-library\.html$/i.test(page)) {
      var card = element.closest ? element.closest(".c") : null;
      return card && card.getAttribute("data-exec-type") === "terminal" ? "txt" : "py";
    }
    if (/python-jupyter-windows-setup-simulation\.html$/i.test(page)) {
      var command = element.closest ? element.closest(".cmd") : null;
      var badge = command ? command.querySelector(".badge") : null;
      return badge && /powershell|\bps\b/i.test(badge.textContent || "") ? "ps1" : "py";
    }
    var firstLine = String(readCode(element) || "").split("\n")[0].trim();
    if (/^(?:python\s+-m\s+(?:pip|jupyter)|py\s+-m\s+pip|pip\s+install|conda\s+install|jupyter\s+)/i.test(firstLine)) {
      return "txt";
    }
    return "py";
  }

  function downloadFilename(element, id) {
    var safeId = String(id || "code").replace(/[^a-z0-9._-]+/gi, "-").replace(/^-+|-+$/g, "").slice(0, 70) || "code";
    var safePage = pageKey().replace(/\.html?$/i, "").replace(/[^a-z0-9._-]+/gi, "-");
    return safePage + "-" + safeId + "." + extensionFor(element);
  }

  function writeClipboard(text) {
    if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      try {
        var area = document.createElement("textarea");
        area.value = text;
        area.setAttribute("readonly", "readonly");
        area.style.position = "fixed";
        area.style.left = "-9999px";
        document.body.appendChild(area);
        area.select();
        var copied = document.execCommand("copy");
        document.body.removeChild(area);
        if (copied) resolve();
        else reject(new Error("clipboard unavailable"));
      } catch (error) {
        reject(error);
      }
    });
  }

  function flash(button, icon, label) {
    var priorIcon = button.getAttribute("data-icon") || "copy";
    var priorLabel = button.getAttribute("aria-label") || "Copy Code";
    setIconButton(button, icon, label);
    window.setTimeout(function () {
      setIconButton(button, priorIcon, priorLabel);
    }, 1300);
  }

  function setup(element, index) {
    var originalText = readCode(element);
    var wrap = element.closest ? element.closest("[data-cell]") : null;
    var id = stableId(element, index, originalText, wrap);
    var key = storageKey(pageKey(), id);
    var saved = safeGet(key);
    if (saved !== null && saved !== originalText) {
      element.textContent = saved;
      rehighlight(element);
    }

    var bar = document.createElement("div");
    bar.className = "mnh-code-edit-bar";
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Code editing controls");
    bar.setAttribute("data-mnh-code-edit-bar", id);
    bar.setAttribute("data-editing", "false");
    bar.setAttribute("data-dirty", "false");

    var badge = document.createElement("span");
    badge.className = "mnh-code-edit-badge";
    if (saved !== null && saved !== originalText) setBadge(badge, "check", "Saved edit", "saved");
    else setBadge(badge, "lock", "Read-only", "read-only");

    var enableButton = makeButton("edit", "Enable Editing", function () {
      if (unlocked) return;
      requestPassword(function () {
        unlock();
        setStatus(status, "Editing enabled. Only this code block is unlocked.");
      });
    });
    var saveButton = makeButton("save", "Save Changes", function () {
      var text = readCode(element);
      if (!safeSet(key, text)) {
        setStatus(status, "This browser blocked saving. Use Download Code to keep your changes.");
        return;
      }
      element.textContent = text;
      rehighlight(element);
      dirty = false;
      bar.setAttribute("data-dirty", "false");
      saveButton.disabled = true;
      if (text === originalText) {
        if (unlocked) setBadge(badge, "edit", "Editing", "editing");
        else setBadge(badge, "lock", "Read-only", "read-only");
      } else {
        setBadge(badge, "check", "Saved edit", "saved");
      }
      setStatus(status, "Changes saved in this browser.");
    });
    var copyButton = makeButton("copy", "Copy Code", function () {
      var text = readCode(element);
      writeClipboard(text).then(function () {
        flash(copyButton, "check", "Copied");
        setStatus(status, "Modified code copied to the clipboard.");
      }).catch(function () {
        setStatus(status, "Copy failed. Select the code and copy it manually.");
      });
    });
    var downloadButton = makeButton("download", "Download Code", function () {
      var text = readCode(element);
      var blob = new Blob([text], { type: "text/plain;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var link = document.createElement("a");
      link.href = url;
      link.download = downloadFilename(element, id);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.setTimeout(function () { URL.revokeObjectURL(url); }, 0);
      setStatus(status, "Modified code downloaded.");
    });
    var restoreButton = makeButton("restore", "Restore Original", function () {
      requestRestore(function () {
        safeRemove(key);
        element.textContent = originalText;
        rehighlight(element);
        dirty = false;
        bar.setAttribute("data-dirty", "false");
        saveButton.disabled = true;
        setBadge(badge, unlocked ? "edit" : "lock", unlocked ? "Editing" : "Read-only", unlocked ? "editing" : "read-only");
        setStatus(status, "Original code restored.");
      });
    });
    saveButton.disabled = true;

    var status = document.createElement("span");
    status.className = "mnh-code-edit-status";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    setStatus(status, saved !== null && saved !== originalText ? "Saved edit loaded. Read-only until unlocked." : "Read-only until unlocked.");

    bar.appendChild(badge);
    bar.appendChild(enableButton);
    bar.appendChild(saveButton);
    bar.appendChild(copyButton);
    bar.appendChild(downloadButton);
    bar.appendChild(restoreButton);
    bar.appendChild(status);

    var anchor = element;
    if (element.tagName === "CODE") anchor = element.closest("pre") || element;
    if (anchor.parentNode) anchor.parentNode.insertBefore(bar, anchor);

    var unlocked = false;
    var dirty = false;
    var block = { get dirty() { return dirty; } };
    dirtyBlocks.push(block);

    function markDirty() {
      if (!unlocked) return;
      dirty = true;
      bar.setAttribute("data-dirty", "true");
      saveButton.disabled = false;
      setStatus(status, "Unsaved changes. Use Save Changes to keep them after refresh.");
    }

    function unlock() {
      unlocked = true;
      /* Flatten any syntax-highlight spans so typing cannot trap text inside
       * a token. Highlighting is restored on save and on restore. */
      element.textContent = readCode(element);
      element.setAttribute("contenteditable", "true");
      element.setAttribute("spellcheck", "false");
      element.setAttribute("autocapitalize", "off");
      element.setAttribute("autocomplete", "off");
      element.setAttribute("data-mnh-code-editing", "true");
      element.classList.add("mnh-code-editing");
      bar.setAttribute("data-editing", "true");
      setBadge(badge, "edit", "Editing", "editing");
      enableButton.disabled = true;
      setIconButton(enableButton, "unlock", "Editing enabled");
      saveButton.disabled = false;
      try { element.focus(); } catch (error) { /* focus is best effort */ }
    }

    element.addEventListener("input", markDirty);
    element.addEventListener("keydown", function (event) {
      if (!unlocked) return;
      if (event.key === "Enter") {
        event.preventDefault();
        insertPlainText(element, "\n", markDirty);
      } else if (event.key === "Tab") {
        event.preventDefault();
        insertPlainText(element, "    ", markDirty);
      }
    });
    element.addEventListener("paste", function (event) {
      if (!unlocked) return;
      event.preventDefault();
      var clipboard = event.clipboardData || window.clipboardData;
      var text = clipboard ? clipboard.getData("text/plain") : "";
      insertPlainText(element, text, markDirty);
    });
  }

  function init() {
    if (!document.body) return;
    var selector = selectorForPage();
    if (!selector) return;
    ensureStyles();
    var nodes = document.querySelectorAll(selector);
    for (var i = 0; i < nodes.length; i += 1) {
      var node = nodes[i];
      if (node.getAttribute("data-mnh-code-edit") === "1") continue;
      node.setAttribute("data-mnh-code-edit", "1");
      setup(node, i);
    }
  }

  window.addEventListener("beforeunload", function (event) {
    for (var i = 0; i < dirtyBlocks.length; i += 1) {
      if (!dirtyBlocks[i].dirty) continue;
      event.preventDefault();
      event.returnValue = "You have unsaved code changes.";
      return event.returnValue;
    }
  });

  window.MNHCodeEdit = {
    version: "1",
    password: PASSWORD,
    acceptsPassword: acceptsPassword,
    collectText: collectText,
    pageKey: pageKey,
    storageKey: storageKey
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
