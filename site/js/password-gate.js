// Client-side password gate for the static GitHub Pages copy.
// The weekly calendar dashboard and Resources (including its reference subtabs)
// stay open. Every other view, including CRARA, asks for the short access
// password before it can be opened.
(function () {
  "use strict";
  if (!window.MNH_STATIC_MODE) return;

  const PASSWORD = "mnh";
  const OPEN_VIEWS = new Set([
    "weekly",
    "resources",
    "python-library",
    "python-setup-simulation",
    "statistical-glossary",
    "stat8100-practical",
    "hypothesis-lab",
    "chi-square-lab",
  ]);

  let pendingView = null;
  let pendingAction = null;
  let passedView = null;
  let dialog = null;

  function requiresPassword(name) {
    return !OPEN_VIEWS.has(name);
  }

  function close() {
    pendingView = null;
    pendingAction = null;
    if (!dialog) return;
    dialog.hidden = true;
    document.documentElement.classList.remove("mnh-password-open");
  }

  function ensureDialog() {
    if (dialog) return dialog;
    dialog = document.createElement("div");
    dialog.id = "mnh-password-gate";
    dialog.className = "mnh-password-overlay";
    dialog.hidden = true;
    dialog.innerHTML = `
      <div class="mnh-password-card" role="dialog" aria-modal="true" aria-labelledby="mnh-password-title" aria-describedby="mnh-password-help">
        <div class="mnh-password-lock" aria-hidden="true">&#128274;</div>
        <h2 id="mnh-password-title">Protected section</h2>
        <p id="mnh-password-help">Enter the access password to open this page. The calendar dashboard and Resources stay open without a password.</p>
        <form id="mnh-password-form">
          <label for="mnh-password-input">Access password</label>
          <input id="mnh-password-input" type="password" autocomplete="off" autocapitalize="off" spellcheck="false" required>
          <p id="mnh-password-error" class="mnh-password-error" role="alert" hidden></p>
          <div class="mnh-password-actions">
            <button type="button" class="mnh-password-continue">Continue</button>
            <button type="button" class="mnh-password-resources">Go to Resources</button>
          </div>
        </form>
      </div>`;
    document.body.appendChild(dialog);

    const form = dialog.querySelector("#mnh-password-form");
    const input = dialog.querySelector("#mnh-password-input");
    const error = dialog.querySelector("#mnh-password-error");

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (input.value.trim().toLowerCase() !== PASSWORD) {
        error.textContent = "Incorrect password. Please try again.";
        error.hidden = false;
        input.focus();
        input.select();
        return;
      }
      const target = pendingView;
      const action = pendingAction;
      error.hidden = true;
      error.textContent = "";
      passedView = target;
      close();
      if (typeof action === "function") action();
      else if (target && typeof window.showView === "function") window.showView(target);
    });

    // static-mode-ui disables native submit controls, so the Continue button is
    // a plain button that explicitly requests the form's submit handler.
    dialog.querySelector(".mnh-password-continue").addEventListener("click", () => form.requestSubmit());
    input.addEventListener("keydown", (event) => {
      if (event.key !== "Enter") return;
      event.preventDefault();
      form.requestSubmit();
    });

    dialog.querySelector(".mnh-password-resources").addEventListener("click", () => {
      close();
      if (typeof window.showView === "function") window.showView("resources");
    });

    dialog.addEventListener("keydown", (event) => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      dialog.querySelector(".mnh-password-resources").click();
    });

    return dialog;
  }

  function open(name, action) {
    pendingView = name;
    pendingAction = typeof action === "function" ? action : null;
    const node = ensureDialog();
    const input = node.querySelector("#mnh-password-input");
    const error = node.querySelector("#mnh-password-error");
    input.value = "";
    error.textContent = "";
    error.hidden = true;
    node.hidden = false;
    document.documentElement.classList.add("mnh-password-open");
    window.requestAnimationFrame(() => input.focus());
  }

  window.mnhPasswordGate = function (name, action) {
    if (!requiresPassword(name)) {
      passedView = null;
      if (pendingView) close();
      return true;
    }
    if (passedView === name) {
      if (typeof action === "function") action();
      return true;
    }
    open(name, action);
    return false;
  };
})();
