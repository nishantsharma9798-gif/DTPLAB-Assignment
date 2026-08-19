import json
import logging
import time

from django.conf import settings
from openai import APIConnectionError, APIError, APITimeoutError, OpenAI, RateLimitError

from documents.exceptions import InvalidLLMResponseError, LLMServiceError
from documents.services.prompts import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger("documents")

REQUIRED_FIELDS = ("title", "summary", "keywords", "language")
RETRYABLE_ERRORS = (APIConnectionError, APITimeoutError, RateLimitError)
MAX_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 2


def _get_client():
    if not settings.OPENAI_API_KEY:
        raise LLMServiceError(
            "OPENAI_API_KEY is not configured. Add it to your .env file."
        )
    return OpenAI(api_key=settings.OPENAI_API_KEY, timeout=settings.OPENAI_TIMEOUT_SECONDS)


def get_structured_summary(extracted_text: str) -> dict:
    client = _get_client()
    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                response_format={"type": "json_object"},
                temperature=0.2,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_user_prompt(extracted_text)},
                ],
            )
            raw_content = response.choices[0].message.content
            return _parse_and_validate(raw_content)

        except RETRYABLE_ERRORS as exc:
            last_error = exc
            logger.warning(
                "LLM call failed (attempt %s/%s): %s", attempt, MAX_ATTEMPTS, exc
            )
            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY_SECONDS)
                continue

        except APIError as exc:
            raise LLMServiceError(f"OpenAI API error: {exc}") from exc

    raise LLMServiceError(
        f"OpenAI API was unreachable after {MAX_ATTEMPTS} attempts: {last_error}"
    )


def _parse_and_validate(raw_content: str) -> dict:
    if not raw_content:
        raise InvalidLLMResponseError("The LLM returned an empty response.")

    try:
        data = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        raise InvalidLLMResponseError(
            f"The LLM did not return valid JSON: {exc}"
        ) from exc

    missing = [field for field in REQUIRED_FIELDS if field not in data]
    if missing:
        raise InvalidLLMResponseError(
            f"The LLM's JSON response is missing required field(s): {', '.join(missing)}"
        )

    if not isinstance(data.get("keywords"), list):
        raise InvalidLLMResponseError("The 'keywords' field must be a list.")

    return data
