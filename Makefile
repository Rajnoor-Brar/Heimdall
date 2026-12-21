# Makefile — Heimdall's own build: the framework's apps and the C++ tests (doc:build).
# `heimdall build --framework` is `make all` here. A work dir's build is framework/work.mk; the rules
# both share are framework/make/rules.mk.
#
#   make                        every app, and Herwig's repository
#   make src/<X>.exe            compile one source; the output lands where the convention says
#   make tests                  build the C++ tests       make test   build and run them, then pytest
#   make check                  ruff, mypy, the import layers, then the fast suite: no build (the dev venv, env/devtools.sh)
#   make clean                  remove the apps and the build's intermediates (never the stack's builds)
#
# Conventions, into the loaded stack's part of Himinbjorg (gjallarhorn.sh sets HEIMDALL_APPS and
# HEIMDALL_FORGE: ~/Himinbjorg/apps and ~/Himinbjorg/forge, or stacks/<toolkit>/… for an isolated toolkit's):
#   src/App_<X>.cc              → $HEIMDALL_APPS/App_<X>.exe
#   src/Apps/<X>/main.cc        → $HEIMDALL_APPS/<X>.exe           (the folder's other files are headers it includes)
#   tests/cxx/<X>.cc            → $HEIMDALL_FORGE/tests/<X>.exe
#   <dir>/<X>.cc                → $HEIMDALL_FORGE/make/<dir>/<X>.exe or …/lib<X>.so, only when named
# Intermediates (flags.mk, flags.log, deps/) are in $HEIMDALL_FORGE/make/. The apps are linked against the
# loaded stack, so they live beside it.

HEIMDALL ?= $(CURDIR)
APPS     := $(or $(HEIMDALL_APPS),$(error load Heimdall's environment first (source gjallarhorn.sh): HEIMDALL_APPS is not set))
FORGE    := $(or $(HEIMDALL_FORGE),$(error load Heimdall's environment first (source gjallarhorn.sh): HEIMDALL_FORGE is not set))
MK       := $(FORGE)/make
DEVTOOLS := $(HIMINBJORG)/devtools

out_of   = $(strip \
  $(if $(filter src/App_%.cc,$(1)),$(APPS)/$(basename $(notdir $(1))).exe,\
  $(if $(filter src/Apps/%/main.cc,$(1)),$(APPS)/$(notdir $(patsubst %/,%,$(dir $(1)))).exe,\
  $(if $(filter tests/cxx/%,$(1)),$(FORGE)/tests/$(basename $(notdir $(1))).exe,\
  $(MK)/$(basename $(1)).exe))))
alias_of = $(if $(filter src/Apps/%/main.cc,$(1)),$(patsubst %/,%,$(dir $(1))).exe,$(basename $(1)).exe)
incs_of  = $(if $(filter src/Apps/%,$(1)),-I$(dir $(1)))
goal_src = $(if $(filter src/Apps/%.exe,$(1)),$(1:.exe=)/main.cc,$(basename $(1)).cc)

APP_SRCS   := $(wildcard src/App_*.cc) $(wildcard src/Apps/*/main.cc)
TEST_SRCS  := $(wildcard tests/cxx/*.cc)
PROGRAMS   := $(APP_SRCS) $(TEST_SRCS)
RIVET_SRCS :=
RIVET_OUT  := $(MK)/Rivet

include framework/make/rules.mk

ALL   := $(foreach s,$(APP_SRCS),$(call out_of,$(s)))
TESTS := $(foreach s,$(TEST_SRCS),$(call out_of,$(s)))

# Herwig's repository (framework/standard/tools/herwig): its own install made none, because its defaults need
# the CT14lo/CT14nlo PDF sets (L15). Built here, never in the stack; a failure warns and leaves no file.
HERWIG := $(shell command -v Herwig 2>/dev/null)
ifneq ($(HERWIG),)
HERWIG_HOME := $(patsubst %/bin/Herwig,%,$(HERWIG))
$(APPS)/Herwig/HerwigDefaults.rpo: $(HERWIG)
	@mkdir -p $(@D)
	@cd $(@D) && if Herwig init -L$(HERWIG_HOME)/lib/Herwig -i$(HERWIG_HOME)/share/Herwig \
	    --repo=$(abspath $@) defaults/HerwigDefaults.in > init.log 2>&1; then echo "── $@"; \
	  else rm -f $(abspath $@); echo "warning: Herwig's repository was not built: $$(tail -n 1 init.log)"; fi
ALL += $(APPS)/Herwig/HerwigDefaults.rpo
endif

.PHONY: all tests test test-slow check clean configure list schema docs registry colormaps
all: $(ALL)
tests: $(TESTS)
test: all tests
	@set -e; for t in $(TESTS); do echo "── $$t"; $$t; done
	python3 -m pytest -q -m "not slow"
test-slow: all
	python3 -m pytest -q -m slow
check:                          # the static checks and the fast suite, with the dev venv's tools; never `make all` (V446)
	@test -x "$(DEVTOOLS)/bin/ruff" || { echo "make the dev venv: env/devtools.sh"; exit 2; }
	"$(DEVTOOLS)/bin/ruff" check framework
	"$(DEVTOOLS)/bin/mypy"
	"$(HIMINBJORG)/venv3/bin/python" -m pytest -q tests/test_isolation.py
	"$(HIMINBJORG)/venv3/bin/python" -m pytest -q -m "not slow"
configure:
	env/flags.sh $(FLAGS_MK)
list:
	@printf '%s\n' $(ALL) $(TESTS)
schema:                         # framework/schemas/run.schema.json from run.toml (V55)
	cd framework && $(HIMINBJORG)/venv3/bin/python -m core.errand.schema
colormaps:                      # framework/schemas/style/colormaps_matplotlib.toml, matplotlib's colour maps' names (design plan 21)
	cd framework && $(HIMINBJORG)/venv3/bin/python -m core.primitives.colormaps
docs:                           # the generated pages (docs/reference, CONTEXT.md, MAP.md), from the schema, base.toml, settings.toml and the CLI (V91)
	cd framework && $(HIMINBJORG)/venv3/bin/python -m core.cli.docs
registry:                       # env/packages.sh, the shell's install folders, from the recipes (V123)
	python3 recipes/engine/build_stack.py --packages-sh > env/packages.sh
clean:
	rm -rf $(APPS) $(MK) $(FORGE)/tests

-include $(wildcard $(MK)/deps/*.d)
