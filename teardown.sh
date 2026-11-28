#!/usr/bin/env bash
# Undo setup.sh and stop the services (run as root):  sudo bash teardown.sh
set -uo pipefail
cd "$(dirname "$0")"
set -a; source lab.env; set +a

[[ $EUID -eq 0 ]] || { echo "Run as root: sudo bash teardown.sh" >&2; exit 1; }

bash stop.sh
for ip in "$PARTNER_IP" "$EXTERNAL_IP"; do
  ip addr del "$ip/32" dev lo 2>/dev/null && echo "removed $ip from lo"
done
sed -i '/# BEGIN globomantics-ssrf-lab/,/# END globomantics-ssrf-lab/d' /etc/hosts
echo "lab network removed"
