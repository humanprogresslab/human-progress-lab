(function () {
  "use strict";

  var button = document.querySelector("[data-gapmap-more]");
  if (!button) return;
  var panel = document.getElementById(button.getAttribute("aria-controls"));
  if (!panel) return;

  button.addEventListener("click", function () {
    var open = button.getAttribute("aria-expanded") === "true";
    button.setAttribute("aria-expanded", open ? "false" : "true");
    panel.hidden = open;
  });
})();
