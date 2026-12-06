"""Google Gemini AI provider implementation."""

import asyncio
import json
from typing import Any, Dict

import google.generativeai as genai

from app.core.config import settings
from app.core.logging import get_logger
from app.integrations.ai.base import (
    AIGenerationResult,
    AIProviderBase,
    AIProviderError,
    AIQuotaError,
    AITimeoutError,
    AIValidationError,
)

logger = get_logger(__name__)


class GeminiProvider(AIProviderBase):
    """Google Gemini AI provider implementation."""

    def __init__(self, api_key: str | None = None, model_name: str = "gemini-1.5-flash"):
        """
        Initialize Gemini provider.

        Args:
            api_key: Gemini API key (defaults to settings.GEMINI_API_KEY)
            model_name: Model to use
        """
        self.api_key = api_key or settings.GEMINI_API_KEY
        if not self.api_key:
            raise AIProviderError("GEMINI_API_KEY not configured")

        self.model_name = model_name
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(model_name)

        logger.info(f"Gemini provider initialized with model: {model_name}")

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: Dict[str, Any],
        temperature: float = 0.7,
        timeout: int = 30,
    ) -> AIGenerationResult:
        """
        Generate structured output from Gemini.

        Args:
            system_prompt: System instructions
            user_prompt: User content/context
            response_schema: JSON schema for expected response
            temperature: Generation temperature (0.0-1.0)
            timeout: Request timeout in seconds

        Returns:
            AIGenerationResult with structured content

        Raises:
            AIProviderError: If generation fails
        """
        # Combine system and user prompts
        full_prompt = f"{system_prompt}\n\n{user_prompt}\n\nRespond ONLY with valid JSON matching the schema."

        generation_config = genai.types.GenerationConfig(
            temperature=temperature,
            response_mime_type="application/json",
        )

        try:
            # Run generation with timeout
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.model.generate_content,
                    full_prompt,
                    generation_config=generation_config,
                ),
                timeout=timeout,
            )

            # Extract text
            if not response.text:
                raise AIProviderError("Empty response from Gemini")

            # Parse JSON
            try:
                content = json.loads(response.text)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse Gemini JSON response: {e}")
                logger.debug(f"Raw response: {response.text[:500]}")
                raise AIValidationError(f"Invalid JSON from Gemini: {e}")

            # Get token usage if available
            tokens_used = None
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                tokens_used = (
                    response.usage_metadata.prompt_token_count
                    + response.usage_metadata.candidates_token_count
                )

            # Get finish reason if available
            finish_reason = None
            if response.candidates and len(response.candidates) > 0:
                finish_reason = str(response.candidates[0].finish_reason)

            logger.info(
                f"Gemini generation successful (tokens: {tokens_used}, finish: {finish_reason})"
            )

            return AIGenerationResult(
                content=content,
                model=self.model_name,
                provider="gemini",
                tokens_used=tokens_used,
                finish_reason=finish_reason,
            )

        except asyncio.TimeoutError:
            logger.error(f"Gemini generation timed out after {timeout}s")
            raise AITimeoutError(f"Generation timed out after {timeout} seconds")

        except AIProviderError:
            # Re-raise our custom exceptions
            raise

        except Exception as e:
            # Check for quota/rate limit errors
            error_msg = str(e).lower()
            if "quota" in error_msg or "rate limit" in error_msg:
                logger.error(f"Gemini quota/rate limit error: {e}")
                raise AIQuotaError(f"API quota exceeded: {e}")

            logger.error(f"Gemini generation failed: {e}", exc_info=True)
            raise AIProviderError(f"Generation failed: {e}")
