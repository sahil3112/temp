#!/usr/bin/env bash
# Stop the mock services and the Profile API (the Flask reloader runs two processes).
pkill -f "python3 services.py" 2>/dev/null
pkill -f "python3 app.py" 2>/dev/null
exit 0
