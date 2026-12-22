"""
Search Techniques: BFS, DFS, and Shortest-Cost Graph Search.

Explores routes between starting city and destination in ROUTE_GRAPH,
returning both the route legs and the step-by-step traversal order
so the UI can visualize how BFS and DFS explore the network.
"""

from collections import deque
import heapq
from typing import Any, Dict, List, Optional, Tuple

from knowledge_base import CITY_COORDS, CITY_GEO, ROUTE_GRAPH


def _summarize_path(path: List[str]) -> Dict[str, Any]:
    """Computes legs, total distance, total hours, and per-person fare for a path."""
    legs = []
    total_km = 0
    total_hours = 0.0
    total_cost = 0

    for idx in range(len(path) - 1):
        u, v = path[idx], path[idx + 1]
        edge = next((e for e in ROUTE_GRAPH.get(u, []) if e["to"] == v), None)
        if not edge:
            continue
        legs.append({
            "from": u,
            "to": v,
            "distance_km": edge["distance_km"],
            "hours": edge["hours"],
            "cost": edge["cost"],
            "mode": edge["mode"],
        })
        total_km += edge["distance_km"]
        total_hours += edge["hours"]
        total_cost += edge["cost"]

    return {
        "path": path,
        "stops": max(0, len(path) - 2),
        "legs": legs,
        "total_distance_km": total_km,
        "total_hours": round(total_hours, 1),
        "cost_per_person": total_cost,
    }


def bfs_route(start: str, goal: str) -> Dict[str, Any]:
    """
    Breadth-First Search (BFS): finds the route with the fewest stops/hops
    and records the exact node visit order.
    """
    if start not in ROUTE_GRAPH or goal not in ROUTE_GRAPH:
        return {"found": False, "algorithm": "BFS", "visited_order": [], "route": None}

    queue = deque([[start]])
    visited = {start}
    visited_order: List[str] = []

    while queue:
        path = queue.popleft()
        node = path[-1]
        visited_order.append(node)

        if node == goal:
            summary = _summarize_path(path)
            return {
                "found": True,
                "algorithm": "BFS (Fewest Hops)",
                "visited_order": visited_order,
                "nodes_explored": len(visited_order),
                "route": summary,
            }

        for edge in ROUTE_GRAPH.get(node, []):
            neighbor = edge["to"]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(path + [neighbor])

    return {
        "found": False,
        "algorithm": "BFS (Fewest Hops)",
        "visited_order": visited_order,
        "nodes_explored": len(visited_order),
        "route": None,
    }


def dfs_routes(start: str, goal: str, max_depth: int = 5, max_paths: int = 4) -> Dict[str, Any]:
    """
    Depth-First Search (DFS): explores multi-city / scenic alternative routes
    between start and goal up to `max_depth` hops, recording traversal order.
    """
    if start not in ROUTE_GRAPH or goal not in ROUTE_GRAPH:
        return {"found": False, "algorithm": "DFS", "visited_order": [], "routes": []}

    visited_order: List[str] = []
    discovered_paths: List[List[str]] = []

    def _dfs(current: str, path: List[str], seen: set) -> None:
        visited_order.append(current)
        if current == goal:
            discovered_paths.append(list(path))
            return
        if len(path) - 1 >= max_depth:
            return
        # Sort neighbors deterministically by distance so exploration is clean
        neighbors = sorted(ROUTE_GRAPH.get(current, []), key=lambda e: e["distance_km"])
        for edge in neighbors:
            nxt = edge["to"]
            if nxt not in seen and len(discovered_paths) < max_paths * 2:
                seen.add(nxt)
                path.append(nxt)
                _dfs(nxt, path, seen)
                path.pop()
                seen.remove(nxt)

    _dfs(start, [start], {start})
    summarized = [_summarize_path(p) for p in discovered_paths]
    summarized.sort(key=lambda r: (r["stops"], r["total_distance_km"]))

    return {
        "found": len(summarized) > 0,
        "algorithm": "DFS (Route Exploration)",
        "visited_order": visited_order,
        "nodes_explored": len(visited_order),
        "routes": summarized[:max_paths],
    }


def cheapest_route(start: str, goal: str) -> Dict[str, Any]:
    """
    Uniform-Cost / Dijkstra Search: finds the lowest-fare route in the graph.
    """
    if start not in ROUTE_GRAPH or goal not in ROUTE_GRAPH:
        return {"found": False, "algorithm": "Lowest-Cost Search", "route": None}

    heap: List[Tuple[int, List[str]]] = [(0, [start])]
    best_cost: Dict[str, int] = {start: 0}
    visited_order: List[str] = []

    while heap:
        cost_so_far, path = heapq.heappop(heap)
        node = path[-1]
        if node in visited_order:
            continue
        visited_order.append(node)

        if node == goal:
            return {
                "found": True,
                "algorithm": "Lowest-Cost Search",
                "visited_order": visited_order,
                "nodes_explored": len(visited_order),
                "route": _summarize_path(path),
            }

        for edge in ROUTE_GRAPH.get(node, []):
            nxt = edge["to"]
            new_cost = cost_so_far + edge["cost"]
            if new_cost < best_cost.get(nxt, float("inf")):
                best_cost[nxt] = new_cost
                heapq.heappush(heap, (new_cost, path + [nxt]))

    return {"found": False, "algorithm": "Lowest-Cost Search", "route": None}


def get_graph_snapshot() -> Dict[str, Any]:
    """Returns nodes with SVG + geographic coordinates and unique edges for UI visualization."""
    nodes = [
        {
            "id": city,
            "x": coords["x"],
            "y": coords["y"],
            "lat": CITY_GEO.get(city, {}).get("lat"),
            "lng": CITY_GEO.get(city, {}).get("lng"),
        }
        for city, coords in CITY_COORDS.items()
    ]
    seen_edges = set()
    edges = []
    for u, adj in ROUTE_GRAPH.items():
        for edge in adj:
            v = edge["to"]
            key = tuple(sorted((u, v)))
            if key not in seen_edges:
                seen_edges.add(key)
                edges.append({
                    "from": u,
                    "to": v,
                    "distance_km": edge["distance_km"],
                    "hours": edge["hours"],
                    "cost": edge["cost"],
                    "mode": edge["mode"],
                })
    return {"nodes": nodes, "edges": edges}
