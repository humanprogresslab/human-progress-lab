(function () {
  "use strict";

  var dialog = document.getElementById("share-dialog");
  var preview = document.getElementById("share-card-preview");
  var previewBox = document.getElementById("share-preview");
  var download = document.getElementById("share-download");
  var copyBtn = document.getElementById("share-copy");
  var shareX = document.getElementById("share-x");
  var status = document.getElementById("share-copy-status");
  var fallback = document.getElementById("share-url-fallback");
  var urlInput = document.getElementById("share-url-input");
  var lastFocus = null;
  var sheetMq = window.matchMedia("(max-width: 1023px)");
  var lastControl = null;
  var selecting = 0;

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

  function bindShare(openBtn) {
    if (!dialog || !openBtn || openBtn.getAttribute("data-share-bound") === "1") return;
    openBtn.setAttribute("data-share-bound", "1");
    openBtn.addEventListener("click", function () {
      lastFocus = openBtn;
      var card = openBtn.getAttribute("data-card");
      var shareUrl = openBtn.getAttribute("data-share-url");
      var filename = openBtn.getAttribute("data-download");
      var country = openBtn.getAttribute("data-country");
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
  }

  function bindAllShare() {
    document.querySelectorAll("[data-share-open]").forEach(bindShare);
  }

  if (dialog) {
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

  function currentParams() {
    return new URLSearchParams(window.location.search);
  }

  function mapUrl(iso) {
    var params = currentParams();
    if (iso) params.set("country", iso);
    else params.delete("country");
    var query = params.toString();
    return window.location.pathname + (query ? "?" + query : "");
  }

  function countryPath(iso) {
    if (!iso) return null;
    return document.querySelector('.map path[data-country="' + iso + '"]');
  }

  function countryControl(iso) {
    var path = countryPath(iso);
    if (path) return path.closest("a") || path;
    return document.querySelector('[data-country-link="' + iso + '"]');
  }

  function announce(text) {
    var live = document.getElementById("map-live");
    if (live) live.textContent = text || "";
  }

  function sheetHeight() {
    var panel = document.getElementById("country-panel");
    if (!panel || !sheetMq.matches) return 0;
    return Math.round(panel.getBoundingClientRect().height);
  }

  function syncSheetPad() {
    var height = sheetHeight();
    document.body.style.setProperty("--sheet-h", height ? height + "px" : "0px");
    document.body.classList.toggle("has-sheet", height > 0);
  }

  function setExpanded(expanded) {
    var panel = document.getElementById("country-panel");
    if (!panel) return;
    panel.classList.toggle("is-expanded", expanded);
    var handle = panel.querySelector(".sheet-handle");
    if (handle) handle.setAttribute("aria-expanded", expanded ? "true" : "false");
    panel.querySelectorAll(".more-details").forEach(function (btn) {
      btn.setAttribute("aria-expanded", expanded ? "true" : "false");
    });
    var less = panel.querySelector(".less-details");
    if (less) {
      if (expanded) less.removeAttribute("hidden");
      else less.setAttribute("hidden", "hidden");
    }
    syncSheetPad();
    if (expanded) scrollMapAboveSheet();
  }

  var SVG_NS = "http://www.w3.org/2000/svg";

  function overlayLayer() {
    return document.querySelector(".map svg .selection-layer");
  }

  function outlinePath(source, className, stroke, width) {
    var path = document.createElementNS(SVG_NS, "path");
    path.setAttribute("d", source.getAttribute("d") || "");
    path.setAttribute("class", className);
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", stroke);
    path.setAttribute("stroke-width", String(width));
    path.setAttribute("stroke-linejoin", "round");
    path.setAttribute("stroke-linecap", "round");
    path.setAttribute("vector-effect", "non-scaling-stroke");
    path.setAttribute("pointer-events", "none");
    return path;
  }

  function focusedCountryPath() {
    var active = document.activeElement;
    if (!active || !active.closest) return null;
    var link = active.closest(".map svg a");
    if (!link) return null;
    try {
      if (!link.matches(":focus-visible")) return null;
    } catch (err) {
      return null;
    }
    return link.querySelector("path[data-country]");
  }

  function addTinyRing(path, layer) {
    if (!path || !layer) return;
    var box;
    try { box = path.getBBox(); } catch (err) { return; }
    if (!box || (box.width >= 8 && box.height >= 8)) return;
    var cx = Number(path.getAttribute("data-cx"));
    var cy = Number(path.getAttribute("data-cy"));
    if (!isFinite(cx) || !isFinite(cy)) {
      cx = box.x + box.width / 2;
      cy = box.y + box.height / 2;
    }
    var ring = document.createElementNS(SVG_NS, "circle");
    ring.setAttribute("class", "tiny-ring");
    ring.setAttribute("cx", String(cx));
    ring.setAttribute("cy", String(cy));
    ring.setAttribute("r", "5");
    ring.setAttribute("fill", "none");
    ring.setAttribute("stroke", "#161614");
    ring.setAttribute("stroke-width", "2");
    ring.setAttribute("vector-effect", "non-scaling-stroke");
    ring.setAttribute("pointer-events", "none");
    layer.appendChild(ring);
  }

  function syncMapOverlay() {
    var layer = overlayLayer();
    var svg = document.querySelector(".map svg");
    if (!layer || !svg) return;
    layer.innerHTML = "";
    var selected = svg.querySelector(".countries path.is-selected");
    if (selected) {
      layer.appendChild(outlinePath(selected, "selection-outline", "#161614", 2));
      addTinyRing(selected, layer);
    }
    var focused = focusedCountryPath();
    if (focused) {
      layer.appendChild(outlinePath(focused, "focus-outline-outer", "#F8F5EE", 3));
      layer.appendChild(outlinePath(focused, "focus-outline-inner", "#9E3F24", 2));
    }
  }

  function applyMapSelection(iso) {
    var svg = document.querySelector(".map svg");
    var group = svg && svg.querySelector(".countries");
    if (!svg || !group) return;
    svg.classList.toggle("has-selection", !!iso);
    group.querySelectorAll("path[data-country]").forEach(function (path) {
      var code = path.getAttribute("data-country") || "";
      var selected = !!iso && code === iso;
      path.classList.toggle("is-selected", selected);
      path.classList.toggle("is-dimmed", !!iso && !!code && !selected);
      if (selected) {
        path.setAttribute("stroke", "#161614");
        path.setAttribute("stroke-width", "2");
        path.setAttribute("vector-effect", "non-scaling-stroke");
        var link = path.closest("a") || path;
        group.appendChild(link);
      } else {
        path.setAttribute("stroke", path.getAttribute("data-stroke") || path.getAttribute("stroke"));
        path.setAttribute("stroke-width", path.getAttribute("data-sw") || "0.6");
        path.removeAttribute("vector-effect");
      }
    });
    syncMapOverlay();
  }

  function markListSelection(iso) {
    document.querySelectorAll("#country-table tbody tr").forEach(function (row) {
      var link = row.querySelector("[data-country-link]");
      row.classList.toggle("is-selected", !!(iso && link && link.getAttribute("data-country-link") === iso));
    });
    document.querySelectorAll("#country-list .country-row").forEach(function (row) {
      row.classList.toggle("is-selected", !!(iso && row.getAttribute("data-country") === iso));
    });
  }

  function updateViewLinks(iso) {
    document.querySelectorAll(".segs .seg").forEach(function (link) {
      var url = new URL(link.getAttribute("href"), window.location.origin);
      if (iso) url.searchParams.set("country", iso);
      else url.searchParams.delete("country");
      link.setAttribute("href", url.pathname + url.search);
    });
    var hidden = document.querySelector('.problem-select input[name="country"]');
    var form = document.querySelector(".problem-select");
    if (iso) {
      if (!hidden && form) {
        hidden = document.createElement("input");
        hidden.type = "hidden";
        hidden.name = "country";
        form.appendChild(hidden);
      }
      if (hidden) hidden.value = iso;
    } else if (hidden) {
      hidden.remove();
    }
  }

  function visibleBandBottom() {
    if (!sheetMq.matches) return window.innerHeight;
    return window.innerHeight - sheetHeight();
  }

  function motion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
  }

  function headerHeight() {
    var header = document.querySelector(".site-header");
    return header ? header.getBoundingClientRect().height : 0;
  }

  function scrollMapAboveSheet() {
    var legend = document.querySelector(".legend");
    var panel = document.getElementById("country-panel");
    if (!legend || !panel || !sheetMq.matches) return;
    var legendBox = legend.getBoundingClientRect();
    var sheetTop = panel.getBoundingClientRect().top;
    var needed = legendBox.bottom + 12 - sheetTop;
    if (needed > 2) {
      window.scrollBy({ top: Math.max(needed, headerHeight()), behavior: motion() });
    }
  }

  function scrollCountryIntoView(iso) {
    var path = countryPath(iso);
    var map = document.querySelector(".map");
    if (!path || !map) return;
    var box = path.getBoundingClientRect();
    var mapBox = map.getBoundingClientRect();
    var bandBottom = visibleBandBottom();
    var targetTop = 12;
    var countryMid = box.top + box.height / 2;
    var bandMid = targetTop + Math.max(bandBottom - targetTop, 80) / 2;
    var delta = 0;
    if (box.bottom > bandBottom - 8 || box.top < targetTop) {
      delta = countryMid - bandMid;
    } else if (mapBox.top < 0 || mapBox.bottom > bandBottom) {
      if (mapBox.top < 0) delta = mapBox.top - 8;
      else if (mapBox.top > targetTop && mapBox.height < bandBottom - targetTop) delta = mapBox.top - targetTop;
    }
    if (Math.abs(delta) > 2) {
      window.scrollBy({ top: delta, behavior: motion() });
    }
  }

  function focusHeading() {
    var heading = document.querySelector("#country-panel h2");
    if (heading) heading.focus();
  }

  function bindSheet(panel) {
    if (!panel) return;
    var handle = panel.querySelector(".sheet-handle");
    var close = panel.querySelector(".close");
    if (handle) {
      handle.addEventListener("click", function () {
        setExpanded(!panel.classList.contains("is-expanded"));
      });
    }
    panel.querySelectorAll(".more-details").forEach(function (more) {
      more.addEventListener("click", function () {
        setExpanded(true);
      });
    });
    var less = panel.querySelector(".less-details");
    if (less) {
      less.addEventListener("click", function () {
        setExpanded(false);
      });
    }
    if (close) {
      close.addEventListener("click", function (event) {
        event.preventDefault();
        closeCountry();
      });
    }
    var startY = null;
    panel.addEventListener("touchstart", function (event) {
      if (!sheetMq.matches || !event.touches.length) return;
      startY = event.touches[0].clientY;
    }, { passive: true });
    panel.addEventListener("touchend", function (event) {
      if (startY == null || !event.changedTouches.length) return;
      var dy = event.changedTouches[0].clientY - startY;
      startY = null;
      if (dy < -36) setExpanded(true);
      else if (dy > 48 && panel.classList.contains("is-expanded")) setExpanded(false);
    });
  }

  function insertPanel(panel) {
    var layout = document.querySelector("[data-map-layout]");
    var current = document.getElementById("country-panel");
    if (current) current.remove();
    layout.classList.add("has-panel");
    var wrap = layout.querySelector("[data-map-root]");
    if (wrap && wrap.nextSibling) layout.insertBefore(panel, wrap.nextSibling);
    else layout.appendChild(panel);
    bindSheet(panel);
    bindAllShare();
    setExpanded(false);
    announce(panel.getAttribute("data-announce") || "");
    focusHeading();
    syncSheetPad();
  }

  function selectCountry(iso, control, push) {
    if (!iso) return;
    lastControl = control || countryControl(iso);
    var token = ++selecting;
    var url = mapUrl(iso);
    fetch(url, { credentials: "same-origin", headers: { Accept: "text/html" } })
      .then(function (response) {
        if (!response.ok) throw new Error("map fetch failed");
        return response.text();
      })
      .then(function (html) {
        if (token !== selecting) return;
        var doc = new DOMParser().parseFromString(html, "text/html");
        var panel = doc.getElementById("country-panel");
        if (!panel) throw new Error("panel missing");
        insertPanel(document.importNode(panel, true));
        applyMapSelection(iso);
        markListSelection(iso);
        updateViewLinks(iso);
        if (push) history.pushState({ country: iso }, "", url);
        scrollCountryIntoView(iso);
      })
      .catch(function () {
        window.location.assign(url);
      });
  }

  function closeCountry(push) {
    selecting += 1;
    var panel = document.getElementById("country-panel");
    var iso = currentParams().get("country") || (panel && panel.getAttribute("data-iso")) || "";
    if (panel) panel.remove();
    var layout = document.querySelector("[data-map-layout]");
    if (layout) layout.classList.remove("has-panel");
    applyMapSelection("");
    markListSelection("");
    updateViewLinks("");
    announce("");
    syncSheetPad();
    if (push !== false) history.pushState({ country: "" }, "", mapUrl(""));
    var restore = lastControl || countryControl(iso);
    if (restore && restore.focus) restore.focus();
  }

  function countryFromEventTarget(target) {
    if (!target || !target.closest) return null;
    var link = target.closest(".map a[href], [data-country-link]");
    if (!link) return null;
    var path = link.querySelector && link.querySelector("path[data-country]");
    if (path) return path.getAttribute("data-country");
    return link.getAttribute("data-country-link");
  }

  document.addEventListener("click", function (event) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    var iso = countryFromEventTarget(event.target);
    if (iso) {
      event.preventDefault();
      selectCountry(iso, event.target.closest("a") || event.target, true);
      return;
    }
    var svg = event.target.closest && event.target.closest(".map svg");
    if (svg && document.getElementById("country-panel") && !event.target.closest("path[data-country]")) {
      closeCountry(true);
    }
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      if (dialog && dialog.open) return;
      if (!document.getElementById("country-panel")) return;
      event.preventDefault();
      closeCountry(true);
      return;
    }
    if (event.key !== "Enter" && event.key !== " ") return;
    var iso = countryFromEventTarget(event.target);
    if (!iso) return;
    event.preventDefault();
    selectCountry(iso, event.target.closest("a") || event.target, true);
  });

  window.addEventListener("popstate", function () {
    var iso = currentParams().get("country") || "";
    var open = document.getElementById("country-panel");
    var openIso = open ? open.getAttribute("data-iso") : "";
    if (iso && iso !== openIso) selectCountry(iso, countryControl(iso), false);
    else if (!iso && open) closeCountry(false);
  });

  var problemSelect = document.getElementById("map-problem");
  if (problemSelect) {
    problemSelect.addEventListener("change", function () {
      problemSelect.form.submit();
    });
  }

  bindAllShare();
  document.addEventListener("focusin", function (event) {
    if (event.target && event.target.closest && event.target.closest(".map svg")) {
      syncMapOverlay();
      window.requestAnimationFrame(syncMapOverlay);
    }
  });
  document.addEventListener("focusout", function (event) {
    if (event.target && event.target.closest && event.target.closest(".map svg")) {
      window.requestAnimationFrame(syncMapOverlay);
    }
  });
  var initialPanel = document.getElementById("country-panel");
  if (initialPanel) {
    bindSheet(initialPanel);
    applyMapSelection(initialPanel.getAttribute("data-iso"));
    markListSelection(initialPanel.getAttribute("data-iso"));
    announce(initialPanel.getAttribute("data-announce") || "");
    focusHeading();
    syncSheetPad();
    scrollCountryIntoView(initialPanel.getAttribute("data-iso"));
  } else {
    syncMapOverlay();
  }

  window.addEventListener("resize", syncSheetPad);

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
