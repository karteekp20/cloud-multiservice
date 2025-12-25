"""
Multi-Model LLM Provider
Supports Claude (Anthropic), GPT-4 (OpenAI), and Gemini (Google)
Automatically selects available model based on API keys in environment
"""

import os
import json
from typing import Optional, Dict, Any, List
from enum import Enum
from dataclasses import dataclass


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    CLAUDE = "claude"
    OPENAI = "openai"
    GEMINI = "gemini"


class ModelTier(str, Enum):
    """Model performance tiers"""
    FLAGSHIP = "flagship"  # Claude Opus, GPT-4, Gemini Ultra
    BALANCED = "balanced"  # Claude Sonnet, GPT-4 Turbo, Gemini Pro
    FAST = "fast"  # Claude Haiku, GPT-3.5, Gemini Flash


@dataclass
class LLMConfig:
    """LLM Configuration"""
    provider: LLMProvider
    model_name: str
    api_key: str
    max_tokens: int = 4096
    temperature: float = 0.0
    timeout: int = 60


class LLMProviderFactory:
    """Factory to create LLM providers based on available API keys"""

    # Model mappings
    MODELS = {
        LLMProvider.CLAUDE: {
            ModelTier.FLAGSHIP: "claude-opus-4-20250514",
            ModelTier.BALANCED: "claude-3-5-sonnet-20241022",
            ModelTier.FAST: "claude-3-5-haiku-20241022"
        },
        LLMProvider.OPENAI: {
            ModelTier.FLAGSHIP: "gpt-4-turbo-preview",
            ModelTier.BALANCED: "gpt-4-turbo",
            ModelTier.FAST: "gpt-3.5-turbo"
        },
        LLMProvider.GEMINI: {
            ModelTier.FLAGSHIP: "gemini-1.5-pro",
            ModelTier.BALANCED: "gemini-1.5-pro",
            ModelTier.FAST: "gemini-1.5-flash"
        }
    }

    @staticmethod
    def get_available_provider() -> Optional[LLMProvider]:
        """Detect which LLM provider is available based on API keys"""
        if os.getenv("ANTHROPIC_API_KEY"):
            return LLMProvider.CLAUDE
        elif os.getenv("OPENAI_API_KEY"):
            return LLMProvider.OPENAI
        elif os.getenv("GOOGLE_API_KEY"):
            return LLMProvider.GEMINI
        return None

    @staticmethod
    def create_config(
        provider: Optional[LLMProvider] = None,
        tier: ModelTier = ModelTier.BALANCED
    ) -> Optional[LLMConfig]:
        """Create LLM config for available provider"""

        # Auto-detect provider if not specified
        if provider is None:
            provider = LLMProviderFactory.get_available_provider()

        if provider is None:
            return None

        # Get API key
        api_key_map = {
            LLMProvider.CLAUDE: "ANTHROPIC_API_KEY",
            LLMProvider.OPENAI: "OPENAI_API_KEY",
            LLMProvider.GEMINI: "GOOGLE_API_KEY"
        }

        api_key = os.getenv(api_key_map[provider])
        if not api_key:
            return None

        # Get model name
        model_name = LLMProviderFactory.MODELS[provider][tier]

        return LLMConfig(
            provider=provider,
            model_name=model_name,
            api_key=api_key
        )


class UniversalLLMClient:
    """Universal LLM client that works with multiple providers"""

    def __init__(self, config: Optional[LLMConfig] = None):
        """Initialize with auto-detected or provided config"""
        if config is None:
            config = LLMProviderFactory.create_config()

        if config is None:
            raise ValueError(
                "No LLM API key found. Set one of: ANTHROPIC_API_KEY, OPENAI_API_KEY, GOOGLE_API_KEY"
            )

        self.config = config
        self.provider = config.provider
        self._client = None
        self._initialize_client()

    def _initialize_client(self):
        """Initialize the appropriate client"""
        if self.provider == LLMProvider.CLAUDE:
            from anthropic import Anthropic
            self._client = Anthropic(api_key=self.config.api_key)

        elif self.provider == LLMProvider.OPENAI:
            from openai import OpenAI
            self._client = OpenAI(api_key=self.config.api_key)

        elif self.provider == LLMProvider.GEMINI:
            import google.generativeai as genai
            genai.configure(api_key=self.config.api_key)
            self._client = genai.GenerativeModel(self.config.model_name)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """Generate response from LLM"""

        temp = temperature if temperature is not None else self.config.temperature
        max_tok = max_tokens if max_tokens is not None else self.config.max_tokens

        try:
            if self.provider == LLMProvider.CLAUDE:
                return await self._generate_claude(prompt, system_prompt, temp, max_tok)
            elif self.provider == LLMProvider.OPENAI:
                return await self._generate_openai(prompt, system_prompt, temp, max_tok)
            elif self.provider == LLMProvider.GEMINI:
                return await self._generate_gemini(prompt, system_prompt, temp, max_tok)
        except Exception as e:
            raise Exception(f"LLM generation failed ({self.provider}): {str(e)}")

    async def _generate_claude(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Generate with Claude"""
        messages = [{"role": "user", "content": prompt}]

        kwargs = {
            "model": self.config.model_name,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages
        }

        if system_prompt:
            kwargs["system"] = system_prompt

        response = self._client.messages.create(**kwargs)
        return response.content[0].text

    async def _generate_openai(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Generate with OpenAI"""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        response = self._client.chat.completions.create(
            model=self.config.model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )

        return response.choices[0].message.content

    async def _generate_gemini(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Generate with Gemini"""
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"

        response = self._client.generate_content(
            full_prompt,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens
            }
        )

        return response.text

    async def generate_structured(
        self,
        prompt: str,
        response_schema: Dict[str, Any],
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate structured JSON response"""

        schema_prompt = f"""
{system_prompt or ''}

Return your response as valid JSON matching this schema:
{json.dumps(response_schema, indent=2)}

IMPORTANT: Return ONLY the JSON object, no markdown formatting or explanation.
"""

        response_text = await self.generate(schema_prompt + "\n\n" + prompt)

        # Clean response (remove markdown code blocks if present)
        response_text = response_text.strip()
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]

        try:
            return json.loads(response_text.strip())
        except json.JSONDecodeError as e:
            raise ValueError(f"LLM did not return valid JSON: {e}\n\nResponse: {response_text}")


# Convenience function
def get_llm_client(tier: ModelTier = ModelTier.BALANCED) -> UniversalLLMClient:
    """Get LLM client with auto-detected provider"""
    config = LLMProviderFactory.create_config(tier=tier)
    return UniversalLLMClient(config)
