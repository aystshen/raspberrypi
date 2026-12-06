# Raspberry Pi 5 Monorepo

树莓派 5 相关项目的统一仓库。每个可运行项目放在 `apps/` 下，仓库级文档和
辅助工具留在根目录。

## 项目

| 路径 | 项目 | 说明 |
| --- | --- | --- |
| `apps/battle-city-web/` | Battle City · LAN Edition | 浏览器版坦克大战，Python 静态服务器 |
| `apps/battle-city-local/` | Battle City Local | 480x320 桌面版，Pygame/SDL2 Wayland |
| `apps/desktop-gamepad/` | Desktop Gamepad | 用手柄操作 Labwc 桌面，坦克大战运行时自动暂停 |

## 目录结构

```text
.
├── apps/
│   ├── battle-city-web/
│   │   ├── js/
│   │   ├── tests/
│   │   ├── deploy/
│   │   ├── index.html
│   │   ├── styles.css
│   │   └── server.py
│   ├── battle-city-local/
│       ├── battle_city/
│       ├── data/
│       ├── tests/
│       ├── deploy/
│       └── README.md
│   └── desktop-gamepad/
│       ├── desktop_gamepad.py
│       ├── tests/
│       ├── deploy/
│       └── README.md
├── driver/
│   └── lcd/              # MHS-3.5inch Display 厂商驱动与说明
├── .agents/
├── .gitignore
└── README.md
```

## 树莓派设备

当前树莓派 5 运行 Raspberry Pi OS **Desktop** 64-bit（Trixie），桌面为
`lightdm` + `labwc`，`bob` 自动登录：

- 主机名 `raspberrypi`，Wi-Fi `shb`，SSH 仅公钥登录。
- VNC 监听 `5900`；远程桌面优先通过 SSH 隧道访问。
- 3.5 英寸 MHS/ILI9486 屏使用 `dtoverlay=piscreen,drm,rotate=0,speed=24000000`，
  提供 480x320 的 `ili9486drmfb`。
- Wi-Fi 配置持久化在 NetworkManager profile 中，`rpi-wifi-fix.service`
  负责开机自检与重连。

连接方式、日志位置和故障排查见
[.agents/skills/raspberrypi-connect/SKILL.md](.agents/skills/raspberrypi-connect/SKILL.md)。

## Battle City Web

本地启动：

```bash
cd apps/battle-city-web
python3 server.py --host 0.0.0.0 --port 8080
```

打开 `http://localhost:8080/`。

局域网访问：

- `http://raspberrypi.local/`
- `http://192.168.31.251/`

玩法、操作、部署和故障排查见
[apps/battle-city-web/README.md](apps/battle-city-web/README.md)。

## Battle City Local

树莓派 5 桌面上的 3.5 英寸 480x320 原生窗口版，使用 SDL2 Wayland，
支持键盘和 USB/蓝牙手柄：

```bash
cd apps/battle-city-local
./deploy/start_local.sh
```

树莓派需要 `python3-pygame` 及 Mesa EGL 运行库（`libegl1`、`libegl-mesa0`、
`libgles2`、`libgl1-mesa-dri`）。安装脚本会创建桌面和应用菜单入口，但不启用
开机自启动；无桌面会话时仍保留 KMS/framebuffer 回退。具体操作和屏幕排查见
[apps/battle-city-local/README.md](apps/battle-city-local/README.md)。

## Desktop Gamepad

把 USB/蓝牙手柄映射为 Labwc 桌面的指针、鼠标键、滚轮和应用菜单键：

```bash
cd apps/desktop-gamepad
./deploy/install.sh
```

左摇杆/D-pad 移动指针，A/B 为左右键，X 为 `Enter`，Y/Back 为 `Esc`，
Start 打开应用菜单，LB/RB 滚动。服务以当前用户运行，不需要 root 或
`/dev/uinput`；检测到坦克大战运行时自动暂停映射。详见
[apps/desktop-gamepad/README.md](apps/desktop-gamepad/README.md)。

## 开发检查

需要 Node.js 18 或更高版本：

```bash
cd apps/battle-city-web
npm run check
npm test
```

本地版逻辑测试：

```bash
cd apps/battle-city-local
python3 -m unittest discover -s tests -v
```

网页版在树莓派上只需要 Python 3；本地版额外需要 Pygame/SDL2。
