"""
Configuration management for Supply Chain Oracle
"""

import os
import yaml
from typing import Dict, Any, Optional
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

class Config:
    """
    Configuration manager for the application
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        self._validate_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration from YAML file with fallback to defaults
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as file:
                    return yaml.safe_load(file) or {}
            else:
                logging.warning(f"Config file {self.config_path} not found. Using defaults.")
                return self._get_default_config()
        except Exception as e:
            logging.error(f"Error loading config: {e}. Using defaults.")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """
        Provide default configuration
        """
        return {
            'apis': {
                'openweathermap': {
                    'key': os.getenv('OPENWEATHER_API_KEY', 'demo_key'),
                    'base_url': 'https://api.openweathermap.org/data/2.5',
                    'timeout': 30,
                    'retry_attempts': 3
                },
                'google_maps': {
                    'key': os.getenv('GOOGLE_MAPS_API_KEY', ''),
                    'base_url': 'https://maps.googleapis.com/maps/api',
                    'timeout': 30
                },
                'marinetraffic': {
                    'key': os.getenv('MARINETRAFFIC_API_KEY', ''),
                    'base_url': 'https://services.marinetraffic.com/api',
                    'timeout': 30
                },
                'stormglass': {
                    'key': os.getenv('STORMGLASS_API_KEY', ''),
                    'base_url': 'https://api.stormglass.io/v2',
                    'timeout': 30
                }
            },
            'models': {
                'delay_prediction': {
                    'features': [
                        'wind_speed', 'wave_height', 'visibility', 'precipitation',
                        'port_congestion', 'distance', 'ship_speed', 'sea_conditions'
                    ],
                    'model_path': 'data/models/delay_predictor.pkl',
                    'update_frequency': '1h',
                    'training_samples': 1000,
                    'test_size': 0.2,
                    'random_state': 42
                }
            },
            'app': {
                'port': 5000,
                'debug': os.getenv('DEBUG', 'False').lower() == 'true',
                'host': '0.0.0.0',
                'secret_key': os.getenv('SECRET_KEY', 'dev-secret-key'),
                'update_interval': 1800  # 30 minutes in seconds
            },
            'routes': {
                'default_speed': 20,  # knots
                'max_detour': 0.2,    # 20% maximum detour
                'risk_threshold': 0.7,
                'sample_points': 10,
                'optimization_weight_delay': 0.6,
                'optimization_weight_distance': 0.3,
                'optimization_weight_risk': 0.1
            },
            'logging': {
                'level': 'INFO',
                'directory': 'logs',
                'max_file_size': 10,  # MB
                'backup_count': 5
            },
            'data': {
                'cache_ttl': 3600,  # 1 hour in seconds
                'cleanup_interval': 86400,  # 24 hours in seconds
                'max_historical_days': 30
            },
            'performance': {
                'prediction_timeout': 60,  # seconds
                'max_concurrent_predictions': 5,
                'cache_predictions': True
            }
        }
    
    def _validate_config(self) -> None:
        """
        Validate configuration values
        """
        # Validate API keys
        if not self.get_api_key('openweathermap') or self.get_api_key('openweathermap') == 'demo_key':
            logging.warning("OpenWeatherMap API key not set. Using demo mode.")
        
        # Validate paths
        model_path = self.get_model_config().get('model_path')
        if model_path:
            os.makedirs(os.path.dirname(model_path), exist_ok=True)
        
        # Validate numeric ranges
        app_port = self.get_app_config().get('port', 5000)
        if not (1024 <= app_port <= 65535):
            raise ValueError(f"Invalid port number: {app_port}")
    
    def get_api_key(self, service: str) -> str:
        """
        Get API key from environment variables
        """
        env_key = f"{service.upper()}_API_KEY"
        return os.getenv(env_key, '')
    
    def get_weather_config(self) -> Dict[str, Any]:
        """Get weather API configuration"""
        return self.config['apis']['openweathermap']
    
    def get_maps_config(self) -> Dict[str, Any]:
        """Get maps API configuration"""
        return self.config['apis']['google_maps']
    
    def get_model_config(self) -> Dict[str, Any]:
        """Get model configuration"""
        return self.config['models']['delay_prediction']
    
    def get_app_config(self) -> Dict[str, Any]:
        """Get application configuration"""
        return self.config['app']
    
    def get_routes_config(self) -> Dict[str, Any]:
        """Get routes configuration"""
        return self.config['routes']
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration"""
        return self.config['logging']
    
    def get_data_config(self) -> Dict[str, Any]:
        """Get data configuration"""
        return self.config['data']
    
    def get_performance_config(self) -> Dict[str, Any]:
        """Get performance configuration"""
        return self.config['performance']
    
    def get_all_apis(self) -> Dict[str, Any]:
        """Get all API configurations"""
        return self.config['apis']
    
    def is_debug_mode(self) -> bool:
        """Check if debug mode is enabled"""
        return self.get_app_config().get('debug', False)
    
    def get_feature_list(self) -> list:
        """Get list of features for ML model"""
        return self.get_model_config().get('features', [])
    
    def get_risk_threshold(self) -> float:
        """Get risk threshold for predictions"""
        return self.get_routes_config().get('risk_threshold', 0.7)
    
    def save_config(self, path: Optional[str] = None) -> bool:
        """
        Save current configuration to file
        """
        try:
            save_path = path or self.config_path
            with open(save_path, 'w') as file:
                yaml.dump(self.config, file, default_flow_style=False)
            logging.info(f"Configuration saved to {save_path}")
            return True
        except Exception as e:
            logging.error(f"Error saving config: {e}")
            return False
    
    def update_config(self, updates: Dict[str, Any]) -> bool:
        """
        Update configuration with new values
        """
        try:
            self._deep_update(self.config, updates)
            self._validate_config()
            return True
        except Exception as e:
            logging.error(f"Error updating config: {e}")
            return False
    
    def _deep_update(self, original: Dict, updates: Dict) -> None:
        """
        Recursively update nested dictionary
        """
        for key, value in updates.items():
            if isinstance(value, dict) and key in original and isinstance(original[key], dict):
                self._deep_update(original[key], value)
            else:
                original[key] = value
    
    def get_database_url(self) -> str:
        """
        Get database connection URL (for future use)
        """
        # This can be expanded when database support is added
        return os.getenv('DATABASE_URL', 'sqlite:///data/supply_chain.db')
    
    def get_cache_config(self) -> Dict[str, Any]:
        """
        Get cache configuration
        """
        return {
            'ttl': self.get_data_config().get('cache_ttl', 3600),
            'max_size': 1000
        }

# Global config instance
config = Config()

def reload_config() -> Config:
    """
    Reload configuration (useful for development)
    """
    global config
    config = Config()
    return config

# Convenience functions for common config access
def get_api_timeout(service: str) -> int:
    """Get API timeout for specific service"""
    apis = config.get_all_apis()
    return apis.get(service, {}).get('timeout', 30)

def get_model_path() -> str:
    """Get model file path"""
    return config.get_model_config().get('model_path', 'data/models/delay_predictor.pkl')

def get_app_port() -> int:
    """Get application port"""
    return config.get_app_config().get('port', 5000)

def is_demo_mode() -> bool:
    """Check if running in demo mode (no real API keys)"""
    return config.get_api_key('openweathermap') in ['', 'demo_key']