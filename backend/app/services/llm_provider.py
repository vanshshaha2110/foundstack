import json
import time
from typing import Dict, Any, Optional, Tuple
import httpx
from app.core.config import settings


class LLMProviderService:
    """Provider abstraction for OpenAI, Gemini, Anthropic, and the FoundStack Deterministic Analytical Engine."""

    def invoke_structured_json(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_generator_fn,
        temperature: float = 0.2,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Execute an LLM request expecting a JSON object response.
        If an external provider API key is configured (and provider is not deterministic),
        calls the live API with timeout and bounded retries.
        Otherwise uses the deterministic analytical generator function and honestly reports provider metadata.
        """
        start_time = time.perf_counter()
        provider_info = settings.get_active_provider_info()
        active_provider = provider_info["active_provider"]
        active_model = provider_info["active_model"]

        if active_provider == "openai" and settings.openai_api_key:
            try:
                payload, usage = self._call_openai(system_prompt, user_prompt, temperature)
                latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
                return payload, {
                    "provider": "openai",
                    "model_version": active_model,
                    "is_external_llm": True,
                    "token_usage": usage,
                    "latency_ms": latency_ms,
                }
            except Exception as exc:
                return self._fallback_response(
                    fallback_generator_fn,
                    system_prompt,
                    user_prompt,
                    start_time,
                    provider_label="deterministic-analytical-engine (openai-fallback)",
                    reason=str(exc),
                )

        if active_provider == "gemini" and settings.gemini_api_key:
            try:
                payload, usage = self._call_gemini(system_prompt, user_prompt, temperature)
                latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
                return payload, {
                    "provider": "gemini",
                    "model_version": usage.get("model", active_model),
                    "is_external_llm": True,
                    "token_usage": usage,
                    "latency_ms": latency_ms,
                }
            except Exception as exc:
                return self._fallback_response(
                    fallback_generator_fn,
                    system_prompt,
                    user_prompt,
                    start_time,
                    provider_label="deterministic-analytical-engine (gemini-fallback)",
                    reason=str(exc),
                )

        if active_provider == "anthropic" and settings.anthropic_api_key:
            try:
                payload, usage = self._call_anthropic(system_prompt, user_prompt, temperature)
                latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
                return payload, {
                    "provider": "anthropic",
                    "model_version": active_model,
                    "is_external_llm": True,
                    "token_usage": usage,
                    "latency_ms": latency_ms,
                }
            except Exception as exc:
                return self._fallback_response(
                    fallback_generator_fn,
                    system_prompt,
                    user_prompt,
                    start_time,
                    provider_label="deterministic-analytical-engine (anthropic-fallback)",
                    reason=str(exc),
                )

        data = fallback_generator_fn()
        latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        p_tokens = len(system_prompt.split()) + len(user_prompt.split())
        c_tokens = len(json.dumps(data).split())
        return data, {
            "provider": "deterministic-analytical-engine",
            "model_version": "foundstack-analytical-v1",
            "is_external_llm": False,
            "token_usage": {
                "prompt_tokens": p_tokens,
                "completion_tokens": c_tokens,
                "total_tokens": p_tokens + c_tokens,
                "measured_source": "deterministic_engine",
            },
            "latency_ms": latency_ms,
        }

    def _fallback_response(
        self,
        fallback_generator_fn,
        system_prompt: str,
        user_prompt: str,
        start_time: float,
        provider_label: str,
        reason: str,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        fallback_data = fallback_generator_fn()
        latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        p_tokens = len(system_prompt.split()) + len(user_prompt.split())
        c_tokens = len(json.dumps(fallback_data).split())
        return fallback_data, {
            "provider": provider_label,
            "model_version": "foundstack-analytical-v1",
            "is_external_llm": False,
            "fallback_reason": reason,
            "token_usage": {
                "prompt_tokens": p_tokens,
                "completion_tokens": c_tokens,
                "total_tokens": p_tokens + c_tokens,
                "measured_source": "analytical_estimator",
            },
            "latency_ms": latency_ms,
        }

    @staticmethod
    def _strip_json_fences(text_out: str) -> str:
        text_out = text_out.strip()
        if text_out.startswith("```"):
            lines = text_out.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text_out = "\n".join(lines).strip()
        return text_out

    def _call_openai(
        self, system_prompt: str, user_prompt: str, temperature: float
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": settings.openai_model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=settings.agent_timeout_seconds) as client:
            resp = client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            content = self._strip_json_fences(data["choices"][0]["message"]["content"])
            usage = data.get("usage", {})
            return json.loads(content), usage

    def _call_anthropic(
        self, system_prompt: str, user_prompt: str, temperature: float
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        body = {
            "model": settings.anthropic_model,
            "max_tokens": 2048,
            "temperature": temperature,
            "system": f"{system_prompt}\nRespond ONLY with a valid JSON object matching the requested schema.",
            "messages": [{"role": "user", "content": user_prompt}],
        }
        with httpx.Client(timeout=settings.agent_timeout_seconds) as client:
            resp = client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            text_out = "".join(
                block.get("text", "")
                for block in data.get("content", [])
                if block.get("type") == "text"
            )
            usage_raw = data.get("usage", {})
            in_tok = usage_raw.get("input_tokens", 0)
            out_tok = usage_raw.get("output_tokens", 0)
            return json.loads(self._strip_json_fences(text_out)), {
                "prompt_tokens": in_tok,
                "completion_tokens": out_tok,
                "total_tokens": in_tok + out_tok,
                "model": settings.anthropic_model,
            }

    def _call_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        api_key_override: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        key = api_key_override or settings.gemini_api_key
        if not key:
            raise ValueError("No Gemini API key provided.")

        raw_candidates = [
            settings.gemini_model,
            "gemini-3.6-flash",
            "gemini-3.8-flash",
            "gemini-2.5-flash",
            "gemini-flash-latest",
        ]
        candidate_models = []
        for m in raw_candidates:
            if m and m not in candidate_models:
                candidate_models.append(m)

        last_exc = None
        for model_name in candidate_models:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_name}:generateContent?key={key}"
            )
            for use_fast_thinking in (True, False):
                gen_cfg: Dict[str, Any] = {
                    "temperature": temperature,
                    "responseMimeType": "application/json",
                }
                if use_fast_thinking:
                    gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                body = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": gen_cfg,
                }
                try:
                    with httpx.Client(timeout=settings.agent_timeout_seconds) as client:
                        resp = client.post(url, json=body)
                        if resp.status_code == 400 and use_fast_thinking:
                            # Model may not accept thinkingConfig; retry without it
                            continue
                        resp.raise_for_status()
                        data = resp.json()
                        text_out = self._strip_json_fences(
                            data["candidates"][0]["content"]["parts"][0]["text"]
                        )
                        usage_meta = data.get("usageMetadata", {})
                        return json.loads(text_out), {
                            "prompt_tokens": usage_meta.get("promptTokenCount", 0),
                            "completion_tokens": usage_meta.get("candidatesTokenCount", 0),
                            "total_tokens": usage_meta.get("totalTokenCount", 0),
                            "model": model_name,
                        }
                except Exception as e:
                    last_exc = e
                    break

        raise last_exc or RuntimeError("All Gemini candidate models failed.")


llm_provider = LLMProviderService()
