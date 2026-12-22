"""
Travel Chatbot: Knowledge-grounded conversational assistant.

Answers user questions about their generated trip: itinerary days,
budget breakdown, route & BFS/DFS reasoning, local food, packing/weather,
and travel tips.
"""

import re
from typing import Any, Dict, Optional

from knowledge_base import DESTINATIONS


def answer_travel_question(
    message: str,
    trip_context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Generates a contextual, helpful response grounded in the active trip."""
    text = message.strip().lower()
    if not text:
        return {"reply": "Ask me anything about your route, budget, day-by-day plan, food, or packing tips!"}

    if not trip_context or not trip_context.get("destination"):
        return {
            "reply": (
                "Generate a trip plan first using the form on the left, and I'll answer "
                "questions about your route, budget, itinerary, local dishes, or AI reasoning!"
            )
        }

    dest = trip_context["destination"]
    frame = DESTINATIONS.get(dest, {})
    budget = trip_context.get("budget", {})
    breakdown = budget.get("breakdown", {})
    route = trip_context.get("bfs_route", {})
    itinerary = trip_context.get("itinerary", [])

    # Check if user asked about a specific day (e.g., "day 2")
    day_match = re.search(r"\bday\s*(\d+)\b", text)
    if day_match:
        day_num = int(day_match.group(1))
        day_plan = next((d for d in itinerary if d["day"] == day_num), None)
        if day_plan:
            acts = "; ".join(f"{a['slot']}: {a['title']}" for a in day_plan["activities"])
            return {
                "reply": f"Day {day_num} ({day_plan['theme']}): {acts}. Estimated activity cost: ₹{day_plan['estimated_activity_cost']:,} per person."
            }
        return {"reply": f"Your trip is {len(itinerary)} days long, so there isn't a Day {day_num}."}

    # Budget questions
    if any(k in text for k in ("budget", "cost", "price", "expensive", "cheap", "money", "spend")):
        return {
            "reply": (
                f"Estimated total for {dest} ({budget.get('selected_tier', 'standard').title()} tier) is "
                f"₹{breakdown.get('total', 0):,} (₹{breakdown.get('per_person', 0):,}/person): "
                f"Travel ₹{breakdown.get('travel', 0):,}, Stay ₹{breakdown.get('accommodation', 0):,}, "
                f"Food ₹{breakdown.get('food', 0):,}, Activities ₹{breakdown.get('activities', 0):,}. "
                f"{budget.get('status_message', '')}"
            )
        }

    # Route / BFS / DFS / transport questions
    if any(k in text for k in ("route", "bfs", "dfs", "travel", "reach", "flight", "train", "bus", "how to go")):
        path = " → ".join(route.get("path", []))
        legs = route.get("legs", [])
        modes = ", ".join(f"{l['from']}→{l['to']} via {l['mode']}" for l in legs)
        return {
            "reply": (
                f"BFS found the fewest-stop route: {path} "
                f"({route.get('total_distance_km', 0)} km, ~{route.get('total_hours', 0)} hrs one-way, "
                f"₹{route.get('cost_per_person', 0):,}/person). Legs: {modes}."
            )
        }

    # Food questions
    if any(k in text for k in ("food", "eat", "dish", "cuisine", "restaurant", "meal")):
        dishes = ", ".join(frame.get("local_dishes", []))
        return {
            "reply": f"Must-try local dishes in {dest}: {dishes}. Daily food is budgeted at ₹{breakdown.get('food', 0):,} total for the group."
        }

    # Weather / best time / packing questions
    if any(k in text for k in ("weather", "climate", "season", "when", "pack", "clothes")):
        return {
            "reply": (
                f"{dest} has a {frame.get('climate', 'pleasant')} climate. "
                f"Best season to visit: {frame.get('best_season', 'Oct - Mar')}. "
                f"Tip: {frame.get('tips', 'Pack comfortable walking shoes.')}"
            )
        }

    # Prolog / AI / rules questions
    if any(k in text for k in ("prolog", "rule", "why", "recommend", "ai", "reason")):
        recs = trip_context.get("recommendations", [])
        top = next((r for r in recs if r["name"] == dest), recs[0] if recs else None)
        if top:
            rules = " | ".join(top.get("fired_rules", []))
            return {
                "reply": f"Why {dest} scored {top['score']}/100 ({top['prolog_engine']}): {rules}"
            }

    # Default summary
    return {
        "reply": (
            f"You're looking at a {len(itinerary)}-day trip to {dest} ({frame.get('tagline', '')}). "
            f"You can ask me about 'Day 2', 'budget', 'route / BFS', 'local food', 'weather & tips', or 'why {dest} was recommended'."
        )
    }
