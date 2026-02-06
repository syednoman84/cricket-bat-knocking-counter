"""Configuration file loading and validation."""

import json
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


def load_config_file(config_path: str) -> Dict[str, Any]:
    """Load configuration from a JSON or YAML file.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Dictionary of configuration values
        
    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If config file is invalid or contains invalid values
    """
    path = Path(config_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    # Determine file type from extension
    suffix = path.suffix.lower()
    
    if suffix == '.json':
        return _load_json_config(path)
    elif suffix in ['.yaml', '.yml']:
        return _load_yaml_config(path)
    else:
        raise ValueError(f"Unsupported configuration file format: {suffix}. Use .json, .yaml, or .yml")


def _load_json_config(path: Path) -> Dict[str, Any]:
    """Load configuration from JSON file.
    
    Args:
        path: Path to JSON file
        
    Returns:
        Dictionary of configuration values
        
    Raises:
        ValueError: If JSON is invalid
    """
    try:
        with open(path, 'r') as f:
            config = json.load(f)
        
        logger.info(f"Loaded configuration from JSON file: {path}")
        return _validate_and_normalize_config(config)
        
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in configuration file: {e}")
    except Exception as e:
        raise ValueError(f"Error reading configuration file: {e}")


def _load_yaml_config(path: Path) -> Dict[str, Any]:
    """Load configuration from YAML file.
    
    Args:
        path: Path to YAML file
        
    Returns:
        Dictionary of configuration values
        
    Raises:
        ValueError: If YAML is invalid
        ImportError: If PyYAML is not installed
    """
    try:
        import yaml
    except ImportError:
        raise ImportError("PyYAML is required to load YAML configuration files. "
                         "Install it with: pip install pyyaml")
    
    try:
        with open(path, 'r') as f:
            config = yaml.safe_load(f)
        
        logger.info(f"Loaded configuration from YAML file: {path}")
        return _validate_and_normalize_config(config)
        
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in configuration file: {e}")
    except Exception as e:
        raise ValueError(f"Error reading configuration file: {e}")


def _validate_and_normalize_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize configuration values.
    
    Args:
        config: Raw configuration dictionary
        
    Returns:
        Validated and normalized configuration dictionary
        
    Raises:
        ValueError: If configuration contains invalid values
    """
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a dictionary")
    
    # Define valid configuration keys and their types
    valid_keys = {
        'sample_rate': int,
        'buffer_size': int,
        'detection_threshold': float,
        'minimum_interval': int,
        'high_pass_cutoff': float
    }
    
    normalized = {}
    
    for key, value in config.items():
        # Check if key is valid
        if key not in valid_keys:
            logger.warning(f"Unknown configuration key: {key} (ignoring)")
            continue
        
        # Validate type
        expected_type = valid_keys[key]
        try:
            if expected_type == int:
                normalized[key] = int(value)
            elif expected_type == float:
                normalized[key] = float(value)
            else:
                normalized[key] = value
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid value for {key}: {value} (expected {expected_type.__name__})")
    
    # Validate ranges
    if 'sample_rate' in normalized:
        if not 16000 <= normalized['sample_rate'] <= 48000:
            raise ValueError(f"sample_rate must be between 16000 and 48000, got {normalized['sample_rate']}")
    
    if 'buffer_size' in normalized:
        if normalized['buffer_size'] <= 0:
            raise ValueError(f"buffer_size must be positive, got {normalized['buffer_size']}")
    
    if 'detection_threshold' in normalized:
        if not 0.0 <= normalized['detection_threshold'] <= 1.0:
            raise ValueError(f"detection_threshold must be between 0.0 and 1.0, got {normalized['detection_threshold']}")
    
    if 'minimum_interval' in normalized:
        if normalized['minimum_interval'] < 0:
            raise ValueError(f"minimum_interval must be non-negative, got {normalized['minimum_interval']}")
    
    if 'high_pass_cutoff' in normalized:
        if normalized['high_pass_cutoff'] <= 0:
            raise ValueError(f"high_pass_cutoff must be positive, got {normalized['high_pass_cutoff']}")
    
    return normalized


def save_config_file(config_dict: Dict[str, Any], config_path: str) -> None:
    """Save configuration to a JSON or YAML file.
    
    Args:
        config_dict: Configuration dictionary to save
        config_path: Path to save configuration file
        
    Raises:
        ValueError: If config file format is unsupported
    """
    path = Path(config_path)
    suffix = path.suffix.lower()
    
    # Validate configuration before saving
    validated = _validate_and_normalize_config(config_dict)
    
    if suffix == '.json':
        with open(path, 'w') as f:
            json.dump(validated, f, indent=2)
        logger.info(f"Saved configuration to JSON file: {path}")
        
    elif suffix in ['.yaml', '.yml']:
        try:
            import yaml
        except ImportError:
            raise ImportError("PyYAML is required to save YAML configuration files. "
                             "Install it with: pip install pyyaml")
        
        with open(path, 'w') as f:
            yaml.dump(validated, f, default_flow_style=False)
        logger.info(f"Saved configuration to YAML file: {path}")
        
    else:
        raise ValueError(f"Unsupported configuration file format: {suffix}. Use .json, .yaml, or .yml")
