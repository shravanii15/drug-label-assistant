/* Small two-tone illustrations drawn in code (no image files). They use currentColor, so they take the colour of the card they sit in. */
(function (root) {
  "use strict";
  var A = 'fill="currentColor" fill-opacity=".16"', S = 'fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"';
  var S25 = S.replace('stroke-width="3"', 'stroke-width="2.5"'), S4 = S.replace('stroke-width="3"', 'stroke-width="4"');
  var ART = {
    // A pill bottle with a label, a check mark and a loose capsule.
    bottle: '<rect x="22" y="8" width="38" height="14" rx="4" ' + A + '/><rect x="22" y="8" width="38" height="14" rx="4" ' + S + '/>' +
      '<path d="M26 22h30v8c0 2 3 4 3 8v40a6 6 0 0 1-6 6H29a6 6 0 0 1-6-6V38c0-4 3-6 3-8z" ' + A + '/><path d="M26 22h30v8c0 2 3 4 3 8v40a6 6 0 0 1-6 6H29a6 6 0 0 1-6-6V38c0-4 3-6 3-8z" ' + S + '/>' +
      '<rect x="29" y="44" width="24" height="26" rx="3" fill="#fff"/><rect x="29" y="44" width="24" height="26" rx="3" ' + S25 + '/>' +
      '<path d="M34 52l4 4 8-9" ' + S + '/><path d="M33 63h16" ' + S25 + '/>' +
      '<g transform="rotate(-35 78 78)"><rect x="66" y="70" width="24" height="12" rx="6" ' + A + '/><rect x="66" y="70" width="24" height="12" rx="6" ' + S25 + '/><path d="M78 70v12" ' + S25 + '/></g>',
    // What it is for: a heart with a pulse line.
    use: '<path d="M48 82C20 62 12 46 12 34a16 16 0 0 1 28-10l8 9 8-9a16 16 0 0 1 28 10c0 12-8 28-36 48z" ' + A + '/><path d="M48 82C20 62 12 46 12 34a16 16 0 0 1 28-10l8 9 8-9a16 16 0 0 1 28 10c0 12-8 28-36 48z" ' + S + '/>' +
      '<path d="M22 46h14l6-12 8 22 6-10h14" ' + S + '/>',
    // How much to take: a clock with a capsule.
    dose: '<circle cx="46" cy="46" r="32" ' + A + '/><circle cx="46" cy="46" r="32" ' + S + '/><path d="M46 26v20l13 8" ' + S + '/>' +
      '<g transform="rotate(-40 74 74)"><rect x="60" y="66" width="28" height="16" rx="8" fill="#fff"/><rect x="60" y="66" width="28" height="16" rx="8" ' + S25 + '/><path d="M74 66v16" ' + S25 + '/><path d="M60 74a8 8 0 0 1 8-8h6v16h-6a8 8 0 0 1-8-8z" fill="currentColor" fill-opacity=".3"/></g>',
    // Who should not take it: a person inside a crossed circle.
    avoid: '<circle cx="48" cy="48" r="34" ' + A + '/><circle cx="48" cy="48" r="34" ' + S + '/>' +
      '<circle cx="48" cy="36" r="9" ' + S + '/><path d="M30 68c2-12 10-18 18-18s16 6 18 18" ' + S + '/><path d="M24 72L72 24" ' + S4 + '/>',
    // What not to mix it with: two capsules and a warning sign.
    mix: '<g transform="rotate(-30 36 56)"><rect x="8" y="46" width="52" height="20" rx="10" ' + A + '/><rect x="8" y="46" width="52" height="20" rx="10" ' + S + '/><path d="M34 46v20" ' + S + '/></g>' +
      '<g transform="rotate(25 58 36)"><rect x="34" y="26" width="48" height="18" rx="9" fill="#fff"/><rect x="34" y="26" width="48" height="18" rx="9" ' + S + '/><path d="M58 26v18" ' + S + '/></g>' +
      '<path d="M76 56l16 28H60z" fill="#fff"/><path d="M76 56l16 28H60z" ' + S25 + '/><path d="M76 66v9" ' + S25 + '/><circle cx="76" cy="80" r="1.6" fill="currentColor"/>'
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
