"""Base fetcher abstract class defining the interface for article fetching."""

from abc import ABC, abstractmethod
from typing import List
from urllib.parse import urlparse

from ..models.article import Article
from ..config import SourceConfig, FetchingConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class BaseFetcher(ABC):
    """Abstract base class for article fetchers.

    All fetcher implementations must inherit from this class and implement
    the fetch() method.
    """

    def __init__(self, source_config: SourceConfig, fetching_config: FetchingConfig):
        """Initialize the fetcher.

        Args:
            source_config: Configuration for this specific source
            fetching_config: Global fetching configuration
        """
        self.source_config = source_config
        self.fetching_config = fetching_config
        self.source_name = source_config.name
        self.logger = logger

    @abstractmethod
    def fetch(self) -> List[Article]:
        """Fetch articles from the source.

        Returns:
            List of Article objects

        Raises:
            Exception: If fetching fails
        """
        pass

    def validate_url(self, url: str) -> bool:
        """Validate that a URL is well-formed.

        Args:
            url: URL to validate

        Returns:
            True if URL is valid, False otherwise
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception as e:
            self.logger.warning(f"Invalid URL {url}: {str(e)}")
            return False

    def limit_articles(self, articles: List[Article]) -> List[Article]:
        """Limit the number of articles based on configuration.

        Args:
            articles: List of articles to limit

        Returns:
            Limited list of articles
        """
        max_articles = self.fetching_config.max_articles_per_source
        if len(articles) > max_articles:
            self.logger.info(
                f"Limiting {self.source_name} from {len(articles)} to {max_articles} articles"
            )
            return articles[:max_articles]
        return articles

    def log_success(self, count: int):
        """Log successful fetch operation.

        Args:
            count: Number of articles fetched
        """
        self.logger.info(f"[green]✓[/green] Fetched {count} articles from {self.source_name}")

    def log_failure(self, error: Exception):
        """Log failed fetch operation.

        Args:
            error: The exception that occurred
        """
        self.logger.error(
            f"[red]✗[/red] Failed to fetch from {self.source_name}: {str(error)}"
        )
