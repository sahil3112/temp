"""Globomantics Profile API.

Endpoints
    GET  /health                    liveness probe
    POST /api/v1/profiles/import    import a partner profile from a URL  {"url": "https://..."}
    GET  /api/v1/profiles           list imported profiles
    GET  /api/v1/profiles/<id>      fetch one imported profile
"""
import itertools
import os

from flask import Flask, jsonify, request

from fetch_helper import ProfileFetchError, fetch_profile
from url_validator import URLValidationError

app = Flask(__name__)

_profiles = {}  # in-memory store: id -> record
_next_id = itertools.count(1)


@app.get("/health")
def health():
    return jsonify(status="ok", service="globomantics-profile-api")


@app.post("/api/v1/profiles/import")
def import_profile():
    payload = request.get_json(silent=True)
    url = payload.get("url") if isinstance(payload, dict) else None
    if not isinstance(url, str) or not url.strip():
        return jsonify(error="bad_request", detail="JSON body with a non-empty 'url' string is required"), 400
    url = url.strip()

    try:
        profile = fetch_profile(url)
    except URLValidationError as exc:
        return jsonify(error="url_blocked", detail=str(exc)), 400
    except ProfileFetchError as exc:
        return jsonify(error="fetch_failed", detail=str(exc)), 502

    profile_id = f"prof-{next(_next_id):04d}"
    record = {"id": profile_id, "source_url": url, "profile": profile}
    _profiles[profile_id] = record
    return jsonify(message="Profile imported", **record), 201


@app.get("/api/v1/profiles")
def list_profiles():
    return jsonify(profiles=list(_profiles.values()))


@app.get("/api/v1/profiles/<profile_id>")
def get_profile(profile_id):
    record = _profiles.get(profile_id)
    if record is None:
        return jsonify(error="not_found"), 404
    return jsonify(record)


if __name__ == "__main__":
    # use_reloader: edits to fetch_helper.py / url_validator.py are picked up automatically.
    app.run(
        host=os.environ.get("API_HOST", "127.0.0.1"),
        port=int(os.environ.get("API_PORT", "5000")),
        use_reloader=True,
    )
