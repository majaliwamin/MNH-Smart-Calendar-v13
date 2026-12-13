(function () {
  "use strict";

  const PAGE = "stat8100-anc-manual";
  const runningScript = document.currentScript;

  function findManualRoot() {
    const candidates = [];
    if (runningScript && typeof runningScript.getRootNode === "function") {
      candidates.push(runningScript.getRootNode());
    }
    const mount = document.getElementById("anc-manual-mount");
    if (mount && mount.shadowRoot) candidates.push(mount.shadowRoot);
    candidates.push(document);
    for (const candidate of candidates) {
      if (!candidate) continue;
      if (typeof candidate.getElementById === "function") {
        const found = candidate.getElementById("anc-manual-root");
        if (found) return found;
      } else if (typeof candidate.querySelector === "function") {
        const found = candidate.querySelector("#anc-manual-root");
        if (found) return found;
      }
    }
    return null;
  }

  const root = findManualRoot();
  if (!root) return;
  const rootNode = typeof root.getRootNode === "function" ? root.getRootNode() : document;
  const outputScriptNode =
    (rootNode && typeof rootNode.querySelector === "function" &&
      rootNode.querySelector('script[src*="stat8100_anc_manual_outputs.js"]')) ||
    runningScript;
  const assetBase = outputScriptNode && outputScriptNode.src
    ? new URL("./", outputScriptNode.src)
    : new URL("./", document.baseURI);
  const DEFAULT_API_BASE = window.location.hostname === "majaliwamin.github.io" ? "https://mnh-smart-calendar-v13.onrender.com" : "";
  const API_BASE = String(window.MNH_API_BASE_URL || DEFAULT_API_BASE).replace(/\/$/, "");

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
    const response = await fetch(new URL("stat8100_anc_manual_outputs.json", assetBase), { cache: "force-cache" });
    if (!response.ok) throw new Error("The published STAT 8100 results file could not be loaded.");
    const payload = await response.json();
    if (payload.source !== "executed_jupyter_notebook" || !payload.questions) {
      throw new Error("The output file does not identify an executed Jupyter notebook.");
    }
    baseOutputs = Object.fromEntries(Object.entries(payload.questions).map(entry => [entry[0], (entry[1] || []).filter(isDisplayableOutput)]));
    // Render the published notebook outputs immediately; the optional shared
    // editing overlay must never hold the manual's first paint hostage.
    root.dataset.outputsReady = "true";
    addQuestionButtons();
    api("resource-output/" + PAGE, "GET").then(function (cloud) {
      cloudOutputs = cloud.outputs || {};
      cloudLoaded = true;
      addQuestionButtons();
    }).catch(function () {
      cloudOutputs = {};
      cloudLoaded = false;
    });
  }

  function addQuestionButtons() {
    root.querySelectorAll("main > section[id^='Q']").forEach(function (section) {
      const qid = section.id;
      if (!/^Q(?:10|[1-9])$/.test(qid) || !baseOutputs[qid] || !baseOutputs[qid].length) return;
      const heading = section.querySelector(":scope > h2");
      if (!heading || heading.querySelector(".anc-output-button")) return;
      const trigger = button("View results", "anc-output-button", function () { openPanel(qid); });
      trigger.setAttribute("aria-label", "Show STAT 8100 results for " + qid);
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
    const title = el("h2", "", "STAT 8100 results");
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
    (root && typeof root.appendChild === "function" ? root : document.body).appendChild(overlay);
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
    if (document.body) document.body.style.overflow = "hidden";
    panel.querySelector("#anc-output-title").textContent = question + " · STAT 8100 results";
    panel.querySelector(".anc-output-subtitle").textContent =
      "Visual results from the executed STAT 8100 notebook · " + (baseOutputs[question] || []).length + " published output item(s)";
    render();
    if (!cloudLoaded) setStatus("Showing published notebook output. Shared editing is unavailable.", true);
    else setStatus("Published notebook output loaded.", false);
    panel.querySelector(".anc-output-close").focus();
  }

  function closePanel() {
    if (!overlay) return;
    overlay.hidden = true;
    if (document.body) document.body.style.overflow = "";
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

  function isDisplayableOutput(item) {
    if (!item) return false;
    if (item.kind === "image") return typeof item.data === "string" && item.data.startsWith("data:image/png;base64,");
    const v = String(item.text || "").trim();
    if (!v || /^(?:Progress\s*:|MNH_VERIFIED_RESULTS_JSON:)/i.test(v)) return false;
    if (/^(?:Traceback \(most recent call last\)|(?:NameError|TypeError|ValueError|KeyError|SyntaxError):)/.test(v)) return false;
    if (/^[\[{]/.test(v) && /['"][A-Za-z_][\w ]*['"]\s*:/.test(v)) return false;
    const lines = v.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
    const codeLines = lines.filter(line => /^(?:import\s+\w|from\s+\w[\w.]*\s+import\b|def\s+\w+\s*\(|class\s+\w+|for\s+.+\s+in\s+|while\s+.+:|if\s+.+:|elif\s+.+:|else:|return\b|print\s*\(|(?:plt|sns|pd|np)\.[A-Za-z_]\w*\s*\(|\w+\s*=\s*(?:pd\.|np\.|sm\.|plt\.))/i.test(line));
    if (codeLines.length && codeLines.length >= Math.ceil(lines.length * 0.6)) return false;
    return true;
  }
  function parseTabularText(v) {
    const lines = String(v || "").trim().split(/\r?\n/);
    if (lines.length < 2 || !lines[0].includes("\t")) return null;
    const rows = lines.map(line => line.split("\t").map(cell => cell.trim()));
    const width = rows[0].length;
    if (width < 2 || rows.some(row => row.length !== width)) return null;
    return { headers: rows[0], rows: rows.slice(1) };
  }
  function formatTableCell(value, header) {
    const raw = String(value == null ? "" : value).trim();
    if (/^(true|false)$/i.test(raw)) return /^true$/i.test(raw) ? "Yes" : "No";
    if (!raw || !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(raw)) return raw;
    const number = Number(raw), key = String(header || "").toLowerCase();
    if (/(?:p[_ -]?(?:value|adj)|^p$)/i.test(key) && number < 0.001 && number >= 0) return "<0.001";
    if (/(?:proportion|prevalence|probability|survival|^p\s*\()/i.test(key) && Math.abs(number) <= 1) return (number * 100).toFixed(1) + "%";
    return new Intl.NumberFormat("en-US", { maximumFractionDigits: 3 }).format(number);
  }
  function appendRenderedTable(parent, data) {
    const wrap = el("div", "anc-output-table-wrap");
    const table = el("table", "anc-output-table");
    table.setAttribute("aria-label", "Read-only statistical results table");
    table.contentEditable = "false";
    const thead = document.createElement("thead"), hr = document.createElement("tr"), tbody = document.createElement("tbody");
    data.headers.forEach(value => {
      const th = el("th", "", value);
      th.setAttribute("scope", "col");
      hr.appendChild(th);
    });
    thead.appendChild(hr);
    data.rows.forEach(row => {
      const tr = document.createElement("tr");
      row.forEach((value, index) => tr.appendChild(el("td", "", formatTableCell(value, data.headers[index]))));
      tbody.appendChild(tr);
    });
    table.append(thead, tbody);
    wrap.appendChild(table);
    parent.appendChild(wrap);
  }
  function appendTextVisual(parent, value) {
    const lines = String(value || "").split(/\r?\n/);
    let textBuffer = [];
    function flushText() {
      const clean = textBuffer.map(line => line.trim()).filter(Boolean);
      textBuffer = [];
      if (!clean.length) return;
      const metrics = clean.map(line => {
        const match = line.match(/^([^:=]{2,90})\s*[:=]\s*(.+)$/);
        return match ? { label: match[1].trim(), value: match[2].trim() } : null;
      });
      if (metrics.every(Boolean) && metrics.length >= 1) {
        const grid = el("div", "anc-output-metrics");
        metrics.forEach(metric => {
          const card = el("div", "anc-output-metric");
          card.append(el("span", "anc-output-metric-label", metric.label), el("strong", "anc-output-metric-value", metric.value));
          grid.appendChild(card);
        });
        parent.appendChild(grid);
      } else {
        clean.forEach(line => parent.appendChild(el("p", "anc-output-paragraph", line)));
      }
    }
    for (let i = 0; i < lines.length;) {
      if (lines[i].includes("\t")) {
        flushText();
        const tableLines = [];
        const width = lines[i].split("\t").length;
        while (i < lines.length && lines[i].includes("\t") && lines[i].split("\t").length === width) {
          tableLines.push(lines[i]);
          i++;
        }
        const table = parseTabularText(tableLines.join("\n"));
        if (table) appendRenderedTable(parent, table);
        else tableLines.forEach(line => textBuffer.push(line));
      } else {
        textBuffer.push(lines[i]);
        i++;
      }
    }
    flushText();
  }
  function appendQuestionSpecificVisual(question, parent, items) {
    if (question !== "Q1") return;
    const source = items.find(item => item.kind === "text" && /preterm\s+low birthweight\s+normal birthweight\s+all/i.test(String(item.text || "").split(/\r?\n/)[0]));
    if (!source) return;
    const table = parseTabularText(source.text);
    if (!table) return;
    const lowIndex = table.headers.findIndex(header => /low birthweight/i.test(header));
    const totalIndex = table.headers.findIndex(header => /^all$/i.test(header));
    if (lowIndex < 0 || totalIndex < 0) return;
    const chart = el("section", "anc-output-chart");
    chart.appendChild(el("h3", "", "Low birth weight by gestational group"));
    table.rows.filter(row => /^(preterm|term)$/i.test(row[0])).forEach(row => {
      const count = Number(row[lowIndex]), denominator = Number(row[totalIndex]);
      if (!Number.isFinite(count) || !Number.isFinite(denominator) || denominator <= 0) return;
      const percentage = count / denominator * 100;
      const line = el("div", "anc-output-chart-row");
      const label = el("span", "anc-output-chart-label", row[0]);
      const track = el("div", "anc-output-chart-track");
      const fill = el("div", "anc-output-chart-fill");
      fill.style.width = Math.min(100, percentage) + "%";
      track.appendChild(fill);
      const value = el("strong", "anc-output-chart-value", percentage.toFixed(1) + "% (" + count + "/" + denominator + ")");
      line.append(label, track, value);
      chart.appendChild(line);
    });
    chart.appendChild(el("p", "anc-output-chart-note", "Observed proportion of low birth weight within each gestational group."));
    parent.appendChild(chart);
  }
  function visualOutputTitle(item) {
    if (item.kind === "image") {
      return String(item.title || "Statistical figure").replace(/^Figure:\s*/i, "").replace(/_/g, " ");
    }
    if (item.title && item.title !== "JupyterLab output") return item.title;
    const first = String(item.text || "").split(/\r?\n/)[0].toLowerCase();
    if (first.includes("event") && first.includes("sample_proportion")) return "Marginal event probabilities";
    if (first.includes("stratum") && first.includes("low_bw_count")) return "Conditional probability summary";
    if (first.includes("low birthweight") && first.includes("normal birthweight")) return "Birth outcome contingency table";
    if (first.includes("n_non_missing") && first.includes("n_missing")) return "Descriptive statistics and missing data";
    if (first.includes("facility_type") && first.includes("ci_low")) return "Facility-specific means and confidence intervals";
    if (first.includes("iptp3") && first.includes("mean")) return "Birthweight by IPTp3 status";
    if (first.includes("measure") && first.includes("sbp")) return "Paired blood pressure summary";
    if (first.includes("group1") && first.includes("group2")) return "Pairwise group comparisons";
    if (first.includes("education") && first.includes("expected")) return "Education and anaemia results";
    if (first.includes("term") && first.includes("coefficient")) return "Regression model estimates";
    if (first.includes("row_index") && first.includes("cooks_d")) return "Influential observations";
    if (first.includes("df_resid") && first.includes("ssr")) return "Nested regression model comparison";
    if (first.includes("mean_se") && first.includes("mean_ci")) return "Model-predicted values";
    if (first.includes("hazard_ratio") || first.includes("hr_ci")) return "Cox regression estimates";
    return "Statistical results";
  }
  function renderItem(item, index) {
    const card = el("article", "anc-output-item"), top = el("div", "anc-output-item-head");
    top.append(el("strong", "", visualOutputTitle(item)), el("span", "anc-output-cell", item.execution_count ? "Executed result" : "Published result"));
    card.appendChild(top);
    if (item.kind === "image") {
      const img = el("img", "anc-output-image");
      img.src = item.data || "";
      img.alt = visualOutputTitle(item);
      card.appendChild(img);
      if (editing) card.appendChild(button("Remove figure", "anc-output-remove", () => { draftItems.splice(index, 1); render(); }));
    } else if (editing) {
      const title = el("input", "anc-output-edit-title");
      title.value = item.title || "Statistical result";
      title.setAttribute("aria-label", "Output title");
      title.addEventListener("input", () => item.title = title.value);
      const area = el("textarea", "anc-output-edit-text");
      area.value = item.text || "";
      area.rows = Math.min(16, Math.max(5, (area.value.match(/\n/g) || []).length + 2));
      area.setAttribute("aria-label", "Output data (not executable code)");
      area.addEventListener("input", () => item.text = area.value);
      card.append(title, area, button("Remove result", "anc-output-remove", () => { draftItems.splice(index, 1); render(); }));
    } else appendTextVisual(card, item.text || "");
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
    appendQuestionSpecificVisual(activeQuestion, contentNode, items);

    if (editing) {
      const add = el("div", "anc-output-add");
      add.appendChild(button("+ Add text output", "anc-output-add-text", function () {
        draftItems.push({ kind: "text", title: "Additional STAT 8100 results", text: "", execution_count: null });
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