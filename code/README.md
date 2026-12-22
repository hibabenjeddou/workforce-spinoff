# code

```
build/      Python scripts that pull what the analysis needs from the databank into data/derived.
            metafile.py runs them in order. income.py and demographics.py are copied from oi-build,
            with what they import (utilities.py, db_schema.py). filepaths.py names every path.
            synthetic_db/ makes the participant lists and the synthetic bank, which the metafile runs once (SYNTHETIC).
analysis/   Scripts that turn data/derived into the tables and figures in results/. To be written.
```

Run: `python code/build/metafile.py` (from any folder).
