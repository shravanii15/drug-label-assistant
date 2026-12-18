/* A small set of line icons, drawn here so the site needs no image files or network. */
(function (root) {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var PATHS = {
    pill: ["M10.5 20.5a5 5 0 0 1-7-7l10-10a5 5 0 0 1 7 7z", "M8.5 8.5l7 7"],
    search: ["M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14z", "M21 21l-4.35-4.35"],
    shield: ["M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z", "M9 12l2 2 4-4"],
    file: ["M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z", "M14 3v5h5", "M9 13h6", "M9 17h6"],
    heart: ["M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21l7.8-7.5 1-1.1a5.5 5.5 0 0 0 0-7.8z"],
    clock: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "M12 7v5l3 2"],
    ban: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "M5.6 5.6l12.8 12.8"],
    warn: ["M12 3l10 18H2z", "M12 10v4", "M12 17.5v.01"],
    check: ["M5 12l4 4 10-10"],
    help: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7", "M12 17v.01"],
    arrow: ["M5 12h14", "M13 6l6 6-6 6"],
    eye: ["M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z", "M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"]
  };
  function make(name, size) {
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("width", size || 24); svg.setAttribute("height", size || 24);
    svg.setAttribute("fill", "none"); svg.setAttribute("stroke", "currentColor"); svg.setAttribute("stroke-width", "2");
    svg.setAttribute("stroke-linecap", "round"); svg.setAttribute("stroke-linejoin", "round"); svg.setAttribute("aria-hidden", "true");
    (PATHS[name] || []).forEach(function (d) { var p = document.createElementNS(NS, "path"); p.setAttribute("d", d); svg.appendChild(p); });
    return svg;
  }
  // <span data-icon="pill" data-size="28"></span> becomes an icon.
  function fill() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-icon]"), function (n) {
      if (!n.firstChild) n.appendChild(make(n.getAttribute("data-icon"), n.getAttribute("data-size")));
    });
  }
  root.Icons = { make: make, fill: fill };
})(typeof self !== "undefined" ? self : this);
