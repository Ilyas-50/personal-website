// Progressive enhancement for all pages: sections fade in when they scroll into view,
// the role line is typed, skill tags appear one by one. Without JavaScript, or with
// prefers-reduced-motion, everything is shown at once and nothing moves.
(function () {
  "use strict";
  var root = document.documentElement;
  var reduce = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  root.classList.add("js");

  // Types the text of an element. The full text stays available to screen readers and
  // keeps its space (an invisible copy), so nothing shifts while the letters appear.
  function type(element, speed, done) {
    var text = element.textContent;
    if (reduce || !text) {
      if (done) done();
      return;
    }
    var hidden = document.createElement("span");
    hidden.className = "visually-hidden";
    hidden.textContent = text;
    var stack = document.createElement("span");
    stack.className = "type-stack";
    stack.setAttribute("aria-hidden", "true");
    var ghost = document.createElement("span");
    ghost.className = "type-ghost";
    ghost.textContent = text;
    var live = document.createElement("span");
    live.className = "type-live typing";
    stack.appendChild(ghost);
    stack.appendChild(live);
    element.textContent = "";
    element.appendChild(hidden);
    element.appendChild(stack);
    var letters = Array.from(text);
    var shown = 0;
    (function next() {
      live.textContent = letters.slice(0, ++shown).join("");
      if (shown < letters.length) {
        window.setTimeout(next, speed);
      } else {
        live.classList.remove("typing");
        if (done) done();
      }
    }());
  }
  window.SiteMotion = { reduce: reduce, type: type };

  // Index for staggered tags
  Array.prototype.forEach.call(document.querySelectorAll(".chips"), function (list) {
    Array.prototype.forEach.call(list.children, function (item, index) {
      item.style.setProperty("--i", String(index));
    });
  });

  var role = document.querySelector(".hero .role");
  if (role) type(role, 35);

  if (reduce || !("IntersectionObserver" in window)) return;
  var targets = document.querySelectorAll("main .card, main .reveal");
  Array.prototype.forEach.call(targets, function (target) { target.classList.add("reveal"); });
  root.classList.add("motion");
  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
  Array.prototype.forEach.call(targets, function (target) { observer.observe(target); });
}());
