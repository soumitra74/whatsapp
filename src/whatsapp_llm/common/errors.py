"""Project error hierarchy."""


class WhatsAppLLMError(Exception):
    """Base error for whatsapp_llm."""


class ConfigError(WhatsAppLLMError):
    """Invalid or missing configuration."""


class NotImplementedStageError(WhatsAppLLMError, NotImplementedError):
    """Pipeline stage stub that has not been implemented yet."""
