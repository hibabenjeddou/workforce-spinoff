# tests

Tests for code written in this project (not for the copied oi-build modules, which have their own tests in
that repo). Run from the project root: `python -m pytest tests`.

- the synthetic participant list: one RCT per person, every pik in the databank, birth cohorts in range
- the build outputs: one row per person-year, relative-year stacking lines up on enrollment year
- the analysis: every released cell traces to the release workbook, none typed by hand
