"""Mock back-end services for the SSRF lab. Learners never edit this file.

    partner   profiles.trustedpartner.example  PARTNER_IP:PARTNER_PORT    approved partner
    external  profiles.externalvendor.example  EXTERNAL_IP:EXTERNAL_PORT  third party, NOT approved
    internal  diagnostics                      INTERNAL_IP:INTERNAL_PORT  loopback only, restricted

Addresses come from the environment (see lab.env); the defaults match lab.env.
"""
import os
import threading

from flask import Flask, jsonify, redirect, request
from werkzeug.serving import make_server


def _addr(prefix, ip, port):
    return os.environ.get(f"{prefix}_IP", ip), int(os.environ.get(f"{prefix}_PORT", port))


PARTNER_ADDR = _addr("PARTNER", "198.51.100.10", 8080)
EXTERNAL_ADDR = _addr("EXTERNAL", "198.51.100.20", 8080)
INTERNAL_ADDR = _addr("INTERNAL", "127.0.0.1", 9000)

# Where the partner's (deliberately sloppy) open redirect points.
INTERNAL_DIAGNOSTICS_URL = f"http://127.0.0.1:{INTERNAL_ADDR[1]}/diagnostics"

PARTNER_PROFILES = {
    "amorgan": {
        "id": "tp-1001",
        "name": "Alex Morgan",
        "email": "alex.morgan@trustedpartner.example",
        "company": "Trusted Partner Inc.",
        "title": "Solutions Architect",
        "skills": ["integration", "api-design", "cloud"],
    },
    "skim": {
        "id": "tp-1002",
        "name": "Sam Kim",
        "email": "sam.kim@trustedpartner.example",
        "company": "Trusted Partner Inc.",
        "title": "Data Engineer",
        "skills": ["etl", "python", "sql"],
    },
}

EXTERNAL_PROFILES = {
    "guest": {
        "id": "ev-9001",
        "name": "Guest User",
        "email": "guest@externalvendor.example",
        "company": "External Vendor Ltd.",
        "title": "Contractor",
        "skills": [],
    },
}


def _profile_server(name, profiles):
    app = Flask(name)

    @app.get("/profiles/<handle>.json")
    def profile(handle):
        data = profiles.get(handle)
        if data is None:
            return jsonify(error="profile_not_found"), 404
        return jsonify(data)

    return app


partner_app = _profile_server("partner", PARTNER_PROFILES)
external_app = _profile_server("external", EXTERNAL_PROFILES)


@partner_app.get("/redirect")
def open_redirect():
    # Bonus scenario: an approved partner with an open redirect that bounces to an internal URL.
    return redirect(INTERNAL_DIAGNOSTICS_URL, code=302)


internal_app = Flask("internal-diagnostics")


@internal_app.get("/diagnostics")
def diagnostics():
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify(error="forbidden", detail="Diagnostics is only available from localhost"), 403
    internal_app.logger.warning(
        "diagnostics read by %s (User-Agent: %s)", request.remote_addr, request.user_agent.string
    )
    return jsonify(
        service="globomantics-internal-diagnostics",
        status="healthy",
        environment="production",
        notice="INTERNAL USE ONLY - never expose outside this host",
        database={
            "engine": "postgresql",
            "connection_string": "postgresql://svc_profiles:Gl0b0-Pr0d-Pa55!@10.20.0.15:5432/profiles",
        },
        secrets={
            "payments_api_key": "sk_live_FAKE_4eC39HqLyjWDarjtT1zdp7dc",
            "internal_admin_token": "GLOBO-INT-7f3a9c21d4",
        },
    )


def build_servers():
    """Bind all three servers (binding happens here, so a missing IP alias fails fast)."""
    return [
        (label, make_server(host, port, app, threaded=True))
        for label, (host, port), app in (
            ("partner", PARTNER_ADDR, partner_app),
            ("external", EXTERNAL_ADDR, external_app),
            ("internal diagnostics", INTERNAL_ADDR, internal_app),
        )
    ]


def main():
    try:
        servers = build_servers()
    except OSError as exc:
        raise SystemExit(f"Could not bind mock service: {exc}\nDid you run 'sudo bash setup.sh' first?")
    for label, server in servers:
        host, port = server.server_address[:2]
        print(f"[mock] {label:<21} listening on http://{host}:{port}", flush=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
