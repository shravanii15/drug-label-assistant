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

  /* ---- Find a drug from a condition, a brand name or a drug name ----------------------------
   * drugs: [{drug, brands: [..], uses: "start of the label's indications text"}].
   * A name or brand that starts with what was typed ranks first. Otherwise the words are
   * looked up in the "uses" text. Everyday phrases ("high blood pressure") are expanded to the
   * words labels use ("hypertension") from the short list below. It is a keyword lookup, not
   * understanding, so a drug can be missed if its label words are not in the list. */
  var SYNONYMS = [
    [["high blood pressure", "blood pressure", "bp"], ["hypertension"]],
    [["cholesterol"], ["hyperlipidemia", "lipid", "ldl"]],
    [["blood sugar", "sugar", "diabetes"], ["mellitus", "glycemic", "hyperglycemia"], true],
    [["heart attack"], ["myocardial infarction"]],
    [["water pill", "swelling", "fluid retention"], ["edema", "diuretic"]],
    [["blood thinner", "blood clot", "clots"], ["anticoagulant", "thrombosis", "thromboembolism"]],
    [["heartburn", "acid reflux", "reflux", "stomach acid"], ["reflux", "heartburn", "gerd"]],
    [["depression", "depressed"], ["depressive", "depression"]],
    [["seizure", "seizures", "epilepsy"], ["seizures", "epilepsy"]],
    [["allergy", "allergies", "hay fever"], ["allergic", "rhinitis"]],
    [["infection", "infections", "antibiotic"], ["bacterial", "infections"]],
    [["urinary tract infection", "uti", "bladder infection"], ["urinary tract infections"]],
    [["pain", "painkiller"], ["pain", "analgesic"]],
    [["sleep", "cant sleep", "insomnia"], ["insomnia", "sleep"]],
    [["cancer"], ["cancer", "carcinoma", "tumor", "malignan", "leukemia", "lymphoma"]],
    [["hiv", "aids"], ["hiv"]],
    [["thyroid"], ["hypothyroidism", "thyroid"]],
    [["nausea", "vomiting", "throwing up"], ["nausea", "vomiting"]],
    [["birth control", "contraception"], ["contraception", "contraceptive", "pregnancy"]],
    [["muscle spasm", "muscle spasms"], ["spasticity", "muscle", "spasm"]],
    [["irregular heartbeat", "afib", "arrhythmia"], ["arrhythmia", "atrial fibrillation"]],
    [["adhd"], ["attention deficit", "hyperactivity"]],
    [["anxiety", "panic"], ["anxiety", "panic"]],
    [["asthma", "wheezing"], ["asthma", "bronchospasm"]],
    [["arthritis", "joint pain"], ["arthritis"]],
    [["acne"], ["acne"]],
    [["fungus", "fungal"], ["fungal", "candidiasis"]]
  ];
  var FIND_STOP = new Set(("medicine medication medications drug drugs pill pills tablet tablets help helps something need needs " +
    "feel feeling want looking find condition conditions symptom symptoms treatment treat treats treating taking prescription " +
    "thing things best good name gel cream ointment lotion tablet tablets capsule capsules syrup injection spray patch inhaler").split(" "));

  // Product-form words people add to a name ("metformin tablets", "warfarin 5 mg"); they never help find the drug.
  var FORMS = new Set(("gel cream ointment lotion tablet tablets tab capsule capsules caps syrup suspension injection injectable " +
    "solution drops drop spray patch inhaler powder liquid oral topical mg mcg ml er xr sr dr").split(" "));
  function stripForms(q) {
    var words = String(q).toLowerCase().split(/[^a-z0-9]+/).filter(function (w) { return w && !FORMS.has(w) && !/^\d+$/.test(w); });
    return words.join(" ");
  }
  function distance(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    var prev = [], cur, i, j;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    for (i = 1; i <= a.length; i++) {
      cur = [i];
      for (j = 1; j <= b.length; j++) cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      prev = cur;
    }
    return prev[b.length];
  }
  /* Names used outside the US (and a few common spellings) mapped to the US generic name.
     Written by hand for this site; it is NOT from the FDA. A name only works when its
     generic is one of the drugs we have label text for. */
  var ALIASES = {
    thyronorm: "levothyroxine", eltroxin: "levothyroxine", thyroxine: "levothyroxine", euthyrox: "levothyroxine", thyrox: "levothyroxine",
    paracetamol: "acetaminophen", crocin: "acetaminophen", dolo: "acetaminophen", calpol: "acetaminophen", panadol: "acetaminophen", tylenol: "acetaminophen",
    adrenaline: "epinephrine", noradrenaline: "norepinephrine", salbutamol: "albuterol", ventolin: "albuterol",
    glibenclamide: "glyburide", frusemide: "furosemide", lasix: "furosemide", lignocaine: "lidocaine", pethidine: "meperidine",
    "acetylsalicylic acid": "aspirin", asa: "aspirin", disprin: "aspirin", ecosprin: "aspirin",
    glucophage: "metformin", gluconorm: "metformin", amaryl: "glimepiride", januvia: "sitagliptin",
    augmentin: "amoxicillin", mox: "amoxicillin", zithromax: "azithromycin", azithral: "azithromycin", cipro: "ciprofloxacin", ciplox: "ciprofloxacin",
    pantocid: "pantoprazole", pan: "pantoprazole", nexium: "esomeprazole", omez: "omeprazole", prilosec: "omeprazole", rantac: "ranitidine", zantac: "ranitidine", pepcid: "famotidine",
    atorva: "atorvastatin", lipitor: "atorvastatin", rosuvas: "rosuvastatin", crestor: "rosuvastatin", zocor: "simvastatin",
    amlong: "amlodipine", norvasc: "amlodipine", telma: "telmisartan", cozaar: "losartan", losar: "losartan", ecosprin: "aspirin", plavix: "clopidogrel", coumadin: "warfarin",
    brufen: "ibuprofen", advil: "ibuprofen", motrin: "ibuprofen", combiflam: "ibuprofen", voveran: "diclofenac", voltaren: "diclofenac", aleve: "naproxen",
    allegra: "fexofenadine", zyrtec: "cetirizine", cetzine: "cetirizine", claritin: "loratadine", benadryl: "diphenhydramine", montair: "montelukast", singulair: "montelukast",
    zoloft: "sertraline", prozac: "fluoxetine", lexapro: "escitalopram", xanax: "alprazolam", valium: "diazepam", ativan: "lorazepam", klonopin: "clonazepam",
    viagra: "sildenafil", cialis: "tadalafil", deltasone: "prednisone", medrol: "methylprednisolone", flagyl: "metronidazole", bactrim: "sulfamethoxazole",
    synthroid: "levothyroxine", lanoxin: "digoxin", imitrex: "sumatriptan", ritalin: "methylphenidate", neurontin: "gabapentin", keppra: "levetiracetam"
  };
  function aliasFor(query, drugs) {
    var q = normName(query).replace(/\b(tablets?|capsules?|syrup|injection|cream|drops|mg|mcg|ml|\d+)\b/g, " ").replace(/\s+/g, " ").trim();
    var g = ALIASES[q] || ALIASES[q.split(" ")[0]];
    if (!g) return null;
    var d = drugs.filter(function (x) { return x.drug === g; })[0];
    return d ? { drug: d, via: q.split(" ")[0] } : { missing: g, via: q.split(" ")[0] };
  }

  /* "Did you mean": names or brands a letter or two away from what was typed. */
  function suggest(query, drugs, limit) {
    limit = limit || 3;
    var q = normName(stripForms(query));
    if (q.length < 4 || q.indexOf(" ") >= 0) return [];
    var max = q.length <= 5 ? 1 : 2, found = [];
    drugs.forEach(function (d) {
      var best = null;
      [[d.drug, "name"]].concat((d.brands || []).map(function (b) { return [b, "brand"]; })).forEach(function (nb) {
        var n = normName(nb[0]);
        var dd = distance(q, n.split(" ")[0], max);
        if (dd <= max && dd > 0 && (!best || dd < best.d)) best = { d: dd, via: nb[0], kind: nb[1] };
      });
      if (best) found.push({ drug: d, d: best.d, via: best.via, kind: best.kind });
    });
    found.sort(function (a, b) { return a.d - b.d || (a.drug.drug < b.drug.drug ? -1 : 1); });
    var al = aliasFor(query, drugs);
    if (al && al.drug) found.unshift({ drug: al.drug, d: 0, via: al.via, kind: "alias" });
    return found.slice(0, limit);
  }

  function normName(s) { return String(s).toLowerCase().replace(/[^a-z0-9]+/g, " ").replace(/\s+/g, " ").trim(); }

  // Turn a typed condition into word groups; a drug matches a group if its text has any word of the group.
  function queryGroups(query) {
    var q = " " + normName(query) + " ", groups = [];
    SYNONYMS.forEach(function (entry) {
      var hit = entry[0].filter(function (p) { return q.indexOf(" " + p + " ") >= 0; })
        .sort(function (a, b) { return b.length - a.length; })[0];
      if (!hit) return;
      q = q.replace(" " + hit + " ", " ");
      var roots = {};
      // The phrase's own words only count when it is one word ("pain"); "blood" alone would match too much.
      var own = hit.indexOf(" ") < 0 && !entry[2] ? tokens(hit) : [];   // entry[2]: use only the label words (so "diabetes" skips "diabetes insipidus")
      own.concat(tokens(entry[1].join(" "))).forEach(function (r) { roots[r] = 1; });
      groups.push(Object.keys(roots));
    });
    q.split(" ").forEach(function (raw) {
      if (!raw || STOP.has(raw) || FIND_STOP.has(raw)) return;
      var r = root6(raw);
      if (r.length >= 2) groups.push([r]);
    });
    return groups;
  }

  function findDrugs(query, drugs, limit) {
    limit = limit || 8;
    var q = normName(stripForms(query)) || normName(query);
    if (q.length < 2) return [];
    var results = [], named = {};
    drugs.forEach(function (d) {
      var best = 0, via = null;
      [[d.drug, "name"]].concat((d.brands || []).map(function (b) { return [b, "brand"]; })).forEach(function (nb) {
        var n = normName(nb[0]), s = 0;
        if (n === q) s = 1000;
        else if (n.indexOf(q) === 0) s = 600;
        else if (q.length >= 3 && n.split(" ").some(function (w) { return w.indexOf(q) === 0; })) s = 300;
        if (s > best || (s === best && s && nb[1] === "name")) { best = s; via = nb; }
      });
      if (best) { named[d.drug] = 1; results.push({ drug: d, score: best, kind: via[1], via: via[0], terms: [] }); }
    });
    results.sort(function (a, b) { return b.score - a.score || (a.drug.drug < b.drug.drug ? -1 : 1); });
    // A name used outside the US only counts when no US name or brand matched exactly.
    if (!(results.length && results[0].score >= 1000)) {
      var al = aliasFor(query, drugs);
      if (al && al.drug) return [{ drug: al.drug, score: 900, kind: "alias", via: al.via, terms: [] }];
    }

    var groups = queryGroups(query);
    // A typed drug or brand name is a name search; do not add drugs that merely mention it.
    var nameHit = results.length && results[0].score >= 600;
    if (groups.length && !nameHit) {
      // First position of every word in the uses text: a word near the start is the main use.
      var sets = drugs.map(function (d) { var s = {}; tokens(d.uses || "").forEach(function (t, i) { if (!(t in s)) s[t] = i; }); return s; });
      var N = drugs.length;
      var idf = groups.map(function (g) {
        var df = sets.filter(function (s) { return g.some(function (r) { return r in s; }); }).length;
        return Math.log(1 + (N - df + 0.5) / (df + 0.5));
      });
      var byUse = [];
      drugs.forEach(function (d, i) {
        if (named[d.drug]) return;
        var score = 0, matched = [], count = 0;
        groups.forEach(function (g, gi) {
          var hit = g.filter(function (r) { return r in sets[i]; });
          if (!hit.length) return;
          var pos = Math.min.apply(null, hit.map(function (r) { return sets[i][r]; }));
          count++; score += idf[gi] * (1 + 1 / (1 + pos / 15)); matched = matched.concat(hit);
        });
        // Most of the typed words must match: 1 of 1, 2 of 2, 2 of 3, 3 of 4.
        if (!count || count < Math.ceil(0.6 * groups.length)) return;
        byUse.push({ drug: d, score: score, kind: "use", via: null, terms: matched });
      });
      byUse.sort(function (a, b) { return b.score - a.score || (a.drug.drug < b.drug.drug ? -1 : 1); });
      results = results.concat(byUse);
    }
    return results.slice(0, limit);
  }

  // A short piece of text around the first matched word, for showing why a drug matched.
  function snippet(text, terms, width) {
    width = width || 200;
    text = String(text || "");
    if (text.length <= width) return text;
    var set = {}; terms.forEach(function (t) { set[t] = 1; });
    var re = /[A-Za-z0-9]+/g, m, at = 0;
    while ((m = re.exec(text))) { if (set[root6(m[0].toLowerCase())]) { at = m.index; break; } }
    var start = Math.max(0, at - 60);
    if (start > 0) { var sp = text.indexOf(" ", start); if (sp > 0 && sp < at) start = sp + 1; }
    var end = Math.min(text.length, start + width), cut = text.lastIndexOf(" ", end);
    if (end < text.length && cut > start) end = cut;
    return (start > 0 ? "\u2026" : "") + text.slice(start, end) + (end < text.length ? "\u2026" : "");
  }

  // Sentences in the interaction and contraindication text that name any of the given medicines (whole words).
  function sentencesMentioning(passages, names, max) {
    var list = names.filter(function (n) { return n && n.length >= 4; }).map(function (n) { return n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); });
    if (!list.length) return [];
    var re = new RegExp("(^|[^A-Za-z])(" + list.join("|") + ")(?![A-Za-z])", "i"), out = [], seen = {};
    passages.forEach(function (p) {
      var base = String(p.s).replace(/_tables$/, "");
      if (base !== "drug_interactions" && base !== "contraindications") return;
      String(p.t).replace(/\s+/g, " ").split(/(?<=[.!?])\s+(?=[A-Z0-9(])/).forEach(function (sent) {
        var m = re.exec(sent), key = sent.slice(0, 80);
        if (m && !seen[key] && out.length < (max || 3)) { seen[key] = 1; out.push({ section: base, text: sent.length > 420 ? sent.slice(0, 420).replace(/\s+\S*$/, "") + "\u2026" : sent, matched: m[2] }); }
      });
    });
    return out;
  }

  var api = { sentencesMentioning: sentencesMentioning, search: search, root: root6, tokens: tokens, queryTerms: queryTerms, hintedSections: hintedSections, stem: stem,
              findDrugs: findDrugs, queryGroups: queryGroups, snippet: snippet, suggest: suggest, aliasFor: aliasFor, stripForms: stripForms };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.LabelSearch = api;
})(typeof self !== "undefined" ? self : this);
