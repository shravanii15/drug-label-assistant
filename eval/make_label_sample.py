"""Pick a fixed random sample of answers and build a local page for labeling them by hand.

The sample is seeded, so it is the same every time. Output goes to data/eval/ (git-ignored),
because the page holds the answers and is only meant for the person labeling.
Run: python -m eval.make_label_sample
"""
from __future__ import annotations

import json
import random
from pathlib import Path

ANSWERS = Path("data/cards/answers.jsonl")
OUT_DIR = Path("data/eval")
SEED = 20261218
PER_QUESTION = 25          # 4 questions x 25 = 100 answers


def read(path: Path = ANSWERS) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def pick(records: list[dict], per_question: int = PER_QUESTION, seed: int = SEED) -> list[dict]:
    """Answers that were written (shown or held back), spread evenly across the four questions."""
    rng = random.Random(seed)
    out = []
    for qid in ("use", "dose", "avoid", "interactions"):
        pool = sorted((r for r in records if r["qid"] == qid and r["status"] == "answered"), key=lambda r: r["drug"])
        out += rng.sample(pool, min(per_question, len(pool)))
    rng.shuffle(out)
    return out


def item(r: dict, i: int) -> dict:
    return {"id": i, "drug": r["drug"], "qid": r["qid"], "question": r["question"], "answer": r["text"],
            "numbers_ok": r["numbers_ok"], "quotes": [{"section": s["section"], "quote": s["quote"]} for s in r["sources"]]}


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Label the answers</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f4f6f8;color:#14202b}
.w{max-width:1100px;margin:0 auto;padding:16px}
.bar{display:flex;gap:12px;align-items:center;justify-content:space-between;margin-bottom:10px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.box{background:#fff;border:1px solid #d9e0e6;border-radius:12px;padding:14px}
h2{margin:0 0 6px;font-size:1.05rem}
.ans{font-size:1.1rem}
.q{white-space:pre-wrap;font-size:.92rem;background:#f7f9fb;border-left:3px solid #c9d3dc;padding:8px 10px;margin:8px 0}
.btns{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
button{font:inherit;font-weight:600;border:0;border-radius:10px;padding:12px 18px;cursor:pointer;color:#fff}
.ok{background:#1b7a4b}.part{background:#a35a00}.bad{background:#b3261e}.skip{background:#51606d}.nav{background:#0f5bb0}
.cur{outline:3px solid #14202b}
.help{font-size:.9rem;color:#51606d}
@media(max-width:800px){.cols{grid-template-columns:1fr}}
</style></head><body><div class="w">
<div class="bar"><b id="pos"></b><span><button class="nav" id="prev">Back</button> <button class="nav" id="next">Next</button> <button class="nav" id="save">Download my labels</button></span></div>
<p class="help">Judge the answer ONLY against the label text on the right. Keys: 1 = correct, 2 = partly correct or incomplete, 3 = wrong or not in the label, 4 = skip.</p>
<div class="cols"><div class="box"><h2 id="who"></h2><p class="ans" id="ans"></p><p class="help" id="chk"></p>
<div class="btns"><button class="ok" data-v="correct">1 Correct</button><button class="part" data-v="partial">2 Partly</button><button class="bad" data-v="wrong">3 Wrong</button><button class="skip" data-v="skip">4 Skip</button></div></div>
<div class="box"><h2>Label text the answer used</h2><div id="quotes"></div></div></div></div>
<script>
var ITEMS=__ITEMS__, KEY="label-sample-v1", labels=JSON.parse(localStorage.getItem(KEY)||"{}"), i=0;
function first(){for(var k=0;k<ITEMS.length;k++){if(!labels[ITEMS[k].id]){return k}}return 0}
function show(){var it=ITEMS[i];document.getElementById("pos").textContent=(i+1)+" of "+ITEMS.length+"  |  labeled "+Object.keys(labels).length;
document.getElementById("who").textContent=it.drug+": "+it.question;document.getElementById("ans").textContent=it.answer.replace(/\\s*\\[[\\d,\\s]+\\]/g,"");
document.getElementById("chk").textContent="";var q=document.getElementById("quotes");q.textContent="";
it.quotes.forEach(function(s){var d=document.createElement("div");d.className="q";d.textContent=s.section+"\\n"+s.quote;q.appendChild(d)});
Array.prototype.forEach.call(document.querySelectorAll("[data-v]"),function(b){b.classList.toggle("cur",labels[it.id]===b.getAttribute("data-v"))})}
function set(v){labels[ITEMS[i].id]=v;localStorage.setItem(KEY,JSON.stringify(labels));if(i<ITEMS.length-1)i++;show()}
Array.prototype.forEach.call(document.querySelectorAll("[data-v]"),function(b){b.onclick=function(){set(b.getAttribute("data-v"))}});
document.getElementById("next").onclick=function(){if(i<ITEMS.length-1){i++;show()}};document.getElementById("prev").onclick=function(){if(i>0){i--;show()}};
document.addEventListener("keydown",function(e){var m={"1":"correct","2":"partial","3":"wrong","4":"skip"};if(m[e.key])set(m[e.key]);if(e.key==="ArrowRight")document.getElementById("next").click();if(e.key==="ArrowLeft")document.getElementById("prev").click()});
document.getElementById("save").onclick=function(){var out=ITEMS.map(function(it){return {id:it.id,drug:it.drug,qid:it.qid,label:labels[it.id]||null}});
var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([out.map(JSON.stringify).join("\\n")],{type:"application/json"}));a.download="my_labels.jsonl";a.click()};
i=first();show();
</script></body></html>"""


def main() -> None:
    sample = [item(r, i) for i, r in enumerate(pick(read()))]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "sample.jsonl").write_text("\n".join(json.dumps(s) for s in sample), encoding="utf-8")
    page = PAGE.replace("__ITEMS__", json.dumps(sample).replace("</", "<\\/"))
    (OUT_DIR / "label.html").write_text(page, encoding="utf-8")
    print(f"{len(sample)} answers -> {OUT_DIR / 'label.html'}")


if __name__ == "__main__":
    main()
