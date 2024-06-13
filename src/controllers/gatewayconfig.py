import yaml
import os
from pathlib import Path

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
                config_dir = Path(__file__).parent.parent / 'config'
                config_file = config_dir / 'gateway.yaml'

            if not config_file.exists():
                raise FileNotFoundError(f"Configuration file not found: {config_file}")

            with config_file.open('r') as f:
                GatewayConfig._config = yaml.safe_load(f)

    @staticmethod
    def get(key, default=None):
        """
        Get a configuration value by key.
        """
        if GatewayConfig._config is None:
            raise RuntimeError("Configuration not loaded")
        return GatewayConfig._config.get(key, default)

# Load the configuration file
GatewayConfig.load_config()
