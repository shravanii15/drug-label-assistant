# Healthcare label assistant, with measured failure detection

> **Work in progress.** Sections marked "Not built yet" have no results to report. This README only states numbers that came from a real run.

> **Not medical advice.** This is a portfolio project. It must not be used to make decisions about medication or health. Always ask a pharmacist or doctor.

## What it is

A drug-label assistant that answers from FDA labels, cites its source, and refuses when the labels do not support an answer. The main work is an evaluation: when the assistant is wrong, which cheap checks catch it, which ones miss it, and what does catching more cost?

## Demo

Two static pages exist, with no framework and no server-side code.

- **Ask** (`index.html`): pick one of 200 drugs, type a question, and see the best-matching passages from that drug's FDA label, with matched words highlighted and a link to the full official label on DailyMed. It is a keyword search over the label text. No AI model writes the answer, so nothing can be made up, but it also does not understand meaning: it can miss a passage that uses different words and can show a loose match. It searches four label sections only (indications, dosage, contraindications, drug interactions). Its search code has unit tests, but how often it finds the right passage has not been measured yet.
- **Coverage** (`coverage.html`): which label sections exist for each drug, built from the dbt tables.

The assistant that writes a cited answer or refuses is built as tested code (`rag/`) but has not been run with the real model yet, and it is not on the page.

Not measured yet: load time over a real network, and how the Ask page looks on every device. A public hosted URL is not set up yet.

To view it locally:

```
.venv\Scripts\python -m app.export_passages
.venv\Scripts\python -m app.export_coverage
cd app\site
..\..\.venv\Scripts\python -m http.server 8000
```

Then open http://127.0.0.1:8000. Not built yet: the "Can you beat the detectors?" game, the results page and a recorded walkthrough.

## Results

Not built yet. The first results table will come from the evaluation harness (planned for week 4), reported on a held-out set with bootstrap intervals. Weak results will be reported as they are.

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

Current test counts: 74 pytest tests (all pass) and 52 dbt tests (51 pass, 1 warning). The warning is real: 2 of 986 labels have a blank drug-interactions section even though openFDA reported the field as present. Neither is the label the assistant reads.

A single reproduce command and a Makefile are not built yet.

## Data sources

| Source | Link | Pulled | What we use |
|---|---|---|---|
| openFDA drug label API | https://open.fda.gov/apis/drug/label/ | 2026-12-01 | Human prescription drug labels |

The current snapshot holds 986 labels for 200 generic drugs, up to 5 single-ingredient labels per drug, newest first. The raw files and their SHA-256 hashes are recorded in a manifest. No patient data is used. All data is public.

The drug list was drafted by a model and then reviewed by the author. Each drug records who reviewed it and when (see `ingest/drugs.csv`). Drugs that failed a label availability check are logged with the reason in `ingest/drugs_removed.csv`.

## Limitations and threats to validity

- Public label data only, from one source, pulled on one date.
- One assistant, one domain, one embedding model.
- Small local models on a laptop CPU, so quality and speed are limited.
- A small hand-labeled set is planned for checking detectors on real errors. Its size is not known yet.
- Label tables are included as plain text, but only simply. openFDA stores tables as HTML in separate fields. They are turned into text with one line per row and cells split by " | " (74 dosage tables and 48 interaction tables among the 200 labels the assistant reads). Merged cells, footnotes and layout are not preserved, so a question whose answer depends on table layout can still be answered wrongly.
- Six drugs have fewer than five usable labels (hydrocodone has one), because most of their prescription labels are combination products.
- openFDA states its data is unvalidated and should not be used for medical decisions.

## Safety note

The assistant is designed to answer only from retrieved label text, to cite it, and to refuse when the labels do not support an answer. This is a design goal that is measured in the evaluation, not a guarantee. This project is not medical advice.
