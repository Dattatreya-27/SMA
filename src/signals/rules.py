from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class SignalOutput:
    label: str  # BUY / HOLD / SELL
    mispricing_pct: Optional[float]
    threshold_buy: float
    threshold_sell: float


def simple_signal(price: Optional[float], intrinsic: Optional[float], threshold_buy: float = 0.15, threshold_sell: float = -0.10) -> SignalOutput:
    if price is None or intrinsic is None or price <= 0:
        return SignalOutput("HOLD", None, threshold_buy, threshold_sell)
    mispricing = (intrinsic - price) / price  # positive means undervalued
    if mispricing >= threshold_buy:
        label = "BUY"
    elif mispricing <= threshold_sell:
        label = "SELL"
    else:
        label = "HOLD"
    return SignalOutput(label, float(mispricing), threshold_buy, threshold_sell)
