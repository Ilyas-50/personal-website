// Validates the contact form and opens a pre-filled e-mail. Nothing is stored or sent by the site.
(function () {
  "use strict";
  var form = document.getElementById("contact-form");
  if (!form) return;

  var rules = [
    { field: form.querySelector("#name"), min: 1, max: 60 },
    { field: form.querySelector("#message"), min: 10, max: 1000 }
  ];

  function check(rule) {
    var length = Array.from(rule.field.value.trim()).length;
    var valid = length >= rule.min && length <= rule.max;
    var error = document.getElementById(rule.field.id + "-error");
    error.textContent = valid ? "" : error.dataset.message;
    rule.field.setAttribute("aria-invalid", String(!valid));
    return valid;
  }

  // Once a field has been marked invalid, re-check it while the visitor corrects it.
  rules.forEach(function (rule) {
    rule.field.addEventListener("input", function () {
      if (rule.field.getAttribute("aria-invalid") === "true") check(rule);
    });
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var invalid = rules.filter(function (rule) { return !check(rule); });
    if (invalid.length) {
      invalid[0].field.focus();
      return;
    }
    var name = rules[0].field.value.trim();
    var message = rules[1].field.value.trim().replace(/\r?\n/g, "\r\n");
    document.getElementById("no-app").hidden = false;
    window.location.href = "mailto:" + form.dataset.email +
      "?subject=" + encodeURIComponent(name) +
      "&body=" + encodeURIComponent(message + "\r\n\r\n" + name);
  });

  form.hidden = false;
}());
