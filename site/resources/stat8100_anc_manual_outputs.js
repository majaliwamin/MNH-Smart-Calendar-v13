(function () {
  "use strict";

  const PAGE = "stat8100-anc-manual";
  const API_BASE = String(window.MNH_API_BASE_URL || "").replace(/\/$/, "");
  const root = document.getElementById("anc-manual-root");
  if (!root) return;

  let baseOutputs = {};
  let cloudOutputs = {};
  let cloudLoaded = false;
  let activeQuestion = null;
  let editing = false;
  let editPassword = "";
  let draftItems = [];
  let currentRevision = 0;
  let overlay = null;
  let panel = null;
  let contentNode = null;
  let statusNode = null;

  function api(path, method, payload) {
    if (!API_BASE) return Promise.reject(new Error("The MNH API base URL is not configured."));
    return fetch(API_BASE + "/api/" + path, {
      method: method || "GET",
      headers: payload ? { "Content-Type": "application/json" } : {},
      credentials: "omit",
      cache: "no-store",
      body: payload ? JSON.stringify(payload) : undefined
    }).then(function (response) {
      return response.text().then(function (raw) {
        let data = {};
        try { data = raw ? JSON.parse(raw) : {}; } catch (_) {}
        if (!response.ok) throw new Error(data.detail || data.error || ("Request failed (" + response.status + ")"));
        return data;
      });
    });
  }

  function clone(value) { return JSON.parse(JSON.stringify(value || [])); }
  function currentItems(question) {
    const override = cloudOutputs[question];
    return override ? clone(override.items) : clone((baseOutputs[question] || []));
  }
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function setStatus(message, isError) {
    if (!statusNode) return;
    statusNode.textContent = message || "";
    statusNode.dataset.state = isError ? "error" : "normal";
  }
  function button(label, className, handler) {
    const node = el("button", className, label);
    node.type = "button";
    node.addEventListener("click", handler);
    return node;
  }

  async function loadOutputs() {
    const response = await fetch("./stat8100_anc_manual_outputs.json", { cache: "no-store" });
    if (!response.ok) throw new Error("The published JupyterLab output file could not be loaded.");
    const payload = await response.json();
    if (payload.source !== "executed_jupyter_notebook" || !payload.questions) {
      throw new Error("The output file does not identify an executed Jupyter notebook.");
    }
    baseOutputs = payload.questions;
    try {
      const cloud = await api("resource-output/" + PAGE, "GET");
      cloudOutputs = cloud.outputs || {};
      cloudLoaded = true;
    } catch (_) {
      cloudOutputs = {};
      cloudLoaded = false;
    }
    root.dataset.outputsReady = "true";
    addQuestionButtons();
  }

  function addQuestionButtons() {
    root.querySelectorAll("main > section[id^='Q']").forEach(function (section) {
      const qid = section.id;
      if (!/^Q(?:10|[1-9])$/.test(qid) || !baseOutputs[qid] || !baseOutputs[qid].length) return;
      const heading = section.querySelector(":scope > h2");
      if (!heading || heading.querySelector(".anc-output-button")) return;
      const trigger = button("Output", "anc-output-button", function () { openPanel(qid); });
      trigger.setAttribute("aria-label", "Show JupyterLab output for " + qid);
      heading.appendChild(trigger);
    });
  }

  function ensurePanel() {
    if (overlay) return;
    overlay = el("div", "anc-output-overlay");
    overlay.hidden = true;
    overlay.addEventListener("click", function (event) {
      if (event.target === overlay) closePanel();
    });
    panel = el("aside", "anc-output-panel");
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-modal", "true");
    panel.setAttribute("aria-labelledby", "anc-output-title");
    const header = el("div", "anc-output-header");
    const headingWrap = el("div", "anc-output-heading");
    const title = el("h2", "", "JupyterLab output");
    title.id = "anc-output-title";
    const subtitle = el("p", "anc-output-subtitle", "Executed notebook results · read-only until editing is unlocked");
    headingWrap.append(title, subtitle);
    const close = button("×", "anc-output-close", closePanel);
    close.setAttribute("aria-label", "Close output panel");
    header.append(headingWrap, close);
    const toolbar = el("div", "anc-output-toolbar");
    const unlock = button("Unlock editing", "anc-output-unlock", unlockEditing);
    unlock.dataset.role = "unlock";
    toolbar.appendChild(unlock);
    statusNode = el("span", "anc-output-status", "");
    statusNode.setAttribute("role", "status");
    toolbar.appendChild(statusNode);
    contentNode = el("div", "anc-output-content");
    panel.append(header, toolbar, contentNode);
    overlay.appendChild(panel);
    document.body.appendChild(overlay);
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && overlay && !overlay.hidden) closePanel();
    });
  }

  async function openPanel(question) {
    ensurePanel();
    activeQuestion = question;
    editing = false;
    editPassword = "";
    draftItems = currentItems(question);
    currentRevision = cloudOutputs[question] ? Number(cloudOutputs[question].revision || 0) : 0;
    overlay.hidden = false;
    document.documentElement.classList.add("anc-output-open");
    panel.querySelector("#anc-output-title").textContent = question + " · JupyterLab output";
    panel.querySelector(".anc-output-subtitle").textContent =
      "Captured from the executed STAT 8100 notebook · " + (baseOutputs[question] || []).length + " published output item(s)";
    render();
    if (!cloudLoaded) setStatus("Showing published notebook output. Shared editing is unavailable.", true);
    else setStatus("Published notebook output loaded.", false);
    panel.querySelector(".anc-output-close").focus();
  }

  function closePanel() {
    if (!overlay) return;
    overlay.hidden = true;
    document.documentElement.classList.remove("anc-output-open");
    editing = false;
    editPassword = "";
    activeQuestion = null;
    draftItems = [];
  }

  async function unlockEditing() {
    const password = window.prompt("Enter the STAT 8100 resource editing password:");
    if (password === null) return;
    try {
      await api("resource-code/authorize", "POST", { password: password });
      editPassword = password;
      editing = true;
      draftItems = currentItems(activeQuestion);
      render();
      setStatus("Editing unlocked for this panel. Changes are not saved until you select Save outputs.", false);
    } catch (error) {
      setStatus(error.message || "Editing could not be unlocked.", true);
    }
  }

  function renderItem(item, index) {
    const card = el("article", "anc-output-item");
    const top = el("div", "anc-output-item-head");
    const label = el("strong", "", item.title || (item.kind === "image" ? "JupyterLab figure" : "JupyterLab output"));
    const meta = el("span", "anc-output-cell", item.execution_count ? "Cell " + item.execution_count : "Added output");
    top.append(label, meta);
    card.appendChild(top);

    if (item.kind === "image") {
      const img = el("img", "anc-output-image");
      img.src = item.data || "";
      img.alt = item.title || "JupyterLab chart output";
      card.appendChild(img);
      if (editing) {
        card.appendChild(button("Remove image", "anc-output-remove", function () {
          draftItems.splice(index, 1); render();
        }));
      }
    } else {
      if (editing) {
        const titleInput = el("input", "anc-output-edit-title");
        titleInput.value = item.title || "JupyterLab output";
        titleInput.setAttribute("aria-label", "Output title");
        titleInput.addEventListener("input", function () { item.title = titleInput.value; });
        const textarea = el("textarea", "anc-output-edit-text");
        textarea.value = item.text || "";
        textarea.rows = Math.min(16, Math.max(5, (textarea.value.match(/\n/g) || []).length + 2));
        textarea.setAttribute("aria-label", "Output text");
        textarea.addEventListener("input", function () { item.text = textarea.value; });
        card.append(titleInput, textarea);
      } else {
        card.appendChild(el("pre", "anc-output-text", item.text || ""));
      }
      if (editing) card.appendChild(button("Remove output", "anc-output-remove", function () {
        draftItems.splice(index, 1); render();
      }));
    }
    return card;
  }

  function render() {
    if (!contentNode || !activeQuestion) return;
    contentNode.replaceChildren();
    const items = editing ? draftItems : currentItems(activeQuestion);
    if (!items.length) {
      contentNode.appendChild(el("p", "anc-output-empty", "No output is currently published for this question."));
    }
    items.forEach(function (item, index) { contentNode.appendChild(renderItem(item, index)); });

    if (editing) {
      const add = el("div", "anc-output-add");
      add.appendChild(button("+ Add text output", "anc-output-add-text", function () {
        draftItems.push({ kind: "text", title: "Additional JupyterLab output", text: "", execution_count: null });
        render();
      }));
      const file = el("input", "anc-output-file");
      file.type = "file";
      file.accept = "image/png";
      file.setAttribute("aria-label", "Add PNG output image");
      file.addEventListener("change", function () {
        const selected = file.files && file.files[0];
        if (!selected) return;
        if (selected.type !== "image/png" || selected.size > 5 * 1024 * 1024) {
          setStatus("Choose a PNG image no larger than 5 MB.", true);
          file.value = "";
          return;
        }
        const reader = new FileReader();
        reader.onload = function () {
          draftItems.push({ kind: "image", title: selected.name, data: String(reader.result), execution_count: null });
          render();
        };
        reader.onerror = function () { setStatus("The image could not be read.", true); };
        reader.readAsDataURL(selected);
      });
      const fileLabel = el("label", "anc-output-add-image", "Add PNG image");
      fileLabel.append(file);
      add.append(fileLabel);
      const save = button("Save outputs", "anc-output-save", saveOutputs);
      const lock = button("Lock editing", "anc-output-lock", function () {
        editing = false; editPassword = ""; draftItems = currentItems(activeQuestion); render();
        setStatus("Editing locked.", false);
      });
      add.append(save, lock);
      contentNode.appendChild(add);
    }
  }

  async function saveOutputs() {
    if (!editing || !editPassword) return;
    try {
      const response = await api("resource-output/" + PAGE + "/" + activeQuestion, "PUT", {
        password: editPassword,
        revision: currentRevision,
        editor_identity: "STAT 8100 resource editor",
        items: draftItems
      });
      cloudOutputs[activeQuestion] = {
        items: response.items || [],
        revision: response.revision,
        updated_at: response.updated_at,
        editor_identity: response.editor_identity || ""
      };
      currentRevision = Number(response.revision || 0);
      draftItems = clone(response.items || []);
      render();
      setStatus("Outputs saved as shared revision " + currentRevision + ".", false);
    } catch (error) {
      setStatus(error.message || "Outputs could not be saved.", true);
    }
  }

  loadOutputs().catch(function (error) {
    root.dataset.outputsReady = "false";
    console.error("STAT 8100 output drawer:", error);
  });
})();