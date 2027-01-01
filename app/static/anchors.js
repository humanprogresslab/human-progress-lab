/* Re-land in-page anchors after layout settles. Smooth scrolling can stop
   short when images or fonts change the page height after the first jump. */
(function () {
  "use strict";

  var userMoved = false;

  function markUser() {
    userMoved = true;
  }

  function land() {
    if (userMoved) return;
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
    if (/^post-\d+$/.test(id)) return;
    el.scrollIntoView({ behavior: "auto", block: "start" });
  }

  function landSoon() {
    land();
    window.setTimeout(land, 50);
    window.setTimeout(land, 300);
    window.setTimeout(land, 800);
    window.setTimeout(land, 1600);
  }

  function watchImages() {
    var images = document.querySelectorAll("img");
    for (var i = 0; i < images.length; i++) {
      if (!images[i].complete) {
        images[i].addEventListener("load", landSoon);
        images[i].addEventListener("error", landSoon);
      }
    }
  }

  window.addEventListener("wheel", markUser, { passive: true });
  window.addEventListener("touchstart", markUser, { passive: true });
  window.addEventListener("keydown", markUser);

  if (document.readyState === "complete") {
    landSoon();
    watchImages();
  } else {
    window.addEventListener("load", function () {
      landSoon();
      watchImages();
    });
  }
  window.addEventListener("hashchange", function () {
    userMoved = false;
    landSoon();
  });
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(landSoon);
  }
  if (window.ResizeObserver) {
    var observer = new ResizeObserver(function () {
      land();
    });
    observer.observe(document.documentElement);
    window.setTimeout(function () {
      observer.disconnect();
    }, 3000);
  }
})();
