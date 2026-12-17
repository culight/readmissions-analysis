# Generation tests

```sh
# from the repository root
pytest generation/__tests__
pytest --cov=generation --cov-branch --cov-report=term-missing
pytest generation/__tests__/test_generation.py -k batch
generation/__tests__/container_smoke.sh
```

- `test_config.py` covers YAML loading and generic attribute mapping onto
  `GeneratorOptions`. Its `xfail` tests document desired behavior that the
  current implementation does not provide: applying Synthea `Config` settings
  and raising clear errors for missing or malformed YAML.
- `test_generation.py` covers batch planning, generator isolation, output
  paths, size validation, and failure propagation without running Synthea.
- `container_smoke.sh` builds the generation image and checks its CLI and
  packaged imports. Docker must be running.

The Python tests use mocks for Synthea's `Generator`; they do not write patient
data. `xfail(strict=True)` keeps known configuration defects visible without
failing CI, and will fail the suite if a defect is fixed without updating its
test.
