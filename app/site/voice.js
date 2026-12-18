/* Voice for the site. Speaking uses the browser's own voices (nothing is sent anywhere).
   Listening uses the browser's speech service (Chrome: Google, Edge: Microsoft), so it asks permission first and only after a click. */
(function (root) {
  "use strict";
  var synth = root.speechSynthesis, SR = root.SpeechRecognition || root.webkitSpeechRecognition, current = null, voiceName = null;
  function clean(t) { return String(t).replace(/\s*\[[\d,\s]+\]/g, "").replace(/\s+/g, " ").replace(/\bmg\b/gi, "milligrams").replace(/\bmcg\b/gi, "micrograms").replace(/\bMAOIs?\b/g, "M A O inhibitors").trim().slice(0, 900); }
  // Prefer an American (en-US) female voice. Which voices exist depends on the device and browser, so this is a ranked guess by name.
  var FEMALE = ["aria", "jenny", "michelle", "ana", "emma", "ava", "zira", "samantha", "allison", "ava", "susan", "joanna", "salli", "kendra", "kimberly", "google us english", "female"];
  var MALE = /\b(david|mark|guy|ryan|eric|roger|steffan|christopher|brian|andrew|alex|fred|daniel|tom|male)\b/i;
  function pick() {
    if (!synth) return null; var vs = synth.getVoices().filter(function (v) { return /^en(-|_)US$/i.test(v.lang) || /^en_US/i.test(v.lang); });
    if (!vs.length) vs = synth.getVoices().filter(function (v) { return /^en(-|_|$)/i.test(v.lang); });
    var cands = vs.filter(function (v) { return !MALE.test(v.name); });
    function rank(v) { var n = v.name.toLowerCase(), r = 100; FEMALE.forEach(function (f, i) { if (n.indexOf(f) >= 0 && i < r) r = i; }); if (/natural|online/.test(n)) r -= 50; return r; }
    cands.sort(function (x, y) { return rank(x) - rank(y); });
    return cands[0] || vs[0] || null;
  }
  function voiceLabel() { var v = pick(); return v ? v.name.replace(/^Microsoft\s+/, "") : ""; }
  function stop() { if (synth) synth.cancel(); if (current) { var c = current; current = null; if (c.onstop) c.onstop(); } }
  function speak(text, hooks) {
    if (!synth) return false; stop();
    var u = new SpeechSynthesisUtterance(clean(text)), v = pick(); if (v) u.voice = v; u.lang = v ? v.lang : "en-US"; u.rate = 0.98; u.pitch = 1.05;
    hooks = hooks || {}; current = hooks;
    u.onend = function () { if (current === hooks) { current = null; if (hooks.onend) hooks.onend(); } };
    u.onerror = function () { if (current === hooks) { current = null; if (hooks.onend) hooks.onend(); } };
    synth.speak(u); if (hooks.onstart) hooks.onstart(); return true;
  }
  function allowed() { try { return localStorage.getItem("lc_mic_ok") === "1"; } catch (e) { return false; } }
  function listen(onText, onState) {
    if (!SR) return false;
    if (!allowed()) {
      if (!root.confirm("To hear you, your browser sends your voice to its speech service (Chrome uses Google, Edge uses Microsoft). This site does not record or keep it. Turn the microphone on?")) return false;
      try { localStorage.setItem("lc_mic_ok", "1"); } catch (e) {}
    }
    var r = new SR(); r.lang = "en-US"; r.interimResults = true; r.maxAlternatives = 1; var final = "";
    r.onstart = function () { onState && onState("listening"); };
    r.onresult = function (e) { var t = ""; for (var i = e.resultIndex; i < e.results.length; i++) t += e.results[i][0].transcript; if (e.results[e.results.length - 1].isFinal) final = t; onText(t, e.results[e.results.length - 1].isFinal); };
    r.onerror = function (e) { onState && onState("error", e.error); };
    r.onend = function () { onState && onState("done", final); };
    try { r.start(); } catch (e) { onState && onState("error", "busy"); }
    return r;
  }
  if (synth && synth.addEventListener) synth.addEventListener("voiceschanged", function () {});
  root.Voice = { canSpeak: !!synth, canListen: !!SR, speak: speak, stop: stop, listen: listen, clean: clean, voiceName: voiceLabel };
})(typeof self !== "undefined" ? self : this);
