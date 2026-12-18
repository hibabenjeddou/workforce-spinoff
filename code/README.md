# code

```
build/      Python. metafile.py runs the modules in order; modules/ holds the oi-build copies (income,
            demographics, and what they import) and filepaths.py, where every path lives.
analysis/   Stata. metafile.py runs one do-file per table or figure from modules/, then disclose_check.do.
            programs/ holds the oi-build disclosure commands and filepaths.do.
```

Run from the project root:

    python code/build/metafile.py        # data/raw -> data/derived
    python code/analysis/metafile.py     # data/derived -> output/results, output/figures, output/support

Or `make -C code`. See the root README for the layout and the outside-data rules.
