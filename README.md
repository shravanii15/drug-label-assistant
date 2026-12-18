# Healthcare label assistant, with measured failure detection

> **Work in progress.** Sections marked "Not built yet" have no results to report. This README only states numbers that came from a real run.

> **Not medical advice.** This is a portfolio project. It must not be used to make decisions about medication or health. Always ask a pharmacist or doctor.

**Live site:** https://shravanii15.github.io/drug-label-assistant/ (static pages on GitHub Pages; tests run on every push)

## What it is

A drug-label assistant that answers from FDA labels, cites its source, and refuses when the labels do not support an answer. The main work is an evaluation: when the assistant is wrong, which cheap checks catch it, which ones miss it, and what does catching more cost?

## Demo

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

Then open http://127.0.0.1:8000. Not built yet: the "Can you beat the detectors?" game, the results page and a recorded walkthrough.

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

Not built yet: the evaluation harness (detectors compared against baselines, a second-model judge, injected failures, a hand-labeled sample, confidence intervals). It is planned, and weak results will be reported as they are.

## How to run

Setup on Windows, from the project folder:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest
```

Pull and load the data (needs a free openFDA API key in a `.env` file as `OPENFDA_API_KEY=...`):

```
.venv\Scripts\python -m ingest.check_drugs     # checks every drug against openFDA
.venv\Scripts\python -m ingest.fetch_labels    # dated raw snapshot into data/raw/
.venv\Scripts\python -m ingest.load_duckdb     # raw snapshot into data/warehouse.duckdb
```

Build and test the models with dbt (run from the `dbt` folder):

```
..\.venv\Scripts\dbt seed --profiles-dir .
..\.venv\Scripts\dbt run --profiles-dir .
..\.venv\Scripts\dbt test --profiles-dir .
```

Current test counts: 106 pytest tests (all pass; the 23 browser-search tests run inside one of them) and 52 dbt tests (48 pass, 4 warnings, 0 fail). The warnings are real: 6 of 2,915 labels have a blank section (1 contraindications, 1 dosage, 3 drug interactions, 1 indications) even though openFDA reported the field as present.

A single reproduce command and a Makefile are not built yet.

## Data sources

| Source | Link | Pulled | What we use |
|---|---|---|---|
| openFDA drug label API | https://open.fda.gov/apis/drug/label/ | 2026-12-01 and 2026-12-17 | Human prescription drug labels |

Two snapshots are loaded: 986 labels for the first 200 drugs (2026-12-01) and 1,929 labels for 390 more (2026-12-17), 2,915 labels for 590 generic drugs in all. Each drug has up to 5 single-ingredient labels, newest first. The raw files and their SHA-256 hashes are recorded in a manifest. No patient data is used. All data is public.

The drug list has two review statuses, counted separately. 200 drugs are `human_verified`: drafted by a model and then reviewed by the author. 390 are `rule_checked` only: they were added automatically from openFDA's most-labelled generic names and passed rules (a single-ingredient name, at least 5 complete labels), but no person has reviewed them. They have no therapeutic area (`unclassified`), and many are hospital injectables, because the ranking is by label count, not by how well known a drug is. Each drug records who or what checked it and when (see `ingest/drugs.csv`). Drugs that failed a label availability check are logged with the reason in `ingest/drugs_removed.csv`.

## Limitations and threats to validity

- Public label data only, from one source, pulled on one date.
- One assistant, one domain, one embedding model.
- Small local models on a laptop CPU, so quality and speed are limited.
- A small hand-labeled set is planned for checking detectors on real errors. Its size is not known yet.
- Label tables are included as plain text, but only simply. openFDA stores tables as HTML in separate fields. They are turned into text with one line per row and cells split by " | " (1,120 dosage tables and 576 interaction tables across the 2,915 labels). Merged cells, footnotes and layout are not preserved, so a question whose answer depends on table layout can still be answered wrongly.
- 15 of the 590 drugs have fewer than five usable labels (6 human-verified, 9 rule-checked; hydrocodone has one), because most of their prescription labels are combination products or too few exist.
- openFDA states its data is unvalidated and should not be used for medical decisions.

## Safety note

The assistant is designed to answer only from retrieved label text, to cite it, and to refuse when the labels do not support an answer. This is a design goal that is measured in the evaluation, not a guarantee. This project is not medical advice.
