PY ?= python3

.PHONY: all test quick bench plot clean

all: test bench plot

test:
	$(PY) tests/test_paths.py

quick:
	$(PY) bench/run.py --quick

bench:
	$(PY) bench/run.py

plot:
	$(PY) tools/plot.py

clean:
	rm -rf results/*.csv results/summary.json report/figures/*.png
