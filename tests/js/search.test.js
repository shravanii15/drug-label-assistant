const test = require("node:test");
const assert = require("node:assert");
const S = require("../../app/site/search.js");

const P = [
  { s: "indications_and_usage", t: "Metformin is used to treat type 2 diabetes." },
  { s: "dosage_and_administration", t: "The usual starting dose is 500 mg twice daily with meals." },
  { s: "contraindications", t: "Do not use in patients with severe kidney disease or an allergy to the drug." },
  { s: "drug_interactions", t: "Alcohol and contrast dyes can interact with this drug." },
];

test("a dose question ranks the dosage passage first", () => {
  const r = S.search("What is the usual starting dose?", "metformin", P);
  assert.strictEqual(r[0].section, "dosage_and_administration");
});

test("an interaction question ranks the interactions passage first", () => {
  const r = S.search("Can I take it with alcohol?", "metformin", P);
  assert.strictEqual(r[0].section, "drug_interactions");
});

test("who-should-not question finds contraindications", () => {
  const r = S.search("Who should avoid it, any kidney problems?", "metformin", P);
  assert.strictEqual(r[0].section, "contraindications");
});

test("a question with no shared words returns nothing, never a guess", () => {
  assert.deepStrictEqual(S.search("Does it cause hair loss on the moon?", "metformin", P), []);
  assert.deepStrictEqual(S.search("   ", "metformin", P), []);
});

test("the drug name itself is not a search word", () => {
  assert.deepStrictEqual(S.queryTerms("metformin", "metformin"), []);
});

test("results only contain text that exists in the passages", () => {
  const texts = new Set(P.map((p) => p.t));
  S.search("diabetes dose kidney alcohol", "metformin", P, 10).forEach((r) => assert.ok(texts.has(r.text)));
});

test("limit is respected and order is stable", () => {
  const a = S.search("drug", "metformin", P, 2), b = S.search("drug", "metformin", P, 2);
  assert.ok(a.length <= 2);
  assert.deepStrictEqual(a, b);
});

test("section hints match whole word starts, not the inside of words", () => {
  assert.deepStrictEqual(S.hintedSections("Does it cause hair loss?"), []);
  assert.deepStrictEqual(S.hintedSections("What is it used for?"), ["indications_and_usage"]);
});

test("a question with only a section hint shows that section, marked as a section match", () => {
  const r = S.search("What is it used for?", "metformin", P);
  assert.ok(r.length && r.every((x) => x.bySection && x.section === "indications_and_usage"));
});

test("related word forms match (pregnant / pregnancy)", () => {
  assert.strictEqual(S.root("pregnant"), S.root("pregnancy"));
});

// ---- finder: condition, brand or drug name -> drugs ----
const D = [
  { drug: "atorvastatin", brands: ["Lipitor"], uses: "Atorvastatin is indicated to reduce the risk of myocardial infarction and as an adjunct to diet to reduce LDL-C in hyperlipidemia." },
  { drug: "lisinopril", brands: ["Zestril", "Prinivil"], uses: "Lisinopril is indicated for the treatment of hypertension in adults and for heart failure." },
  { drug: "losartan", brands: ["Cozaar"], uses: "Losartan is indicated for the treatment of hypertension and for diabetic nephropathy." },
  { drug: "metformin", brands: ["Glumetza"], uses: "Metformin is indicated as an adjunct to diet and exercise to improve glycemic control in type 2 diabetes mellitus." },
  { drug: "sertraline", brands: ["Zoloft"], uses: "Sertraline is indicated for major depressive disorder, panic disorder and obsessive-compulsive disorder." },
];
const names = (r) => r.map((x) => x.drug.drug);

test("a brand name finds its drug and says it matched through the brand", () => {
  const r = S.findDrugs("lipitor", D);
  assert.deepStrictEqual(names(r), ["atorvastatin"]);
  assert.strictEqual(r[0].kind, "brand");
  assert.strictEqual(r[0].via, "Lipitor");
});

test("a typed prefix of a drug name finds it", () => {
  assert.deepStrictEqual(names(S.findDrugs("lisin", D)), ["lisinopril"]);
});

test("a plain-language condition maps to the words labels use", () => {
  const r = S.findDrugs("high blood pressure", D);
  assert.deepStrictEqual(names(r).sort(), ["lisinopril", "losartan"]);
  assert.ok(r.every((x) => x.kind === "use"));
});

test("a label word works without the plain-language list", () => {
  assert.deepStrictEqual(names(S.findDrugs("depression", D)), ["sertraline"]);
});

test("a condition with no match returns nothing, not a guess", () => {
  assert.deepStrictEqual(S.findDrugs("hair loss", D), []);
});

test("filler words do not match on their own", () => {
  assert.deepStrictEqual(S.findDrugs("medicine for me", D), []);
});

test("one common word cannot carry a long query", () => {
  // 'diabetes' matches metformin and losartan text, but 'kidney failure transplant' does not.
  assert.deepStrictEqual(S.findDrugs("diabetes kidney failure transplant", D), []);
});

test("a name match ranks above a condition match", () => {
  const r = S.findDrugs("losartan", D);
  assert.strictEqual(r[0].drug.drug, "losartan");
  assert.strictEqual(r[0].kind, "name");
});

test("snippet shows the part of the text around the matched word", () => {
  const long = "x ".repeat(100) + "treats hypertension in adults " + "y ".repeat(100);
  const s = S.snippet(long, [S.root("hypertension")], 120);
  assert.ok(s.includes("hypertension"));
  assert.ok(s.length <= 130);
});

test("a typed drug name does not also list drugs that only mention it", () => {
  const withMention = D.concat([{ drug: "fondaparinux", brands: [], uses: "Fondaparinux prevents clots; it is not a substitute for warfarin." }]);
  assert.deepStrictEqual(names(S.findDrugs("warfarin", withMention.concat([{ drug: "warfarin", brands: [], uses: "x" }]))), ["warfarin"]);
});

test("the earlier a word appears in the uses text, the higher the drug ranks", () => {
  const two = [
    { drug: "aaa", brands: [], uses: "Aaa is used for many things including " + "word ".repeat(60) + "migraine." },
    { drug: "zzz", brands: [], uses: "Zzz treats migraine." },
  ];
  assert.deepStrictEqual(names(S.findDrugs("migraine", two)), ["zzz", "aaa"]);
});

test("two typed words must both match", () => {
  assert.deepStrictEqual(S.findDrugs("hair hypertension", D), []);
});

test("typing diabetes finds diabetes mellitus drugs, not diabetes insipidus", () => {
  const list = [
    { drug: "desmopressin", brands: [], uses: "Desmopressin is indicated as antidiuretic replacement therapy in central diabetes insipidus." },
    { drug: "metformin", brands: [], uses: "Metformin improves glycemic control in type 2 diabetes mellitus." },
  ];
  assert.deepStrictEqual(names(S.findDrugs("diabetes", list)), ["metformin"]);
});

// ---- product-form words and typos ----
test("form words added to a name do not block the match", () => {
  assert.deepStrictEqual(names(S.findDrugs("metformin tablets 500 mg", D)), ["metformin"]);
  assert.deepStrictEqual(names(S.findDrugs("lipitor 10 mg", D)), ["atorvastatin"]);
});

test("a small typo gets a did-you-mean, an exact name does not", () => {
  assert.deepStrictEqual(S.suggest("metformn", D).map((x) => x.drug.drug), ["metformin"]);
  assert.deepStrictEqual(S.suggest("lipitr", D).map((x) => x.drug.drug), ["atorvastatin"]);
  assert.deepStrictEqual(S.suggest("metformin", D), []);
});

test("far-off or very short words get no suggestion", () => {
  assert.deepStrictEqual(S.suggest("xylophone", D), []);
  assert.deepStrictEqual(S.suggest("met", D), []);
  assert.deepStrictEqual(S.suggest("high blood", D), []);
});

test("a form word alone finds nothing", () => {
  assert.deepStrictEqual(S.findDrugs("gel", D), []);
});

test("sentencesMentioning finds sentences that name the other medicine, whole words only", () => {
  const ps = [
    { s: "drug_interactions", t: "Warfarin levels may rise. Concomitant use with aspirin increases bleeding risk. Nothing else here." },
    { s: "indications_and_usage", t: "Aspirin is mentioned here but this is not an interaction section." },
    { s: "contraindications", t: "Do not use with Coumadin or similar." },
  ];
  const r = S.sentencesMentioning(ps, ["aspirin", "Coumadin"], 5);
  assert.strictEqual(r.length, 2);
  assert.ok(/bleeding/.test(r[0].text));
  assert.strictEqual(S.sentencesMentioning(ps, ["pirin"], 5).length, 0);
  assert.deepStrictEqual(S.sentencesMentioning(ps, ["ab"], 5), []);
});

test("names used outside the US find the US generic, and say so", () => {
  const D = [{ drug: "levothyroxine", brands: ["Synthroid"], uses: "" }, { drug: "acetaminophen", brands: [], uses: "" }];
  const a = S.findDrugs("Thyronorm 50 mcg tablets", D, 3);
  assert.strictEqual(a[0].drug.drug, "levothyroxine");
  assert.strictEqual(a[0].kind, "alias");
  assert.strictEqual(S.findDrugs("crocin", D, 3)[0].drug.drug, "acetaminophen");
  assert.strictEqual(S.findDrugs("synthroid", D, 3)[0].kind, "brand");
  assert.strictEqual(S.aliasFor("salbutamol", D).missing, "albuterol");
});
