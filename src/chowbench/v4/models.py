"""Model configurations shared by the CLI and campaign runner."""

from .adapters import DEFAULT_MAX_TOKENS, ModelSpec


def _spec(key: str, model_id: str, tier: str, inp: float, out: float, effort: str | None) -> ModelSpec:
    return ModelSpec(
        key=key,
        model_id=model_id,
        tier=tier,
        input_price_per_m=inp,
        output_price_per_m=out,
        max_tokens=DEFAULT_MAX_TOKENS,
        reasoning={"effort": effort} if effort else None,
        temperature=None,
    )


# Verified OpenRouter model roster & list pricing from PR #4 (v3.2 Phase 1 Pilot)
MODELS: dict[str, ModelSpec] = {
    # --- Budget / Small ---
    "gpt-6-luna-low": _spec("gpt-6-luna-low", "openai/gpt-6-luna", "small", 0.10, 0.50, "low"),
    "gpt-6-luna-medium": _spec("gpt-6-luna-medium", "openai/gpt-6-luna", "small", 0.10, 0.50, "medium"),
    "claude-haiku-5.5-low": _spec("claude-haiku-5.5-low", "anthropic/claude-haiku-5.5", "small", 0.10, 0.50, "low"),
    "claude-haiku-5.5-medium": _spec("claude-haiku-5.5-medium", "anthropic/claude-haiku-5.5", "small", 0.10, 0.50, "medium"),
    "gemini-3.5-flash-lite-low": _spec("gemini-3.5-flash-lite-low", "google/gemini-3.5-flash-lite", "small", 0.30, 2.50, "low"),
    "gemini-3.8-flash-low": _spec("gemini-3.8-flash-low", "google/gemini-3.8-flash", "small", 0.825, 4.125, "low"),
    "gemini-3.8-flash-medium": _spec("gemini-3.8-flash-medium", "google/gemini-3.8-flash", "medium", 0.825, 4.125, "medium"),
    "deepseek-v4.1-flash-1017-low": _spec("deepseek-v4.1-flash-1017-low", "deepseek/deepseek-v4.1-flash-1017", "small", 0.098, 0.294, "low"),
    "deepseek-v4.1-flash-1017-high": _spec("deepseek-v4.1-flash-1017-high", "deepseek/deepseek-v4.1-flash-1017", "small", 0.098, 0.294, "high"),
    "deepseek-v4-pro-high": _spec("deepseek-v4-pro-high", "deepseek/deepseek-v4-pro-0813", "medium", 1.32, 3.96, "high"),
    "deepseek-v4.1-flash-low": _spec("deepseek-v4.1-flash-low", "deepseek/deepseek-v4.1-flash", "small", 0.05, 0.20, "low"),
    "nemotron-3.5-super-vl-low": _spec("nemotron-3.5-super-vl-low", "nvidia/nemotron-3.5-super-vl", "small", 0.15, 0.47, "low"),
    "nemotron-3.5-super-vl-default": _spec("nemotron-3.5-super-vl-default", "nvidia/nemotron-3.5-super-vl", "small", 0.15, 0.47, None),
    # --- Mid / Workhorse ---
    "gpt-6.1-terra-low": _spec("gpt-6.1-terra-low", "openai/gpt-6.1-terra", "medium", 1.00, 5.00, "low"),
    "gpt-6.1-terra-medium": _spec("gpt-6.1-terra-medium", "openai/gpt-6.1-terra", "medium", 1.00, 5.00, "medium"),
    "claude-sonnet-5.5-low": _spec("claude-sonnet-5.5-low", "anthropic/claude-sonnet-5.5", "medium", 2.00, 10.00, "low"),
    "claude-sonnet-5.5-medium": _spec("claude-sonnet-5.5-medium", "anthropic/claude-sonnet-5.5", "medium", 2.00, 10.00, "medium"),
    "claude-sonnet-5.5-high": _spec("claude-sonnet-5.5-high", "anthropic/claude-sonnet-5.5", "medium", 2.00, 10.00, "high"),
    "gemini-4-hydrogen-low": _spec("gemini-4-hydrogen-low", "google/gemini-4-hydrogen", "medium", 1.50, 7.50, "low"),
    "gemini-4-hydrogen-medium": _spec("gemini-4-hydrogen-medium", "google/gemini-4-hydrogen", "medium", 1.50, 7.50, "medium"),
    "deepseek-v4-pro-medium": _spec("deepseek-v4-pro-medium", "deepseek/deepseek-v4-pro-0813", "medium", 1.32, 3.96, "medium"),
    "qwen4-max-medium": _spec("qwen4-max-medium", "qwen/qwen4-max", "medium", 1.425, 4.275, "medium"),
    # --- Frontier ---
    "gpt-6.1-sol-low": _spec("gpt-6.1-sol-low", "openai/gpt-6.1-sol", "frontier", 2.00, 10.00, "low"),
    "gpt-6.1-sol-medium": _spec("gpt-6.1-sol-medium", "openai/gpt-6.1-sol", "frontier", 2.00, 10.00, "medium"),
    "gpt-6.1-sol-high": _spec("gpt-6.1-sol-high", "openai/gpt-6.1-sol", "frontier", 2.00, 10.00, "high"),
    "gpt-6.2-sol-low": _spec("gpt-6.2-sol-low", "openai/gpt-6.2-sol", "frontier", 2.00, 10.00, "low"),
    "gpt-6.2-sol-medium": _spec("gpt-6.2-sol-medium", "openai/gpt-6.2-sol", "frontier", 2.00, 10.00, "medium"),
    "gpt-6.2-sol-high": _spec("gpt-6.2-sol-high", "openai/gpt-6.2-sol", "frontier", 2.00, 10.00, "high"),
    "claude-opus-5.5-low": _spec("claude-opus-5.5-low", "anthropic/claude-opus-5.5", "frontier", 4.00, 20.00, "low"),
    "claude-opus-5.5-medium": _spec("claude-opus-5.5-medium", "anthropic/claude-opus-5.5", "frontier", 4.00, 20.00, "medium"),
    "claude-opus-5.5-high": _spec("claude-opus-5.5-high", "anthropic/claude-opus-5.5", "frontier", 4.00, 20.00, "high"),
    "gemini-4-carbon-low": _spec("gemini-4-carbon-low", "google/gemini-4-carbon", "frontier", 2.00, 10.00, "low"),
    "gemini-4-carbon-medium": _spec("gemini-4-carbon-medium", "google/gemini-4-carbon", "frontier", 2.00, 10.00, "medium"),
    "gemini-4-neon-low": _spec("gemini-4-neon-low", "google/gemini-4-neon", "frontier", 3.00, 15.00, "low"),
    "gemini-4-neon-medium": _spec("gemini-4-neon-medium", "google/gemini-4-neon", "frontier", 3.00, 15.00, "medium"),
    "gemini-4-neon-high": _spec("gemini-4-neon-high", "google/gemini-4-neon", "frontier", 3.00, 15.00, "high"),
    "grok-4.7-low": _spec("grok-4.7-low", "x-ai/grok-4.7", "frontier", 2.00, 6.00, "low"),
    "grok-4.7-medium": _spec("grok-4.7-medium", "x-ai/grok-4.7", "frontier", 2.00, 6.00, "medium"),
}
