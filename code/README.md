# code

```
build/      Python scripts that pull what the analysis needs from the databank into data/derived.
            metafile.py runs them in order. income.py and demographics.py are copied from oi-build,
            with what they import (utilities.py, db_schema.py, build_plan.py). filepaths.py is ours.
analysis/   Scripts that turn data/derived into the tables and figures in results/. To be written.
```

Run from the project root: `python code/build/metafile.py`.
