.PHONY: preflight render lab baseline collect test clean manifest fault-inject fault-repair

VARIANT ?= configs/variant/active.yml

# ---------------------------------------------------------------------------
# preflight: verify the host actually has what this project needs before
# anything else runs. Run this first — see README.md.
# ---------------------------------------------------------------------------
preflight:
	@echo "== python dependencies =="
	-pip install -r requirements.txt --break-system-packages -q
	@echo "== tool versions =="
	-docker --version
	-containerlab version
	-nft --version
	-suricata --build-info | head -1
	-python3 --version
	-python3 -c "import pytest, yaml; print('pytest', pytest.__version__, 'pyyaml', yaml.__version__)"
	@echo "== docker privilege / nested-net sanity =="
	-docker run --rm --privileged alpine:3.20 sh -c "echo privileged-container-ok"

# ---------------------------------------------------------------------------
# render: regenerate every addressing-dependent artifact from the variant
# file. This is the ONLY step that should change when swapping to a hidden
# addressing variant: `make render VARIANT=configs/variant/hidden.yml`
# ---------------------------------------------------------------------------
render:
	python3 topology/render.py --variant $(VARIANT) --out-root .

# ---------------------------------------------------------------------------
# lab: build the range from zero. No manual node configuration — everything
# a node needs is either baked into topology.clab.yml's exec/binds or
# applied by nftables.conf / frr.conf, all of which are render outputs.
# ---------------------------------------------------------------------------
lab: render
	containerlab deploy --topo topology.clab.yml --reconfigure

baseline:
	docker exec clab-$$(grep '^name:' topology.clab.yml | awk '{print $$2}')-gateway nft -f /etc/nftables.conf

collect:
	bash scripts/collect-state.sh

# ---------------------------------------------------------------------------
# test: full acceptance suite -> machine-readable JUnit XML at the exact
# deliverable path test-results.xml
# ---------------------------------------------------------------------------
test: lab
	python3 -m pytest tests/ -v --junitxml=test-results.xml

# ---------------------------------------------------------------------------
# clean: destroy the range entirely. Does NOT delete rendered config (those
# regenerate deterministically from the variant file on the next `make lab`)
# but does remove containerlab's lab directory / state.
# ---------------------------------------------------------------------------
clean:
	-containerlab destroy --topo topology.clab.yml --cleanup
	rm -rf clab-*

# ---------------------------------------------------------------------------
# manifest: regenerate manifest.sha256 over the submission root. Run this
# LAST, after every other file is final — per submission-contract.md, a
# hash must never be carried over after a file move/rename.
# ---------------------------------------------------------------------------
manifest:
	find . -type f ! -name manifest.sha256 -print0 | sort -z | xargs -0 shasum -a 256 > manifest.sha256

# ---------------------------------------------------------------------------
# fault-inject / fault-repair: apply / revert one of the four fault
# git-patches under faults/. Usage: make fault-inject N=1
# ---------------------------------------------------------------------------
fault-inject:
	bash faults/fault-$(N)/inject.sh

fault-repair:
	bash faults/fault-$(N)/repair.sh
