"""
DeepSeek LLM Service - Interface for DeepSeek API
"""
import logging
from typing import List, Dict, Optional
import httpx
import json
import time

from app.core.config import settings

logger = logging.getLogger(__name__)


class DeepSeekService:
    """
    Service for interacting with DeepSeek LLM API
    Compatible with OpenAI API format
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        Initialize DeepSeek service

        Args:
            api_key: DeepSeek API key (defaults to settings)
            api_base: API base URL (defaults to settings)
            model: Model name (defaults to settings)
        """
        self.api_key = api_key or settings.DEEPSEEK_API_KEY
        self.api_base = api_base or settings.DEEPSEEK_API_BASE
        self.model = model or settings.DEEPSEEK_MODEL

        if not self.api_key:
            raise ValueError("DeepSeek API key is required")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        logger.info(f"DeepSeek service initialized with model: {self.model}")

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        stream: bool = False
    ) -> Dict:
        """
        Create a chat completion

        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-2)
            stream: Whether to stream the response

        Returns:
            API response dictionary
        """
        max_tokens = max_tokens or settings.DEEPSEEK_MAX_TOKENS
        temperature = temperature if temperature is not None else settings.DEEPSEEK_TEMPERATURE

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": stream,
            "reasoning_effort": "none",
        }

        try:
            # Calculate timeout based on expected tokens (rough estimate: 10 tokens/second)
            estimated_time = (max_tokens / 10) + 30  # Add 30s buffer
            timeout_seconds = max(60.0, min(estimated_time, 180.0))  # Between 60-180s

            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.post(
                    f"{self.api_base}/chat/completions",
                    headers=self.headers,
                    json=payload
                )

                response.raise_for_status()
                result = response.json()

                logger.info(f"DeepSeek API call successful. Tokens used: {result.get('usage', {})}")

                return result

        except httpx.HTTPStatusError as e:
            logger.error(f"DeepSeek API error: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"DeepSeek API call failed: {str(e)}")
            raise

    async def generate_text(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> str:
        """
        Generate text from a prompt

        Args:
            prompt: User prompt
            system_message: Optional system message
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated text
        """
        messages = []

        if system_message:
            messages.append({
                "role": "system",
                "content": system_message
            })

        messages.append({
            "role": "user",
            "content": prompt
        })

        response = await self.chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature
        )

        # Extract generated text
        generated_text = response['choices'][0]['message']['content']

        return generated_text

    # Alias for clarity in async code
    async def generate_text_async(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> str:
        """Alias for generate_text (for clarity in async contexts)"""
        return await self.generate_text(prompt, system_message, max_tokens, temperature)

    def chat_completion_sync(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Dict:
        """
        Synchronous version of chat_completion

        Args:
            messages: List of message dicts
            max_tokens: Maximum tokens
            temperature: Sampling temperature

        Returns:
            API response dictionary
        """
        max_tokens = max_tokens or settings.DEEPSEEK_MAX_TOKENS
        temperature = temperature if temperature is not None else settings.DEEPSEEK_TEMPERATURE

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
            "reasoning_effort": "none",
        }

        # Retry configuration
        max_retries = 3
        initial_delay = 2  # seconds

        # Calculate timeout based on expected tokens (rough estimate: 10 tokens/second)
        estimated_time = (max_tokens / 10) + 30  # Add 30s buffer
        timeout_seconds = max(60.0, min(estimated_time, 180.0))  # Between 60-180s

        last_exception = None

        for attempt in range(max_retries):
            try:
                with httpx.Client(timeout=timeout_seconds) as client:
                    response = client.post(
                        f"{self.api_base}/chat/completions",
                        headers=self.headers,
                        json=payload
                    )

                    response.raise_for_status()
                    result = response.json()

                    logger.info(f"DeepSeek API call successful. Tokens used: {result.get('usage', {})}")

                    return result

            except (httpx.RemoteProtocolError, httpx.ReadTimeout, httpx.ConnectTimeout) as e:
                # Transient errors - retry with exponential backoff
                last_exception = e
                delay = initial_delay * (2 ** attempt)  # Exponential backoff

                if attempt < max_retries - 1:
                    logger.warning(f"DeepSeek API connection error (attempt {attempt + 1}/{max_retries}): {str(e)}")
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    logger.error(f"DeepSeek API connection failed after {max_retries} attempts: {str(e)}")

            except httpx.HTTPStatusError as e:
                # HTTP errors (4xx, 5xx) - don't retry, fail immediately
                logger.error(f"DeepSeek API error: {e.response.status_code} - {e.response.text}")
                raise

            except Exception as e:
                # Other errors - fail immediately
                logger.error(f"DeepSeek API call failed: {str(e)}")
                raise

        # If we get here, all retries failed
        raise last_exception

    def generate_text_sync(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> str:
        """
        Synchronous version of generate_text

        Args:
            prompt: User prompt
            system_message: Optional system message
            max_tokens: Maximum tokens
            temperature: Sampling temperature

        Returns:
            Generated text
        """
        messages = []

        if system_message:
            messages.append({
                "role": "system",
                "content": system_message
            })

        messages.append({
            "role": "user",
            "content": prompt
            })

        response = self.chat_completion_sync(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature
        )

        # Extract generated text
        generated_text = response['choices'][0]['message']['content']

        return generated_text

    def count_tokens_estimate(self, text: str) -> int:
        """
        Estimate token count (rough approximation)

        Args:
            text: Text to count

        Returns:
            Estimated token count
        """
        # Rough estimate: 1 token ≈ 4 characters for English
        # For Chinese: 1 token ≈ 1.5 characters
        # Use conservative estimate
        return len(text) // 3
