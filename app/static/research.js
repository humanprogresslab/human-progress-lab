/* HPL research findings — chart interaction + copy. Ship as /static/research.js (CSP: script-src 'self'). */
(function () {
  var coarse = window.matchMedia && window.matchMedia('(hover: none)').matches;
  var hintVerb = coarse || window.innerWidth < 721 ? 'Tap' : 'Hover over or tap';
  document.querySelectorAll('[data-verb]').forEach(function (h) {
    h.textContent = h.textContent.replace('Hover over or tap', hintVerb);
  });

  function setReadout(fig, html) {
    var r = fig.querySelector('.rf-readout');
    if (r) r.innerHTML = html;
  }
  function resetReadout(fig) {
    var r = fig.querySelector('.rf-readout');
    if (r && r.dataset.hint) r.innerHTML = '<span class="hint">' + r.dataset.hint.replace('{verb}', hintVerb) + '</span>';
  }

  /* Keep SVG text at legible CSS px sizes on narrow screens */
  function fitSvgText() {
    document.querySelectorAll('.rf-chart svg').forEach(function (svg) {
      var vb = svg.viewBox.baseVal; var w = svg.getBoundingClientRect().width;
      if (!w) return;
      var scale = w / vb.width;
      svg.querySelectorAll('text').forEach(function (t) {
        if (svg.dataset.fixed) return;
        var base = +t.dataset.fs || parseFloat(t.getAttribute('font-size') || '12');
        t.dataset.fs = base;
        var want = Math.max(base, 12);
        t.style.fontSize = (scale < 1 ? want / scale : base) + 'px';
        if (scale < 0.7 && (t.classList.contains('rf-end') || t.classList.contains('rf-axis-title'))) t.style.display = 'none';
        else if (t.classList.contains('rf-end') || t.classList.contains('rf-axis-title')) t.style.display = '';
      });
    });
  }
  fitSvgText();
  window.addEventListener('resize', fitSvgText);

  /* Ranked bars */
  document.querySelectorAll('[data-chart="bars"]').forEach(function (fig) {
    var bars = Array.prototype.slice.call(fig.querySelectorAll('.rf-bar'));
    function pick(b) {
      bars.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      setReadout(fig, b.dataset.read);
    }
    bars.forEach(function (b, i) {
      b.addEventListener('click', function () { pick(b); });
      b.addEventListener('mouseenter', function () { if (!coarse) pick(b); });
      b.addEventListener('focus', function () { pick(b); });
      b.addEventListener('keydown', function (e) {
        var d = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0;
        if (!d) return;
        e.preventDefault();
        var n = bars[i + d];
        if (n) { if (n.closest('details') && !n.closest('details').open) n.closest('details').open = true; n.focus(); }
      });
    });
  });

  /* Trend line: pointer x -> nearest year */
  document.querySelectorAll('[data-chart="trend"]').forEach(function (fig) {
    var svg = fig.querySelector('svg');
    var pts = JSON.parse(fig.dataset.points);
    var marker = svg.querySelector('.rf-marker');
    function show(i) {
      var p = pts[i];
      marker.setAttribute('transform', 'translate(' + p.x + ' 0)');
      marker.style.display = '';
      svg.querySelectorAll('.rf-mk').forEach(function (c, k) { var idx = c.dataset.i !== undefined ? +c.dataset.i : k; c.style.display = idx === i ? '' : 'none'; });
      setReadout(fig, p.read);
    }
    function fromEvent(e) {
      var rect = svg.getBoundingClientRect();
      var vb = svg.viewBox.baseVal;
      var x = (e.clientX - rect.left) / rect.width * vb.width;
      var best = 0;
      pts.forEach(function (p, i) { if (Math.abs(p.x - x) < Math.abs(pts[best].x - x)) best = i; });
      show(best);
    }
    svg.addEventListener('pointermove', function (e) { if (e.pointerType === 'mouse') fromEvent(e); });
    svg.addEventListener('click', fromEvent);
    svg.setAttribute('tabindex', '0');
    var cur = -1;
    svg.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        cur = Math.max(0, Math.min(pts.length - 1, cur + (e.key === 'ArrowRight' ? 1 : -1)));
        show(cur);
      }
    });
    svg.addEventListener('focus', function () { if (cur < 0) { cur = pts.length - 1; show(cur); } });
  });

  /* Scatter: nearest point */
  document.querySelectorAll('[data-chart="scatter"]').forEach(function (fig) {
    var svg = fig.querySelector('svg');
    var dots = Array.prototype.slice.call(svg.querySelectorAll('.rf-pt'));
    function pick(d) {
      dots.forEach(function (x) { x.classList.toggle('on', x === d); });
      setReadout(fig, d.dataset.read);
    }
    dots.forEach(function (d) {
      d.addEventListener('click', function (e) { e.stopPropagation(); pick(d); });
      d.addEventListener('mouseenter', function () { if (!coarse) pick(d); });
      d.addEventListener('focus', function () { pick(d); });
      d.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(d); } });
    });
    svg.addEventListener('click', function (e) {
      var rect = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal;
      var x = (e.clientX - rect.left) / rect.width * vb.width, y = (e.clientY - rect.top) / rect.height * vb.height;
      var best = null, bd = 1e9;
      dots.forEach(function (d) {
        var dx = +d.dataset.x - x, dy = +d.dataset.y - y, dd = dx * dx + dy * dy;
        if (dd < bd) { bd = dd; best = d; }
      });
      if (best && bd < 60 * 60) pick(best);
    });
  });


  /* Reusable map, small-multiple and table charts */
  document.querySelectorAll('[data-chart="pick"]').forEach(function (fig) {
    var items = Array.prototype.slice.call(fig.querySelectorAll('[data-pick]'));
    function pick(item) {
      items.forEach(function (x) {
        x.classList.toggle('on', x === item);
        if (x.tagName.toLowerCase() === 'button') x.setAttribute('aria-pressed', x === item ? 'true' : 'false');
      });
      var r = fig.querySelector('.rf-readout');
      if (r) r.innerHTML = item.getAttribute('data-read');
    }
    items.forEach(function (item) {
      item.addEventListener('click', function () { pick(item); });
      item.addEventListener('mouseenter', function () { if (!coarse) pick(item); });
      item.addEventListener('focus', function () { pick(item); });
      item.addEventListener('keydown', function (e) {
        if ((e.key === 'Enter' || e.key === ' ') && item.tagName.toLowerCase() !== 'button') {
          e.preventDefault(); pick(item);
        }
      });
    });
  });


  /* Research hub theme filter */
  (function () {
    var buttons = Array.prototype.slice.call(document.querySelectorAll('[data-theme-filter]'));
    if (!buttons.length) return;
    var items = Array.prototype.slice.call(document.querySelectorAll('.hub-pub'));
    function apply(theme, update) {
      var known = buttons.some(function (b) { return b.dataset.themeFilter === theme; });
      if (!known) theme = 'all';
      var selected = theme;
      var count = 0;
      items.forEach(function (item) {
        var show = selected === 'all' || item.dataset.theme === selected;
        item.hidden = !show;
        if (show) count++;
      });
      buttons.forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.themeFilter === selected ? 'true' : 'false'); });
      var empty = document.querySelector('.hub-noresults');
      if (empty) empty.hidden = count !== 0;
      var status = document.getElementById('hub-filter-status');
      if (status) status.textContent = count + (count === 1 ? ' published study' : ' published studies') + ' shown.';
      if (update && window.history && history.replaceState) {
        var url = new URL(location.href);
        if (selected === 'all') url.searchParams.delete('theme'); else url.searchParams.set('theme', selected);
        history.replaceState(null, '', url);
      }
    }
    buttons.forEach(function (b) {
      b.addEventListener('click', function (e) {
        if (b.tagName.toLowerCase() === 'a') e.preventDefault();
        apply(b.dataset.themeFilter, true);
      });
    });
    document.querySelectorAll('[data-filter-link]').forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); apply(a.dataset.filterLink, true); });
    });
    apply(new URLSearchParams(location.search).get('theme') || 'all', false);
  })();

  /* Optional chart views from JSON: synchronize matching charts on the page */
  document.querySelectorAll('[data-chart-view]').forEach(function (button) {
    button.addEventListener('click', function () {
      var view = button.getAttribute('data-chart-view');
      var label = button.textContent.trim();
      document.querySelectorAll('[data-chart="pick"]').forEach(function (fig) {
        if (!fig.querySelector('[data-chart-view="' + view + '"]')) return;
        fig.querySelectorAll('[data-chart-view]').forEach(function (b) {
          b.setAttribute('aria-pressed', b.getAttribute('data-chart-view') === view ? 'true' : 'false');
        });
        fig.querySelectorAll('[data-chart-panel]').forEach(function (panel) {
          panel.hidden = panel.getAttribute('data-chart-panel') !== view;
        });
        fig.querySelectorAll('[data-pick]').forEach(function (item) {
          item.classList.remove('on');
          if (item.tagName.toLowerCase() === 'button' || item.getAttribute('role') === 'button') {
            item.setAttribute('aria-pressed', 'false');
          }
        });
        resetReadout(fig);
        var status = fig.querySelector('[data-chart-status]');
        if (status) status.textContent = 'Showing ' + label + '.';
      });
    });
    button.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      var group = Array.prototype.slice.call(button.parentNode.querySelectorAll('[data-chart-view]'));
      var index = group.indexOf(button);
      var next = group[index + (e.key === 'ArrowRight' ? 1 : -1)];
      if (!next) return;
      e.preventDefault();
      next.focus();
      next.click();
    });
  });

  /* Copy buttons */
  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var text = btn.dataset.copy;
      var done = function () { var t = btn.textContent; btn.textContent = 'Copied'; setTimeout(function () { btn.textContent = t; }, 1600); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, done); else done();
    });
  });
})();
