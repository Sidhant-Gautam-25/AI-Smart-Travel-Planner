"""
List Processing: Day-Wise Smart Itinerary Generator.

Uses functional list processing (filtering, sorting, partitioning, slot-mapping,
and deduplication) to organize destination attractions, meals, and transit
into a balanced day-by-day travel plan.
"""

from typing import Any, Dict, List

from knowledge_base import DESTINATIONS


SLOT_ORDER = {"Morning": 0, "Afternoon": 1, "Evening": 2}


def generate_itinerary(
    destination: str,
    days: int,
    interests: List[str],
    route_info: Dict[str, Any],
    start_city: str,
) -> List[Dict[str, Any]]:
    """
    Builds a day-wise itinerary using list processing pipelines:
    1. Filter & score attractions by user interests.
    2. Sort by interest priority and natural time-of-day slot.
    3. Partition into daily chunks without repeating attractions.
    4. Inject arrival transit on Day 1 and departure wrap-up on the final day.
    """
    frame = DESTINATIONS.get(destination)
    if not frame:
        return []

    interest_set = {i.strip().lower() for i in interests if i.strip()}
    raw_attractions: List[Dict[str, Any]] = frame["attractions"]

    # List processing step 1: map each attraction with an interest-relevance score
    scored_attractions = [
        {
            **attr,
            "priority": 2 if attr["category"].lower() in interest_set else 1,
        }
        for attr in raw_attractions
    ]

    # List processing step 2: sort by priority descending, then slot order
    ordered_attractions = sorted(
        scored_attractions,
        key=lambda a: (-a["priority"], SLOT_ORDER.get(a["slot"], 1)),
    )

    # List processing step 3: distribute attractions across days (max 2-3 per day)
    pool = list(ordered_attractions)
    dishes = frame["local_dishes"]
    itinerary: List[Dict[str, Any]] = []

    for day_num in range(1, days + 1):
        day_items: List[Dict[str, Any]] = []

        if day_num == 1:
            legs = route_info.get("legs", []) if route_info else []
            transit_desc = (
                " → ".join(
                    f"{leg['from']} to {leg['to']} ({leg['mode']}, {leg['hours']}h)"
                    for leg in legs
                )
                if legs
                else f"Travel from {start_city} to {destination}"
            )
            day_items.append({
                "slot": "Morning",
                "title": f"Arrival in {destination}",
                "category": "Transit",
                "details": transit_desc,
                "cost_per_person": 0,
                "duration_hrs": route_info.get("total_hours", 2) if route_info else 2,
            })

        # Pick up to 2 attractions for Day 1 or final day, up to 3 for middle days
        target_count = 2 if (day_num == 1 or day_num == days) else 3
        chosen = []
        used_slots = {item["slot"] for item in day_items}

        # First pass: pick attractions that fit unused slots
        remaining = []
        for attr in pool:
            if len(chosen) < target_count and attr["slot"] not in used_slots:
                chosen.append(attr)
                used_slots.add(attr["slot"])
            else:
                remaining.append(attr)
        pool = remaining

        # Second pass if we still need activities for this day
        while len(chosen) < target_count and pool:
            chosen.append(pool.pop(0))

        for attr in chosen:
            day_items.append({
                "slot": attr["slot"],
                "title": attr["name"],
                "category": attr["category"],
                "details": f"Explore {attr['name']} ({attr['duration_hrs']} hrs)",
                "cost_per_person": attr["cost"],
                "duration_hrs": attr["duration_hrs"],
            })

        # Add local culinary recommendation
        dish = dishes[(day_num - 1) % len(dishes)]
        if day_num == days and len(day_items) < 3:
            day_items.append({
                "slot": "Afternoon",
                "title": f"Local Food & Souvenirs ({dish})",
                "category": "Food",
                "details": f"Try {dish} and depart back to {start_city}.",
                "cost_per_person": 350,
                "duration_hrs": 2,
            })
        elif not any(item["category"] == "Food" for item in day_items):
            day_items.append({
                "slot": "Evening" if "Evening" not in used_slots else "Afternoon",
                "title": f"Taste Local Specialty: {dish}",
                "category": "Food",
                "details": f"Recommended regional dish in {destination}.",
                "cost_per_person": 300,
                "duration_hrs": 1.5,
            })

        # Sort day's items chronologically by slot
        day_items.sort(key=lambda item: SLOT_ORDER.get(item["slot"], 1))

        theme = (
            "Arrival & First Impressions"
            if day_num == 1
            else "Leisure, Shopping & Departure"
            if day_num == days
            else f"{destination} Highlights & Local Culture"
        )

        itinerary.append({
            "day": day_num,
            "theme": theme,
            "activities": day_items,
            "estimated_activity_cost": sum(a["cost_per_person"] for a in day_items),
        })

    return itinerary
