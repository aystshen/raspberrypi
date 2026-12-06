# Battle City Local · 480x320

树莓派 5 桌面上的 3.5 英寸 480x320 原生窗口版坦克大战。使用 Pygame/SDL2
Wayland 后端全屏运行，支持触摸屏、D-pad、摇杆、键盘和手柄热插拔，不依赖浏览器或局域网。

## 画面布局

- 游戏区域：312x312，占满屏幕左侧。
- 右侧 HUD：最高分、分数、关卡、剩余敌人和玩家生命。
- 原版 35 关地图和每关 20 辆敌人配置，与网页版共用关卡导出数据。
- 原版 28 槽 NES APU 音序，经 Pygame 混音输出；包含引擎/警报循环、
  结算与过关/胜利旋律，以及 Game Over 和新纪录音乐。

## 操作

| 功能 | 玩家 1 | 玩家 2 |
| --- | --- | --- |
| 移动 | 方向键 | `WASD` |
| 射击 | `Space` / `J` | `F` / `Shift` |
| 开始/确认 | `Enter` / `Space` / 手柄 A | 手柄 A |
| 暂停/继续 | `P` / `Esc` / 手柄 Start | 同左 |
| 静音 | `M` | 同左 |
| 退出 | `F10`；标题页按 Back；游戏中按 Back 暂停，再按一次退出 | 同左 |

单人模式同时接受方向键和 `WASD`。手柄 1 控制玩家 1，手柄 2 控制玩家 2。

触摸屏使用单手手势：

- 战场内按住并拖动：按拖动方向移动，松手停止。
- 战场内轻点：发射一发子弹。
- HUD 上的 `II` 按钮：暂停或继续。
- 标题页直接点 `1 PLAYER` 或 `2 PLAYERS` 开始。
- 暂停页轻点任意位置恢复，点 `EXIT` 退出游戏。
- 游戏结束页轻点重新开始。

触摸通过 Labwc 的全局指针模拟工作，不只是游戏内支持。安装脚本会幂等更新
`~/.config/labwc/rc.xml`，把 `ADS7846 Touchscreen` 映射到 `SPI-1`、启用
`mouseEmulation`，并使用 `1 0 0 0 -1 1` 校准矩阵修正纵向翻转。桌面图标、
应用菜单和普通窗口都可以用触摸点按。桌面同时启用 PCManFM 单击启动，因此
轻点 `Battle City Local` 图标即可运行，不会弹出 Execute 确认框。修改配置后
可用以下命令立即重载：

```bash
pkill -HUP -x labwc
```

## 运行

桌面版通过 Labwc 的 Wayland 会话运行。树莓派需要 SDL2/Pygame 以及 Mesa 运行库：

```bash
sudo apt-get install -y \
  python3-pygame libegl1 libegl-mesa0 libgles2 libgl1-mesa-dri
cd /home/bob/raspberrypi/apps/battle-city-local
./deploy/start_local.sh
```

安装脚本会在桌面和应用菜单中创建 `Battle City Local` 入口，并移除
`~/.config/autostart/` 中的自启项。游戏只会在点击入口时启动。

开发机或桌面不可用时，可以渲染一张 480x320 预览图：

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  python3 -m battle_city.main --screenshot /tmp/battle.png --scene play
```

## 显示后端

启动脚本会自动选择：

- Wayland 桌面：检测到 `WAYLAND_DISPLAY` 时使用 SDL2 `wayland` 后端全屏窗口。
- DRM/KMS：其他已连接的 HDMI、DSI 或 KMS 面板使用 `kmsdrm`。
- ILI9486 headless 回退：没有 Wayland 时可直接写 `/dev/fb0`（RGB565）。
- Framebuffer：检测到 `/dev/fb1` 或 `/dev/fb0` 时使用 `fbcon`。
- 未检测到屏幕时保持等待，不会让服务反复崩溃。

当前设备的屏幕为 MHS-3.5inch Display，ILI9486 控制器，SPI 接口，480x320。
`/boot/firmware/config.txt` 使用：

```ini
dtparam=spi=on
dtoverlay=piscreen,drm,rotate=0,speed=24000000
```

正常状态应看到 `card*-SPI-1 connected`、模式 `480x320`、framebuffer 名称
`ili9486drmfb`、`lsmod` 中有 `ili9486` 和 `drm_mipi_dbi`；DRM 卡编号可能随启动顺序变化。

不要使用 `driver/lcd/LCD-show` 里的 `mhs35` overlay：它是旧版 fbtft overlay，
没有 `drm` 参数，写成 `dtoverlay=mhs35,drm,...` 会导致 overlay 加载失败、
屏幕不亮。`piscreen` 的 `drm` 模式会匹配内核的 `waveshare,rpi-lcd-35` 驱动，
Wayland 桌面和本应用都能直接使用这块屏。

桌面版在 Labwc 内使用 SDL2 Wayland 窗口。只有在没有桌面会话时，启动脚本才会
回退到 `/dev/fb0` 直写，避免桌面 compositor 与直接 framebuffer 访问互相冲突。
缺少 `libegl1` 或 `libegl-mesa0` 时，KMS 回退日志会报 `EGL not initialized`。

常用命令：

```bash
cd /home/bob/raspberrypi/apps/battle-city-local
./deploy/start_local.sh
WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 grim /tmp/battle-desktop.png
```

重新安装桌面/应用菜单入口与触摸配置（不会启用开机自启）：

```bash
cd /home/bob/raspberrypi/apps/battle-city-local
./deploy/install.sh
```

按 `F10` 会正常退出桌面窗口；异常退出时启动脚本会自动重试。Wayland 模式键盘
通过 SDL 获取窗口焦点事件，headless 模式通过 Linux evdev 读取。手柄使用 SDL
的语义化控制器映射，因此 A/B/X/Y、Start、Back 和 D-pad 不依赖设备原始按钮编号；
没有预设映射的手柄会回退到左摇杆原始轴和 hat。

## 测试

纯游戏逻辑测试不需要 Pygame：

```bash
python3 -m unittest discover -s tests -v
```

关卡数据由网页版同步生成：

```bash
node tools/export_levels.mjs
```
