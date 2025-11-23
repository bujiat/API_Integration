"""
Configuration Loader
Responsible for reading and parsing YAML configuration files.
"""
import yaml
import os
from typing import Dict, Any, Optional

class ConfigLoader:
    def __init__(self, config_path: str = "config/api_config.yaml"):
        """
        Parameters:
            config_path: path of the configuration file
        """
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Load YAML configuration file (private method)
        Returns:
            dict: Configuration dictionary
        Exceptions:
            FileNotFoundError: The configuration file does not exist
            yaml.YAMLError: The configuration file format is incorrect
        """
        try:
            if not os.path.exists(self.config_path):
                raise FileNotFoundError(f"The configuration file does not exist: {self.config_path}")
            
            # read YAML file
            with open(self.config_path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            
            if config is None:
                return {}
            
            return config
            
        except yaml.YAMLError as e:
            raise Exception(f"The configuration file format is incorrect: {str(e)}")
        except Exception as e:
            raise Exception(f"Failed to load the configuration file: {str(e)}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get the configuration value (supports nested keys separated by dots)
        Parameters:
            key: The configuration key, supporting dot separation, such as "email.provider"
            default: The default value (if the key does not exist)
        Returns:
            The configuration value
        Examples:
            config_loader.get("email.provider")  # "sendgrid"
            config_loader.get("email.nonexistent", "default")  # "default"
        """
        keys = key.split(".")
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get the configuration section (such as email, signature, etc.)
        Parameters:
            section: name of the configuration section
        Return:
            dict: configuration section dictionary
        Example:
            email_config = config_loader.get_section("email")
            provider = email_config["provider"]
        """
        return self.config.get(section, {})
    
    def reload(self):
        """Reload the configuration file"""
        self.config = self._load_config()