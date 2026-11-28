set -euo pipefail
cd "$(dirname "$0")"
set -a; source lab.env; set +a

APP_DIR="${1:-starter}"
[[ -f "$APP_DIR/app.py" ]] || { echo "No app.py in '$APP_DIR' (use 'starter' or 'solution')" >&2; exit 1; }

bash stop.sh >/dev/null
mkdir -p logs
grep -qs '^noproxy' ~/.curlrc || echo 'noproxy = "*"' >> ~/.curlrc

nohup python3 services.py >logs/mock_services.log 2>&1 &
(cd "$APP_DIR" && nohup python3 app.py >../logs/api.log 2>&1 &)

for _ in $(seq 1 20); do
  if curl -fsS "http://$API_HOST:$API_PORT/health" >/dev/null 2>&1; then
    echo "API ($APP_DIR) is up on http://$API_HOST:$API_PORT"
    echo "logs: $(pwd)/logs/api.log  $(pwd)/logs/mock_services.log"
    exit 0
  fi
  sleep 0.5
done
echo "API did not come up - check logs/api.log and logs/mock_services.log" >&2
exit 1
