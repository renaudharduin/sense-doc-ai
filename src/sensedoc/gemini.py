"""Minimal Gemini generateContent client with a global minimum interval between requests."""

import http.client
import json
import logging
import time
import urllib.error
import urllib.request


LOGGER = logging.getLogger("sensedoc")
# Temporary refusals and server errors; any other HTTP code (bad key, unknown model) fails at once.
TEMPORARY = {429, 500, 502, 503, 504}
# Seconds before each new attempt; the minimum interval between requests still applies.
RETRY_DELAYS = (5, 30)


class TemporaryError(RuntimeError):
    """A failure worth another attempt."""


class Gemini:
    def __init__(self, base_url: str, model: str, key: str, interval: float):
        self.url = f"{base_url.rstrip('/')}/models/{model}:generateContent"
        self.key = key
        self.interval = interval
        self.calls = 0
        self.quota_refusals = 0
        self.last_start = None

    def generate(self, prompt: str) -> str:
        """Return the JSON text produced by the model, trying again after a temporary error."""
        for delay in RETRY_DELAYS:
            try:
                return self.request(prompt)
            except TemporaryError as error:
                LOGGER.warning("%s | nouvelle tentative dans %d s", error, delay)
                time.sleep(delay)
        return self.request(prompt)

    def request(self, prompt: str) -> str:
        """Send one request. The key travels in a header, never in the URL."""
        if self.last_start is not None:
            time.sleep(max(0.0, self.last_start + self.interval - time.monotonic()))
        self.calls += 1
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        request = urllib.request.Request(
            self.url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": self.key},
        )
        self.last_start = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 429:
                self.quota_refusals += 1
                raise TemporaryError("Gemini : refus de quota (HTTP 429)") from None
            kind = TemporaryError if error.code in TEMPORARY else RuntimeError
            raise kind(f"Gemini : HTTP {error.code}") from None
        except (OSError, http.client.HTTPException) as error:  # network cut, timeout, truncated answer
            raise TemporaryError(f"Gemini : {error or type(error).__name__}") from None
        try:
            return payload["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError):
            return ""  # blocked or empty answer: Valider treats it as invalid and asks for a correction
