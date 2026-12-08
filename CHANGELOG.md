# Change Log

## 0.4.0

- Added versioned BPOC core and bounded Energy extension ontologies.
- Added explicit Twin A and nested Twin C RUL mappings and Energy mapping.
- Added executable pySHACL RUL and Energy shapes and six saved validation reports.
- Added computed/RUL and acquired/Energy SIC profiles.
- Added bounded pipeline tests and a stage-level benchmark that records raw timings.

## Corrective pass - 2026-11-02

- Fixed Twin C mapping to preserve confidence and explicitly normalize RUL units.
- Twin C hours remain hours; days are converted to hours; missing and unsupported units are rejected.
- Removed `EnergyConsumption` from BPOC Core 1.0 and retained it only in Energy Extension 1.1.
- Added RDF-level Twin C regression tests and ontology boundary tests.

## Final documentation and robustness cleanup - 2026-11-02

- Released the reviewed bounded package as version 0.4.0.
- Restricted RUL exchange sources to `twin_a` and `twin_c` with explicit invalid-source errors.
- Added invalid-source regression coverage and synchronized benchmark statistics with the CSV artifact.

## Review patch integration - 2026-11-16

- SIC evaluation now consumes mapped BPOC graph data after SHACL validation.
- Added condition-level negative coverage, five SHACL-pass/SIC-reject integration cases, and the 14-condition evidence matrix.
- Preserved the bounded scope and Energy target limitation.
- Corrected the SIC benchmark stage to include production graph-to-SIC extraction.
- Documented the separate 5,000-byte ingestion benchmark and 183-byte Twin A pipeline input.