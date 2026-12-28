#!/usr/bin/env python3
"""
Sync self-hosted vendor mirrors (with anti-deletion protection & URL rewriting)
and build unified docs/catalog.json + README.md for hyty59/loon-plugins.

Zero external dependencies (Python 3 standard library only).
Usage:
  python3 scripts/sync_and_build.py --sync    # Sync vendors + rebuild catalog & README
  python3 scripts/sync_and_build.py           # Rebuild catalog & README from local files + dynamic sources
"""

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone

REPO_OWNER = "hyty59"
REPO_NAME = "loon-plugins"
REPO_BRANCH = "main"
REPO_RAW = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{REPO_BRANCH}"
REPO_WEB = f"https://github.com/{REPO_OWNER}/{REPO_NAME}"
PAGES_URL = f"https://{REPO_OWNER}.github.io/{REPO_NAME}/"

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGINS_DIR = os.path.join(ROOT_DIR, "plugins")
VENDORS_DIR = os.path.join(ROOT_DIR, "vendors")

# Strict 18+ / NSFW filter applied across all local & external sources
NSFW_TOKEN_RE = re.compile(
    r'(?:^|[^a-z0-9])(?:'
    r'18\+|18comic|18pcs|18top|1808|91porn|91anwang|91tv|9169|91fenglou|fenglou|'
    r'av|jav|javdb|javhd|insav|mmav|porn|porntube|xvideos|xv|nsfw|adult|'
    r'hentai|nhentai|ehentai|hanime|missav|jable|haijiao|luolita|mdsq|ydm|ydm2|'
    r'qishe|qiyoushe|qiyoushequ|fi11|hvvj0|xjh51|tlsm|hanxiucao|6lpu5|huangdou|'
    r'huangguo|huanyu|jtsp|jvid|lsp|mjgs|tangtoutiao|taoluyingshi|toplt|zimuquan|'
    r'pear|sehuatang|caoliu|tangxin|xingba|douyin18|madou|xiangjiao|bananavideo|'
    r'51cg|chigua|onlyfans|fansly|chaturbate|stripchat'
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
    return (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()


def http_get_bytes(url: str, timeout: int = 60) -> bytes:
    headers = {"User-Agent": "hyty59-loon-plugins-sync"}
    token = get_github_token()
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_json(url: str) -> dict:
    headers = {
        "User-Agent": "hyty59-loon-plugins-sync",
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


def download_zip_files(repo: str, branch: str, local_cache_zip: str = "") -> dict:
    """Return {rel_path: bytes} from GitHub zipball (or optional local cached zip)."""
    if local_cache_zip and os.path.isfile(local_cache_zip):
        raw_bytes = open(local_cache_zip, "rb").read()
    else:
        url = f"https://github.com/{repo}/archive/refs/heads/{branch}.zip"
        raw_bytes = http_get_bytes(url, timeout=90)
    files = {}
    with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            parts = info.filename.split("/", 1)
            if len(parts) < 2 or not parts[1]:
                continue
            files[parts[1]] = z.read(info.filename)
    return files


def count_existing_files(directory: str) -> int:
    if not os.path.isdir(directory):
        return 0
    return sum(len(fs) for _, _, fs in os.walk(directory))


def safe_write_mirror(dest_dir: str, new_files: dict, label: str):
    """
    Anti-deletion guard:
    If upstream suddenly returns < 30% of our existing mirrored files (e.g. repo wiped),
    keep existing local mirror untouched instead of deleting backups.
    """
    old_cnt = count_existing_files(dest_dir)
    new_cnt = len(new_files)
    if new_cnt == 0 or (old_cnt >= 10 and new_cnt < old_cnt * 0.3):
        print(f"[SAFE-KEEP] {label}: upstream returned {new_cnt} files vs local {old_cnt}; keeping local backup.")
        return
    if os.path.isdir(dest_dir):
        shutil.rmtree(dest_dir)
    for rel, content_str in new_files.items():
        fp = os.path.join(dest_dir, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(content_str)
    print(f"[SYNC-OK] {label}: mirrored {new_cnt} files -> {os.path.relpath(dest_dir, ROOT_DIR)}")


def sync_ddgksf2013(cache_dir: str = ""):
    try:
        rw_files = download_zip_files(
            "ddgksf2013/Rewrite", "master",
            os.path.join(cache_dir, "ddg_rewrite.zip") if cache_dir else "",
        )
        sc_files = download_zip_files(
            "ddgksf2013/Scripts", "master",
            os.path.join(cache_dir, "ddg_scripts.zip") if cache_dir else "",
        )
    except Exception as e:
        print(f"[SAFE-KEEP] ddgksf2013 sync failed ({e}); keeping local backup.")
        return

    re_rw = re.compile(r'https?://raw\.githubusercontent\.com/ddgksf2013/Rewrite/(?:refs/heads/)?master/', re.I)
    re_sc = re.compile(r'https?://raw\.githubusercontent\.com/ddgksf2013/Scripts/(?:refs/heads/)?master/', re.I)

    out = {}
    for rel, data in rw_files.items():
        if not rel.lower().endswith(".conf") or is_nsfw(rel):
            continue
        txt = data.decode("utf-8", errors="replace")
        txt = re_sc.sub(f"{REPO_RAW}/vendors/ddgksf2013/Scripts/", txt)
        txt = re_rw.sub(f"{REPO_RAW}/vendors/ddgksf2013/Rewrite/", txt)
        out[f"Rewrite/{rel}"] = txt

    for rel, data in sc_files.items():
        if not rel.lower().endswith((".js", ".json", ".conf", ".snippet")) or is_nsfw(rel):
            continue
        txt = data.decode("utf-8", errors="replace")
        txt = re_sc.sub(f"{REPO_RAW}/vendors/ddgksf2013/Scripts/", txt)
        txt = re_rw.sub(f"{REPO_RAW}/vendors/ddgksf2013/Rewrite/", txt)
        out[f"Scripts/{rel}"] = txt

    safe_write_mirror(os.path.join(VENDORS_DIR, "ddgksf2013"), out, "ddgksf2013")


def sync_weigiegie(cache_dir: str = ""):
    try:
        raw_files = download_zip_files(
            "WeiGiegie/666", "main",
            os.path.join(cache_dir, "weigiegie.zip") if cache_dir else "",
        )
    except Exception as e:
        print(f"[SAFE-KEEP] WeiGiegie sync failed ({e}); keeping local backup.")
        return

    re_self = re.compile(r'https?://raw\.githubusercontent\.com/WeiGiegie/666/(?:refs/heads/)?main/', re.I)
    out = {}
    for rel, data in raw_files.items():
        if "/" in rel or not rel.lower().endswith((".js", ".json")):
            continue
        if is_nsfw(rel):
            continue
        txt = data.decode("utf-8", errors="replace")
        head = "\n".join(txt.splitlines()[:25])
        if is_nsfw(head):
            continue
        txt = re_self.sub(f"{REPO_RAW}/vendors/WeiGiegie/", txt)
        out[rel] = txt

    safe_write_mirror(os.path.join(VENDORS_DIR, "WeiGiegie"), out, "WeiGiegie")


def sync_chxm1023(cache_dir: str = ""):
    try:
        rw_files = download_zip_files(
            "chxm1023/Rewrite", "main",
            os.path.join(cache_dir, "chxm_rewrite.zip") if cache_dir else "",
        )
        ad_files = download_zip_files(
            "chxm1023/Advertising", "main",
            os.path.join(cache_dir, "chxm_ad.zip") if cache_dir else "",
        )
    except Exception as e:
        print(f"[SAFE-KEEP] chxm1023 sync failed ({e}); keeping local backup.")
        return

    re_rw = re.compile(r'https?://raw\.githubusercontent\.com/chxm1023/(?:Rewrite|script)/(?:refs/heads/)?main/(?:Rewrite/)?', re.I)
    re_ad = re.compile(r'https?://raw\.githubusercontent\.com/chxm1023/Advertising/(?:refs/heads/)?main/', re.I)

    out = {}
    for rel, data in rw_files.items():
        if not rel.lower().endswith(".js"):
            continue
        if is_nsfw(rel):
            continue
        txt = data.decode("utf-8", errors="replace")
        head = "\n".join(txt.splitlines()[:25])
        if is_nsfw(head):
            continue
        txt = re_rw.sub(f"{REPO_RAW}/vendors/chxm1023/Rewrite/", txt)
        txt = re_ad.sub(f"{REPO_RAW}/vendors/chxm1023/Advertising/", txt)
        out[f"Rewrite/{rel}"] = txt

    for rel, data in ad_files.items():
        if not rel.lower().endswith((".conf", ".js")) or is_nsfw(rel):
            continue
        txt = data.decode("utf-8", errors="replace")
        head = "\n".join(txt.splitlines()[:25])
        if is_nsfw(head):
            continue
        txt = re_rw.sub(f"{REPO_RAW}/vendors/chxm1023/Rewrite/", txt)
        txt = re_ad.sub(f"{REPO_RAW}/vendors/chxm1023/Advertising/", txt)
        out[f"Advertising/{rel}"] = txt

    safe_write_mirror(os.path.join(VENDORS_DIR, "chxm1023"), out, "chxm1023")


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


def collect_self_hosted_plugins() -> list:
    merged = {}

    def ensure(key: str):
        if key not in merged:
            merged[key] = {
                "id": f"self-{key}",
                "name": "",
                "desc": "",
                "source": "自托管精选",
                "category": "实用增强",
                "hosted": True,
                "native": {},
                "primary": None,
            }
        return merged[key]

    loon_dir = os.path.join(PLUGINS_DIR, "loon")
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
            url = f"{REPO_RAW}/plugins/loon/{fn}"
            it["native"]["loon"] = url
            if not it["primary"]:
                it["primary"] = {"type": "loon-plugin", "url": url, "filename": stem}

    sr_dir = os.path.join(PLUGINS_DIR, "shadowrocket")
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
            url = f"{REPO_RAW}/plugins/shadowrocket/{fn}"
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


def collect_local_vendor_ddgksf2013() -> list:
    rw_root = os.path.join(VENDORS_DIR, "ddgksf2013", "Rewrite")
    items = []
    if not os.path.isdir(rw_root):
        return items
    for dp, _, fns in os.walk(rw_root):
        for fn in sorted(fns, key=str.lower):
            if not fn.lower().endswith(".conf"):
                continue
            rel_sub = os.path.relpath(os.path.join(dp, fn), rw_root).replace("\\", "/")
            if is_nsfw(rel_sub):
                continue
            folder = rel_sub.split("/")[0] if "/" in rel_sub else ""
            stem = os.path.splitext(fn)[0]
            raw_url = f"{REPO_RAW}/vendors/ddgksf2013/Rewrite/{rel_sub}"
            cat = "去广告" if folder.lower() == "adblock" else ("网页增强" if folder.lower() == "html" else "实用增强")
            items.append({
                "id": f"ddg-{stem.lower()}",
                "name": prettify_stem(stem),
                "desc": f"墨鱼 {folder} 模块（本地自托管防删库，含依赖脚本）",
                "source": "ddgksf2013",
                "category": cat,
                "hosted": True,
                "native": {"qx": raw_url},
                "primary": {"type": "qx-rewrite", "url": raw_url, "filename": stem},
            })
    return sorted(items, key=lambda x: x["name"].lower())


def collect_local_vendor_weigiegie() -> list:
    wg_root = os.path.join(VENDORS_DIR, "WeiGiegie")
    items = []
    if not os.path.isdir(wg_root):
        return items
    for fn in sorted(os.listdir(wg_root), key=str.lower):
        if not fn.lower().endswith(".js") or is_nsfw(fn):
            continue
        stem = os.path.splitext(fn)[0]
        raw_url = f"{REPO_RAW}/vendors/WeiGiegie/{fn}"
        items.append({
            "id": f"wg-{stem.lower()}",
            "name": prettify_stem(stem),
            "desc": f"WeiGiegie 重写脚本（{fn}，本地自托管防删库）",
            "source": "WeiGiegie",
            "category": infer_category(stem, fn, "应用解锁"),
            "hosted": True,
            "native": {"qx": raw_url},
            "primary": {"type": "qx-rewrite", "url": raw_url, "filename": stem},
        })
    return items


def collect_local_vendor_chxm1023() -> list:
    items = []
    rw_root = os.path.join(VENDORS_DIR, "chxm1023", "Rewrite")
    if os.path.isdir(rw_root):
        for fn in sorted(os.listdir(rw_root), key=str.lower):
            if not fn.lower().endswith(".js") or is_nsfw(fn):
                continue
            stem = os.path.splitext(fn)[0]
            raw_url = f"{REPO_RAW}/vendors/chxm1023/Rewrite/{fn}"
            items.append({
                "id": f"chxm-{stem.lower()}",
                "name": prettify_stem(stem),
                "desc": f"chxm1023 应用解锁（{fn}，本地自托管防删库）",
                "source": "chxm1023",
                "category": infer_category(stem, fn, "应用解锁"),
                "hosted": True,
                "native": {"qx": raw_url},
                "primary": {"type": "qx-rewrite", "url": raw_url, "filename": stem},
            })
    ad_root = os.path.join(VENDORS_DIR, "chxm1023", "Advertising")
    if os.path.isdir(ad_root):
        for fn in sorted(os.listdir(ad_root), key=str.lower):
            full = os.path.join(ad_root, fn)
            if os.path.isdir(full) or not fn.lower().endswith((".conf", ".js")) or is_nsfw(fn):
                continue
            stem = os.path.splitext(fn)[0]
            raw_url = f"{REPO_RAW}/vendors/chxm1023/Advertising/{fn}"
            items.append({
                "id": f"chxm-ad-{stem.lower()}",
                "name": f"{prettify_stem(stem)} (去广告)",
                "desc": f"chxm1023 去广告规则（{fn}，本地自托管防删库）",
                "source": "chxm1023",
                "category": "去广告",
                "hosted": True,
                "native": {"qx": raw_url},
                "primary": {"type": "qx-rewrite", "url": raw_url, "filename": stem},
            })
    return items


def collect_dynamic_repcz() -> list:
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
                "desc": f"Repcz 模块（{os.path.basename(p)}，动态同步官方最新）",
                "source": "Repcz",
                "category": infer_category(stem, p, "去广告"),
                "hosted": False,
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
                "desc": f"Repcz 重写（{os.path.basename(p)}，动态同步官方最新）",
                "source": "Repcz",
                "category": infer_category(stem, p, "去广告"),
                "hosted": False,
                "native": {},
                "primary": None,
            })
            it["native"]["qx"] = raw_url
            if not it["primary"]:
                it["primary"] = {"type": "qx-rewrite", "url": raw_url, "filename": stem}
    return sorted(merged.values(), key=lambda x: x["name"].lower())


def collect_dynamic_fmz200() -> list:
    repo, branch = "fmz200/wool_scripts", "main"
    paths = fetch_tree(repo, branch)
    merged = {}

    def reg(client: str, src_type: str, p: str):
        if is_nsfw(p):
            return
        base = os.path.basename(p)
        stem = os.path.splitext(base)[0]
        key = re.sub(r'[^a-z0-9\u4e00-\u9fff]+', '', stem.lower())
        if not key:
            return
        raw_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{p}"
        it = merged.setdefault(key, {
            "id": f"fmz-{key}",
            "name": prettify_stem(stem),
            "desc": f"fmz200 多端插件（{stem}，动态同步官方最新）",
            "source": "fmz200",
            "category": infer_category(stem, p, "去广告"),
            "hosted": False,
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

    return sorted(merged.values(), key=lambda x: (-len(x["native"]), x["name"].lower()))


def write_readme(self_items: list, source_counts: dict, hosted_count: int, total_count: int):
    kdf_loon = f"{REPO_RAW}/plugins/loon/kandonfang.plugin"
    kdf_sr = f"{REPO_RAW}/plugins/shadowrocket/kandonfang.sgmodule"
    lines = [
        "# Loon & Shadowrocket 个人插件聚合中心",
        "",
        f"### 👉 [打开在线插件转换面板（自选客户端 / 搜索 / 一键导入）]({PAGES_URL})",
        "",
        "> - 支持 **Loon、Shadowrocket、Surge、Quantumult X、Stash、Egern** 自由切换客户端（原生直链优先，其余自动 Script-Hub 转换）。",
        "> - **`自托管精选`、`ddgksf2013`、`WeiGiegie`、`chxm1023`** 均已**本地自托管备份并重写内部依赖链接**——即使原作者删库也能照常运行。",
        "> - 全站已彻底移除并自动过滤 18+ 内容；每周一自动增量同步上游新插件，遇上游删库自动保护本地备份不删。",
        "",
        "## 常用直链（看东方）",
        "",
        f"- **看东方（Loon）**：`{kdf_loon}`",
        f"- **看东方（Shadowrocket）**：`{kdf_sr}`",
        "",
        "---",
        "",
        "## 聚合来源概览（每周自动同步）",
        "",
        "| 来源 | 说明 | 托管方式 | 收录数量 |",
        "| :--- | :--- | :--- | ---: |",
        f"| **自托管精选** | 常规实用插件（含看东方，已修复所有失效依赖） | 本仓库自托管（防删库） | {source_counts.get('自托管精选', 0)} |",
        f"| **ddgksf2013** | 墨鱼精品去广告 / 增强（含 `Scripts` 依赖） | 本仓库自托管（防删库） | {source_counts.get('ddgksf2013', 0)} |",
        f"| **WeiGiegie** | 应用解锁与实用重写脚本 | 本仓库自托管（防删库） | {source_counts.get('WeiGiegie', 0)} |",
        f"| **chxm1023** | 应用会员解锁与去广告规则 | 本仓库自托管（防删库） | {source_counts.get('chxm1023', 0)} |",
        f"| **Repcz** | 去广告与实用面板模块 | 动态同步官方最新 | {source_counts.get('Repcz', 0)} |",
        f"| **fmz200** | 多端全原生去广告与工具合集 | 动态同步官方最新 | {source_counts.get('fmz200', 0)} |",
        f"| **合计** | 其中本仓库自托管防删库 **{hosted_count}** 个 | — | **{total_count}** |",
        "",
        "---",
        "",
        "## 目录结构",
        "",
        "```text",
        "loon-plugins/",
        "├── docs/           # GitHub Pages 交互式客户端转换面板 (index.html + catalog.json)",
        "├── plugins/        # 自托管精选插件 (loon/ shadowrocket/ scripts/ assets/)",
        "├── vendors/        # 三位博主本地防删库镜像 (ddgksf2013/ WeiGiegie/ chxm1023/)",
        "└── scripts/        # 零依赖防删库增量同步与索引构建脚本 (sync_and_build.py)",
        "```",
        "",
        "## 自托管精选列表",
        "",
        "| 名称 | 说明 | Loon | Shadowrocket |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for it in self_items:
        n = it["name"].replace("|", "\\|")
        d = it["desc"].replace("|", "\\|")
        loon_u = f"[导入链接]({it['native']['loon']})" if "loon" in it["native"] else "—"
        sr_u = f"[导入链接]({it['native']['shadowrocket']})" if "shadowrocket" in it["native"] else "—"
        lines.append(f"| {n} | {d} | {loon_u} | {sr_u} |")

    lines.append("")
    with open(os.path.join(ROOT_DIR, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sync", action="store_true", help="Sync upstream vendor mirrors into vendors/ before building catalog")
    parser.add_argument("--cache-dir", default="", help="Optional local zip cache directory for initial sync")
    args = parser.parse_args()

    if args.sync:
        os.makedirs(VENDORS_DIR, exist_ok=True)
        sync_ddgksf2013(args.cache_dir)
        sync_weigiegie(args.cache_dir)
        sync_chxm1023(args.cache_dir)

    all_items = []
    self_items = collect_self_hosted_plugins()
    all_items.extend(self_items)
    all_items.extend(collect_local_vendor_ddgksf2013())
    all_items.extend(collect_local_vendor_weigiegie())
    all_items.extend(collect_local_vendor_chxm1023())

    for label, fn in [("Repcz", collect_dynamic_repcz), ("fmz200", collect_dynamic_fmz200)]:
        try:
            got = fn()
            print(f"[DYNAMIC-OK] {label}: {len(got)} items")
            all_items.extend(got)
        except Exception as e:
            print(f"[WARN] {label} failed: {e}")

    source_counts = {}
    hosted_count = 0
    for it in all_items:
        s = it["source"]
        source_counts[s] = source_counts.get(s, 0) + 1
        if it.get("hosted"):
            hosted_count += 1

    catalog = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(all_items),
        "hostedTotal": hosted_count,
        "sources": source_counts,
        "items": all_items,
    }

    docs_dir = os.path.join(ROOT_DIR, "docs")
    os.makedirs(docs_dir, exist_ok=True)
    out_json = os.path.join(docs_dir, "catalog.json")
    with open(out_json, "w", encoding="utf-8", newline="\n") as f:
        json.dump(catalog, f, ensure_ascii=False, separators=(",", ":"))

    write_readme(self_items, source_counts, hosted_count, len(all_items))
    print(f"DONE: total={len(all_items)}, hosted={hosted_count}, sources={source_counts}, catalog_bytes={os.path.getsize(out_json)}")


if __name__ == "__main__":
    main()
