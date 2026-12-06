# Battle City Local · 480x320

树莓派 5 上直接显示在 3.5 英寸 480x320 屏幕上的原生版坦克大战。使用 Pygame/SDL2，
支持 D-pad、摇杆、键盘和手柄热插拔，不依赖浏览器或局域网。

## 画面布局

- 游戏区域：312x312，占满屏幕左侧。
- 右侧 HUD：最高分、分数、关卡、剩余敌人和玩家生命。
- 原版 35 关地图和每关 20 辆敌人配置，与网页版共用关卡导出数据。

## 操作

| 功能 | 玩家 1 | 玩家 2 |
| --- | --- | --- |
| 移动 | 方向键 | `WASD` |
| 射击 | `Space` / `J` | `F` / `Shift` |
| 开始/确认 | `Enter` / `Space` / 手柄 A | 手柄 A |
| 暂停 | `P` / `Esc` / 手柄 Start | 同左 |
| 静音 | `M` | 同左 |
| 退出 | `F10` | 同左 |

单人模式同时接受方向键和 `WASD`。手柄 1 控制玩家 1，手柄 2 控制玩家 2。

## 运行

树莓派需要安装 SDL2/Pygame 以及 KMS/EGL 运行库：

```bash
sudo apt-get install -y \
  python3-pygame libegl1 libegl-mesa0 libgles2 libgl1-mesa-dri
cd /home/bob/raspberrypi/apps/battle-city-local
python3 -m battle_city.main
```

开发机没有屏幕时，可以渲染一张 480x320 预览图：

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  python3 -m battle_city.main --screenshot /tmp/battle.png --scene play
```

## 显示后端

启动脚本会自动选择：

- ILI9486 SPI 面板：检测到 `ili9486drmfb` 时直接写 `/dev/fb0`（RGB565）。
- DRM/KMS：其他已连接的 HDMI、DSI 或 KMS 面板使用 `kmsdrm`。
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

这块 SPI 屏通过 SDL KMSDRM/EGL 提交时会得到全黑平面，因此本地版对它使用
framebuffer 直写。systemd 启动前会把 fbdev blank 清零，避免面板保持 powerdown。
EGL/Mesa 运行库仍保留给其他 KMS 显示后端；缺少 `libegl1` 或 `libegl-mesa0`
时 KMS 日志会报 `EGL not initialized`。

常用命令：

```bash
sudo systemctl status battle-city-local
sudo journalctl -u battle-city-local -f
sudo systemctl restart battle-city-local
```

安装为开机自启：

```bash
cd /home/bob/raspberrypi/apps/battle-city-local
./deploy/install.sh
```

服务模式下按 `F10` 会正常退出，不再自动重启；程序异常退出时 systemd 会自动拉起。
无屏幕接入时服务保持运行，并每 30 秒记录一次等待状态。键盘通过 Linux evdev
读取，支持运行时热插拔；手柄使用 SDL 的语义化控制器映射，因此 A/B/X/Y、
Start、Back 和 D-pad 不依赖设备原始按钮编号。

## 测试

纯游戏逻辑测试不需要 Pygame：

```bash
python3 -m unittest discover -s tests -v
```

关卡数据由网页版同步生成：

```bash
node tools/export_levels.mjs
```
