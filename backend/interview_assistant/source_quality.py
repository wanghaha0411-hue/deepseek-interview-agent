from urllib.parse import urlparse


HIGH_TRUST_KEYWORDS = (
    "careers",
    "jobs",
    "job",
    "about",
    "developer",
    "tech",
    "engineering",
    "blog",
)

MEDIUM_TRUST_KEYWORDS = (
    "news",
    "36kr",
    "ithome",
    "infoq",
    "csdn",
    "juejin",
    "zhihu",
)


def score_source_url(url: str) -> str:
    """Return a concise trust label for a source URL."""
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.lower()
    target = f"{host}{path}"

    if any(keyword in target for keyword in HIGH_TRUST_KEYWORDS):
        return "高可信"
    if any(keyword in target for keyword in MEDIUM_TRUST_KEYWORDS):
        return "中可信"
    return "待核验"


def build_source_quality_context(urls: list[str] | set[str]) -> str:
    """Create a markdown table that the report writer can use as source context."""
    unique_urls = sorted({url for url in urls if url})
    if not unique_urls:
        return "当前未记录到已访问来源，请在报告中明确说明资料来源不足。"

    rows = ["| 来源 URL | 可信度 |", "| --- | --- |"]
    for url in unique_urls:
        rows.append(f"| {url} | {score_source_url(url)} |")
    return "\n".join(rows)


SOURCE_QUALITY_RUBRIC = """
来源可信度规则：
- 高可信：公司官网、招聘官网、官方技术博客、官方开发者文档、学校/机构官网。
- 中可信：主流新闻媒体、垂直技术媒体、招聘平台、社区高质量文章。
- 待核验：论坛、自媒体、未知站点、缺少作者或日期的信息源。
- 报告中不能把“待核验”来源当作确定事实，只能作为线索。
"""
