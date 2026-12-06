# AGENTS.md

本文件是本仓库的统一指引，供所有 AI 编码代理（Claude Code、Codex 等）使用。根目录的 `CLAUDE.md` 是指向本文件的软链接，不要在其他文件里重复维护同一份说明。

## 仓库概览

树莓派 5 相关项目的 monorepo。所有应用放在 `apps/` 下，各自独立，并有中文 README。根目录没有统一的构建工具。

同一款《坦克大战》有两套实现，行为需保持同步：

| 应用 | 技术栈 | 运行时 |
| --- | --- | --- |
| `apps/battle-city-web/` | 原生 JS + Canvas，由 Python 标准库静态服务器托管 | 树莓派上只需 Python 3；测试/检查需要 Node.js 18+ |
| `apps/battle-city-local/` | Python + Pygame/SDL2 Wayland，480x320 全屏 | 树莓派上需要 Python 3 + `python3-pygame` |

`apps/desktop-gamepad/` 是独立的桌面辅助应用，把手柄映射为 Labwc 桌面的
鼠标和键盘输入；不要把它与坦克大战自身的 SDL 手柄输入混用。

## 常用命令

### 网页版（`apps/battle-city-web`）

```bash
cd apps/battle-city-web
npm start          # python3 server.py --host 0.0.0.0 --port 8080
npm test           # node --test tests/*.test.mjs
npm run check      # 对每个 js/*.js 模块执行 node --check
```

运行单个测试文件：`node --test tests/game.test.mjs`。
没有打包器、构建步骤或运行时依赖。

### 本地版（`apps/battle-city-local`）

```bash
cd apps/battle-city-local
./deploy/start_local.sh                  # 桌面会话中全屏运行
python3 -m battle_city.main              # 或 ./run.py（需在桌面会话内）
python3 -m battle_city.main --windowed --stage 5
python3 -m unittest discover -s tests -v # 纯逻辑测试，不需要 Pygame
```

无屏幕时渲染预览图：

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  python3 -m battle_city.main --screenshot /tmp/battle.png --scene play
```

修改网页版关卡后重新生成本地关卡数据：

```bash
cd apps/battle-city-local
node tools/export_levels.mjs
```

运行单个测试：`python3 -m unittest tests.test_game.GameTests.test_stage_number_wraps -v`（测试会 `import battle_city`，因此需在 `apps/battle-city-local` 下执行）。

### 桌面手柄（`apps/desktop-gamepad`）

```bash
cd apps/desktop-gamepad
./deploy/install.sh
python3 -m unittest discover -s tests -v
SDL_VIDEODRIVER=dummy python3 desktop_gamepad.py --dry-run
```

安装脚本把 `wlrctl`、`wtype` 下载到 `~/.local/lib/desktop-gamepad/bin`，
并安装应用菜单项与 XDG 自启动项。服务通过 Wayland 的
`wlr-virtual-pointer`/`virtual-keyboard` 协议工作，不需要 root 或
`/dev/uinput`。检测到 `battle_city.main` 进程时自动暂停桌面映射。

### 部署

各应用都带有 `deploy/install.sh`。在树莓派上执行 `./deploy/install.sh`（或在 Mac 上通过 `TARGET_ROOT` 指定目标）；脚本会把整个 monorepo rsync 到 `/home/bob/raspberrypi`。

- `battle-city` 通过 IPv6 双栈套接字在 80 端口提供网页版（`server.py --host ::`），并使用 `CAP_NET_BIND_SERVICE`。
- `battle-city-local` 通过桌面和应用菜单入口在 Labwc 会话中手动启动，不使用 XDG autostart；使用 SDL2 Wayland 全屏窗口，headless 环境回退到 framebuffer/KMS。

## 架构

### 两版共用的游戏模型

- 60 Hz 固定步长。两个主循环都累加时间，每帧最多追赶 6 步。
- 26 x 26 的 8 px 网格（208 px 战场）。敌人生成点、基地坐标 `(12, 24)`、每关 20 辆敌人、共 35 关。
- 由模式状态机驱动：title → intro → play ↔ pause → clear / game over。
- 规则一致：4 种敌人（basic/fast/power/armor）、6 种道具、砖墙按半格破坏、只有三星火力可破钢墙、冰面滑行、铁锹保护基地、装甲坦克 4 点耐久、奖励敌人序号 3/10/17。
- 输入统一抽象为字符串动作（`p1_up`、`p1_fire`、`confirm`、`pause`、`mute`、`quit` 等）。按住的动作带插入顺序，按键冲突时最后按下的方向优先。

### 网页版

- `js/config.js` — 常量、地块枚举、敌人配置、颜色，以及共享辅助函数（`tileAt`、`setTile`、`buildEnemyQueue`、`spawnInterval`、`stageNumber`）。
- `js/levels.js` — 35 张关卡，每张是 26 行字符串；一个字符对应一个 8 px 格子（`#` 砖、`@` 钢、`~` 水、`%` 森林、`-` 冰、`E` 基地）。关卡以此文件为准。
- `js/game.js` — `Game` 类：全部模拟逻辑和自身的 `render*` 方法。`GameMode` 字符串定义在此。
- `js/art.js` — 无状态的像素画基础函数（5x7 字体、坦克、地形、HUD、特效），绘制到 Canvas 2D 上下文。
- `js/audio.js` — Web Audio 合成音效；`unlock()` 必须在用户手势内调用。
- `js/main.js` — 初始化 canvas/Game/audio，处理键盘与指针输入、触屏控制、CRT/静音/全屏开关、`localStorage` 设置，以及 `requestAnimationFrame` 主循环。查询参数：`?stage=N&players=2&autostart=1`。
- `server.py` — 零依赖 `ThreadingHTTPServer`；提供 `--root` 目录，附加 CSP/安全/缓存响应头，暴露 `/healthz`，拒绝包含点号前缀路径段的请求。支持 IPv4 或 IPv6 双栈。

Canvas 逻辑分辨率为 256x240；战场绘制在 `(24, 16)`。

### 本地版

- `battle_city/config.py` — 与网页版常量对应，另含不依赖 Pygame 的敌人配置和辅助函数。两个 config 模块的数值需保持一致。
- `battle_city/levels.py` — 读取 `data/levels.json`，把地图解析为 `bytearray` 网格，并提供地块/碰撞辅助函数。
- `battle_city/game.py` — 纯 Python 规则与状态机。**不得 import Pygame**；测试会在没有 Pygame 的环境中导入它（`AudioLike`/`NullAudio` 协议让音频可选）。它是 `js/game.js` 的移植版本。
- `battle_city/input.py` — 把 SDL 焦点键盘（headless 时为 Linux evdev）、最多两个支持热插拔的 SDL 手柄，以及 SDL 触摸/鼠标事件映射到统一动作词汇和优先级语义；未映射手柄会回退到原始轴/hat。
- `battle_city/touch_input.py` — 480x320 触摸手势状态机与暂停、退出、菜单点击区域。
- `battle_city/linux_input.py` — headless framebuffer 模式下的 evdev 键盘读取与热插拔；Wayland 模式使用 SDL 的窗口焦点键盘。
- `battle_city/framebuffer.py` — ILI9486 SPI 屏的 RGB565 framebuffer 直写后端。
- `battle_city/render.py` — 所有 Pygame 绘制。208x208 的逻辑世界缩放到 312x312 绘制在 `(8, 4)`；HUD 位于 `(328, 4, 144, 312)`。
- `battle_city/main.py` — 参数解析、显示后端选择（Wayland → KMS/fbcon → ILI9486 framebuffer）、固定步长循环、截图模式。
- `battle_city/audio.py` — 用 `pygame.mixer` 合成音效，没有音频硬件时静默禁用。

### 桌面手柄

- `desktop_gamepad.py` — 读取 SDL 手柄，映射为 Wayland 指针移动、左右键、滚轮和常用按键；`game.py` 的进程检测用于在坦克大战运行时暂停映射。
- `deploy/install.sh` — 用户级安装 `wlrctl`/`wtype`、应用菜单项和自启动项，不修改系统包或 `/dev/uinput`。
- 映射：左摇杆/D-pad 移动，A/B 左右键，X `Enter`，Y/Back `Esc`，Start 应用菜单，LB/RB 滚动。

### 关卡数据流

```
apps/battle-city-web/js/levels.js (STAGE_MAPS) ─┐
apps/battle-city-web/js/config.js (STAGE_ENEMIES) ─┤
                                                  └→ tools/export_levels.mjs → apps/battle-city-local/data/levels.json
```

不要手改 `data/levels.json`。应修改网页版源文件后重新导出。两个测试套件都会校验 35 关是否为 26x26 且每关 20 辆敌人。

## 树莓派系统基线（2026-12）

设备运行 Raspberry Pi OS **Desktop** 64-bit（Trixie，镜像 `2026-12-05-raspios-trixie-arm64`），不是 Lite：

- 主机名 `raspberrypi`，用户 `bob`（`pi` 账户已禁用），时区 `Asia/Shanghai`，键盘 `us`。
- 桌面：`graphical.target` + `lightdm` + `labwc`，`autologin-user=bob`、`autologin-session=rpd-labwc`。
- VNC：`wayvnc.service` 监听 `5900`（PAM 认证）。用户密码很弱，远程桌面优先走 SSH 隧道，不要暴露到公网。
- SSH：仅公钥登录（`/etc/ssh/sshd_config.d/50-codex-key-only.conf`），公钥在 `/home/bob/.ssh/authorized_keys`。
- Wi-Fi：NetworkManager profile `/etc/NetworkManager/system-connections/shb.nmconnection`（绑定 `wlan0`，`autoconnect=true`）。`wpa_supplicant.service` 已禁用，由 NetworkManager 自行拉起 `wpa_supplicant`。
- Wi-Fi 看护：`rpi-wifi-fix.service` 开机检查 `wlan0`，未连接时执行 `nmcli connection up shb ifname wlan0`，最多重试 6 次；日志 `/boot/firmware/wifi-fix.log`。
- 蓝牙音箱：`soundcore Motion 300`（`F4:2B:7D:2A:25:C9`）已配对并设为 `Trusted=true`；BlueZ 配置 `AutoEnable=true`、`ReconnectAttempts=7`。PipeWire 默认 sink 为 `bluez_output.F4_2B_7D_2A_25_C9.1`，重启后自动重连已验证。
- 镜像由 Imager 写入，首次配置通过 `cmdline.txt` 的 `systemd.run=/boot/firmware/firstrun.sh` 完成；脚本执行完会删除自身并从 `cmdline.txt` 移除 `systemd.run`。

首次启动曾出现“第一次能上网、重启后 Wi-Fi 消失”：`/etc/netplan` 只剩一个 0 字节的
`90-NM-*.yaml`，`/etc/NetworkManager/system-connections` 为空，`wlan0` 因此没有配置。
排查 Wi-Fi 时先看这两个路径，不要只依赖 cloud-init 生成的 netplan。

## 树莓派 3.5 英寸屏幕（MHS / ILI9486）

当前屏幕为 MHS-3.5inch Display，ILI9486 控制器，SPI 接口，480x320。画面方向完全由面板硬件旋转控制，控制台不做软件旋转。

`/boot/firmware/config.txt` 中的相关行：

```ini
dtparam=spi=on
dtoverlay=piscreen,drm,rotate=0,speed=24000000
```

- 必须用 `piscreen`，不要用 `driver/lcd` 自带的 `mhs35` overlay：`driver/lcd/LCD-show/usr/mhs35-overlay.dtb` 是旧版 fbtft overlay，只支持 `rotate/speed/fps/bgr/debug/txbuflen/swapxy`，没有 `drm` 参数；写成 `dtoverlay=mhs35,drm,...` 会在加载 overlay 时失败，屏幕不亮。
- `piscreen` 的 `drm` 开关把 compatible 改成 `waveshare,rpi-lcd-35`，由内核 `ili9486` DRM 驱动接管（`lsmod` 可见 `ili9486`、`drm_mipi_dbi`）。只有 DRM 模式 Wayland 桌面才能输出到这块屏。
- `piscreen` 还会把 GPIO22 当背光控制；MHS35 的背光常亮，该引脚没有实际影响。
- 不要运行 `driver/lcd/LCD-show/MHS35-show`：它是旧版 X11 脚本，会改写 `/boot/overlays` 和 `config.txt`，不适用于 Pi 5 + Trixie + Wayland。
- `rotate=0` 是这台设备当前正确正立的方向；曾试过 `rotate=180`，实际画面上下颠倒。
- 不要再设置 `fbcon=rotate`（已从 `cmdline.txt` 移除），否则会与硬件旋转叠加导致方向错误。
- 触摸由 `ads7846` 提供，位于 `spi0.1`（输入设备名为 `ADS7846 Touchscreen`）。Labwc 全局配置把设备映射到 `SPI-1`、启用 `mouseEmulation`，并用 `1 0 0 0 -1 1` 校准矩阵修正纵向翻转；PCManFM 设置 `single_click=1`、`quick_exec=1`，触摸单击桌面图标会直接启动而不弹 Execute 对话框。桌面图标、应用菜单和本地版游戏都能触摸操作。`apps/desktop-gamepad` 同时提供手柄桌面映射，并在游戏运行时自动暂停。游戏内支持拖动移动、轻点开火、HUD 暂停按钮和暂停页触摸退出。

修改配置并重启后，用以下命令验证：

```bash
grep -E '^dtoverlay=piscreen' /boot/firmware/config.txt
cat /sys/class/graphics/fbcon/rotate
head -n1 /sys/class/drm/card*-SPI-1/modes
cat /sys/class/drm/card*-SPI-1/status /sys/class/drm/card*-SPI-1/enabled
cat /sys/class/graphics/fb0/name /sys/class/graphics/fb0/virtual_size
lsmod | grep -E 'ili9486|drm_mipi_dbi'
```

期望结果：`480x320`、`ili9486drmfb`、`connected`/`enabled`、`fbcon_rotate=0`、`ili9486` 已加载。DRM 卡编号随启动顺序变化；当前 SPI 屏是 `card2-SPI-1`（HDMI 是 `card1`）。

`apps/battle-city-local/deploy/start_local.sh` 在桌面会话中优先使用 Wayland；无 Wayland 时扫描 `/sys/class/drm/card*-*/status` 和 `/dev/fb*`，回退到 KMS/fbcon。修改前先备份 `/boot/firmware/config.txt`（现有备份为 `config.txt.bak-*`）。若画面上下颠倒或左右镜像，只调整 `dtoverlay=piscreen` 的 `rotate=` 后重启，不要改 `fbcon` 旋转。

## 约定与注意事项

- 玩法改动通常需要改两处（JS 和 Python），并在 `tests/game.test.mjs` 与 `tests/test_game.py` 中同时覆盖。
- Python 和 JS 的模式常量字符串略有差异（`game_over` 与 `gameover`）；按各语言自身比较，不要跨语言复制字面量。
- Python 测试必须能在没有 Pygame 的环境运行；不要把模拟逻辑的依赖带进 `game.py`。
- 最高分持久化方式不同：网页版用 `localStorage`（`battleCityLan.highScore`）；本地版写入 `$XDG_DATA_HOME/battle-city-local/highscore.json`，可用 `--highscore` 覆盖。
- `deploy/install.sh` 会用 `--delete` rsync 整个 monorepo（排除 `.git`、`.agents`、`node_modules`、`__pycache__`、`.DS_Store`），这是有意为之。
- 树莓派地址为 `raspberrypi.local`（最近一次 IP 为 `192.168.31.251`），用户 `bob`；`pi` 账户已禁用。树莓派相关命令应通过 SSH 执行，优先使用 `.agents/skills/raspberrypi-connect/scripts/connect.sh`（`--check`、`--print-host` 或 `-- '<远程命令>'`）。首次可运行 `setup-key.sh` 配置免密登录。切勿保存或提交账户密码。主机名解析失败时检查 Avahi 的 `use-ipv6=no` 和代理的 mDNS 绕过；重启后 Wi-Fi 消失时依次检查 `rpi-wifi-fix.service`、`/boot/firmware/wifi-fix.log`、`/etc/NetworkManager/system-connections/` 和 `/etc/netplan/`。不要仅因网络故障就重刷系统卡。
- Skill 的唯一源文件存放在 `.agents/skills/`；`.claude/skills/` 下是指向它们的相对软链接。新增 skill 时先在 `.agents/skills/<name>/` 创建，再在 `.claude/skills/` 建立同名软链接（`ln -s ../../.agents/skills/<name> .claude/skills/<name>`），不要复制内容。
