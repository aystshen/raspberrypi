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

树莓派需要安装 SDL2/Pygame：

```bash
sudo apt-get install -y python3-pygame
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

- DRM/KMS：检测到已连接的 HDMI、DSI 或 KMS 面板时使用 `kmsdrm`。
- Framebuffer：检测到 `/dev/fb1` 或 `/dev/fb0` 时使用 `fbcon`。
- 未检测到屏幕时保持等待，不会让服务反复崩溃。

如果屏幕是 40 针 SPI 屏，需要先确认具体型号并启用对应的 device-tree overlay，
例如部分 ILI9486 480x320 屏使用厂商提供的 overlay。系统识别出 DRM 或 framebuffer
设备后，本地版会自动接管显示。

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
无屏幕接入时服务保持运行，并每 30 秒记录一次等待状态。

## 测试

纯游戏逻辑测试不需要 Pygame：

```bash
python3 -m unittest discover -s tests -v
```

关卡数据由网页版同步生成：

```bash
node tools/export_levels.mjs
```
