"""Article data model for threat intelligence content."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Article:
    """Represents a cyber security article from a threat intelligence source.

    Attributes:
        title: Article title
        url: Full URL to the article
        source: Source name (e.g., "The Hacker News")
        description: Brief description or excerpt from the article
        content: Full article content (optional, may not be fetched)
        published_date: When the article was published
        fetched_date: When we fetched the article
        abstract: AI-generated summary of the article
        tags: List of relevant tags or categories
    """
    title: str
    url: str
    source: str
    description: Optional[str] = None
    content: Optional[str] = None
    published_date: Optional[datetime] = None
    fetched_date: datetime = field(default_factory=datetime.now)
    abstract: Optional[str] = None
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert article to dictionary for serialization."""
        return {
            'title': self.title,
            'url': self.url,
            'source': self.source,
            'description': self.description,
            'content': self.content,
            'published_date': self.published_date.isoformat() if self.published_date else None,
            'fetched_date': self.fetched_date.isoformat(),
            'abstract': self.abstract,
            'tags': self.tags
        }

    def __str__(self) -> str:
        """String representation of the article."""
        return f"{self.source}: {self.title}"

    def has_content(self) -> bool:
        """Check if article has meaningful content for summarization."""
        return bool(self.description or self.content)
