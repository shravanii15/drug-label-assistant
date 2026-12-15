/* Keyword passage search for one drug's label. No model, no server, no network.
 * Ranking is BM25 (a standard keyword scoring method) plus a small boost for the
 * label section a question seems to be about (dose, interactions, who should not
 * take it, what it treats). It can only return passages that exist in the label. */
(function (root) {
  "use strict";
  var STOP = new Set(("a an and are as at be but by can could do does for from had has have how i if in into is it its " +
    "me my of on or should so than that the their them then there these they this to up was we were what when where " +
    "which who whom why will with would you your about get take taking use used while also any there did").split(" "));

  // Words in a question that point at a section. Matched on stemmed words.
  var HINTS = {
    dosage_and_administration: ["dose", "dosag", "dos", "much", "often", "daily", "start", "titrat", "adjust", "administ", "mg"],
    drug_interactions: ["interact", "together", "combin", "mix", "alongsid", "concurr", "other medicin", "other drug"],
    contraindications: ["avoid", "contraindic", "allerg", "never", "not use", "not take", "should not", "must not", "unsafe"],
    indications_and_usage: ["treat", "indic", "used", "use ", "purpos", "condit", "approv"]
  };
  var BOOST = 1.5;
  var MIN_COVERAGE = 0.5;

  function stem(w) {
    if (w.length > 5 && /ies$/.test(w)) return w.slice(0, -3) + "y";
    if (w.length > 5 && /(ing|ion)$/.test(w)) return w.slice(0, -3);
    if (w.length > 4 && /ed$/.test(w)) return w.slice(0, -2);
    if (w.length > 4 && /es$/.test(w)) return w.slice(0, -2);
    if (w.length > 3 && /s$/.test(w) && !/ss$/.test(w)) return w.slice(0, -1);
    return w;
  }
  // Cut to 6 letters so related forms match (pregnant / pregnancy, interact / interaction).
  function root6(w) { return stem(w).slice(0, 6); }

  function tokens(text) {
    return (String(text).toLowerCase().match(/[a-z0-9]+(?:\.[0-9]+)?/g) || []).map(root6);
  }

  function queryTerms(question, drug) {
    var skip = new Set(tokens(drug));
    var seen = {}, out = [];
    (String(question).toLowerCase().match(/[a-z0-9]+/g) || []).forEach(function (raw) {
      if (STOP.has(raw)) return;
      var s = root6(raw);
      if (s.length < 2 || skip.has(s) || seen[s]) return;
      seen[s] = true; out.push(s);
    });
    return out;
  }

  function hintedSections(question) {
    var q = String(question).toLowerCase();
    var found = [];
    Object.keys(HINTS).forEach(function (section) {
      var hit = HINTS[section].some(function (h) {
        return new RegExp("(^|[^a-z])" + h.replace(" ", "[^a-z]+")).test(q);   // start of a word, not inside one
      });
      if (hit) found.push(section);
    });
    return found;
  }

  function baseSection(name) { return name.replace(/_tables$/, ""); }

  /* passages: [{s: section, t: text}]. Returns up to `limit` of
   * {index, section, text, score, terms} best first; only passages that share at
   * least one word with the question are returned. */
  function search(question, drug, passages, limit) {
    limit = limit || 3;
    var terms = queryTerms(question, drug);
    if (!passages.length) return [];
    var hintedOnly = hintedSections(question);
    if (!terms.length) {
      // e.g. "What is it used for?": no content words, but the question points at a section.
      return passages.map(function (p, i) { return { index: i, section: p.s, text: p.t, score: 0.01, terms: [], bySection: true }; })
        .filter(function (r) { return hintedOnly.indexOf(baseSection(r.section)) >= 0; }).slice(0, limit);
    }
    var docs = passages.map(function (p) { return tokens(p.t); });
    var avg = docs.reduce(function (n, d) { return n + d.length; }, 0) / docs.length || 1;
    var df = {};
    terms.forEach(function (t) { df[t] = docs.filter(function (d) { return d.indexOf(t) >= 0; }).length; });
    var hinted = hintedSections(question);
    var k1 = 1.2, b = 0.75, N = docs.length;
    var results = [];
    docs.forEach(function (d, i) {
      var score = 0, matched = [];
      terms.forEach(function (t) {
        var tf = 0;
        for (var j = 0; j < d.length; j++) if (d[j] === t) tf++;
        if (!tf) return;
        var idf = Math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5));
        score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * d.length / avg));
        matched.push(t);
      });
      var inHinted = hinted.indexOf(baseSection(passages[i].s)) >= 0;
      // Most of the question's words must appear, so one common word cannot make a match.
      var covered = matched.length / terms.length >= MIN_COVERAGE || terms.length === 1 && matched.length === 1;
      if (!covered) {
        if (!inHinted) return;
        // The question points at this section but shares no words: show it, ranked below word matches.
        results.push({ index: i, section: passages[i].s, text: passages[i].t, score: 0.01, terms: matched, bySection: true });
        return;
      }
      if (inHinted) score *= BOOST;
      results.push({ index: i, section: passages[i].s, text: passages[i].t, score: score, terms: matched });
    });
    results.sort(function (x, y) { return y.score - x.score || x.index - y.index; });
    return results.slice(0, limit);
  }

  var api = { search: search, root: root6, tokens: tokens, queryTerms: queryTerms, hintedSections: hintedSections, stem: stem };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.LabelSearch = api;
})(typeof self !== "undefined" ? self : this);
