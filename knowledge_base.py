"""
Knowledge Representation: Destination & Route Knowledge Base.

Represents cities, destinations, attributes, attractions, and weighted
transport edges in a structured semantic network / frame-like representation.
"""

from typing import Dict, List, Any


# Destinations represented as semantic frames
DESTINATIONS: Dict[str, Dict[str, Any]] = {
    "Jaipur": {
        "name": "Jaipur",
        "region": "Rajasthan, India",
        "tagline": "The Pink City of Palaces & Forts",
        "climate": "Warm / Arid",
        "best_season": "Oct - Mar",
        "interests": ["Heritage", "Culture", "Shopping", "Food", "Photography"],
        "budget_tier": "Budget-Friendly",
        "daily_cost_base": {
            "stay": {"budget": 1200, "standard": 3000, "luxury": 8500},
            "food": {"budget": 600, "standard": 1400, "luxury": 3200},
        },
        "coords": {"x": 280, "y": 170},
        "attractions": [
            {"name": "Amber Fort", "category": "Heritage", "cost": 550, "duration_hrs": 3, "slot": "Morning"},
            {"name": "Hawa Mahal", "category": "Photography", "cost": 200, "duration_hrs": 1.5, "slot": "Morning"},
            {"name": "City Palace", "category": "Heritage", "cost": 700, "duration_hrs": 2.5, "slot": "Afternoon"},
            {"name": "Jantar Mantar", "category": "Culture", "cost": 200, "duration_hrs": 1.5, "slot": "Afternoon"},
            {"name": "Johari & Bapu Bazaar", "category": "Shopping", "cost": 500, "duration_hrs": 2.5, "slot": "Evening"},
            {"name": "Chokhi Dhani Cultural Dinner", "category": "Food", "cost": 900, "duration_hrs": 3, "slot": "Evening"},
            {"name": "Nahargarh Fort Sunset", "category": "Photography", "cost": 250, "duration_hrs": 2, "slot": "Evening"},
        ],
        "local_dishes": ["Dal Baati Churma", "Pyaaz Kachori", "Ghewar"],
        "tips": "Book Amber Fort tickets early morning to beat crowds and heat.",
    },
    "Udaipur": {
        "name": "Udaipur",
        "region": "Rajasthan, India",
        "tagline": "City of Lakes & Royal Romance",
        "climate": "Pleasant / Semi-Arid",
        "best_season": "Sep - Mar",
        "interests": ["Heritage", "Nature", "Relaxation", "Photography", "Culture"],
        "budget_tier": "Moderate",
        "daily_cost_base": {
            "stay": {"budget": 1500, "standard": 3800, "luxury": 10500},
            "food": {"budget": 650, "standard": 1600, "luxury": 3600},
        },
        "coords": {"x": 200, "y": 265},
        "attractions": [
            {"name": "City Palace Udaipur", "category": "Heritage", "cost": 600, "duration_hrs": 3, "slot": "Morning"},
            {"name": "Lake Pichola Boat Ride", "category": "Nature", "cost": 500, "duration_hrs": 1.5, "slot": "Evening"},
            {"name": "Jagdish Temple", "category": "Culture", "cost": 0, "duration_hrs": 1, "slot": "Morning"},
            {"name": "Saheliyon Ki Bari", "category": "Relaxation", "cost": 100, "duration_hrs": 1.5, "slot": "Afternoon"},
            {"name": "Fateh Sagar Lake Promenade", "category": "Relaxation", "cost": 150, "duration_hrs": 2, "slot": "Evening"},
            {"name": "Monsoon Palace (Sajjangarh)", "category": "Photography", "cost": 400, "duration_hrs": 2, "slot": "Evening"},
            {"name": "Bagore Ki Haveli Folk Show", "category": "Culture", "cost": 300, "duration_hrs": 2, "slot": "Evening"},
        ],
        "local_dishes": ["Mirchi Bada", "Gatte Ki Sabzi", "Mawa Kachori"],
        "tips": "Sunset boat rides on Lake Pichola offer the best view of Taj Lake Palace.",
    },
    "Goa": {
        "name": "Goa",
        "region": "Konkan Coast, India",
        "tagline": "Sun-Kissed Beaches & Coastal Vibe",
        "climate": "Tropical / Coastal",
        "best_season": "Nov - Feb",
        "interests": ["Beaches", "Nightlife", "Adventure", "Food", "Relaxation"],
        "budget_tier": "Moderate",
        "daily_cost_base": {
            "stay": {"budget": 1600, "standard": 4000, "luxury": 11000},
            "food": {"budget": 750, "standard": 1800, "luxury": 4000},
        },
        "coords": {"x": 195, "y": 430},
        "attractions": [
            {"name": "Baga & Calangute Beach", "category": "Beaches", "cost": 300, "duration_hrs": 3, "slot": "Morning"},
            {"name": "Fort Aguada", "category": "Heritage", "cost": 100, "duration_hrs": 1.5, "slot": "Afternoon"},
            {"name": "Dudhsagar Waterfalls Excursion", "category": "Adventure", "cost": 1500, "duration_hrs": 5, "slot": "Morning"},
            {"name": "Old Goa Churches (Basilica)", "category": "Culture", "cost": 100, "duration_hrs": 2, "slot": "Afternoon"},
            {"name": "Anjuna Flea Market & Shack", "category": "Shopping", "cost": 600, "duration_hrs": 2.5, "slot": "Evening"},
            {"name": "Palolem Sunset Kayaking", "category": "Adventure", "cost": 800, "duration_hrs": 2, "slot": "Evening"},
            {"name": "Tito's Lane / Beach Club", "category": "Nightlife", "cost": 1200, "duration_hrs": 3, "slot": "Evening"},
        ],
        "local_dishes": ["Goan Fish Curry", "Pork Vindaloo", "Bebinca"],
        "tips": "Renting a scooter is the easiest way to hop between North and South Goa beaches.",
    },
    "Manali": {
        "name": "Manali",
        "region": "Himachal Pradesh, India",
        "tagline": "Alpine Valleys, Snow Peaks & Adventure",
        "climate": "Cold / Mountain",
        "best_season": "Mar - Jun, Dec - Jan",
        "interests": ["Mountains", "Adventure", "Nature", "Photography", "Relaxation"],
        "budget_tier": "Budget-Friendly",
        "daily_cost_base": {
            "stay": {"budget": 1100, "standard": 2800, "luxury": 7800},
            "food": {"budget": 550, "standard": 1300, "luxury": 2800},
        },
        "coords": {"x": 320, "y": 55},
        "attractions": [
            {"name": "Solang Valley Paragliding", "category": "Adventure", "cost": 1800, "duration_hrs": 4, "slot": "Morning"},
            {"name": "Hadimba Devi Temple", "category": "Culture", "cost": 50, "duration_hrs": 1.5, "slot": "Morning"},
            {"name": "Rohtang / Atal Tunnel Drive", "category": "Mountains", "cost": 1200, "duration_hrs": 4, "slot": "Afternoon"},
            {"name": "Old Manali Cafe Trail", "category": "Food", "cost": 600, "duration_hrs": 2.5, "slot": "Evening"},
            {"name": "Jogini Waterfall Trek", "category": "Nature", "cost": 200, "duration_hrs": 3, "slot": "Afternoon"},
            {"name": "Mall Road Evening Stroll", "category": "Shopping", "cost": 400, "duration_hrs": 2, "slot": "Evening"},
        ],
        "local_dishes": ["Siddu", "Himachali Dham", "Trout Fish"],
        "tips": "Carry layered woolens even in summer; Solang Valley winds get chilly.",
    },
    "Rishikesh": {
        "name": "Rishikesh",
        "region": "Uttarakhand, India",
        "tagline": "Yoga Capital & Himalayan River Rapids",
        "climate": "Pleasant / Foothills",
        "best_season": "Feb - May, Sep - Nov",
        "interests": ["Adventure", "Nature", "Wellness", "Culture", "Relaxation"],
        "budget_tier": "Budget-Friendly",
        "daily_cost_base": {
            "stay": {"budget": 900, "standard": 2400, "luxury": 7000},
            "food": {"budget": 500, "standard": 1100, "luxury": 2500},
        },
        "coords": {"x": 370, "y": 100},
        "attractions": [
            {"name": "Ganga White Water Rafting", "category": "Adventure", "cost": 1200, "duration_hrs": 3.5, "slot": "Morning"},
            {"name": "Laxman Jhula & Ram Jhula", "category": "Culture", "cost": 0, "duration_hrs": 2, "slot": "Afternoon"},
            {"name": "Triveni Ghat Ganga Aarti", "category": "Culture", "cost": 0, "duration_hrs": 1.5, "slot": "Evening"},
            {"name": "Beatles Ashram", "category": "Photography", "cost": 150, "duration_hrs": 2, "slot": "Afternoon"},
            {"name": "Sunrise Yoga & Meditation", "category": "Wellness", "cost": 400, "duration_hrs": 1.5, "slot": "Morning"},
            {"name": "Neer Garh Waterfall", "category": "Nature", "cost": 100, "duration_hrs": 2.5, "slot": "Morning"},
        ],
        "local_dishes": ["Aloo Poori", "Ayurvedic Herbal Tea", "Chole Bhature"],
        "tips": "Book 16km Shivpuri rafting in the morning for calmer weather.",
    },
    "Munnar": {
        "name": "Munnar",
        "region": "Kerala, India",
        "tagline": "Misty Tea Gardens & Western Ghats",
        "climate": "Cool / Misty",
        "best_season": "Sep - Mar",
        "interests": ["Nature", "Mountains", "Relaxation", "Photography", "Wellness"],
        "budget_tier": "Moderate",
        "daily_cost_base": {
            "stay": {"budget": 1400, "standard": 3400, "luxury": 9200},
            "food": {"budget": 550, "standard": 1350, "luxury": 3000},
        },
        "coords": {"x": 295, "y": 525},
        "attractions": [
            {"name": "Eravikulam National Park", "category": "Nature", "cost": 450, "duration_hrs": 3, "slot": "Morning"},
            {"name": "Tea Museum & Estate Walk", "category": "Culture", "cost": 250, "duration_hrs": 2, "slot": "Morning"},
            {"name": "Mattupetty Dam & Boating", "category": "Relaxation", "cost": 350, "duration_hrs": 2, "slot": "Afternoon"},
            {"name": "Top Station Viewpoint", "category": "Photography", "cost": 150, "duration_hrs": 2.5, "slot": "Afternoon"},
            {"name": "Attukad Waterfalls", "category": "Nature", "cost": 100, "duration_hrs": 1.5, "slot": "Evening"},
            {"name": "Kathakali Cultural Show", "category": "Culture", "cost": 350, "duration_hrs": 1.5, "slot": "Evening"},
        ],
        "local_dishes": ["Appam with Stew", "Kerala Parotta", "Cardamom Tea"],
        "tips": "Visit Top Station early before afternoon mist rolls over the valley.",
    },
    "Varanasi": {
        "name": "Varanasi",
        "region": "Uttar Pradesh, India",
        "tagline": "Ancient Ghats, Spirituality & Heritage",
        "climate": "Warm / Subtropical",
        "best_season": "Oct - Mar",
        "interests": ["Culture", "Heritage", "Food", "Photography", "Wellness"],
        "budget_tier": "Budget-Friendly",
        "daily_cost_base": {
            "stay": {"budget": 1000, "standard": 2700, "luxury": 7500},
            "food": {"budget": 450, "standard": 1100, "luxury": 2600},
        },
        "coords": {"x": 495, "y": 210},
        "attractions": [
            {"name": "Sunrise Boat Ride on Ganges", "category": "Photography", "cost": 400, "duration_hrs": 2, "slot": "Morning"},
            {"name": "Kashi Vishwanath Temple", "category": "Culture", "cost": 0, "duration_hrs": 2, "slot": "Morning"},
            {"name": "Sarnath Buddhist Stupa", "category": "Heritage", "cost": 250, "duration_hrs": 3, "slot": "Afternoon"},
            {"name": "Dashashwamedh Ghat Aarti", "category": "Culture", "cost": 0, "duration_hrs": 1.5, "slot": "Evening"},
            {"name": "Old City Street Food Walk", "category": "Food", "cost": 500, "duration_hrs": 2, "slot": "Evening"},
        ],
        "local_dishes": ["Kachori Sabzi", "Banarasi Paan", "Malaiyo"],
        "tips": "Hire a wooden rowboat at Assi Ghat at 5:30 AM for sunrise.",
    },
    "Andaman": {
        "name": "Andaman",
        "region": "Andaman & Nicobar Islands",
        "tagline": "Turquoise Lagoons & Coral Reefs",
        "climate": "Tropical Island",
        "best_season": "Nov - Apr",
        "interests": ["Beaches", "Adventure", "Nature", "Relaxation", "Photography"],
        "budget_tier": "Premium",
        "daily_cost_base": {
            "stay": {"budget": 2200, "standard": 5200, "luxury": 14000},
            "food": {"budget": 800, "standard": 1900, "luxury": 4200},
        },
        "coords": {"x": 650, "y": 480},
        "attractions": [
            {"name": "Radhanagar Beach (Havelock)", "category": "Beaches", "cost": 200, "duration_hrs": 3, "slot": "Evening"},
            {"name": "Scuba Diving at Elephant Beach", "category": "Adventure", "cost": 3500, "duration_hrs": 3.5, "slot": "Morning"},
            {"name": "Cellular Jail Light & Sound", "category": "Heritage", "cost": 300, "duration_hrs": 2, "slot": "Evening"},
            {"name": "Ross Island Heritage Walk", "category": "Heritage", "cost": 500, "duration_hrs": 2.5, "slot": "Afternoon"},
            {"name": "Neil Island Natural Bridge", "category": "Nature", "cost": 300, "duration_hrs": 2, "slot": "Afternoon"},
        ],
        "local_dishes": ["Grilled Lobster", "Coconut Prawn Curry", "Fish Tikka"],
        "tips": "Pre-book Makruzz ferry tickets between Port Blair and Havelock.",
    },
}


# Hub cities (including starting cities that may also be transit hubs)
CITY_COORDS: Dict[str, Dict[str, int]] = {
    "Delhi": {"x": 335, "y": 135},
    "Mumbai": {"x": 165, "y": 330},
    "Bengaluru": {"x": 295, "y": 445},
    "Chennai": {"x": 390, "y": 445},
    "Kolkata": {"x": 580, "y": 265},
    "Hyderabad": {"x": 325, "y": 360},
    "Pune": {"x": 195, "y": 350},
    "Ahmedabad": {"x": 165, "y": 245},
    "Kochi": {"x": 255, "y": 515},
    **{k: v["coords"] for k, v in DESTINATIONS.items()},
}

# Real geographic coordinates (latitude, longitude) for OpenStreetMap / Leaflet
CITY_GEO: Dict[str, Dict[str, float]] = {
    "Delhi": {"lat": 28.6139, "lng": 77.2090},
    "Mumbai": {"lat": 19.0760, "lng": 72.8777},
    "Bengaluru": {"lat": 12.9716, "lng": 77.5946},
    "Chennai": {"lat": 13.0827, "lng": 80.2707},
    "Kolkata": {"lat": 22.5726, "lng": 88.3639},
    "Hyderabad": {"lat": 17.3850, "lng": 78.4867},
    "Pune": {"lat": 18.5204, "lng": 73.8567},
    "Ahmedabad": {"lat": 23.0225, "lng": 72.5714},
    "Kochi": {"lat": 9.9312, "lng": 76.2673},
    "Jaipur": {"lat": 26.9124, "lng": 75.7873},
    "Udaipur": {"lat": 24.5854, "lng": 73.7125},
    "Goa": {"lat": 15.2993, "lng": 74.1240},
    "Manali": {"lat": 32.2432, "lng": 77.1892},
    "Rishikesh": {"lat": 30.0869, "lng": 78.2676},
    "Munnar": {"lat": 10.0889, "lng": 77.0595},
    "Varanasi": {"lat": 25.3176, "lng": 82.9739},
    "Andaman": {"lat": 11.6234, "lng": 92.7265},
}

STARTING_CITIES: List[str] = [
    "Delhi",
    "Mumbai",
    "Bengaluru",
    "Chennai",
    "Kolkata",
    "Hyderabad",
    "Pune",
    "Ahmedabad",
    "Jaipur",
    "Kochi",
]


# Undirected weighted graph of travel routes between cities
# Each edge: (city_a, city_b, distance_km, travel_hours, cost_inr, mode)
RAW_ROUTES = [
    ("Delhi", "Jaipur", 280, 5.0, 900, "Train / Road"),
    ("Delhi", "Rishikesh", 240, 5.5, 800, "Bus / Train"),
    ("Delhi", "Manali", 530, 11.0, 1500, "Volvo Bus"),
    ("Delhi", "Varanasi", 820, 8.0, 1800, "Vande Bharat / Flight"),
    ("Delhi", "Udaipur", 660, 1.5, 4200, "Flight / Train"),
    ("Delhi", "Mumbai", 1400, 2.2, 5200, "Flight"),
    ("Delhi", "Goa", 1850, 2.5, 5800, "Flight"),
    ("Delhi", "Bengaluru", 2150, 2.8, 6200, "Flight"),
    ("Delhi", "Kolkata", 1500, 2.2, 5000, "Flight"),
    ("Jaipur", "Udaipur", 395, 6.5, 1100, "Train / Cab"),
    ("Jaipur", "Ahmedabad", 660, 9.0, 1400, "Train"),
    ("Jaipur", "Mumbai", 1150, 1.8, 4600, "Flight"),
    ("Udaipur", "Ahmedabad", 260, 4.5, 750, "Bus / Train"),
    ("Udaipur", "Mumbai", 760, 1.5, 4300, "Flight"),
    ("Ahmedabad", "Mumbai", 525, 6.5, 1200, "Vande Bharat"),
    ("Mumbai", "Pune", 150, 3.0, 450, "Expressway / Train"),
    ("Mumbai", "Goa", 585, 1.2, 3600, "Flight / Konkan Rail"),
    ("Mumbai", "Bengaluru", 980, 1.8, 4400, "Flight"),
    ("Mumbai", "Hyderabad", 710, 1.4, 3900, "Flight"),
    ("Mumbai", "Kochi", 1350, 2.0, 4800, "Flight"),
    ("Pune", "Goa", 450, 8.5, 1200, "Sleeper Bus / Train"),
    ("Pune", "Hyderabad", 560, 8.5, 1300, "Train / Bus"),
    ("Pune", "Bengaluru", 840, 1.5, 4100, "Flight"),
    ("Goa", "Bengaluru", 560, 1.2, 3500, "Flight / Bus"),
    ("Goa", "Kochi", 750, 1.4, 3900, "Flight / Train"),
    ("Bengaluru", "Hyderabad", 570, 1.2, 3400, "Flight / Train"),
    ("Bengaluru", "Chennai", 345, 5.0, 950, "Shatabdi / Bus"),
    ("Bengaluru", "Kochi", 550, 1.2, 3300, "Flight / Train"),
    ("Bengaluru", "Munnar", 475, 9.5, 1500, "Overnight Bus"),
    ("Kochi", "Munnar", 130, 4.0, 600, "Scenic Cab / Bus"),
    ("Chennai", "Munnar", 580, 9.5, 1600, "Train + Cab"),
    ("Chennai", "Hyderabad", 630, 1.3, 3500, "Flight"),
    ("Chennai", "Kolkata", 1660, 2.3, 5200, "Flight"),
    ("Chennai", "Andaman", 1370, 2.2, 6500, "Flight"),
    ("Kolkata", "Andaman", 1300, 2.2, 6300, "Flight"),
    ("Kolkata", "Varanasi", 680, 9.0, 1400, "Train / Flight"),
    ("Hyderabad", "Varanasi", 1250, 2.0, 4900, "Flight"),
    ("Rishikesh", "Manali", 480, 11.5, 1400, "Mountain Bus"),
    ("Varanasi", "Jaipur", 840, 12.0, 1700, "Train"),
]


def build_route_graph() -> Dict[str, List[Dict[str, Any]]]:
    """Builds an adjacency list representation of the travel network."""
    graph: Dict[str, List[Dict[str, Any]]] = {}
    for city_a, city_b, distance, hours, cost, mode in RAW_ROUTES:
        graph.setdefault(city_a, []).append({
            "to": city_b,
            "distance_km": distance,
            "hours": hours,
            "cost": cost,
            "mode": mode,
        })
        graph.setdefault(city_b, []).append({
            "to": city_a,
            "distance_km": distance,
            "hours": hours,
            "cost": cost,
            "mode": mode,
        })
    return graph


ROUTE_GRAPH = build_route_graph()

ALL_INTERESTS: List[str] = sorted({
    interest
    for dest in DESTINATIONS.values()
    for interest in dest["interests"]
})
