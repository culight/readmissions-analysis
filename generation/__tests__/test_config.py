# Objective: Unit tests for Synthea configuration management
# Developer Notes:
#   - These tests characterize the original implementation in this module,
#     including its known limitations.
#   - Tests marked xfail document behavior we want but that the current code
#     does not provide.

from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest
from synthea.engine.generator import GeneratorOptions
from synthea.helpers.config import Config

from generation.utils.config import map_params, read_config


def test_read_config_returns_sections(write_yaml):
    path = write_yaml(
        """
        simulation:
          population_size: 10
        export:
          exporter.fhir.export: true
        """
    )

    assert read_config(path) == {
        "simulation": {"population_size": 10},
        "export": {"exporter.fhir.export": True},
    }


def test_read_config_raises_unbound_local_error_for_missing_file(tmp_path, caplog):
    missing = tmp_path / "missing.yaml"

    with caplog.at_level(logging.ERROR):
        with pytest.raises(UnboundLocalError):
            read_config(missing)

    assert "Could not initialize configuration file" in caplog.text


def test_read_config_raises_unbound_local_error_for_invalid_yaml(write_yaml, caplog):
    path = write_yaml("simulation: [\n")

    with caplog.at_level(logging.ERROR):
        with pytest.raises(UnboundLocalError):
            read_config(path)

    assert "Could not initialize configuration file" in caplog.text


def test_map_params_sets_generator_options(write_yaml):
    path = write_yaml(
        """
        generator:
          threads: 4
          log_level: debug
        simulation:
          population_size: 25
          generate_dead_patients: false
        location:
          state: CA
          city: San Francisco
        demographics:
          min_age: 65
          max_age: 100
          gender: null
        """
    )
    options = GeneratorOptions()

    result = map_params(options, path)

    assert result is options
    assert options.threads == 4
    assert options.log_level == "debug"
    assert options.population_size == 25
    assert options.generate_dead_patients is False
    assert options.state == "CA"
    assert options.city == "San Francisco"
    assert options.min_age == 65
    assert options.max_age == 100
    assert options.gender is None


def test_map_params_logs_unknown_options_at_debug(write_yaml, caplog):
    path = write_yaml(
        """
        simulation:
          population_size: 10
          years_of_history: 2
        """
    )

    with caplog.at_level(logging.DEBUG):
        options = map_params(GeneratorOptions(), path)

    assert options.population_size == 10
    assert not hasattr(options, "years_of_history")
    assert "Parameter years_of_history not found in GeneratorOptions" in caplog.text
    assert not [record for record in caplog.records if record.levelno >= logging.WARNING]


def test_map_params_sets_attributes_on_any_object(write_yaml, caplog):
    path = write_yaml(
        """
        simulation:
          population_size: 12
          retries: 3
        """
    )
    resource = SimpleNamespace(population_size=1)

    with caplog.at_level(logging.DEBUG):
        result = map_params(resource, path)

    assert result is resource
    assert resource.population_size == 12
    assert not hasattr(resource, "retries")
    assert "Parameter retries not found in GeneratorOptions" in caplog.text


def test_map_params_does_not_apply_config_settings(write_yaml, caplog):
    path = write_yaml(
        """
        export:
          exporter.baseDirectory: ./custom
          exporter.fhir.export: false
        """
    )
    config = Config()

    with caplog.at_level(logging.DEBUG):
        result = map_params(config, path)

    assert result is config
    # Synthea's Config keeps settings in a dict, so attribute mapping leaves
    # every value at its default.
    assert config.get("exporter.baseDirectory") == "./output/"
    assert config.get_bool("exporter.fhir.export") is True
    assert config.explicit_keys == set()
    assert "Parameter exporter.baseDirectory not found" in caplog.text


@pytest.mark.xfail(
    strict=True,
    reason="map_params only sets existing attributes, so Config settings are ignored",
)
def test_config_settings_should_be_applied(write_yaml):
    path = write_yaml(
        """
        export:
          exporter.baseDirectory: ./custom
          exporter.fhir.export: false
        """
    )
    config = Config()

    map_params(config, path)

    assert config.get("exporter.baseDirectory") == "./custom"
    assert config.get_bool("exporter.fhir.export") is False
    assert "exporter.baseDirectory" in config.explicit_keys


@pytest.mark.xfail(
    strict=True,
    reason="read_config returns an unbound variable after logging a read error",
)
def test_missing_config_should_raise_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_config(tmp_path / "missing.yaml")


@pytest.mark.xfail(
    strict=True,
    reason="read_config returns an unbound variable after logging a parse error",
)
def test_invalid_yaml_should_raise_value_error(write_yaml):
    path = write_yaml("simulation: [\n")

    with pytest.raises(ValueError):
        read_config(path)
