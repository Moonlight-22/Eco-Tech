"""Gemini free-tier (Google AI Studio) recipes and waste recommendations."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

import requests

from carbon import build_recommendations, status_for_expiry
from config import Config

GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent"
)

# Short in-memory cache to protect free-tier quota
_CACHE: dict[str, Any] = {}
_CACHE_TTL_SEC = 300


def _api_key() -> str:
    # Prefer live env / .env over frozen Config import value
    return (os.getenv("GEMINI_API_KEY") or getattr(Config, "GEMINI_API_KEY", "") or "").strip()


def gemini_configured() -> bool:
    return bool(_api_key())


def _inventory_summary(items: list[dict], limit: int = 24) -> str:
    lines = []
    for item in items[:limit]:
        name = item.get("food_name") or "Unknown"
        alert = item.get("expiry_alert") or status_for_expiry(item.get("expiry_date"))
        qty = item.get("quantity")
        unit = item.get("unit") or ""
        lines.append(f"- {name} ({qty} {unit}), status={alert}")
    return "\n".join(lines) if lines else "- (empty inventory)"


def _extract_json(text: str) -> dict[str, Any] | None:
    text = (text or "").strip()
    if not text:
        return None
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                return None
    return None


def _model_name() -> str:
    return (
        os.getenv("GEMINI_MODEL")
        or getattr(Config, "GEMINI_MODEL", "")
        or "gemini-flash-lite-latest"
    ).strip()


def _model_candidates() -> list[str]:
    primary = _model_name()
    fallbacks = [
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
        "gemini-flash-latest",
        "gemini-flash-lite-latest",
        "gemini-2.5-flash",
    ]
    ordered = []
    for name in [primary, *fallbacks]:
        if name and name not in ordered:
            ordered.append(name)
    return ordered


def _friendly_gemini_error(exc: Exception) -> str:
    text = str(exc)
    lowered = text.lower()
    if "remotely disconnected" in lowered or "connection aborted" in lowered or "remotedisconnected" in lowered:
        return (
            "Could not reach Google Gemini (connection closed). "
            "Check internet/VPN, then try again in a minute."
        )
    if "timed out" in lowered or "timeout" in lowered:
        return "Gemini timed out. Try again in a moment."
    if "quota" in lowered or "429" in lowered:
        return (
            "Gemini free-tier quota exceeded. Wait a bit, or create a new key at "
            "https://aistudio.google.com/apikey"
        )
    if "api key" in lowered or "403" in lowered or "401" in lowered:
        return "Gemini API key rejected. Update GEMINI_API_KEY in ecotech_backend/.env and restart the backend."
    # Avoid dumping raw urllib/requests tuples into the UI
    if text.startswith("(") and "Connection" in text:
        return "Could not reach Google Gemini. Check your internet connection and try again."
    return text


def _call_gemini(prompt: str) -> dict[str, Any]:
    api_key = _api_key()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 1024,
            "responseMimeType": "application/json",
        },
    }

    last_error: Exception | None = None
    session = requests.Session()
    for model in _model_candidates():
        url = GEMINI_ENDPOINT.format(model=model)
        for attempt in range(3):
            try:
                response = session.post(
                    url,
                    params={"key": api_key},
                    json=payload,
                    timeout=60,
                )
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
                last_error = RuntimeError(_friendly_gemini_error(exc))
                time.sleep(0.8 * (attempt + 1))
                continue

            if response.status_code == 429:
                last_error = RuntimeError(
                    "Gemini free-tier quota exceeded. Wait a bit, or create a new key at "
                    "https://aistudio.google.com/apikey"
                )
                # Quota is account-wide; trying other models rarely helps, but keep going briefly.
                time.sleep(1.2)
                break
            if response.status_code == 404:
                last_error = RuntimeError(f"Gemini model not available: {model}")
                break
            if response.status_code >= 400:
                detail = response.text[:240]
                last_error = RuntimeError(
                    _friendly_gemini_error(
                        RuntimeError(f"Gemini API error ({response.status_code}): {detail}")
                    )
                )
                break

            data = response.json()
            candidates = data.get("candidates") or []
            if not candidates:
                last_error = RuntimeError(f"Gemini returned no candidates ({model})")
                break
            parts = (((candidates[0] or {}).get("content") or {}).get("parts") or [])
            text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
            parsed = _extract_json(text)
            if not parsed:
                last_error = RuntimeError(f"Gemini response was not valid JSON ({model})")
                break
            return parsed
        # try next model

    if last_error:
        raise last_error
    raise RuntimeError("Gemini request failed")


def _normalize_recipes(raw: dict[str, Any]) -> list[dict]:
    recipes = raw.get("recipes") or []
    normalized = []
    for recipe in recipes[:5]:
        if not isinstance(recipe, dict):
            continue
        title = (recipe.get("title") or recipe.get("name") or "").strip()
        if not title:
            continue
        ingredients = recipe.get("ingredients") or []
        if isinstance(ingredients, str):
            ingredients = [ingredients]
        steps = recipe.get("steps") or recipe.get("instructions") or []
        if isinstance(steps, str):
            steps = [steps]
        normalized.append({
            "title": title,
            "uses": recipe.get("uses") or recipe.get("uses_from_inventory") or [],
            "ingredients": [str(x) for x in ingredients][:12],
            "steps": [str(x) for x in steps][:8],
            "waste_tip": recipe.get("waste_tip") or recipe.get("tip") or "",
        })
    return normalized


def _normalize_tips(raw: dict[str, Any], fallback_items: list[dict]) -> list[dict]:
    tips = raw.get("recommendations") or raw.get("tips") or []
    normalized = []
    for tip in tips[:6]:
        if isinstance(tip, str):
            normalized.append({"title": "Waste tip", "body": tip, "type": "gemini"})
            continue
        if not isinstance(tip, dict):
            continue
        title = (tip.get("title") or "Recommendation").strip()
        body = (tip.get("body") or tip.get("text") or "").strip()
        if not body:
            continue
        normalized.append({
            "title": title,
            "body": body,
            "type": tip.get("type") or "gemini",
        })
    if not normalized:
        return build_recommendations(fallback_items)
    return normalized


def _cache_get(key: str):
    entry = _CACHE.get(key)
    if not entry:
        return None
    if time.time() - entry["ts"] > _CACHE_TTL_SEC:
        _CACHE.pop(key, None)
        return None
    return entry["value"]


def _cache_set(key: str, value: Any):
    _CACHE[key] = {"ts": time.time(), "value": value}


def generate_recommendations(items: list[dict], *, force: bool = False) -> dict[str, Any]:
    """Gemini waste-reduction recommendations only (for dashboard)."""
    active = [
        item for item in items
        if (item.get("status") or "active") == "active"
    ]
    fallback = {
        "source": "rules",
        "gemini_available": gemini_configured(),
        "recommendations": build_recommendations(items),
        "message": None,
    }

    if not gemini_configured():
        fallback["message"] = (
            "Gemini is not configured. Add GEMINI_API_KEY to ecotech_backend/.env "
            "(free key: https://aistudio.google.com/apikey) and restart the backend."
        )
        return fallback

    if not active:
        fallback["message"] = "Add inventory items first so Gemini can recommend meals."
        return fallback

    names = ",".join(sorted({(i.get("food_name") or "").lower() for i in active}))
    cache_key = f"tips:{names}"
    if not force:
        cached = _cache_get(cache_key)
        if cached:
            return cached

    prompt = f"""You help reduce household food waste.
Based on this pantry, write 4 short actionable recommendations
(prioritize near-expiry / urgent items, then leftover use, then lower-carbon swaps).

Inventory:
{_inventory_summary(active)}

Respond with JSON only:
{{
  "recommendations": [
    {{"title": "string", "body": "string", "type": "waste"}}
  ]
}}
"""
    try:
        raw = _call_gemini(prompt)
        tips = _normalize_tips(raw, items)
        result = {
            "source": "gemini",
            "gemini_available": True,
            "model": _model_name(),
            "recommendations": tips,
            "message": None,
        }
        _cache_set(cache_key, result)
        return result
    except Exception as exc:
        result = dict(fallback)
        result["message"] = _friendly_gemini_error(exc)
        result["source"] = "rules_fallback"
        return result


def generate_recipes_and_tips(items: list[dict], *, force: bool = False) -> dict[str, Any]:
    """Generate recipes + tips from inventory using free Gemini; fall back locally."""
    active = [
        item for item in items
        if (item.get("status") or "active") == "active"
    ]
    urgent = [
        item for item in active
        if (item.get("expiry_alert") or status_for_expiry(item.get("expiry_date")))
        in ("expired", "urgent", "soon")
    ]

    fallback = {
        "source": "rules",
        "gemini_available": gemini_configured(),
        "recipes": [],
        "recommendations": build_recommendations(items),
        "message": None,
    }

    if not gemini_configured():
        fallback["message"] = (
            "Gemini is not configured. Add GEMINI_API_KEY to ecotech_backend/.env "
            "(free key: https://aistudio.google.com/apikey) and restart the backend."
        )
        return fallback

    if not active:
        fallback["message"] = "Add inventory items first so Gemini can suggest recipes."
        return fallback

    names = ",".join(sorted({(i.get("food_name") or "").lower() for i in active}))
    cache_key = f"recipes:{names}"
    if not force:
        cached = _cache_get(cache_key)
        if cached:
            return cached

    prompt = f"""You help reduce household food waste.
Given this pantry inventory, suggest up to 3 simple recipes that use items on hand
(prefer items marked urgent/soon/expired), plus short waste-reduction tips.

Inventory:
{_inventory_summary(active)}

Near-expiry / urgent:
{_inventory_summary(urgent, limit=12)}

Respond with JSON only in this shape:
{{
  "recipes": [
    {{
      "title": "string",
      "uses": ["food from inventory"],
      "ingredients": ["string"],
      "steps": ["string"],
      "waste_tip": "string"
    }}
  ],
  "recommendations": [
    {{"title": "string", "body": "string", "type": "waste"}}
  ]
}}
Keep recipes practical for home cooking. Do not invent appliances the user may not have.
"""

    try:
        raw = _call_gemini(prompt)
        recipes = _normalize_recipes(raw)
        tips = _normalize_tips(raw, items)
        result = {
            "source": "gemini",
            "gemini_available": True,
            "model": _model_name(),
            "recipes": recipes,
            "recommendations": tips,
            "message": None,
        }
        _cache_set(cache_key, result)
        return result
    except Exception as exc:
        result = dict(fallback)
        result["message"] = _friendly_gemini_error(exc)
        result["source"] = "rules_fallback"
        return result


def enrich_dashboard_recommendations(items: list[dict], *, allow_network: bool = False) -> tuple[list[dict], dict]:
    """Return (tips, meta) for dashboard.

    Fast by default: rules immediately, or cached Gemini if present.
    Set allow_network=True only when the client explicitly refreshes AI tips.
    """
    rules = build_recommendations(items)
    if not gemini_configured():
        return rules, {
            "source": "rules",
            "gemini_available": False,
            "message": (
                "Add GEMINI_API_KEY to ecotech_backend/.env to enable Gemini recommendations."
            ),
        }

    active = [
        item for item in items
        if (item.get("status") or "active") == "active"
    ]
    names = ",".join(sorted({(i.get("food_name") or "").lower() for i in active}))
    cache_key = f"tips:{names}"
    cached = _cache_get(cache_key)
    if cached:
        return cached.get("recommendations") or rules, {
            "source": cached.get("source") or "gemini",
            "gemini_available": True,
            "model": cached.get("model"),
            "message": cached.get("message"),
        }

    if not allow_network:
        # Keep /dashboard snappy — Gemini runs on explicit Refresh only
        return rules, {
            "source": "rules",
            "gemini_available": True,
            "model": None,
            "message": None,
        }

    result = generate_recommendations(items, force=True)
    tips = result.get("recommendations") or rules
    return tips, {
        "source": result.get("source"),
        "gemini_available": True,
        "model": result.get("model"),
        "message": result.get("message"),
    }
