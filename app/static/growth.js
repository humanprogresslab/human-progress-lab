/* Problem-page growth actions: no-signup "This matters to me" toggle.
   Progressive enhancement only — the form still works without JavaScript. */
(function () {
  "use strict";

  var form = document.querySelector("[data-matters-form]");
  if (!form) return;

  var button = form.querySelector("[data-matters-btn]");
  var label = form.querySelector("[data-matters-label]");
  var prompts = document.querySelectorAll("[data-share-prompt]");

  function setShareVisible(visible) {
    prompts.forEach(function (card) {
      if (visible) {
        card.removeAttribute("hidden");
      } else {
        card.setAttribute("hidden", "");
      }
    });
  }

  function applyState(payload) {
    if (!button || !payload) return;
    var marked = !!payload.marked;
    button.setAttribute("aria-pressed", marked ? "true" : "false");
    button.classList.toggle("is-marked", marked);
    if (label && payload.label) {
      label.textContent = payload.label;
    }
    setShareVisible(!!payload.show_share_prompt);
  }

  form.addEventListener("submit", function (event) {
    if (!window.fetch) return;
    event.preventDefault();
    var tokenInput = form.querySelector('input[name="csrf_token"]');
    var token = tokenInput ? tokenInput.value : "";
    var body = new URLSearchParams();
    if (token) body.set("csrf_token", token);
    if (button) button.disabled = true;
    fetch(form.action, {
      method: "POST",
      headers: {
        Accept: "application/json",
        "X-Requested-With": "fetch",
        "X-CSRF-Token": token,
      },
      body: body,
      credentials: "same-origin",
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("matters request failed");
        }
        return response.json();
      })
      .then(applyState)
      .catch(function () {
        form.submit();
      })
      .then(function () {
        if (button) button.disabled = false;
      });
  });
})();
