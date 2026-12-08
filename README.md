# DTIX-SIC Journal Companion

Code accompanying the paper **“An Information-Centric Architecture with
Contract-Based Validation for Semantic Interoperability between Digital
Twins.”** This repository contains the bounded Python implementation and
wind-gearbox experiment used to evaluate contract-based validation across
Maintenance and Operations consumers.

The software maps producer data into a BPOC RDF graph, validates graph
structure with SHACL, evaluates versioned Semantic Information Contracts (SICs),
and creates consumer-specific payloads only when the corresponding profile
accepts.

## Scope

The journal experiment provides separate `maintenance-rul` and `operations-rul`
profiles, an explicit producer-to-BPOC mapping, journal SHACL shapes, and
consumer mappings. The two profiles use different confidence and freshness
thresholds. These thresholds are experimental settings, not industry standards
or empirically validated service levels.

SIC acceptance indicates that represented data satisfies configured contract
conditions. It does not establish sensor or model accuracy, producer trust,
cybersecurity, maintenance safety, or operational suitability. Mapping is
explicit and producer-specific; the implementation does not provide automatic
ontology alignment, a registry, negotiation, production middleware, or general-
purpose OWL reasoning. Benchmark results are local measurements and should not
be interpreted as production-scale performance claims.

## Requirements

- Python 3.9 or newer
- Dependencies are declared in `pyproject.toml`; the `dev` extra installs the
  test and SHACL-validation tools

## Install and test

From the repository root, create an environment and install the project:

```bash
python -m venv .venv
```

Activate `.venv` for your shell, then run:

```bash
python -m pip install -e ".[dev]"
python -m pytest tests/journal -q
```

To run the complete test suite:

```bash
python -m pytest -q
```

The journal-specific suite contains 67 tests. The test count is reported as a
reference for the staged version, not a guarantee for future revisions.

## Reproduce the experiment

The example workflow is implemented in `src/dtix_sic/journal/`. Run the
profile evaluation, sensitivity analysis, and benchmark from the repository
root:

```bash
python scripts/evaluate_journal_profiles.py
python scripts/journal_sensitivity.py
python scripts/benchmark_journal.py
```

Generated outputs are written under `journal_artifacts/`, which is excluded from
version control. Benchmark measurements depend on the machine, Python runtime,
and workload; retain environment details when reporting results.

## Repository map

- `src/dtix_sic/`: SIC library, BPOC implementation, and journal pipeline
- `src/dtix_sic/journal/`: journal profiles, mapping, SHACL, and consumers
- `src/dtix_sic/journal/shapes/`: journal SHACL constraints
- `ontology/`: BPOC ontology sources
- `tests/`: library tests and journal-specific tests
- `examples/`: runnable examples
- `scripts/`: evaluation, sensitivity, and benchmark runners

## Citation and license

Paper authors, publication metadata, and DOI should be added here when assigned.
This software is released under the MIT License; see `LICENSE`. The software
license is separate from the paper's publication license.
