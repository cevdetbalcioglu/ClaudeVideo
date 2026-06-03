"""
Utility functions for the bedtime stories pipeline.
"""

import os
import json
import yaml
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import logging
from functools import wraps
import time
from loguru import logger as loguru_logger

# Configure loguru
def setup_logger(name: str, log_dir: str = "output/logs") -> None:
    """Setup logging with loguru."""
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
    
    loguru_logger.remove()  # Remove default handler
    loguru_logger.add(
        lambda msg: print(msg, end=""),
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
        level="INFO"
    )
    loguru_logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}",
        level="DEBUG",
        rotation="500 MB"
    )

def get_logger(name: str) -> Any:
    """Get logger instance."""
    return loguru_logger.bind(name=name)

# Path Management
class Paths:
    """Manage all project paths."""
    
    ROOT = Path(__file__).parent.parent
    CONFIG = ROOT / "config"
    SRC = ROOT / "src"
    TEMPLATES = ROOT / "templates"
    OUTPUT = ROOT / "output"
    ASSETS = OUTPUT / "assets"
    VIDEOS = OUTPUT / "videos"
    TEMP = OUTPUT / "temp"
    LOGS = OUTPUT / "logs"
    
    @staticmethod
    def ensure_dirs():
        """Create all necessary directories."""
        for path in [Paths.ASSETS, Paths.VIDEOS, Paths.TEMP, Paths.LOGS]:
            path.mkdir(parents=True, exist_ok=True)
    
    @staticmethod
    def get_story_dir(story_id: str) -> Path:
        """Get story-specific directory."""
        story_dir = Paths.VIDEOS / story_id
        story_dir.mkdir(parents=True, exist_ok=True)
        return story_dir

# Configuration Management
class Config:
    """Load and manage configuration."""
    
    _instance: Optional['Config'] = None
    _config: Dict[str, Any] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._config:
            self._load_config()
    
    @staticmethod
    def _load_config() -> None:
        """Load YAML configuration."""
        config_file = Paths.CONFIG / "settings.yaml"
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                Config._config = yaml.safe_load(f)
        else:
            Config._config = {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get config value with dot notation."""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default
    
    def __getitem__(self, key: str) -> Any:
        return self.get(key)

# Decorators
def timer(func):
    """Time function execution."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger(__name__)
        start = time.time()
        logger.info(f"Starting: {func.__name__}")
        try:
            result = func(*args, **kwargs)
            elapsed = time.time() - start
            logger.info(f"Completed: {func.__name__} ({elapsed:.2f}s)")
            return result
        except Exception as e:
            elapsed = time.time() - start
            logger.error(f"Failed: {func.__name__} ({elapsed:.2f}s) - {str(e)}")
            raise
    return wrapper

def retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """Retry decorator with exponential backoff."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(__name__)
            attempt = 0
            current_delay = delay
            
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempt += 1
                    if attempt >= max_attempts:
                        logger.error(f"{func.__name__} failed after {max_attempts} attempts")
                        raise
                    logger.warning(f"{func.__name__} attempt {attempt} failed: {str(e)}. Retrying in {current_delay}s...")
                    time.sleep(current_delay)
                    current_delay *= backoff
        return wrapper
    return decorator

# JSON Utilities
def save_json(data: Dict[str, Any], filepath: Path, pretty: bool = True) -> None:
    """Save data to JSON file."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2 if pretty else None)

def load_json(filepath: Path) -> Dict[str, Any]:
    """Load data from JSON file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

# Text Processing
def slugify(text: str) -> str:
    """Convert text to URL-friendly slug."""
    import re
    # Turkish character handling
    replacements = {
        'ç': 'c', 'Ç': 'C',
        'ğ': 'g', 'Ğ': 'G',
        'ı': 'i', 'İ': 'I',
        'ö': 'o', 'Ö': 'O',
        'ş': 's', 'Ş': 'S',
        'ü': 'u', 'Ü': 'U'
    }
    
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    
    # Convert to lowercase and remove special chars
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '_', text)
    text = text.strip('_')
    return text

def truncate(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to max length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

# File Operations
def cleanup_directory(directory: Path, pattern: str = "*", recursive: bool = False) -> int:
    """Delete files matching pattern. Returns count of deleted files."""
    import glob
    
    if not directory.exists():
        return 0
    
    pattern_path = directory / pattern
    files = glob.glob(str(pattern_path), recursive=recursive)
    
    deleted = 0
    for file in files:
        if os.path.isfile(file):
            try:
                os.remove(file)
                deleted += 1
            except Exception as e:
                logger = get_logger(__name__)
                logger.warning(f"Failed to delete {file}: {str(e)}")
    
    return deleted

def get_file_size(filepath: Path) -> str:
    """Get human-readable file size."""
    size = filepath.stat().st_size
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} TB"

# Timestamp utilities
def get_timestamp() -> str:
    """Get current timestamp for filenames."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def get_date_str() -> str:
    """Get current date string."""
    return datetime.now().strftime("%Y%m%d")

# Video utilities
def seconds_to_timecode(seconds: float) -> str:
    """Convert seconds to timecode format (HH:MM:SS.mmm)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"

def timecode_to_seconds(timecode: str) -> float:
    """Convert timecode to seconds."""
    parts = timecode.split(':')
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])

# Data validation
def validate_email(email: str) -> bool:
    """Validate email format."""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_url(url: str) -> bool:
    """Validate URL format."""
    import re
    pattern = r'^https?://[^\s/$.?#].[^\s]*$'
    return re.match(pattern, url) is not None

# Progress tracking
class ProgressTracker:
    """Track progress of long-running tasks."""
    
    def __init__(self, total: int, name: str = "Task"):
        self.total = total
        self.current = 0
        self.name = name
        self.logger = get_logger(__name__)
    
    def update(self, amount: int = 1) -> None:
        """Update progress."""
        self.current += amount
        percentage = (self.current / self.total) * 100
        self.logger.info(f"{self.name}: {self.current}/{self.total} ({percentage:.1f}%)")
    
    def complete(self) -> None:
        """Mark as complete."""
        self.logger.info(f"{self.name}: Complete!")

if __name__ == "__main__":
    # Test
    setup_logger("test")
    logger = get_logger("test")
    logger.info("Logging setup complete")
    
    config = Config()
    print(f"Config loaded: {bool(config._config)}")
    
    print(f"Slugify test: {slugify('Uzaydaki Küçük Yıldız')}")
