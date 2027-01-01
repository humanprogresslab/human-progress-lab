(function () {
  "use strict";

  var button = document.querySelector("[data-gapmap-more]");
  if (!button) return;
  var rows = document.querySelectorAll("[data-gapmap-more-row]");
  if (!rows.length) return;

  button.addEventListener("click", function () {
    var open = button.getAttribute("aria-expanded") === "true";
    button.setAttribute("aria-expanded", open ? "false" : "true");
    for (var i = 0; i < rows.length; i += 1) {
      rows[i].hidden = open;
    }
  });
})();
