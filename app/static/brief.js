(function () {
  var EMAIL_RE = /^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$/;
  var SCRIPTISH_RE = /[<>"'`\\]|javascript\s*:|data\s*:|vbscript\s*:|on\w+\s*=/i;

  function validEmail(value) {
    var email = (value || "").trim();
    if (!email || email.length > 254 || email.indexOf("..") !== -1) return false;
    if (email.charAt(0) === "." || email.indexOf(".@") !== -1 || email.indexOf("@.") !== -1) return false;
    if (email.charAt(email.length - 1) === "." || email.split("@").length !== 2) return false;
    if (email.split("@")[0].length > 64 || SCRIPTISH_RE.test(email)) return false;
    return EMAIL_RE.test(email);
  }

  function setInvalid(form, invalid) {
    var input = form.querySelector('input[name="email"]');
    var error = form.querySelector(".brief-error");
    if (!input || !error) return;
    if (invalid) {
      input.setAttribute("aria-invalid", "true");
      error.hidden = false;
    } else {
      input.removeAttribute("aria-invalid");
      error.hidden = true;
    }
  }

  function resultHtml(kind, href) {
    if (kind === "already") {
      return (
        '<div class="brief-status brief-result" role="status" aria-live="polite" tabindex="-1">' +
        '<p class="brief-result-title">You’re already on the list.</p>' +
        "<p>This email is already saved for the Progress Brief.</p>" +
        '<p class="brief-fallback"><a href="' + href + '">Finish on Substack <span aria-hidden="true">→</span></a></p>' +
        "</div>"
      );
    }
    return (
      '<div class="brief-status brief-result" role="status" aria-live="polite" tabindex="-1">' +
      '<p class="brief-result-title">One more step: confirm on Substack.</p>' +
      "<p>We’re taking you to Substack with your email filled in. Confirm there to get the Progress Brief.</p>" +
      '<p class="brief-fallback"><a href="' + href + '">Finish on Substack <span aria-hidden="true">→</span></a></p>' +
      "</div>"
    );
  }

  function errorHtml(href) {
    return (
      '<div class="brief-status brief-result is-error" role="alert">' +
      '<p class="brief-result-title">We couldn’t save your email.</p>' +
      "<p>Please try again in a moment.</p>" +
      '<p class="brief-fallback"><a href="' + href + '">Or subscribe on Substack <span aria-hidden="true">→</span></a></p>' +
      "</div>"
    );
  }

  function bind(form) {
    var input = form.querySelector('input[name="email"]');
    var button = form.querySelector(".brief-submit");
    var status = form.querySelector(".brief-status");
    var fallback = form.getAttribute("data-subscribe-url") || "https://humanprogresslab.substack.com/subscribe";
    var busy = false;

    if (input) {
      input.addEventListener("blur", function () {
        if ((input.value || "").trim()) setInvalid(form, !validEmail(input.value));
      });
      input.addEventListener("input", function () {
        if (input.getAttribute("aria-invalid") === "true" && validEmail(input.value)) {
          setInvalid(form, false);
        }
      });
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      if (busy) return;
      if (!validEmail(input && input.value)) {
        setInvalid(form, true);
        if (input) input.focus();
        return;
      }
      setInvalid(form, false);
      busy = true;
      if (button) {
        button.textContent = "Subscribing…";
        button.setAttribute("aria-disabled", "true");
      }
      var body = new FormData(form);
      fetch(form.action, {
        method: "POST",
        body: body,
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      })
        .then(function (response) {
          return response.json().then(function (data) {
            return { ok: response.ok, data: data || {} };
          }).catch(function () {
            return { ok: false, data: { status: "error" } };
          });
        })
        .then(function (result) {
          var data = result.data;
          if (data.ok && data.redirect) {
            var wrap = document.createElement("div");
            wrap.innerHTML = resultHtml(data.status === "already" ? "already" : "success", data.redirect);
            var node = wrap.firstChild;
            form.replaceWith(node);
            node.focus();
            window.location = data.redirect;
            return;
          }
          if (data.status === "invalid") {
            busy = false;
            if (button) {
              button.textContent = "Subscribe";
              button.removeAttribute("aria-disabled");
            }
            setInvalid(form, true);
            if (input) input.focus();
            return;
          }
          busy = false;
          if (button) {
            button.textContent = "Subscribe";
            button.removeAttribute("aria-disabled");
          }
          if (status) status.outerHTML = errorHtml(fallback);
        })
        .catch(function () {
          busy = false;
          if (button) {
            button.textContent = "Subscribe";
            button.removeAttribute("aria-disabled");
          }
          if (status) status.outerHTML = errorHtml(fallback);
        });
    });
  }

  document.querySelectorAll("form[data-brief-form]").forEach(bind);
})();
