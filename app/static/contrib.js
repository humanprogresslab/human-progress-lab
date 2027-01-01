/* Share-step counts, copy feedback, and shared-post highlight. */
(function () {
  "use strict";

  var URL_RE = /https?:\/\/[^\s]+/gi;
  var X_URL = 23;

  function weightedLength(text) {
    var value = String(text || "");
    var length = value.length;
    var match;
    URL_RE.lastIndex = 0;
    while ((match = URL_RE.exec(value))) {
      length += X_URL - match[0].length;
    }
    return length;
  }

  function encodeIntent(text) {
    return "https://x.com/intent/post?text=" + encodeURIComponent(text || "");
  }

  function copyText(value) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(value);
    }
    return new Promise(function (resolve, reject) {
      var area = document.createElement("textarea");
      area.value = value;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      try {
        document.execCommand("copy");
        resolve();
      } catch (err) {
        reject(err);
      }
      document.body.removeChild(area);
    });
  }

  function setupShare() {
    var root = document.querySelector("[data-share-step]");
    if (!root) return;
    var field = root.querySelector("[data-share-text]");
    var countEl = root.querySelector("[data-share-count]");
    var xBtn = root.querySelector("[data-share-x]");
    var liBtn = root.querySelector("[data-share-linkedin]");
    var copyBtn = root.querySelector("[data-share-copy]");
    var copied = root.querySelector("[data-share-copied]");
    var link = root.getAttribute("data-share-link") || "";
    var limit = parseInt(root.getAttribute("data-share-limit") || "280", 10);
    var copiedTimer = null;

    function refresh() {
      var text = field ? field.value : "";
      var count = weightedLength(text);
      if (countEl) {
        countEl.textContent = count + " / " + limit + " on X";
        countEl.classList.toggle("is-over", count > limit);
      }
      if (xBtn) {
        xBtn.setAttribute("href", encodeIntent(text));
        if (count > limit) {
          xBtn.classList.add("is-disabled");
          xBtn.setAttribute("aria-disabled", "true");
          xBtn.setAttribute("tabindex", "-1");
        } else {
          xBtn.classList.remove("is-disabled");
          xBtn.removeAttribute("aria-disabled");
          xBtn.removeAttribute("tabindex");
        }
      }
    }

    function showCopied() {
      if (!copied) return;
      copied.hidden = false;
      copied.textContent = "✓ Copied";
      if (copiedTimer) window.clearTimeout(copiedTimer);
      copiedTimer = window.setTimeout(function () {
        copied.hidden = true;
        copied.textContent = "";
      }, 3000);
    }

    if (field) {
      field.addEventListener("input", refresh);
      refresh();
    }
    if (xBtn) {
      xBtn.addEventListener("click", function (event) {
        if (xBtn.getAttribute("aria-disabled") === "true") {
          event.preventDefault();
        }
      });
    }
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        copyText(link).then(showCopied).catch(function () {});
      });
    }
    if (liBtn) {
      liBtn.addEventListener("click", function () {
        var text = field ? field.value : "";
        copyText(text).catch(function () {});
      });
    }
  }

  function prefersReducedMotion() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function setupSharedPost() {
    var raw = (location.hash || "").replace(/^#/, "");
    if (!/^post-\d+$/.test(raw)) return;
    var card = document.getElementById(raw);
    if (!card) return;
    card.classList.add("post-target");
    var invite = card.querySelector(".shared-invite");
    if (invite) invite.hidden = false;
    var reduce = prefersReducedMotion();
    card.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    window.setTimeout(function () {
      if (reduce) {
        card.classList.add("is-faded");
      } else {
        card.classList.add("is-fading");
        window.setTimeout(function () {
          card.classList.add("is-faded");
        }, 800);
      }
    }, 2400);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      setupShare();
      setupSharedPost();
    });
  } else {
    setupShare();
    setupSharedPost();
  }
})();
