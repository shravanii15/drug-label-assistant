# What the finished project will be

Status key: **Built** means it exists and is tested today. **Planned** means it does not exist yet. Nothing marked Planned should be described as finished anywhere else.

## The problem, in one paragraph

People look up drug information all the time: "Can I take this with that?", "What is the usual dose?", "Who should not take it?" The official answers sit in FDA drug labels, which are long, dense and hard to search. An AI assistant could answer in seconds, but a confident wrong answer about a drug can hurt someone. So the real question is not "can an AI answer?" but "how do you know when it is wrong?"

## What this project does about it

It has two halves.

1. **A drug-label assistant.** You ask a question about one of 200 common prescription drugs. It answers only from the FDA label text, shows the exact passage it used, and says "the labels I have do not support an answer" when that is the case. It never answers from memory.
2. **A test harness that measures the assistant.** It asks the assistant hundreds of questions where the right answer is known, including trick questions, and counts how often it is wrong. It then tests cheap checkers (detectors) that try to catch the wrong answers, and reports which ones work, how much they cost, and which ones fail.

The second half is the part most projects skip, and it is what makes this one stand out.

## Who it is for

- **A visitor** (recruiter, hiring manager, classmate) who wants to understand the project in about two minutes without installing anything.
- **An engineer** who wants to check the work: code, tests, data sources, honest limits.
- **Nobody should use it for real medical decisions.** The site says so on every page.

## How the final site will look (Planned, except the coverage page)

A small static website, fast to load, with four pages.

```
 ┌──────────────────────────────────────────────────────────┐
 │ Drug-label assistant + evaluation      [Ask] [Results] [Game] [How it works] │
 │ Not medical advice. Answers come only from FDA labels.   │
 ├──────────────────────────────────────────────────────────┤
 │ 1. ASK                                                   │
 │   Pick a drug [ warfarin v ]                             │
 │   Question    [ What should I avoid taking with it? ]    │
 │                                                          │
 │   Answer: The label lists these interactions ...         │
 │   Source: warfarin label, Drug Interactions section      │
 │           "..exact quoted passage.." [open full label]   │
 │   Status: answered from the label                        │
 │                                                          │
 │   Another question that the labels cannot answer shows:  │
 │   "The labels I have do not support an answer."          │
 └──────────────────────────────────────────────────────────┘
```

**Page 1, Ask (Planned).** Choose a drug, type a question, get a short answer, the quoted source passage, and a clear status: answered, or refused.

**Page 2, Results (Planned).** The honest scorecard.
- A table: how often the assistant is wrong, by type of mistake (wrong drug, changed dose, unsupported claim, contradicts its own source, should have refused).
- A table of detectors: how many wrong answers each catches, with uncertainty ranges, compared against dumb baselines such as "flag everything" and "flag at random".
- A chart of cost versus catch rate, so you can see whether the expensive checker is worth it.
- A plain list of where it fails. Weak results stay in.

**Page 3, Can you beat the detectors? (Planned).** A short game. You see an answer and its source and decide "right or wrong?". Then it shows what the detectors said and whether you or they did better. Everything is precomputed and runs in your browser. Nothing you do is stored.

**Page 4, How it works (Planned).** One diagram of the pipeline, the data sources with dates, the limits, and links to the code.

**Coverage page (Built).** Today's only page. It shows which label sections exist for each of the 200 drugs. It is a data view, not the assistant.

## What happens behind the scenes (so you can explain it)

1. **Data.** FDA labels are downloaded from the public openFDA service, saved as dated files with checksums, and loaded into a local database (Built).
2. **Cleaning.** dbt turns them into tidy tables with automated checks (Built).
3. **Passages.** Each label's key sections are cut into short passages (Built, 2,718 passages).
4. **Search numbers.** Each passage is turned into numbers so similar meanings can be found (In progress, about 1,750 of 2,718 done).
5. **Assistant.** A small local model answers from the top passages, cites them, and refuses when they do not help (Planned).
6. **Evaluation.** Test questions, deliberately injected mistakes, detectors, baselines, held-out scoring (Planned).
7. **Delivery.** Results exported to the static site, automated tests on GitHub, a cloud step and one Spark job on adverse-event data (Planned).

## What a visitor should take away

"This person can build a data pipeline, ship something usable, and, more importantly, measure when an AI is wrong and report it honestly."

## Honest limits to expect

- It covers 200 drugs, not all drugs. It uses the newest label per drug from one dated snapshot.
- It uses small local models, so its answers will be less polished than a big commercial model. That is acceptable because the point is measuring errors, not winning on fluency.
- Tables in labels are included only as simple text.
- All numbers on the Results page will come from real runs. None exist yet.
- The live "ask" page may need to run from precomputed answers rather than a live model, to stay fast and free. If so, the page will say that plainly.

## What you will be able to say about it (only after it is built)

Resume wording waits until the results table exists. Until then, the accurate description is: "building a drug-label question-answering assistant and an evaluation harness; data pipeline and passage index done."
