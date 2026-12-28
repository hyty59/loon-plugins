#!/usr/bin/env python3
"""
Build unified plugin/module catalog (docs/catalog.json) and README.md
for hyty59/loon-plugins.

Zero external dependencies (Python 3 standard library only).
Works both locally (with optional GITHUB_TOKEN or gh CLI) and in GitHub Actions.
"""

import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone

REPO_OWNER = "hyty59"
REPO_NAME = "loon-plugins"
REPO_BRANCH = "main"
REPO_RAW = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{REPO_BRANCH}"
REPO_WEB = f"https://github.com/{REPO_OWNER}/{REPO_NAME}"
PAGES_URL = f"https://{REPO_OWNER}.github.io/{REPO_NAME}/"

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Strict 18+ / NSFW filter applied across both local & external sources
NSFW_TOKEN_RE = re.compile(
    r'(?:^|[^a-z0-9])(?:'
    r'18\+|18comic|18pcs|18top|1808|91porn|91anwang|91tv|9169|91fenglou|fenglou|av|jav|javdb|javhd|insav|mmav|'
    r'porn|porntube|xvideos|xv|nsfw|adult|hentai|nhentai|ehentai|hanime|missav|jable|'
    r'haijiao|luolita|mdsq|ydm|ydm2|qishe|qiyoushe|qiyoushequ|fi11|hvvj0|xjh51|'
    r'tlsm|hanxiucao|6lpu5|huangdou|huangguo|huanyu|jtsp|jvid|lsp|mjgs|tangtoutiao|'
    r'taoluyingshi|toplt|zimuquan|pear|sehuatang|caoliu|tangxin|xingba|douyin18|'
    r'madou|xiangjiao|bananavideo|51cg|51吃瓜|chigua|onlyfans|fansly|chaturbate|stripchat'
    r')(?:$|[^a-z0-9])',
    re.IGNORECASE,
)

NSFW_CN_RE = re.compile(
    r'18\+|成人|色情|情色|无码|女优|黄片|里番|禁漫|绅士漫|本子|约炮|裸聊|福利姬|福利视频|'
    r'撸管|性爱|草榴|色花堂|抖阴|糖心|杏吧|星空传媒|蜜桃传媒|天美传媒|果冻传媒|精东影业|'
    r'海角|麻豆|妻社|洛丽塔|淫荡猫|加藤视频|香蕉视频|含羞草|暗网|面具公社|瑟瑟|套路sm|'
    r'汤头条|小蓝视频|黄豆短剧|黄果短剧|幻宇星球|字母圈|吃瓜|涩图|涩漫|羞羞|污漫|韩漫18',
    re.IGNORECASE,
)


def is_nsfw(text: str) -> bool:
    if not text:
        return False
    return bool(NSFW_TOKEN_RE.search(text) or NSFW_CN_RE.search(text))


def get_github_token() -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if token:
        return token.strip()
    return ""


def fetch_json(url: str) -> dict:
    headers = {
        "User-Agent": "hyty59-loon-plugins-catalog-builder",
        "Accept": "application/vnd.github+json",
    }
    token = get_github_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # Fallback to gh CLI locally if unauthenticated rate limit hit
        gh_cmd = os.environ.get("GH_CLI_PATH") or "gh"
        if url.startswith("https://api.github.com/"):
            ep = url[len("https://api.github.com/"):]
            res = subprocess.run([gh_cmd, "api", ep], capture_output=True, text=True, encoding="utf-8")
            if res.returncode == 0:
                return json.loads(res.stdout)
        raise RuntimeError(f"Failed fetching {url}: HTTP {e.code} {e.reason}")


def fetch_tree(repo: str, branch: str) -> list:
    data = fetch_json(f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1")
    return [x["path"] for x in data.get("tree", []) if x.get("type") == "blob"]


def parse_local_meta(filepath: str) -> tuple:
    name, desc, cat = "", "", ""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            for line in f.read().splitlines()[:25]:
                s = line.strip()
                if s.startswith("#!name="):
                    name = s.split("=", 1)[1].strip()
                elif s.startswith("#!desc="):
                    desc = s.split("=", 1)[1].strip()
                elif s.startswith("#!category="):
                    cat = s.split("=", 1)[1].strip()
    except Exception:
        pass
    return name, desc, cat


def prettify_stem(stem: str) -> str:
    s = stem.replace("_remove_ads", " 去广告").replace("remove_ads", "去广告")
    s = s.replace("Ads", " 去广告").replace("AdBlock", "去广告")
    s = re.sub(r'[_\-]+', ' ', s).strip()
    s = re.sub(r'\s+', ' ', s)
    return s or stem


def infer_category(name: str, path: str, default_cat: str = "实用增强") -> str:
    text = f"{name} {path}".lower()
    if any(k in text for k in ["adblock", "ads", "去广告", "广告", "blockads", "httpdns", "净化", "开屏", "applet", "wechatmini"]):
        return "去广告"
    if any(k in text for k in ["kandonfang", "看东方", "rrsp", "人人", "bilibili", "b站", "migu", "mgsp", "咪咕", "mjtv", "麦咭", "emby", "youtube", "netflix", "iqiyi", "youku", "tencent", "douyin", "tiktok", "weibo", "微博", "xiaohongshu", "小红书", "zhihu", "知乎", "douban", "豆瓣", "kugou", "酷狗", "kuwo", "酷我", "music", "spotify", "qqmusic", "netease", "网易云"]):
        return "影音社交"
    if any(k in text for k in ["task", "签到", "cookie", "tf", "testflight", "panel", "面板", "ip", "speedtest", "loopback", "redirect", "跳转", "pluginhub", "translate", "翻译", "google"]):
        return "效率工具"
    return default_cat


def collect_self_hosted() -> list:
    merged = {}

    def ensure(key: str):
        if key not in merged:
            merged[key] = {
                "id": f"self-{key}",
                "name": "",
                "desc": "",
                "source": "自托管精选",
                "category": "实用增强",
                "native": {},
                "primary": None,
            }
        return merged[key]

    # 1. KDF special self-hosted entry
    kdf_loon = os.path.join(ROOT_DIR, "KDF", "kandonfang.plugin")
    if os.path.exists(kdf_loon):
        n, d, _ = parse_local_meta(kdf_loon)
        it = ensure("kandonfang")
        it["name"] = n or "看东方"
        it["desc"] = d or "看东方去广告及 NBA / 电视剧视频解析"
        it["category"] = "影音社交"
        url = f"{REPO_RAW}/KDF/kandonfang.plugin"
        it["native"]["loon"] = url
        it["primary"] = {"type": "loon-plugin", "url": url, "filename": "kandonfang"}

    # 2. Loon/
    loon_dir = os.path.join(ROOT_DIR, "Loon")
    if os.path.isdir(loon_dir):
        for fn in sorted(os.listdir(loon_dir), key=str.lower):
            if not fn.lower().endswith((".plugin", ".lpx")):
                continue
            stem = os.path.splitext(fn)[0]
            key = stem.lower()
            n, d, c = parse_local_meta(os.path.join(loon_dir, fn))
            if is_nsfw(f"{fn} {n} {d} {c}"):
                continue
            it = ensure(key)
            if not it["name"]:
                it["name"] = n or prettify_stem(stem)
            if not it["desc"] and d:
                it["desc"] = d
            url = f"{REPO_RAW}/Loon/{fn}"
            it["native"]["loon"] = url
            if not it["primary"]:
                it["primary"] = {"type": "loon-plugin", "url": url, "filename": stem}

    # 3. Shadowrocket/
    sr_dir = os.path.join(ROOT_DIR, "Shadowrocket")
    if os.path.isdir(sr_dir):
        for fn in sorted(os.listdir(sr_dir), key=str.lower):
            if not fn.lower().endswith(".sgmodule"):
                continue
            stem = os.path.splitext(fn)[0]
            key = stem.lower()
            n, d, c = parse_local_meta(os.path.join(sr_dir, fn))
            if is_nsfw(f"{fn} {n} {d} {c}"):
                continue
            it = ensure(key)
            if not it["name"]:
                it["name"] = n or prettify_stem(stem)
            if not it["desc"] and d:
                it["desc"] = d
            url = f"{REPO_RAW}/Shadowrocket/{fn}"
            it["native"]["shadowrocket"] = url
            it["native"]["surge"] = url
            if not it["primary"]:
                it["primary"] = {"type": "surge-module", "url": url, "filename": stem}

    items = []
    for key, it in sorted(merged.items(), key=lambda kv: (kv[0] != "kandonfang", kv[1]["name"].lower())):
        it["category"] = infer_category(it["name"], key, it["category"])
        if not it["desc"]:
            it["desc"] = "自托管修复版插件（零外部失效依赖）"
        items.append(it)
    return items


def collect_ddgksf2013() -> list:
    repo, branch = "ddgksf2013/Rewrite", "master"
    paths = fetch_tree(repo, branch)
    items = []
    for p in sorted(paths):
        if not p.lower().endswith(".conf"):
            continue
        if is_nsfw(p):
            continue
        parts = p.split("/")
        folder = parts[0] if len(parts) > 1 else ""
        stem = os.path.splitext(os.path.basename(p))[0]
        raw_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{p}"
        cat = "去广告" if folder.lower() == "adblock" else ("网页增强" if folder.lower() == "html" else "实用增强")
        items.append({
            "id": f"ddg-{stem.lower()}",
            "name": prettify_stem(stem),
            "desc": f"墨鱼 {folder} 模块（{p}）",
            "source": "ddgksf2013",
            "category": cat,
            "native": {"qx": raw_url},
            "primary": {"type": "qx-rewrite", "url": raw_url, "filename": stem},
        })
    return items


def collect_repcz() -> list:
    repo, branch = "Repcz/Tool", "X"
    paths = fetch_tree(repo, branch)
    merged = {}
    for p in sorted(paths):
        if is_nsfw(p):
            continue
        low = p.lower()
        raw_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{p}"
        if p.startswith("Surge/Module/") and low.endswith(".sgmodule"):
            stem = os.path.splitext(os.path.basename(p))[0]
            key = stem.lower()
            it = merged.setdefault(key, {
                "id": f"repcz-{key}",
                "name": prettify_stem(stem),
                "desc": f"Repcz 模块（{os.path.basename(p)}）",
                "source": "Repcz",
                "category": infer_category(stem, p, "去广告"),
                "native": {},
                "primary": None,
            })
            it["native"]["surge"] = raw_url
            it["native"]["shadowrocket"] = raw_url
            if not it["primary"]:
                it["primary"] = {"type": "surge-module", "url": raw_url, "filename": stem}
        elif p.startswith("QuantumultX/Rewrite/") and low.endswith(".snippet"):
            stem = os.path.splitext(os.path.basename(p))[0]
            key = stem.lower()
            it = merged.setdefault(key, {
                "id": f"repcz-{key}",
                "name": prettify_stem(stem),
                "desc": f"Repcz 重写（{os.path.basename(p)}）",
                "source": "Repcz",
                "category": infer_category(stem, p, "去广告"),
                "native": {},
                "primary": None,
            })
            it["native"]["qx"] = raw_url
            if not it["primary"]:
                it["primary"] = {"type": "qx-rewrite", "url": raw_url, "filename": stem}
    return sorted(merged.values(), key=lambda x: x["name"].lower())


def collect_weigiegie() -> list:
    repo, branch = "WeiGiegie/666", "main"
    paths = fetch_tree(repo, branch)
    items = []
    for p in sorted(paths):
        if "/" in p or not p.lower().endswith(".js"):
            continue
        if is_nsfw(p):
            continue
        stem = os.path.splitext(p)[0]
        raw_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{p}"
        items.append({
            "id": f"wg-{stem.lower()}",
            "name": prettify_stem(stem),
            "desc": f"WeiGiegie 重写脚本（{p}）",
            "source": "WeiGiegie",
            "category": infer_category(stem, p, "应用解锁"),
            "native": {"qx": raw_url},
            "primary": {"type": "qx-rewrite", "url": raw_url, "filename": stem},
        })
    return items


def collect_chxm1023() -> list:
    items = []
    # Main Rewrite scripts
    repo1, br1 = "chxm1023/Rewrite", "main"
    for p in sorted(fetch_tree(repo1, br1)):
        if "/" in p or not p.lower().endswith(".js"):
            continue
        if is_nsfw(p):
            continue
        stem = os.path.splitext(p)[0]
        raw_url = f"https://raw.githubusercontent.com/{repo1}/{br1}/{p}"
        items.append({
            "id": f"chxm-{stem.lower()}",
            "name": prettify_stem(stem),
            "desc": f"chxm1023 解锁重写（{p}）",
            "source": "chxm1023",
            "category": infer_category(stem, p, "应用解锁"),
            "native": {"qx": raw_url},
            "primary": {"type": "qx-rewrite", "url": raw_url, "filename": stem},
        })
    # Advertising configs
    repo2, br2 = "chxm1023/Advertising", "main"
    for p in sorted(fetch_tree(repo2, br2)):
        if "/" in p or not p.lower().endswith((".conf", ".js")):
            continue
        if is_nsfw(p):
            continue
        stem = os.path.splitext(p)[0]
        raw_url = f"https://raw.githubusercontent.com/{repo2}/{br2}/{p}"
        items.append({
            "id": f"chxm-ad-{stem.lower()}",
            "name": f"{prettify_stem(stem)} (去广告)",
            "desc": f"chxm1023 去广告规则（{p}）",
            "source": "chxm1023",
            "category": "去广告",
            "native": {"qx": raw_url},
            "primary": {"type": "qx-rewrite", "url": raw_url, "filename": stem},
        })
    return items


def collect_fmz200() -> list:
    repo, branch = "fmz200/wool_scripts", "main"
    paths = fetch_tree(repo, branch)
    merged = {}

    def reg(client: str, src_type: str, p: str):
        if is_nsfw(p):
            return
        base = os.path.basename(p)
        stem = os.path.splitext(base)[0]
        # Normalize matching key across Loon/Shadowrocket/Surge/QX
        key = re.sub(r'[^a-z0-9\u4e00-\u9fff]+', '', stem.lower())
        if not key:
            return
        raw_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{p}"
        it = merged.setdefault(key, {
            "id": f"fmz-{key}",
            "name": prettify_stem(stem),
            "desc": f"fmz200 多端插件（{stem}）",
            "source": "fmz200",
            "category": infer_category(stem, p, "去广告"),
            "native": {},
            "primary": None,
        })
        it["native"][client] = raw_url
        if not it["primary"] or client == "loon":
            it["primary"] = {"type": src_type, "url": raw_url, "filename": stem}

    for p in sorted(paths):
        low = p.lower()
        if p.startswith("Loon/plugin/") and low.endswith((".plugin", ".lpx")):
            reg("loon", "loon-plugin", p)
        elif p.startswith("Shadowrocket/module/") and low.endswith((".srmodule", ".sgmodule", ".module")):
            reg("shadowrocket", "shadowrocket-module", p)
        elif p.startswith("Surge/module/") and low.endswith((".sgmodule", ".module")):
            reg("surge", "surge-module", p)
        elif p.startswith("QuantumultX/rewrite/") and low.endswith((".snippet", ".conf")):
            reg("qx", "qx-rewrite", p)

    # Sort: top-level featured (having multi-client or well-known names) first, then alphabetical
    return sorted(merged.values(), key=lambda x: (-len(x["native"]), x["name"].lower()))


def write_readme(self_items: list, source_counts: dict, total_count: int):
    lines = [
        "# Loon & Shadowrocket 个人插件聚合中心",
        "",
        f"### 👉 [打开在线插件转换面板（自选客户端 / 搜索 / 一键导入）]({PAGES_URL})",
        "",
        "> 支持 **Loon、Shadowrocket、Surge、Quantumult X、Stash、Egern** 自由切换客户端：",
        "> 有原生版本直接给出**原生直链**；单端规则自动生成 **Script-Hub 转换链接**；全站已彻底移除并过滤 18+ 内容。",
        "",
        "---",
        "",
        "## 已聚合来源概览（每周自动同步索引）",
        "",
        "| 来源 | 说明 | 同步方式 | 收录数量 |",
        "| :--- | :--- | :--- | ---: |",
        f"| **自托管精选** | `ios151` 常规实用插件（含看东方，已修复失效链接） | 本仓库自托管 | {source_counts.get('自托管精选', 0)} |",
        f"| **ddgksf2013** | 墨鱼精品去广告 / 增强模块 | 动态引用官方最新 | {source_counts.get('ddgksf2013', 0)} |",
        f"| **Repcz** | 去广告与实用面板模块 | 动态引用官方最新 | {source_counts.get('Repcz', 0)} |",
        f"| **WeiGiegie** | 应用解锁与实用重写脚本 | 动态引用官方最新 | {source_counts.get('WeiGiegie', 0)} |",
        f"| **chxm1023** | 应用会员解锁与去广告规则 | 动态引用官方最新 | {source_counts.get('chxm1023', 0)} |",
        f"| **fmz200** | 多端全原生去广告与工具合集 | 动态引用官方最新 | {source_counts.get('fmz200', 0)} |",
        f"| **合计** | 全部已过滤 18+ | — | **{total_count}** |",
        "",
        "---",
        "",
        "## 自托管常用直链（防原仓库失效）",
        "",
        "| 名称 | 说明 | Loon 直链 | Shadowrocket 直链 |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for it in self_items:
        n = it["name"].replace("|", "\\|")
        d = it["desc"].replace("|", "\\|")
        loon_u = f"[Loon]({it['native']['loon']})" if "loon" in it["native"] else "—"
        sr_u = f"[Shadowrocket]({it['native']['shadowrocket']})" if "shadowrocket" in it["native"] else "—"
        lines.append(f"| {n} | {d} | {loon_u} | {sr_u} |")

    lines += [
        "",
        "---",
        "",
        "## 目录结构",
        "",
        "- `docs/`：GitHub Pages 交互式插件转换面板（`index.html` + `catalog.json`）",
        "- `KDF/`：看东方专属自托管目录（保持原订阅地址不变）",
        "- `Loon/` & `Shadowrocket/`：自托管常规插件与模块",
        "- `Scripts/` & `Utils/`：自托管脚本及 `Utils.js` 通用依赖库",
        "- `scripts/build_catalog.py`：零依赖索引生成脚本（配合 `.github/workflows/update-catalog.yml` 每周自动更新）",
        "",
    ]
    with open(os.path.join(ROOT_DIR, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


def main():
    all_items = []
    self_items = collect_self_hosted()
    all_items.extend(self_items)

    collectors = [
        ("ddgksf2013", collect_ddgksf2013),
        ("Repcz", collect_repcz),
        ("WeiGiegie", collect_weigiegie),
        ("chxm1023", collect_chxm1023),
        ("fmz200", collect_fmz200),
    ]
    for label, fn in collectors:
        try:
            got = fn()
            print(f"[OK] {label}: {len(got)} items")
            all_items.extend(got)
        except Exception as e:
            print(f"[WARN] {label} failed: {e}")

    source_counts = {}
    for it in all_items:
        s = it["source"]
        source_counts[s] = source_counts.get(s, 0) + 1

    catalog = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(all_items),
        "sources": source_counts,
        "items": all_items,
    }

    docs_dir = os.path.join(ROOT_DIR, "docs")
    os.makedirs(docs_dir, exist_ok=True)
    out_json = os.path.join(docs_dir, "catalog.json")
    with open(out_json, "w", encoding="utf-8", newline="\n") as f:
        json.dump(catalog, f, ensure_ascii=False, separators=(",", ":"))

    write_readme(self_items, source_counts, len(all_items))
    print(f"DONE: total={len(all_items)}, sources={source_counts}, catalog_bytes={os.path.getsize(out_json)}")


if __name__ == "__main__":
    main()
