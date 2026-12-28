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
    r'av|jav|javdb|javhd|javbus|javlibrary|supjav|netflav|insav|mmav|'
    r'porn|pornhub|porntube|youporn|redtube|xvideos|xhamster|xnxx|spankbang|eporner|'
    r'xv|nsfw|adult|rule34|brazzers|'
    r'hentai|nhentai|ehentai|hanime|missav|jable|haijiao|luolita|mdsq|ydm|ydm2|'
    r'qishe|qiyoushe|qiyoushequ|fi11|hvvj0|xjh51|tlsm|hanxiucao|6lpu5|huangdou|'
    r'huangguo|huanyu|jtsp|jvid|lsp|mjgs|tangtoutiao|taoluyingshi|toplt|zimuquan|'
    r'pear|sehuatang|caoliu|tangxin|xingba|douyin18|madou|xiangjiao|bananavideo|'
    r'51cg|chigua|onlyfans|fansly|chaturbate|stripchat'
    r')(?:$|[^a-z0-9])',
    re.IGNORECASE,
)

NSFW_CN_RE = re.compile(
    r'18\+|🔞|成人|色情|情色|无码|女优|黄片|里番|禁漫|绅士漫|本子|约炮|裸聊|福利姬|福利视频|'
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
        if is_nsfw("\n".join(txt.splitlines()[:25])):
            continue
        txt = re_sc.sub(f"{REPO_RAW}/vendors/ddgksf2013/Scripts/", txt)
        txt = re_rw.sub(f"{REPO_RAW}/vendors/ddgksf2013/Rewrite/", txt)
        out[f"Rewrite/{rel}"] = txt

    for rel, data in sc_files.items():
        if not rel.lower().endswith((".js", ".json", ".conf", ".snippet")) or is_nsfw(rel):
            continue
        txt = data.decode("utf-8", errors="replace")
        if is_nsfw("\n".join(txt.splitlines()[:25])):
            continue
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
    name, desc, cat, icon = "", "", "", ""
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
                elif s.startswith("#!icon="):
                    u = s.split("=", 1)[1].strip()
                    if u.startswith("http") and "ios151/-" not in u.lower():
                        icon = u
    except Exception:
        pass
    return name, desc, cat, icon


# Curated aliases: Chinese / pinyin / abbreviations -> canonical icon lookup keys
ICON_ALIASES = {
    "kandonfang": "bestv", "看东方": "bestv", "百视tv": "bestv", "kdf": "bestv",
    "qqmusic": "qqmusic", "qq音乐": "qqmusic", "q音乐": "qqmusic",
    "kugou": "kugou", "酷狗": "kugou", "kugoumusic": "kugou",
    "kuwo": "kuwo", "kuwotask": "kuwo", "酷我": "kuwo",
    "netease": "neteasemusic", "neteasemusic": "neteasemusic", "网易云": "neteasemusic", "wyy": "neteasemusic",
    "ximalaya": "ximalaya", "xmly": "ximalaya", "himalaya": "ximalaya", "喜马拉雅": "ximalaya",
    "12306": "12306", "12123": "12123",
    "amap": "amap", "autonavi": "amap", "高德": "amap", "gaode": "amap",
    "weibo": "weibo", "weibolite": "weibo", "微博": "weibo", "wb": "weibo",
    "bilibili": "bilibili", "bilibilicomics": "bilibili", "blbl": "bilibili", "blblhd": "bilibili", "b站": "bilibili",
    "wechat": "wechat", "wechatminiads": "wechat", "applet": "wechat", "微信": "wechat", "wx": "wechat",
    "alipay": "alipay", "支付宝": "alipay", "zfb": "alipay",
    "zhihu": "zhihu", "知乎": "zhihu",
    "douban": "douban", "豆瓣": "douban",
    "xiaohongshu": "xiaohongshu", "xhs": "xiaohongshu", "小红书": "xiaohongshu", "redbook": "xiaohongshu",
    "douyin": "douyin", "抖音": "douyin", "tiktok": "tiktok",
    "meituan": "meituan", "美团": "meituan",
    "taobao": "taobao", "淘宝": "taobao",
    "jd": "jd", "jingdong": "jd", "京东": "jd",
    "pdd": "pinduoduo", "pinduoduo": "pinduoduo", "拼多多": "pinduoduo",
    "baidu": "baidu", "baidudisk": "baidunetdisk", "baidunetdisk": "baidunetdisk", "百度": "baidu", "百度网盘": "baidunetdisk",
    "iqiyi": "iqiyi", "爱奇艺": "iqiyi",
    "youku": "youku", "优酷": "youku",
    "mgtv": "mgtv", "芒果": "mgtv",
    "mgsp": "miguvideo", "migu": "miguvideo", "咪咕": "miguvideo",
    "rrsp": "rrsp", "人人视频": "rrsp",
    "cadreader": "cad", "cad": "cad", "cad快速看图": "cad",
    "ithome": "ithome", "it之家": "ithome",
    "cainiao": "cainiao", "菜鸟": "cainiao",
    "ctrip": "ctrip", "携程": "ctrip",
    "didi": "didi", "滴滴": "didi",
    "eleme": "eleme", "饿了么": "eleme",
    "wps": "wps", "camscanner": "camscanner", "扫描全能王": "camscanner",
    "caiyun": "caiyunweather", "caiyuntianqi": "caiyunweather", "彩云": "caiyunweather",
    "speedtest": "speedtest",
    "telegram": "telegram", "tgredirect": "telegram", "tg": "telegram",
    "youtube": "youtube", "spotify": "spotify", "netflix": "netflix",
    "twitter": "twitter", "reddit": "reddit", "reddittranslation": "reddit",
    "emby": "emby", "embyplugin": "emby", "embycrack": "emby",
    "testflight": "testflight", "autojointf": "testflight", "forceinstalltf": "testflight",
    "revenuecat": "revenuecat", "reven": "revenuecat",
    "adguard": "adguard", "google": "google", "endlessgoogle": "google",
    "httpdns": "httpdns", "blockhttpdns": "httpdns",
    "kuaidui": "kuaidui", "kd": "kuaidui", "快对": "kuaidui",
    "kanlixiang": "kanlixiang", "klx": "kanlixiang", "看理想": "kanlixiang",
    "lanjiyin": "lanjiyin", "蓝基因": "lanjiyin",
    "lovekey": "lovekey", "appraven": "appraven", "appravetask": "appraven",
    "carrot": "carrot", "familymart": "familymart", "全家": "familymart",
    "115": "115", "aliyun": "aliyundrive", "aliyundrive": "aliyundrive", "阿里云": "aliyundrive",
    "quark": "quark", "夸克": "quark", "uc": "uc",
    "qidian": "qidian", "起点": "qidian", "fanqie": "fanqienovel", "番茄": "fanqienovel",
    "keep": "keep", "baimiao": "baimiao", "白描": "baimiao",
    "duolingo": "duolingo", "多邻国": "duolingo", "notion": "notion",
    "coolapk": "coolapk", "酷安": "coolapk", "hupu": "hupu", "虎扑": "hupu",
    "nga": "nga", "tieba": "tieba", "贴吧": "tieba",
    "chelaile": "chelaile", "车来了": "chelaile",
    "qichezhijia": "autohome", "autohome": "autohome", "汽车之家": "autohome",
    "dongchedi": "dongchedi", "懂车帝": "dongchedi",
    "mafengwo": "mafengwo", "马蜂窝": "mafengwo",
    "xianyu": "xianyu", "闲鱼": "xianyu", "goofish": "xianyu",
    "smzdm": "smzdm", "什么值得买": "smzdm",
    "fliggy": "fliggy", "飞猪": "fliggy",
    "feishu": "feishu", "飞书": "feishu", "dingtalk": "dingtalk", "钉钉": "dingtalk",
    "qq": "qq", "qqbrowser": "qqbrowser", "qqmail": "qqmail",
    "moji": "mojiweather", "墨迹": "mojiweather",
    "buka": "buka", "manhua": "bilibilicomics",
    "v2ex": "v2ex", "github": "github", "openai": "openai", "chatgpt": "openai",
    "claude": "claude", "gemini": "gemini",
    "blockads": "adblock", "appad": "adblock", "admodule": "adblock",
    "ippure": "ip", "devloopback": "boxjs", "pluginhub": "loon",
}


DIRECT_ICONS = {
    "kandonfang": "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/21/93/21/2193219b-a52d-6773-95b3-c05bf1ca6337/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/100x100bb.jpg",
    "mjtv": "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/d0/e9/8e/d0e98e54-6585-4afc-9fcd-c2057eb404c3/AppIcon-0-0-1x_U007emarketing-0-6-0-85-220.png/100x100bb.jpg",
    "mgsp": "https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/7b/93/17/7b9317a0-7c29-3417-fe53-2a40ab9256d6/AppIcon-0-0-1x_U007epad-0-1-0-sRGB-85-220.png/100x100bb.jpg",
    "lanjiyin": "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/08/99/cb/0899cbb5-b8cd-391d-adcd-3215ed88aec7/AppIcon-0-0-1x_U007emarketing-0-8-0-sRGB-85-220.png/100x100bb.jpg",
    "klx": "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/5b/6a/7f/5b6a7fc1-ec3e-ea16-1377-b0555920c0c0/AppIcon-0-0-1x_U007epad-0-9-0-85-220.png/100x100bb.jpg",
    "kd": "https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/5d/2e/8e/5d2e8e19-e2ec-3bda-b13a-0e35fd021405/AppIcon-0-0-1x_U007epad-0-1-0-85-220.png/100x100bb.jpg",
}


def parse_script_header(filepath: str) -> tuple:
    """Extract readable Chinese/English title & desc from WeiGiegie / chxm1023 JS header comments."""
    title, desc = "", ""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            head_lines = f.read().splitlines()[:25]
        for line in head_lines:
            s = line.strip().lstrip("/*#").strip()
            for prefix in ("项目名称：", "项目名称:", "应用名称：", "应用名称:", "脚本名称：", "脚本名称:", "#!name=", "name="):
                if s.startswith(prefix) and not title:
                    val = s[len(prefix):].strip().strip("[]【】")
                    if val and len(val) <= 48:
                        title = val
            for prefix in ("脚本功能：", "脚本功能:", "#!desc=", "desc="):
                if s.startswith(prefix) and not desc:
                    val = s[len(prefix):].strip()
                    if val:
                        desc = val[:80]
        if not title and desc:
            # Use leading segment of 脚本功能 as clean title
            seg = re.split(r'[，,。；;（(\s]+', desc)[0].strip()
            if 2 <= len(seg) <= 28:
                title = seg
    except Exception:
        pass
    return title, desc


def norm_icon_key(s: str) -> str:
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]+', '', (s or "").lower())


def build_icon_index() -> dict:
    """
    Build {normalized_key: raw_icon_url} from top open-source App icon repositories.
    Priority: fmz200 icons/apps -> luestr/IconResource (120px then 1024px) -> Orz-3/mini Color.
    """
    index = {}

    def add(key: str, url: str):
        k = norm_icon_key(key)
        if k and k not in index:
            index[k] = url

    sources = [
        ("fmz200/wool_scripts", "main", ["icons/apps/", "icons/bank/"]),
        ("luestr/IconResource", "main", ["App_icon/120px/", "Other_icon/120px/", "Website_icon/120px/", "App_icon/1024px/"]),
        ("Orz-3/mini", "master", ["Color/"]),
    ]
    for repo, branch, prefixes in sources:
        try:
            paths = fetch_tree(repo, branch)
        except Exception as e:
            print(f"[WARN] icon index {repo} failed: {e}")
            continue
        # Respect prefix priority order
        for pref in prefixes:
            for p in paths:
                if not p.startswith(pref):
                    continue
                if not p.lower().endswith((".png", ".jpg", ".webp")):
                    continue
                stem = os.path.splitext(os.path.basename(p))[0]
                url = f"https://raw.githubusercontent.com/{repo}/{branch}/{p}"
                add(stem, url)
    print(f"[ICON-INDEX] loaded {len(index)} unique icon keys")
    return index


def resolve_icon(item: dict, icon_index: dict) -> str:
    # 1. Keep valid explicit icon from plugin metadata or direct curated icon
    if item.get("icon"):
        return item["icon"]
    fn_key = norm_icon_key((item.get("primary") or {}).get("filename", ""))
    if fn_key in DIRECT_ICONS:
        return DIRECT_ICONS[fn_key]

    raw_candidates = []
    if item.get("primary") and item["primary"].get("filename"):
        raw_candidates.append(item["primary"]["filename"])
    if item.get("name"):
        raw_candidates.append(item["name"])

    # Clean suffixes like _remove_ads, Ads, Pro, VIP, Task, Unlock, Crack
    strip_re = re.compile(
        r'(?:_?remove_?ads|adblock|ads|ad|vip|pro|unlock|crack|task|module|plugin|rewrite|script|lite|hd|beta|v\d+|去广告|解锁|会员|签到|净化|增强|破解|脚本)+$',
        re.IGNORECASE,
    )

    keys_to_try = []
    for cand in raw_candidates:
        nk = norm_icon_key(cand)
        if nk:
            keys_to_try.append(nk)
            if nk in ICON_ALIASES:
                keys_to_try.append(ICON_ALIASES[nk])
        # Stripped version
        stripped = strip_re.sub("", cand.strip())
        sk = norm_icon_key(stripped)
        if sk and sk != nk:
            keys_to_try.append(sk)
            if sk in ICON_ALIASES:
                keys_to_try.append(ICON_ALIASES[sk])
        # Split tokens (Chinese & English)
        for tok in re.split(r'[\s_\-\.\/\(\)（）]+', cand):
            tk = norm_icon_key(tok)
            if len(tk) >= 2:
                if tk in ICON_ALIASES:
                    keys_to_try.append(ICON_ALIASES[tk])
                keys_to_try.append(tk)

    # Check alias substring hits for Chinese app names inside name/desc
    hay = f"{item.get('name', '')} {item.get('primary', {}).get('filename', '')}".lower()
    for alias, target in ICON_ALIASES.items():
        if len(alias) >= 2 and alias in hay:
            keys_to_try.append(target)

    # Exact match in icon_index
    for k in keys_to_try:
        if k in icon_index:
            return icon_index[k]

    return ""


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
            n, d, c, ic = parse_local_meta(os.path.join(loon_dir, fn))
            if is_nsfw(f"{fn} {n} {d} {c}"):
                continue
            it = ensure(key)
            if not it["name"]:
                it["name"] = n or prettify_stem(stem)
            if not it["desc"] and d:
                it["desc"] = d
            if not it.get("icon") and ic:
                it["icon"] = ic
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
            n, d, c, ic = parse_local_meta(os.path.join(sr_dir, fn))
            if is_nsfw(f"{fn} {n} {d} {c}"):
                continue
            it = ensure(key)
            if not it["name"]:
                it["name"] = n or prettify_stem(stem)
            if not it["desc"] and d:
                it["desc"] = d
            if not it.get("icon") and ic:
                it["icon"] = ic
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
        fp = os.path.join(wg_root, fn)
        title, desc = parse_script_header(fp)
        if is_nsfw(f"{title} {desc}"):
            continue
        stem = os.path.splitext(fn)[0]
        raw_url = f"{REPO_RAW}/vendors/WeiGiegie/{fn}"
        display = title or prettify_stem(stem)
        items.append({
            "id": f"wg-{stem.lower()}",
            "name": display,
            "desc": desc or f"WeiGiegie 重写脚本（{fn}，本地自托管防删库）",
            "source": "WeiGiegie",
            "category": infer_category(f"{display} {desc}", fn, "应用解锁"),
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
            fp = os.path.join(rw_root, fn)
            if os.path.isdir(fp) or not fn.lower().endswith(".js") or is_nsfw(fn):
                continue
            title, desc = parse_script_header(fp)
            if is_nsfw(f"{title} {desc}"):
                continue
            stem = os.path.splitext(fn)[0]
            raw_url = f"{REPO_RAW}/vendors/chxm1023/Rewrite/{fn}"
            display = title or prettify_stem(stem)
            items.append({
                "id": f"chxm-{stem.lower()}",
                "name": display,
                "desc": desc or f"chxm1023 应用解锁（{fn}，本地自托管防删库）",
                "source": "chxm1023",
                "category": infer_category(f"{display} {desc}", fn, "应用解锁"),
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
            title, desc = parse_script_header(full)
            if is_nsfw(f"{title} {desc}"):
                continue
            stem = os.path.splitext(fn)[0]
            raw_url = f"{REPO_RAW}/vendors/chxm1023/Advertising/{fn}"
            display = f"{title} (去广告)" if title else f"{prettify_stem(stem)} (去广告)"
            items.append({
                "id": f"chxm-ad-{stem.lower()}",
                "name": display,
                "desc": desc or f"chxm1023 去广告规则（{fn}，本地自托管防删库）",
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
        "> - 全站已彻底移除并自动过滤 18+ 内容；每三天自动增量同步上游新插件，遇上游删库自动保护本地备份不删。",
        "",
        "## 常用直链（看东方）",
        "",
        f"- **看东方（Loon）**：`{kdf_loon}`",
        f"- **看东方（Shadowrocket）**：`{kdf_sr}`",
        "",
        "---",
        "",
        "## 聚合来源概览（每三天自动同步）",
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

    icon_index = build_icon_index()
    icon_matched = 0
    source_counts = {}
    hosted_count = 0
    for it in all_items:
        ic = resolve_icon(it, icon_index)
        if ic:
            it["icon"] = ic
            icon_matched += 1
        s = it["source"]
        source_counts[s] = source_counts.get(s, 0) + 1
        if it.get("hosted"):
            hosted_count += 1

    catalog = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(all_items),
        "hostedTotal": hosted_count,
        "iconMatched": icon_matched,
        "sources": source_counts,
        "items": all_items,
    }

    docs_dir = os.path.join(ROOT_DIR, "docs")
    os.makedirs(docs_dir, exist_ok=True)
    out_json = os.path.join(docs_dir, "catalog.json")
    with open(out_json, "w", encoding="utf-8", newline="\n") as f:
        json.dump(catalog, f, ensure_ascii=False, separators=(",", ":"))

    write_readme(self_items, source_counts, hosted_count, len(all_items))
    print(f"DONE: total={len(all_items)}, hosted={hosted_count}, icon_matched={icon_matched}/{len(all_items)}, sources={source_counts}, catalog_bytes={os.path.getsize(out_json)}")


if __name__ == "__main__":
    main()
