# make            lists the targets
# make run SYSTEM=taigihakka FORMS="HAN TL" ARGS=--by-word
SYSTEM ?= taigikeyboard
FORMS ?= HAN TL
ARGS ?=
PORT ?= 8000
UV := uv run python

.DEFAULT_GOAL := help
.PHONY: help all set run resources score page serve check test lint clean

help: ## List the targets
	@awk -F ':.*## ' '/^[a-z]+:.*## / {printf "  make %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

all: score page ## Score the raw outputs and build the page

set: ## Rebuild rows.jsonl and its checksums from source.txt (needs ../taigi-corpus)
	$(UV) corpus/rows.py sets/c1/source.txt sets/c1/rows.jsonl
	cd sets/c1 && shasum -a 256 source.txt rows.jsonl > SHA256SUMS

run: ## Type the set into SYSTEM's engine; FORMS="HAN HL TL", ARGS="--toned --by-word"
	$(UV) runner/engine.py systems/$(SYSTEM).json --form $(FORMS) $(ARGS)

resources: ## Measure SYSTEM's memory, CPU and time per key; run nothing else meanwhile
	$(UV) runner/engine.py systems/$(SYSTEM).json --resources

score: ## Raw outputs -> results/scores.json and scores.md
	$(UV) score/score.py results > /dev/null

page: ## results/ -> dist/
	$(UV) page/build.py dist

serve: page ## Build the page and serve it on localhost, PORT=8000
	$(UV) -m http.server $(PORT) --bind 127.0.0.1 --directory dist

check: ## What CI checks: the set is the frozen one, the scores follow from the outputs
	cd sets/c1 && shasum -a 256 -c SHA256SUMS
	$(MAKE) score
	git diff --exit-code results

test: ## The tests (the input methods and ../taigi-corpus are needed for all of them)
	$(UV) -m unittest discover tests

lint: ## Ruff
	uvx ruff check .

clean: ## Delete the built page
	rm -rf dist
