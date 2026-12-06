#!/usr/bin/env bash
set -euo pipefail

PI_USER="${PI_USER:-bob}"
PI_SSH_KEY="${PI_SSH_KEY:-$HOME/.ssh/id_ed25519_raspberrypi}"
DEFAULT_HOSTS=(raspberrypi.local 192.168.31.251)

usage() {
  cat <<'EOF'
用法: connect.sh [--check | --print-host] [--] [远程命令...]

不带参数时打开交互式 SSH 会话。
使用 --check 验证可达性，不会提示输入密码。
使用 --print-host 仅打印解析出的主机地址。
可通过 PI_HOST、PI_USER 或 PI_SSH_KEY 覆盖默认值。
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
无法通过 SSH 连接到树莓派。

已尝试: ${hosts[*]}

请确认树莓派已通电并连接 Wi-Fi。如果 DHCP 地址已变化，
请把 PI_HOST 设为新地址，例如：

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
  echo "SSH 端口可用: $host"
  if [[ -f "$PI_SSH_KEY" ]] && ssh "${ssh_opts[@]}" -i "$PI_SSH_KEY" \
    -o IdentitiesOnly=yes -o BatchMode=yes "$target" true >/dev/null 2>&1; then
    echo "SSH 密钥认证: 正常"
  else
    echo "SSH 密钥认证: 未配置；连接时可能提示输入密码"
  fi
  exit 0
fi

if [[ -f "$PI_SSH_KEY" ]]; then
  exec ssh "${ssh_opts[@]}" -i "$PI_SSH_KEY" -o IdentitiesOnly=yes "$target" "$@"
fi

exec ssh "${ssh_opts[@]}" "$target" "$@"
