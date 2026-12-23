# analysis

Python scripts that read data/derived and write the tables and figures to results/. The build's metafile runs them.

- tables.py: Table 1 (the participants: N, % female, race, age at enrollment, pre-program earnings, treated and control)
  and Table 2 (mean W-2 over event years 2 to 5: treated minus control per program-site cell, averaged by number
  treated), as LaTeX.
- figure1.py: the paper's Figure 1, panels A-D, as PDFs (results/figure1_panelA.pdf, ...).
- paper/results.tex puts them in one PDF; the metafile runs pdflatex.
