import yaml
import os
from pathlib import Path
import logging 
from pyhocon import ConfigFactory


class GatewayConfig:
    """
    A static class that holds configuration values loaded from a gateway.conf file.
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
                logging.info(f"Looking for gateway.conf in {config_dir}")
                config_file = config_dir / 'gateway.conf'

            if not config_file.exists():
                logging.error(f"No file gateway.conf in {config_dir}")
                raise FileNotFoundError(f"Configuration file not found: {config_file}")

            GatewayConfig._config = ConfigFactory.parse_file(config_file)
        # GatewayConfig._config['deployment_region']=os.environ.get('AWS_REGION')
        # GatewayConfig._config['persistence_datastream'] = os.environ.get('GATEWAY_AUDIT_DATA')
        # GatewayConfig._config['persistence_metadatastream'] = os.environ.get('GATEWAY_METRICS')
        # GatewayConfig._config['genaigateway_access_list']=os.environ.get('AUTHORIZATION_MAP')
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
