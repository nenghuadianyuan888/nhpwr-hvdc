# SEO / GEO / AI 搜索自检报告（hvdc.nhpwr.com）

参考 GitHub 上的 GEO/SEO 开源 skill 检查项：GEO-Content-Optimizer-Skill（结构、Schema、单页体检）、
awesome-seo-geo-skills 清单、agent-ready-geo（llms.txt / llms-full.txt / AI 索引）与本项目自研脚本 `tools/seo_audit.py`。

## 已落实
- 每页唯一 title（≤65 字）与 description（≥60 字符），全部生成页面通过脚本检查（0 错误 0 警告）。
- 每页 canonical、hreflang（zh-CN / en / x-default）、Open Graph 与 Twitter Card。
- 每页 banner（page-hero 或首页 hero），图为透明底产品 PNG。
- 全站 JSON-LD：Organization + 产品/方案/线页 FAQPage + 面包屑 BreadcrumbList + 技术文章 TechArticle + 新闻 NewsArticle。
- AI/GEO 索引：sitemap.xml、robots.txt（对 GPTBot / OAI-SearchBot / ClaudeBot / PerplexityBot / Google-Extended / Bytespider / Baiduspider 等显式放行）、
  llms.txt、llms-full.txt（产品/方案/技术文章/FAQ 全文）、ai-index.json、rss.xml；每页页脚直达这些链接。
- 全站客服飘窗：询价、电话、微信（弹出二维码）、WhatsApp；页脚含二维码与手机/微信。
- 站内链接、图片、sitemap 与 ai-index 一致性由 `tools/seo_audit.py` 自动检查，GitHub Actions 在每次 push 与每周一运行。
- 英文站 `/en/`：index、products、7 条产品线、contact 共 10 页，随产品线自动生成并进入 sitemap。

## 说明
- 产品参数为常用规格区间，页面与 JSON-LD 均保留“以项目技术协议与实测为准”的说明。
- 新增内容后由 `daily_publish.py` 重建并 IndexNow 推送；Google 通过 sitemap 与收录自然跟进。
