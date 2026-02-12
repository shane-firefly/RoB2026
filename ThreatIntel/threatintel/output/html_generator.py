"""HTML report generator using Jinja2 templates."""

from datetime import datetime
from pathlib import Path
from typing import List

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..models.article import Article
from ..config import OutputConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class HTMLGenerator:
    """Generates HTML reports from articles and summaries."""

    def __init__(self, output_config: OutputConfig):
        """Initialize the HTML generator.

        Args:
            output_config: Output configuration
        """
        self.config = output_config

        # Setup Jinja2 environment
        template_dir = Path(__file__).parent / "templates"
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )

    def generate_report(
        self,
        articles: List[Article],
        executive_summary: str,
        output_filename: str = None
    ) -> str:
        """Generate HTML report.

        Args:
            articles: List of articles with abstracts
            executive_summary: Executive summary text
            output_filename: Optional custom output filename

        Returns:
            Path to generated HTML file
        """
        logger.info("Generating HTML report...")

        # Load CSS content
        css_content = self._load_css()

        # Prepare template context
        generation_date = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        sources = set(article.source for article in articles)

        context = {
            'articles': articles,
            'executive_summary': self._format_summary(executive_summary),
            'generation_date': generation_date,
            'article_count': len(articles),
            'source_count': len(sources),
            'css_content': css_content
        }

        # Render template
        template = self.env.get_template('report.html')
        html_content = template.render(**context)

        # Determine output path
        if output_filename is None:
            output_filename = self._generate_filename()

        output_path = Path(self.config.directory) / output_filename

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write HTML file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        logger.info(f"[green]✓[/green] Report generated: {output_path}")

        return str(output_path)

    def _load_css(self) -> str:
        """Load CSS content from static directory.

        Returns:
            CSS content as string
        """
        # Try to find CSS file in static directory
        possible_paths = [
            Path(__file__).parent.parent.parent / "static" / "styles.css",
            Path("static/styles.css"),
            Path(__file__).parent / "static" / "styles.css"
        ]

        for css_path in possible_paths:
            if css_path.exists():
                with open(css_path, 'r', encoding='utf-8') as f:
                    return f.read()

        # Fallback: minimal CSS if file not found
        logger.warning("CSS file not found, using minimal fallback styles")
        return self._get_fallback_css()

    def _get_fallback_css(self) -> str:
        """Get minimal fallback CSS.

        Returns:
            Basic CSS string
        """
        return """
        body {
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: #1a1a2e;
            color: #e0e0e0;
        }
        .header { padding: 20px; background: #16213e; margin-bottom: 20px; }
        .title { color: #00ffff; }
        .article-card { background: #16213e; padding: 20px; margin: 20px 0; }
        a { color: #00ffff; }
        """

    def _format_summary(self, summary: str) -> str:
        """Format executive summary for HTML display.

        Args:
            summary: Raw summary text (HTML formatted)

        Returns:
            Formatted HTML string
        """
        if not summary:
            return "<p>No executive summary available.</p>"

        # Check if content already contains HTML tags
        if any(tag in summary for tag in ['<p>', '<ul>', '<ol>', '<strong>', '<h3>', '<h4>']):
            # Content is already HTML formatted, return as-is
            return summary.strip()

        # Fallback: If no HTML tags detected, wrap paragraphs in <p> tags
        paragraphs = summary.split('\n\n')
        formatted_paragraphs = [f"<p>{p.strip()}</p>" for p in paragraphs if p.strip()]

        return '\n'.join(formatted_paragraphs)

    def _generate_filename(self) -> str:
        """Generate output filename based on template.

        Returns:
            Filename string
        """
        date_str = datetime.now().strftime(self.config.date_format)
        filename = self.config.filename_template.replace('{date}', date_str)

        # Ensure .html extension
        if not filename.endswith('.html'):
            filename += '.html'

        return filename
