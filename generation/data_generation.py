# Objective: Generate and output Synthea records in reproducible batches
# Developer Notes:

from __future__ import annotations

import argparse
import copy
import logging
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from synthea.engine.generator import Generator, GeneratorOptions
from synthea.helpers.config import Config
from synthea.helpers.rng import derive_seed

from generation.utils.config import map_params

PACKAGE_DIR = Path(__file__).resolve().parent
GENERATOR_OPTIONS_FILE = PACKAGE_DIR / "config" / "generator_options.yaml"
GENERATOR_CONFIG_FILE = PACKAGE_DIR / "config" / "config.yaml"

FHIR_OUTPUT_DIR = "output"
RESOURCE_PATH_KEYS = (
    "generate.demographics.default_file",
    "generate.geography.zipcodes.default_file",
)

logging.basicConfig(
    format="%(asctime)s - %(message)s", level=os.environ.get("LOGLEVEL", "INFO")
)
LOGGER = logging.getLogger(__name__)

# -------------------------------------


BATCH_DIR_PREFIX = "patientsbatch_"


@dataclass(frozen=True)
class Batch:
    """A slice of the population to generate as one unit."""

    start: int
    stop: int
    size: int
    name: str
    seed: int | None


def plan_batches(
    population_size: int, batch_size: int, seed: int | None = None
) -> list[Batch]:
    """
    Split a population into batches.

    Args:
        population_size: Total number of patients to generate.
        batch_size: Maximum number of patients per batch.
        seed: Population seed, or None for non-reproducible batches.

    Returns:
        The batches, in generation order.

    Raises:
        ValueError: If the sizes are not positive, or the batch is larger than
            the population.
    """
    if population_size <= 0:
        raise ValueError("Population size must be greater than 0")
    if batch_size <= 0:
        raise ValueError("Batch size must be greater than 0")
    if batch_size > population_size:
        raise ValueError("Batch size must not exceed population size")

    batches = []
    for start in range(0, population_size, batch_size):
        stop = min(start + batch_size, population_size)
        batch_seed = derive_seed(seed, start, "batch") if seed is not None else None
        batches.append(
            Batch(
                start=start,
                stop=stop,
                size=stop - start,
                name=f"{BATCH_DIR_PREFIX}{start + 1}-{stop}",
                seed=batch_seed,
            )
        )
    return batches


def _resolve_config_resource_paths(config: Config) -> Config:
    """Make package-relative resource paths absolute and check they exist."""
    for key in RESOURCE_PATH_KEYS:
        # Leave Synthea's bundled defaults alone; only resolve paths the user
        # set in config.yaml.
        if key not in config.explicit_keys:
            continue

        value = config.get(key)
        if value in (None, ""):
            continue

        path = Path(str(value)).expanduser()
        if not path.is_absolute():
            path = PACKAGE_DIR / path
        path = path.resolve()

        if not path.is_file():
            raise FileNotFoundError(f"{key} points to a missing file: {path}")
        config.set(key, str(path))

    return config


def generate_patients(
    batch_size: int = 10, output_dir: str | Path | None = None
) -> list[Path]:
    """
    Generate patients in batches.

    Each batch is written to its own subdirectory of ``output_dir`` (or of
    ``exporter.baseDirectory`` from the configuration when it is omitted), so
    records can be consumed as soon as a batch completes.

    Args:
        batch_size: Maximum number of patients per batch.
        output_dir: Root directory for batch output.

    Returns:
        The output directory of each generated batch, in order.

    Raises:
        ValueError: If the configured population or the batch size is invalid.
        FileNotFoundError: If a configured resource file is missing.
    """
    try:
        options = map_params(GeneratorOptions(), GENERATOR_OPTIONS_FILE)
        config = _resolve_config_resource_paths(
            map_params(Config(), GENERATOR_CONFIG_FILE)
        )
    except Exception:
        LOGGER.exception("Could not initialize generation configuration")
        raise

    batches = plan_batches(options.population_size, batch_size, options.seed)
    output_root = (
        Path(output_dir)
        if output_dir is not None
        else Path(config.get_string("exporter.baseDirectory", FHIR_OUTPUT_DIR))
    )

    generated = []
    for batch in batches:
        batch_dir = output_root / batch.name

        batch_options = copy.copy(options)
        batch_options.population_size = batch.size
        batch_options.seed = batch.seed

        batch_config = copy.deepcopy(config)
        batch_config.set("exporter.baseDirectory", str(batch_dir))

        LOGGER.info(
            "Generating patient batch %s (%d patients) in %s",
            batch.name,
            batch.size,
            batch_dir,
        )
        try:
            generator = Generator(options=batch_options, config=batch_config)
            generator.run()
        except Exception:
            LOGGER.exception("Patient batch %s failed", batch.name)
            raise
        generated.append(batch_dir)

    return generated


def main(argv: Sequence[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(
        description="Generate Synthea patient records in batches."
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Maximum number of patients per batch (default: 10).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Root output directory (default: exporter.baseDirectory).",
    )
    args = parser.parse_args(argv)

    generate_patients(batch_size=args.batch_size, output_dir=args.output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
