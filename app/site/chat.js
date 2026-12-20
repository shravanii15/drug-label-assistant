/* Label Check helper: a chat window that looks things up in FDA label text. It is not an AI chatbot and never makes anything up:
   every answer is either a checked answer from the site's data or the label's own words. */
(function () {
  "use strict";
  if (/[?&]embed=1/.test(location.search)) return;
  if (window.__labelChat) return; window.__labelChat = true;
  var BASE = (function () { var s = document.currentScript; return s && s.src ? s.src.replace(/[^\/]*(\?.*)?$/, "") : ""; })();
  var CSS = ".lc-fab{position:fixed;right:18px;bottom:18px;z-index:9998;width:64px;height:64px;border:0;border-radius:50%;cursor:pointer;color:#fff;background:linear-gradient(135deg,#0b2540,#0e7c86);box-shadow:0 10px 30px rgba(15,91,176,.45);display:grid;place-items:center}" +
    ".lc-fab:hover{transform:scale(1.06)}.lc-fab:focus-visible,.lc-x:focus-visible,.lc-chip:focus-visible,.lc-send:focus-visible,.lc-in:focus-visible{outline:3px solid #14202b;outline-offset:2px}" +
    ".lc-fab::after{content:'';position:absolute;inset:-6px;border-radius:50%;border:2px solid rgba(18,179,168,.5);animation:lcp 2.2s ease-out infinite}@keyframes lcp{from{transform:scale(.85);opacity:1}to{transform:scale(1.35);opacity:0}}" +
    ".lc-tip{position:fixed;right:92px;bottom:30px;z-index:9997;background:#fff;color:#14202b;border-radius:14px 14px 4px 14px;padding:9px 14px;font:600 .9rem system-ui,sans-serif;box-shadow:0 8px 24px rgba(20,32,43,.2);animation:lcin .5s both .8s}" +
    ".lc-panel{position:fixed;right:18px;bottom:96px;z-index:9999;width:392px;max-width:calc(100vw - 24px);height:600px;max-height:calc(100vh - 116px);background:#fff;border-radius:20px;box-shadow:0 24px 70px rgba(10,20,50,.35);display:none;flex-direction:column;overflow:hidden;font:15px/1.5 system-ui,-apple-system,'Segoe UI',sans-serif;color:#14202b;border:1px solid rgba(20,32,43,.1)}" +
    ".lc-panel.open{display:flex;animation:lcin .25s both}@keyframes lcin{from{opacity:0;transform:translateY(12px) scale(.98)}to{opacity:1;transform:none}}" +
    ".lc-head{display:flex;align-items:center;gap:10px;padding:12px 14px;color:#fff;background:linear-gradient(135deg,#0b2540,#0e7c86)}" +
    ".lc-av{width:40px;height:40px;border-radius:50%;background:#fff;display:grid;place-items:center;color:#0b2540;flex:0 0 40px}.lc-head b{display:block;line-height:1.2}.lc-head small{opacity:.9;font-size:.78rem}" +
    ".lc-x{margin-left:auto;border:0;background:rgba(255,255,255,.2);color:#fff;width:32px;height:32px;border-radius:50%;cursor:pointer;font-size:1.1rem}" +
    ".lc-msgs{flex:1 1 auto;overflow:auto;padding:14px;background:#f4f7fb;display:flex;flex-direction:column;gap:10px}" +
    ".lc-b{max-width:88%;padding:10px 13px;border-radius:16px;animation:lcin .25s both;overflow-wrap:anywhere}.lc-b.bot{background:#fff;border:1px solid rgba(20,32,43,.08);border-bottom-left-radius:4px;align-self:flex-start}" +
    ".lc-b.me{background:#0b2540;color:#fff;border-bottom-right-radius:4px;align-self:flex-end}.lc-b p{margin:0 0 6px}.lc-b p:last-child{margin:0}" +
    ".lc-b.wide{max-width:96%;width:96%}.lc-dots{display:inline-flex;gap:4px;padding:4px 2px}.lc-dots i{width:7px;height:7px;border-radius:50%;background:#8aa0bb;animation:lcd 1s infinite}.lc-dots i:nth-child(2){animation-delay:.15s}.lc-dots i:nth-child(3){animation-delay:.3s}@keyframes lcd{0%,60%,100%{transform:none;opacity:.5}30%{transform:translateY(-5px);opacity:1}}" +
    ".lc-card{border-radius:12px;padding:10px 12px;margin:6px 0 0;border-left:5px solid}.lc-card h4{margin:0 0 4px;font-size:.78rem;letter-spacing:.08em;text-transform:uppercase}" +
    ".lc-card.use{background:#eaf3fe;border-color:#0b2540;color:#0b2540}.lc-card.dose{background:#e7f6ee;border-color:#1b7a4b;color:#1b7a4b}.lc-card.avoid{background:#fdecea;border-color:#b3261e;color:#b3261e}.lc-card.mix{background:#fff3dd;border-color:#a35a00;color:#a35a00}.lc-card.sos{background:#fdecea;border-color:#b3261e;color:#7a140e}" +
    ".lc-card p{color:#14202b;margin:0 0 4px}.lc-card details{margin-top:4px;color:#51606d;font-size:.86rem}.lc-card summary{cursor:pointer;font-weight:600}.lc-card .q{margin:6px 0 0;padding:6px 8px;background:rgba(255,255,255,.7);border-radius:6px;white-space:pre-wrap;color:#14202b}" +
    ".lc-ok{display:inline-block;font-size:.76rem;font-weight:700;color:#1b7a4b;margin-top:4px}.lc-link{font-weight:700;font-size:.88rem}" +
    ".lc-chips{display:flex;gap:8px;flex-wrap:wrap;padding:8px 12px;background:#f4f7fb;border-top:1px solid rgba(20,32,43,.06)}.lc-chip{font:inherit;font-size:.84rem;border:1px solid #c9d6e6;background:#fff;color:#14202b;border-radius:999px;padding:5px 11px;cursor:pointer}.lc-chip:hover{border-color:#0b2540;background:#eef5fd}" +
    ".lc-form{display:flex;gap:8px;padding:10px 12px;border-top:1px solid rgba(20,32,43,.08);background:#fff}.lc-in{flex:1;min-width:0;font:inherit;border:2px solid #b7c6d9;border-radius:12px;padding:9px 12px}.lc-send{border:0;border-radius:12px;background:#0b2540;color:#fff;font-weight:800;padding:0 16px;cursor:pointer}" +
    ".lc-note{font-size:.74rem;color:#51606d;text-align:center;padding:0 10px 8px;background:#fff}.lc-pick{display:block;width:100%;text-align:left;font:inherit;background:#fff;border:1px solid #c9d6e6;border-radius:10px;padding:7px 10px;margin:5px 0 0;cursor:pointer}.lc-pick:hover{border-color:#0b2540;background:#eef5fd}.lc-pick b{text-transform:capitalize}.lc-pick span{color:#0b2540;font-size:.84rem;display:block}" +
    "@media(max-width:520px){.lc-panel{right:8px;left:8px;width:auto;bottom:88px;height:calc(100vh - 104px)}.lc-tip{display:none}}@media print{.lc-fab,.lc-panel,.lc-tip{display:none!important}}@media(prefers-reduced-motion:reduce){.lc-fab::after,.lc-b,.lc-panel.open,.lc-tip{animation:none!important}}";
  var st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);

  var CHAT_ICON = '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.5 7.2L4 21l1.8-5A8 8 0 1 1 21 12z"/><path d="M8 11h.01M12 11h.01M16 11h.01"/></svg>';
  var PILL_ICON = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.5 20.5a5 5 0 0 1-7-7l10-10a5 5 0 0 1 7 7z"/><path d="M8.5 8.5l7 7"/></svg>';
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }

  var fab = el("button", "lc-fab"); fab.type = "button"; fab.innerHTML = CHAT_ICON; fab.setAttribute("aria-label", "Open the Label Check helper"); fab.setAttribute("aria-expanded", "false");
  var tip = el("div", "lc-tip", "Ask me about a medicine");
  var panel = el("div", "lc-panel"); panel.setAttribute("role", "dialog"); panel.setAttribute("aria-label", "Label Check helper chat");
  var head = el("div", "lc-head"), av = el("span", "lc-av"); av.innerHTML = PILL_ICON; head.appendChild(av);
  var ht = el("div"); ht.appendChild(el("b", "", "Label Check helper")); ht.appendChild(el("small", "", "Answers only from FDA label text")); head.appendChild(ht);
  var closeBtn = el("button", "lc-x", "\u00d7"); closeBtn.type = "button"; closeBtn.setAttribute("aria-label", "Close the chat"); head.appendChild(closeBtn);
  var msgs = el("div", "lc-msgs"); msgs.setAttribute("aria-live", "polite");
  var chips = el("div", "lc-chips");
  var form = el("form", "lc-form"), input = el("input", "lc-in"); input.type = "text"; input.placeholder = "Type a medicine or a problem"; input.setAttribute("aria-label", "Your message"); input.autocomplete = "off";
  var send = el("button", "lc-send", "Send"); send.type = "submit"; form.appendChild(input); form.appendChild(send);
  var note = el("div", "lc-note", "Not medical advice. In an emergency call 911.");
  [head, msgs, chips, form, note].forEach(function (n) { panel.appendChild(n); });
  document.body.appendChild(tip); document.body.appendChild(panel); document.body.appendChild(fab);

  /* Voice: read replies aloud (off until switched on) and speak a question (asks permission first). Needs voice.js. */
  var voiceOn = false;
  (function () {
    function withVoice(cb) { if (window.Voice) return cb(); script(BASE + "voice.js?v=2").then(cb, function () {}); }
    var css = document.createElement("style"); css.textContent = ".lc-vbtn{border:0;background:rgba(255,255,255,.2);color:#fff;width:32px;height:32px;border-radius:50%;cursor:pointer;display:grid;place-items:center;margin-left:auto}.lc-vbtn.on{background:#fff;color:#0b2540}.lc-vbtn+.lc-x{margin-left:6px}.lc-mic{border:0;background:#e8f4f9;color:#074e75;width:42px;border-radius:12px;cursor:pointer;display:grid;place-items:center}.lc-mic.on{background:#ffe4e8;color:#c0182f}";
    document.head.appendChild(css);
    var SPK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7"/></svg>';
    var MIC = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z"/><path d="M5 11a7 7 0 0 0 14 0"/><path d="M12 18v3"/></svg>';
    withVoice(function () {
      if (!Voice.canSpeak && !Voice.canListen) return;
      if (Voice.canSpeak) {
        var vb = el("button", "lc-vbtn"); vb.type = "button"; vb.innerHTML = SPK; vb.setAttribute("aria-pressed", "false"); vb.setAttribute("aria-label", "Read replies aloud: off"); head.insertBefore(vb, closeBtn);
        vb.addEventListener("click", function () { voiceOn = !voiceOn; vb.classList.toggle("on", voiceOn); vb.setAttribute("aria-pressed", String(voiceOn)); vb.setAttribute("aria-label", "Read replies aloud: " + (voiceOn ? "on" : "off")); if (!voiceOn) Voice.stop(); else Voice.speak("Voice is on."); });
        new MutationObserver(function (list) {
          if (!voiceOn) return;
          list.forEach(function (m) { Array.prototype.forEach.call(m.addedNodes, function (n) {
            if (n.nodeType !== 1 || !/\bbot\b/.test(n.className) || n.querySelector(".lc-dots")) return;
            setTimeout(function () { if (voiceOn && !n.querySelector(".lc-dots")) Voice.speak((n.innerText || n.textContent || "").replace(/Read more|See the proof[^\n]*/g, "")); }, 1300);
          }); });
        }).observe(msgs, { childList: true });
      }
      if (Voice.canListen) {
        var mb = el("button", "lc-mic"); mb.type = "button"; mb.innerHTML = MIC; mb.setAttribute("aria-label", "Speak your question"); form.insertBefore(mb, send);
        var rec = null;
        mb.addEventListener("click", function () {
          if (rec) { try { rec.stop(); } catch (e) {} return; }
          var r = Voice.listen(function (t, fin) { input.value = t; if (fin) { form.requestSubmit ? form.requestSubmit() : form.dispatchEvent(new Event("submit", { cancelable: true })); } }, function (st, info) {
            if (st === "listening") mb.classList.add("on"); if (st === "done" || st === "error") { mb.classList.remove("on"); rec = null; }
          });
          rec = r || null;
        });
      }
    });
  })();

  var S = { ready: null, drugs: [], plain: {}, cards: [], byName: null, last: null, opened: false, cache: {} };
  var KIND = { use: ["use", "What it is for"], dose: ["dose", "How much to take"], avoid: ["avoid", "Who should not take it"], interactions: ["mix", "What not to mix it with"] };
  var QSEC = { use: "indications_and_usage", dose: "dosage_and_administration", avoid: "contraindications", interactions: "drug_interactions" };
  var SOS = /overdos|over dos|can'?t breathe|cannot breathe|trouble breathing|chest pain|suicid|kill myself|end my life|poison|swallowed (too|a lot)|too many (pills|tablets)|swelling of (my |the )?(face|throat|tongue)|anaphyla|passed out|unconscious|seizure right now/i;

  function script(src) { return new Promise(function (res, rej) { var s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = rej; document.head.appendChild(s); }); }
  function getJson(u) { return fetch(BASE + u).then(function (r) { if (!r.ok) throw new Error(u); return r.json(); }); }
  function ready() {
    if (S.ready) return S.ready;
    S.ready = (window.LabelSearch ? Promise.resolve() : script(BASE + "search.js?v=chat")).then(function () {
      return Promise.all([getJson("data/drugs.json"), getJson("data/plain.json").catch(function () { return {}; }), getJson("data/cards_index.json").catch(function () { return { drugs: [] }; })]);
    }).then(function (r) {
      S.drugs = r[0].drugs; S.plain = r[1]; S.cards = r[2].drugs; S.byName = [];
      S.drugs.forEach(function (d) { S.byName.push([d.drug, d]); (d.brands || []).forEach(function (b) { if (b.length >= 4) S.byName.push([b.toLowerCase(), d]); }); });
      S.byName.sort(function (a, b) { return b[0].length - a[0].length; });
    });
    return S.ready;
  }

  function scroll() { msgs.scrollTop = msgs.scrollHeight; }
  function bubble(kind, wide) { var b = el("div", "lc-b " + kind + (wide ? " wide" : "")); msgs.appendChild(b); scroll(); return b; }
  function say(text) { var b = bubble("bot"); b.appendChild(el("p", "", text)); return b; }
  function me(text) { bubble("me").appendChild(el("p", "", text)); }
  function setChips(list) { chips.textContent = ""; list.forEach(function (t) { var c = el("button", "lc-chip", t); c.type = "button"; c.addEventListener("click", function () { handle(t); }); chips.appendChild(c); }); }
  function typing(ms) {
    var b = bubble("bot"), d = el("span", "lc-dots"); d.innerHTML = "<i></i><i></i><i></i>"; b.appendChild(d);
    return new Promise(function (res) { setTimeout(function () { b.remove(); res(); }, ms || 600); });
  }
  function load(d) { if (S.cache[d.file]) return Promise.resolve(S.cache[d.file]); return getJson("data/passages/" + encodeURIComponent(d.file) + ".json").then(function (p) { return (S.cache[d.file] = p); }); }
  function loadCard(d) { if (S.cards.indexOf(d.drug) < 0) return Promise.resolve(null); return getJson("data/cards/" + encodeURIComponent(d.file) + ".json").catch(function () { return null; }); }
  function base(s) { return String(s).replace(/_tables$/, ""); }
  function nice(t, n) { t = String(t).replace(/\s+/g, " ").trim().replace(/^(\d+(\.\d+)?\s*)?(DRUG INTERACTIONS|CONTRAINDICATIONS|INDICATIONS\s*(AND|&)\s*USAGE|DOSAGE\s*(AND|&)\s*ADMINISTRATION)[:\s]*/i, ""); return t.length > n ? t.slice(0, n).replace(/\s+\S*$/, "") + "\u2026" : t; }
  function link(text, href) { var a = el("a", "lc-link", text); a.href = BASE + href; return a; }

  function findDrugsIn(text) {
    var t = " " + text.toLowerCase().replace(/[^a-z0-9 ]+/g, " ") + " ", found = [], seen = {};
    S.byName.forEach(function (p) { if (t.indexOf(" " + p[0] + " ") >= 0 && !seen[p[1].drug]) { seen[p[1].drug] = 1; found.push({ d: p[1], at: t.indexOf(" " + p[0] + " ") }); } });
    found.sort(function (a, b) { return a.at - b.at; }); return found.map(function (f) { return f.d; });
  }
  function topicOf(t) {
    if (/\b(with|together|mix|combine|interact|and)\b/.test(t) && /\b(take|taking|mix|together|interact|combine|with)\b/.test(t)) return "pair";
    if (/interact|mix|together|alcohol|combine|safe with/.test(t)) return "interactions";
    if (/dose|dosage|how much|how many|how often|how (do|should) i take|when (do|should) i take|per day|daily|mg/.test(t)) return "dose";
    if (/avoid|should not|shouldn'?t|not take|who can'?t|contraindic|allerg|pregnan|kidney|liver|who should/.test(t)) return "avoid";
    if (/what is|what'?s|used for|\buse\b|treat|for what|why|good for|help with|\bfor\b/.test(t)) return "use";
    return null;
  }

  function answerCard(d, qid, card, pass) {
    var k = KIND[qid], c = el("div", "lc-card " + k[0]); c.appendChild(el("h4", "", k[1]));
    var a = card && card.answers.filter(function (x) { return x.qid === qid && x.state === "answer"; })[0];
    if (pass.x && pass.x[qid]) {
      c.appendChild(el("p", "", pass.x[qid]));
      c.appendChild(el("span", "lc-ok", "Sentences copied from the FDA label"));
      var det0 = el("details"); det0.appendChild(el("summary", "", "Read the whole section")); pass.passages.filter(function (p) { return base(p.s) === QSEC[qid]; }).slice(0, 3).forEach(function (p) { det0.appendChild(el("div", "q", nice(p.t, 900))); }); c.appendChild(det0);
      return c;
    }
    if (a && qid !== "interactions") {
      String(a.text).replace(/\s*\[[\d,\s]+\]/g, "").split(/\n+/).forEach(function (p) { if (p.trim()) c.appendChild(el("p", "", p.trim())); });
      var ok = el("span", "lc-ok", "\u2713 Written by a small AI from the label, then checked by computer"); c.appendChild(ok);
      if (a.sources && a.sources.length) { var det = el("details"); det.appendChild(el("summary", "", "See the proof")); a.sources.slice(0, 2).forEach(function (s) { det.appendChild(el("div", "q", s.section + ": " + nice(s.quote, 600))); }); c.appendChild(det); }
      return c;
    }
    var items = pass.passages.filter(function (p) { return base(p.s) === QSEC[qid]; });
    if (!items.length) { c.appendChild(el("p", "", "This label has no text under that heading. Please read the full label or ask a pharmacist.")); return c; }
    c.appendChild(el("p", "", nice(items[0].t, 420)));
    var ok2 = el("span", "lc-ok", "Word for word from the FDA label"); c.appendChild(ok2);
    if (items.length > 1 || items[0].t.length > 420) { var det2 = el("details"); det2.appendChild(el("summary", "", "Read more")); items.slice(0, 3).forEach(function (p) { det2.appendChild(el("div", "q", nice(p.t, 900))); }); c.appendChild(det2); }
    return c;
  }
  function tellDrug(d, qid) {
    S.last = d;
    return Promise.all([load(d), loadCard(d)]).then(function (r) {
      var pass = r[0], card = r[1], b = bubble("bot", true), order = qid ? [qid] : ["use"];
      b.appendChild(el("p", "", (S.plain[d.drug] ? d.drug.charAt(0).toUpperCase() + d.drug.slice(1) + " (" + S.plain[d.drug] + "). " : d.drug.charAt(0).toUpperCase() + d.drug.slice(1) + ". ") + "Here is what its FDA label says:"));
      order.forEach(function (q) { b.appendChild(answerCard(d, q, card, pass)); });
      var p = el("p"); p.style.marginTop = "8px"; p.appendChild(link("Open the full page for " + d.drug, "ask.html?drug=" + encodeURIComponent(d.drug))); b.appendChild(p);
      var rest = ["use", "dose", "avoid", "interactions"].filter(function (q) { return q !== (qid || "use"); }), labels = { use: "What is it for?", dose: "How much do I take?", avoid: "Who should not take it?", interactions: "What can't I mix it with?" };
      setChips(rest.map(function (q) { return labels[q]; }));
      scroll();
    });
  }
  function askWhich(d) {
    S.last = d; var b = say((S.plain[d.drug] ? d.drug.charAt(0).toUpperCase() + d.drug.slice(1) + " is a medicine for " + S.plain[d.drug] + ". " : d.drug.charAt(0).toUpperCase() + d.drug.slice(1) + ". ") + "What would you like to know?");
    setChips(["What is it for?", "How much do I take?", "Who should not take it?", "What can't I mix it with?"]); return Promise.resolve();
  }
  function pair(a, b) {
    return Promise.all([load(a), load(b)]).then(function (r) {
      function names(d) { return [d.drug].concat(d.brands || []); }
      var ab = LabelSearch.sentencesMentioning(r[0].passages, names(b), 2), ba = LabelSearch.sentencesMentioning(r[1].passages, names(a), 2), box = bubble("bot", true), hit = ab.length + ba.length > 0;
      var c = el("div", "lc-card " + (hit ? "mix" : "use")); c.appendChild(el("h4", "", a.drug + " + " + b.drug));
      if (hit) {
        c.appendChild(el("p", "", "A label names the other medicine. This is the label's own wording, so read it and ask your pharmacist what it means for you."));
        ab.forEach(function (x) { c.appendChild(el("div", "q", "The " + a.drug + " label: " + nice(x.text, 380))); }); ba.forEach(function (x) { c.appendChild(el("div", "q", "The " + b.drug + " label: " + nice(x.text, 380))); });
      } else c.appendChild(el("p", "", "The interaction and \u201cwho should not take it\u201d sections of these two labels do not name each other. Labels sometimes warn about a whole group instead, so this is not a promise that the pair is safe."));
      box.appendChild(c); var p = el("p"); p.style.marginTop = "8px"; p.appendChild(link("Check more medicines together", "check.html?m=" + encodeURIComponent(a.drug + "," + b.drug))); box.appendChild(p);
      setChips(["Start over"]); scroll();
    });
  }
  function list(results, intro) {
    var b = bubble("bot", true); b.appendChild(el("p", "", intro));
    results.slice(0, 5).forEach(function (r) {
      var btn = el("button", "lc-pick"); btn.type = "button"; btn.appendChild(el("b", "", r.drug.drug)); if (S.plain[r.drug.drug]) btn.appendChild(el("span", "", S.plain[r.drug.drug]));
      btn.addEventListener("click", function () { me(r.drug.drug); typing(450).then(function () { return askWhich(r.drug); }); }); b.appendChild(btn);
    });
    b.appendChild(el("p", "", "I can't tell you which one is right for you. A doctor or pharmacist can.")); setChips(["Start over"]); scroll();
  }

  function intro() {
    say("Hi! I'm the Label Check helper. I am not a person and not an AI that chats: I look things up in official FDA drug labels and show you the exact text.");
    say("Tell me a medicine name or a health problem. For example:");
    setChips(["I have high blood pressure", "What is sertraline for?", "Can I take ibuprofen with warfarin?", "How much metformin do I take?"]);
  }

  var busy = false;
  function handle(text) {
    text = String(text || "").trim(); if (!text || busy) return; busy = true; me(text); input.value = ""; chips.textContent = "";
    var low = text.toLowerCase();
    ready().then(function () {
      if (SOS.test(low)) {
        var b = bubble("bot", true), c = el("div", "lc-card sos"); c.appendChild(el("h4", "", "This may be an emergency"));
        c.appendChild(el("p", "", "Call 911 now (in the US). For poisoning or an overdose, call Poison Control at 1-800-222-1222. If you are thinking about hurting yourself, call or text 988. Do not wait for a chat reply.")); b.appendChild(c); scroll();
        return typing(500).then(function () { say("When you are safe, I can look up a medicine's label for you."); });
      }
      if (/^(hi|hello|hey|start over|help|thanks|thank you)\b/.test(low) && !findDrugsIn(low).length) { return typing(400).then(function () { if (/thank/.test(low)) { say("You're welcome. Please check with a pharmacist or doctor before changing anything."); setChips(["Start over"]); } else { msgs.textContent = ""; intro(); } }); }
      var found = findDrugsIn(low), topic = topicOf(low);
      if (topic === "pair" && found.length < 2) topic = "interactions";
      if (found.length >= 2 && (topic === "pair" || /\b(with|and|together)\b/.test(low))) return typing(800).then(function () { return pair(found[0], found[1]); });
      if (found.length) {
        var d = found[0]; if (!topic && S.last && /^(and |what about )/.test(low)) topic = null;
        return typing(700).then(function () { return topic && topic !== "pair" ? tellDrug(d, topic) : askWhich(d); });
      }
      if (S.last && topic && topic !== "pair") return typing(600).then(function () { return tellDrug(S.last, topic); });
      var phrase = low.replace(/\b(i have|i've got|i got|i need|i want|something for|medicine for|medication for|what can i take for|what do i take for|pills for|tablets for|treatment for|help with|my|a|an|the|please)\b/g, " ").replace(/\s+/g, " ").trim();
      var res = phrase.length > 2 ? LabelSearch.findDrugs(phrase, S.drugs, 8) : [];
      if (res.length) return typing(800).then(function () { list(res, "These medicine labels mention \u201c" + phrase + "\u201d:"); });
      var sg = phrase.length > 3 ? LabelSearch.suggest(phrase, S.drugs, 2) : [];
      return typing(600).then(function () {
        say(sg.length ? "I couldn't find that. Did you mean " + sg[0].via + "?" : "I couldn't find that in my labels. I cover " + S.drugs.length + " prescription medicines. Try the generic name, a brand like Zoloft, or a plain problem like \u201cheartburn\u201d.");
        setChips(sg.length ? [sg[0].via] : ["I have high blood pressure", "What is sertraline for?"]);
      });
    }).catch(function (e) { if (window.console) console.error(e); say("Sorry, something went wrong loading the labels. Please refresh the page and try again."); })
      .then(function () { busy = false; scroll(); });
  }

  function open() {
    panel.classList.add("open"); fab.setAttribute("aria-expanded", "true"); tip.style.display = "none";
    if (!S.opened) { S.opened = true; ready().catch(function () {}); intro(); }
    setTimeout(function () { input.focus(); }, 50);
  }
  function close() { panel.classList.remove("open"); fab.setAttribute("aria-expanded", "false"); fab.focus(); }
  fab.addEventListener("click", function () { panel.classList.contains("open") ? close() : open(); });
  closeBtn.addEventListener("click", close);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && panel.classList.contains("open")) close(); });
  form.addEventListener("submit", function (e) { e.preventDefault(); handle(input.value); });
  setTimeout(function () { tip.style.display = "none"; }, 9000);
  if (/[?&]chat=1/.test(location.search)) open();
  window.LabelChat = { open: open, ask: function (t) { open(); setTimeout(function () { handle(t); }, 400); } };
})();
