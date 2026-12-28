# Loon & Shadowrocket 个人插件聚合中心

### 👉 [打开在线插件转换面板（自选客户端 / 搜索 / 一键导入）](https://hyty59.github.io/loon-plugins/)

> - 支持 **Loon、Shadowrocket、Surge、Quantumult X、Stash、Egern** 自由切换客户端（原生直链优先，其余自动 Script-Hub 转换）。
> - **`自托管精选`、`ddgksf2013`、`WeiGiegie`、`chxm1023`** 均已**本地自托管备份并重写内部依赖链接**——即使原作者删库也能照常运行。
> - 全站已彻底移除并自动过滤 18+ 内容；每三天自动增量同步上游新插件，遇上游删库自动保护本地备份不删。

## 常用直链（看东方）

- **看东方（Loon）**：`https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/kandonfang.plugin`
- **看东方（Shadowrocket）**：`https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/kandonfang.sgmodule`

---

## 聚合来源概览（每三天自动同步）

| 来源 | 说明 | 托管方式 | 收录数量 |
| :--- | :--- | :--- | ---: |
| **自托管精选** | 常规实用插件（含看东方，已修复所有失效依赖） | 本仓库自托管（防删库） | 27 |
| **ddgksf2013** | 墨鱼精品去广告 / 增强（含 `Scripts` 依赖） | 本仓库自托管（防删库） | 34 |
| **WeiGiegie** | 应用解锁与实用重写脚本 | 本仓库自托管（防删库） | 360 |
| **chxm1023** | 应用会员解锁与去广告规则 | 本仓库自托管（防删库） | 341 |
| **Repcz** | 去广告与实用面板模块 | 动态同步官方最新 | 28 |
| **fmz200** | 多端全原生去广告与工具合集 | 动态同步官方最新 | 753 |
| **合计** | 其中本仓库自托管防删库 **762** 个 | — | **1543** |

---

## 目录结构

```text
loon-plugins/
├── docs/           # GitHub Pages 交互式客户端转换面板 (index.html + catalog.json)
├── plugins/        # 自托管精选插件 (loon/ shadowrocket/ scripts/ assets/)
├── vendors/        # 三位博主本地防删库镜像 (ddgksf2013/ WeiGiegie/ chxm1023/)
└── scripts/        # 零依赖防删库增量同步与索引构建脚本 (sync_and_build.py)
```

## 自托管精选列表

| 名称 | 说明 | Loon | Shadowrocket |
| :--- | :--- | :--- | :--- |
| 看东方 | 看东方去广告及 NBA / 电视剧视频解析（自包含备份版） | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/kandonfang.plugin) | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/kandonfang.sgmodule) |
| AGC | AGC解锁会员1-17 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/AGC.sgmodule) |
| AppRaven 邀请助手 | 自动注册小号并填写 AppRaven 邀请码。安装后请点击插件配置填写参数。 | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/AppraveTask.lpx) | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/AppraveTask.sgmodule) |
| bbaabbyy | bbaabbyy | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/bbaabbyy.sgmodule) |
| CAD快速看图 | CAD快速看图 | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/CADReader.lpx) | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/CADReader.sgmodule) |
| Carrot解锁订阅 | 需要试用或者订阅到期 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/carrot.sgmodule) |
| IPPure Panel | 显示 IPPure 欺诈分数、IP 信息以及当前节点名称。参考StashNetworks | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/IPPure.sgmodule) |
| KuWoTask | 酷我音乐自动签到、领金币、抽奖等任务 | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/KuWoTask.lpx) | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/KuWoTask.sgmodule) |
| linearitcurve | linearitcurve解锁订阅 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/linearitcurve.sgmodule) |
| Lovekey键盘 | 更新日期2026-10-11 | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/lovekey.lpx) | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/lovekey.sgmodule) |
| moshi pro | 4.2.0 买断永久 Pro（需 patched jsbundle） | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/moshi-pro.lpx) | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/moshi-pro.sgmodule) |
| Revenuecat | Revenuecat | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/Reven.sgmodule) |
| Speedtest 广告vip & 净化 | 去广告会员权益，移除广告，需登录 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/speedtest.sgmodule) |
| TgRedirect | 自托管修复版插件（零外部失效依赖） | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/TgRedirect.sgmodule) |
| xfbs | xfbs | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/xfbs.sgmodule) |
| xgn | xgn | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/xgn.sgmodule) |
| yyjy1 | yyjy1 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/yyjy1.sgmodule) |
| 人人视频4K嗅探 | 自动抓取人人视频4K播放地址，并调用外部播放器。 | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/RRSP.lpx) | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/RRSP.sgmodule) |
| 咪咕视频 | 伟人 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/MGSP.sgmodule) |
| 快对答案 | 快对答案获取 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/kd.sgmodule) |
| 时空壁纸 | 获取会员图片 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/skbz.sgmodule) |
| 本机开发服务回环 | 配置[General]中添加参数 include-tun，与 bypass-tun 作用相反：让指定 IPv4 网段进入 Loon 的 TUN，具体实现参考文档：https://nsloon.app/docs/General/#include-tun | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/loon/dev-loopback.lpx) | — |
| 看理想VIP解锁 | 解锁看理想VIP会员功能，免费脚本请勿贩卖 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/klx.sgmodule) |
| 蓝基因医学 | 20250126最新 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/lanjiyin.sgmodule) |
| 适配可莉插件中心 | 支持可莉插件中心的插件给Surge使用; 非Loon用户切勿反馈插件任何问题，尊重原创; 使用前请先添加ScriptHub模块. 插件中心网址 https://pluginhub.kelee.one | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/pluginhub.sgmodule) |
| 酷狗音乐会员解锁 | 解锁酷狗音乐会员功能，包括VIP歌曲、无损音质、去广告、皮肤等 | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/KuGou.sgmodule) |
| 麦咭TV | 麦咭TV | — | [导入链接](https://raw.githubusercontent.com/hyty59/loon-plugins/main/plugins/shadowrocket/MJTV.sgmodule) |
