# Objective: Generate and output Synthea records
#   based on configuration
# Developer Notes: 
#  

import os
import logging
from datetime import datetime
from pathlib import Path

from synthea.engine.generator import Generator, GeneratorOptions
from synthea.helpers.config import Config

from generation.utils.config import map_params

GENERATOR_OPTIONS_FILE = "config/generator_options.yaml"
GENERATOR_CONFIG_FILE = "config/config.yaml"

FHIR_OUTPUT_DIR = "output"

logging.basicConfig(
    format="%(asctime)s - %(message)s", level=os.environ.get("LOGLEVEL", "INFO")
)
LOGGER = logging.getLogger(__name__)

# -------------------------------------

def generate_patients(batch_size: int=10):
    """
    Generate patients by batch
    """
    options = None
    config = None

    try:
        options = map_params(resource=GeneratorOptions(), config_file=GENERATOR_OPTIONS_FILE)
        config = map_params(resource=Config(), config_file=GENERATOR_CONFIG_FILE)

        population_size = options.population_size
        generator = Generator(options=options, config=config)
    except Exception as e:
        LOGGER.exception(f"Error mapping parameters: {e}")
        raise

    assert population_size > 0, "Population size must be greater than 0"
    assert batch_size > 0, "Batch size must be greater than 0"
    assert population_size >= batch_size, "Batch size must not exceed population size"

    output_name = generator.config.settings['exporter.baseDirectory']
    for i in range(0, population_size, batch_size):
        options.population_size = batch_size
        batch_suffix = f"_{i+1}-{i+batch_size}"
        generator.config.settings['exporter.baseDirectory'] = output_name + batch_suffix
        LOGGER.info("Created patient batch {generator.config.settings['exporter.baseDirectory']}")
        generator.run()

    