/* Small two-tone illustrations drawn in code (no image files). They use currentColor, so they take the colour of the card they sit in. */
(function (root) {
  "use strict";
  // Thin single-weight line icons (same stroke everywhere), drawn on a 96 grid.
  var S = 'fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"';
  var ART = {
    // Pill bottle with a cross label.
    bottle: '<rect x="24" y="12" width="48" height="14" rx="4" ' + S + '/><path d="M28 26h40v8l4 6v40a6 6 0 0 1-6 6H30a6 6 0 0 1-6-6V40l4-6z" ' + S + '/><path d="M48 46v20M38 56h20" ' + S + '/>',
    // What it is for: a heart with a pulse line.
    use: '<path d="M48 80C22 62 14 48 14 36a16 16 0 0 1 28-10l6 7 6-7a16 16 0 0 1 28 10c0 12-8 26-34 44z" ' + S + '/><path d="M24 46h14l5-10 8 20 5-10h12" ' + S + '/>',
    // How much to take: a clock.
    dose: '<circle cx="48" cy="48" r="32" ' + S + '/><path d="M48 28v20l13 8" ' + S + '/><path d="M48 12v4M48 80v4M12 48h4M80 48h4" ' + S + '/>',
    // Who should not take it: a person in a crossed circle.
    avoid: '<circle cx="48" cy="48" r="34" ' + S + '/><circle cx="48" cy="38" r="8" ' + S + '/><path d="M32 66c2-10 8-15 16-15s14 5 16 15" ' + S + '/><path d="M24 72L72 24" ' + S + '/>',
    // What not to mix it with: capsule beside a warning triangle.
    mix: '<g transform="rotate(-35 34 58)"><rect x="8" y="48" width="52" height="20" rx="10" ' + S + '/><path d="M34 48v20" ' + S + '/></g><path d="M68 34l20 34H48z" ' + S + '/><path d="M68 46v10" ' + S + '/><circle cx="68" cy="62" r="1.4" fill="currentColor"/>'
  };
  function svg(name, size) { return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="' + size + '" height="' + size + '" aria-hidden="true" focusable="false">' + (ART[name] || "") + '</svg>'; }
  function make(name, size) { var s = document.createElement("span"); s.className = "art"; s.style.display = "inline-flex"; s.innerHTML = svg(name, size || 48); return s; }
  function fill(scope) {
    Array.prototype.forEach.call((scope || document).querySelectorAll("[data-art]"), function (e) {
      if (e.getAttribute("data-art-done")) return;
      e.innerHTML = svg(e.getAttribute("data-art"), Number(e.getAttribute("data-size")) || 48); e.setAttribute("data-art-done", "1");
    });
  }
  var api = { svg: svg, make: make, fill: fill, names: Object.keys(ART) };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Art = api;
})(typeof self !== "undefined" ? self : this);
