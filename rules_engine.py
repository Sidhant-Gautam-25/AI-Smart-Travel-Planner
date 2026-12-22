"""
Knowledge-Based System: Rule-Based Destination Recommender.

Evaluates user preferences, budget per person per day, trip duration,
and optional travel style against structured Prolog-inspired rules
(with optional SWI-Prolog `swipl` verification when installed).
"""

import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from knowledge_base import DESTINATIONS


PROLOG_FILE = Path(__file__).parent / "travel_rules.pl"


def infer_budget_tier(daily_budget_per_person: float) -> str:
    """Prolog-equivalent rule: budget_tier_for(DailyBudget, Tier)."""
    if daily_budget_per_person < 3500:
        return "budget"
    if daily_budget_per_person < 8000:
        return "standard"
    return "luxury"


def infer_trip_pace(days: int) -> str:
    """Prolog-equivalent rule: trip_pace(Days, Pace)."""
    if days <= 3:
        return "Quick Getaway"
    if days <= 6:
        return "Balanced Explorer"
    return "Immersive Journey"


def query_prolog_engine(interest: str, daily_budget: float) -> List[str]:
    """
    Optional SWI-Prolog bridge.
    If `swipl` is installed, queries `travel_rules.pl` directly;
    otherwise returns an empty list so the Python rule engine handles inference.
    """
    if not shutil.which("swipl") or not PROLOG_FILE.exists():
        return []
    goal = (
        f"findall(D, suitable_destination(D, {interest.lower()}, {int(daily_budget)}), L), "
        "write(L), nl, halt."
    )
    try:
        res = subprocess.run(
            ["swipl", "-q", "-s", str(PROLOG_FILE), "-g", goal],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if res.returncode == 0 and res.stdout.strip():
            raw = res.stdout.strip().strip("[]")
            return [item.strip().title() for item in raw.split(",") if item.strip()]
    except Exception:
        return []
    return []


def recommend_destinations(
    start_city: str,
    budget: float,
    days: int,
    travellers: int,
    interests: List[str],
    preferred_destination: str = "",
) -> List[Dict[str, Any]]:
    """
    Applies knowledge-based scoring rules to rank destinations.

    Returns a sorted list of destination recommendations with match score,
    matched interests, inferred tier, and fired AI reasoning rules.
    """
    daily_per_person = budget / max(1, days * travellers)
    inferred_tier = infer_budget_tier(daily_per_person)
    pace = infer_trip_pace(days)
    normalized_interests = {i.strip().lower() for i in interests if i.strip()}

    prolog_hits = set()
    prolog_active = bool(shutil.which("swipl"))
    if prolog_active:
        for interest in normalized_interests:
            prolog_hits.update(query_prolog_engine(interest, daily_per_person))

    recommendations: List[Dict[str, Any]] = []

    for name, frame in DESTINATIONS.items():
        if name.lower() == start_city.strip().lower():
            continue

        score = 0
        fired_rules: List[str] = []

        # Rule 1: Interest matching
        dest_interests = {i.lower(): i for i in frame["interests"]}
        matched = [dest_interests[i] for i in normalized_interests if i in dest_interests]
        if matched:
            score += len(matched) * 28
            fired_rules.append(
                f"IF interests overlap ({', '.join(matched)}) THEN +{len(matched) * 28} affinity"
            )
        elif not normalized_interests:
            score += 20
            fired_rules.append("IF no specific interest filter THEN +20 general appeal")

        # Rule 2: Budget compatibility
        tier = frame["budget_tier"]
        est_daily = (
            frame["daily_cost_base"]["stay"][inferred_tier]
            + frame["daily_cost_base"]["food"][inferred_tier]
            + 600
        )
        if daily_per_person >= est_daily:
            score += 30
            fired_rules.append(
                f"IF daily budget ₹{int(daily_per_person)} >= ₹{est_daily} ({inferred_tier}) THEN +30 affordable"
            )
        elif daily_per_person >= est_daily * 0.75:
            score += 14
            fired_rules.append(
                f"IF daily budget is within 25% of {tier} estimate THEN +14 stretchable"
            )
        else:
            score -= 15
            fired_rules.append(
                f"IF daily budget < 75% of {tier} estimate THEN -15 budget strain"
            )

        # Rule 3: Explicit user preference boost
        if preferred_destination and preferred_destination.strip().lower() == name.lower():
            score += 45
            fired_rules.append("IF user explicitly selected destination THEN +45 priority")

        # Rule 4: Trip duration suitability
        if days <= 3 and tier != "Premium":
            score += 8
            fired_rules.append(f"IF pace='{pace}' AND accessible tier THEN +8")
        elif days >= 5 and len(frame["attractions"]) >= 6:
            score += 10
            fired_rules.append(f"IF pace='{pace}' AND rich attractions THEN +10")

        # Rule 5: Optional Prolog verification
        if name in prolog_hits:
            score += 10
            fired_rules.append("PROLOG suitable_destination/3 verified (+10)")

        recommendations.append({
            "name": name,
            "region": frame["region"],
            "tagline": frame["tagline"],
            "climate": frame["climate"],
            "best_season": frame["best_season"],
            "budget_tier": tier,
            "inferred_stay_tier": inferred_tier,
            "interests": frame["interests"],
            "matched_interests": matched,
            "score": max(0, min(100, score)),
            "fired_rules": fired_rules,
            "prolog_engine": "SWI-Prolog" if prolog_active else "Python Rule Engine (travel_rules.pl)",
            "local_dishes": frame["local_dishes"],
            "tips": frame["tips"],
        })

    recommendations.sort(key=lambda item: item["score"], reverse=True)
    return recommendations
