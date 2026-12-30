"""analytics.js load vs click rules, exercised with Node and a tiny DOM stub."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANALYTICS_JS = ROOT / "app" / "static" / "analytics.js"

NODE_SCRIPT = r"""
const fs = require("fs");
const vm = require("vm");

function el(tag, attrs, children) {
  const node = {
    tagName: String(tag || "div").toUpperCase(),
    attrs: Object.assign({}, attrs || {}),
    children: children || [],
    parentNode: null,
    dataset: {},
    classList: { contains: function () { return false; } },
    listeners: {},
    getAttribute: function (name) {
      return Object.prototype.hasOwnProperty.call(this.attrs, name) ? this.attrs[name] : null;
    },
    setAttribute: function (name, value) { this.attrs[name] = String(value); },
    addEventListener: function (type, fn) {
      this.listeners[type] = this.listeners[type] || [];
      this.listeners[type].push(fn);
    },
    closest: function (selector) {
      let cur = this;
      while (cur) {
        if (matches(cur, selector)) return cur;
        cur = cur.parentNode;
      }
      return null;
    },
  };
  Object.keys(node.attrs).forEach(function (key) {
    if (key.indexOf("data-") === 0) {
      const camel = key.slice(5).replace(/-([a-z])/g, function (_, ch) { return ch.toUpperCase(); });
      node.dataset[camel] = node.attrs[key];
    }
  });
  (node.children || []).forEach(function (child) { child.parentNode = node; });
  return node;
}

function matches(node, selector) {
  return selector.split(",").map(function (part) { return part.trim(); }).some(function (part) {
    if (part === "[data-event-load]") return node.getAttribute("data-event-load") != null;
    if (part === "[data-signup-form]") return node.attrs["data-signup-form"] != null;
    if (part === "script[data-posthog-init]") {
      return node.tagName === "SCRIPT" && node.getAttribute("data-posthog-init") != null;
    }
    if (part === "a[data-event]") return node.tagName === "A" && node.getAttribute("data-event") != null;
    if (part === "button[data-event]") return node.tagName === "BUTTON" && node.getAttribute("data-event") != null;
    if (part === 'form[action*="logout"]') {
      return node.tagName === "FORM" && String(node.getAttribute("action") || "").indexOf("logout") !== -1;
    }
    return false;
  });
}

function walk(node, out) {
  out.push(node);
  (node.children || []).forEach(function (child) { walk(child, out); });
}

function makeDocument(bodyAttrs, extraNodes) {
  const body = el("body", bodyAttrs, extraNodes || []);
  const html = el("html", {}, [body]);
  const nodes = [];
  walk(html, nodes);
  const listeners = {};
  return {
    body: body,
    readyState: "complete",
    listeners: listeners,
    addEventListener: function (type, fn) {
      listeners[type] = listeners[type] || [];
      listeners[type].push(fn);
    },
    querySelector: function (selector) {
      return nodes.find(function (node) { return matches(node, selector); }) || null;
    },
    querySelectorAll: function (selector) {
      return nodes.filter(function (node) { return matches(node, selector); });
    },
    dispatch: function (type, target) {
      (listeners[type] || []).forEach(function (fn) {
        fn({ target: target, type: type });
      });
    },
  };
}

function run(document) {
  const captured = [];
  const window = {
    posthog: {
      init: function () {},
      identify: function () {},
      reset: function () {},
      capture: function (name, props, options) {
        captured.push({ name: name, props: props || {}, options: options || null });
      },
    },
    doNotTrack: "0",
  };
  const context = {
    window: window,
    document: document,
    navigator: { doNotTrack: "0" },
  };
  window.window = window;
  window.document = document;
  window.navigator = context.navigator;
  vm.createContext(context);
  vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), context);
  return captured;
}

const init = el("script", {
  "data-posthog-init": "",
  "data-key": "phc_test",
  "data-host": "https://us.i.posthog.com",
});
const heading = el("h1", {}, []);
heading.textContent = "Thanks";
const back = el("a", { href: "/" }, []);
const confirmation = makeDocument(
  { "data-event": "suggest_correction_submitted" },
  [init, heading, back]
);
const loadCaptured = run(confirmation);
const confirmationAfterLoad = loadCaptured.filter(function (row) {
  return row.name === "suggest_correction_submitted";
}).length;
confirmation.dispatch("click", heading);
confirmation.dispatch("click", back);
confirmation.dispatch("click", confirmation.body);
const confirmationAfterClicks = loadCaptured.filter(function (row) {
  return row.name === "suggest_correction_submitted";
}).length;

const clickLink = el("a", {
  href: "/problems/demo",
  "data-event": "open_question_clicked",
  "data-slug": "demo",
  "data-question-id": "7",
});
const clickPage = makeDocument({}, [init, clickLink]);
const clickCaptured = run(clickPage);
clickPage.dispatch("click", clickLink);

const loadMarked = el("span", { "data-event-load": "signup_completed" });
const loadPage = makeDocument({}, [init, loadMarked]);
const markedCaptured = run(loadPage);
loadPage.dispatch("click", loadMarked);

const result = {
  confirmationLoad: loadCaptured.filter(function (row) { return row.name === "suggest_correction_submitted"; }),
  confirmationAfterLoad: confirmationAfterLoad,
  confirmationAfterClicks: confirmationAfterClicks,
  confirmationAll: loadCaptured,
  clickEvents: clickCaptured.filter(function (row) { return row.name === "open_question_clicked"; }),
  loadMarked: markedCaptured.filter(function (row) { return row.name === "signup_completed"; }),
};
process.stdout.write(JSON.stringify(result));
"""


def _run_analytics():
    proc = subprocess.run(
        ["node", "-e", NODE_SCRIPT, str(ANALYTICS_JS)],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(proc.stdout)


def test_analytics_js_source_uses_load_and_click_rules():
    source = ANALYTICS_JS.read_text()
    assert 'a[data-event], button[data-event]' in source
    assert 'body.getAttribute("data-event")' in source
    assert "[data-event-load]" in source
    assert "confirmation_page" in source
    assert "send_instantly: true" in source
    assert 'closest("[data-event]")' not in source


def test_body_data_event_fires_once_on_load_and_not_on_click():
    result = _run_analytics()
    events = result["confirmationLoad"]
    assert result["confirmationAfterLoad"] == 1
    assert result["confirmationAfterClicks"] == 1
    assert len(events) == 1
    assert events[0]["props"] == {"source": "confirmation_page"}
    assert events[0]["options"]["send_instantly"] is True


def test_link_data_event_still_fires_on_click():
    result = _run_analytics()
    events = result["clickEvents"]
    assert len(events) == 1
    assert events[0]["props"]["slug"] == "demo"
    assert events[0]["props"]["question_id"] == "7"
    assert events[0]["options"]["send_instantly"] is True


def test_data_event_load_fires_on_load_not_click():
    result = _run_analytics()
    assert len(result["loadMarked"]) == 1
