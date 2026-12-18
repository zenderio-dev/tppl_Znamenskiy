FILE ?= demo.glow
PORT ?= /dev/ttyUSB0

.PHONY: run test device clean

run:
	python3 main.py "$(FILE)"

test:
	python3 -m pytest -q tests

device:
	python3 main.py "$(FILE)" --port "$(PORT)"

clean:
	rm -rf __pycache__ interpreter/__pycache__ tests/__pycache__ .pytest_cache
