"""
Configuration module for POS System.
Loads settings from config.ini file.
"""

import configparser
import os
from typing import Any, Optional
from pathlib import Path


class Config:
    """Configuration manager for POS System."""
    
    _instance: Optional['Config'] = None
    
    def __new__(cls, config_path: str = "config.ini"):
        """Singleton pattern for configuration."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, config_path: str = "config.ini"):
        """Initialize configuration from file."""
        if self._initialized:
            return
        
        self.config_path = config_path
        self.config = configparser.ConfigParser()
        
        if os.path.exists(config_path):
            self.config.read(config_path)
        else:
            self._create_default_config()
        
        self._initialized = True
    
    def _create_default_config(self) -> None:
        """Create default configuration."""
        self.config['store'] = {
            'name': 'My Retail Store',
            'address': '123 Main Street, City, State 12345',
            'phone': '(555) 123-4567'
        }
        self.config['tax'] = {
            'rate': '0.0825',
            'tax_name': 'Sales Tax'
        }
        self.config['inventory'] = {
            'low_stock_threshold': '10'
        }
        self.config['receipt'] = {
            'footer': 'Thank you for shopping with us!\nReturns accepted within 30 days with receipt.'
        }
        self.config['security'] = {
            'require_login': 'false',
            'manager_pin': '1234',
            'cashier_pin': '0000'
        }
        self.config['database'] = {
            'filename': 'pos.db'
        }
    
    def save(self) -> None:
        """Save configuration to file."""
        with open(self.config_path, 'w') as f:
            self.config.write(f)
    
    def get(self, section: str, key: str, fallback: Any = None) -> str:
        """Get configuration value."""
        try:
            return self.config.get(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def get_int(self, section: str, key: str, fallback: int = 0) -> int:
        """Get integer configuration value."""
        try:
            return self.config.getint(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def get_float(self, section: str, key: str, fallback: float = 0.0) -> float:
        """Get float configuration value."""
        try:
            return self.config.getfloat(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def get_bool(self, section: str, key: str, fallback: bool = False) -> bool:
        """Get boolean configuration value."""
        try:
            return self.config.getboolean(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def set(self, section: str, key: str, value: Any) -> None:
        """Set configuration value."""
        if not self.config.has_section(section):
            self.config.add_section(section)
        self.config.set(section, key, str(value))
    
    @property
    def store_name(self) -> str:
        """Get store name."""
        return self.get('store', 'name', 'My Store')
    
    @property
    def store_address(self) -> str:
        """Get store address."""
        return self.get('store', 'address', '')
    
    @property
    def store_phone(self) -> str:
        """Get store phone."""
        return self.get('store', 'phone', '')
    
    @property
    def tax_rate(self) -> float:
        """Get tax rate."""
        return self.get_float('tax', 'rate', 0.0825)
    
    @property
    def tax_name(self) -> str:
        """Get tax name."""
        return self.get('tax', 'tax_name', 'Sales Tax')
    
    @property
    def low_stock_threshold(self) -> int:
        """Get default low stock threshold."""
        return self.get_int('inventory', 'low_stock_threshold', 10)
    
    @property
    def receipt_footer(self) -> str:
        """Get receipt footer."""
        return self.get('receipt', 'footer', 'Thank you!')
    
    @property
    def require_login(self) -> bool:
        """Check if login is required."""
        return self.get_bool('security', 'require_login', False)
    
    @property
    def db_filename(self) -> str:
        """Get database filename."""
        return self.get('database', 'filename', 'pos.db')


def load_config(config_path: str = "config.ini") -> Config:
    """Load configuration from file."""
    return Config(config_path)
