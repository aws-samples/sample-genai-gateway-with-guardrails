import yaml
import os

class GatewayConfig:
    """
    A static class that holds configuration values loaded from a YAML file.
    """
    _config = None

    @classmethod
    def load_config(cls, config_file):
        """
        Load the configuration from a YAML file.
        """
        with open(config_file, 'r') as f:
            cls._config = yaml.safe_load(f)


    @classmethod
    def get(cls, key, default=None):
        """
        Get a configuration value by key.
        """
        if cls._config is None:
            raise RuntimeError("Configuration not loaded")
        return cls._config.get(key, default)


GatewayConfig.load_config(os.path.join(os.path.dirname(__file__), '../config/gateway.yaml'))
