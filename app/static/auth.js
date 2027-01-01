(function () {
  "use strict";

  function focusEl(el) {
    if (!el) return;
    try { el.focus({ preventScroll: false }); } catch (err) { el.focus(); }
  }

  function clearDraftKeys() {
    ["localStorage", "sessionStorage"].forEach(function (name) {
      var store;
      try { store = window[name]; } catch (err) { store = null; }
      if (!store) return;
      var keys = [];
      try {
        for (var i = 0; i < store.length; i += 1) keys.push(store.key(i));
      } catch (err) { return; }
      keys.forEach(function (key) {
        if (!key) return;
        if (key.indexOf("hpl-draft") === 0 || key === "hpl-pending-submit") {
          try { store.removeItem(key); } catch (err) {}
        }
      });
    });
  }

  if (document.body && document.body.getAttribute("data-clear-drafts") === "1") {
    clearDraftKeys();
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
        if (form && form.getAttribute("data-write-first") && btn.closest("#sign-in-to-send")) {
          attachNonce(btn);
        }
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
  var submitNonce = form.getAttribute("data-submit-nonce") || "";

  function newNonce() {
    var bytes = new Uint8Array(18);
    if (window.crypto && crypto.getRandomValues) crypto.getRandomValues(bytes);
    else for (var i = 0; i < bytes.length; i += 1) bytes[i] = Math.floor(Math.random() * 256);
    return Array.prototype.map.call(bytes, function (b) {
      return ("0" + b.toString(16)).slice(-2);
    }).join("");
  }

  function pending() {
    try {
      var raw = sessionStorage.getItem(pendingKey);
      if (!raw) return null;
      var data = JSON.parse(raw);
      return data && data.key === key && data.nonce ? data : null;
    } catch (err) { return null; }
  }

  function markPending() {
    try {
      sessionStorage.setItem(pendingKey, JSON.stringify({ key: key, nonce: newNonce() }));
    } catch (err) {}
  }

  function attachNonce(target) {
    var data = pending();
    if (!data) {
      markPending();
      data = pending();
    }
    if (!data || !data.nonce || !target) return;
    if (target.tagName === "A") {
      try {
        var url = new URL(target.href, window.location.origin);
        url.searchParams.set("submit_nonce", data.nonce);
        target.href = url.toString();
      } catch (err) {}
      return;
    }
    var input = target.querySelector('input[name="submit_nonce"]');
    if (!input) {
      input = document.createElement("input");
      input.type = "hidden";
      input.name = "submit_nonce";
      target.appendChild(input);
    }
    input.value = data.nonce;
  }

  function clearPending() {
    try { sessionStorage.removeItem(pendingKey); } catch (err) {}
    try { localStorage.removeItem(pendingKey); } catch (err) {}
  }

  function lockForm() {
    form.classList.add("draft-locked");
    form.setAttribute("data-panel-open", "1");
    form.querySelectorAll("input, textarea, select").forEach(function (el) {
      if (el.name === "csrf_token" || el.type === "hidden") return;
      if (el.tagName === "SELECT") el.disabled = true;
      else el.readOnly = true;
    });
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
      if (form.getAttribute("data-panel-open") === "1") {
        event.preventDefault();
        revealPanel();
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
    if (panel) {
      panel.querySelectorAll(".au-email-form").forEach(function (emailForm) {
        emailForm.addEventListener("submit", function () { attachNonce(emailForm); });
      });
    }
  }

  function clearDraft() {
    try { if (key) sessionStorage.removeItem(key); } catch (err) {}
    try { if (key) localStorage.removeItem(key); } catch (err) {}
  }

  function alreadyPosted() {
    return /(?:^|[?&])posted=1(?:&|$)/.test(window.location.search || "");
  }

  if (signedIn && alreadyPosted()) {
    clearPending();
    clearDraft();
  } else if (signedIn && submitNonce && pending() && pending().nonce === submitNonce) {
    if (window.HPLDraft) window.HPLDraft.restore();
    var title = (form.querySelector("[name=title]") || {}).value || "";
    var body = (form.querySelector("[name=body]") || {}).value || "";
    if (title.trim() && body.trim()) {
      clearPending();
      form.setAttribute("data-auto-submit", "1");
      if (typeof form.requestSubmit === "function") form.requestSubmit();
      else form.submit();
    }
  } else if (signedIn) {
    clearPending();
  }

  form.addEventListener("submit", function () {
    if (signedIn) {
      clearPending();
    }
  });
})();
