"""RSS/Atom feed fetcher for article collection."""

import time
from datetime import datetime
from typing import List

import feedparser
from dateutil import parser as date_parser

from .base import BaseFetcher
from ..models.article import Article
from ..utils.retry import retry_with_backoff


class RSSFetcher(BaseFetcher):
    """Fetches articles from RSS/Atom feeds."""

    @retry_with_backoff(max_attempts=3, exceptions=(Exception,))
    def fetch(self) -> List[Article]:
        """Fetch articles from RSS/Atom feed.

        Returns:
            List of Article objects

        Raises:
            ValueError: If RSS URL is not configured
            Exception: If fetching or parsing fails
        """
        if not self.source_config.rss_url:
            raise ValueError(f"RSS URL not configured for {self.source_name}")

        self.logger.debug(f"Fetching RSS feed from {self.source_config.rss_url}")

        # Respect rate limiting
        time.sleep(self.fetching_config.rate_limit_delay)

        # Parse the feed
        feed = feedparser.parse(
            self.source_config.rss_url,
            agent=self.fetching_config.user_agent
        )

        # Check for parsing errors
        if feed.bozo and not feed.entries:
            raise Exception(f"Failed to parse RSS feed: {getattr(feed, 'bozo_exception', 'Unknown error')}")

        # Convert feed entries to Article objects
        articles = []
        for entry in feed.entries:
            try:
                article = self._parse_entry(entry)
                if article:
                    articles.append(article)
            except Exception as e:
                self.logger.warning(
                    f"Failed to parse entry from {self.source_name}: {str(e)}"
                )
                continue

        if not articles:
            self.logger.warning(f"No articles found in RSS feed for {self.source_name}")
            return []

        # Limit articles based on configuration
        articles = self.limit_articles(articles)

        self.log_success(len(articles))
        return articles

    def _parse_entry(self, entry) -> Article:
        """Parse a single RSS feed entry into an Article.

        Args:
            entry: Feed entry from feedparser

        Returns:
            Article object or None if parsing fails
        """
        # Extract title (required)
        title = getattr(entry, 'title', '').strip()
        if not title:
            return None

        # Extract link (required)
        link = getattr(entry, 'link', '').strip()
        if not link or not self.validate_url(link):
            return None

        # Extract description/summary
        description = None
        if hasattr(entry, 'summary'):
            description = entry.summary
        elif hasattr(entry, 'description'):
            description = entry.description

        # Clean HTML tags from description if present
        if description:
            description = self._clean_html(description)

        # Extract published date
        published_date = self._parse_date(entry)

        # Extract content (may be more detailed than description)
        content = None
        if hasattr(entry, 'content') and entry.content:
            # feedparser stores content as a list of dicts
            content = entry.content[0].get('value', '') if entry.content else None
            if content:
                content = self._clean_html(content)

        # Create Article object
        article = Article(
            title=title,
            url=link,
            source=self.source_name,
            description=description,
            content=content,
            published_date=published_date
        )

        return article

    def _parse_date(self, entry) -> datetime:
        """Parse date from feed entry.

        Args:
            entry: Feed entry from feedparser

        Returns:
            datetime object or None if parsing fails
        """
        # Try different date fields
        date_fields = ['published_parsed', 'updated_parsed', 'created_parsed']
        for field in date_fields:
            if hasattr(entry, field):
                time_struct = getattr(entry, field)
                if time_struct:
                    try:
                        return datetime(*time_struct[:6])
                    except Exception:
                        pass

        # Try string date fields
        string_fields = ['published', 'updated', 'created']
        for field in string_fields:
            if hasattr(entry, field):
                date_string = getattr(entry, field)
                if date_string:
                    try:
                        return date_parser.parse(date_string)
                    except Exception:
                        pass

        return None

    def _clean_html(self, text: str) -> str:
        """Remove HTML tags from text.

        Args:
            text: Text possibly containing HTML

        Returns:
            Cleaned text
        """
        if not text:
            return ""

        # Simple HTML tag removal
        import re
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Decode HTML entities
        try:
            import html
            text = html.unescape(text)
        except Exception:
            pass

        return text.strip()
