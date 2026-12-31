/* Re-land in-page anchors after layout settles. Smooth scrolling can stop
   short when images or fonts change the page height after the first jump. */
(function () {
  "use strict";

  function land() {
    var raw = (location.hash || "").replace(/^#/, "");
    if (!raw) return;
    var id = raw;
    try {
      id = decodeURIComponent(raw);
    } catch (err) {
      id = raw;
    }
    var el = document.getElementById(id);
    if (!el) return;
    el.scrollIntoView({ behavior: "auto", block: "start" });
  }

  function landSoon() {
    land();
    window.setTimeout(land, 50);
    window.setTimeout(land, 300);
  }

  if (document.readyState === "complete") {
    landSoon();
  } else {
    window.addEventListener("load", landSoon);
  }
  window.addEventListener("hashchange", landSoon);
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(landSoon);
  }
})();
