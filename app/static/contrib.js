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

  var fadeTimer = null;
  var fadeDoneTimer = null;
  var shareLanding = false;

  function postHashId() {
    var raw = (location.hash || "").replace(/^#/, "");
    return /^post-\d+$/.test(raw) ? raw : "";
  }

  function pinShareStep() {
    var share = document.getElementById("share");
    if (!share) return;
    var root = document.scrollingElement || document.documentElement;
    var top = share.getBoundingClientRect().top + root.scrollTop - 8;
    root.scrollTo(0, Math.max(0, top));
  }

  function scrollPostIntoPlace(card, smooth) {
    var root = document.scrollingElement || document.documentElement;
    var margin = 24;
    function targetY() {
      return Math.max(0, card.getBoundingClientRect().top + root.scrollTop - margin);
    }
    root.scrollTo({ top: targetY(), behavior: smooth ? "smooth" : "auto" });
    // Native hash scrolling on this page can stop short; settle the post near the top.
    function settle() {
      if (Math.abs(card.getBoundingClientRect().top - margin) > 12) {
        root.scrollTo({ top: targetY(), behavior: "auto" });
      }
    }
    window.setTimeout(settle, smooth ? 1100 : 80);
    window.setTimeout(settle, smooth ? 1800 : 220);
  }

  function highlightPost(card, scrollToPost) {
    var previous = document.querySelectorAll(".post-target");
    for (var i = 0; i < previous.length; i++) {
      if (previous[i] === card) continue;
      previous[i].classList.remove("post-target", "is-fading", "is-faded");
      var oldInvite = previous[i].querySelector(".shared-invite");
      if (oldInvite) oldInvite.hidden = true;
    }
    card.classList.add("post-target");
    card.classList.remove("is-fading", "is-faded");
    var invite = card.querySelector(".shared-invite");
    if (invite) invite.hidden = false;
    var reduce = prefersReducedMotion();
    if (scrollToPost) {
      scrollPostIntoPlace(card, !reduce);
    }
    if (fadeTimer) window.clearTimeout(fadeTimer);
    if (fadeDoneTimer) window.clearTimeout(fadeDoneTimer);
    fadeTimer = window.setTimeout(function () {
      if (reduce) {
        card.classList.add("is-faded");
      } else {
        card.classList.add("is-fading");
        fadeDoneTimer = window.setTimeout(function () {
          card.classList.add("is-faded");
        }, 800);
      }
    }, 2400);
  }

  function setupSharedPost(fromHashChange) {
    var raw = postHashId();
    if (!raw) return;
    var card = document.getElementById(raw);
    if (!card) return;
    var sharePresent = !!document.querySelector("[data-share-step]");
    // ?share=1#post-<id> keeps the share step at the top and highlights the post further down.
    if (sharePresent && !fromHashChange) {
      shareLanding = true;
      highlightPost(card, false);
      pinShareStep();
      window.setTimeout(pinShareStep, 40);
      window.setTimeout(pinShareStep, 280);
      return;
    }
    shareLanding = false;
    highlightPost(card, true);
  }

  function boot() {
    setupShare();
    setupSharedPost(false);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
  window.addEventListener("load", function () {
    if (shareLanding) pinShareStep();
  });
  window.addEventListener("hashchange", function () {
    setupSharedPost(true);
  });
  document.addEventListener("click", function (event) {
    var link = event.target.closest && event.target.closest('a[href^="#post-"]');
    if (!link) return;
    var id = (link.getAttribute("href") || "").replace(/^#/, "");
    if (!/^post-\d+$/.test(id)) return;
    if (location.hash === "#" + id) {
      event.preventDefault();
      setupSharedPost(true);
    }
  });
})();
