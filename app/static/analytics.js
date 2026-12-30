/* PostHog product analytics. Loaded only when the server rendered the init tag.
   Reads the project token and host from data- attributes. No inline handlers. */
(function () {
  "use strict";

  var NAVIGATING_EVENTS = {
    open_question_clicked: true,
    post_to_x_clicked: true,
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

  function capture(name, props, navigating) {
    if (!window.posthog || typeof window.posthog.capture !== "function") return;
    var options = navigating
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

  function bindCustomEvents() {
    document.addEventListener(
      "click",
      function (event) {
        var el = event.target && event.target.closest ? event.target.closest("[data-event]") : null;
        if (!el || el.tagName === "FORM") return;
        var name = el.getAttribute("data-event");
        if (!name) return;
        var props = propsFrom(el);
        if (name === "matters_to_me_clicked") {
          props.state = mattersState(el);
        }
        capture(name, props, !!NAVIGATING_EVENTS[name] || el.tagName === "A");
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
        capture(name, propsFrom(form), true);
      },
      true
    );
  }

  function fireLoadEvents() {
    document.querySelectorAll("[data-event-load]").forEach(function (el) {
      var name = el.getAttribute("data-event-load");
      if (!name) return;
      capture(name, propsFrom(el), false);
    });
    if (document.querySelector("[data-signup-form]")) {
      capture("signup_started", {}, false);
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
