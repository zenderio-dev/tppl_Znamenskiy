PYTHON ?= python
FILE ?= demo.pas
TESTFLAGS ?= -q

all: run

run:
	$(PYTHON) main.py "$(FILE)"

test:
	$(PYTHON) -m pytest $(TESTFLAGS)

coverage:
	$(PYTHON) -m coverage run --branch --source=interpreter -m pytest $(TESTFLAGS)
	$(PYTHON) -m coverage report -m

clean:
	rm -f .coverage
	rm -rf htmlcov .pytest_cache __pycache__ interpreter/__pycache__ tests/__pycache__

.PHONY: all run test coverage clean
