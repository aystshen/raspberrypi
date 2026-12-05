#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PI_USER="${PI_USER:-bob}"
PI_SSH_KEY="${PI_SSH_KEY:-$HOME/.ssh/id_ed25519_raspberrypi}"

host="$("$SCRIPT_DIR/connect.sh" --print-host)"

if [[ ! -f "$PI_SSH_KEY" ]]; then
  mkdir -p "$(dirname "$PI_SSH_KEY")"
  chmod 700 "$(dirname "$PI_SSH_KEY")"
  ssh-keygen -t ed25519 -f "$PI_SSH_KEY" -N "" -C "codex-raspberrypi"
fi

if [[ ! -f "${PI_SSH_KEY}.pub" ]]; then
  echo "Public key is missing: ${PI_SSH_KEY}.pub" >&2
  exit 1
fi

public_key="$(cat "${PI_SSH_KEY}.pub")"
target="${PI_USER}@${host}"
ssh_opts=(
  -o ConnectTimeout=5
  -o StrictHostKeyChecking=accept-new
  -o PreferredAuthentications=password,keyboard-interactive
  -o PubkeyAuthentication=no
)

echo "Installing ${PI_SSH_KEY}.pub on ${target}"
ssh "${ssh_opts[@]}" "$target" \
  "umask 077; mkdir -p ~/.ssh; touch ~/.ssh/authorized_keys; chmod 700 ~/.ssh; chmod 600 ~/.ssh/authorized_keys; grep -qxF '$public_key' ~/.ssh/authorized_keys || printf '%s\n' '$public_key' >> ~/.ssh/authorized_keys"

ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new \
  -o BatchMode=yes -o IdentitiesOnly=yes -i "$PI_SSH_KEY" \
  "$target" true

echo "SSH key authentication is ready: $PI_SSH_KEY"
