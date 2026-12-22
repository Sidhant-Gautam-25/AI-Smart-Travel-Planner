"""
AI Smart Travel Planner - Main Application Server.

Serves the web interface and provides REST API endpoints for destination
recommendations, BFS/DFS route search, list-processed itineraries, budget
estimation, travel chatbot, authentication, and per-user trip persistence.
"""

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
import threading
import time
import urllib.parse
import webbrowser

from auth import (
    RateLimiter,
    build_clear_cookie,
    build_session_cookie,
    force_https_enabled,
    generate_token,
    hash_password,
    hash_token,
    load_dotenv,
    normalize_email,
    parse_cookies,
    secure_cookies_enabled,
    session_ttl_seconds,
    validate_email,
    validate_name,
    validate_password,
    verify_password,
)
from budget_estimator import estimate_budget
from chatbot import answer_travel_question
from geo_service import geocode_city
from itinerary_planner import generate_itinerary
from knowledge_base import ALL_INTERESTS, CITY_GEO, DESTINATIONS, STARTING_CITIES
from route_search import bfs_route, cheapest_route, dfs_routes, get_graph_snapshot
from rules_engine import infer_trip_pace, recommend_destinations
from storage import (
    consume_password_reset,
    create_password_reset,
    create_session,
    create_user,
    delete_session_by_token_hash,
    delete_trip,
    delete_user_and_data,
    get_session_by_token_hash,
    get_user_by_email_for_auth,
    init_db,
    list_trips,
    load_trip,
    save_trip,
)


load_dotenv()
init_db()

STATIC_DIR = Path(__file__).parent / "static"
SESSION_COOKIE_NAME = "travel_session"
AUTH_RATE_LIMITER = RateLimiter()

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}


def build_full_trip_plan(payload: dict) -> dict:
    """Orchestrates all AI modules to generate a complete personalized trip plan."""
    start_city = str(payload.get("start_city", "")).strip()
    if start_city not in STARTING_CITIES:
        raise ValueError("Please select a valid starting city from the list.")

    try:
        budget = float(payload.get("budget", 0))
    except (TypeError, ValueError):
        raise ValueError("Please enter a valid numeric budget.")
    if budget < 1000 or budget > 10_000_000:
        raise ValueError("Budget must be between ₹1,000 and ₹1,00,00,000.")

    try:
        days = int(payload.get("days", 0))
        travellers = int(payload.get("travellers", 0))
    except (TypeError, ValueError):
        raise ValueError("Days and travellers must be valid whole numbers.")
    if days < 1 or days > 14:
        raise ValueError("Days must be between 1 and 14.")
    if travellers < 1 or travellers > 20:
        raise ValueError("Travellers must be between 1 and 20.")

    interests = payload.get("interests", [])
    if not isinstance(interests, list) or len(interests) < 1 or len(interests) > 3:
        raise ValueError("Please select between 1 and 3 interests.")
    interests = [i for i in interests if i in ALL_INTERESTS]
    if not interests:
        raise ValueError("Please select valid interests.")

    preferred = str(payload.get("preferred_destination", "")).strip()

    recommendations = recommend_destinations(
        start_city=start_city,
        budget=budget,
        days=days,
        travellers=travellers,
        interests=interests,
        preferred_destination=preferred,
    )

    if not recommendations:
        raise ValueError("No suitable destinations found for the selected starting city.")

    selected_dest = (
        preferred
        if preferred and any(r["name"].lower() == preferred.lower() for r in recommendations)
        else recommendations[0]["name"]
    )
    selected_dest = next(r["name"] for r in recommendations if r["name"].lower() == selected_dest.lower())

    bfs_res = bfs_route(start_city, selected_dest)
    dfs_res = dfs_routes(start_city, selected_dest)
    cheap_res = cheapest_route(start_city, selected_dest)

    primary_route = bfs_res.get("route") or {"legs": [], "cost_per_person": 2500, "total_hours": 3}

    itinerary = generate_itinerary(
        destination=selected_dest,
        days=days,
        interests=interests,
        route_info=primary_route,
        start_city=start_city,
    )

    budget_summary = estimate_budget(
        destination=selected_dest,
        days=days,
        travellers=travellers,
        user_budget=budget,
        route_cost_per_person=primary_route.get("cost_per_person", 2500),
        itinerary=itinerary,
    )

    dest_frame = DESTINATIONS[selected_dest]

    return {
        "start_city": start_city,
        "destination": selected_dest,
        "destination_info": {
            "name": selected_dest,
            "region": dest_frame["region"],
            "tagline": dest_frame["tagline"],
            "climate": dest_frame["climate"],
            "best_season": dest_frame["best_season"],
            "local_dishes": dest_frame["local_dishes"],
            "tips": dest_frame["tips"],
        },
        "days": days,
        "travellers": travellers,
        "pace": infer_trip_pace(days),
        "interests": interests,
        "recommendations": recommendations[:5],
        "bfs": bfs_res,
        "bfs_route": primary_route,
        "route_coords": [
            {"city": c, **CITY_GEO[c]}
            for c in primary_route.get("path", [])
            if c in CITY_GEO
        ],
        "dfs": dfs_res,
        "cheapest": cheap_res,
        "graph": get_graph_snapshot(),
        "itinerary": itinerary,
        "budget": budget_summary,
    }


class TravelPlannerHandler(BaseHTTPRequestHandler):
    """HTTP handler serving static assets and JSON API endpoints."""

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass  # Keep console output clean and never log sensitive payloads

    def _client_ip(self) -> str:
        forwarded = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        if forwarded:
            return forwarded
        return self.client_address[0] if self.client_address else "unknown"

    def _is_https_request(self) -> bool:
        proto = self.headers.get("X-Forwarded-Proto", "").lower()
        if proto == "https":
            return True
        return getattr(self.connection, "getpeercert", None) is not None

    def _enforce_https_if_required(self) -> bool:
        if not force_https_enabled() or self._is_https_request():
            return True
        host = self.headers.get("Host", "")
        if self.command == "GET" and host:
            self.send_response(HTTPStatus.MOVED_PERMANENTLY)
            self.send_header("Location", f"https://{host}{self.path}")
            self.end_headers()
            return False
        self._send_json({"error": "HTTPS is required in production."}, HTTPStatus.FORBIDDEN)
        return False

    def _send_security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        if force_https_enabled():
            self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")

    def _send_json(
        self,
        data: dict,
        status: int = HTTPStatus.OK,
        extra_headers: dict = None,
    ) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._send_security_headers()
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self, max_bytes: int = 1_048_576) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        if length > max_bytes:
            raise ValueError("Payload too large")
        raw = self.rfile.read(length).decode("utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def _current_session(self) -> tuple:
        """Returns (session_dict_or_None, raw_session_token_or_None)."""
        cookies = parse_cookies(self.headers.get("Cookie"))
        raw_token = cookies.get(SESSION_COOKIE_NAME)
        if not raw_token:
            return None, None
        session = get_session_by_token_hash(hash_token(raw_token))
        return session, raw_token

    def _require_auth(self, check_csrf: bool = False) -> tuple:
        session, raw_token = self._current_session()
        if not session:
            self._send_json({"error": "Authentication required."}, HTTPStatus.UNAUTHORIZED)
            return None, None
        if check_csrf:
            header_csrf = self.headers.get("X-CSRF-Token", "")
            if not header_csrf or not hmac.compare_digest(header_csrf, session["csrf_token"]):
                self._send_json({"error": "Invalid or missing CSRF token."}, HTTPStatus.FORBIDDEN)
                return None, None
        return session, raw_token

    def _check_rate_limit(self, scope: str, max_requests: int = 10, window_seconds: int = 60) -> bool:
        key = f"{scope}:{self._client_ip()}"
        allowed, retry_after = AUTH_RATE_LIMITER.check(key, max_requests, window_seconds)
        if not allowed:
            self._send_json(
                {"error": "Too many attempts. Please wait a moment and try again."},
                HTTPStatus.TOO_MANY_REQUESTS,
                extra_headers={"Retry-After": str(retry_after)},
            )
            return False
        return True

    def _issue_session(self, user: dict) -> tuple:
        raw_token = generate_token(32)
        csrf_token = generate_token(24)
        ttl = session_ttl_seconds()
        expires_at = int(time.time()) + ttl
        create_session(
            user_id=user["id"],
            token_hash=hash_token(raw_token),
            csrf_token=csrf_token,
            expires_at=expires_at,
        )
        cookie_str = build_session_cookie(
            SESSION_COOKIE_NAME,
            raw_token,
            max_age=ttl,
            secure=secure_cookies_enabled(),
        )
        return csrf_token, cookie_str

    def do_GET(self) -> None:  # noqa: N802
        if not self._enforce_https_if_required():
            return

        path = self.path.split("?")[0]

        if path == "/api/auth/me":
            session, _ = self._current_session()
            if not session:
                self._send_json({"authenticated": False, "user": None, "csrf_token": None})
                return
            self._send_json({
                "authenticated": True,
                "user": {
                    "id": session["user_id"],
                    "email": session["email"],
                    "name": session["name"],
                },
                "csrf_token": session["csrf_token"],
            })
            return

        if path == "/api/metadata":
            self._send_json({
                "starting_cities": STARTING_CITIES,
                "destinations": sorted(DESTINATIONS.keys()),
                "interests": ALL_INTERESTS,
                "graph": get_graph_snapshot(),
            })
            return

        if path == "/api/geocode":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            city = qs.get("city", [""])[0]
            geo = geocode_city(city)
            if not geo:
                self._send_json({"error": "City not found"}, HTTPStatus.NOT_FOUND)
                return
            self._send_json(geo)
            return

        if path == "/api/trips":
            session, _ = self._require_auth(check_csrf=False)
            if not session:
                return
            self._send_json({"trips": list_trips(session["user_id"])})
            return

        if path.startswith("/api/trips/"):
            session, _ = self._require_auth(check_csrf=False)
            if not session:
                return
            trip_id = path.split("/api/trips/", 1)[1].strip("/")
            record = load_trip(trip_id, session["user_id"])
            if not record:
                self._send_json({"error": "Trip not found"}, HTTPStatus.NOT_FOUND)
                return
            self._send_json(record)
            return

        # Serve static frontend
        target = "index.html" if path in ("/", "/login", "/signup", "/reset-password") else path.lstrip("/")
        file_path = (STATIC_DIR / target).resolve()
        if not str(file_path).startswith(str(STATIC_DIR.resolve())) or not file_path.is_file():
            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return

        mime = MIME_TYPES.get(file_path.suffix, "application/octet-stream")
        content = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:  # noqa: N802
        if not self._enforce_https_if_required():
            return

        path = self.path.split("?")[0]
        try:
            payload = self._read_json_body()
        except ValueError as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return
        except Exception:
            self._send_json({"error": "Invalid JSON body"}, HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/auth/signup":
            if not self._check_rate_limit("signup", max_requests=8, window_seconds=60):
                return
            email = normalize_email(payload.get("email", ""))
            password = payload.get("password", "")
            name = validate_name(payload.get("name", ""))

            email_err = validate_email(email)
            if email_err:
                self._send_json({"error": email_err}, HTTPStatus.BAD_REQUEST)
                return
            pw_err = validate_password(password)
            if pw_err:
                self._send_json({"error": pw_err}, HTTPStatus.BAD_REQUEST)
                return

            pw_hash = hash_password(password)
            user = create_user(email=email, name=name or email.split("@")[0], password_hash=pw_hash)
            if not user:
                # Generic message to prevent email enumeration
                self._send_json(
                    {"error": "Unable to create account with these details. Please check your input or log in."},
                    HTTPStatus.BAD_REQUEST,
                )
                return

            csrf_token, cookie_str = self._issue_session(user)
            self._send_json(
                {
                    "user": {"id": user["id"], "email": user["email"], "name": user["name"]},
                    "csrf_token": csrf_token,
                },
                status=HTTPStatus.CREATED,
                extra_headers={"Set-Cookie": cookie_str},
            )
            return

        if path == "/api/auth/login":
            if not self._check_rate_limit("login", max_requests=8, window_seconds=60):
                return
            email = normalize_email(payload.get("email", ""))
            password = payload.get("password", "")

            if not email or not isinstance(password, str) or not password:
                self._send_json({"error": "Invalid email or password."}, HTTPStatus.UNAUTHORIZED)
                return

            user = get_user_by_email_for_auth(email)
            if not user or not verify_password(password, user["password_hash"]):
                self._send_json({"error": "Invalid email or password."}, HTTPStatus.UNAUTHORIZED)
                return

            csrf_token, cookie_str = self._issue_session(user)
            self._send_json(
                {
                    "user": {"id": user["id"], "email": user["email"], "name": user["name"]},
                    "csrf_token": csrf_token,
                },
                extra_headers={"Set-Cookie": cookie_str},
            )
            return

        if path == "/api/auth/logout":
            session, raw_token = self._require_auth(check_csrf=True)
            if not session:
                return
            if raw_token:
                delete_session_by_token_hash(hash_token(raw_token))
            clear_cookie = build_clear_cookie(SESSION_COOKIE_NAME, secure=secure_cookies_enabled())
            self._send_json({"ok": True}, extra_headers={"Set-Cookie": clear_cookie})
            return

        if path == "/api/auth/forgot-password":
            if not self._check_rate_limit("forgot", max_requests=5, window_seconds=60):
                return
            email = normalize_email(payload.get("email", ""))
            if not validate_email(email):
                user = get_user_by_email_for_auth(email)
                if user:
                    reset_token = generate_token(24)
                    create_password_reset(
                        user_id=user["id"],
                        token_hash=hash_token(reset_token),
                        expires_at=int(time.time()) + 1800,
                    )
                    if os.environ.get("APP_ENV", "development").lower() != "production":
                        print(f"[DEV PASSWORD RESET] token for {email}: {reset_token}")
            self._send_json({
                "message": "If an account with that email exists, password reset instructions have been issued."
            })
            return

        if path == "/api/auth/reset-password":
            if not self._check_rate_limit("reset", max_requests=8, window_seconds=60):
                return
            token = str(payload.get("token", "")).strip()
            new_password = payload.get("password", "")
            pw_err = validate_password(new_password)
            if not token or pw_err:
                self._send_json(
                    {"error": pw_err or "A valid reset token is required."},
                    HTTPStatus.BAD_REQUEST,
                )
                return
            ok = consume_password_reset(hash_token(token), hash_password(new_password))
            if not ok:
                self._send_json({"error": "Invalid or expired reset token."}, HTTPStatus.BAD_REQUEST)
                return
            self._send_json({"ok": True, "message": "Password updated. You can now log in."})
            return

        if path == "/api/auth/delete-account":
            session, _ = self._require_auth(check_csrf=True)
            if not session:
                return
            password = payload.get("password", "")
            user = get_user_by_email_for_auth(session["email"])
            if not user or not verify_password(password, user["password_hash"]):
                self._send_json({"error": "Incorrect password."}, HTTPStatus.UNAUTHORIZED)
                return
            delete_user_and_data(session["user_id"])
            clear_cookie = build_clear_cookie(SESSION_COOKIE_NAME, secure=secure_cookies_enabled())
            self._send_json({"ok": True}, extra_headers={"Set-Cookie": clear_cookie})
            return

        if path == "/api/plan":
            try:
                plan = build_full_trip_plan(payload)
                self._send_json(plan)
            except Exception as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/routes":
            start = payload.get("start_city", "Delhi")
            goal = payload.get("destination", "Jaipur")
            bfs_res = bfs_route(start, goal)
            dfs_res = dfs_routes(start, goal)
            cheap_res = cheapest_route(start, goal)
            self._send_json({
                "start_city": start,
                "destination": goal,
                "bfs": bfs_res,
                "dfs": dfs_res,
                "cheapest": cheap_res,
            })
            return

        if path == "/api/chat":
            res = answer_travel_question(
                message=str(payload.get("message", ""))[:500],
                trip_context=payload.get("trip_context"),
            )
            self._send_json(res)
            return

        if path == "/api/trips":
            session, _ = self._require_auth(check_csrf=True)
            if not session:
                return
            trip_data = payload.get("trip")
            if not isinstance(trip_data, dict) or not trip_data.get("destination"):
                self._send_json({"error": "Missing or invalid trip data"}, HTTPStatus.BAD_REQUEST)
                return
            meta = save_trip(trip_data, user_id=session["user_id"], title=str(payload.get("title", "")))
            self._send_json({"saved": meta}, HTTPStatus.CREATED)
            return

        if path == "/api/trips/import":
            session, _ = self._require_auth(check_csrf=True)
            if not session:
                return
            trips_list = payload.get("trips")
            if not isinstance(trips_list, list):
                self._send_json({"error": "Invalid import payload"}, HTTPStatus.BAD_REQUEST)
                return
            imported = 0
            for item in trips_list[:50]:
                if isinstance(item, dict):
                    trip_obj = item.get("trip") if isinstance(item.get("trip"), dict) else item
                    if isinstance(trip_obj, dict) and trip_obj.get("destination"):
                        save_trip(trip_obj, user_id=session["user_id"], title=str(item.get("title", "")))
                        imported += 1
            self._send_json({"imported_count": imported}, HTTPStatus.CREATED)
            return

        self._send_json({"error": "Endpoint not found"}, HTTPStatus.NOT_FOUND)

    def do_DELETE(self) -> None:  # noqa: N802
        if not self._enforce_https_if_required():
            return

        path = self.path.split("?")[0]
        if path.startswith("/api/trips/"):
            session, _ = self._require_auth(check_csrf=True)
            if not session:
                return
            trip_id = path.split("/api/trips/", 1)[1].strip("/")
            if delete_trip(trip_id, session["user_id"]):
                self._send_json({"deleted": trip_id})
            else:
                self._send_json({"error": "Trip not found"}, HTTPStatus.NOT_FOUND)
            return
        self._send_json({"error": "Endpoint not found"}, HTTPStatus.NOT_FOUND)


def run_server(port: int = None, open_browser: bool = True) -> None:
    """Starts the ThreadingHTTPServer and optionally opens the UI in a browser."""
    host = os.environ.get("HOST", "127.0.0.1")
    listen_port = port or int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer((host, listen_port), TravelPlannerHandler)
    url = f"http://{host}:{listen_port}"
    print(f"AI Smart Travel Planner running at {url}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    run_server()
