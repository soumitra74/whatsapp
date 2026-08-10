"""LoRA/QLoRA training stub."""

from __future__ import annotations

from typing import Any

from whatsapp_llm.common.errors import NotImplementedStageError


def train(config: dict[str, Any]) -> None:
    """Run style fine-tuning from project config.

    Not implemented in the blank scaffold. Base model remains a config placeholder.
    """
    raise NotImplementedStageError(
        "train.train is not implemented yet "
        f"(base_model_id={config.get('model', {}).get('base_model_id')!r})"
    )
