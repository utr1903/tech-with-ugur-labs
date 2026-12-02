"""Estimated spend of a cell, from token counts."""

from __future__ import annotations

# List price of Gemini 3.8 Flash (the lab's default model), read
# 2026-12-02: an introductory rate that runs through 2026-12-31. From
# 2027-01-01 it is 1.50 / 7.50. Change this when you change the model.
# USD per 1M (input, output) tokens.
MODEL_PRICE_PER_M = (0.75, 3.75)


def cost_usd(input_tokens: int, output_tokens: int) -> float:
    """Estimated USD for the given token counts."""
    price_in, price_out = MODEL_PRICE_PER_M
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000
