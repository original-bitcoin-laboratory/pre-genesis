PYTHON ?= python3

.PHONY: fetch verify status test

fetch:
	./scripts/fetch-artifacts.sh

verify:
	python3 ./scripts/verify-artifacts.py

status:
	@cat docs/STATUS.md

test:
	$(PYTHON) -m pytest -q tests
