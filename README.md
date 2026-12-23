# workforce-spinoff

Spin-off analyses of six workforce RCTs (ERA, SEIS, WorkAdvance, STED, Year Up PACE, Year Up PTC), built on oi-build.
The first pass makes two things:

1. `paper/results.pdf`: Table 1 (participants), Table 2 (effects on earnings), Figure 1 (event studies).
2. `paper/how_it_works.tex`: a plain-language account of how the results are put together.

The only input from the workforce project is the participant list. Everything else comes from the databank. Outside
Census the databank is synthetic.

```
participant lists + databank  ->  build  ->  data/derived  ->  analysis  ->  results/  ->  paper/results.pdf
```

## Layout

```
code/
  build/              metafile.py runs everything; wages.py (ours); demographics.py, utilities.py, db_schema.py
                      (oi-build copies); cpi.py; filepaths.py names every path
    synthetic_db/     make_participants.py (participant lists), make_databank.py (synthetic bank), effects.py;
                      outside only
  analysis/           tables.py (Tables 1, 2), figure1.py (Figure 1 panels)
  DECISIONS.md        every choice, one numbered line each
  REQUEST.md          the user's requests, one line each
generators/           a colleague's generator scripts, kept as committed; the pipeline does not call them
data/raw/             the databank                                             gitignored
data/derived/         the participant lists and build outputs                  gitignored
results/              tables and figures                                       gitignored
paper/                results.tex, how_it_works.tex (build files gitignored)
.claude/skills/       project-code-rules, how-it-works-doc (tracked); ire-coding (local)
```

oi-build copies start with a line naming their source; changes are marked below it. The oi-build repo is never edited.

## Rules for the outside

- Only synthetic data is ever committed or referenced. No raw tax variable names, values or counts in code comments,
  docs, commit messages or issues.
- `data/` and `results/` never enter git.
- The de-identified program files are read in place, never copied or changed.

## Running it

```bash
pip install -r code/build/requirements.txt
export WF_DEIDENTIFIED=".../workforce_training/data/raw"     # the de-identified program folders
python code/build/metafile.py
```

`SYNTHETIC` in the metafile: `"if missing"` makes the participant lists and bank once, `"remake"` makes them again,
`None` inside Census.

## The steps

- **Participant lists** (`make_participants.py`). List 1: everyone in the six de-identified files, one row per person
  per trial, with `in_window`. List 2: List 1 in window, with a fake pik (birth year plus five digits).
- **Synthetic bank** (`make_databank.py`). oi-build's generator: 100 background people per birth cohort 1900-2017,
  with the List 2 participants among them. Treated wages carry their site's RCT estimate from event year 1.
- **Demographics** (`demographics.py`). Gender, race, Hispanic origin: a person's most common value in the bank.
- **Wages** (`wages.py`). One row per participant per event year. W-2 wages summed over employers; a year with no W-2
  is 0; 2025 dollars, top-coded at $200,000.
- **Event years.** The build keeps -5 to 12 (`event_window=[-5, 12]` on the metafile's wages line). Figure 1 panels A
  and B show -4 to 10 (2010-2024, year 0 shown as 2014); C and D are in calendar years. Pre-period -3 to -1, outcome
  years 2 to 5.
- **Analysis** (`tables.py`, `figure1.py`). Raw treated minus control. Table 2 averages program-site cells weighted by
  number treated. The paper's DML series are not drawn.
