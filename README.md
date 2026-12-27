# Loon Plugins

个人自用的 Loon 插件与脚本备份仓库（所有依赖均已本地化自包含）。

## 插件列表

### 看东方（去广告 & NBA / 电视剧视频解析）

- **Loon 插件订阅地址**：
  `
  https://raw.githubusercontent.com/hyty59/loon-plugins/main/KDF/kandonfang.plugin
  `
- **包含文件**：
  - KDF/kandonfang.plugin：Loon 插件配置
  - KDF/video-parser.js：核心解析脚本
  - Utils/Utils.js：脚本依赖工具库
- **使用说明**：
  1. 在 Loon 中导入上述插件地址并启用；
  2. 确保已开启 MitM 并信任证书；
  3. 在看东方 App 内打开 NBA 比赛或电视剧后，可访问 https://360.com/video 查看解析页面，或通过 https://360.com/nba.m3u / https://360.com/dianshi.m3u 获取 M3U 播放列表。