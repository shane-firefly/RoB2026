"""OpenAI API client for generating summaries and abstracts."""

from typing import List, Optional
import tiktoken
from openai import OpenAI
from openai import RateLimitError, APIError, APIConnectionError

from ..config import OpenAIConfig
from ..utils.logger import get_logger
from ..utils.retry import retry_with_backoff

logger = get_logger(__name__)


class OpenAIClient:
    """Wrapper for OpenAI API with error handling and token management."""

    def __init__(self, config: OpenAIConfig):
        """Initialize OpenAI client.

        Args:
            config: OpenAI configuration
        """
        self.config = config
        self.client = OpenAI(api_key=config.api_key)
        self.total_tokens_used = 0
        self.total_cost = 0.0

        # Initialize tokenizer for token counting
        try:
            self.tokenizer = tiktoken.encoding_for_model(config.model)
        except Exception:
            # Fallback to cl100k_base if model not found
            self.tokenizer = tiktoken.get_encoding("cl100k_base")

    @retry_with_backoff(
        max_attempts=3,
        exceptions=(RateLimitError, APIConnectionError, APIError)
    )
    def generate_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> str:
        """Generate a completion using OpenAI API.

        Args:
            system_prompt: System prompt setting the context
            user_prompt: User prompt with the actual request
            max_tokens: Maximum tokens for response (uses config default if None)
            temperature: Temperature for generation (uses config default if None)

        Returns:
            Generated text response

        Raises:
            Exception: If API call fails after retries
        """
        if max_tokens is None:
            max_tokens = self.config.max_tokens
        if temperature is None:
            temperature = self.config.temperature

        # Count tokens in prompts
        prompt_tokens = self._count_tokens(system_prompt + user_prompt)

        logger.debug(
            f"Calling OpenAI API - Prompt tokens: {prompt_tokens}, "
            f"Max response: {max_tokens}"
        )

        try:
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature
            )

            # Extract response text
            content = response.choices[0].message.content

            # Track token usage
            tokens_used = response.usage.total_tokens
            self.total_tokens_used += tokens_used

            # Estimate cost (approximate rates for GPT-4)
            cost = self._estimate_cost(tokens_used)
            self.total_cost += cost

            logger.debug(
                f"API call successful - Tokens used: {tokens_used}, "
                f"Est. cost: ${cost:.4f}"
            )

            return content

        except RateLimitError as e:
            logger.warning(f"Rate limit hit: {str(e)}")
            raise
        except APIError as e:
            logger.error(f"OpenAI API error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling OpenAI API: {str(e)}")
            raise

    def generate_abstract(self, article_text: str, prompt_template: str) -> str:
        """Generate an abstract for an article.

        Args:
            article_text: Article title and content
            prompt_template: Template for the prompt

        Returns:
            Generated abstract
        """
        system_prompt = (
            "You are a cybersecurity threat intelligence analyst specializing in "
            "summarizing security news for executive audiences. Focus on actionable insights."
        )

        user_prompt = f"{prompt_template}\n\n{article_text}"

        # Truncate if too long
        user_prompt = self._truncate_text(user_prompt, max_tokens=2000)

        return self.generate_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature
        )

    def generate_executive_summary(
        self,
        articles_text: str,
        prompt_template: str
    ) -> str:
        """Generate an executive summary from multiple articles.

        Args:
            articles_text: Combined text from multiple articles
            prompt_template: Template for the prompt

        Returns:
            Generated executive summary
        """
        system_prompt = (
            "You are a senior cybersecurity analyst preparing a threat intelligence "
            "briefing for executives. Synthesize the key threats and provide strategic insights."
        )

        user_prompt = f"{prompt_template}\n\n{articles_text}"

        # Truncate if too long
        user_prompt = self._truncate_text(user_prompt, max_tokens=4000)

        return self.generate_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=self.config.executive_summary_tokens,
            temperature=self.config.temperature
        )

    def _count_tokens(self, text: str) -> int:
        """Count tokens in text.

        Args:
            text: Text to count tokens for

        Returns:
            Number of tokens
        """
        try:
            return len(self.tokenizer.encode(text))
        except Exception as e:
            logger.warning(f"Failed to count tokens: {str(e)}")
            # Rough estimate: 1 token ≈ 4 characters
            return len(text) // 4

    def _truncate_text(self, text: str, max_tokens: int) -> str:
        """Truncate text to maximum token count.

        Args:
            text: Text to truncate
            max_tokens: Maximum number of tokens

        Returns:
            Truncated text
        """
        tokens = self.tokenizer.encode(text)
        if len(tokens) <= max_tokens:
            return text

        logger.warning(
            f"Truncating text from {len(tokens)} to {max_tokens} tokens"
        )
        truncated_tokens = tokens[:max_tokens]
        return self.tokenizer.decode(truncated_tokens)

    def _estimate_cost(self, tokens: int) -> float:
        """Estimate cost of API call.

        Args:
            tokens: Number of tokens used

        Returns:
            Estimated cost in USD

        Note: These are approximate rates and may vary
        """
        # Approximate rates (as of 2024)
        rates = {
            "gpt-4-turbo-preview": {"input": 0.01 / 1000, "output": 0.03 / 1000},
            "gpt-4": {"input": 0.03 / 1000, "output": 0.06 / 1000},
            "gpt-3.5-turbo": {"input": 0.0005 / 1000, "output": 0.0015 / 1000},
        }

        model = self.config.model
        if model in rates:
            # Simplified: assume 70% input, 30% output
            rate = rates[model]["input"] * 0.7 + rates[model]["output"] * 0.3
        else:
            # Default to GPT-4 rates for unknown models
            rate = rates["gpt-4"]["input"] * 0.7 + rates["gpt-4"]["output"] * 0.3

        return tokens * rate

    def get_usage_stats(self) -> dict:
        """Get token usage and cost statistics.

        Returns:
            Dictionary with usage statistics
        """
        return {
            "total_tokens": self.total_tokens_used,
            "estimated_cost": round(self.total_cost, 4)
        }
