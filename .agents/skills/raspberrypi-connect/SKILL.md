---
name: raspberrypi-connect
description: Connect to and troubleshoot this repository's Raspberry Pi 5 over SSH. Use when running commands, reading logs, copying files, or diagnosing reachability, SSH authentication, or Wi-Fi failures for the Pi at raspberrypi.local; do not apply it to other Raspberry Pi devices.
metadata:
  short-description: Connect to the project Raspberry Pi 5
---

# Raspberry Pi Connect

The Mac is the workstation; the Raspberry Pi 5 is the remote machine. Run Pi-specific commands over SSH rather than locally.

## Device

- Hostname: `raspberrypi.local`
- Last known DHCP address: `192.168.31.251`
- SSH user: `bob`
- OS: Raspberry Pi OS Lite 64-bit
- Wi-Fi network: `shb`
- Wi-Fi repair unit: `rpi-wifi-fix.service`
- Repair log on the Pi: `/boot/firmware/wifi-fix.log`

Do not store or commit the account password. Use the dedicated SSH key when it is installed; otherwise SSH may ask for the password interactively.

## Connect

Prefer the helper so hostname and IP fallbacks stay consistent:

```bash
.agents/skills/raspberrypi-connect/scripts/connect.sh
.agents/skills/raspberrypi-connect/scripts/connect.sh --check
.agents/skills/raspberrypi-connect/scripts/connect.sh -- 'hostname; uptime; nmcli device status'
```

Set `PI_HOST=<address>` to override discovery. Set `PI_USER` or `PI_SSH_KEY` only when the defaults are wrong.

For passwordless login, run the one-time key installer:

```bash
.agents/skills/raspberrypi-connect/scripts/setup-key.sh
```

It creates `~/.ssh/id_ed25519_raspberrypi` if needed and appends its public key to `bob`'s `authorized_keys`. The password prompt is expected during this one step.

## Troubleshooting

- If `--check` reports no SSH port, verify the Pi is powered and on Wi-Fi, check the router's client list, then retry with `PI_HOST=<new-ip>`. The DHCP address can change.
- If SSH opens but login fails, verify the user is `bob`; the `pi` account in `/etc/passwd` is disabled.
- If Wi-Fi disappears after a reboot, inspect `rpi-wifi-fix.service` and `/boot/firmware/wifi-fix.log`. This Pi previously had a persisted `rfkill` soft block, so check `/var/lib/systemd/rfkill/*wlan*` and NetworkManager's `WirelessEnabled` state before reimaging.
- Do not reflash the card for a network-only failure. The working installation already contains the user, SSH service, Wi-Fi connection, and repair service.
