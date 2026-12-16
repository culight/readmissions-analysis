# Readmissions analysis: Synthea record generation

Synthetic patient records are generated with
[tietai-synthea](https://github.com/TIET-AI/tietai-synthea). The generator runs
a population in batches, writing a manifest per batch.

## Layout

| Path | Purpose |
| --- | --- |
| `generation/data_generation.py` | Batch generation entry point |
| `generation/utils/config.py` | YAML to resource mapping |
| `generation/config/` | Generator configuration and location demographics |
| `generation/__tests__/` | Pytest unit tests |
| `.github/workflows/ci.yml` | GitHub Actions lint and test workflow |

## Setup

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r generation/requirements-dev.txt
```

`requirements-analysis.txt` holds Spark, which is used by the analysis
notebooks rather than the generator.

## Generate

Configuration paths are resolved relative to the current working directory, so
run generation from `generation/` with the repository root on `PYTHONPATH`:

```sh
cd generation
PYTHONPATH=.. python -c "from generation.data_generation import generate_patients; generate_patients(batch_size=10)"
```

or from Python:

```python
from generation.data_generation import generate_patients

generate_patients(batch_size=10)
```

Population size, reference date, age range and location live in
`generation/config/generator_options.yaml`. Exporter and payer settings live in
`generation/config/config.yaml`, but the current implementation does not apply
them (see Known limitations).

Synthea writes all FHIR records to `generation/output/fhir`. Each batch gets a
directory named after its index range that holds the batch manifest:

```text
generation/output/
├── fhir/
│   └── ...
├── _1-10/
│   └── manifest.json
└── _11-20/
    └── manifest.json
```

## Known limitations

- `map_params` only sets attributes that already exist on a resource. Synthea's
  `Config` stores settings in a dictionary, so everything in
  `generation/config/config.yaml` is read and then ignored. `exporter.baseDirectory`
  therefore stays at Synthea's default (`./output/`), and `years_of_history`
  keeps Synthea's default rather than the configured 2.
- The generator is constructed once and reused for every batch. Mutating
  `exporter.baseDirectory` between runs does not move FHIR output, because the
  exporter resolves the directory at construction time. Batch directories
  therefore contain manifests only.
- Every run restarts at patient index 0 with the same population seed, so each
  batch produces the same patients. FHIR files from earlier batches are
  overwritten, and only the final batch's records remain in `output/fhir`.
- The final partial batch still requests `batch_size` patients, so it
  over-generates when the population does not divide evenly.
- A missing or malformed YAML file is logged and then raises `UnboundLocalError`
  instead of a clear configuration error.

## Test

```sh
pytest
pytest --cov=generation --cov-branch --cov-report=term-missing
ruff check .
```

CI runs Ruff and the unit tests on Python 3.12, 3.13 and 3.14. The suite must
stay above 95% coverage. A few `xfail` tests document the known limitations
above; they keep CI green while marking behavior that should change.
