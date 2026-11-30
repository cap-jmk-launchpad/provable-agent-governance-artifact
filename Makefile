PYTHON ?= python3
export PYTHONPATH := $(CURDIR):$(CURDIR)/prototype:$(CURDIR)/eval

.PHONY: measure measure-m1 measure-m2 measure-m3 measure-m4 measure-m5 generate drift test-prototype test-eval

measure: measure-m1 measure-m2 measure-m3 measure-m4 measure-m5 generate

measure-m1:
	$(PYTHON) eval/measure_m1_revocation.py

measure-m2:
	$(PYTHON) eval/measure_m2_halt.py

measure-m3:
	$(PYTHON) eval/measure_m3_audit.py

measure-m4:
	$(PYTHON) eval/measure_m4_delegation.py

measure-m5:
	$(PYTHON) eval/measure_m5_injection.py

generate:
	$(PYTHON) eval/generate_macros.py

drift:
	$(PYTHON) eval/test_drift.py

test-prototype:
	cd prototype && $(PYTHON) -m unittest discover -v

test-eval:
	$(PYTHON) eval/test_output_dir.py