PYTHON ?= python3

.PHONY: install lint typecheck test run

install:
	$(PYTHON) -m pip install -e '.[dev]'

lint:
	$(PYTHON) -m ruff check src tests

typecheck:
	$(PYTHON) -m mypy src

test:
	$(PYTHON) -m pytest --cov=src --cov-report=term-missing

run:
	uvicorn quake_router.api.main:app --reload --port 8001
