// Simulated pipeline run on the devops-api card (CHG-02). A demo animation, labelled
// as such: the built stages light up one after another; deploy is planned, so it is
// never shown as passing. Without JavaScript the stages are shown as a static row.
(function () {
  "use strict";
  var demo = document.querySelector("[data-pipeline-demo]");
  var source = document.getElementById("pipeline-data");
  if (!demo || !source) return;
  var data = JSON.parse(source.textContent);
  var button = demo.querySelector("[data-run]");
  var log = demo.querySelector(".pipeline-log");
  var stages = Array.prototype.slice.call(document.querySelectorAll(".pipeline .stage:not(.stage-planned)"));
  var reduce = !!(window.SiteMotion && window.SiteMotion.reduce);
  var step = reduce ? 250 : 750;
  var running = false;

  stages.forEach(function (stage) {
    var indicator = document.createElement("span");
    indicator.className = "stage-indicator";
    var state = document.createElement("span");
    state.className = "visually-hidden stage-state";
    indicator.appendChild(state);
    stage.appendChild(indicator);
  });

  function setState(stage, name) {
    stage.classList.remove("is-running", "is-passed");
    var state = stage.querySelector(".stage-state");
    state.textContent = name ? data[name] : "";
    if (name) stage.classList.add(name === "running" ? "is-running" : "is-passed");
  }

  function logLine(text, className) {
    var item = document.createElement("li");
    if (className) item.className = className;
    item.textContent = text;
    log.appendChild(item);
  }

  function run() {
    if (running) return;
    running = true;
    button.setAttribute("aria-disabled", "true");
    log.textContent = "";
    stages.forEach(function (stage) { setState(stage, null); });
    var index = 0;
    (function next() {
      if (index > 0) {
        setState(stages[index - 1], "passed");
        logLine(data.logs[index - 1], "log-passed");
      }
      if (index < stages.length) {
        setState(stages[index], "running");
        index += 1;
        window.setTimeout(next, step);
        return;
      }
      logLine(data.logs[stages.length], "log-skipped");  // deploy: planned, skipped
      button.textContent = data.again;
      button.removeAttribute("aria-disabled");
      running = false;
    }());
  }

  button.addEventListener("click", run);
  demo.hidden = false;
}());
