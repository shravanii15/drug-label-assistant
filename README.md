# Healthcare label assistant, with measured failure detection

> **Work in progress.** Sections marked "Not built yet" have no results to report. This README only states numbers that came from a real run.

> **Not medical advice.** This is a portfolio project. It must not be used to make decisions about medication or health. Always ask a pharmacist or doctor.

**Live site:** https://shravanii15.github.io/drug-label-assistant/ (static pages on GitHub Pages; tests run on every push)

## What it is

A drug-label assistant that answers from FDA labels, cites its source, and refuses when the labels do not support an answer. The main work is an evaluation: when the assistant is wrong, which cheap checks catch it, which ones miss it, and what does catching more cost?

## Demo

- **Chat helper** (button on every page): a small chat window for plain-word questions such as "I have high blood pressure" or "can I take ibuprofen with warfarin". It is not a language model. It matches the message to a medicine and a topic, then shows the site's checked answers or the label's own words, and it shows emergency numbers when the message sounds like an emergency. It cannot answer questions outside the four topics.
- **Home page live search:** suggestions appear as you type, with plain-word groups, and a "medicine of the day" card.

Static pages with no framework and no server-side code.

- **Home** (`index.html`): the front door. A search box, live stat tiles counted from the data, a few real example answers (one of them a "can't tell" case), how it works, and a plain "why you can check it" section. It reads `coverage.json`, `cards_index.json` and `results.json`, so its numbers cannot drift from the data.
- **Find a drug** (`ask.html`): two steps. First, find a drug by typing a condition ("high blood pressure"), a brand name ("Lipitor") or a drug name; this is a keyword lookup in the start of each label's indications text, plus brand names from openFDA and a short hand-written list of everyday phrases mapped to label words. Second, read the drug's ready-made answers (below) or type your own question, which is answered by keyword search that shows the best-matching exact label passages with matched words highlighted and a link to the full official label on DailyMed. The finder and the question search use no AI model. They do not understand meaning: they can miss a drug or passage that uses different words and can show a loose match. They cover four label sections only (indications, dosage, contraindications, drug interactions). Their search code has unit tests, but how often they find the right drug or passage has not been measured. The brand list leaves out combination products and misses some brands, so searching by the generic name always works.
- **Quick answers** (on the Ask page, for drugs a person reviewed): four ready-made answers per drug (what it is used for, usual dose, who should not take it, what not to mix it with). A local 3B model writes each one from the retrieved label passages and must cite them; the page shows the label quote under every answer. An answer is shown only if it cites a passage and every number in it appears in that passage, otherwise the page says it is not stated or could not be checked. The answers are written ahead of time (`rag/make_cards.py`, run on a free Google Colab GPU via `notebooks/answers_on_colab.ipynb`) and saved as files, so visitors need no model. Each saved answer records which model and machine wrote it.
- **Results** (`results.html`): counts computed from the saved answers (shown, held back, not stated) and a list of what is not measured yet. It says plainly that no person has judged these answers, so there is no accuracy figure.
- **Coverage** (`coverage.html`): which label sections exist for each drug, built from the dbt tables.

The answer code (`rag/answer.py`, `rag/make_cards.py`) is tested with a stand-in model. Whether the real answers are on the page depends on whether `data/cards/answers.jsonl` has been produced and exported (`python -m app.export_cards`); the Results page shows the real counts once it has.

Hosted as static pages on GitHub Pages, published by `.github/workflows/site.yml` after the tests pass. Not measured yet: load time over a real network, and how the pages look on every device.

To view it locally:

```
.venv\Scripts\python -m ingest.fetch_brands   # only to refresh brand names (small count queries, about an hour)
.venv\Scripts\python -m app.export_passages
.venv\Scripts\python -m app.export_coverage
cd app\site
..\..\.venv\Scripts\python -m http.server 8000
```

Then open http://127.0.0.1:8000. Not built yet: the "Can you beat the detectors?" game and a recorded walkthrough.

## Results

First measured results: the 800 plain-language answers on the drug pages (200 human-verified drugs, four questions each), written by `llama3.2:3b` on Google Colab, Tesla T4 on 2026-12-18. Counts come from `data/cards/answers.jsonl` through `app/export_cards.py`.

| Question | Asked | Shown as an answer | Held back (a number not in the quote) | Not stated |
|---|---|---|---|---|
| What it is used for | 200 | 154 (77.0%) | 9 | 37 |
| Usual dose and how it is taken | 200 | 111 (55.5%) | 22 | 67 |
| Who should not take it | 200 | 158 (79.0%) | 4 | 38 |
| What not to take with it | 200 | 160 (80.0%) | 6 | 34 |
| **All** | **800** | **583 (72.9%)** | **41** | **176** |

What these numbers mean, and do not mean:
- "Shown as an answer" means the answer cites a label passage and every number in it appears in that passage. It does not mean the answer is correct. No person has judged these answers yet, so there is no accuracy figure.
- The checks miss claims that contain no numbers. In a small read of the answers I found one (tizanidine) that adds a plain-words explanation not in the quoted label text, and it passed.
- 273 of the 800 questions were first refused by a match-score cutoff (0.55) that I had set without testing it, which refused 34% of questions before the model was asked. I removed it for these four fixed questions and asked again; the first run is kept in `data/cards/answers_run1_gate055.jsonl`. The table is the combined result.
- Many "not stated" dose answers are search misses, not silent labels. A rough, one-off check (not part of the pipeline) found that for 32 of the 67 refused dose questions another dosage passage that the model was not shown states a dose. Showing more than the top 3 passages is the obvious fix and has not been tried.
- 7 answers hit the model's length limit and ended mid-sentence; the page drops the unfinished last sentence and says so. Another answer explains to the reader why it used a brand-name label, which the checks cannot catch.
- One model, one set of four questions, one date.

### First accuracy check (labeled by Claude, not by a person)

I picked 100 of the written answers at random (25 per question, fixed seed, `eval/make_label_sample.py`) and judged each one against the label text it cited. **The judge was Claude, not a human**, and I read every item once with no second reader. Labels are in `eval/claude_labels.jsonl`; `python -m eval.score_labels` reproduces the numbers. Intervals are 95% bootstrap intervals.

| | Answers | Share | 95% interval |
|---|---|---|---|
| Correct | 57 | 57% | 47% to 67% |
| Partly correct or incomplete | 33 | 33% | |
| Wrong or not supported by the cited text | 10 | 10% | |

| Question | Correct (of 25) | 95% interval |
|---|---|---|
| What it is used for | 21 (84%) | 68% to 96% |
| Usual dose | 14 (56%) | 36% to 76% |
| Who should not take it | 15 (60%) | 40% to 80% |
| What not to take with it | 7 (28%) | 12% to 48% |

What the check showed:
- The "every number is in the quote" check flagged 6 of the 100 answers, and all 6 were not fully correct. But it caught only 2 of the 10 wrong answers, so it is a weak detector on its own: most wrong answers contain no number to check.
- Typical wrong answers: a dose taken from an injection section for a tablet question (dicyclomine), a claim that is not in the cited text (acyclovir antacids), "should not take" when the label only says there is no interaction (temazepam) or to monitor (empagliflozin, olanzapine, repaglinide).
- Many "partly correct" answers turn "use with caution" or "monitor" into "should not be taken", or list only some contraindications. Interaction answers were the weakest.
- A few answers carry stray text from the model ("Note: I've kept the answer concise...").

Limits of this check: one model as the only judge, no human review, 100 answers from 200 reviewed drugs, one date. The "partly correct" line is a judgment call. A person reading the same sample (the page is `data/eval/label.html`, built by `eval/make_label_sample.py`) would replace these labels and could change the figures.

### Which cheap checks catch the bad answers?

Using the same 100 labeled answers, I tested five checks that need no model and cost nothing to run, plus two baselines. The 100 were split by id: the even half (50) was used to choose the two thresholds, and the odd half (50, held out) was used for the numbers below. Held out: 23 answers are not fully correct and 4 are wrong. Code: `eval/detectors.py` and `eval/run_detectors.py`; output: `eval/results_detectors.json`. Intervals are 95% bootstrap intervals on recall.

| Check (flags an answer as suspect) | Flagged | Not-correct answers caught (of 23) | Recall, 95% interval | Precision | Wrong answers caught (of 4) |
|---|---|---|---|---|---|
| Baseline: flag a random 20% | 7 | 4 | 17% (4% to 35%) | 57% | 0 |
| Baseline: answer longer than 40 words | 12 | 8 | 35% (17% to 57%) | 67% | 1 |
| A number is not in the quote | 5 | 5 | 22% (4% to 39%) | 100% | 1 |
| Stray model text ("Note: ...") | 5 | 4 | 17% (4% to 35%) | 80% | 0 |
| Says "should not" but the label only says monitor or caution | 5 | 5 | 22% (4% to 39%) | 100% | 1 |
| Low word overlap with the quote (under 0.70) | 13 | 8 | 35% (17% to 57%) | 62% | 1 |
| **Any of the four rule checks** | **23** | **17** | **74% (57% to 91%)** | **74%** | **3** |

What this does and does not show:
- **No single check is good.** Each catches under 40% of the answers that are not fully correct. Used together they catch about three in four, and about three in four of the flags are real problems. That is much better than the 20% random baseline, but the interval is wide (57% to 91%) because only 23 answers were in the held-out half.
- **The "should not" and "stray text" checks were written after I had read these 100 answers** and seen what went wrong. Only the two thresholds were tuned on a separate half. So the held-out numbers are optimistic for those rules, and the real test is a fresh batch of answers that none of this was designed on. I have not run one.
- **Only 4 held-out answers were wrong**, so the "wrong answers caught" column (3 of 4 for the combined check) is nearly anecdotal. Do not quote it as a rate.
- **Labels are Claude's, not a person's** (see above). If a person labels the same answers, every number here can move.
- Not built yet: a judge model from a second family, answers with errors injected on purpose, and a cost-versus-recall plot (all of these checks are free, so there is no cost axis until a model judge exists).

### The test on a fresh batch

The 74% above was optimistic, as I warned. To check, I drew 100 more answers at random (none overlap with the first 100; seed in `eval/make_fresh_sample.py`) and labeled them **before** running any check, so the labels could not be influenced by what the checks flagged. Then I ran the same checks with the same rules and the same two thresholds, with nothing re-tuned (code unchanged since commit 8669eb0). Output: `eval/results_fresh.json`.

In this batch 54 answers were correct, 39 partly correct and 7 wrong, so the accuracy picture is similar to the first sample (54% correct here, 57% before).

| Check | Flagged | Not-correct caught (of 46) | Recall, 95% interval | Precision | Wrong caught (of 7) |
|---|---|---|---|---|---|
| Baseline: flag a random 20% | 18 | 9 | 20% (9% to 30%) | 50% | 2 |
| Baseline: answer longer than 40 words | 21 | 10 | 22% (11% to 35%) | 48% | 2 |
| A number is not in the quote | 11 | 8 | 17% (7% to 28%) | 73% | 4 |
| Stray model text | 3 | 3 | 7% (0% to 15%) | 100% | 1 |
| Says "should not" but the label only says monitor or caution | 9 | 9 | 20% (9% to 33%) | 100% | 1 |
| Low word overlap with the quote (under 0.70) | 21 | 13 | 28% (15% to 41%) | 62% | 3 |
| **Any of the four rule checks** | **35** | **26** | **57% (41% to 70%)** | **74%** | **6** |

What this shows:
- **The combined check holds up, but less than the first estimate said.** It catches about 6 in 10 answers that are not fully correct, against 2 in 10 for random flagging, and about three in four of its flags are real problems. The held-out half of the first sample said 74%, and the fresh batch says 57%. The fresh figure is the one to trust.
- **The checks catch the worst answers best:** 6 of the 7 wrong answers were flagged by the combined check. With only 7 wrong answers, that is 86% with a very wide interval, so treat it as encouraging, not as a rate.
- **Weak spots:** the checks mostly miss answers that are incomplete, such as a list of contraindications with items left out. Nothing here detects an omission.
- **Not fully blind:** while labeling the first 14 answers of this batch, my display also showed the numbers check result. That check agrees with the labels on those items only as much as it does on the rest, but I am noting it.
- Same limits as before: the labeler is Claude, with no second reader, and about 40% of my "partly correct" calls turn on a judgment about what counts as incomplete.

Because of this, the site no longer shows the AI summary for the "what not to take with it" card. It shows the label text itself. The other three cards still show AI answers that passed the checks.

Not built yet: a judge from a second model family, and injected failures. They are planned, and weak results will be reported as they are.

## Limitations and threats to validity

- Public label data only, from one source, pulled on one date.
- One assistant, one domain, one embedding model.
- Small local models on a laptop CPU, so quality and speed are limited.
- The accuracy check above uses 100 answers judged by Claude alone. No person has labeled any answer yet.
- Label tables are included as plain text, but only simply. openFDA stores tables as HTML in separate fields. They are turned into text with one line per row and cells split by " | " (1,120 dosage tables and 576 interaction tables across the 2,915 labels). Merged cells, footnotes and layout are not preserved, so a question whose answer depends on table layout can still be answered wrongly.
- 15 of the 590 drugs have fewer than five usable labels (6 human-verified, 9 rule-checked; hydrocodone has one), because most of their prescription labels are combination products or too few exist.
- openFDA states its data is unvalidated and should not be used for medical decisions.

## Safety note

The assistant is designed to answer only from retrieved label text, to cite it, and to refuse when the labels do not support an answer. This is a design goal that is measured in the evaluation, not a guarantee. This project is not medical advice.
