"""Web scraper for sites without RSS feeds."""

import time
from typing import List
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .base import BaseFetcher
from ..models.article import Article
from ..utils.retry import retry_with_backoff


class WebScraper(BaseFetcher):
    """Scrapes articles from web pages using BeautifulSoup."""

    @retry_with_backoff(max_attempts=3, exceptions=(requests.RequestException,))
    def fetch(self) -> List[Article]:
        """Fetch articles by scraping the website.

        Returns:
            List of Article objects

        Raises:
            ValueError: If scraping configuration is missing
            Exception: If scraping fails
        """
        if not self.source_config.scraping:
            raise ValueError(f"Scraping configuration not provided for {self.source_name}")

        self.logger.debug(f"Scraping articles from {self.source_config.url}")

        # Respect rate limiting
        time.sleep(self.fetching_config.rate_limit_delay)

        # Fetch the page
        response = requests.get(
            self.source_config.url,
            headers={'User-Agent': self.fetching_config.user_agent},
            timeout=self.fetching_config.timeout
        )
        response.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(response.content, 'lxml')

        # Extract articles
        articles = []
        scraping_config = self.source_config.scraping

        # Find all article elements
        article_elements = soup.select(scraping_config.article_selector)

        if not article_elements:
            self.logger.warning(
                f"No articles found using selector '{scraping_config.article_selector}' "
                f"for {self.source_name}"
            )
            return []

        for element in article_elements:
            try:
                article = self._parse_article_element(element, scraping_config)
                if article:
                    articles.append(article)
            except Exception as e:
                self.logger.debug(f"Failed to parse article element: {str(e)}")
                continue

        if not articles:
            self.logger.warning(f"No valid articles extracted from {self.source_name}")
            return []

        # Limit articles based on configuration
        articles = self.limit_articles(articles)

        self.log_success(len(articles))
        return articles

    def _parse_article_element(self, element, scraping_config) -> Article:
        """Parse a single article element.

        Args:
            element: BeautifulSoup element containing article
            scraping_config: Scraping configuration with selectors

        Returns:
            Article object or None if parsing fails
        """
        # Extract title
        title_elem = element.select_one(scraping_config.title_selector)
        if not title_elem:
            return None
        title = title_elem.get_text(strip=True)

        # Extract link
        link_elem = element.select_one(scraping_config.link_selector)
        if not link_elem:
            return None

        # Get href attribute
        link = link_elem.get('href', '')
        if not link:
            return None

        # Convert relative URLs to absolute
        link = urljoin(self.source_config.url, link)

        # Validate URL
        if not self.validate_url(link):
            return None

        # Extract description (optional)
        description = None
        if scraping_config.description_selector:
            desc_elem = element.select_one(scraping_config.description_selector)
            if desc_elem:
                description = desc_elem.get_text(strip=True)

        # Extract published date (optional)
        published_date = None
        if scraping_config.date_selector:
            date_elem = element.select_one(scraping_config.date_selector)
            if date_elem:
                date_text = date_elem.get_text(strip=True)
                published_date = self._parse_date_string(date_text)

        # Create Article object
        article = Article(
            title=title,
            url=link,
            source=self.source_name,
            description=description,
            published_date=published_date
        )

        return article

    def _parse_date_string(self, date_string: str):
        """Parse date string into datetime object.

        Args:
            date_string: Date string to parse

        Returns:
            datetime object or None if parsing fails
        """
        if not date_string:
            return None

        try:
            from dateutil import parser as date_parser
            return date_parser.parse(date_string)
        except Exception as e:
            self.logger.debug(f"Failed to parse date '{date_string}': {str(e)}")
            return None
