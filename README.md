# [高压直流电源官网](https://hvdc.nhpwr.com/)（hvdc.nhpwr.com）

济南能华机电设备有限公司 —— 高压直流电源官网（中英双语静态站）。

- 站点定位：数据中心 HVDC（240V/336V/800V）、大功率高压直流电源（10kW–1MW）、高压与特高压直流电源（1kV–250kV）、可编程高压直流电源、非标定制，以及数据中心/制氢/电镀/电容充电/实验室/老化测试解决方案。
- 静态站生成器：`gen.py`（`build.py` 调 `content.py` + `content_ext.py`，输出到 `docs/`，GitHub Pages 发布目录）
- 内容包：`content.py`（基础产品线、方案、行业、案例、技术文章、新闻、FAQ、英文站）+ `content_ext.py`（扩展产品线/产品/方案/技术文章/FAQ）
- 每日自动发文：`tools/daily_publish.py`（GitHub Actions 每天 00:20 生成 10 篇并重建、提交、IndexNow 推送；题库按产品×场景×角度自动扩展）
- 每日自动外链：`tools/daily_backlink.py`（每天 09:50 向免登录目录站提交，带冷却期与 IndexNow 每日推送）
- SEO/GEO 自检：`tools/seo_audit.py`（.github/workflows/seo-audit.yml，push 与每周一自动运行）
- HTTPS 巡检：.github/workflows/https-check.yml（每周校验证书剩余有效期与站点 200）
- 部署：GitHub Pages（main 分支 /docs 目录），CNAME = hvdc.nhpwr.com，HTTPS 由 GitHub 自动签发续期
- 索引文件：`sitemap.xml` / `robots.txt` / `llms.txt` / `llms-full.txt` / `ai-index.json` / `rss.xml`
- 询盘：`contact.html` 表单经 FormSubmit.co 发送至 18766446695@163.com（首次需在邮箱点击激活）
- 域名：西部数码 DNS 添加 `hvdc` CNAME → `nenghuadianyuan.github.io`
