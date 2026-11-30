PYTHON ?= python3
export PYTHONPATH := $(CURDIR):$(CURDIR)/prototype:$(CURDIR)/eval

RAW_DRILL_DIR := eval/results/raw
LEAN_DIR := $(CURDIR)/lean
GATEWAY_DIR := $(CURDIR)/gateway
OPA_BIN ?= $(GATEWAY_DIR)/.bin/opa

.PHONY: measure measure-m1 measure-m2 measure-m3 measure-m4 measure-m5 measure-r7 measure-baselines measure-drills measure-positive-controls generate drift test-prototype measure-audit-anchor measure-halt-os test-eval lean-check gateway-run paper artifact-sync artifact-hygiene

lean-check:
	cd $(LEAN_DIR) && PATH="$$HOME/.elan/bin:$$PATH" lake build
	bash $(LEAN_DIR)/scripts/check_no_sorry.sh
	cd $(LEAN_DIR) && PATH="$$HOME/.elan/bin:$$PATH" lake env lean scripts/print_axioms.lean | tee $(LEAN_DIR)/axioms-print.txt

$(OPA_BIN):
	mkdir -p $(GATEWAY_DIR)/.bin
	curl -fsSL -o $(OPA_BIN) https://openpolicyagent.org/downloads/v1.0.0/opa_linux_amd64_static
	chmod +x $(OPA_BIN)

gateway-run: $(OPA_BIN)
	OPA_BIN=$(OPA_BIN) $(PYTHON) $(GATEWAY_DIR)/measure_gateway.py

measure: measure-run-begin measure-m1 measure-m2 measure-m3 measure-m4 measure-m5 measure-r7 measure-baselines measure-drills measure-positive-controls gateway-run measure-run-finalize generate

measure-run-begin:
	$(PYTHON) eval/begin_measure_run.py

measure-run-finalize:
	$(PYTHON) eval/finalize_measure_run.py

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

measure-r7: $(OPA_BIN)
	OPA_BIN=$(OPA_BIN) $(PYTHON) eval/measure_r7_policy.py

measure-baselines:
	$(PYTHON) eval/measure_baselines.py

measure-positive-controls:
	$(PYTHON) eval/measure_positive_controls.py

measure-drills:
	$(PYTHON) eval/measure_audit_anchor_attacks.py --seeds 11,22,33 --output-dir $(RAW_DRILL_DIR) --allow-repo-output --skip-env-record
	$(PYTHON) eval/measure_halt_os.py --seeds 11,22,33 --trials 3 --worker measured_suite --output-dir $(RAW_DRILL_DIR) --allow-repo-output --skip-env-record
	$(PYTHON) eval/write_reference_drills.py

generate:
	$(PYTHON) eval/generate_macros.py

drift:
	$(PYTHON) eval/test_drift.py

test-prototype:
	cd prototype && $(PYTHON) -m unittest discover -v

test-eval:
	$(PYTHON) eval/test_output_dir.py

measure-audit-anchor:
	$(PYTHON) eval/measure_audit_anchor_attacks.py --seeds 11,22,33 --output-dir /tmp/provable-agent-governance-eval

measure-halt-os:
	$(PYTHON) eval/measure_halt_os.py --seeds 11,22,33 --trials 3 --worker measured_suite --output-dir /tmp/provable-agent-governance-eval

paper:
	chmod +x paper/build.sh && paper/build.sh

artifact-hygiene:
	bash scripts/check_artifact_hygiene.sh

artifact-sync:
	rm -rf artifact/prototype artifact/eval artifact/lean artifact/gateway
	mkdir -p artifact/paper/generated artifact/evaluation
	cp -r prototype artifact/
	cp -r eval artifact/
	cp -r lean artifact/
	rm -rf artifact/lean/.lake
	cp -r gateway artifact/
	rm -rf artifact/gateway/.bin
	find artifact -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	cp Makefile artifact/
	cp evaluation/MEASUREMENT_PROTOCOL.md artifact/evaluation/
	cp paper/generated/eval-macros.tex artifact/paper/generated/
	cp paper/generated/artifact-macros.tex artifact/paper/generated/ 2>/dev/null || true