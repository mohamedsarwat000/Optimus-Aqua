"""Water allocation in liters for the irrigation coordinator and demo."""

from collections.abc import Iterable
from math import floor, fsum, isfinite
from typing import NotRequired, TypedDict

MIN_FRACTION = 0.6
_EPSILON = 1e-9


class CropProfile(TypedDict):
    sensitivity: float
    can_defer: bool


CROP_PROFILES: dict[str, CropProfile] = {
    "tomato": {"sensitivity": 0.9, "can_defer": False},
    "potato": {"sensitivity": 0.8, "can_defer": False},
    "wheat": {"sensitivity": 0.6, "can_defer": True},
    "maize": {"sensitivity": 0.7, "can_defer": False},
    "corn": {"sensitivity": 0.5, "can_defer": True},
    "barley": {"sensitivity": 0.5, "can_defer": True},
    "olive": {"sensitivity": 0.4, "can_defer": True},
    "default": {"sensitivity": 0.6, "can_defer": False},
}


def _crop_profile(crop_type: str | None) -> CropProfile:
    key = (crop_type or "").strip().lower()
    if key in CROP_PROFILES:
        return CROP_PROFILES[key]
    return next(
        (profile for name, profile in CROP_PROFILES.items() if name != "default" and name in key),
        CROP_PROFILES["default"],
    )


def priority_for(crop_type: str | None, need: float, area: float | None) -> float:
    """Combine crop sensitivity with water demand in liters per square meter."""
    sensitivity = _crop_profile(crop_type)["sensitivity"]
    need_per_m2 = need / area if area is not None and area > 0 else 0
    return 0.7 * sensitivity + 0.3 * min(need_per_m2 / 8, 1)


def can_defer_for(crop_type: str | None) -> bool:
    """Return whether the crop profile allows irrigation to be deferred."""
    return _crop_profile(crop_type)["can_defer"]


class AllocationItem(TypedDict):
    """Demand and triage inputs for one field."""

    id: int
    need: float
    priority: float
    can_defer: bool
    name: NotRequired[str]


class WaterPlanItem(TypedDict):
    """The saved values used to measure a field's unmet demand."""

    field_id: int
    needed_liters: float
    irrigate_liters: float


def compute_debt(
    history: list[list[WaterPlanItem]], field_ids: Iterable[int], window: int = 3
) -> dict[int, float]:
    """Sum each current field's unmet demand across the last saved plans."""
    debt = dict.fromkeys(field_ids, 0.0)
    if window <= 0:
        return debt
    for day in history[-window:]:
        for item in day:
            field_id = item["field_id"]
            if field_id in debt:
                debt[field_id] += max(0, item["needed_liters"] - item["irrigate_liters"])
    return debt


def chronic_shortage_days(
    history: list[list[WaterPlanItem]], today_has_gap: bool, max_lookback: int = 7
) -> int:
    """Count today's shortage and any uninterrupted shortages before it."""
    if not today_has_gap:
        return 0
    streak = 1
    try:
        if max_lookback <= 0:
            return streak
        for day in reversed(history[-max_lookback:]):
            needed = sum(item["needed_liters"] for item in day)
            allocated = sum(item["irrigate_liters"] for item in day)
            if not (isfinite(needed) and isfinite(allocated) and needed > 0 and allocated < needed):
                break
            streak += 1
    except (KeyError, TypeError, ValueError, OverflowError):
        return streak
    return streak


def apply_debt(
    items: list[AllocationItem], debt_by_id: dict[int, float], boost: float = 0.2
) -> list[AllocationItem]:
    """Copy the items, boosting priority and protecting fields owed water."""
    adjusted: list[AllocationItem] = []
    for item in items:
        updated = item.copy()
        need = item["need"]
        ratio = min(debt_by_id.get(item["id"], 0) / need, 1) if need > 0 else 0
        if ratio > 0:
            updated["priority"] += boost * ratio
            updated["can_defer"] = False
        adjusted.append(updated)
    return adjusted


def weighted_fill(
    base: dict[int, float], caps: dict[int, float], weights: dict[int, float], budget: float
) -> dict[int, float]:
    """Add weighted shares in place, redistributing any share above its cap."""
    while budget > _EPSILON:
        active = [field_id for field_id in base if base[field_id] < caps[field_id] - _EPSILON]
        if not active:
            break
        total_weight = fsum(weights[field_id] for field_id in active)
        shares = {
            field_id: min(
                budget * (weights[field_id] / total_weight if total_weight else 1 / len(active)),
                caps[field_id] - base[field_id],
            )
            for field_id in active
        }
        spent = fsum(shares.values())
        if spent <= _EPSILON:
            break
        for field_id, share in shares.items():
            base[field_id] += share
        budget -= spent
    return base


def proportional_split(items: list[AllocationItem], available: float) -> dict[int, int]:
    """Reproduce the original equal-percentage reduction and floor each share."""
    total_need = sum(item["need"] for item in items)
    ratio = min(1, max(0, available) / total_need) if total_need else 0
    return {item["id"]: floor(item["need"] * ratio) for item in items}


def smart_triage(items: list[AllocationItem], available: float | None) -> dict[int, int]:
    """Allocate by priority and reserve minimum shares when the budget allows."""
    return triage_with_deferrals(items, available)[0]


def triage_with_deferrals(
    items: list[AllocationItem], available: float | None
) -> tuple[dict[int, int], set[int]]:
    """Return allocations and IDs deferred before any leftover redistribution."""
    ordered = sorted(items, key=lambda item: (item["priority"], item["id"]))
    caps = {item["id"]: item["need"] for item in ordered}
    if available is None or available >= sum(caps.values()):
        return {field_id: floor(cap) for field_id, cap in caps.items()}, set()

    budget = max(0, available)
    minimums = {field_id: MIN_FRACTION * cap for field_id, cap in caps.items()}
    weights = {item["id"]: item["priority"] for item in ordered}
    kept = dict(minimums)
    deferred: set[int] = set()
    for item in ordered:
        if fsum(kept.values()) <= budget:
            break
        if item["can_defer"] and item["need"] > 0:
            field_id = item["id"]
            deferred.add(field_id)
            del kept[field_id]

    if fsum(kept.values()) > budget:
        kept = dict.fromkeys(kept, 0.0)
    weighted_fill(kept, caps, weights, budget - fsum(kept.values()))

    leftover = dict.fromkeys((field_id for field_id in caps if field_id in deferred), 0.0)
    weighted_fill(leftover, caps, weights, budget - fsum(kept.values()))
    shares = kept | leftover
    allocation = {field_id: floor(share) for field_id, share in shares.items()}

    # Keep whole liters lost to rounding within each allocation group, so a
    # deferred field cannot consume a rounding remainder reserved for kept fields.
    for group in (kept, leftover):
        whole_liters = min(floor(budget), floor(fsum(group.values()) + _EPSILON))
        remaining = min(whole_liters - sum(allocation[field_id] for field_id in group),
                        floor(budget) - sum(allocation.values()))
        ranked = sorted(
            group,
            key=lambda field_id: (-(group[field_id] - allocation[field_id]), -weights[field_id], field_id),
        )
        for field_id in ranked:
            if remaining <= 0:
                break
            if allocation[field_id] < min(group[field_id], floor(caps[field_id])):
                allocation[field_id] += 1
                remaining -= 1
    return allocation, deferred


def below_min(allocated: int, need: float) -> bool:
    """Check whether a field fell below its 60% minimum."""
    return need > 0 and allocated < MIN_FRACTION * need


def explain(item: AllocationItem, allocated: int, case: int, deferred_ids: set[int]) -> str:
    """Explain a field's allocation in one short Egyptian Arabic sentence."""
    name = item.get("name", str(item["id"]))
    if allocated >= item["need"]:
        if item["need"] > 0 and deferred_ids - {item["id"]}:
            return f"{name}: محصول حساس للعطش، فاخد احتياجه كامل بالأولوية."
        return f"{name}: خد احتياجه كامل."
    if item["id"] in deferred_ids:
        if allocated == 0:
            return f"{name}: بيستحمل يوم، فاتأجل لبكره. راجع الرطوبة بكرة."
        if below_min(allocated, item["need"]):
            return f"{name}: خد الباقي بس، يكمل بكرة."
    if below_min(allocated, item["need"]):
        return f"{name}: النقص شديد، خد أقل من حده الأدنى."
    if case > 1 and item["priority"] >= 0.8 and not item["can_defer"]:
        return f"{name}: محصول حساس للعطش ومرحلته حرجة، فاخد الأولوية."
    if allocated == MIN_FRACTION * item["need"]:
        return f"{name}: خد حده الأدنى."
    return f"{name}: خد حده الأدنى وزيادة حسب الأولوية."
