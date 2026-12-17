# Readmissions analysis: Synthea record generation

Synthetic patient records are generated with
[tietai-synthea](https://github.com/TIET-AI/tietai-synthea). The generator runs
a population in isolated, reproducible batches.

## Layout

| Path | Purpose |
| --- | --- |
| `generation/data_generation.py` | Batch generation entry point |
| `generation/utils/config.py` | YAML to resource mapping |
| `generation/config/` | Generator configuration and location demographics |
| `generation/__tests__/` | Pytest unit tests and container smoke test |
| `.github/workflows/ci.yml` | GitHub Actions validation and container build |
| `.github/workflows/deploy.yml` | Manual deployment placeholder |

## Setup

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r generation/requirements-dev.txt
```

## Generate

Run generation from the repository root:

```sh
python -m generation.data_generation --batch-size 10
```

Population size, reference date, age range and location live in
`generation/config/generator_options.yaml`. Batches are returned as paths named
`patientsbatch_<start>-<stop>` under the selected output directory.

## Generation container

```sh
docker build --tag generation:local ./generation
docker run --rm generation:local --help
docker run --rm --volume "$PWD/output:/app/output" generation:local --batch-size 10
```

The image runs as a non-root user and starts the generation CLI by default.
`generation/__tests__/container_smoke.sh` builds the image and validates its
CLI and packaged imports.

## Known limitations

- `map_params` only sets attributes that already exist on a resource. Synthea's
  `Config` stores settings in a dictionary, so settings in
  `generation/config/generator_config.yaml` are read but not applied. Use the
  CLI's `--output-dir` to select a different output directory.
- A missing or malformed YAML file is logged and then raises
  `UnboundLocalError` instead of a clear configuration error.

## Test

```sh
pytest generation/__tests__
pytest --cov=generation --cov-branch --cov-report=term-missing
ruff check generation
generation/__tests__/container_smoke.sh
```

A few strict `xfail` tests document the known limitations above; they keep CI
green while marking behavior that should change.

## CI/CD

| Trigger | Validation |
| --- | --- |
| Push to `feature/**` | Ruff lint and container build |
| Pull request | Ruff lint, unit tests, and container build |
| Push to `main` | Ruff lint, unit tests, container build, and container smoke tests |

The **Deploy generation** workflow is manually dispatched from `main` and uses
the `production` GitHub Environment. It currently builds the image only. Add
GCP authentication, Artifact Registry tagging/push, and Cloud Run job
deployment to the placeholder step when the GCP project is ready. No cloud
deployment is performed by CI.
