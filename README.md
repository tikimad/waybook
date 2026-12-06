# Waybook

Waybook 是一个 Codex Skill，用于根据旅行资料创建静态路书网站。新项目默认包含公开阅读页和 `?mode=personal` 个人页。个人备注与清单保存在浏览器 localStorage。

## 安装

下面以 `~/.agents/skills` 为 Skill 目录。若本机使用其他目录，请修改 `WAYBOOK_SKILLS_DIR`。

```sh
SKILLS_DIR="${WAYBOOK_SKILLS_DIR:-$HOME/.agents/skills}"
mkdir -p "$SKILLS_DIR"
git clone https://github.com/tikimad/waybook.git "$SKILLS_DIR/waybook"
```

也可从仓库页面下载 ZIP，将解压后的仓库根目录放到 `$SKILLS_DIR/waybook`。安装后在 Codex 中通过 `$waybook` 调用。

## 项目数据

在数据目录中准备以下三个文件。

- `trip.json` 保存标题、日期、主题、目的地、每日活动、住宿和交通。
- `pois.geojson` 保存地点，可使用空 FeatureCollection。
- `routes.geojson` 保存路线，可使用空 FeatureCollection。

这三份文件会随站点发布。字段和引用规则见 [`references/data-schema.md`](references/data-schema.md) 与 [`references/schemas/`](references/schemas/)。布局规则见 [`references/layout.md`](references/layout.md)。

## 构建与预览

先设置数据目录、封面、输出目录和站点地址。下例中的 `example.com/trips/demo/` 是占位地址，部署时替换成站点的 HTTPS 地址。

```sh
export WAYBOOK_DATA_DIR="/path/to/public-data"
export WAYBOOK_COVER_JPEG="/path/to/share-cover.jpg"
export WAYBOOK_PUBLIC_URL="https://example.com/trips/demo/"
export WAYBOOK_OUTPUT_DIR="/path/to/output"
export WAYBOOK_BASE_PATH="/trips/demo/"
```

请在仓库根目录运行下列命令。

```sh
python3 scripts/validate_data.py --data-dir "$WAYBOOK_DATA_DIR"

python3 scripts/build_site.py \
  --source assets/site \
  --data-dir "$WAYBOOK_DATA_DIR" \
  --cover "$WAYBOOK_COVER_JPEG" \
  --public-url "$WAYBOOK_PUBLIC_URL" \
  --out "$WAYBOOK_OUTPUT_DIR" \
  --base-path "$WAYBOOK_BASE_PATH"

python3 scripts/check_share.py \
  --html "$WAYBOOK_OUTPUT_DIR/index.html" \
  --cover "$WAYBOOK_OUTPUT_DIR/assets/share-cover.jpg" \
  --public-url "$WAYBOOK_PUBLIC_URL"

python3 scripts/preview_site.py "$WAYBOOK_OUTPUT_DIR" \
  --host 127.0.0.1 --port 4173 --base-path "$WAYBOOK_BASE_PATH"
```

根路径部署时将 `WAYBOOK_PUBLIC_URL` 设为站点根地址、`WAYBOOK_BASE_PATH` 设为 `/`。`WAYBOOK_BASE_PATH` 应与 `WAYBOOK_PUBLIC_URL` 中的路径部分一致。输出目录须预先不存在。预览服务器会持续运行，结束后按 Ctrl+C 停止。

## 分享图与微信

分享封面须为专用的 1080×1080 JPEG，文件大小小于 300000 字节。`check_share.py` 会核对静态 `<head>` 和本地封面。站点部署后，在命令末尾添加 `--online`，脚本会匿名 GET 页面和封面。最后在微信客户端打开公开链接，检查卡片标题、描述、图片和落地页。默认构建不接入微信 JS-SDK。原生分享配置见 [`references/social-sharing.md`](references/social-sharing.md)。
