/* Adds the emergency bar above the page and a footer below it, so every page looks like one site. */
(function () {
  "use strict";
  if (/[?&]embed=1/.test(location.search)) return;
  if (window.__shell) return; window.__shell = true;
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  var bar = { nextSibling: document.body.firstChild }; // the red emergency strip was removed; the numbers stay in the footer and the chat helper
  var f = el("footer", "lc-foot"), inn = el("div", "in");
  var c1 = el("div"); c1.appendChild(el("h4", "", "Label Check"));
  c1.appendChild(el("p", "", "Plain-word answers about prescription medicines, taken from official FDA drug labels. Every answer shows its proof."));
  c1.appendChild(el("p", "", "It does not diagnose, prescribe or replace a pharmacist or doctor."));
  var c2 = el("div"); c2.appendChild(el("h4", "", "Explore"));
  [["Home", "index.html"], ["Find a medicine", "ask.html"], ["My medicines", "mine.html"], ["Check medicines together", "check.html"], ["Body map", "body.html"], ["Pill planner", "plan.html"], ["For reviewers: results", "results.html"], ["For reviewers: coverage", "coverage.html"]].forEach(function (l) { var a = el("a", "", l[0]); a.href = l[1]; c2.appendChild(a); });
  var c3 = el("div"); c3.appendChild(el("h4", "", "Need help now?"));
  var p = el("p"); p.appendChild(document.createTextNode("Emergency: ")); p.appendChild(el("span", "num", "911")); c3.appendChild(p);
  p = el("p"); p.appendChild(document.createTextNode("Poison Control: ")); p.appendChild(el("span", "num", "1-800-222-1222")); c3.appendChild(p);
  p = el("p"); p.appendChild(document.createTextNode("Crisis line: ")); p.appendChild(el("span", "num", "988")); c3.appendChild(p);
  var fine = el("div", "fine"); fine.appendChild(document.createTextNode("Source: "));
  var a = el("a", "", "openFDA drug labels"); a.href = "https://open.fda.gov/apis/drug/label/"; a.rel = "noopener noreferrer"; a.style.display = "inline"; fine.appendChild(a);
  fine.appendChild(document.createTextNode(", December 2026. Answers are written by a small AI model and checked by computer; they can be wrong or incomplete. Always read the official label and ask a pharmacist."));
  inn.appendChild(c1); inn.appendChild(c2); inn.appendChild(c3); inn.appendChild(fine); f.appendChild(inn); document.body.appendChild(f);
  /* Pages with only a plain link row get the same sticky header as the others. */
  (function () {
    if (document.querySelector(".top")) return; var old = document.querySelector("nav.nav"); if (!old) return;
    var top = el("div", "top"), w = el("div", "wrap"), nav = el("nav", "nav"); nav.setAttribute("aria-label", "Pages");
    var logo = el("a", "logo"); logo.href = "index.html"; logo.appendChild(el("span", "mark", "+")); logo.appendChild(document.createTextNode("Label Check")); nav.appendChild(logo);
    Array.prototype.forEach.call(old.querySelectorAll("a"), function (a) { nav.appendChild(a); });
    var cta = el("button", "cta", "Chat with us"); cta.type = "button"; cta.addEventListener("click", function () { if (window.LabelChat) window.LabelChat.open(); }); nav.appendChild(cta);
    w.appendChild(nav); top.appendChild(w); old.parentNode.removeChild(old); document.body.insertBefore(top, bar.nextSibling);
  })();

  /* One menu everywhere: the things a visitor uses first, with the evidence pages tucked under "For reviewers". */
  (function () {
    var nav = document.querySelector(".top nav.nav"); if (!nav) return;
    var page = location.pathname.split("/").pop() || "index.html", cta = nav.querySelector("button.cta"), logo = nav.querySelector(".logo");
    Array.prototype.forEach.call(nav.querySelectorAll("a"), function (a) { if (a !== logo) nav.removeChild(a); });
    [["Home", "index.html"], ["Find a medicine", "ask.html"], ["My medicines", "mine.html"], ["Body map", "body.html"], ["For reviewers", "results.html"]].forEach(function (l) {
      var a = el("a", "", l[1] === "results.html" ? "For reviewers" : l[0]); a.href = l[1]; if (page === l[1] || (l[1] === "results.html" && page === "coverage.html")) a.setAttribute("aria-current", "page"); if (l[1] === "results.html") a.className = "rev"; nav.insertBefore(a, cta || null);
    });
  })();
  /* Inner pages: lift the page title (and its first line of text) into a coloured banner under the header. */
  (function () {
    if (document.querySelector(".hero")) { document.body.classList.add("lc-home"); return; }
    var h1 = document.querySelector("h1"); if (!h1) return;
    var KICK = { "ask.html": "Find a medicine", "body.html": "Body map", "plan.html": "Pill planner", "mine.html": "My medicines", "check.html": "Check together", "results.html": "For reviewers", "coverage.html": "For reviewers" };
    var page = (location.pathname.split("/").pop() || "index.html"), band = el("div", "lc-band"), inn = el("div", "in");
    var k = el("div", "kick", KICK[page] || "Label Check"); inn.appendChild(k);
    var nx = h1.nextElementSibling, sub = nx && nx.tagName === "P" && /lead|sub/.test(nx.className) ? nx : null;
    inn.appendChild(h1); if (sub) inn.appendChild(sub);
    inn.insertAdjacentHTML("beforeend", '<svg class="lc-beat" viewBox="0 0 300 40" aria-hidden="true"><path d="M0 20h90l12-16 16 34 14-26 10 8h158"/></svg>');
    band.appendChild(inn);
    var top = document.querySelector(".top"); if (top && top.parentNode === document.body) top.parentNode.insertBefore(band, top.nextSibling); else document.body.insertBefore(band, bar.nextSibling);
  })();
  /* Gentle fade-in as cards scroll into view. */
  (function () {
    if (!("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }); }, { threshold: 0.05 });
    Array.prototype.forEach.call(document.querySelectorAll("section.card, .banner, .safe"), function (n) { var r = n.getBoundingClientRect(); if (r.top < innerHeight) return; n.classList.add("lc-rv"); io.observe(n); });
  })();
  /* 3D tilt: cards lean toward the pointer. */
  (function () {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches || !matchMedia("(hover: hover)").matches) return;
    document.addEventListener("pointermove", function (e) {
      var t = e.target.closest && e.target.closest(".svc, .tile, .hn, .bg, .ans, .tilt3d"); if (window.__tiltEl && window.__tiltEl !== t) { window.__tiltEl.style.transform = ""; window.__tiltEl = null; }
      if (!t) return; var r = t.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      t.style.transform = "perspective(800px) rotateX(" + (-y * 9).toFixed(2) + "deg) rotateY(" + (x * 11).toFixed(2) + "deg) translateY(-4px)"; window.__tiltEl = t;
    });
    document.addEventListener("pointerleave", function () { if (window.__tiltEl) { window.__tiltEl.style.transform = ""; window.__tiltEl = null; } }, true);
  })();

  /* App feel on phones: a bottom tab bar, and install/offline support through a service worker. */
  (function () {
    if ("serviceWorker" in navigator && location.protocol.indexOf("http") === 0) navigator.serviceWorker.register("sw.js").catch(function () {});
    var page = location.pathname.split("/").pop() || "index.html";
    var I = { home: "M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z", find: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.35-4.35", mine: "M5 3h14v18l-7-4-7 4z", body: "M12 3a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM6 21v-8l-2-3h16l-2 3v8M9 21v-5M15 21v-5", chat: "M21 12a8 8 0 0 1-11.5 7.2L4 21l1.8-5A8 8 0 1 1 21 12z" };
    var tabs = [["Home", "index.html", "home"], ["Find", "ask.html", "find"], ["My meds", "mine.html", "mine"], ["Body", "body.html", "body"], ["Chat", "", "chat"]];
    var nav = el("nav", "lc-tabs"); nav.setAttribute("aria-label", "App menu");
    tabs.forEach(function (t) {
      var a = el(t[1] ? "a" : "button", "lc-tab" + (t[1] === page ? " on" : "")); if (t[1]) a.href = t[1]; else { a.type = "button"; a.addEventListener("click", function () { if (window.LabelChat) window.LabelChat.open(); }); }
      var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("width", "24"); svg.setAttribute("height", "24"); svg.setAttribute("fill", "none"); svg.setAttribute("stroke", "currentColor"); svg.setAttribute("stroke-width", "1.8"); svg.setAttribute("stroke-linecap", "round"); svg.setAttribute("stroke-linejoin", "round"); svg.setAttribute("aria-hidden", "true");
      var pth = document.createElementNS("http://www.w3.org/2000/svg", "path"); pth.setAttribute("d", I[t[2]]); svg.appendChild(pth); a.appendChild(svg); a.appendChild(el("span", "", t[0])); nav.appendChild(a);
    });
    document.body.appendChild(nav);
  })();
})();
