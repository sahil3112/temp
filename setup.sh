set -euo pipefail
cd "$(dirname "$0")"
set -a; source lab.env; set +a

[[ $EUID -eq 0 ]] || { echo "Run as root: sudo bash setup.sh" >&2; exit 1; }

for ip in "$PARTNER_IP" "$EXTERNAL_IP"; do
  if ip -4 addr show dev lo | grep -qw "$ip"; then
    echo "lo already has $ip"
  else
    ip addr add "$ip/32" dev lo
    echo "added $ip to lo"
  fi
done

# Replace any previous lab block so the script is safe to re-run.
sed -i '/# BEGIN globomantics-ssrf-lab/,/# END globomantics-ssrf-lab/d' /etc/hosts
cat >> /etc/hosts <<EOF
# BEGIN globomantics-ssrf-lab
$PARTNER_IP $PARTNER_HOST
$EXTERNAL_IP $EXTERNAL_HOST
# END globomantics-ssrf-lab
EOF

echo "/etc/hosts updated:"
getent hosts "$PARTNER_HOST" "$EXTERNAL_HOST"
