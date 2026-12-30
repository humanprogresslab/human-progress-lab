/* PostHog product analytics. Loaded only when the server rendered the init tag.
   Reads the project token and host from data- attributes. No inline handlers.

   Event hooks:
   - data-event on <body>, or data-event-load on any element: fire once on load
   - data-event on a link or button: fire on click
   Body-level data-event is never treated as a click target. */
(function () {
  "use strict";

  var INSTANT_EVENTS = {
    signup_started: true,
    open_question_clicked: true,
    post_to_x_clicked: true,
    matters_to_me_clicked: true,
    suggest_correction_submitted: true,
  };

  function dntEnabled() {
    var dnt = navigator.doNotTrack || window.doNotTrack || navigator.msDoNotTrack;
    return dnt === "1" || dnt === "yes";
  }

  function initTag() {
    return document.querySelector("script[data-posthog-init]");
  }

  function propsFrom(el) {
    var props = {};
    if (!el || !el.dataset) return props;
    if (el.dataset.slug) props.slug = el.dataset.slug;
    if (el.dataset.domain) props.domain = el.dataset.domain;
    if (el.dataset.questionId) props.question_id = el.dataset.questionId;
    if (el.dataset.source) props.source = el.dataset.source;
    if (el.dataset.state) props.state = el.dataset.state;
    return props;
  }

  function capture(name, props) {
    if (!window.posthog || typeof window.posthog.capture !== "function") return;
    var options = INSTANT_EVENTS[name]
      ? { transport: "sendBeacon", send_instantly: true }
      : undefined;
    window.posthog.capture(name, props || {}, options);
  }

  function mattersState(el) {
    var pressed = el.getAttribute("aria-pressed");
    if (pressed === "true") return "off";
    if (pressed === "false") return "on";
    return el.classList.contains("is-marked") ? "off" : "on";
  }

  function clickableEventTarget(node) {
    if (!node || !node.closest) return null;
    return node.closest("a[data-event], button[data-event]");
  }

  function bindCustomEvents() {
    document.addEventListener(
      "click",
      function (event) {
        var el = clickableEventTarget(event.target);
        if (!el) return;
        var name = el.getAttribute("data-event");
        if (!name) return;
        var props = propsFrom(el);
        if (name === "matters_to_me_clicked") {
          props.state = mattersState(el);
        }
        capture(name, props);
      },
      true
    );

    document.addEventListener(
      "submit",
      function (event) {
        var form = event.target;
        if (!form || !form.getAttribute) return;
        var name = form.getAttribute("data-event");
        if (!name) return;
        capture(name, propsFrom(form));
      },
      true
    );
  }

  function fireLoadEvent(el, name) {
    if (!name) return;
    var props = propsFrom(el);
    if (name === "suggest_correction_submitted" && !props.source) {
      props.source = "confirmation_page";
    }
    capture(name, props);
  }

  function fireLoadEvents() {
    var body = document.body;
    if (body) {
      fireLoadEvent(body, body.getAttribute("data-event"));
    }
    document.querySelectorAll("[data-event-load]").forEach(function (el) {
      fireLoadEvent(el, el.getAttribute("data-event-load"));
    });
    if (document.querySelector("[data-signup-form]")) {
      capture("signup_started", {});
    }
  }

  function resetOnLogout() {
    document.querySelectorAll('form[action*="logout"]').forEach(function (form) {
      form.addEventListener("submit", function () {
        if (window.posthog && typeof window.posthog.reset === "function") {
          window.posthog.reset();
        }
      });
    });
  }

  function start() {
    var tag = initTag();
    if (!tag || dntEnabled()) return;
    if (!window.posthog || typeof window.posthog.init !== "function") return;

    var key = tag.getAttribute("data-key") || "";
    var host = tag.getAttribute("data-host") || "";
    if (!key || !host) return;

    window.posthog.init(key, {
      api_host: host,
      autocapture: false,
      capture_pageview: true,
      capture_pageleave: true,
      disable_session_recording: true,
      session_recording: {
        maskAllInputs: true,
        maskTextSelector: "*",
      },
      person_profiles: "identified_only",
      respect_dnt: true,
      disable_surveys: true,
      disable_external_dependency_loading: true,
      opt_in_site_apps: false,
      persistence: "localStorage+cookie",
      property_denylist: ["$email", "email", "name", "display_name", "$name"],
    });

    var distinctId = tag.getAttribute("data-distinct-id") || "";
    if (distinctId) {
      window.posthog.identify(distinctId);
    }

    bindCustomEvents();
    fireLoadEvents();
    resetOnLogout();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
