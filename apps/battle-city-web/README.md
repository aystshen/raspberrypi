# Battle City · LAN Edition

树莓派 5 上的浏览器版《坦克大战》复刻。无需 Node、数据库或构建步骤，使用原生 Canvas、60 Hz 固定步进、35 张经典关卡地图和原作敌人配置。

## 玩法

- 单人或同屏双人，每关消灭 20 辆敌方坦克并守住基地。
- 普通、快速、火力、重甲四类敌人；每关配置与经典版本一致。
- 星星、头盔、时钟、铁锹、手雷、额外生命六类道具。
- 砖墙可按 8 × 8 像素半格破坏，钢墙需要三星火力。
- 冰面滑行、基地钢墙保护、闪光奖励坦克、装甲坦克四段耐久等规则。
- 原版 28 槽 NES APU 音序，包括开火、命中、爆炸、道具、引擎、老鹰警报、
  结算、过关/胜利，以及 Game Over 和新纪录音乐。
- 最高分保存在浏览器 `localStorage`。

## 操作

| 功能 | 玩家 1 | 玩家 2 |
| --- | --- | --- |
| 移动 | 方向键 / WASD（单人） | WASD |
| 射击 | `Space` / `J` | `F` |
| 开始 | `Enter` |  |
| 暂停 | `P` / `Esc` |  |
| 静音 | `M` |  |

手机或平板会自动显示触屏方向键、射击和开始按钮。

## 本地运行

```bash
cd apps/battle-city-web
python3 server.py --host 0.0.0.0 --port 8080
```

打开 `http://localhost:8080/`。

## 部署到树莓派 5

在 monorepo 根目录执行下面的命令。项目部署到树莓派的
`/home/bob/raspberrypi/apps/battle-city-web`，服务监听 80 端口：

```bash
rsync -a --delete --exclude '.git' --exclude '.agents' \
  ./ bob@raspberrypi.local:/home/bob/raspberrypi/

ssh bob@raspberrypi.local \
  'sudo install -m 0644 /home/bob/raspberrypi/apps/battle-city-web/deploy/battle-city.service /etc/systemd/system/battle-city.service &&
   sudo systemctl daemon-reload &&
   sudo systemctl enable --now battle-city'
```

局域网内打开：

```text
http://raspberrypi.local/
```

也可使用树莓派当前 IP，例如 `http://192.168.31.251/`。

服务使用 IPv6 双栈套接字，同时接受 IPv4 和 IPv6 访问。树莓派当前网络只有
IPv6 链路本地地址，为避免浏览器优先尝试不可路由的 IPv6 地址而打不开页面，
部署机上的 `/etc/avahi/avahi-daemon.conf` 已设置 `use-ipv6=no`，让
`raspberrypi.local` 只发布 IPv4 地址。重建系统后如需保留主机名访问，请重新
设置并重启 Avahi：

```bash
sudo sed -i 's/^use-ipv6=yes/use-ipv6=no/' /etc/avahi/avahi-daemon.conf
sudo systemctl restart avahi-daemon
```

如果 IP 地址能打开、但主机名打不开，并且电脑启用了 Clash、FlClash 等系统代理，
请将 `raspberrypi.local` 和 `.local` 加入代理绕过列表。代理软件通常无法解析
局域网 mDNS 主机名；修改后重启浏览器，让代理配置缓存刷新。

常用维护命令：

```bash
sudo systemctl status battle-city
sudo journalctl -u battle-city -f
sudo systemctl restart battle-city
curl http://127.0.0.1/healthz
```

## 自检

开发机需要 Node.js 18 或更高版本：

```bash
npm test
npm run check
```

树莓派运行时只需要 Python 3。

## 说明

这是面向个人局域网娱乐的粉丝复刻项目，不包含原版 ROM、图片或音频文件。图形由 Canvas 程序化绘制，音效由 Web Audio 合成；《Battle City》及相关商标归原权利人所有。
