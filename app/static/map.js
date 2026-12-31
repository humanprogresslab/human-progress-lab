(function () {
  "use strict";

  var dialog = document.getElementById("share-dialog");
  var openBtn = document.querySelector("[data-share-open]");
  var preview = document.getElementById("share-card-preview");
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
      preview.src = card;
      preview.alt = country + " share card";
      download.href = card;
      download.setAttribute("download", filename);
      var text = country + " on the Human Progress Lab map: " + problem + ".";
      shareX.href = "https://x.com/intent/tweet?text=" + encodeURIComponent(text) + "&url=" + encodeURIComponent(shareUrl);
      copyBtn.setAttribute("data-url", shareUrl);
      status.textContent = "";
      fallback.hidden = true;
      fallback.setAttribute("hidden", "hidden");
      var title = document.getElementById("share-dialog-title");
      if (title) title.textContent = "Share " + country + "’s numbers";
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

  document.querySelectorAll(".map path[data-country]").forEach(function (path) {
    path.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        var link = path.closest("a");
        if (link) {
          event.preventDefault();
          link.click();
        }
      }
    });
  });

  var table = document.querySelector(".table-sec table");
  if (table) {
    table.querySelectorAll(".sort-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-sort");
        var tbody = table.tBodies[0];
        var rows = Array.prototype.slice.call(tbody.rows);
        var numeric = key !== "name";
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
      });
    });
  }
})();
