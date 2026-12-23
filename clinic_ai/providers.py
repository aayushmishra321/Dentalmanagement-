import json
import requests
import time
from django.conf import settings


class AIUnavailable(Exception):
    pass


def request_json(method, url, *, headers=None, payload=None):
    for attempt in range(2):
        try:
            response = requests.request(method, url, headers=headers, json=payload, timeout=(4, 20))
            if response.status_code == 429 or response.status_code >= 500:
                if attempt == 0:
                    time.sleep(1)
                    continue
            response.raise_for_status()
            return response.json()
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 0:
                continue
        except (requests.RequestException, ValueError):
            break
    raise AIUnavailable("The AI provider is unavailable") from None


def gemini(method, model, payload):
    if not settings.GEMINI_API_KEY:
        raise AIUnavailable("Gemini is not configured")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:{method}"
    return request_json("POST", url, headers={"x-goog-api-key": settings.GEMINI_API_KEY}, payload=payload)


def embedding(text, document=False):
    data = gemini("embedContent", settings.GEMINI_EMBEDDING_MODEL, {
        "content": {"parts": [{"text": text}]},
        "taskType": "RETRIEVAL_DOCUMENT" if document else "RETRIEVAL_QUERY",
        "outputDimensionality": settings.GEMINI_EMBEDDING_DIMENSION,
    })
    try:
        vector = data["embedding"]["values"]
        if len(vector) != settings.GEMINI_EMBEDDING_DIMENSION:
            raise ValueError
        return vector
    except (KeyError, ValueError, TypeError):
        raise AIUnavailable("Unexpected embedding response") from None


def generate(prompt, system, *, tools=None, json_output=False):
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 800},
    }
    if tools:
        payload["tools"] = [{"functionDeclarations": tools}]
        payload["toolConfig"] = {"functionCallingConfig": {"mode": "ANY"}}
    if json_output:
        payload["generationConfig"]["responseMimeType"] = "application/json"
    data = gemini("generateContent", settings.GEMINI_MODEL, payload)
    try:
        parts = data["candidates"][0]["content"]["parts"]
        if tools:
            return next(part["functionCall"] for part in parts if "functionCall" in part)
        text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
        return json.loads(text) if json_output else text
    except (KeyError, IndexError, StopIteration, ValueError, TypeError):
        raise AIUnavailable("The model returned an unusable response") from None


def qdrant(method, path, payload=None):
    if not settings.QDRANT_URL:
        raise AIUnavailable("Vector search is not configured")
    headers = {"api-key": settings.QDRANT_API_KEY} if settings.QDRANT_API_KEY else {}
    url = f"{settings.QDRANT_URL.rstrip('/')}/collections/{settings.QDRANT_COLLECTION}{path}"
    return request_json(method, url, headers=headers, payload=payload)
