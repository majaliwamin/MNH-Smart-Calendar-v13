/* BRM (Biostatistics Reader Mode) — default spoken reader for STAT 8100.
   Keeps visible notation unchanged and verbalises statistical symbols only in speech. */
(() => {
  "use strict";
  if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) return;

  const verbalize = (input) => {
    let text = String(input || "").replace(/\\\\bar\\s*\\{\\s*x\\s*\\}/g, "x bar")
      .replace(/\\\\overline\\s*\\{\\s*x\\s*\\}/g, "x bar")
      .replace(/x[\\u0304\\u0305\\u00af]/g, "x bar")
      .replace(/\\bx\\s*(?:[-‐‑‒–—]\\s*|\\s+)bar\\b/gi, "x bar")
      .replace(/\\bx\\s*_\\s*bar\\b/gi, "x bar")
      .replace(/\\\\sigma\\b|(?<![A-Za-z])σ(?![A-Za-z])/g, "sigma")
      .replace(/\\\\mu\\b|(?<![A-Za-z])μ(?![A-Za-z])/g, "mu")
      .replace(/\\\\alpha\\b|(?<![A-Za-z])α(?![A-Za-z])/g, "alpha")
      .replace(/\\\\beta\\b|(?<![A-Za-z])β(?![A-Za-z])/g, "beta")
      .replace(/\\\\theta\\b|(?<![A-Za-z])[θϑ](?![A-Za-z])/g, "theta")
      .replace(/\\\\lambda\\b|(?<![A-Za-z])λ(?![A-Za-z])/g, "lambda")
      .replace(/\\\\pi\\b|(?<![A-Za-z])π(?![A-Za-z])/g, "pi")
      .replace(/\\\\chi\\b|(?<![A-Za-z])χ(?![A-Za-z])/g, "chi")
      .replace(/\\\\rho\\b|(?<![A-Za-z])ρ(?![A-Za-z])/g, "rho")
      .replace(/\\\\phi\\b|(?<![A-Za-z])[φϕ](?![A-Za-z])/g, "phi")
      .replace(/\\\\omega\\b|(?<![A-Za-z])ω(?![A-Za-z])/g, "omega")
      .replace(/\\\\leq?\\b|≤/g, " less than or equal to ")
      .replace(/\\\\geq?\\b|≥/g, " greater than or equal to ")
      .replace(/\\\\neq?\\b|≠/g, " not equal to ")
      .replace(/\\\\approx\\b|≈/g, " approximately ")
      .replace(/\\\\times\\b|×/g, " multiplied by ")
      .replace(/\\\\cdot\\b|·/g, " times ")
      .replace(/\\\\pm\\b|±/g, " plus or minus ")
      .replace(/\\\\sqrt\\s*\\{([^{}]+)\\}/g, " square root of $1 ")
      .replace(/\\\\frac\\s*\\{([^{}]+)\\}\\s*\\{([^{}]+)\\}/g, "$1 divided by $2")
      .replace(/\\s*\\^\\s*2\\b/g, " squared")
      .replace(/\\s*\\^\\s*3\\b/g, " cubed")
      .replace(/\\s*[_]\\s*/g, " subscript ")
      .replace(/[{}]/g, " ")
      .replace(/\\s+/g, " ").trim();
    return text;
  };

  const main = document.querySelector("main");
  const headerActions = document.querySelector(".header-actions");
  if (!main || !headerActions) return;

  const controls = document.createElement("div");
  controls.className = "brm-reader-controls";
  controls.setAttribute("role", "group");
  controls.setAttribute("aria-label", "BRM document reader");
  controls.innerHTML = '<button type="button" class="brm-reader-button" id="brm-read-all">▶ Read practical (BRM)</button><button type="button" class="brm-reader-button brm-reader-stop" id="brm-stop">■ Stop</button><span id="brm-reader-status" role="status" aria-live="polite">Default reader: BRM statistical symbol reader</span>';
  headerActions.insertAdjacentElement("afterend", controls);

  const style = document.createElement("style");
  style.textContent = '.brm-reader-controls{display:flex;gap:9px;align-items:center;flex-wrap:wrap;margin-top:12px}.brm-reader-button{border:1px solid #ffffff88;border-radius:8px;padding:9px 13px;background:#fff;color:#082f6b;font-weight:700;cursor:pointer}.brm-reader-stop{background:#e8eef6;color:#24364b}.brm-reader-button:focus-visible{outline:3px solid #f2c14e;outline-offset:3px}#brm-reader-status{font-size:.82rem;color:#e7f0fb}';
  document.head.appendChild(style);

  const status = document.getElementById("brm-reader-status");
  const readButton = document.getElementById("brm-read-all");
  const stopButton = document.getElementById("brm-stop");
  let chunks = [];
  let index = 0;
  let active = false;

  function collectReadableText() {
    const copy = main.cloneNode(true);
    copy.querySelectorAll("pre,code,script,style,button,input,select,textarea,.code-wrap,.verified-output,.card-actions,.search-row,.progress-line,nav,[aria-hidden='true']").forEach(node => node.remove());
    const raw = copy.innerText || copy.textContent || "";
    return raw.split(/\\n+/).map(line => line.trim()).filter(Boolean).map(verbalize).filter(Boolean);
  }

  function speakNext() {
    if (!active || index >= chunks.length) {
      active = false;
      status.textContent = index >= chunks.length ? "Reading complete." : "Reader stopped.";
      return;
    }
    const utterance = new SpeechSynthesisUtterance(chunks[index++]);
    utterance.rate = 0.94;
    utterance.pitch = 1;
    utterance.onend = speakNext;
    utterance.onerror = () => { active = false; status.textContent = "Speech playback was interrupted by the browser."; };
    window.speechSynthesis.speak(utterance);
  }

  readButton.addEventListener("click", () => {
    window.speechSynthesis.cancel();
    chunks = collectReadableText();
    index = 0;
    active = chunks.length > 0;
    if (!active) { status.textContent = "No readable document text was found."; return; }
    status.textContent = "BRM is reading the practical. Code blocks are skipped.";
    speakNext();
  });
  stopButton.addEventListener("click", () => {
    active = false;
    window.speechSynthesis.cancel();
    status.textContent = "Reading stopped.";
  });
  window.addEventListener("beforeunload", () => window.speechSynthesis.cancel());
})();
