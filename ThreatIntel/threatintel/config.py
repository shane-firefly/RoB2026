"""Configuration management for threat intelligence tool."""

import os
import re
from pathlib import Path
from typing import Optional, List, Literal

import yaml
from pydantic import BaseModel, Field, field_validator
from dotenv import load_dotenv


class ScrapingConfig(BaseModel):
    """Web scraping configuration for a source."""
    article_selector: str
    title_selector: str
    link_selector: str
    description_selector: Optional[str] = None
    date_selector: Optional[str] = None


class SourceConfig(BaseModel):
    """Configuration for a single threat intelligence source."""
    name: str
    url: str
    type: Literal["auto", "rss", "scrape"] = "auto"
    rss_url: Optional[str] = None
    enabled: bool = True
    scraping: Optional[ScrapingConfig] = None

    @field_validator('type')
    @classmethod
    def validate_type(cls, v):
        """Validate source type."""
        if v not in ["auto", "rss", "scrape"]:
            raise ValueError("type must be one of: auto, rss, scrape")
        return v


class OpenAIConfig(BaseModel):
    """OpenAI API configuration."""
    api_key: str
    model: str = "gpt-4-turbo-preview"
    max_tokens: int = 500
    temperature: float = 0.3
    executive_summary_tokens: int = 1000

    @field_validator('api_key')
    @classmethod
    def validate_api_key(cls, v):
        """Ensure API key is not empty."""
        if not v or v == "your_openai_api_key_here":
            raise ValueError(
                "OpenAI API key is required. Set OPENAI_API_KEY environment variable."
            )
        return v


class FetchingConfig(BaseModel):
    """Configuration for fetching articles."""
    user_agent: str = "ThreatIntel-Summarizer/1.0"
    timeout: int = 30
    max_articles_per_source: int = 10
    respect_robots_txt: bool = True
    rate_limit_delay: float = 1.0
    retry_attempts: int = 3
    retry_backoff: float = 2.0


class SummarizationConfig(BaseModel):
    """Configuration for AI summarization."""
    executive_summary_prompt: str = Field(
        default=(
            "You are a cybersecurity analyst. Analyze the following threat intelligence "
            "articles and provide a concise executive summary highlighting key threats, "
            "trends, and actionable insights. Focus on: critical vulnerabilities, active "
            "threat actors, emerging attack vectors, and recommended actions."
        )
    )
    article_abstract_prompt: str = Field(
        default=(
            "Summarize the following cybersecurity article in 2-3 sentences. Focus on "
            "the key threat, impact, and any recommended actions or mitigations."
        )
    )
    batch_size: int = 5
    enable_caching: bool = True


class OutputConfig(BaseModel):
    """Configuration for output generation."""
    directory: str = "./output"
    filename_template: str = "threat_intel_report_{date}.html"
    date_format: str = "%Y-%m-%d_%H%M%S"
    include_source_content: bool = False
    styling_theme: Literal["dark", "light"] = "dark"


class LoggingConfig(BaseModel):
    """Configuration for logging."""
    level: str = "INFO"
    log_file: str = "./logs/threatintel.log"
    console_output: bool = True
    json_format: bool = False

    @field_validator('level')
    @classmethod
    def validate_level(cls, v):
        """Validate logging level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"level must be one of: {', '.join(valid_levels)}")
        return v.upper()


class Config(BaseModel):
    """Main configuration for the threat intelligence tool."""
    openai: OpenAIConfig
    sources: List[SourceConfig]
    fetching: FetchingConfig = Field(default_factory=FetchingConfig)
    summarization: SummarizationConfig = Field(default_factory=SummarizationConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    @field_validator('sources')
    @classmethod
    def validate_sources(cls, v):
        """Ensure at least one enabled source exists."""
        if not v:
            raise ValueError("At least one source must be configured")
        enabled_sources = [s for s in v if s.enabled]
        if not enabled_sources:
            raise ValueError("At least one source must be enabled")
        return v


def substitute_env_vars(config_dict: dict) -> dict:
    """Recursively substitute environment variables in config.

    Environment variables should be specified as ${VAR_NAME}.

    Args:
        config_dict: Configuration dictionary

    Returns:
        Configuration dictionary with substituted values
    """
    def substitute_value(value):
        if isinstance(value, str):
            # Find all ${VAR_NAME} patterns
            pattern = r'\$\{([^}]+)\}'
            matches = re.findall(pattern, value)
            for var_name in matches:
                env_value = os.getenv(var_name, '')
                if not env_value:
                    raise ValueError(
                        f"Environment variable {var_name} is not set but required in config"
                    )
                value = value.replace(f'${{{var_name}}}', env_value)
            return value
        elif isinstance(value, dict):
            return {k: substitute_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [substitute_value(item) for item in value]
        else:
            return value

    return substitute_value(config_dict)


def load_config(config_path: str = "config.yaml") -> Config:
    """Load and validate configuration from YAML file.

    Args:
        config_path: Path to YAML configuration file

    Returns:
        Validated Config object

    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If configuration is invalid
    """
    # Load environment variables from .env file
    load_dotenv()

    # Check if config file exists
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}\n"
            "Please create a config.yaml file. See config.yaml.example for reference."
        )

    # Load YAML
    with open(config_file, 'r') as f:
        config_dict = yaml.safe_load(f)

    # Substitute environment variables
    config_dict = substitute_env_vars(config_dict)

    # Validate with Pydantic
    try:
        config = Config(**config_dict)
        return config
    except Exception as e:
        raise ValueError(f"Invalid configuration: {str(e)}")


def get_default_config() -> dict:
    """Get default configuration template as dictionary.

    Returns:
        Dictionary with default configuration structure
    """
    return {
        'openai': {
            'api_key': '${OPENAI_API_KEY}',
            'model': 'gpt-4-turbo-preview',
            'max_tokens': 500,
            'temperature': 0.3,
            'executive_summary_tokens': 1000
        },
        'sources': [
            {
                'name': 'The Hacker News',
                'url': 'https://thehackernews.com',
                'type': 'auto',
                'rss_url': 'https://thehackernews.com/feeds/posts/default',
                'enabled': True
            }
        ],
        'fetching': {
            'timeout': 30,
            'max_articles_per_source': 10,
            'rate_limit_delay': 1.0,
            'retry_attempts': 3
        },
        'output': {
            'directory': './output',
            'filename_template': 'threat_intel_report_{date}.html',
            'styling_theme': 'dark'
        },
        'logging': {
            'level': 'INFO',
            'log_file': './logs/threatintel.log',
            'console_output': True
        }
    }
