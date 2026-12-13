/* Password-gated spoken reader. British English male is the default voice. */
(() => {
  "use strict";
  if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) return;

  const verbalize = (input) => String(input || "")
    .replace(/\\(?:bar|overline)\s*\{\s*x\s*\}/g, "x bar")
    .replace(/x[\u0304\u0305\u00af]/g, "x bar")
    .replace(/\bx\s*(?:[-‐‑‒–—]\s*|\s+)bar\b/gi, "x bar")
    .replace(/\bx\s*_\s*bar\b/gi, "x bar")
    .replace(/\\sigma\b|(?<![A-Za-z])σ(?![A-Za-z])/g, "sigma")
    .replace(/\\mu\b|(?<![A-Za-z])μ(?![A-Za-z])/g, "mu")
    .replace(/\\alpha\b|(?<![A-Za-z])α(?![A-Za-z])/g, "alpha")
    .replace(/\\beta\b|(?<![A-Za-z])β(?![A-Za-z])/g, "beta")
    .replace(/\\gamma\b|(?<![A-Za-z])γ(?![A-Za-z])/g, "gamma")
    .replace(/\\theta\b|(?<![A-Za-z])[θϑ](?![A-Za-z])/g, "theta")
    .replace(/\\lambda\b|(?<![A-Za-z])λ(?![A-Za-z])/g, "lambda")
    .replace(/\\pi\b|(?<![A-Za-z])π(?![A-Za-z])/g, "pi")
    .replace(/\\chi\b|(?<![A-Za-z])χ(?![A-Za-z])/g, "chi")
    .replace(/\\rho\b|(?<![A-Za-z])ρ(?![A-Za-z])/g, "rho")
    .replace(/\\phi\b|(?<![A-Za-z])[φϕ](?![A-Za-z])/g, "phi")
    .replace(/\\omega\b|(?<![A-Za-z])ω(?![A-Za-z])/g, "omega")
    .replace(/\\leq?\b|≤/g, " less than or equal to ")
    .replace(/\\geq?\b|≥/g, " greater than or equal to ")
    .replace(/\\neq?\b|≠/g, " not equal to ")
    .replace(/\\approx\b|≈/g, " approximately ")
    .replace(/\\times\b|×/g, " multiplied by ")
    .replace(/\\cdot\b|·/g, " times ")
    .replace(/\\pm\b|±/g, " plus or minus ")
    .replace(/\\sqrt\s*\{([^{}]+)\}/g, " square root of $1 ")
    .replace(/\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}/g, "$1 divided by $2")
    .replace(/\s*\^\s*2\b/g, " squared")
    .replace(/\s*\^\s*3\b/g, " cubed")
    .replace(/\s*_\s*/g, " subscript ")
    .replace(/[{}]/g, " ")
    .replace(/\s+/g, " ").trim();

  const main = document.querySelector("main");
  const headerActions = document.querySelector(".header-actions");
  if (!main || !headerActions) return;

  const wrapper = document.createElement("div");
  wrapper.className = "brm-reader-controls";
  wrapper.innerHTML = '<button type="button" class="brm-reader-button" id="brm-unlock">Unlock BRM reader</button><span id="brm-reader-status" role="status" aria-live="polite">BRM reader is password protected.</span><span id="brm-playback" hidden><label class="brm-voice-label" for="brm-voice">Reader voice</label><select id="brm-voice" class="brm-voice-select"><option value="en-GB">British English — male (default)</option><option value="en-US-female">American English — female</option></select><button type="button" class="brm-reader-button" id="brm-read-all">▶ Read practical</button> <button type="button" class="brm-reader-button brm-reader-stop" id="brm-stop">■ Stop</button></span>';
  headerActions.insertAdjacentElement("afterend", wrapper);

  const style = document.createElement("style");
  style.textContent = '.brm-reader-controls{display:flex;gap:9px;align-items:center;flex-wrap:wrap;margin-top:12px}.brm-reader-button{border:1px solid #ffffff88;border-radius:8px;padding:9px 13px;background:#fff;color:#082f6b;font-weight:700;cursor:pointer}.brm-reader-stop{background:#e8eef6;color:#24364b}.brm-reader-button:focus-visible,.brm-voice-select:focus-visible{outline:3px solid #f2c14e;outline-offset:3px}.brm-voice-label{font-size:.85rem;color:#e7f0fb;font-weight:700}.brm-voice-select{padding:9px 11px;border-radius:8px;border:1px solid #ffffff88;background:#fff;color:#082f6b;font-weight:600;max-width:100%}#brm-reader-status{font-size:.82rem;color:#e7f0fb}.brm-password-overlay{position:fixed;inset:0;z-index:20000;background:#071426cc;display:grid;place-items:center;padding:18px}.brm-password-card{width:min(420px,100%);background:#fff;color:#14243a;border-radius:14px;padding:22px;box-shadow:0 18px 60px #0006}.brm-password-card h2{margin:0 0 8px;font-size:1.2rem}.brm-password-card p{margin:0 0 14px}.brm-password-card input{display:block;width:100%;padding:11px;border:1px solid #9aaabd;border-radius:8px;margin:7px 0 15px}.brm-password-actions{display:flex;gap:9px;justify-content:flex-end}.brm-password-actions button{padding:9px 13px;border:0;border-radius:8px;cursor:pointer;font-weight:700}.brm-password-actions button[type=submit]{background:#082f6b;color:#fff}';
  document.head.appendChild(style);

  const status = document.getElementById("brm-reader-status");
  const playback = document.getElementById("brm-playback");
  const unlockButton = document.getElementById("brm-unlock");
  let chunks = [], index = 0, active = false, unlocked = false;
  let availableVoices = [];
  const voiceSelect = document.getElementById("brm-voice");

  function isBritishMale(voice) {
    if (!/^en[-_]GB$/i.test(voice.lang || "")) return false;
    const name = (voice.name || "").toLowerCase();
    return /\b(daniel|arthur|george|oliver|ryan|thomas|brian|andrew|guy|eric|roger|david|james|alex|fred|lee|tom|william|charles|harry|alfie|rory|michael|stephen|sean|patrick|google uk english male|microsoft.*male)\b/.test(name)
      || /british.*male|english.*uk.*male/.test(name);
  }

  function isAmericanFemale(voice) {
    if (!/^en[-_]US$/i.test(voice.lang || "")) return false;
    const name = (voice.name || "").toLowerCase();
    return /female|samantha|ava|jenny|aria|zira|michelle|karen|susan|lisa|allison|victoria|joanna|kendra|kimberly|salli|ivy|june|nicky|zoe|tessa|monica|natasha/.test(name);
  }

  function selectVoiceForMode(mode) {
    const english = availableVoices.filter(voice => /^en[-_]/i.test(voice.lang || ""));
    if (mode === "en-GB") {
      return english.find(isBritishMale) || null;
    }
    return english.find(isAmericanFemale) || null;
  }

  function refreshVoiceAvailability() {
    availableVoices = window.speechSynthesis.getVoices();
    if (!availableVoices.length) return;
    const current = voiceSelect.value;
    const selected = selectVoiceForMode(current);
    if (!selected) {
      status.textContent = current === "en-GB"
        ? "No identifiable British English male voice is installed on this device. Enable or install one in your device text-to-speech settings."
        : "No identifiable American female voice is installed in this browser/device.";
    }
  }

  voiceSelect.addEventListener("change", () => {
    window.speechSynthesis.cancel();
    active = false;
    refreshVoiceAvailability();
    const voice = selectVoiceForMode(voiceSelect.value);
    if (voice) status.textContent = "Selected voice: " + voice.name + " (" + voice.lang + ").";
  });
  window.speechSynthesis.addEventListener("voiceschanged", refreshVoiceAvailability);
  refreshVoiceAvailability();

  function apiBase() {
    const meta = document.querySelector('meta[name="mnh-api-base-url"]');
    const configured = window.MNH_API_BASE_URL || (meta && meta.content) || "";
    return String(configured || window.location.origin).replace(/\/+$/, "");
  }

  function askPassword() {
    return new Promise(resolve => {
      const overlay = document.createElement("div");
      overlay.className = "brm-password-overlay";
      const card = document.createElement("div");
      card.className = "brm-password-card";
      card.setAttribute("role", "dialog");
      card.setAttribute("aria-modal", "true");
      card.innerHTML = '<h2>Unlock BRM reader</h2><p>Enter the same password used to enable code editing.</p><form><label for="brm-password-input">Editing password</label><input id="brm-password-input" type="password" autocomplete="off" required><div class="brm-password-actions"><button type="button" id="brm-cancel">Cancel</button><button type="submit">Unlock reader</button></div></form>';
      overlay.appendChild(card);
      document.body.appendChild(overlay);
      const form = card.querySelector("form");
      const input = card.querySelector("input");
      let settled = false;
      const finish = value => {
        if (settled) return;
        settled = true;
        overlay.remove();
        resolve(value);
      };
      form.addEventListener("submit", event => { event.preventDefault(); finish(input.value); });
      card.querySelector("#brm-cancel").addEventListener("click", () => finish(null));
      overlay.addEventListener("click", event => { if (event.target === overlay) finish(null); });
      overlay.addEventListener("keydown", event => { if (event.key === "Escape") finish(null); });
      input.focus();
    });
  }

  async function authorize() {
    const password = await askPassword();
    if (password === null) return false;
    const response = await fetch(apiBase() + "/api/resource-code/authorize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "omit",
      cache: "no-store",
      body: JSON.stringify({ password })
    });
    let data = {};
    try { data = await response.json(); } catch (_) {}
    if (!response.ok) throw new Error(data.error || data.detail || "Password was not accepted.");
    return true;
  }

  unlockButton.addEventListener("click", async () => {
    if (unlocked) return;
    unlockButton.disabled = true;
    status.textContent = "Checking password…";
    try {
      if (await authorize()) {
        unlocked = true;
        playback.hidden = false;
        unlockButton.hidden = true;
        status.textContent = "BRM reader unlocked for this page session.";
      } else {
        status.textContent = "Unlock cancelled.";
        unlockButton.disabled = false;
      }
    } catch (error) {
      status.textContent = error.message || "Could not verify the password. Try again.";
      unlockButton.disabled = false;
    }
  });

  function collectReadableText() {
    const copy = main.cloneNode(true);
    copy.querySelectorAll("pre,code,script,style,button,input,select,textarea,.code-wrap,.verified-output,.card-actions,.search-row,.progress-line,nav,[aria-hidden='true']").forEach(node => node.remove());
    return (copy.innerText || copy.textContent || "").split(/\n+/).map(line => line.trim()).filter(Boolean).map(verbalize).filter(Boolean);
  }

  function speakNext() {
    if (!active || index >= chunks.length) {
      active = false;
      status.textContent = index >= chunks.length ? "Reading complete." : "Reader stopped.";
      return;
    }
    const chosenVoice = selectVoiceForMode(voiceSelect.value);
    if (!chosenVoice) {
      active = false;
      status.textContent = voiceSelect.value === "en-GB"
        ? "Cannot read: enable or install a British English male voice in your device text-to-speech settings."
        : "Cannot read: enable or install an American English female voice in your device text-to-speech settings.";
      return;
    }
    const utterance = new SpeechSynthesisUtterance(chunks[index++]);
    utterance.voice = chosenVoice;
    utterance.lang = chosenVoice.lang;
    utterance.rate = 0.94;
    utterance.pitch = 1;
    utterance.onend = speakNext;
    utterance.onerror = () => { active = false; status.textContent = "Speech playback was interrupted by the browser."; };
    window.speechSynthesis.speak(utterance);
  }

  document.getElementById("brm-read-all").addEventListener("click", () => {
    if (!unlocked) return;
    window.speechSynthesis.cancel();
    chunks = collectReadableText();
    index = 0;
    active = chunks.length > 0;
    if (!active) { status.textContent = "No readable document text was found."; return; }
    const selectedVoice = selectVoiceForMode(voiceSelect.value);
    if (!selectedVoice) {
      active = false;
      status.textContent = voiceSelect.value === "en-GB"
        ? "Cannot read: install or enable an English (United Kingdom) voice in your device settings."
        : "Cannot read: install or enable an English (United States) female voice in your device settings.";
      return;
    }
    status.textContent = "Reading with " + selectedVoice.name + " (" + selectedVoice.lang + "). Code blocks are skipped.";
    speakNext();
  });
  document.getElementById("brm-stop").addEventListener("click", () => {
    active = false;
    window.speechSynthesis.cancel();
    status.textContent = "Reading stopped.";
  });
  window.addEventListener("beforeunload", () => window.speechSynthesis.cancel());
})();