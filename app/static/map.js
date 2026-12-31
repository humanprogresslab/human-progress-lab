(function () {
  "use strict";

  var dialog = document.getElementById("share-dialog");
  var openBtn = document.querySelector("[data-share-open]");
  var preview = document.getElementById("share-card-preview");
  var previewBox = document.getElementById("share-preview");
  var download = document.getElementById("share-download");
  var copyBtn = document.getElementById("share-copy");
  var shareX = document.getElementById("share-x");
  var status = document.getElementById("share-copy-status");
  var fallback = document.getElementById("share-url-fallback");
  var urlInput = document.getElementById("share-url-input");
  var lastFocus = null;

  function trap(event) {
    if (!dialog || !dialog.open || event.key !== "Tab") return;
    var nodes = dialog.querySelectorAll("button, a, input");
    if (!nodes.length) return;
    var first = nodes[0];
    var last = nodes[nodes.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  if (dialog && openBtn) {
    openBtn.addEventListener("click", function () {
      lastFocus = openBtn;
      var card = openBtn.getAttribute("data-card");
      var shareUrl = openBtn.getAttribute("data-share-url");
      var filename = openBtn.getAttribute("data-download");
      var country = openBtn.getAttribute("data-country");
      var problem = openBtn.getAttribute("data-problem");
      if (previewBox) previewBox.classList.add("is-loading");
      preview.onload = function () {
        if (previewBox) previewBox.classList.remove("is-loading");
      };
      preview.onerror = function () {
        if (previewBox) previewBox.classList.remove("is-loading");
      };
      preview.loading = "eager";
      preview.src = card;
      preview.alt = country + " share card";
      if (preview.complete && preview.naturalWidth > 0 && previewBox) {
        previewBox.classList.remove("is-loading");
      }
      download.href = card;
      download.setAttribute("download", filename);
      var text = openBtn.getAttribute("data-post-text") || "";
      shareX.href = "https://x.com/intent/tweet?text=" + encodeURIComponent(text) + "&url=" + encodeURIComponent(shareUrl);
      copyBtn.setAttribute("data-url", shareUrl);
      status.textContent = "";
      fallback.hidden = true;
      fallback.setAttribute("hidden", "hidden");
      var title = document.getElementById("share-dialog-title");
      if (title) title.textContent = "Share the numbers for " + country;
      if (typeof dialog.showModal === "function") dialog.showModal();
      else dialog.setAttribute("open", "open");
      var close = dialog.querySelector("button");
      if (close) close.focus();
    });
    dialog.addEventListener("close", function () {
      if (lastFocus) lastFocus.focus();
    });
    dialog.addEventListener("keydown", trap);
  }

  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      var url = copyBtn.getAttribute("data-url") || "";
      function fail() {
        fallback.hidden = false;
        urlInput.value = url;
        urlInput.focus();
        urlInput.select();
        status.textContent = "Copy the selected link.";
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(function () {
          status.textContent = "Link copied.";
        }).catch(fail);
      } else {
        fail();
      }
    });
  }

  (function setupSheet() {
    var panel = document.getElementById("country-panel");
    var sheet = window.matchMedia("(max-width: 959px)");
    var returnKey = "hpl-map-sheet-return";

    function countryLink(iso) {
      if (!iso) return null;
      var path = document.querySelector('.map path[data-country="' + iso + '"]');
      return path ? path.closest("a") : null;
    }

    if (!panel) {
      if (!sheet.matches) return;
      var saved = "";
      try { saved = sessionStorage.getItem(returnKey) || ""; sessionStorage.removeItem(returnKey); } catch (err) {}
      var opener = countryLink(saved);
      if (opener) opener.focus();
      return;
    }

    if (!sheet.matches) return;
    var heading = panel.querySelector("h2");
    var close = panel.querySelector(".close");
    if (heading) heading.focus();
    else if (close) close.focus();

    function closeSheet() {
      var iso = new URLSearchParams(window.location.search).get("country") || "";
      try { sessionStorage.setItem(returnKey, iso); } catch (err) {}
      if (close) window.location.assign(close.getAttribute("href"));
    }

    if (close) {
      close.addEventListener("click", function (event) {
        event.preventDefault();
        closeSheet();
      });
    }
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") return;
      if (dialog && dialog.open) return;
      event.preventDefault();
      closeSheet();
    });
  })();

  document.querySelectorAll(".map a[href]").forEach(function (link) {
    link.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        window.location.assign(link.getAttribute("href"));
      }
    });
  });

  (function setupTable() {
    var table = document.querySelector(".table-sec table");
    function syncCountryList(rows) {
      var list = document.getElementById("country-list");
      if (!list) return;
      var items = Array.prototype.slice.call(list.children);
      var byName = {};
      items.forEach(function (item) {
        var name = item.querySelector(".cr-name");
        if (name) byName[name.textContent.trim()] = item;
      });
      rows.forEach(function (row) {
        var item = byName[row.cells[0].textContent.trim()];
        if (item) list.appendChild(item);
      });
    }

    if (table) {
      table.querySelectorAll(".sort-btn").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var key = btn.getAttribute("data-sort");
          var tbody = table.tBodies[0];
          var rows = Array.prototype.slice.call(tbody.rows);
          rows.sort(function (a, b) {
            if (key === "name") {
              return a.cells[0].textContent.localeCompare(b.cells[0].textContent);
            }
            var idx = key === "burden" ? 1 : 2;
            var av = a.cells[idx].getAttribute("data-value");
            var bv = b.cells[idx].getAttribute("data-value");
            if (av === "" && bv === "") return a.cells[0].textContent.localeCompare(b.cells[0].textContent);
            if (av === "") return 1;
            if (bv === "") return -1;
            return Number(bv) - Number(av);
          });
          rows.forEach(function (row) { tbody.appendChild(row); });
          syncCountryList(rows);
        });
      });
    }

    var tableSec = document.querySelector(".table-sec");
    var expandBtn = document.getElementById("table-expand");
    if (!tableSec || !expandBtn) return;
    var rowLimit = Number(expandBtn.getAttribute("data-preview") || "10");
    var total = Number(expandBtn.getAttribute("data-total") || "0");
    var expanded = false;
    function renderExpand() {
      tableSec.classList.toggle("is-collapsed", !expanded);
      expandBtn.setAttribute("aria-expanded", expanded ? "true" : "false");
      expandBtn.textContent = expanded ? "Show fewer" : "Show all countries (" + total + ")";
    }
    if (total > rowLimit) {
      expandBtn.hidden = false;
      expandBtn.removeAttribute("hidden");
      renderExpand();
      expandBtn.addEventListener("click", function () {
        expanded = !expanded;
        renderExpand();
        if (!expanded) expandBtn.scrollIntoView({ block: "nearest" });
      });
    }
  })();
})();
