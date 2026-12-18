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
})();
