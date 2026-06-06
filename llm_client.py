# llm_client.py - LLM client with model routing

import os
from openai import OpenAI


class LLMClient:
    """LLM client that routes to different models based on task."""

    def __init__(self):
        self.classification_model = "deepseek-chat"  # DeepSeek model
        self.reasoning_model = "deepseek-chat"  # DeepSeek model
        self.long_context_model = "deepseek-chat"  # DeepSeek model

        # Initialize OpenAI client with DeepSeek configuration
        self.client = OpenAI(
            api_key=os.environ.get("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com",
        )

    def classify(self, prompt: str) -> str:
        """Fast classification call."""
        return self._call_openai(
            prompt, model=self.classification_model, temperature=0.0, max_tokens=300
        )

    def reason(self, prompt: str) -> str:
        """Full reasoning call."""
        return self._call_openai(
            prompt, model=self.reasoning_model, temperature=0.3, max_tokens=2000
        )

    def complete(self, prompt: str, model: str = None, **kwargs) -> str:
        """Generic completion with optional model override."""
        model = model or self.reasoning_model
        return self._call_openai(prompt, model=model, **kwargs)

    def _call_openai(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        **kwargs,
    ) -> str:
        """Make API call to OpenAI-compatible endpoint (DeepSeek)."""
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            print(f"Error calling LLM API: {e}")
            raise
