# code

```
build/      metafile.py runs the build and the analysis in order. demographics.py, utilities.py and db_schema.py are
            oi-build copies; wages.py is ours. synthetic_db/ makes the participant lists and the synthetic bank.
            The pipeline does not call ../generators/.
analysis/   tables.py and figure1.py: data/derived into results/; paper/results.tex puts them in one PDF.
```

Run: `python code/build/metafile.py` (from any folder).
