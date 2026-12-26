import json
from typing import Any

import httpx
from app.core.config import Settings, get_settings
from app.core.logging import logger


class SarvamAPIError(Exception):
    """Raised when Sarvam API returns an error or invalid response."""


class SarvamService:
    """Client wrapper for Sarvam AI Speech-to-Text and Chat Completions APIs."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _ensure_api_key(self) -> str:
        if not self.settings.sarvam_api_key:
            raise SarvamAPIError("SARVAM_API_KEY is not configured.")
        return self.settings.sarvam_api_key

    def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str,
        content_type: str = "audio/wav",
        language_code: str = "unknown",
    ) -> dict[str, Any]:
        """Transcribe audio bytes using Sarvam Saaras STT."""
        if self.settings.use_mock_ai:
            logger.info("Using mock Sarvam STT response for '%s'", filename)
            return {
                "transcript": "Tomorrow I need to prepare for my AI interview and finish project documentation.",
                "language_code": "en-IN",
            }

        api_key = self._ensure_api_key()
        url = f"{self.settings.sarvam_base_url.rstrip('/')}/speech-to-text"
        headers = {"api-subscription-key": api_key}
        files = {"file": (filename, audio_bytes, content_type)}
        data = {
            "model": self.settings.sarvam_stt_model,
            "language_code": language_code,
        }

        try:
            with httpx.Client(timeout=self.settings.sarvam_timeout_seconds) as client:
                response = client.post(url, headers=headers, files=files, data=data)
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException as exc:
            logger.error("Sarvam STT request timed out")
            raise SarvamAPIError("Sarvam STT request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            logger.error("Sarvam STT HTTP error: status=%s", exc.response.status_code)
            raise SarvamAPIError(
                f"Sarvam STT failed with status {exc.response.status_code}."
            ) from exc
        except httpx.HTTPError as exc:
            logger.error("Sarvam STT network error: %s", type(exc).__name__)
            raise SarvamAPIError("Sarvam STT network error.") from exc

        transcript = payload.get("transcript", "").strip()
        if not transcript:
            raise SarvamAPIError("Sarvam STT returned an empty transcript.")

        return {
            "transcript": transcript,
            "language_code": payload.get("language_code"),
        }

    def chat_completion(
        self,
        system_prompt: str,
        user_message: str,
    ) -> str:
        """Call Sarvam 105B chat completions and return the assistant text."""
        if self.settings.use_mock_ai:
            logger.info("Using mock Sarvam LLM response")
            return self._mock_llm_response(user_message)

        api_key = self._ensure_api_key()
        url = f"{self.settings.sarvam_base_url.rstrip('/')}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.settings.sarvam_llm_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": 0.1,
            "max_tokens": 1024,
        }

        try:
            with httpx.Client(timeout=self.settings.sarvam_timeout_seconds) as client:
                response = client.post(url, headers=headers, json=body)
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException as exc:
            logger.error("Sarvam LLM request timed out")
            raise SarvamAPIError("Sarvam LLM request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            logger.error("Sarvam LLM HTTP error: status=%s", exc.response.status_code)
            raise SarvamAPIError(
                f"Sarvam LLM failed with status {exc.response.status_code}."
            ) from exc
        except httpx.HTTPError as exc:
            logger.error("Sarvam LLM network error: %s", type(exc).__name__)
            raise SarvamAPIError("Sarvam LLM network error.") from exc

        try:
            return payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise SarvamAPIError("Unexpected response structure from Sarvam LLM.") from exc

    @staticmethod
    def _mock_llm_response(user_message: str) -> str:
        """Deterministic mock LLM JSON response for local development and tests."""
        lower = user_message.lower()

        if any(w in lower for w in ["show", "list", "pending", "what are my tasks"]):
            status_filter = "PENDING" if "pending" in lower else None
            return json.dumps(
                {
                    "intent": "LIST_TASKS",
                    "tasks_to_create": [],
                    "task_update": None,
                    "status_filter": status_filter,
                    "assistant_message": "Here are your tasks.",
                }
            )

        if any(w in lower for w in ["completed", "finished", "done with", "mark"]):
            # Extract a simple query phrase
            query = user_message
            for prefix in [
                "i have completed ",
                "i completed ",
                "i finished ",
                "mark ",
            ]:
                if prefix in lower:
                    idx = lower.index(prefix) + len(prefix)
                    query = user_message[idx:].strip().rstrip(".")
                    break
            for suffix in [" task", " as completed", " as done"]:
                if query.lower().endswith(suffix):
                    query = query[: -len(suffix)].strip()
            for article in ["the ", "a ", "an ", "my "]:
                if query.lower().startswith(article):
                    query = query[len(article) :].strip()
            return json.dumps(
                {
                    "intent": "UPDATE_TASK",
                    "tasks_to_create": [],
                    "task_update": {
                        "task_query": query,
                        "new_status": "COMPLETED",
                    },
                    "status_filter": None,
                    "assistant_message": f"Updating task matching '{query}'.",
                }
            )

        if any(
            w in lower
            for w in ["need to", "create", "add", "remind", "tomorrow", "finish", "prepare"]
        ):
            tasks = []
            if "interview" in lower and "documentation" in lower:
                tasks = [
                    {
                        "title": "Prepare for AI interview",
                        "description": "Prepare for tomorrow's AI interview",
                        "priority": "HIGH",
                        "due_date": None,
                    },
                    {
                        "title": "Finish project documentation",
                        "description": "Complete the project documentation",
                        "priority": "MEDIUM",
                        "due_date": None,
                    },
                ]
            else:
                tasks = [
                    {
                        "title": user_message.strip().rstrip(".")[:100],
                        "description": user_message.strip(),
                        "priority": "MEDIUM",
                        "due_date": None,
                    }
                ]
            return json.dumps(
                {
                    "intent": "CREATE_TASK",
                    "tasks_to_create": tasks,
                    "task_update": None,
                    "status_filter": None,
                    "assistant_message": f"Created {len(tasks)} task(s).",
                }
            )

        return json.dumps(
            {
                "intent": "UNKNOWN",
                "tasks_to_create": [],
                "task_update": None,
                "status_filter": None,
                "assistant_message": "I can help you create, update, or list tasks. Could you rephrase that?",
            }
        )
