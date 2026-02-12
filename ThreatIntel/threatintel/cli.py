"""Command-line interface for the Threat Intelligence tool."""

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel

from .config import load_config
from .utils.logger import setup_logger, get_logger
from .fetchers.factory import fetch_all_sources
from .summarizer.summarizer import Summarizer
from .output.html_generator import HTMLGenerator

console = Console()


@click.command()
@click.option(
    '--config',
    '-c',
    default='config.yaml',
    type=click.Path(exists=True),
    help='Path to configuration file (default: config.yaml)'
)
@click.option(
    '--output',
    '-o',
    default=None,
    type=click.Path(),
    help='Output directory for generated report'
)
@click.option(
    '--verbose',
    '-v',
    is_flag=True,
    help='Enable verbose logging'
)
@click.option(
    '--dry-run',
    is_flag=True,
    help='Fetch articles but skip summarization and report generation'
)
def main(config: str, output: str, verbose: bool, dry_run: bool):
    """Threat Intelligence Summarization Tool.

    Aggregates cyber security articles from multiple sources, generates AI-powered
    summaries, and produces a professional HTML report.
    """
    try:
        # Display banner
        console.print(Panel.fit(
            "[bold cyan]🛡️  Threat Intelligence Summarizer[/bold cyan]\n"
            "[dim]Powered by OpenAI GPT[/dim]",
            border_style="cyan"
        ))

        # Load configuration
        console.print("\n[bold]Loading configuration...[/bold]")
        try:
            cfg = load_config(config)
        except FileNotFoundError as e:
            console.print(f"[red]✗[/red] {str(e)}")
            sys.exit(1)
        except ValueError as e:
            console.print(f"[red]✗[/red] {str(e)}")
            sys.exit(1)

        # Setup logging
        log_level = "DEBUG" if verbose else cfg.logging.level
        logger = setup_logger(
            level=log_level,
            log_file=cfg.logging.log_file,
            console_output=cfg.logging.console_output
        )

        logger.info("Configuration loaded successfully")
        logger.info(f"Enabled sources: {len([s for s in cfg.sources if s.enabled])}")

        # Override output directory if specified
        if output:
            cfg.output.directory = output

        # Phase 1: Fetch articles
        console.print("\n[bold cyan]Phase 1: Fetching Articles[/bold cyan]")
        console.print("─" * 50)

        articles = fetch_all_sources(cfg.sources, cfg.fetching)

        if not articles:
            console.print("\n[yellow]⚠[/yellow] No articles fetched. Exiting.")
            sys.exit(0)

        console.print(f"\n[green]✓[/green] Successfully fetched {len(articles)} articles")

        if dry_run:
            console.print("\n[yellow]Dry run mode - skipping summarization and report generation[/yellow]")
            console.print("\n[bold]Fetched Articles:[/bold]")
            for i, article in enumerate(articles, 1):
                console.print(f"  {i}. [{article.source}] {article.title}")
            sys.exit(0)

        # Phase 2: Generate summaries
        console.print("\n[bold cyan]Phase 2: Generating AI Summaries[/bold cyan]")
        console.print("─" * 50)

        summarizer = Summarizer(cfg.openai, cfg.summarization)

        # Generate article abstracts
        articles = summarizer.summarize_articles(articles)

        # Generate executive summary
        executive_summary = summarizer.generate_executive_summary(articles)

        # Display cost information
        stats = summarizer.get_usage_stats()
        console.print(
            f"\n[dim]Total tokens used: {stats['total_tokens']} "
            f"| Estimated cost: ${stats['estimated_cost']:.4f}[/dim]"
        )

        # Phase 3: Generate HTML report
        console.print("\n[bold cyan]Phase 3: Generating HTML Report[/bold cyan]")
        console.print("─" * 50)

        html_generator = HTMLGenerator(cfg.output)
        output_path = html_generator.generate_report(
            articles=articles,
            executive_summary=executive_summary
        )

        # Display success message
        console.print("\n" + "═" * 50)
        console.print(Panel.fit(
            f"[bold green]✓ Report Generated Successfully![/bold green]\n\n"
            f"[cyan]Location:[/cyan] {output_path}\n"
            f"[cyan]Articles:[/cyan] {len(articles)}\n"
            f"[cyan]Sources:[/cyan] {len(set(a.source for a in articles))}\n"
            f"[cyan]Tokens Used:[/cyan] {stats['total_tokens']}\n"
            f"[cyan]Est. Cost:[/cyan] ${stats['estimated_cost']:.4f}",
            border_style="green"
        ))

        # Show how to open the file
        output_path_obj = Path(output_path).absolute()
        console.print(f"\n[dim]Open in browser: file://{output_path_obj}[/dim]")

    except KeyboardInterrupt:
        console.print("\n\n[yellow]⚠ Operation cancelled by user[/yellow]")
        sys.exit(130)

    except Exception as e:
        logger = get_logger()
        logger.exception("Unexpected error occurred")
        console.print(f"\n[red]✗ Error:[/red] {str(e)}")
        if verbose:
            console.print("\n[dim]See log file for full traceback[/dim]")
        sys.exit(1)


if __name__ == '__main__':
    main()
