/* Adds the emergency bar above the page and a footer below it, so every page looks like one site. */
(function () {
  "use strict";
  if (window.__shell) return; window.__shell = true;
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  var bar = el("div", "lc-sos"); bar.setAttribute("role", "note");
  bar.appendChild(document.createTextNode("Emergency? Call 911. "));
  bar.appendChild(el("span", "", "Poison Control (US): 1-800-222-1222. Crisis line: call or text 988. This site is not medical advice."));
  document.body.insertBefore(bar, document.body.firstChild);
  var f = el("footer", "lc-foot"), inn = el("div", "in");
  var c1 = el("div"); c1.appendChild(el("h4", "", "Label Check"));
  c1.appendChild(el("p", "", "Plain-word answers about prescription medicines, taken from official FDA drug labels. Every answer shows its proof."));
  c1.appendChild(el("p", "", "It does not diagnose, prescribe or replace a pharmacist or doctor."));
  var c2 = el("div"); c2.appendChild(el("h4", "", "Explore"));
  [["Home", "index.html"], ["Find a medicine", "ask.html"], ["Check medicines together", "check.html"], ["Results and honesty", "results.html"], ["Coverage", "coverage.html"]].forEach(function (l) { var a = el("a", "", l[0]); a.href = l[1]; c2.appendChild(a); });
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
  /* Inner pages: lift the page title (and its first line of text) into a coloured banner under the header. */
  (function () {
    if (document.querySelector(".hero")) { document.body.classList.add("lc-home"); return; }
    var h1 = document.querySelector("h1"); if (!h1) return;
    var KICK = { "ask.html": "Find a medicine", "check.html": "Check together", "results.html": "Honest results", "coverage.html": "What the answers come from" };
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
})();
