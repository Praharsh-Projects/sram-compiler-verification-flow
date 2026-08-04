.PHONY: install lint test verify clean

PYTHON ?= python3

install:
	$(PYTHON) -m pip install -e '.[dev]'

lint:
	$(PYTHON) -m ruff check src tests

test:
	$(PYTHON) -m pytest --cov=sram_compiler_flow --cov-report=term-missing --cov-fail-under=90

verify: lint test
	./scripts/verify.sh

clean:
	rm -rf build .coverage .pytest_cache htmlcov
