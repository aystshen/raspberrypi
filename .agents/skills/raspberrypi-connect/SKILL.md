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
- SSH 用户：`bob`（`pi` 账户已禁用）
- 系统：Raspberry Pi OS Desktop 64-bit（Trixie）
- 桌面：`lightdm` + `labwc`，`bob` 自动登录；`wayvnc` 监听 `5900`
- Wi-Fi 网络：`shb`
- Wi-Fi 配置：`/etc/NetworkManager/system-connections/shb.nmconnection`
- Wi-Fi 修复服务：`rpi-wifi-fix.service`（开机检查 `wlan0` 并按需重连）
- 树莓派上的修复日志：`/boot/firmware/wifi-fix.log`
- 3.5 英寸屏：`dtoverlay=piscreen,drm,rotate=0,speed=24000000`，输出为 `ili9486drmfb`（480x320）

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
- 如果重启后 Wi-Fi 消失，依次检查 `rpi-wifi-fix.service`、`/boot/firmware/wifi-fix.log`、`/etc/NetworkManager/system-connections/` 和 `/etc/netplan/`。2026-12 遇到过 `/etc/netplan` 只剩 0 字节的 `90-NM-*.yaml`、NetworkManager 目录为空，`wlan0` 因此无配置；修复方式是写入持久的 NM keyfile，而不是只依赖 cloud-init 生成的 netplan。
- 再检查 `nmcli radio wifi`、`rfkill list` 和 `/var/lib/systemd/rfkill/*wlan*`，排除 `rfkill` 软阻塞。
- 如果树莓派随机掉线、黑屏或重启，检查欠压：`vcgencmd get_throttled`（非 `0x0` 即异常），以及 `dmesg` 中的 `Undervoltage detected`。这台设备需要官方 27W（5.1V/5A）USB-C 电源。
- 屏幕不亮时先确认 `/boot/firmware/config.txt` 中是 `dtoverlay=piscreen,drm,...`，并检查 `lsmod | grep ili9486`；仓库里的旧 `mhs35` overlay 不支持 `drm` 参数。
- 不要因为仅仅是网络故障就重刷系统卡。当前可用的安装已包含用户、SSH 服务、Wi-Fi 连接和修复服务。
