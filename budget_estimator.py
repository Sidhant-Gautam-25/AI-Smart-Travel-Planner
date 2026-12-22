"""
Budget Estimator: Calculates travel, accommodation, food, and activity costs.

Evaluates total trip cost across tiers (budget, standard, luxury), selects
the best-fitting tier for the user's budget, and flags surplus or over-budget.
"""

from typing import Any, Dict, List

from knowledge_base import DESTINATIONS


def estimate_budget(
    destination: str,
    days: int,
    travellers: int,
    user_budget: float,
    route_cost_per_person: float,
    itinerary: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Computes itemized cost breakdown for Travel (round-trip), Stay, Food,
    and Activities, and recommends the optimal comfort tier.
    """
    frame = DESTINATIONS.get(destination)
    if not frame:
        return {}

    nights = max(1, days - 1)
    # Round-trip travel cost for all travellers
    travel_total = round(route_cost_per_person * 2 * travellers)

    # Activity costs summed from the generated itinerary
    activities_per_person = sum(day.get("estimated_activity_cost", 0) for day in itinerary)
    activities_total = round(activities_per_person * travellers)

    # Rooms needed (2 travellers per room)
    rooms = max(1, (travellers + 1) // 2)

    tier_comparisons = {}
    selected_tier = "budget"

    for tier in ("budget", "standard", "luxury"):
        stay_total = frame["daily_cost_base"]["stay"][tier] * nights * rooms
        food_total = frame["daily_cost_base"]["food"][tier] * days * travellers
        grand_total = travel_total + stay_total + food_total + activities_total
        tier_comparisons[tier] = {
            "tier": tier,
            "travel": travel_total,
            "accommodation": stay_total,
            "food": food_total,
            "activities": activities_total,
            "total": grand_total,
            "per_person": round(grand_total / max(1, travellers)),
            "within_budget": grand_total <= user_budget,
        }

    # Pick the highest comfort tier that fits within user's budget
    for tier in ("luxury", "standard", "budget"):
        if tier_comparisons[tier]["within_budget"]:
            selected_tier = tier
            break

    chosen = tier_comparisons[selected_tier]
    difference = user_budget - chosen["total"]

    return {
        "user_budget": round(user_budget),
        "selected_tier": selected_tier,
        "breakdown": chosen,
        "tier_comparisons": tier_comparisons,
        "within_budget": chosen["within_budget"],
        "difference": round(difference),
        "status_message": (
            f"Within budget! ₹{abs(round(difference)):,} remaining cushion ({selected_tier.title()} tier)."
            if difference >= 0
            else f"Over budget by ₹{abs(round(difference)):,}. Consider fewer days or Budget tier."
        ),
    }
