# Makefile: this project's build, then its analysis, in order, and at the same time where they allow.
# Optional: each metafile runs on its own just as well (see README.md).
#
#     make                 the build, then the analysis (which discloses as it goes)
#     make -j4             up to four steps at once: build lines that don't need each other, and the
#                          analysis as soon as the build files its modules read are written
#     make build           the build only
#     make analysis        the analysis only, once what it reads is built
#     make plan            each build step and what it waits for
#
# Run it from this folder, or with make -C code from the project's root. A step already done is not run
# again, and a step whose code changed is. The build's order comes from build/metafile.py itself
# (build/modules/build_plan.py), so a line added there is picked up here with nothing to change in this file.

# The project's root, found by looking up from here. It stays a relative path, since make cannot handle
# the spaces an absolute one may hold.
ROOT := $(firstword $(foreach d,.. ../..,$(if $(wildcard $(d)/code/build/metafile.py),$(d))))
PYTHON ?= $(firstword $(wildcard $(ROOT)/.venv/Scripts/python.exe $(ROOT)/.venv/bin/python) python)

# quoted, so PYTHON may be a path with spaces in it: PYTHON="C:/Users/me/My Files/.venv/Scripts/python.exe"
BUILD := "$(PYTHON)" build/metafile.py
ANALYZE := "$(PYTHON)" analysis/metafile.py
PLAN := data/derived/steps.mk
ANALYZED := $(ROOT)/output/analysis/disclose_check.log

.PHONY: all build analysis plan
.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

# one rule per line of build/metafile.py, which it writes for make whenever it changes
$(ROOT)/$(PLAN): build/metafile.py
	$(BUILD) --plan $(PLAN)
include $(ROOT)/$(PLAN)

all: $(BUILD_OUTPUTS) $(ANALYZED)

# every build output is stale once the metafile, or a module, changes
$(BUILD_OUTPUTS): build/metafile.py $(wildcard build/modules/*.py)

build: $(BUILD_OUTPUTS)

# The .dta files the analysis modules name under $build: the analysis waits for these and not for the rest
# of the build. If they name none, it waits for all of it.
comma := ,
ANALYSIS_WORDS := $(subst ", ,$(subst $(comma), ,$(foreach f,$(wildcard analysis/modules/*.do),$(file < $(f)))))
ANALYSIS_READS := $(sort $(notdir $(filter %.dta,$(foreach w,$(ANALYSIS_WORDS),$(if $(findstring build/,$(w)),$(w))))))
ANALYSIS_INPUTS := $(or $(addprefix $(ROOT)/data/derived/,$(ANALYSIS_READS)),$(BUILD_OUTPUTS))

# the analysis discloses as it goes: the log of its last line, disclose_check, is what make follows, and a
# module that stops on an error stops the run before that line, so the analysis is run again next time
$(ANALYZED): $(ANALYSIS_INPUTS) analysis/metafile.py $(wildcard analysis/*.do analysis/modules/*.do analysis/programs/*)
	$(ANALYZE)

analysis: $(ANALYZED)

plan: $(ROOT)/$(PLAN)
	$(info $(file < $<))
	$(info analysis waits for: $(ANALYSIS_INPUTS))
