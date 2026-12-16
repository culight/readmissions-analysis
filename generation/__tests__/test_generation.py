# Objective: Unit tests for batched Synthea generation
# Developer Notes:
#   - These tests characterize the original generate_patients implementation.
#   - Tests marked xfail document known batch/output defects without running
#     Synthea or failing CI.

from __future__ import annotations

import logging
from pathlib import Path

import pytest
from synthea.engine.generator import GeneratorOptions
from synthea.helpers.config import Config

from generation import data_generation as dg


class RecordingGenerator:
    """Stand-in for Synthea's Generator that records construction and runs."""

    instances: list[RecordingGenerator] = []

    def __init__(self, options: GeneratorOptions, config: Config):
        self.options = options
        self.config = config
        self.output_dirs: list[str] = []
        self.population_sizes: list[int] = []
        RecordingGenerator.instances.append(self)

    def run(self):
        self.output_dirs.append(self.config.settings["exporter.baseDirectory"])
        self.population_sizes.append(self.options.population_size)


class FailingGenerator(RecordingGenerator):
    def run(self):
        raise RuntimeError("boom")


@pytest.fixture
def fake_generator(monkeypatch):
    RecordingGenerator.instances = []
    monkeypatch.setattr(dg, "Generator", RecordingGenerator)
    return RecordingGenerator


def configure_generation(
    write_yaml,
    monkeypatch,
    *,
    population_size: int = 5,
    output_root: str = "./configured-output",
):
    """Point the module at small temporary configuration files."""
    options_file = write_yaml(
        f"""
        simulation:
          population_size: {population_size}
        """,
        name="generator_options.yaml",
    )
    config_file = write_yaml(
        f"""
        export:
          exporter.baseDirectory: {output_root}
          exporter.fhir.export: true
        """,
        name="config.yaml",
    )
    monkeypatch.setattr(dg, "GENERATOR_OPTIONS_FILE", options_file)
    monkeypatch.setattr(dg, "GENERATOR_CONFIG_FILE", config_file)


# ---------------------------------------------------------------------------
# Batch generation
# ---------------------------------------------------------------------------


def test_generate_patients_reuses_one_generator(write_yaml, monkeypatch, fake_generator):
    configure_generation(write_yaml, monkeypatch, population_size=5)

    result = dg.generate_patients(batch_size=2)

    assert result is None
    assert len(fake_generator.instances) == 1
    generator = fake_generator.instances[0]
    assert generator.options.population_size == 2
    assert len(generator.output_dirs) == 3


def test_generate_patients_appends_batch_suffixes(
    write_yaml, monkeypatch, fake_generator
):
    configure_generation(write_yaml, monkeypatch, population_size=5)

    dg.generate_patients(batch_size=2)

    generator = fake_generator.instances[0]
    assert generator.output_dirs == ["./output/_1-2", "./output/_3-4", "./output/_5-6"]


def test_generate_patients_ignores_the_configured_output_root(
    write_yaml, monkeypatch, fake_generator
):
    configure_generation(write_yaml, monkeypatch, population_size=5)

    dg.generate_patients(batch_size=5)

    generator = fake_generator.instances[0]
    # config/config.yaml is never applied, so Synthea's default output root is
    # used instead of ./configured-output.
    assert generator.output_dirs == ["./output/_1-5"]


def test_generate_patients_over_generates_the_final_partial_batch(
    write_yaml, monkeypatch, fake_generator
):
    configure_generation(write_yaml, monkeypatch, population_size=5)

    dg.generate_patients(batch_size=2)

    generator = fake_generator.instances[0]
    # The final batch still asks for a full batch, so one extra patient is
    # generated when the population does not divide evenly.
    assert generator.population_sizes == [2, 2, 2]


@pytest.mark.parametrize(
    ("population_size", "batch_size", "message"),
    [
        (0, 10, "Population size must be greater than 0"),
        (-1, 10, "Population size must be greater than 0"),
        (10, 0, "Batch size must be greater than 0"),
        (10, -1, "Batch size must be greater than 0"),
        (10, 11, "Batch size must not exceed population size"),
    ],
)
def test_generate_patients_rejects_invalid_sizes(
    write_yaml, monkeypatch, fake_generator, population_size, batch_size, message
):
    configure_generation(write_yaml, monkeypatch, population_size=population_size)

    with pytest.raises(AssertionError, match=message):
        dg.generate_patients(batch_size=batch_size)


def test_generate_patients_propagates_run_failures(
    write_yaml, monkeypatch, fake_generator
):
    configure_generation(write_yaml, monkeypatch)
    monkeypatch.setattr(dg, "Generator", FailingGenerator)

    with pytest.raises(RuntimeError, match="boom"):
        dg.generate_patients(batch_size=2)


def test_generate_patients_logs_and_reraises_configuration_errors(
    tmp_path, monkeypatch, caplog
):
    monkeypatch.setattr(dg, "GENERATOR_OPTIONS_FILE", tmp_path / "missing.yaml")

    with caplog.at_level(logging.ERROR):
        with pytest.raises(UnboundLocalError):
            dg.generate_patients(batch_size=2)

    assert "Error mapping parameters" in caplog.text
    assert "Could not initialize configuration file" in caplog.text


# ---------------------------------------------------------------------------
# Shipped configuration
# ---------------------------------------------------------------------------


def test_shipped_configurations_apply_from_the_generation_directory(
    monkeypatch, caplog
):
    # Config paths are relative to the working directory, so generation must
    # run from the generation/ directory.
    monkeypatch.chdir(Path(dg.__file__).parent)

    with caplog.at_level(logging.DEBUG):
        options = dg.map_params(GeneratorOptions(), dg.GENERATOR_OPTIONS_FILE)
        config = dg.map_params(Config(), dg.GENERATOR_CONFIG_FILE)

    assert options.population_size > 0
    assert options.min_age >= 0
    assert options.max_age >= options.min_age
    # years_of_history is not a GeneratorOptions attribute, so it is skipped.
    assert "Parameter years_of_history not found in GeneratorOptions" in caplog.text
    # Config settings are read but not applied.
    assert config.get("exporter.baseDirectory") == "./output/"
    assert config.explicit_keys == set()
    assert "Parameter exporter.baseDirectory not found" in caplog.text


# ---------------------------------------------------------------------------
# Known defects
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason="one generator is reused, so batches cannot have separate output roots",
)
def test_each_batch_should_have_its_own_generator(
    write_yaml, monkeypatch, fake_generator
):
    configure_generation(write_yaml, monkeypatch, population_size=5)

    dg.generate_patients(batch_size=2)

    assert len(fake_generator.instances) == 3


@pytest.mark.xfail(
    strict=True,
    reason="the final batch still requests batch_size patients",
)
def test_final_partial_batch_should_generate_only_the_remaining_patients(
    write_yaml, monkeypatch, fake_generator
):
    configure_generation(write_yaml, monkeypatch, population_size=5)

    dg.generate_patients(batch_size=2)

    assert fake_generator.instances[0].population_sizes == [2, 2, 1]
