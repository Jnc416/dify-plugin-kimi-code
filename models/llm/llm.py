from collections.abc import Generator

from dify_plugin import OAICompatLargeLanguageModel
from dify_plugin.entities.model.llm import LLMResult
from dify_plugin.entities.model.message import (
    PromptMessage,
    PromptMessageTool,
    SystemPromptMessage,
    TextPromptMessageContent,
)
from dify_plugin.errors.model import CredentialsValidateFailedError


class KimiCodeLargeLanguageModel(OAICompatLargeLanguageModel):
    """
    Kimi Code LLM (https://api.kimi.com/coding/v1).

    Differences from the stock OpenAI-compatible plugin:
    1. The endpoint is fixed to the Kimi Code coding gateway.
    2. Empty system messages are dropped before invoking. The Kimi Code
       gateway rejects them with a 400 ("the message ... with role 'system'
       must not be empty"), which otherwise breaks Agent apps whose system
       instruction is blank.
    """

    _ENDPOINT = "https://api.kimi.com/coding/v1"

    def _invoke(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        model_parameters: dict,
        tools: list[PromptMessageTool] | None = None,
        stop: list[str] | None = None,
        stream: bool = True,
        user: str | None = None,
    ) -> LLMResult | Generator:
        self._add_custom_parameters(credentials)
        prompt_messages = self._clean_messages(prompt_messages)

        return super()._invoke(
            model,
            credentials,
            prompt_messages,
            model_parameters,
            tools,
            stop,
            stream,
            user=user,
        )

    def _clean_messages(self, messages: list[PromptMessage]) -> list[PromptMessage]:
        """Drop empty system messages and merge adjacent same-role messages."""
        cleaned: list[PromptMessage] = []
        for m in messages:
            # The Kimi Code gateway returns 400 on empty system messages.
            if isinstance(m, SystemPromptMessage) and self._is_empty_content(m.content):
                continue

            if cleaned and cleaned[-1].role == m.role and not isinstance(m, SystemPromptMessage):
                prev = cleaned[-1]
                if isinstance(prev.content, str) and isinstance(m.content, str):
                    prev.content = (prev.content + "\n\n" + m.content).strip()
                elif isinstance(prev.content, list) and isinstance(m.content, list):
                    prev.content = [*prev.content, *m.content]
                elif isinstance(prev.content, str) and isinstance(m.content, list):
                    prev.content = [TextPromptMessageContent(data=prev.content), *m.content]
                elif isinstance(prev.content, list) and isinstance(m.content, str):
                    prev.content = [*prev.content, TextPromptMessageContent(data=m.content)]
                continue

            cleaned.append(m.model_copy())
        return cleaned

    @staticmethod
    def _is_empty_content(content) -> bool:
        if content is None:
            return True
        if isinstance(content, str):
            return not content.strip()
        if isinstance(content, list):
            return all(
                not getattr(c, "data", "").strip()
                for c in content
                if isinstance(c, TextPromptMessageContent)
            )
        return False

    def validate_credentials(self, model: str, credentials: dict) -> None:
        # Always validate against the fixed Kimi Code endpoint.
        trial = dict(credentials)
        self._add_custom_parameters(trial)
        try:
            super().validate_credentials(model, trial)
        except CredentialsValidateFailedError:
            raise

    def _add_custom_parameters(self, credentials: dict) -> None:
        credentials["mode"] = "chat"
        if not credentials.get("endpoint_url"):
            credentials["endpoint_url"] = self._ENDPOINT
