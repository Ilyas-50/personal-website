// Interactive terminal in the Home hero (CHG-02). Progressive enhancement: without
// JavaScript the hero shows the static whoami answer. All answers come from the
// language file through the JSON block that build.py writes into the page.
(function () {
  "use strict";
  var term = document.querySelector("[data-terminal]");
  var source = document.getElementById("terminal-data");
  if (!term || !source) return;
  var data = JSON.parse(source.textContent);
  var body = term.querySelector(".terminal-body");
  var output = term.querySelector(".terminal-output");
  var form = term.querySelector(".terminal-form");
  var input = form.querySelector("input");
  var greeting = term.querySelector(".terminal-greeting");
  var chips = document.querySelector(".terminal-chips");
  var history = [];
  var position = 0;

  function add(element) {
    output.appendChild(element);
    body.scrollTop = body.scrollHeight;
    return element;
  }

  function line(text, className) {
    var p = document.createElement("p");
    if (className) p.className = className;
    p.textContent = text;
    return add(p);
  }

  function echo(command) {
    var p = document.createElement("p");
    p.className = "terminal-line";
    var prompt = document.createElement("span");
    prompt.className = "terminal-prompt";
    prompt.textContent = data.prompt;
    p.appendChild(prompt);
    p.appendChild(document.createTextNode(" " + command));
    add(p);
  }

  function links(items) {
    items.forEach(function (item) {
      var p = document.createElement("p");
      var a = document.createElement("a");
      a.href = item.href;
      a.textContent = item.text;
      p.appendChild(a);
      add(p);
    });
  }

  var commands = {
    help: function () {
      line(data.help[0]);
      data.help.slice(1).forEach(function (pair) {
        var p = document.createElement("p");
        p.className = "terminal-help";
        var name = document.createElement("span");
        name.className = "terminal-command";
        name.textContent = pair[0];
        p.appendChild(name);
        p.appendChild(document.createTextNode(pair[1]));
        add(p);
      });
    },
    whoami: function () { data.whoami.forEach(function (text) { line(text); }); },
    about: function () { data.about.forEach(function (text) { line(text); }); },
    skills: function () { data.skills.forEach(function (text) { line(text); }); },
    projects: function () { links(data.projects); },
    contact: function () { links(data.contact); },
    goals: function () { data.goals.forEach(function (text) { line(text); }); },
    lang: function (args) {
      var target = data.languages[(args[0] || "").toLowerCase()];
      if (!target) {
        line(data.langUsage, "terminal-error");
        return;
      }
      line(data.opening.replace("{name}", target.name));
      window.location.href = target.href;
    },
    clear: function () { output.textContent = ""; }
  };

  function run(raw) {
    var text = raw.trim();
    if (!text) return;
    echo(text);
    var parts = text.split(/\s+/);
    var name = parts[0].toLowerCase();
    if (Object.prototype.hasOwnProperty.call(commands, name)) {
      commands[name](parts.slice(1));
    } else {
      line(data.notFound.replace("{cmd}", parts[0]), "terminal-error");
    }
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var value = input.value;
    if (value.trim()) {
      history.push(value.trim());
      position = history.length;
    }
    input.value = "";
    run(value);
  });

  input.addEventListener("keydown", function (event) {
    if (event.key === "ArrowUp" && history.length) {
      event.preventDefault();
      position = Math.max(0, position - 1);
      input.value = history[position];
    } else if (event.key === "ArrowDown" && history.length) {
      event.preventDefault();
      position = Math.min(history.length, position + 1);
      input.value = position < history.length ? history[position] : "";
    }
  });

  if (chips) {
    chips.addEventListener("click", function (event) {
      var button = event.target.closest("button[data-command]");
      if (button) run(button.getAttribute("data-command"));
    });
    chips.hidden = false;
  }

  // Clicking the terminal window focuses the input (not when selecting text or using a link)
  body.addEventListener("click", function (event) {
    if (!event.target.closest("a") && !String(window.getSelection())) input.focus({ preventScroll: true });
  });

  form.hidden = false;
  greeting.hidden = false;
  if (window.SiteMotion) window.SiteMotion.type(greeting, 22);
}());
