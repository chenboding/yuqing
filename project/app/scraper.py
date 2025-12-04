import re
from typing import List, Dict
import requests
from bs4 import BeautifulSoup


def _build_headers() -> Dict[str, str]:
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
    }


def fetch_baidu_news(keyword: str, limit: int = 20) -> List[Dict[str, str]]:
    """抓取百度新闻搜索结果并标准化输出。

    返回的每条数据包含：title, summary, cover, url, source
    """
    if not keyword:
        return []

    base_url = "https://www.baidu.com/s"
    params = {
        "rtt": "1",
        "bsst": "1",
        "cl": "2",
        "tn": "news",
        "rsv_dl": "ns_pc",
        "word": keyword,
    }
    resp = requests.get(base_url, params=params, headers=_build_headers(), timeout=10)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    items: List[Dict[str, str]] = []

    def _is_invalid(value: str, placeholders: List[str] = None) -> bool:
        placeholders = placeholders or []
        v = (value or "").strip()
        if not v:
            return True
        return v in placeholders or v in {"N/A", "-"}

    def _count_invalid(item: Dict[str, str]) -> int:
        invalid = 0
        if _is_invalid(item.get("标题"), ["无标题"]):
            invalid += 1
        if _is_invalid(item.get("概要")):
            invalid += 1
        # treat empty cover or non-http as invalid
        cover = (item.get("封面") or "").strip()
        if not cover or not cover.startswith("http"):
            invalid += 1
        url = (item.get("原始URL") or "").strip()
        if not url or url in {"#", "javascript:void(0)"}:
            invalid += 1
        if _is_invalid(item.get("来源"), ["未知来源"]):
            invalid += 1
        return invalid

    for card in soup.select(".result, .news-item, .result-op"):
        # 提取标题和URL
        title_el = card.select_one("h3 a, .c-title a, h3 a.c-title, .news-title a")
        title = title_el.get_text(strip=True) if title_el else ""
        url = ""
        if title_el:
            url = title_el.get("href") or ""
            # 处理百度跳转链接
            if url and (url.startswith("http://www.baidu.com/link?url=") or url.startswith("https://www.baidu.com/link?url=")):
                # 尝试从onmousedown事件中提取真实URL
                onmousedown = title_el.get("onmousedown")
                if onmousedown:
                    real_url_match = re.search(r'"(https?://[^\"]+)"', onmousedown)
                    if real_url_match:
                        url = real_url_match.group(1)
        
        # 提取概要
        summary_el = card.select_one(".c-summary, .c-span-last, .content, .news-abstract")
        summary = summary_el.get_text(strip=True) if summary_el else ""
        
        # 提取来源
        source = ""
        source_el = card.select_one(".c-author, .news-source, .source, .c-source")
        if source_el:
            source = source_el.get_text(strip=True)
            # 清理来源文本中的特殊字符和广告信息
            source = re.sub(r'[\s\t\n]+', ' ', source)
            source = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', source)
            # 移除可能的时间信息（如"2小时前"、"1天前"）
            source = re.sub(r'\d+[小时天分钟]前', '', source).strip()
        
        # 提取封面图片，处理普通src和延迟加载的data-src
        img_el = card.select_one("img")
        cover = ""
        if img_el:
            # 尝试多种图片源属性
            cover = img_el.get("src") or img_el.get("data-src") or img_el.get("data-original") or img_el.get("data-lazy") or ""
            # 处理相对URL和特殊格式
            if cover and not cover.startswith("http"):
                # 如果是相对路径，尝试转换为绝对路径
                if cover.startswith("//"):
                    cover = "https:" + cover
                elif cover.startswith("/"):
                    cover = "https://www.baidu.com" + cover
                else:
                    # 其他情况可能是无效的图片URL
                    cover = ""

        if not url:
            continue

        candidate = {
            "标题": title,
            "概要": summary,
            "封面": cover,
            "原始URL": url,
            "来源": source,
        }

        # 脏数据过滤：当以上字段 2 个以上无效时丢弃，提高数据质量
        if _count_invalid(candidate) >= 2:
            continue

        items.append(candidate)

        if len(items) >= limit:
            break

    return items
