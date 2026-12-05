#!/usr/bin/env bash
set -euo pipefail

PI_USER="${PI_USER:-bob}"
PI_SSH_KEY="${PI_SSH_KEY:-$HOME/.ssh/id_ed25519_raspberrypi}"
DEFAULT_HOSTS=(raspberrypi.local 192.168.31.251)

usage() {
  cat <<'EOF'
Usage: connect.sh [--check | --print-host] [--] [remote command...]

With no arguments, opens an interactive SSH session.
Use --check to verify reachability without prompting for a password.
Use --print-host to print the resolved host only.
Set PI_HOST, PI_USER, or PI_SSH_KEY to override the defaults.
EOF
}

mode=connect
if (($#)); then
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --check)
      mode=check
      shift
      ;;
    --print-host)
      mode=print
      shift
      ;;
    --)
      shift
      ;;
  esac
fi

if [[ -n "${PI_HOST:-}" ]]; then
  hosts=("$PI_HOST")
else
  hosts=("${DEFAULT_HOSTS[@]}")
fi

check_port() {
  local host="$1"
  nc -z -w 1 "$host" 22 >/dev/null 2>&1
}

host=""
for candidate in "${hosts[@]}"; do
  if check_port "$candidate"; then
    host="$candidate"
    break
  fi
done

if [[ -z "$host" ]]; then
  cat >&2 <<EOF
Raspberry Pi is not reachable on SSH.

Tried: ${hosts[*]}

Check that the Pi is powered and connected to Wi-Fi. If its DHCP address
changed, set PI_HOST to the new address, for example:

  PI_HOST=192.168.31.42 $0 --check
EOF
  exit 2
fi

if [[ "$mode" == "print" ]]; then
  printf '%s\n' "$host"
  exit 0
fi

target="${PI_USER}@${host}"
ssh_opts=(
  -o ConnectTimeout=5
  -o ServerAliveInterval=30
  -o StrictHostKeyChecking=accept-new
)

if [[ "$mode" == "check" ]]; then
  echo "SSH port open: $host"
  if [[ -f "$PI_SSH_KEY" ]] && ssh "${ssh_opts[@]}" -i "$PI_SSH_KEY" \
    -o IdentitiesOnly=yes -o BatchMode=yes "$target" true >/dev/null 2>&1; then
    echo "SSH key authentication: ok"
  else
    echo "SSH key authentication: not configured; connect may prompt for a password"
  fi
  exit 0
fi

if [[ -f "$PI_SSH_KEY" ]]; then
  exec ssh "${ssh_opts[@]}" -i "$PI_SSH_KEY" -o IdentitiesOnly=yes "$target" "$@"
fi

exec ssh "${ssh_opts[@]}" "$target" "$@"
