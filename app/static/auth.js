(function () {
  "use strict";

  function focusEl(el) {
    if (!el) return;
    try { el.focus({ preventScroll: false }); } catch (err) { el.focus(); }
  }

  document.querySelectorAll(".au-msg[tabindex='-1'], .si h3[tabindex='-1']").forEach(function (el) {
    if (el.closest(".si") && el.closest(".si").hidden) return;
    if (el.classList.contains("au-msg") || (el.id === "si-title" && !el.closest("[hidden]"))) {
      focusEl(el);
    }
  });

  document.querySelectorAll("[data-provider-list]").forEach(function (list) {
    list.querySelectorAll("[data-provider]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var provider = btn.getAttribute("data-provider");
        var label = provider === "x" ? "Connecting to X…" : "Connecting to Google…";
        list.classList.add("is-busy");
        btn.classList.add("is-loading");
        btn.setAttribute("aria-busy", "true");
        var text = btn.querySelector(".pv-label");
        if (text) text.textContent = label;
        list.querySelectorAll("[data-provider]").forEach(function (other) {
          if (other !== btn) other.setAttribute("aria-disabled", "true");
        });
      });
    });
  });

  var form = document.querySelector("[data-draft-form][data-write-first]");
  if (!form) return;
  var panel = document.getElementById("sign-in-to-send");
  var signedIn = form.getAttribute("data-signed-in") === "1";
  var key = form.getAttribute("data-draft-key") || "";
  var pendingKey = "hpl-pending-submit";

  function pending() {
    try { return localStorage.getItem(pendingKey) === key; } catch (err) { return false; }
  }

  function markPending() {
    try { localStorage.setItem(pendingKey, key); } catch (err) {}
  }

  function clearPending() {
    try {
      if (localStorage.getItem(pendingKey) === key) localStorage.removeItem(pendingKey);
    } catch (err) {}
  }

  function lockForm() {
    form.classList.add("draft-locked");
    form.querySelectorAll("input, textarea, select").forEach(function (el) {
      if (el.name === "csrf_token" || el.type === "hidden") return;
      if (el.tagName === "SELECT") el.disabled = true;
      else el.readOnly = true;
    });
    var submit = form.querySelector("button[type=submit]");
    if (submit) submit.setAttribute("aria-disabled", "true");
    var note = form.querySelector(".submit-note");
    if (note) note.hidden = true;
  }

  function revealPanel() {
    if (!panel) return;
    panel.hidden = false;
    lockForm();
    var heading = document.getElementById("si-title");
    if (heading) {
      heading.scrollIntoView({ block: "center" });
      focusEl(heading);
    }
  }

  if (!signedIn) {
    form.addEventListener("submit", function (event) {
      if (form.querySelector("[aria-disabled='true']")) {
        event.preventDefault();
        return;
      }
      var title = (form.querySelector("[name=title]") || {}).value || "";
      var body = (form.querySelector("[name=body]") || {}).value || "";
      if (!title.trim() || !body.trim()) return;
      event.preventDefault();
      if (window.HPLDraft) window.HPLDraft.save();
      markPending();
      revealPanel();
    });
    if (panel && !panel.hidden) lockForm();
  }

  function clearDraft() {
    try { if (key) localStorage.removeItem(key); } catch (err) {}
    try { if (key) sessionStorage.removeItem(key); } catch (err) {}
  }

  function alreadyPosted() {
    return /(?:^|[?&])posted=1(?:&|$)/.test(window.location.search || "");
  }

  if (signedIn && alreadyPosted()) {
    clearPending();
    clearDraft();
  } else if (signedIn && pending()) {
    if (window.HPLDraft) window.HPLDraft.restore();
    var title = (form.querySelector("[name=title]") || {}).value || "";
    var body = (form.querySelector("[name=body]") || {}).value || "";
    if (title.trim() && body.trim()) {
      // Clear before submit: form.submit() does not fire the submit event,
      // so leaving the pending flag set would post the same draft in a loop.
      clearPending();
      form.setAttribute("data-auto-submit", "1");
      if (typeof form.requestSubmit === "function") form.requestSubmit();
      else form.submit();
    }
  }

  form.addEventListener("submit", function () {
    if (signedIn) {
      clearPending();
    }
  });
})();
