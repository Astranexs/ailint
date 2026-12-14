"""Model metadata: deprecated models, pricing tiers, and provider info."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CostTier(Enum):
    """Model cost tiers from cheapest to most expensive."""

    FREE = "free"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


@dataclass(frozen=True)
class ModelInfo:
    """Metadata about a specific LLM model."""

    name: str
    provider: str
    cost_tier: CostTier
    deprecated: bool = False
    replacement: str | None = None
    max_context: int | None = None


# Deprecated models that should trigger DEP001
DEPRECATED_MODELS: dict[str, ModelInfo] = {
    # OpenAI deprecated snapshots
    "gpt-4-0314": ModelInfo("gpt-4-0314", "openai", CostTier.VERY_HIGH, True, "gpt-4o"),
    "gpt-4-0613": ModelInfo("gpt-4-0613", "openai", CostTier.VERY_HIGH, True, "gpt-4o"),
    "gpt-4-32k-0314": ModelInfo(
        "gpt-4-32k-0314", "openai", CostTier.VERY_HIGH, True, "gpt-4o"
    ),
    "gpt-4-32k-0613": ModelInfo(
        "gpt-4-32k-0613", "openai", CostTier.VERY_HIGH, True, "gpt-4o"
    ),
    "gpt-3.5-turbo-0301": ModelInfo(
        "gpt-3.5-turbo-0301", "openai", CostTier.LOW, True, "gpt-4o-mini"
    ),
    "gpt-3.5-turbo-0613": ModelInfo(
        "gpt-3.5-turbo-0613", "openai", CostTier.LOW, True, "gpt-4o-mini"
    ),
    "gpt-3.5-turbo-1106": ModelInfo(
        "gpt-3.5-turbo-1106", "openai", CostTier.LOW, True, "gpt-4o-mini"
    ),
    "gpt-3.5-turbo-16k": ModelInfo(
        "gpt-3.5-turbo-16k", "openai", CostTier.LOW, True, "gpt-4o-mini"
    ),
    "gpt-3.5-turbo-16k-0613": ModelInfo(
        "gpt-3.5-turbo-16k-0613", "openai", CostTier.LOW, True, "gpt-4o-mini"
    ),
    "text-davinci-003": ModelInfo(
        "text-davinci-003", "openai", CostTier.MEDIUM, True, "gpt-4o-mini"
    ),
    "text-davinci-002": ModelInfo(
        "text-davinci-002", "openai", CostTier.MEDIUM, True, "gpt-4o-mini"
    ),
    "code-davinci-002": ModelInfo(
        "code-davinci-002", "openai", CostTier.MEDIUM, True, "gpt-4o-mini"
    ),
    # Anthropic deprecated models
    "claude-instant-1": ModelInfo(
        "claude-instant-1", "anthropic", CostTier.LOW, True, "claude-sonnet-4-20250514"
    ),
    "claude-instant-1.2": ModelInfo(
        "claude-instant-1.2", "anthropic", CostTier.LOW, True, "claude-sonnet-4-20250514"
    ),
    "claude-2": ModelInfo(
        "claude-2", "anthropic", CostTier.HIGH, True, "claude-sonnet-4-20250514"
    ),
    "claude-2.0": ModelInfo(
        "claude-2.0", "anthropic", CostTier.HIGH, True, "claude-sonnet-4-20250514"
    ),
    "claude-2.1": ModelInfo(
        "claude-2.1", "anthropic", CostTier.HIGH, True, "claude-sonnet-4-20250514"
    ),
}


# Active model cost tiers for COST001
MODEL_COST_TIERS: dict[str, CostTier] = {
    # OpenAI
    "gpt-4o": CostTier.HIGH,
    "gpt-4o-2024-05-13": CostTier.HIGH,
    "gpt-4o-2024-08-06": CostTier.HIGH,
    "gpt-4-turbo": CostTier.VERY_HIGH,
    "gpt-4-turbo-preview": CostTier.VERY_HIGH,
    "gpt-4": CostTier.VERY_HIGH,
    "gpt-4o-mini": CostTier.LOW,
    "gpt-4o-mini-2024-07-18": CostTier.LOW,
    "gpt-3.5-turbo": CostTier.LOW,
    "o1-preview": CostTier.VERY_HIGH,
    "o1-mini": CostTier.MEDIUM,
    "o1": CostTier.VERY_HIGH,
    "o3-mini": CostTier.MEDIUM,
    # Anthropic
    "claude-opus-4-20250514": CostTier.VERY_HIGH,
    "claude-sonnet-4-20250514": CostTier.MEDIUM,
    "claude-3-5-sonnet-20241022": CostTier.MEDIUM,
    "claude-3-5-haiku-20241022": CostTier.LOW,
    "claude-3-opus-20240229": CostTier.VERY_HIGH,
    "claude-3-sonnet-20240229": CostTier.MEDIUM,
    "claude-3-haiku-20240307": CostTier.LOW,
    # Google
    "gemini-1.5-pro": CostTier.HIGH,
    "gemini-1.5-flash": CostTier.LOW,
    "gemini-1.0-pro": CostTier.MEDIUM,
    "gemini-2.0-flash": CostTier.LOW,
}


# Deprecated API parameters for DEP003
DEPRECATED_PARAMS: dict[str, dict[str, str]] = {
    "openai": {
        "engine": "Use 'model' parameter instead",
        "max_tokens_to_sample": "Use 'max_tokens' parameter instead",
        "best_of": "Parameter removed in newer API versions",
    },
    "anthropic": {
        "max_tokens_to_sample": "Use 'max_tokens' parameter instead",
    },
}


# API call patterns that identify provider calls
PROVIDER_CALL_PATTERNS: dict[str, list[str]] = {
    "openai": [
        "chat.completions.create",
        "completions.create",
        "embeddings.create",
        "images.generate",
        "audio.transcriptions.create",
        "Completion.create",
        "ChatCompletion.create",
    ],
    "anthropic": [
        "messages.create",
        "completions.create",
    ],
    "google": [
        "generate_content",
        "generate_content_async",
    ],
}


# Old-style API patterns (pre-v1 openai) for DEP002
DEPRECATED_API_PATTERNS: list[tuple[str, str]] = [
    ("openai.Completion.create", "Use client.completions.create() with the new API"),
    ("openai.ChatCompletion.create", "Use client.chat.completions.create() with the new API"),
    ("openai.Edit.create", "The Edits API has been removed; use chat completions"),
    ("openai.Embedding.create", "Use client.embeddings.create() with the new API"),
    ("openai.Image.create", "Use client.images.generate() with the new API"),
]


def get_model_info(model_name: str) -> ModelInfo | None:
    """Look up a model by name, checking deprecated models first."""
    if model_name in DEPRECATED_MODELS:
        return DEPRECATED_MODELS[model_name]
    tier = MODEL_COST_TIERS.get(model_name)
    if tier:
        provider = "openai"
        if "claude" in model_name:
            provider = "anthropic"
        elif "gemini" in model_name:
            provider = "google"
        return ModelInfo(model_name, provider, tier)
    return None


def is_expensive_model(model_name: str) -> bool:
    """Check if a model is in the HIGH or VERY_HIGH cost tier."""
    info = get_model_info(model_name)
    return info is not None and info.cost_tier in (CostTier.HIGH, CostTier.VERY_HIGH)


def is_deprecated_model(model_name: str) -> bool:
    """Check if a model is deprecated."""
    return model_name in DEPRECATED_MODELS
