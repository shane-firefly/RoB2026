# Threat Intelligence Summarizer

A Python-based tool that aggregates cyber security articles from multiple sources, generates AI-powered summaries using OpenAI GPT, and produces professional HTML reports with executive summaries and article abstracts.

## Features

- **Multi-Source Aggregation**: Fetch articles from multiple cyber security news sources
- **Hybrid Fetching**: Intelligently uses RSS feeds with web scraping fallback
- **AI-Powered Summaries**: Generate concise article abstracts and executive summaries using OpenAI GPT
- **Professional Reports**: Beautiful, cyber security-themed HTML reports with dark mode
- **Flexible Configuration**: YAML-based configuration for sources, prompts, and settings
- **Error Handling**: Graceful degradation - continues even if some sources fail
- **Cost Tracking**: Monitor OpenAI token usage and estimated costs

## Installation

### Prerequisites

- Python 3.9 or higher
- OpenAI API key (get one at https://platform.openai.com/api-keys)

### Setup

1. **Clone or download this repository**

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your OpenAI API key**:

   Create a `.env` file in the project root:
   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your API key:
   ```
   OPENAI_API_KEY=your_actual_api_key_here
   ```

5. **Configure sources** (optional):

   Edit `config.yaml` to customize sources, prompts, and settings.

## Usage

### Basic Usage

Run the tool with default configuration:

```bash
python -m threatintel
```

This will:
1. Fetch articles from all enabled sources in `config.yaml`
2. Generate AI summaries for each article
3. Create an executive summary
4. Produce an HTML report in `./output/`

### Command-Line Options

```bash
# Use custom configuration file
python -m threatintel --config custom_config.yaml

# Specify output directory
python -m threatintel --output ./reports

# Enable verbose logging
python -m threatintel --verbose

# Dry run (fetch only, no summarization)
python -m threatintel --dry-run
```

### Full Options

```
Options:
  -c, --config PATH   Path to configuration file (default: config.yaml)
  -o, --output PATH   Output directory for generated report
  -v, --verbose       Enable verbose logging
  --dry-run          Fetch articles but skip summarization
  --help             Show this message and exit
```

## Configuration

The tool is configured via `config.yaml`. Here's what you can customize:

### OpenAI Settings

```yaml
openai:
  api_key: ${OPENAI_API_KEY}  # Use environment variable
  model: "gpt-4-turbo-preview"  # or gpt-3.5-turbo for lower cost
  max_tokens: 500
  temperature: 0.3
```

### Adding Sources

Add new cyber security news sources:

```yaml
sources:
  - name: "Example Security Blog"
    url: "https://example.com"
    type: "auto"  # auto, rss, or scrape
    rss_url: "https://example.com/feed/"
    enabled: true
```

**Source Types:**
- `auto`: Try RSS first, fall back to web scraping
- `rss`: RSS/Atom feed only
- `scrape`: Web scraping only (requires scraping config)

### Popular Cyber Security Sources

The tool comes pre-configured with several popular sources:

- **The Hacker News** - Latest cyber security news
- **Krebs on Security** - In-depth security journalism
- **Bleeping Computer** - Tech and security news
- **Dark Reading** - Cyber security analysis
- **Security Week** - Security news and events

You can enable/disable sources by setting `enabled: true/false`.

### Customizing Prompts

Customize how the AI summarizes content:

```yaml
summarization:
  article_abstract_prompt: |
    Your custom prompt here...

  executive_summary_prompt: |
    Your custom prompt here...
```

### Output Settings

```yaml
output:
  directory: "./output"
  filename_template: "threat_intel_report_{date}.html"
  styling_theme: "dark"  # or "light"
```

## Output

The tool generates a single-file HTML report containing:

1. **Header** - Report metadata (date, source count, article count)
2. **Executive Summary** - AI-generated overview of key threats and trends
3. **Article Cards** - Each article with:
   - Title and link to original article
   - Source and publication date
   - AI-generated abstract
   - Link to full article

### Example Output

Reports are saved to `./output/` with timestamps:
```
output/threat_intel_report_2024-01-15_143022.html
```

Open in your browser:
```bash
open output/threat_intel_report_2024-01-15_143022.html
```

## Project Structure

```
ThreatIntel/
├── threatintel/              # Main package
│   ├── fetchers/            # Article fetching modules
│   │   ├── base.py          # Base fetcher class
│   │   ├── rss_fetcher.py   # RSS feed parser
│   │   ├── web_scraper.py   # Web scraping
│   │   └── factory.py       # Fetcher factory
│   ├── summarizer/          # AI summarization
│   │   ├── openai_client.py # OpenAI API wrapper
│   │   └── summarizer.py    # Summarization logic
│   ├── output/              # Report generation
│   │   ├── html_generator.py
│   │   └── templates/
│   │       └── report.html
│   ├── models/              # Data models
│   │   └── article.py
│   ├── utils/               # Utilities
│   │   ├── logger.py
│   │   └── retry.py
│   ├── config.py            # Configuration management
│   ├── cli.py              # CLI interface
│   └── __main__.py         # Entry point
├── static/                  # Static assets
│   └── styles.css          # Report styling
├── output/                  # Generated reports
├── logs/                    # Log files
├── config.yaml             # Configuration file
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
└── README.md              # This file
```

## Cost Considerations

The tool uses OpenAI's API which incurs costs based on token usage:

- **GPT-4 Turbo**: ~$0.01-0.03 per 1K tokens
- **GPT-3.5 Turbo**: ~$0.0005-0.0015 per 1K tokens (much cheaper)

**Typical usage:**
- 10 articles × 500 tokens/abstract = 5,000 tokens
- 1 executive summary = 1,000 tokens
- Total: ~6,000 tokens ≈ $0.18 (GPT-4) or $0.009 (GPT-3.5)

**Cost control tips:**
1. Use `gpt-3.5-turbo` for lower costs
2. Adjust `max_articles_per_source` to limit articles
3. Reduce `max_tokens` for shorter summaries
4. Use `--dry-run` to test without API calls

## Troubleshooting

### "OpenAI API key is required"

Make sure you've:
1. Created a `.env` file with `OPENAI_API_KEY=your_key`
2. Or set the environment variable: `export OPENAI_API_KEY=your_key`

### "No articles fetched"

Check that:
1. Sources are enabled (`enabled: true`)
2. RSS URLs are correct
3. Network connection is working
4. Use `--verbose` for detailed logs

### "Rate limit exceeded"

OpenAI has rate limits. The tool includes:
- Automatic retry with exponential backoff
- Rate limiting between requests

If you hit limits frequently, consider:
- Reducing `max_articles_per_source`
- Increasing `rate_limit_delay`
- Upgrading your OpenAI plan

### Web scraping issues

If a source fails:
1. Check if the RSS URL is correct
2. Verify the website is accessible
3. Update scraping selectors if site structure changed
4. Set `type: "rss"` to skip scraping fallback

## Development

### Running Tests

```bash
pytest
```

### Code Style

```bash
black threatintel/
flake8 threatintel/
```

### Adding New Features

1. **New Source Type**: Extend `BaseFetcher` in `threatintel/fetchers/`
2. **Custom Summarizer**: Extend or replace `OpenAIClient`
3. **Output Format**: Create new generator in `threatintel/output/`

## Security

- Never commit your `.env` file or API keys
- Keep dependencies updated: `pip install --upgrade -r requirements.txt`
- Review fetched content before trusting summaries
- Use environment variables for sensitive configuration

## License

This project is provided as-is for cyber security professionals and researchers.

## Contributing

Contributions welcome! Areas for improvement:

- Additional threat intelligence sources
- Alternative AI providers (Anthropic Claude, local LLMs)
- IOC extraction from articles
- STIX/TAXII export formats
- Email notifications
- Scheduled execution

## Acknowledgments

- Powered by OpenAI GPT API
- Built with Python, Jinja2, BeautifulSoup, and Click
- Inspired by the cyber security community's need for efficient threat intelligence aggregation

## Support

For issues, questions, or suggestions:
1. Check the troubleshooting section
2. Review logs in `logs/threatintel.log`
3. Use `--verbose` flag for detailed output
4. Open an issue with full error messages and config (redact sensitive data)

---

**Happy Threat Hunting! 🛡️**
