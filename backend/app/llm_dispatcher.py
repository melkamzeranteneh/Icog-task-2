"""Lightweight LLM dispatcher that rotates/fallbacks between configured providers.

It tries to use provider SDKs if available (openai). For OpenAI it supports
multiple API keys and will round-robin between them to spread usage.

Other providers (Gemini, Tavily) are attempted only if their SDKs are importable
and configured via env vars. The dispatcher exposes a `ChatCompletion.create`
interface used by the rest of the codebase for minimal changes.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
import os
import threading
import logging

logger = logging.getLogger(__name__)


class _OpenAIClientWrapper:
    def __init__(self, api_keys: List[str]):
        self._keys = api_keys
        self._idx = 0
        self._lock = threading.Lock()
        try:
            import openai
            self._openai = openai
        except Exception:
            self._openai = None
            logger.warning("openai package not available; OpenAI provider disabled")

    def _next_key(self) -> Optional[str]:
        if not self._keys:
            return None
        with self._lock:
            key = self._keys[self._idx % len(self._keys)]
            self._idx += 1
        return key

    def create(self, **kwargs: Any) -> Any:
        if not self._openai:
            raise RuntimeError("openai package not available")
        key = self._next_key()
        if not key:
            raise RuntimeError("no OpenAI API keys configured")
        # Set key for this call
        self._openai.api_key = key
        # Delegate to OpenAI ChatCompletion
        return self._openai.ChatCompletion.create(**kwargs)


class LLMDispatcher:
    def __init__(self):
        # Read env vars for keys
        self.providers: List[str] = []
        # OpenAI keys: support OPENAI_API_KEYS (comma-separated) or single OPENAI_API_KEY
        openai_keys = []
        if os.getenv("OPENAI_API_KEYS"):
            openai_keys = [k.strip() for k in os.getenv("OPENAI_API_KEYS").split(",") if k.strip()]
        elif os.getenv("OPENAI_API_KEY"):
            openai_keys = [os.getenv("OPENAI_API_KEY").strip()]

        self.openai = _OpenAIClientWrapper(openai_keys) if openai_keys else None
        if self.openai:
            self.providers.append("openai")

        # Placeholder for other providers; attempt imports if keys configured.
        # GEMINI
        self.gemini = None
        gemini_keys = []
        if os.getenv("GEMINI_API_KEYS"):
            gemini_keys = [k.strip() for k in os.getenv("GEMINI_API_KEYS").split(",") if k.strip()]
        elif os.getenv("GEMINI_API_KEY"):
            gemini_keys = [os.getenv("GEMINI_API_KEY").strip()]
        if gemini_keys:
            try:
                import google.generativeai as genai
                genai.configure(api_key=gemini_keys[0])
                # store client and first key; a more complete implementation would rotate
                self.gemini = genai
                self.providers.append("gemini")
            except Exception:
                logger.warning("gemini SDK not available or failed to init; skipping Gemini provider")

        # TAVILY (custom provider) - best-effort if SDK present
        self.tavily = None
        tavily_keys = []
        if os.getenv("TAVILY_API_KEYS"):
            tavily_keys = [k.strip() for k in os.getenv("TAVILY_API_KEYS").split(",") if k.strip()]
        elif os.getenv("TAVILY_API_KEY"):
            tavily_keys = [os.getenv("TAVILY_API_KEY").strip()]
        if tavily_keys:
            try:
                import tavily
                # If the tavily package exposes a client, initialize it (best-effort)
                client = getattr(tavily, "Client", None)
                if client:
                    self.tavily = client(api_key=tavily_keys[0])
                    self.providers.append("tavily")
                else:
                    logger.warning("tavily package present but lacks Client interface; skipping")
            except Exception:
                logger.warning("tavily SDK not available or failed to init; skipping Tavily provider")

        if not self.providers:
            logger.info("No external LLM providers configured; dispatcher will be unavailable")

    class ChatCompletion:
        """Inner class exposing a compatible `create` function used by the codebase.

        The dispatcher instance will be bound to this class at runtime so calls
        like `dispatcher.ChatCompletion.create(...)` will delegate to
        `LLMDispatcher._dispatch_chat(...)`.
        """
        @staticmethod
        def create(*args, **kwargs):
            raise RuntimeError("Dispatcher not initialized")

    def _dispatch_chat(self, **kwargs: Any) -> Any:
        """Try providers in preference order, catching errors and falling back."""
        # preference order: openai, gemini, tavily
        last_exc = None
        if self.openai:
            try:
                logger.debug("Dispatching to OpenAI provider")
                res = self.openai.create(**kwargs)
                logger.debug("OpenAI provider returned response")
                return res
            except Exception as e:
                logger.exception("OpenAI call failed; trying next provider")
                last_exc = e
        if self.gemini:
            try:
                # Best-effort mapping: use chat completions if available on genai
                # genai.chat.completions.create isn't stable across SDK versions; try common variants
                genai = self.gemini
                try:
                    logger.debug("Dispatching to Gemini provider via genai.chat.completions.create")
                    res = genai.chat.completions.create(**kwargs)
                    logger.debug("Gemini provider returned response")
                    return res
                except Exception:
                    # try alternative
                    logger.debug("Gemini primary method failed; trying genai.generate")
                    res = genai.generate(**kwargs)
                    logger.debug("Gemini provider returned response via generate")
                    return res
            except Exception as e:
                logger.exception("Gemini call failed; trying next provider")
                last_exc = e
        if self.tavily:
            try:
                # best-effort; assume tavily.Client has a chat or generate method
                client = self.tavily
                if hasattr(client, "chat"):
                    logger.debug("Dispatching to Tavily provider via client.chat.create")
                    res = client.chat.create(**kwargs)
                    logger.debug("Tavily provider returned response")
                    return res
                if hasattr(client, "create"):
                    logger.debug("Dispatching to Tavily provider via client.create")
                    res = client.create(**kwargs)
                    logger.debug("Tavily provider returned response")
                    return res
            except Exception as e:
                logger.exception("Tavily call failed")
                last_exc = e

        # If no provider worked raise last exception or a clear error
        if last_exc:
            raise last_exc
        raise RuntimeError("No LLM providers available")

    def bind(self):
        # Bind the dispatcher instance's create to the ChatCompletion.create used by callers
        self.ChatCompletion.create = lambda *a, **k: self._dispatch_chat(**k)
        return self


# Helper to create and return a bound dispatcher (singleton-like usage)
def create_dispatcher() -> Optional[LLMDispatcher]:
    d = LLMDispatcher()
    if d.providers:
        return d.bind()
    return None
