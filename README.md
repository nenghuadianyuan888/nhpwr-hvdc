# 数据中心 HVDC 电源官网（hvdc.nhpwr.com）

济南能华机电设备有限公司 —— 数据中心HVDC高压直流电源 / 数据中心逆变电源 / 数据中心DC-DC电源 官网。

- 静态站生成器：`gen.py`（`build.py` 调 `content.py` 内容包，输出到 `docs/`（GitHub Pages 发布目录））
- 内容包：`content.py`（产品、方案、行业、典型配置、技术文章、新闻、FAQ、关于我们、英文站）
- 每日自动发文：`tools/daily_publish.py`（GitHub Actions 每天 00:20 生成 10 篇并重建、提交、IndexNow 推送）
- 每日自动外链：`tools/daily_backlink.py`（每天 09:50 向免登录目录站提交并 ping Bing）
- 部署：GitHub Pages（main 分支 /docs 目录），CNAME = hvdc.nhpwr.com，HTTPS 由 GitHub 自动签发续期
- 索引文件：`sitemap.xml` / `robots.txt` / `llms.txt` / `ai-index.json` / `rss.xml`
- 询盘：`contact.html` 表单经 FormSubmit.co 发送至 18766446695@163.com（首次需在邮箱点击激活）
- 域名：西部数码 DNS 添加 `hvdc` CNAME → `nenghuadianyuan.github.io`
