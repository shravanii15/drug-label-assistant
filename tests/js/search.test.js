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
