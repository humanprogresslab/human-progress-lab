/* Cite & embed: copy citation, link, or embed snippet.
   Uses the async Clipboard API and falls back to selecting the source text
   and document.execCommand('copy') when the API is missing or refused. */
(function () {
  "use strict";

  var root = document.querySelector("[data-cite]");
  if (!root) return;
  var status = root.querySelector("[data-cite-status]");
  var resetTimers = new WeakMap();

  function announce(message, isError) {
    if (!status) return;
    status.textContent = message;
    status.classList.toggle("is-error", !!isError);
  }

  function legacyCopy(source) {
    if (!source) return false;
    var details = source.closest("details");
    var wasOpen = details ? details.open : true;
    if (details) details.open = true;
    var active = document.activeElement;
    var ok = false;
    try {
      source.focus({ preventScroll: true });
      source.select();
      source.setSelectionRange(0, source.value.length);
      ok = document.execCommand("copy");
    } catch (e) {
      ok = false;
    }
    if (details && !wasOpen && ok) details.open = false;
    if (active && active.focus && ok) active.focus({ preventScroll: true });
    return ok;
  }

  function copyText(text, source) {
    if (navigator.clipboard && window.isSecureContext && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(
        function () { return true; },
        function () { return legacyCopy(source); }
      );
    }
    return Promise.resolve(legacyCopy(source));
  }

  function showCopied(button, label) {
    var textEl = button.querySelector("[data-copy-text]") || button;
    if (!button.hasAttribute("data-original-label")) {
      button.setAttribute("data-original-label", textEl.textContent);
    }
    textEl.textContent = label;
    button.classList.add("is-copied");
    clearTimeout(resetTimers.get(button));
    resetTimers.set(button, setTimeout(function () {
      textEl.textContent = button.getAttribute("data-original-label");
      button.classList.remove("is-copied");
    }, 2200));
  }

  function revealForManualCopy(source) {
    if (!source) return;
    var details = source.closest("details");
    if (details) details.open = true;
    try {
      source.focus({ preventScroll: false });
      source.select();
    } catch (e) { /* ignore */ }
  }

  root.addEventListener("click", function (event) {
    var button = event.target.closest("[data-copy-target]");
    if (!button || !root.contains(button)) return;
    var source = document.getElementById(button.getAttribute("data-copy-target"));
    if (!source) return;
    var text = source.value;
    var label = button.getAttribute("data-copy-label") || "Copied";
    copyText(text, source).then(function (ok) {
      if (ok) {
        showCopied(button, label);
        announce(label + ".");
      } else {
        revealForManualCopy(source);
        announce("Couldn't copy automatically. The text is selected; press Ctrl+C or \u2318C to copy it.", true);
      }
    });
  });
})();
