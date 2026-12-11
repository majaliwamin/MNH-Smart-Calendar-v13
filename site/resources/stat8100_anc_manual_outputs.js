(function () {
  "use strict";

  const PAGE = "stat8100-anc-manual";
  const runningScript = document.currentScript;
  const scope = runningScript && runningScript.getRootNode ? runningScript.getRootNode() : document;
  const root = (scope && typeof scope.getElementById === "function" ? scope.getElementById("anc-manual-root") : null) || document.getElementById("anc-manual-root");
  const assetBase = runningScript && runningScript.src ? new URL("./", runningScript.src) : new URL("./", document.baseURI);
  const API_BASE = String(window.MNH_API_BASE_URL || "").replace(/\/$/, "");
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
    const response = await fetch(new URL("stat8100_anc_manual_outputs.json", assetBase), { cache: "no-store" });
    if (!response.ok) throw new Error("The published STAT 8100 results file could not be loaded.");
    const payload = await response.json();
    if (payload.source !== "executed_jupyter_notebook" || !payload.questions) {
      throw new Error("The output file does not identify an executed Jupyter notebook.");
    }
    baseOutputs = Object.fromEntries(Object.entries(payload.questions).map(entry => [entry[0], (entry[1] || []).filter(isDisplayableOutput)]));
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
    (scope && typeof scope.appendChild === "function" ? scope : document.body).appendChild(overlay);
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
    if (!item || item.kind === "image") return Boolean(item && item.data);
    const v=String(item.text||"").trim();
    if(!v||/^Progress\s*:/i.test(v))return false;
    if(/^(?:Traceback \(most recent call last\)|(?:NameError|TypeError|ValueError|KeyError|SyntaxError):)/.test(v))return false;
    if(/^[\[{]/.test(v)&&/['"][A-Za-z_][\w ]*['"]\s*:/.test(v))return false;
    return true;
  }
  function parseTabularText(v){
    const lines=String(v||"").trim().split(/\r?\n/);
    if(lines.length<2||!lines[0].includes("\t"))return null;
    const rows=lines.map(line=>line.split("\t").map(cell=>cell.trim())), width=rows[0].length;
    if(width<2||rows.some(row=>row.length!==width))return null;
    return {headers:rows[0],rows:rows.slice(1)};
  }
  function appendRenderedTable(parent,data){
    const wrap=el("div","anc-output-table-wrap"),table=el("table","anc-output-table"),thead=document.createElement("thead"),hr=document.createElement("tr"),tbody=document.createElement("tbody");
    data.headers.forEach(v=>hr.appendChild(el("th","",v)));thead.appendChild(hr);
    data.rows.forEach(row=>{const tr=document.createElement("tr");row.forEach(v=>tr.appendChild(el("td","",v)));tbody.appendChild(tr);});
    table.append(thead,tbody);wrap.appendChild(table);parent.appendChild(wrap);
  }
  function appendTextVisual(parent,value){
    String(value||"").trim().split(/\n\s*\n/).filter(Boolean).forEach(part=>{
      const table=parseTabularText(part);if(table){appendRenderedTable(parent,table);return;}
      const lines=part.split(/\r?\n/).map(v=>v.trim()).filter(Boolean);
      const metrics=lines.map(line=>{const m=line.match(/^([^:=]{2,70})\s*[:=]\s*(.+)$/);return m?{label:m[1].trim(),value:m[2].trim()}:null;});
      if(metrics.length>=2&&metrics.every(Boolean)){
        const grid=el("div","anc-output-metrics");
        metrics.forEach(m=>{const card=el("div","anc-output-metric");card.append(el("span","anc-output-metric-label",m.label),el("strong","anc-output-metric-value",m.value));grid.appendChild(card);});
        parent.appendChild(grid);return;
      }
      lines.forEach(line=>{const p=el("p","anc-output-paragraph");p.textContent=line;parent.appendChild(p);});
    });
  }
  function renderItem(item,index){
    const card=el("article","anc-output-item"),top=el("div","anc-output-item-head");
    top.append(el("strong","",item.title||(item.kind==="image"?"JupyterLab figure":"Statistical result")),el("span","anc-output-cell",item.execution_count?"Cell "+item.execution_count:"Published result"));card.appendChild(top);
    if(item.kind==="image"){
      const img=el("img","anc-output-image");img.src=item.data||"";img.alt=item.title||"JupyterLab chart or graph";card.appendChild(img);
      if(editing)card.appendChild(button("Remove figure","anc-output-remove",()=>{draftItems.splice(index,1);render();}));
    }else if(editing){
      const title=el("input","anc-output-edit-title");title.value=item.title||"Statistical result";title.setAttribute("aria-label","Output title");title.addEventListener("input",()=>item.title=title.value);
      const area=el("textarea","anc-output-edit-text");area.value=item.text||"";area.rows=Math.min(16,Math.max(5,(area.value.match(/\n/g)||[]).length+2));area.setAttribute("aria-label","Output content");area.addEventListener("input",()=>item.text=area.value);
      card.append(title,area,button("Remove result","anc-output-remove",()=>{draftItems.splice(index,1);render();}));
    }else appendTextVisual(card,item.text||"");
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