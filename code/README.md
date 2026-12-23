# code

```
build/      Python scripts that pull what the analysis needs from the databank into data/derived.
            metafile.py runs them in order. income.py and demographics.py are copied from oi-build,
            with what they import (utilities.py, db_schema.py). filepaths.py names every path.
            synthetic_db/ makes the participant lists and the synthetic bank (a general population with the participants
            planted in it), which the metafile runs once (SYNTHETIC). The pipeline does not call ../../generators/.
analysis/   tables.py and figure1.py: data/derived into the tables and figures in results/; paper/results.tex
            puts them in one PDF.
```

Run: `python code/build/metafile.py` (from any folder).
