---
name: raspberrypi-connect
description: 通过 SSH 连接并排查本仓库的树莓派 5。当需要在 raspberrypi.local 上执行命令、读取日志、复制文件，或诊断可达性、SSH 认证、Wi-Fi 故障时使用；不要用于其他树莓派设备。
metadata:
  short-description: 连接项目树莓派 5
---

# 树莓派连接

Mac 是工作站，树莓派 5 是远程机器。树莓派相关命令应通过 SSH 执行，而不是在本机运行。

## 设备

- 主机名：`raspberrypi.local`
- 最近一次 DHCP 地址：`192.168.31.251`
- SSH 用户：`bob`
- 系统：Raspberry Pi OS Lite 64-bit
- Wi-Fi 网络：`shb`
- Wi-Fi 修复服务：`rpi-wifi-fix.service`
- 树莓派上的修复日志：`/boot/firmware/wifi-fix.log`

不要保存或提交账户密码。已安装专用 SSH 密钥时优先使用；否则 SSH 可能交互式询问密码。

## 连接

优先使用辅助脚本，以保持一致的主机名/IP 回退逻辑：

```bash
.agents/skills/raspberrypi-connect/scripts/connect.sh
.agents/skills/raspberrypi-connect/scripts/connect.sh --check
.agents/skills/raspberrypi-connect/scripts/connect.sh -- 'hostname; uptime; nmcli device status'
```

用 `PI_HOST=<地址>` 覆盖自动发现。仅在默认值不正确时设置 `PI_USER` 或 `PI_SSH_KEY`。

如需免密登录，运行一次性的密钥安装脚本：

```bash
.agents/skills/raspberrypi-connect/scripts/setup-key.sh
```

脚本会在需要时创建 `~/.ssh/id_ed25519_raspberrypi`，并把公钥追加到 `bob` 的 `authorized_keys`。只有这一步会提示输入密码，属于正常现象。

## 排查

- 如果 `--check` 报告没有 SSH 端口，确认树莓派已通电并连接 Wi-Fi，检查路由器客户端列表，然后用 `PI_HOST=<新 IP>` 重试。DHCP 地址可能变化。
- 如果 SSH 能连接但登录失败，确认用户名是 `bob`；`/etc/passwd` 中的 `pi` 账户已禁用。
- 如果重启后 Wi-Fi 消失，检查 `rpi-wifi-fix.service` 和 `/boot/firmware/wifi-fix.log`。这台树莓派之前出现过持久化的 `rfkill` 软阻塞，重新刷写系统前先检查 `/var/lib/systemd/rfkill/*wlan*` 和 NetworkManager 的 `WirelessEnabled` 状态。
- 不要因为仅仅是网络故障就重刷系统卡。当前可用的安装已包含用户、SSH 服务、Wi-Fi 连接和修复服务。
