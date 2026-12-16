# Generation tests

```sh
# from the repository root
pytest
pytest --cov=generation --cov-branch --cov-report=term-missing
pytest generation/__tests__/test_generation.py -k batch
```

- `test_config.py` covers YAML loading and generic attribute mapping onto
  `GeneratorOptions`. Its `xfail` tests document desired behavior that the
  current implementation does not provide: applying Synthea `Config` settings
  and raising clear errors for missing or malformed YAML.
- `test_generation.py` covers the original one-generator batch loop, batch
  suffixes and size assertions, without running Synthea. Its `xfail` tests
  document the known defects: a shared generator for every batch, repeated
  patient indices, and an over-generating final batch.

The tests use mocks for Synthea's `Generator`; they do not write patient data.
`xfail(strict=True)` keeps these known defects visible without failing CI, and
will fail the suite if the behavior is fixed without updating the tests.
