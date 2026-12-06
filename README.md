# Waybook

Waybook 是一个 Codex Skill，用于把旅行资料整理成完整的静态路书网站。新项目默认包含公开阅读页和 `?mode=personal` 个人页。个人备注和清单保存在本机。

仓库不含真实行程、预订资料、个人数据或封面照片。`assets/site/data/trip.json` 中的 `Your Journey` 和两个空 GeoJSON 是占位内容。

## 安装

以下命令以 `~/.agents/skills` 为例。如果 Codex 配置了其他 Skill 目录，请按本机设置调整。

可以使用 Git 克隆。

```sh
(
  set -eu
  SKILLS_DIR="${WAYBOOK_SKILLS_DIR:-$HOME/.agents/skills}"
  TARGET="$SKILLS_DIR/waybook"
  if [ -L "$TARGET" ] || [ -e "$TARGET" ]; then
    echo "已存在 $TARGET。请先检查现有 Waybook Skill，不要覆盖。" >&2
    exit 1
  fi
  mkdir -p "$SKILLS_DIR"
  git clone "https://github.com/tikimad/waybook.git" "$TARGET"
)
```

公开仓库克隆不需要 GitHub 登录。

也可以打开 [Waybook 仓库](https://github.com/tikimad/waybook)，选择 **Download ZIP**。解压后确认仓库根目录含有 `SKILL.md`，将根目录命名为 `waybook` 后复制到 `$SKILLS_DIR/waybook`。复制前检查目标路径是否已存在，包括符号链接。发现已有安装时先检查或备份，不要覆盖。

安装后在 Codex 中通过 `$waybook` 使用。若 Skill 列表尚未刷新，可重新加载 Codex。

## 数据和命令

公开数据目录需要有下面三个文件。

- `trip.json` 保存公开元数据、目的地、每日活动、住宿和交通。
- `pois.geojson` 保存地点 FeatureCollection。
- `routes.geojson` 保存路线 FeatureCollection。

两个 GeoJSON 都允许空集合。个人备注、清单和备份不应放入这些公开文件。字段和引用规则见 [`references/data-schema.md`](references/data-schema.md) 及 `references/schemas/`。

以下变量代表需要替换的本地路径或最终公开 URL。它们不对应真实行程或已发布网站。请从仓库根目录运行命令。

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

根路径的 `WAYBOOK_BASE_PATH` 为 `/`。子路径使用形如 `/trips/name/` 的值。`WAYBOOK_PUBLIC_URL` 必须是最终页面的 HTTPS URL，路径以 `/` 或 `/index.html` 结尾，且不包含查询或片段。输出目录必须不存在。构建仅复制三个公开数据文件、starter、数据引用的本地图片和单独提供的封面。预览服务器会持续运行，完成页面检查后在该终端按 Ctrl+C 停止。

只有在页面和图片已对匿名访客开放后，才在 `check_share.py` 命令末尾加 `--online`。该选项会访问真实公开 URL；本地检查不需要网络。

## 分享检查

封面必须是专用的 **1080 × 1080 JPEG，文件大小严格小于 300000 bytes**。本地检查会核对 HTML `<head>` 中的标题、描述、canonical、OG/Twitter 标签以及封面尺寸和大小。在线检查还会匿名 GET 页面和图片，比较部署响应与本地元数据和图片。

真实微信客户端中的卡片展示需要单独检查。静态标签和匿名 GET 不能证明微信卡片的实际显示或裁切。默认构建不接入微信 JS-SDK，也不生成签名。需要原生分享配置时，参考 [`references/social-sharing.md`](references/social-sharing.md)。

## 仓库内容

- `SKILL.md` 包含 Skill 主流程和设计要求。
- `agents/openai.yaml` 提供 Codex 界面显示信息。
- `assets/site/` 包含纯 HTML/CSS/JS starter 和占位数据。
- `references/` 包含布局、数据隐私、分享说明及机器可读 schema。
- `scripts/` 包含数据校验、分享校验、静态构建和本地预览工具。

## 验证范围

本版发布前回归检查了三种路书：跨时区长线行程、部署在子路径的短途自驾，以及只有地点标记的紧凑城市行程。这些检查在隔离浏览器中完成。仓库本身没有自动化浏览器测试套件。

脚本检查数据格式和引用，不判断现实行程是否可行。微信卡片仍需在真实客户端检查。个人数据保存在本机 localStorage，JSON 备份不提供云同步或加密。示意地图不提供导航或第三方地图底图。默认不添加离线缓存。

本仓库未附软件许可证。
