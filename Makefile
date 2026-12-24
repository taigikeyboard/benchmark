# make            lists the targets
# make run SYSTEM=taigihakka FORMS="HAN TL" ARGS=--by-word
SET ?= c2
SYSTEM ?= taigikeyboard
FORMS ?= HAN TL
ARGS ?=
PORT ?= 8000
UV := uv run python

.DEFAULT_GOAL := help
.PHONY: help all set run performance words score page serve check test lint clean

help: ## List the targets
	@awk -F ':.*## ' '/^[a-z]+:.*## / {printf "  make %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

all: score page ## Score the raw outputs and build the page

set: ## Rebuild c2's rows.jsonl and checksums from source.txt (needs ../taigi-corpus)
	$(UV) corpus/drawn.py sets/c2
	cd sets/c2 && shasum -a 256 drawn.tsv source.txt rows.jsonl > SHA256SUMS

run: ## Type the set into SYSTEM's engine; FORMS="HAN HL TL", ARGS="--toned --by-word"
	$(UV) runner/engine.py systems/$(SYSTEM).json --set sets/$(SET) --form $(FORMS) $(ARGS)

performance: ## Measure SYSTEM's time per key, start, memory and size; run nothing else meanwhile
	$(UV) runner/engine.py systems/$(SYSTEM).json --set sets/$(SET) --performance

words: ## Look every word of sets/w1 up in all input methods, and count their dictionaries
	$(UV) runner/words.py $(foreach s,taigikeyboard taiwanesetaigi taiwanesetaigi-no-word-mode taigihakka,systems/$(s).json)

score: ## Raw outputs -> scores.json and scores.md of SET=c2
	$(UV) score/score.py results/$(SET) > /dev/null

page: ## results/ -> dist/
	$(UV) page/build.py dist

serve: page ## Build the page and serve it on localhost, PORT=8000
	$(UV) -m http.server $(PORT) --bind 127.0.0.1 --directory dist

check: ## What CI checks: the sets are the frozen ones, the scores follow from the outputs
	cd sets/c1 && shasum -a 256 -c SHA256SUMS
	cd sets/c2 && shasum -a 256 -c SHA256SUMS
	cd sets/w1 && shasum -a 256 -c SHA256SUMS
	$(MAKE) score SET=c1
	$(MAKE) score SET=c2
	git diff --exit-code results

test: ## The tests (the input methods and ../taigi-corpus are needed for all of them)
	$(UV) -m unittest discover tests

lint: ## Ruff
	uvx ruff check .

clean: ## Delete the built page
	rm -rf dist
