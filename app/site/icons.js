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
    pulse: ["M3 12h4l3-8 4 16 3-8h4"],
    drop: ["M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"],
    cloud: ["M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 20 11a3.5 3.5 0 0 1-1 7z"],
    bolt: ["M13 2L4 14h7l-1 8 9-12h-7z"],
    bug: ["M8 8a4 4 0 0 1 8 0v6a4 4 0 0 1-8 0z", "M4 10h4", "M16 10h4", "M4 18l4-2", "M20 18l-4-2", "M12 4V2"],
    wind: ["M3 8h11a3 3 0 1 0-3-3", "M3 12h16a3 3 0 1 1-3 3", "M3 16h8"],
    flame: ["M12 2s5 4.5 5 9.5a5 5 0 0 1-10 0c0-2 1-3.5 2-4.5 0 2 1 3 2 3 0-3 1-5 1-8z"],
    sun: ["M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z", "M12 2v2", "M12 20v2", "M4.9 4.9l1.4 1.4", "M17.7 17.7l1.4 1.4", "M2 12h2", "M20 12h2", "M4.9 19.1l1.4-1.4", "M17.7 6.3l1.4-1.4"],
    moon: ["M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"],
    smile: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "M8 14s1.5 2 4 2 4-2 4-2", "M9 9.5v.01", "M15 9.5v.01"],
    thyroid: ["M12 3v4", "M7 8c-3 0-4 3-4 5s1 5 4 5c2 0 3-2 3-4V8z", "M17 8c3 0 4 3 4 5s-1 5-4 5c-2 0-3-2-3-4V8z"],
    bone: ["M7 4a2.5 2.5 0 0 0-2 4 2.5 2.5 0 0 0 3 3.5l5.5 5.5A2.5 2.5 0 0 0 17 20a2.5 2.5 0 0 0 2-4 2.5 2.5 0 0 0-3-3.5L10.5 7A2.5 2.5 0 0 0 7 4z"],
    mic: ["M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z", "M5 11a7 7 0 0 0 14 0", "M12 18v3"],
    speaker: ["M4 9v6h4l5 4V5L8 9z", "M16.5 8.5a5 5 0 0 1 0 7", "M19 6a8.5 8.5 0 0 1 0 12"],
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
