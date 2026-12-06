# Desktop Gamepad

把 USB/蓝牙手柄映射为 Raspberry Pi OS Labwc 桌面的指针和常用按键，
让 3.5 英寸触摸屏环境也可以完全用手柄操作。服务以当前用户身份运行，
不依赖 `uinput`、root 或 X11。

## 按键映射

| 手柄输入 | 桌面操作 |
| --- | --- |
| 左摇杆 / D-pad | 移动鼠标指针 |
| A | 鼠标左键 |
| B | 鼠标右键 |
| X | `Enter` |
| Y | `Esc` |
| Back | `Esc` |
| Start | 打开应用菜单（Super 键） |
| LB | 向上滚动 |
| RB | 向下滚动 |

桌面图标已启用 PCManFM 单击打开，因此用左摇杆移动指针、按 A 即可启动
`Battle City Local`。

检测到 `battle_city.main` 进程运行时，本服务会暂停桌面映射，避免和游戏
争用手柄。游戏退出后自动恢复。

## 安装

```bash
cd /home/bob/raspberrypi/apps/desktop-gamepad
./deploy/install.sh
```

安装脚本会把 `wlrctl`、`wtype` 下载到
`~/.local/lib/desktop-gamepad/bin`，并安装应用菜单项和 Labwc 的
XDG 自启动项。重新登录桌面后会自动启动。

当前会话立即启动：

```bash
./deploy/start_desktop_gamepad.sh
```

日志：

```bash
tail -f ~/.local/state/desktop-gamepad/desktop-gamepad.log
```

查看映射动作但不实际移动鼠标：

```bash
SDL_VIDEODRIVER=dummy python3 desktop_gamepad.py --dry-run
```

## 测试

```bash
cd apps/desktop-gamepad
python3 -m unittest discover -s tests -v
```

服务通过 Wayland 的 `wlr-virtual-pointer` 和 `virtual-keyboard` 协议注入输入，
因此不需要修改 `/dev/uinput` 权限，也不会影响坦克大战自己的 SDL 手柄读取。
