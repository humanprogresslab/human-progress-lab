/* Review queue: Reject reveals the required reason. Without this file, the
   reason field stays visible under the Reject button. */
(function () {
  "use strict";

  document.querySelectorAll("[data-review-form]").forEach(function (form) {
    var panel = form.querySelector("[data-reject-panel]");
    var openBtn = form.querySelector("[data-reject-open]");
    var cancelBtn = form.querySelector("[data-reject-cancel]");
    if (!panel || !openBtn || !cancelBtn) return;
    if (!panel.hasAttribute("data-open")) panel.hidden = true;
    cancelBtn.hidden = false;
    openBtn.addEventListener("click", function (event) {
      event.preventDefault();
      panel.hidden = false;
      openBtn.setAttribute("aria-expanded", "true");
      var field = panel.querySelector("textarea");
      if (field) field.focus();
    });
    cancelBtn.addEventListener("click", function () {
      var field = panel.querySelector("textarea");
      if (field) {
        field.value = "";
        field.removeAttribute("aria-invalid");
        var help = panel.querySelector(".rq-help");
        if (help && help.id) field.setAttribute("aria-describedby", help.id);
        else field.removeAttribute("aria-describedby");
      }
      var error = panel.querySelector(".rq-error");
      if (error) error.remove();
      panel.hidden = true;
      panel.removeAttribute("data-open");
      openBtn.setAttribute("aria-expanded", "false");
      openBtn.focus();
    });
  });

  var page = document.querySelector(".review-page");
  var errorId = page && page.getAttribute("data-reason-error");
  if (errorId) {
    var errorField = document.getElementById(errorId);
    if (errorField) errorField.focus();
  }
})();
