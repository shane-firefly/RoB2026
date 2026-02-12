"""Factory for creating appropriate fetcher instances."""

from typing import List

from .base import BaseFetcher
from .rss_fetcher import RSSFetcher
from .web_scraper import WebScraper
from ..models.article import Article
from ..config import SourceConfig, FetchingConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class FetcherFactory:
    """Factory for creating and managing article fetchers."""

    @staticmethod
    def create_fetcher(
        source_config: SourceConfig,
        fetching_config: FetchingConfig
    ) -> BaseFetcher:
        """Create appropriate fetcher based on source configuration.

        Args:
            source_config: Configuration for the source
            fetching_config: Global fetching configuration

        Returns:
            Appropriate fetcher instance

        Raises:
            ValueError: If source type is invalid or configuration is insufficient
        """
        if source_config.type == "rss":
            if not source_config.rss_url:
                raise ValueError(f"RSS URL required for {source_config.name}")
            return RSSFetcher(source_config, fetching_config)

        elif source_config.type == "scrape":
            if not source_config.scraping:
                raise ValueError(f"Scraping configuration required for {source_config.name}")
            return WebScraper(source_config, fetching_config)

        elif source_config.type == "auto":
            # Auto mode: will try RSS first, then fall back to scraping
            return AutoFetcher(source_config, fetching_config)

        else:
            raise ValueError(f"Unknown fetcher type: {source_config.type}")


class AutoFetcher(BaseFetcher):
    """Automatic fetcher that tries RSS first, falls back to web scraping."""

    def fetch(self) -> List[Article]:
        """Fetch articles using RSS if available, otherwise web scraping.

        Returns:
            List of Article objects
        """
        articles = []

        # Try RSS first if URL is configured
        if self.source_config.rss_url:
            try:
                self.logger.debug(f"Attempting RSS fetch for {self.source_name}")
                rss_fetcher = RSSFetcher(self.source_config, self.fetching_config)
                articles = rss_fetcher.fetch()

                if articles:
                    return articles

                self.logger.debug(f"RSS fetch returned no articles for {self.source_name}")

            except Exception as e:
                self.logger.warning(
                    f"RSS fetch failed for {self.source_name}: {str(e)}. "
                    "Attempting web scraping..."
                )

        # Fall back to web scraping
        if self.source_config.scraping:
            try:
                self.logger.debug(f"Attempting web scraping for {self.source_name}")
                web_scraper = WebScraper(self.source_config, self.fetching_config)
                articles = web_scraper.fetch()

                if articles:
                    return articles

            except Exception as e:
                self.logger.error(
                    f"Web scraping also failed for {self.source_name}: {str(e)}"
                )
                raise

        else:
            # No scraping config available
            if not self.source_config.rss_url:
                raise ValueError(
                    f"Neither RSS URL nor scraping configuration provided for {self.source_name}"
                )
            else:
                # RSS failed and no scraping fallback
                raise Exception(
                    f"RSS fetch failed for {self.source_name} and no scraping configuration available"
                )

        return articles


def fetch_all_sources(
    source_configs: List[SourceConfig],
    fetching_config: FetchingConfig
) -> List[Article]:
    """Fetch articles from all configured and enabled sources.

    Args:
        source_configs: List of source configurations
        fetching_config: Global fetching configuration

    Returns:
        Combined list of articles from all sources
    """
    all_articles = []
    failed_sources = []

    for source_config in source_configs:
        if not source_config.enabled:
            logger.info(f"Skipping disabled source: {source_config.name}")
            continue

        try:
            logger.info(f"Fetching from {source_config.name}...")
            fetcher = FetcherFactory.create_fetcher(source_config, fetching_config)
            articles = fetcher.fetch()
            all_articles.extend(articles)

        except Exception as e:
            logger.error(f"Failed to fetch from {source_config.name}: {str(e)}")
            failed_sources.append(source_config.name)
            continue

    # Log summary
    logger.info(
        f"\n[bold]Fetch Summary:[/bold]\n"
        f"  Total articles: {len(all_articles)}\n"
        f"  Sources processed: {len(source_configs) - len(failed_sources)}/{len(source_configs)}\n"
        f"  Failed sources: {', '.join(failed_sources) if failed_sources else 'None'}"
    )

    return all_articles
