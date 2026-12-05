# Raspberry Pi 5 Monorepo

树莓派 5 相关项目的统一仓库。每个可运行项目放在 `apps/` 下，仓库级文档和
辅助工具留在根目录。

## 项目

| 路径 | 项目 | 说明 |
| --- | --- | --- |
| `apps/battle-city-web/` | Battle City · LAN Edition | 浏览器版坦克大战，Python 静态服务器 |

## 目录结构

```text
.
├── apps/
│   └── battle-city-web/
│       ├── js/
│       ├── tests/
│       ├── deploy/
│       ├── index.html
│       ├── styles.css
│       └── server.py
├── .agents/
├── .gitignore
└── README.md
```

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

## 开发检查

需要 Node.js 18 或更高版本：

```bash
cd apps/battle-city-web
npm run check
npm test
```

树莓派运行时只需要 Python 3，不需要 Node.js。
