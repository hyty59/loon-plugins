# Loon & Shadowrocket 插件脚本库

个人自用的 **Loon** 与 **Shadowrocket（小火箭）** 插件/模块备份与整理仓库。
整理自 `ios151/Rewrite` 备份（已去重、清理无关杂物，并将全部失效的 `ios151/Rewrite` 与 `Utils.js` 依赖链接修复为本仓库自包含直链）。

## 目录结构

- `KDF/`：看东方专属目录（保留原有订阅路径不变，含 `kandonfang.plugin`、`video-parser.js`、`m3u.js`）
- `Loon/`：Loon 专用插件（`.plugin` / `.lpx`，共 **30** 个，含 `KDF/kandonfang.plugin`）
- `Shadowrocket/`：Shadowrocket / Surge 专用模块（`.sgmodule`，共 **55** 个）
- `Scripts/`：被插件/模块引用的 JS 脚本、BoxJS 订阅与独立 QX 重写脚本（共 **321** 个）
- `Utils/`：通用依赖库 `Utils.js`
- `Assets/`：本地插件图标资源

## 1. Loon 插件列表（可直接复制直链导入）

| 名称 | 说明 | Raw 直链 |
| :--- | :--- | :--- |
| 看东方 | 看东方去广告及 NBA / 电视剧视频解析（自包含备份版） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/KDF/kandonfang.plugin` |
| AppRaven 邀请助手 | 自动注册小号并填写 AppRaven 邀请码。安装后请点击插件配置填写参数。 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/AppraveTask.lpx` |
| CAD快速看图 | CAD快速看图 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/CADReader.lpx` |
| 本机开发服务回环 | 配置[General]中添加参数 include-tun，与 bypass-tun 作用相反：让指定 IPv4 网段进入 Loon 的 TUN，具体实现参考文档：https://nsloon.app/docs/General/#include-tun | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/dev-loopback.lpx` |
| Fi11 VIP 解锁 | Fi11 VIP解锁+去广告 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/fi11.lpx` |
| 海角视频解锁VIP | 海角视频20260822 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/haijiao.lpx` |
| 海角社区 | 2025-07-24最新版 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/haijiaoshequ.plugin` |
| 黄豆短剧VIP解锁 | VIP解锁 + 去广告 + 完整播放（浏览器直接观看） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/huangdou.lpx` |
| 黄果短剧去广告 | 去广告（播放跳转/轮播/横幅/贴片） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/huangguo.lpx` |
| 幻宇星球 VIP 解锁 | 解锁 VIP | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/huanyu.lpx` |
| insav 解锁 | VIP 解锁 + 去广告 + getVideoUrl Token 替换 + 第三方播放器跳转 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/insav.lpx` |
| insav | 解锁insav全部VIP功能，去除所有广告，支持选择播放器跳转（支持BoxJS配置） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/insav.tv.lpx` |
| JAVHD解锁VIP | JAVHD视频解锁20260824 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/javhd.lpx` |
| 加藤视频 | 加藤视频vip解锁,付费视频解锁,下载,会员线路,去广告++ | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/JTSP.plugin` |
| KuWoTask.lpx |  | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/KuWoTask.lpx` |
| Lovekey键盘 | 更新日期2026-10-11 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/lovekey.lpx` |
| 洛丽塔 VIP 解锁 | VIP 解锁 + 去广告 + 付费内容解锁 (p4.sbpmlenma.cc / api2.vhmqswjb.cc) | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/luolita.lpx` |
| 麻豆社区 | https://d1skbu98kuldnf.cloudfront.net | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/mdsq.plugin` |
| moshi-pro.lpx |  | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/moshi-pro.lpx` |
| Pear视频解析 | 会员视频解析，支持选择播放器（支持BoxJS配置） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/pear.lpx` |
| porntube VIP 解锁 | VIP 解锁 + 去广告 (porntube.cool / 91porn family) | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/porntube.lpx` |
| 妻社 VIP解锁 | 解锁VIP视频/帖子、去广告弹窗、用户组提权 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/qishe.plugin` |
| qiyoushequ.lpx | VIP 解锁 + 去广告 + 完整 m3u8 + 第三方播放器跳转可选 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/qiyoushequ.lpx` |
| 人人视频4K嗅探 | 自动抓取人人视频4K播放地址，并调用外部播放器。 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/RRSP.lpx` |
| 套路SM VIP解锁 | 播放完整视频 SenPlayer 下载 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/tlsm.lpx` |
| 瑟瑟视频--Eric | Safari浏览器播放，50度灰网页内可直接播放，汤头条和小蓝视频需进行跳转后播放；海角社区,91pron,91短视频,暗网禁区,黑料社,51动漫,妻友,每日大赛,tiktok成人版,AI色色,水果派,pronhub等APP内直接观看无需跳转 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/Ts.plugin` |
| Tangtoutiao | Tangtoutiao | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/ttt.plugin` |
| xjh51 香蕉视频 | VIP 视频解锁 + 去广告 + 外部播放器 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/xjh51.lpx` |
| ydm-淫荡猫 | 3.29最新版 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/ydm.plugin` |
| Yu9191 → ios151 链接重定向 | 旧号 Yu9191 已迁移至 ios151，访问 raw / github 旧路径时自动 302 到新号 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Loon/YuRedirect.lpx` |

## 2. Shadowrocket 模块列表（`.sgmodule`，可直接复制直链导入）

| 名称 | 说明 | Raw 直链 |
| :--- | :--- | :--- |
| 1808.online | 解锁会员视频 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/1808.sgmodule` |
| 含羞草去广告 & 视频解锁 | 去广告 / 视频解锁 (m3u8 请求去除时间限制 → 完整播放) | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/6lpu5.sgmodule` |
| 91暗网 | 6.27最新域名 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/91anwang.sgmodule` |
| AGC | AGC解锁会员1-17 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/AGC.sgmodule` |
| AppRaven 邀请助手 | 自动注册小号并填写 AppRaven 邀请码。 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/AppraveTask.sgmodule` |
| bbaabbyy | bbaabbyy | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/bbaabbyy.sgmodule` |
| CAD快速看图 | CAD快速看图 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/CADReader.sgmodule` |
| Carrot解锁订阅 | 需要试用或者订阅到期 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/carrot.sgmodule` |
| Fi11 VIP 解锁 | Fi11 解锁 VIP 视频 + 去广告 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/fi11.sgmodule` |
| 海角视频解锁VIP | 海角视频20260822 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/haijiao.sgmodule` |
| 黄豆短剧VIP解锁 | VIP解锁 + 去广告 + 完整播放（浏览器直接观看） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/huangdou.sgmodule` |
| 黄果短剧去广告 | 去广告（播放跳转/轮播/横幅/贴片） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/huangguo.sgmodule` |
| 幻宇星球 VIP 解锁 | 解锁 VIP | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/huanyu.sgmodule` |
| ins社区 | ins | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/ins.sgmodule` |
| insav 解锁 | 去除广告,解锁视频 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/insav.sgmodule` |
| insav | 解锁insav全部VIP功能，去除广告，支持选择播放器跳转（支持BoxJS配置） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/insav.tv.sgmodule` |
| IPPure Panel | 显示 IPPure 欺诈分数、IP 信息以及当前节点名称。参考StashNetworks | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/IPPure.sgmodule` |
| JAVHD解锁VIP | JAVHD视频解锁20260824 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/javhd.sgmodule` |
| 加藤视频 | jtsp | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/jtsp.sgmodule` |
| 看东方 | 看东方去广告及 NBA / 电视剧视频解析（自包含备份版） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/kandonfang.sgmodule` |
| 快对答案 | 快对答案获取 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/kd.sgmodule` |
| 看理想VIP解锁 | 解锁看理想VIP会员功能，免费脚本请勿贩卖 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/klx.sgmodule` |
| 酷狗音乐会员解锁 | 解锁酷狗音乐会员功能，包括VIP歌曲、无损音质、去广告、皮肤等 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/KuGou.sgmodule` |
| 酷我音乐签到 | 酷我音乐自动签到、领金币、抽奖等任务 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/KuWoTask.sgmodule` |
| 蓝基因医学 | 20250126最新 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/lanjiyin.sgmodule` |
| linearitcurve | linearitcurve解锁订阅 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/linearitcurve.sgmodule` |
| lovekey.sgmodule |  | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/lovekey.sgmodule` |
| 洛丽塔 VIP 解锁 | VIP 解锁 + 去广告 + 付费内容解锁 (p4.sbpmlenma.cc / api2.vhmqswjb.cc) | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/luolita.sgmodule` |
| m3u8 | https://958.xqhjej.com的GV | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/m3u8.sgmodule` |
| 咪咕视频 | 伟人 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/MGSP.sgmodule` |
| 面具公社 | 18+ | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/MJGS.sgmodule` |
| 麦咭TV | 麦咭TV | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/MJTV.sgmodule` |
| Moshi | 4.2.0 买断永久 Pro（需 patched jsbundle） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/moshi-pro.sgmodule` |
| Pear视频解析 | 会员视频解析，支持选择播放器（支持BoxJS配置） | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/pear.sgmodule` |
| 适配可莉插件中心 | 支持可莉插件中心的插件给Surge使用; 非Loon用户切勿反馈插件任何问题，尊重原创; 使用前请先添加ScriptHub模块. 插件中心网址 https://pluginhub.kelee.one | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/pluginhub.sgmodule` |
| porntube VIP 解锁 | VIP 解锁 + 去广告 (porntube.cool / 91porn family) | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/porntube.sgmodule` |
| porntube VIP 解锁 | API 解密改写 + 前端伪登录 + 去广告 (porntube.cool / 91porn family) | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/porntube.shadowrocket.sgmodule` |
| 妻社 VIP解锁 | 解锁VIP视频/帖子、去广告弹窗、用户组提权 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/qishe.sgmodule` |
| qiyoushequ.sgmodule | VIP 解锁 + 去广告 + 完整 m3u8 + 第三方播放器跳转可选 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/qiyoushequ.sgmodule` |
| Revenuecat | Revenuecat | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/Reven.sgmodule` |
| 人人视频 | 频道获取每日最新Token..UMID | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/RRSP.sgmodule` |
| 时空壁纸 | 获取会员图片 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/skbz.sgmodule` |
| Speedtest 广告vip & 净化 | 去广告会员权益，移除广告，需登录 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/speedtest.sgmodule` |
| Tangtoutiao | Tangtoutiao | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/Tangtoutiao.sgmodule` |
| TgRedirect.sgmodule |  | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/TgRedirect.sgmodule` |
| 套路SM VIP解锁 | 播放完整视频；SenPlayer 下载 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/tlsm.sgmodule` |
| Topluntan | Topluntan | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/TOPlt.sgmodule` |
| xfbs | xfbs | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/xfbs.sgmodule` |
| xgn | xgn | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/xgn.sgmodule` |
| xjh51 香蕉视频 | VIP 视频解锁 + 去广告 + 外部播放器 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/xjh51.sgmodule` |
| XV暗网破解 | XV暗网视频解锁，去广告，永久VIP | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/xv.sgmodule` |
| ydm-淫荡猫 | 4.17最新版 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/ydm.sgmodule` |
| ydm | 小火箭专用模块 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/ydm2.sgmodule` |
| Yu9191 → ios151 链接重定向 | 旧号 Yu9191 已迁移至 ios151，访问 raw / github 旧路径时自动 302 到新号 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/YuRedirect.sgmodule` |
| yyjy1 | yyjy1 | `https://raw.githubusercontent.com/hyty59/loon-plugins/main/Shadowrocket/yyjy1.sgmodule` |

## 3. Scripts 目录概览（独立脚本 / QX 重写 / 依赖脚本）

| 分类目录 | 文件数 | 浏览链接 |
| :--- | :--- | :--- |
| `(根目录独立脚本)` | 165 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts) |
| `1808` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/1808) |
| `AD` | 1 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/AD) |
| `BiliBili` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/BiliBili) |
| `dist` | 1 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/dist) |
| `haijiao` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/haijiao) |
| `Hanxiucao` | 1 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/Hanxiucao) |
| `huangdouduanju` | 4 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/huangdouduanju) |
| `huangguoduanju` | 3 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/huangguoduanju) |
| `huanyu` | 4 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/huanyu) |
| `hvvj0` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/hvvj0) |
| `insav-tv` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/insav-tv) |
| `itunes` | 85 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/itunes) |
| `javhd` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/javhd) |
| `lsp` | 8 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/lsp) |
| `luolita` | 3 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/luolita) |
| `m3u8` | 14 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/m3u8) |
| `moshi` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/moshi) |
| `porntube` | 8 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/porntube) |
| `qishe` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/qishe) |
| `qiyoushe` | 3 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/qiyoushe) |
| `wuyouyunpan` | 2 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/wuyouyunpan) |
| `xjh51` | 3 | [查看目录](https://github.com/hyty59/loon-plugins/tree/main/Scripts/xjh51) |

> 提示：纯 QX 格式脚本如需在 Loon 或 Shadowrocket 中使用，可配合 Script-Hub 转换，或直接按需封装为插件/模块。
