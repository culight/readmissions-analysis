# Objective: Utility function for configuration management
# Developer Notes:
#   - Note what other types of exeptions will occur when mapping parameters to GeneratorOptions

import json
import yaml
import logging
import os
from pathlib import Path

from synthea.engine.generator import GeneratorOptions

logging.basicConfig(
    format="%(asctime)s - %(message)s", level=os.environ.get("LOGLEVEL", "INFO")
)
LOGGER = logging.getLogger(__name__)

# -------------------------------------------------------------

def read_config(config_file: str):
    """
    Read configuration yaml file
    """
    assert Path(config_file).exists, f"Configuration yaml file {config_file} not found"

    try:
        config_params = yaml.load(
            stream=open(str(config_file), "r"),
            Loader=yaml.FullLoader
        )
    except:
        LOGGER.exception("Could not initialize configuration file")
    
    return config_params
    

def map_params(resource: object, config_file: str) -> object:
    """
    Initialize a generator by setting its parameters dynamically

    Args:
        options (dict): Parameter to be set

    Returns:
        object: Initialized resource
    """
    config_params = read_config(config_file=config_file)

    for section, param in config_params.items(): 
        for k, v in param.items():
            try:
                getattr(resource, k)
            except Exception as error:
                LOGGER.debug(f"Parameter {k} not found in GeneratorOptions")
                LOGGER.debug(f"Error: {error}")
            else:
                LOGGER.debug("Setting param {k}")
                setattr(resource, k, v)
    return resource