"""Registry building configured chat and embedding model clients."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import AppConfig, load_config
from app.models.base import BaseChatModel, BaseEmbeddingModel
from app.models.ollama import OllamaChatModel, OllamaEmbeddingModel
from app.models.openai_compat import OpenAICompatChatModel


@dataclass
class ModelRegistry:
    """Container for configured model tiers."""

    config: AppConfig
    chat_models: dict[str, BaseChatModel]
    embeddings: BaseEmbeddingModel

    def get_chat(self, key: str) -> BaseChatModel:
        """Return a configured chat model by tier key (small, medium, verifier, strong)."""
        if key not in self.chat_models:
            raise KeyError(f"Model tier '{key}' is not configured or enabled.")
        return self.chat_models[key]

    def has_chat(self, key: str) -> bool:
        """Return True if a chat model tier is available."""
        return key in self.chat_models


def build_registry(config: AppConfig | None = None) -> ModelRegistry:
    """Instantiate all enabled models from AppConfig."""
    cfg = config or load_config()
    chat_models: dict[str, BaseChatModel] = {}

    for key in ("small", "medium", "verifier", "strong"):
        mcfg = cfg.models.get(key)
        if mcfg is None or not mcfg.enabled or not mcfg.name:
            continue
        if mcfg.provider == "ollama":
            chat_models[key] = OllamaChatModel(key, mcfg, cfg)
        elif mcfg.provider == "openai_compat" and cfg.strong_api_key and mcfg.base_url:
            chat_models[key] = OpenAICompatChatModel(key, mcfg, cfg)

    embed_cfg = cfg.models.get("embeddings")
    if embed_cfg is None or not embed_cfg.name:
        raise ValueError("Missing 'embeddings' model configuration.")
    embeddings = OllamaEmbeddingModel("embeddings", embed_cfg, cfg)

    return ModelRegistry(config=cfg, chat_models=chat_models, embeddings=embeddings)
