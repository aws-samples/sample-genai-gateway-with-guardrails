import yaml
import os
from pathlib import Path
import logging 

class GatewayConfig:
    """
    A static class that holds configuration values loaded from a YAML file.
    """
    _config = None

    @staticmethod
    def load_config(config_file=None):
        """
        Load the configuration from a YAML file.
        """
        if GatewayConfig._config is None:
            if not config_file:
                config_dir = Path(__file__).parent.parent.parent / 'config'
                logging.info(f"Looking for gateway.yaml in {config_dir}")
                config_file = config_dir / 'gateway.yaml'

            if not config_file.exists():
                logging.error(f"No file gateway.yaml in {config_dir}")
                raise FileNotFoundError(f"Configuration file not found: {config_file}")

            with open(config_file, 'r') as f:
                logging.info(f"loaded yaml in {f}")
                GatewayConfig._config = yaml.safe_load(f)
                logging.info(f"gatewayconfig is {GatewayConfig._config}")
        return GatewayConfig._config    
    
    @staticmethod
    def get(key, default=None):
        """
        Get a configuration value by key.
        """
        if GatewayConfig._config is None:
            #raise RuntimeError("Configuration not loaded")
            GatewayConfig.load_config()
        return GatewayConfig._config.get(key, default)

# Load the configuration file
if __name__ == "__main__":
    GatewayConfig.load_config()
    print(f"Gateway supports {GatewayConfig.get('allowedModels')}")
