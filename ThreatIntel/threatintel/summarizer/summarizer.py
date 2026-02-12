"""Summarization orchestrator for articles."""

from typing import List
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from .openai_client import OpenAIClient
from ..models.article import Article
from ..config import OpenAIConfig, SummarizationConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class Summarizer:
    """Orchestrates the summarization of articles using OpenAI."""

    def __init__(
        self,
        openai_config: OpenAIConfig,
        summarization_config: SummarizationConfig
    ):
        """Initialize the summarizer.

        Args:
            openai_config: OpenAI API configuration
            summarization_config: Summarization settings
        """
        self.openai_client = OpenAIClient(openai_config)
        self.config = summarization_config

    def summarize_articles(self, articles: List[Article]) -> List[Article]:
        """Generate abstracts for all articles.

        Args:
            articles: List of articles to summarize

        Returns:
            List of articles with abstracts added
        """
        if not articles:
            logger.warning("No articles to summarize")
            return articles

        logger.info(f"Generating abstracts for {len(articles)} articles...")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        ) as progress:

            task = progress.add_task(
                "[cyan]Summarizing articles...",
                total=len(articles)
            )

            for i, article in enumerate(articles):
                try:
                    if not article.has_content():
                        logger.warning(
                            f"Skipping article without content: {article.title}"
                        )
                        progress.advance(task)
                        continue

                    # Prepare article text
                    article_text = self._prepare_article_text(article)

                    # Generate abstract
                    abstract = self.openai_client.generate_abstract(
                        article_text,
                        self.config.article_abstract_prompt
                    )

                    # Update article with abstract
                    articles[i].abstract = abstract

                    progress.advance(task)

                except Exception as e:
                    logger.error(
                        f"Failed to generate abstract for '{article.title}': {str(e)}"
                    )
                    progress.advance(task)
                    continue

        # Log token usage
        stats = self.openai_client.get_usage_stats()
        logger.info(
            f"[bold]Summarization complete![/bold]\n"
            f"  Tokens used: {stats['total_tokens']}\n"
            f"  Estimated cost: ${stats['estimated_cost']:.4f}"
        )

        return articles

    def generate_executive_summary(self, articles: List[Article]) -> str:
        """Generate an executive summary from all articles.

        Args:
            articles: List of articles to summarize

        Returns:
            Executive summary text
        """
        if not articles:
            return "No articles available for summary."

        logger.info("Generating executive summary...")

        # Prepare combined article text
        articles_text = self._prepare_articles_for_summary(articles)

        try:
            summary = self.openai_client.generate_executive_summary(
                articles_text,
                self.config.executive_summary_prompt
            )

            logger.info("[green]✓[/green] Executive summary generated")
            return summary

        except Exception as e:
            logger.error(f"Failed to generate executive summary: {str(e)}")
            return "Failed to generate executive summary due to an error."

    def _prepare_article_text(self, article: Article) -> str:
        """Prepare article text for summarization.

        Args:
            article: Article to prepare

        Returns:
            Formatted article text
        """
        text_parts = [f"Title: {article.title}"]

        if article.source:
            text_parts.append(f"Source: {article.source}")

        if article.description:
            text_parts.append(f"\nDescription: {article.description}")

        if article.content and article.content != article.description:
            # Only include content if it's different from description
            text_parts.append(f"\nContent: {article.content[:1000]}")  # Limit content length

        return "\n".join(text_parts)

    def _prepare_articles_for_summary(self, articles: List[Article]) -> str:
        """Prepare multiple articles for executive summary.

        Args:
            articles: List of articles

        Returns:
            Combined formatted text
        """
        article_summaries = []

        for i, article in enumerate(articles, 1):
            # Use abstract if available, otherwise use description
            summary_text = article.abstract or article.description or article.title

            article_summary = (
                f"{i}. {article.title}\n"
                f"   Source: {article.source}\n"
                f"   Summary: {summary_text}\n"
            )
            article_summaries.append(article_summary)

        return "\n".join(article_summaries)

    def get_usage_stats(self) -> dict:
        """Get token usage and cost statistics.

        Returns:
            Dictionary with usage statistics
        """
        return self.openai_client.get_usage_stats()
