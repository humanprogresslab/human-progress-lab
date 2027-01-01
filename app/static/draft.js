(function () {
  "use strict";

  var form = document.querySelector("[data-draft-form]");
  if (!form) return;
  var key = form.getAttribute("data-draft-key");
  if (!key) return;

  function store() {
    try { return window.localStorage; } catch (err) { return null; }
  }

  function fields() {
    return {
      thread_type: (form.querySelector("[name=thread_type]") || {}).value || "",
      title: (form.querySelector("[name=title]") || {}).value || "",
      body: (form.querySelector("[name=body]") || {}).value || "",
      source_url: (form.querySelector("[name=source_url]") || {}).value || "",
    };
  }

  function restore() {
    var raw = null;
    var ls = store();
    try { raw = ls ? ls.getItem(key) : null; } catch (err) { raw = null; }
    if (!raw) {
      try { raw = sessionStorage.getItem(key); } catch (err) { raw = null; }
    }
    if (!raw) return;
    var data;
    try { data = JSON.parse(raw); } catch (err) { return; }
    ["thread_type", "title", "body", "source_url"].forEach(function (name) {
      var el = form.querySelector("[name=" + name + "]");
      if (el && data[name] && (!el.value || form.getAttribute("data-signed-in") === "1")) el.value = data[name];
    });
  }

  function save() {
    var payload = JSON.stringify(fields());
    var ls = store();
    try { if (ls) ls.setItem(key, payload); } catch (err) {}
    try { sessionStorage.setItem(key, payload); } catch (err) {}
  }

  restore();
  form.addEventListener("input", save);
  form.addEventListener("submit", save);

  window.HPLDraft = { key: key, save: save, restore: restore, fields: fields, form: form };
})();
