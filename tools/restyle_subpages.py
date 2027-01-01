#!/usr/bin/env python3
"""把 Icarus 旧主题生成的 56 个子页面迁移到新版静态界面。

基线：commit 678a706 的输出（旧主题 HTML）。脚本只读取基线中的旧页面，
提取元数据、正文、分类关系与归档分页，再用新的共享外壳重新输出到工作区。
用法：python tools/restyle_subpages.py
依赖：beautifulsoup4、lxml（仅生成时使用，站点运行时不依赖它们）。
"""

from __future__ import annotations

import html
import json
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

from bs4 import BeautifulSoup, NavigableString, Tag

from legacy_article_fixes import LEGACY_HTML_REPLACEMENTS, MATRIX_ARTICLE, MATRIX_CLEAN_HTML


ROOT = Path(__file__).resolve().parent.parent
BASELINE = "678a706"
ASSET_VERSION = "20270101-6"
POST_RE = re.compile(r"^2025/\d{2}/\d{2}/.+/index\.html$")
RECOVERED_FILE = "tools/recovered_articles.json"
DAILY_FILE = "tools/daily_articles.json"
DAILY_CATEGORIES = {
    "AI与新技术",
    "编程基础",
    "思考与写作",
    "金融与经济",
    "Web开发",
    "数据分析与可视化",
    "电商与推广",
    "古文与洞见",
    "学习与资料",
}
SITE_ORIGIN = "https://phoenixlucky.github.io"
ARCHIVE_PAGE_SIZE = 10


# ───────────────────────────── 基础工具 ─────────────────────────────


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def old_pages() -> list[str]:
    raw = git("ls-tree", "-r", "-z", "--name-only", BASELINE)
    names = [item.decode("utf-8") for item in raw.split(b"\0") if item]
    return [name for name in names if name.endswith("/index.html") and name != "index.html"]


_OLD_FILES: set[str] | None = None


def old_page_exists(rel: str) -> bool:
    global _OLD_FILES
    if _OLD_FILES is None:
        _OLD_FILES = set(old_pages())
    return rel in _OLD_FILES


def read_old(rel: str) -> str:
    return git("show", f"{BASELINE}:{rel}").decode("utf-8")


def old_soup(rel: str) -> BeautifulSoup:
    return BeautifulSoup(read_old(rel), "lxml")


def normalize_path(value: str) -> str:
    path = unquote(urlsplit(value).path)
    if not path.startswith("/"):
        path = "/" + path
    if len(path) > 1:
        path = path.rstrip("/")
    return path


def route_from_rel(rel: str) -> str:
    return normalize_path("/" + rel[: -len("index.html")])


def norm_title(value: str) -> str:
    return re.sub(r"[\s\u200b\u200c\u200d\ufeff]+", "", value)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


TRACKING_QUERY_KEYS = {"srsltid", "gclid", "fbclid", "mc_cid", "mc_eid"}


def clean_external_url(href: str) -> str:
    """移除引用链接里从搜索结果继承的跟踪参数，保留其余查询参数与锚点。"""
    parts = urlsplit(href)
    if parts.scheme not in ("http", "https") or not parts.query:
        return href
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in TRACKING_QUERY_KEYS
    ]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


ICONS: dict[str, str] = {
    "search": '<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5"/>',
    "menu": '<path d="M3 6h18M3 12h18M3 18h18"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "pen": '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L8 18l-4 1 1-4Z"/>',
    "folder": '<path d="M2 6a2 2 0 0 1 2-2h5l3 3h8q2 0 2 2v9q0 2-2 2H4q-2 0-2-2Z"/>',
    "tag": '<path d="M20.6 13.4 12 22 2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8Z"/><circle cx="7.5" cy="7.5" r="1.2"/>',
    "chevron-right": '<path d="m9 5 7 7-7 7"/>',
    "chevron-left": '<path d="m15 5-7 7 7 7"/>',
    "chevron-down": '<path d="m5 9 7 7 7-7"/>',
    "arrow-up": '<path d="M12 19V5m-6 6 6-6 6 6"/>',
    "book": '<path d="M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14"/>',
    "hash": '<path d="M5 9h15M4 15h15M10 3 8 21m8-18-2 18"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "layers": '<path d="m2 7 10-5 10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5"/>',
    "bolt": '<path d="M14 2 3 14h8l-1 8 11-13h-9Z"/>',
    "code": '<path d="M7 7 2 12l5 5M17 7l5 5-5 5M14 4l-4 16"/>',
    "chart": '<path d="M4 3v17h17M8 16v-4m5 4V6m5 10V9"/>',
    "palette": '<path d="M12 3a9 9 0 1 0 0 18h1.4a2.4 2.4 0 0 0 0-4.8h-.9a2 2 0 0 1 0-4h3.8A5.7 5.7 0 0 0 12 3Z"/><circle cx="7.6" cy="11.2" r=".95" fill="currentColor" stroke="none"/><circle cx="10" cy="7.6" r=".95" fill="currentColor" stroke="none"/><circle cx="14.2" cy="7.2" r=".95" fill="currentColor" stroke="none"/>',
    "browser": '<path d="M3 4h18v16H3zM3 9h18M7 6.5h.1M11 13l1 5 4-3z"/>',
    "terminal": '<path d="M3 4h18v16H3zM7 9l3 3-3 3m6 0h4"/>',
    "database": '<path d="M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0"/>',
    "focus": '<path d="M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5M8 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0"/>',
    "tree": '<path d="M9 3h6v5H9zM12 8v5m-7 3v-3h14v3M2 16h6v5H2zm14 0h6v5h-6z"/>',
    "chat": '<path d="M5 4h14q2 0 2 2v10q0 2-2 2h-9l-6 4v-4q-2 0-2-2V7q0-3 3-3ZM7 9h10M7 13h6"/>',
    "chip": '<path d="M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3"/>',
    "bot": '<path d="M5 7h14q2 0 2 2v9q0 2-2 2H5q-2 0-2-2V9q0-2 2-2ZM12 7V3m-2 0h4M8 11v2m8-2v2m-6 3h4"/>',
    "plug": '<path d="M7 3v5m6-5v5M4 8h12v3a6 6 0 0 1-12 0zM10 17v1q0 3 3 3h4q4 0 4-4v-3"/>',
    "trend": '<path d="M3 18l6-7 4 4 8-10M14 5h7v7"/>',
    "bank": '<path d="M2 9l10-6 10 6zM6 12v6m6-6v6m6-6v6M3 21h18"/>',
    "coins": '<path d="M3 8a7 3 0 1 0 14 0 7 3 0 1 0-14 0v5q0 3 7 3M17 8v2M12 16a5 5 0 1 0 10 0 5 5 0 1 0-10 0"/>',
    "cart": '<path d="M2 4h3l3 12h11l3-9H6M9 20h.2m8.8 0h.2"/>',
    "users": '<path d="M5 8a4 4 0 1 0 8 0 4 4 0 1 0-8 0M2 20q0-6 7-6t7 6M17 5q6 3 0 6m1 4q4 1 4 5"/>',
    "target": '<path d="M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M8 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0M12 12l9-9"/>',
    "filter": '<path d="M2 4h20l-8 10v5l-4 2v-7z"/>',
    "curve": '<path d="M3 3v17h18M6 16c6 0 5-11 14-11"/>',
    "sliders": '<path d="M3 7h5m4 0h9M3 17h10m4 0h4M8 5h4v4H8zM13 15h4v4h-4z"/>',
    "check": '<path d="M3 6l2 2 4-5m3 3h9M3 16l2 2 4-5m3 3h9M12 11h6m-6 10h6"/>',
    "scroll": '<path d="M6 3h13q3 0 3 5h-5M6 3q-3 0-3 3v12q0 3 3 3h12q3 0 3-5H9q0 5-3 5M17 16V6q0-3 2-3M7 8h6m-6 4h4"/>',
    "bulb": '<path d="M9 17c0-4-4-4-4-8a7 7 0 1 1 14 0c0 4-4 4-4 8zM10 21h4"/>',
    "compass": '<path d="M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M16 8l-2 6-6 2 2-6z"/>',
    "image": '<path d="M3 4h18v16H3zM3 17l5-5 4 4 5-6 4 5M8 8h.2"/>',
    "sigma": '<path d="M19 7V4H5l8 8-8 8h14v-3"/>',
    "exchange": '<path d="M3 8h18l-5-5M21 16H3l5 5"/>',
    "moon": '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5Z"/>',
    "refresh": '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v5h-5"/>',
    "external": '<path d="M5 19 19 5M6 5h13v13"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8.2v.1"/>',
}


def icon(name: str, cls: str = "") -> str:
    class_attr = f' class="{cls}"' if cls else ""
    return f'<svg{class_attr} aria-hidden="true" viewBox="0 0 24 24">{ICONS[name]}</svg>'


LANG_LABELS = {
    "python": "Python",
    "py": "Python",
    "html": "HTML",
    "xml": "XML",
    "css": "CSS",
    "scss": "SCSS",
    "js": "JavaScript",
    "javascript": "JavaScript",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "json": "JSON",
    "bash": "Bash",
    "shell": "Shell",
    "sh": "Shell",
    "sql": "SQL",
    "yaml": "YAML",
    "yml": "YAML",
    "xpath": "XPath",
    "bat": "Batch",
    "md": "Markdown",
    "markdown": "Markdown",
    "plaintext": "纯文本",
    "text": "纯文本",
}


# ───────────────────────────── 提取旧站数据 ─────────────────────────────


def load_site() -> dict:
    files = old_pages()
    assert len(files) == 56, f"expected 56 subpages, found {len(files)}"

    home = old_soup("index.html")
    brand_svg = str(home.select_one(".brand svg"))
    home_order: list[str] = []
    home_cards: dict[str, dict] = {}
    for link in home.select("main a.article"):
        key = normalize_path(link["href"])
        cover = link.select_one(".cover")
        tint = next(cls for cls in cover.get("class", []) if cls != "cover")
        home_order.append(key)
        home_cards[key] = {
            "href": link["href"],
            "title": link.select_one("h3").get_text(" ", strip=True),
            "summary": link.select_one("p").get_text(" ", strip=True),
            "tint": tint,
            "cover_svg": str(link.select_one(".cover svg")),
        }

    posts: dict[str, dict] = {}
    for rel in files:
        if not POST_RE.match(rel):
            continue
        soup = old_soup(rel)
        article = soup.select_one("article.article")
        title = article.select_one(".title").get_text(" ", strip=True)
        canonical = soup.find("link", attrs={"rel": "canonical"})
        assert canonical and canonical.get("href")
        canonical_path = urlsplit(canonical["href"]).path
        key = normalize_path(canonical_path)
        assert key in home_cards, f"home card missing for {key}"

        meta_box = article.select_one(".article-meta")
        times = meta_box.find_all("time")
        published = times[0].get_text(strip=True)
        updated = times[1].get_text(strip=True) if len(times) > 1 else published
        meta_text = meta_box.get_text(" ", strip=True)
        read_match = re.search(r"(\d+)\s*分钟读完", meta_text)
        words_match = re.search(r"(\d+)\s*个字", meta_text)
        categories: list[dict[str, str]] = []
        for item in meta_box.select(".level-left > .level-item"):
            links = item.find_all("a", href=True)
            if links and any("/categories/" in a["href"] for a in links):
                categories = [
                    {"name": a.get_text(" ", strip=True), "href": a["href"]}
                    for a in links
                    if "/categories/" in a["href"]
                ]
                break
        assert categories, f"categories missing in {rel}"
        tags = [
            {"name": a.get_text(" ", strip=True), "href": a["href"]}
            for a in article.select(".article-tags a")
        ]
        description_tag = soup.find("meta", attrs={"name": "description"})
        description = description_tag.get("content", "") if description_tag else ""
        content = article.select_one(".content")
        assert content is not None
        prose_html, toc = prepare_content(content, soup, title)
        post = {
            "rel": rel,
            "key": key,
            "title": title,
            "link": canonical_path if canonical_path.endswith("/") else canonical_path + "/",
            "canonical": canonical["href"],
            "published": published,
            "updated": updated,
            "author": "Ethan Wilkins",
            "reading": int(read_match.group(1)) if read_match else 1,
            "words": int(words_match.group(1)) if words_match else 0,
            "categories": categories,
            "tags": tags,
            "description": description,
            "prose_html": prose_html,
            "toc": toc,
            "summary": home_cards[key]["summary"],
            "tint": home_cards[key]["tint"],
            "cover_svg": home_cards[key]["cover_svg"],
            "home_title": home_cards[key]["title"],
            "order": home_order.index(key),
        }
        posts[key] = post
    assert len(posts) == 12 == len(home_order)

    # 分类树来自旧分类总览的菜单结构
    cat_soup = old_soup("categories/index.html")
    menu_list = cat_soup.select_one(".column-main .menu ul.menu-list")
    categories: list[dict] = []

    def parse_cat_list(ul: Tag, depth: int = 0) -> None:
        for li in ul.find_all("li", recursive=False):
            a = li.find("a", recursive=False)
            name = a.select_one(".level-start").get_text(" ", strip=True)
            count = int(a.select_one(".level-end").get_text(" ", strip=True))
            if depth == 0:
                categories.append(
                    {"name": name, "href": a["href"], "count": count, "key": normalize_path(a["href"]), "children": []}
                )
            else:
                categories[-1]["children"].append(
                    {"name": name, "href": a["href"], "count": count, "key": normalize_path(a["href"])}
                )
            sub = li.find("ul", recursive=False)
            if sub:
                parse_cat_list(sub, depth + 1)

    parse_cat_list(menu_list)
    assert len(categories) == 5

    tag_soup = old_soup("tags/index.html")
    tags: list[dict] = []
    for a in tag_soup.select(".column-main .menu a.tags"):
        spans = a.find_all("span", class_="tag")
        tags.append(
            {
                "name": spans[0].get_text(" ", strip=True),
                "count": int(spans[-1].get_text(" ", strip=True)),
                "href": a["href"],
                "key": normalize_path(a["href"]),
            }
        )
    assert len(tags) == 18

    # 分类、标签详情页里的文章顺序沿用旧页面
    tax_posts: dict[str, list[str]] = {}
    for rel in files:
        if not rel.startswith(("categories/", "tags/")) or rel in ("categories/index.html", "tags/index.html"):
            continue
        soup = old_soup(rel)
        keys = [normalize_path(a["href"]) for a in soup.select(".column-main article.article .title a")]
        tax_posts[route_from_rel(rel)] = keys
    for cat in categories:
        assert cat["key"] in tax_posts, cat["key"]
        assert len(tax_posts[cat["key"]]) == cat["count"], cat["name"]
        for child in cat["children"]:
            assert child["key"] in tax_posts, child["key"]
            assert len(tax_posts[child["key"]]) == child["count"], child["name"]
    for tag in tags:
        assert tag["key"] in tax_posts, tag["key"]
        assert len(tax_posts[tag["key"]]) == tag["count"], tag["name"]

    archives: dict[str, list[dict]] = {}
    for rel in files:
        if not rel.startswith("archives/"):
            continue
        soup = old_soup(rel)
        entries: list[dict] = []
        for article in soup.select(".column-main .timeline article.media"):
            a = article.select_one(".title a")
            time_el = article.select_one("time")
            date = time_el.get_text(strip=True) or time_el.get("datetime", "")[:10]
            cats = [item.get_text(" ", strip=True) for item in article.select(".categories a")]
            entries.append({"key": normalize_path(a["href"]), "date": date, "cats": cats})
        key = route_from_rel(rel)
        archives[key] = entries
    for pages in archives.values():
        for entry in pages:
            assert entry["key"] in posts, entry

    # 旧首页 /page/2/：新站保留 URL，用同一套文章行呈现
    more_soup = old_soup("page/2/index.html")
    more_keys = [normalize_path(a["href"]) for a in more_soup.select(".column-main article.article .title a")]
    for key in more_keys:
        assert key in posts, key

    return {
        "files": files,
        "brand_svg": brand_svg,
        "home_order": home_order,
        "posts": posts,
        "categories": categories,
        "tags": tags,
        "tax_posts": tax_posts,
        "archives": archives,
        "more_keys": more_keys,
    }


def prepare_content(content: Tag, soup: BeautifulSoup, dedup_title: str) -> tuple[str, list[dict]]:
    """清理旧主题注入物，规范标题层级、表格与代码块，返回正文 HTML 与目录。"""
    for anchor in content.select("a.headerlink"):
        anchor.decompose()

    # 去掉与页面标题重复的开篇标题
    while True:
        first = None
        for child in content.children:
            if isinstance(child, Tag):
                first = child
                break
            if isinstance(child, NavigableString) and child.strip():
                first = child
                break
        if first is None or not isinstance(first, Tag):
            break
        if first.name in ("h1", "h2", "h3", "h4") and norm_title(first.get_text("", strip=True)) == norm_title(dedup_title):
            first.decompose()
        else:
            break

    # 标题层级按实际出现的最小层级归一到 h2 起，避免有的文章只有 h3/h4
    headings = list(content.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]))
    levels = {int(h.name[1]) for h in headings}
    # 有的迁移稿正文从 h3 起写，结尾却把总结写成 h2。以正文最先出现的层级为
    # 顶级，保证目录从 h2 起；原来更低数字的层级（通常是末尾总结）也归为顶级。
    if levels:
        top = int(headings[0].name[1])
        shifted = sorted(level for level in levels if level >= top)
        level_map = {level: index + 2 for index, level in enumerate(shifted)}
        for level in levels:
            level_map.setdefault(level, 2)
    else:
        level_map = {}
    used_ids: set[str] = set()
    for index, heading in enumerate(headings, 1):
        heading.name = f"h{level_map[int(heading.name[1])]}"
        anchor_id = heading.get("id") or f"section-{index}"
        while anchor_id in used_ids:
            anchor_id = f"{anchor_id}-{index}"
        heading["id"] = anchor_id
        used_ids.add(anchor_id)

    # 清理正文里的内联样式（色块页的宽度笔误与过硬的边框）
    for element in content.find_all(style=True):
        style = element.get("style", "").replace("%%", "%")
        style = re.sub(r"border\s*:\s*1px\s+solid\s+#000(?:000)?\b", "border:1px solid rgba(33,39,61,.2)", style)
        element["style"] = style

    # 数据表格加横向滚动容器；代码块里的表格不动
    for table in list(content.find_all("table")):
        if table.find_parent("figure") is not None:
            continue
        wrapper = soup.new_tag(
            "div",
            attrs={
                "class": "table-scroll",
                "tabindex": "0",
                "role": "group",
                "aria-label": "数据表格，可横向滚动",
            },
        )
        table.wrap(wrapper)
        hint = soup.new_tag("p", attrs={"class": "table-hint", "aria-hidden": "true"})
        hint.string = "← 表格可左右滚动 →"
        wrapper.insert_before(hint)

    # 代码块重排为「工具栏 + 可横向滚动代码区」
    for figure in list(content.select("figure.highlight")):
        classes = figure.get("class", [])
        lang = next((cls for cls in classes if cls != "highlight"), "text")
        label = LANG_LABELS.get(lang.lower(), lang.upper() if len(lang) <= 4 else lang.title())
        table = figure.find("table")
        scroll = soup.new_tag(
            "div",
            attrs={
                "class": "code-block__scroll",
                "tabindex": "0",
                "role": "group",
                "aria-label": f"{label} 代码，可横向滚动",
            },
        )
        if table is not None:
            table.extract()
            scroll.append(table)
        bar = soup.new_tag("div", attrs={"class": "code-block__bar"})
        dots = soup.new_tag("span", attrs={"class": "code-block__dots", "aria-hidden": "true"})
        for _ in range(3):
            dots.append(soup.new_tag("i"))
        lang_el = soup.new_tag("span", attrs={"class": "code-block__lang"})
        lang_el.string = label
        button = soup.new_tag(
            "button",
            attrs={
                "class": "code-copy",
                "type": "button",
                "aria-label": "复制代码",
                "title": "复制代码",
                "aria-live": "polite",
            },
        )
        button.string = "复制"
        bar.append(dots)
        bar.append(lang_el)
        bar.append(button)
        figure.clear()
        figure["class"] = ["code-block"]
        figure["data-lang"] = lang
        figure.append(bar)
        figure.append(scroll)

    # 引用来源沿用搜索工具生成的 utm_source=chatgpt.com 等参数，既泄露来源工具，
    # 也让同一来源因参数不同被当成不同链接。展示前统一剥离跟踪参数。
    for anchor in content.find_all("a", href=True):
        anchor["href"] = clean_external_url(anchor["href"])

    toc = [
        {
            "id": h["id"],
            "text": " ".join(h.get_text(" ", strip=True).split()),
            "depth": int(h.name[1]) - 2,
        }
        for h in headings
    ]
    return content.decode_contents(), toc


# ───────────────────────────── 恢复文章的接入 ─────────────────────────────


RECOVERED_CATEGORY_STYLE = {
    "AI与新技术": ("purple", "chip"),
    "编程基础": ("teal", "code"),
    "思考与写作": ("purple", "pen"),
    "金融与经济": ("blue", "bank"),
    "Web开发": ("teal", "browser"),
    "数据分析与可视化": ("blue", "chart"),
    "电商与推广": ("orange", "cart"),
    "古文与洞见": ("pink", "scroll"),
    "学习与资料": ("orange", "book"),
    "设计与美学": ("pink", "palette"),
}


def heading_slug(text: str) -> str:
    """把标题文字转成稳定的锚点；只保留字母、数字、中文和连字符。"""
    value = re.sub(r"[^\w\u4e00-\u9fff]+", "-", text, flags=re.UNICODE)
    value = re.sub(r"-+", "-", value).strip("-_")
    return value.lower() or "section"


def highlight_figure(soup: BeautifulSoup, code_text: str, lang: str) -> Tag:
    """把 Halo 的 <pre><code> 转成与旧文一致的 figure.highlight 结构。"""
    code_text = code_text.replace("\r\n", "\n").replace("\r", "\n")
    if code_text.endswith("\n"):
        code_text = code_text[:-1]
    lines = code_text.split("\n") if code_text else [""]

    figure = soup.new_tag("figure", attrs={"class": ["highlight", lang]})
    table = soup.new_tag("table")
    tr = soup.new_tag("tr")
    gutter = soup.new_tag("td", attrs={"class": "gutter"})
    gutter_pre = soup.new_tag("pre")
    for number in range(1, len(lines) + 1):
        span = soup.new_tag("span", attrs={"class": "line"})
        span.string = str(number)
        gutter_pre.append(span)
        gutter_pre.append(soup.new_tag("br"))
    gutter.append(gutter_pre)

    code_td = soup.new_tag("td", attrs={"class": "code"})
    code_pre = soup.new_tag("pre")
    for line in lines:
        span = soup.new_tag("span", attrs={"class": "line"})
        span.string = line
        code_pre.append(span)
        code_pre.append(soup.new_tag("br"))
    code_td.append(code_pre)

    tr.append(gutter)
    tr.append(code_td)
    table.append(tr)
    figure.append(table)
    return figure


def prepare_recovered_content(content_html: str, title: str) -> tuple[str, list[dict]]:
    """清理并规范化从 Halo contentPatch 得到的文章 HTML。"""
    soup = BeautifulSoup(f'<div id="halo-content">{content_html}</div>', "lxml")
    content = soup.select_one("#halo-content")
    assert content is not None

    # 备份里没有原图的 Typora 绝对路径：不把它留在 img src 里制造破链。
    for image in list(content.find_all("img")):
        src = image.get("src") or ""
        if re.match(r"^[A-Za-z]:[\\/]", src) or "typora-user-images" in src:
            placeholder = soup.new_tag(
                "span",
                attrs={"class": "image-missing", "role": "img"},
            )
            placeholder.string = f"［原图缺失：{Path(src).name}］"
            image.replace_with(placeholder)

    # Halo 的 heading id 有中文转百分号编码的情况，统一重新生成。
    headings = content.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
    for index, heading in enumerate(headings, 1):
        heading["id"] = heading_slug(heading.get_text(" ", strip=True)) or f"section-{index}"

    # Halo 的代码块没有工具栏与行号，补成 prepare_content 认识的旧结构。
    for pre in list(content.find_all("pre")):
        if pre.find_parent("figure", class_="highlight") is not None:
            continue
        code = pre.find("code")
        classes = (code.get("class") or []) if code is not None else []
        lang = "text"
        for cls in classes:
            if cls.startswith("language-"):
                lang = cls.split("-", 1)[1] or "text"
                break
        figure = highlight_figure(soup, (code or pre).get_text(), lang)
        pre.replace_with(figure)

    return prepare_content(content, soup, title)


def plain_text_from_prose(prose_html: str) -> str:
    fragment = BeautifulSoup(prose_html, "lxml")
    for noise in fragment.select("td.gutter, .code-block__bar"):
        noise.decompose()
    return " ".join(fragment.get_text(" ", strip=True).split())


def apply_legacy_editorial_fixes(site: dict) -> None:
    """对基线旧稿应用已经复核的定点修复，并同步目录和字数。"""
    for post in site["posts"].values():
        title = post["title"]
        if title == MATRIX_ARTICLE:
            prose_html, toc = prepare_recovered_content(MATRIX_CLEAN_HTML, title)
            text = plain_text_from_prose(prose_html)
            words = len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9_]+", text))
            post.update(
                prose_html=prose_html,
                toc=toc,
                words=words,
                reading=max(1, math.ceil(words / 300)),
            )
        for old, new in LEGACY_HTML_REPLACEMENTS.get(title, []):
            if old not in post["prose_html"]:
                raise RuntimeError(f"旧稿修订未命中：{title} / {old[:60]!r}")
            post["prose_html"] = post["prose_html"].replace(old, new)
            post["toc"] = [
                {**item, "text": item["text"].replace("你对哪个部分更感兴趣？", "")}
                for item in post["toc"]
            ]


def clean_path_title(title: str) -> str:
    value = re.sub(r"\s+", " ", title).strip()
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value)
    return value.strip(" .-") or "untitled"


def category_entry(site: dict, name: str) -> dict:
    """按名字找已有分类（顶层或子分类）；没有就新建一个平级分类。"""
    for category in site["categories"]:
        if category["name"] == name:
            return category
        for child in category["children"]:
            if child["name"] == name:
                return child
    href = quote(f"/categories/{name}/")
    entry = {
        "name": name,
        "href": href,
        "count": 0,
        "key": normalize_path(href),
        "children": [],
    }
    site["categories"].append(entry)
    return entry


def tag_entry(site: dict, name: str) -> dict:
    for tag in site["tags"]:
        if tag["name"] == name:
            return tag
    href = quote(f"/tags/{name}/")
    entry = {"name": name, "count": 0, "href": href, "key": normalize_path(href)}
    site["tags"].append(entry)
    return entry


def load_daily_articles() -> list[dict]:
    """读取定时文章队列；历史恢复数据仍保持独立，避免把新稿混入备份来源。"""
    path = ROOT / DAILY_FILE
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise RuntimeError(f"{DAILY_FILE} 顶层必须是 JSON 数组")

    daily: list[dict] = []
    seen_titles: set[str] = set()
    for index, item in enumerate(payload, 1):
        where = f"{DAILY_FILE} 第 {index} 项"
        if not isinstance(item, dict):
            raise RuntimeError(f"{where} 必须是对象")
        title = str(item.get("title") or "").strip()
        if not title:
            raise RuntimeError(f"{where} 缺少标题")
        title_key = norm_title(title)
        if title_key in seen_titles:
            raise RuntimeError(f"{where} 标题重复：{title}")
        seen_titles.add(title_key)
        date = str(item.get("date") or "")
        updated = str(item.get("updated") or date)
        for field, value in (("date", date), ("updated", updated)):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                raise RuntimeError(f"{where} 的 {field} 应为 YYYY-MM-DD")
            try:
                from datetime import date as _date

                _date.fromisoformat(value)
            except ValueError as exc:
                raise RuntimeError(f"{where} 的 {field} 不是有效日期：{value}") from exc
        if updated < date:
            raise RuntimeError(f"{where} 的 updated 早于 date")
        categories = item.get("categories")
        if (
            not isinstance(categories, list)
            or len(categories) != 1
            or any(not isinstance(name, str) or name not in DAILY_CATEGORIES for name in categories)
        ):
            raise RuntimeError(f"{where} 的 categories 必须只含一个现有主分类：{sorted(DAILY_CATEGORIES)}")
        tags = item.get("tags")
        if not isinstance(tags, list) or not 1 <= len(tags) <= 5:
            raise RuntimeError(f"{where} 的 tags 应为 1–5 个标签")
        for tag in tags:
            if not isinstance(tag, str) or not tag.strip() or re.search(r"[/\\?#%\s]", tag):
                raise RuntimeError(f"{where} 含无效标签：{tag!r}")
        if len(set(tags)) != len(tags):
            raise RuntimeError(f"{where} 的标签重复")
        for field in ("excerpt", "summary"):
            value = item.get(field)
            if not isinstance(value, str) or not value.strip():
                raise RuntimeError(f"{where} 缺少 {field}")
        raw_html = item.get("html")
        if not isinstance(raw_html, str) or not raw_html.strip():
            raise RuntimeError(f"{where} 缺少 html")
        content = BeautifulSoup(raw_html, "lxml")
        if content.find(["script", "style", "iframe", "object", "embed", "form"]):
            raise RuntimeError(f"{where} 含不允许的嵌入标签")
        for tag in content.find_all(True):
            for attr, value in tag.attrs.items():
                if attr.lower().startswith("on"):
                    raise RuntimeError(f"{where} 含事件处理属性 {attr}")
                if attr.lower() in {"href", "src"} and isinstance(value, str) and value.strip().lower().startswith("javascript:"):
                    raise RuntimeError(f"{where} 含 javascript: 链接")
        sources = item.get("sources")
        if not isinstance(sources, list) or len(sources) < 2:
            raise RuntimeError(f"{where} 应记录至少 2 条已核实的 sources")
        for source in sources:
            if not isinstance(source, dict) or not all(
                isinstance(source.get(field), str) and source.get(field, "").strip()
                for field in ("title", "publisher", "url", "published", "accessed")
            ):
                raise RuntimeError(f"{where} 的 sources 条目缺少必要字段")
            if not source["url"].startswith(("https://", "http://")):
                raise RuntimeError(f"{where} 含无效来源 URL：{source['url']}")
        daily.append({**item, "title": title, "date": date, "updated": updated})
    return daily


def merge_recovered_site(site: dict) -> None:
    """把历史恢复文章与定时新增文章并入旧站数据，保持已有文章输出不变。"""
    payload = json.loads((ROOT / RECOVERED_FILE).read_text(encoding="utf-8"))
    articles = payload["articles"]
    old_titles = {norm_title(post["title"]) for post in site["posts"].values()}
    if len(articles) != 53:
        raise RuntimeError(f"恢复文章应为 53 篇，实际 {len(articles)}")
    if any(norm_title(item["title"]) in old_titles for item in articles):
        raise RuntimeError("恢复文章与旧站文章标题重复")
    daily = load_daily_articles()
    if any(norm_title(item["title"]) in old_titles for item in daily):
        raise RuntimeError("定时新增文章与旧站文章标题重复")
    recovered_titles = {norm_title(item["title"]) for item in articles}
    if any(norm_title(item["title"]) in recovered_titles for item in daily):
        raise RuntimeError("定时新增文章与恢复文章标题重复")
    articles = articles + daily

    old_rank = {key: index for index, key in enumerate(site["home_order"])}

    for recovered_order, item in enumerate(articles):
        title = item["title"]
        date = item["date"]
        # 修订标题时可在数据中另存 route_title，保留已发布 URL；新文章无需设置。
        path_title = clean_path_title(item.get("route_title") or title)
        key = f"/{date.replace('-', '/')}/{path_title}"
        if key in site["posts"]:
            raise RuntimeError(f"文章路由重复：{key}")
        link = quote(key, safe="/") + "/"

        prose_html, toc = prepare_recovered_content(item["html"], title)
        text = plain_text_from_prose(prose_html)
        words = len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9_]+", text))
        first_category = item["categories"][0] if item["categories"] else ""
        tint, glyph = RECOVERED_CATEGORY_STYLE.get(first_category, ("blue", "book"))
        tags = list(dict.fromkeys(item["tags"]))
        categories = list(dict.fromkeys(item["categories"]))
        category_objects = []
        for name in categories:
            entry = category_entry(site, name)
            category_objects.append({"name": entry["name"], "href": entry["href"]})
        tag_objects = []
        for name in tags:
            entry = tag_entry(site, name)
            tag_objects.append({"name": entry["name"], "href": entry["href"]})

        summary = (item.get("summary") or "").strip() or (item.get("excerpt") or "").strip()
        description = (item.get("excerpt") or "").strip() or summary
        post = {
            "rel": key.lstrip("/") + "/index.html",
            "key": key,
            "title": title,
            "link": link,
            "canonical": SITE_ORIGIN + link,
            "published": date,
            "updated": item.get("updated") or date,
            "author": "Ethan Wilkins",
            "reading": max(1, math.ceil(words / 300)),
            "words": words,
            "categories": category_objects,
            "tags": tag_objects,
            "description": description,
            "prose_html": prose_html,
            "toc": toc,
            "summary": summary,
            "tint": tint,
            "cover_svg": icon(item.get("icon", glyph)),
            "home_title": title,
            "order": recovered_order,
            "recovered": True,
            "publishedAt": item.get("publishedAt") or f"{date}T00:00:00.000Z",
            "updatedAt": item.get("updatedAt") or item.get("publishedAt") or f"{date}T00:00:00.000Z",
        }
        site["posts"][key] = post

    def tie_rank(key: str) -> int:
        if key in old_rank:
            return -old_rank[key]
        return site["posts"][key]["order"]

    site["home_order"] = sorted(
        site["posts"],
        key=lambda key: (site["posts"][key]["published"], tie_rank(key)),
        reverse=True,
    )
    for order, key in enumerate(site["home_order"]):
        site["posts"][key]["order"] = order

    # 标签计数用全站当前列表重算，旧标签页与新标签页的 href 保持一致。
    category_counts: Counter[str] = Counter()
    tag_counts: Counter[str] = Counter()
    for key in site["home_order"]:
        post = site["posts"][key]
        for category in post["categories"]:
            category_counts[normalize_path(category["href"])] += 1
        for tag in post["tags"]:
            tag_counts[normalize_path(tag["href"])] += 1

    for category in site["categories"]:
        category["count"] = category_counts[category["key"]]
        for child in category["children"]:
            child["count"] = category_counts[child["key"]]
    for tag in site["tags"]:
        tag["count"] = tag_counts[tag["key"]]

    tax_posts: dict[str, list[str]] = {}
    for category in site["categories"]:
        tax_posts[category["key"]] = []
        for child in category["children"]:
            tax_posts[child["key"]] = []
    for tag in site["tags"]:
        tax_posts[tag["key"]] = []
    for key in site["home_order"]:
        post = site["posts"][key]
        for category in post["categories"]:
            tax_posts[normalize_path(category["href"])].append(key)
        for tag in post["tags"]:
            tax_posts[normalize_path(tag["href"])].append(key)
    site["tax_posts"] = tax_posts

    # 新分类要出现在分类索引的样式表里。
    CAT_STYLE.update(RECOVERED_CATEGORY_STYLE)


def archive_entries(site: dict, keys: list[str]) -> list[dict]:
    return [
        {
            "key": key,
            "date": site["posts"][key]["published"],
            "cats": [category["name"] for category in site["posts"][key]["categories"]],
        }
        for key in keys
    ]


def build_archives(site: dict) -> None:
    """按 65 篇文章重新生成 /archives/ 的年月与分页数据。"""
    keys = site["home_order"]
    by_year: dict[str, list[str]] = {}
    by_month: dict[tuple[str, str], list[str]] = {}
    for key in keys:
        date = site["posts"][key]["published"]
        year, month = date[:4], date[5:7]
        by_year.setdefault(year, []).append(key)
        by_month.setdefault((year, month), []).append(key)

    archives: dict[str, list[dict]] = {}
    meta: dict[str, dict] = {}

    def add_pages(route: str, section_keys: list[str], kind: str, year: str = "", month: str = "") -> None:
        total = len(section_keys)
        total_pages = max(1, math.ceil(total / ARCHIVE_PAGE_SIZE))
        for page in range(1, total_pages + 1):
            page_keys = section_keys[(page - 1) * ARCHIVE_PAGE_SIZE : page * ARCHIVE_PAGE_SIZE]
            page_route = route if page == 1 else f"{route.rstrip('/')}/page/{page}"
            archives[page_route] = archive_entries(site, page_keys)
            if kind == "all":
                head_title = "归档 - 鱼子酱"
                page_title = "归档"
            elif kind == "year":
                head_title = f"归档: {year} - 鱼子酱"
                page_title = f"{year} 年归档"
            else:
                head_title = f"归档: {year}/{int(month)} - 鱼子酱"
                page_title = f"{year} 年 {int(month)} 月归档"
            meta[page_route] = {
                "rel": page_route.lstrip("/") + "/index.html",
                "kind": kind,
                "year": year,
                "month": month,
                "page": page,
                "total_pages": total_pages,
                "total": total,
                "page_title": page_title,
                "head_title": head_title,
            }

    add_pages("/archives", keys, "all")
    for year in sorted(by_year, reverse=True):
        add_pages(f"/archives/{year}", by_year[year], "year", year=year)
    for year, month in sorted(by_month, key=lambda value: (value[0], value[1]), reverse=True):
        add_pages(f"/archives/{year}/{month}", by_month[(year, month)], "month", year=year, month=month)

    site["archives"] = archives
    site["archive_meta"] = meta


# ───────────────────────────── 公共外壳 ─────────────────────────────


def render_head(old: BeautifulSoup, title: str | None = None) -> str:
    page_title = title or old.title.get_text()
    lines: list[str] = []
    for tag in old.head.find_all("meta"):
        if tag.has_attr("charset") or tag.has_attr("http-equiv"):
            continue
        if tag.get("name", "") in ("viewport", "theme-color", "generator"):
            continue
        lines.append("  " + str(tag))
    for link in old.head.find_all("link"):
        rel = " ".join(link.get("rel", [])).lower()
        if rel in ("icon", "shortcut icon", "apple-touch-icon", "apple-touch-icon-precomposed", "manifest", "canonical"):
            lines.append("  " + str(link))
    for script in old.head.find_all("script", attrs={"type": "application/ld+json"}):
        lines.append('  <script type="application/ld+json">' + script.get_text() + "</script>")
    head = [
        "<!doctype html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{esc(page_title)}</title>",
        '<meta name="theme-color" content="#131942">',
    ]
    head.extend(lines)
    head.extend(
        [
            '<link rel="preload" as="image" href="/img/night.webp" type="image/webp" fetchpriority="high">',
            f'<link rel="stylesheet" href="/css/subpage.css?v={ASSET_VERSION}">',
            f'<script src="/js/subpage.js?v={ASSET_VERSION}" defer></script>',
            "</head>",
        ]
    )
    return "\n".join(head)


def render_crumbs(items: list[tuple[str, str | None]]) -> str:
    parts: list[str] = []
    for index, (label, href) in enumerate(items):
        if index:
            parts.append(f"<li>{icon('chevron-right')}</li>")
        if href is None:
            parts.append(f'<li><span aria-current="page">{esc(label)}</span></li>')
        else:
            parts.append(f'<li><a href="{esc(href)}">{esc(label)}</a></li>')
    return f'<nav class="crumbs" aria-label="面包屑"><ol>{"".join(parts)}</ol></nav>'


NAV_ITEMS = [
    ("home", "首页", "/"),
    ("archives", "归档", "/archives/"),
    ("categories", "分类", "/categories/"),
    ("tags", "标签", "/tags/"),
    ("about", "关于", "/about/"),
]


def render_masthead(brand_svg: str, variant: str, active: str | None, crumbs: list[tuple[str, str | None]], title_html: str, lead: str = "", meta_items: list[tuple[str, str]] | None = None) -> str:
    links: list[str] = []
    for key, label, href in NAV_ITEMS:
        current = ' aria-current="page"' if key == active else ""
        links.append(f'<a href="{href}"{current}>{label}</a>')
    meta_html = ""
    if meta_items:
        lis = "".join(f"<li>{icon(name)}<span>{value}</span></li>" for name, value in meta_items)
        meta_html = f'\n  <ul class="hero__meta" aria-label="页面信息">{lis}</ul>'
    if variant == "post":
        meta_html = (
            f'<div class="post-entry"><a href="#main">开始阅读{icon("chevron-down")}</a>'
            f'{meta_html}</div>'
        )
    lead_html = f'\n  <p class="hero__lead">{lead}</p>' if lead else ""
    return f"""<header class="masthead masthead--{variant}">
 <div class="wrap bar">
  <a class="brand" href="/">{brand_svg}鱼子酱</a>
  <nav id="nav" class="nav" aria-label="主导航">{"".join(links)}</nav>
  <button class="search" type="button" aria-label="搜索文章" aria-haspopup="dialog" aria-controls="search-dialog" data-search-open>{icon('search')}<span>搜索</span><kbd>/</kbd></button>
  <button class="menu" type="button" aria-label="导航菜单" aria-controls="nav" aria-expanded="false">{icon('menu')}</button>
 </div>
 <div class="wrap hero">
  {render_crumbs(crumbs)}
  <h1 class="hero__title">{title_html}</h1>{lead_html}{meta_html}
 </div>
</header>"""


def render_dialog() -> str:
    return f"""<dialog id="search-dialog" class="search-dialog" aria-label="搜索文章">
 <form class="search-form" role="search" novalidate>{icon('search')}<input type="search" name="q" placeholder="搜索文章或页面" aria-label="搜索文章或页面" autocomplete="off" spellcheck="false" autofocus><button class="search-close" type="button" aria-label="关闭搜索">×</button></form>
 <div id="search-results" class="search-results" role="region" aria-label="搜索结果"><div class="search-state"><p>启用 JavaScript 后即可搜索。</p></div></div>
 <div class="search-foot" aria-hidden="true"><span><kbd>↑</kbd><kbd>↓</kbd> 选择</span><span><kbd>Enter</kbd> 打开</span><span><kbd>Esc</kbd> 关闭</span></div>
</dialog>"""


def render_shell(
    old: BeautifulSoup,
    body_class: str,
    header: str,
    main: str,
    progress: bool = False,
    head_title: str | None = None,
) -> str:
    progress_html = '<div class="reading-progress" aria-hidden="true"><span></span></div>\n' if progress else ""
    return f"""{render_head(old, head_title)}
<body class="{body_class}" data-search-index="/search-index.json?v={ASSET_VERSION}">
<a class="skip-link" href="#main">跳到正文</a>
{progress_html}{header}
{main}
<footer class="site-footer"><div class="wrap">© 2026 鱼子酱 · Ethan Wilkins</div></footer>
{render_dialog()}
<button class="to-top" type="button" aria-label="返回顶部" title="返回顶部" hidden>{icon('arrow-up')}</button>
</body>
</html>
"""


def render_toc_items(toc: list[dict]) -> str:
    items: list[str] = []
    for item in toc:
        depth = min(item["depth"], 3)
        items.append(
            f'<li class="depth-{depth}"><a href="#{esc(item["id"])}" data-toc-target="{esc(item["id"])}">{esc(item["text"])}</a></li>'
        )
    return "".join(items)


def render_toc(toc: list[dict]) -> tuple[str, str]:
    items = render_toc_items(toc)
    count = len(toc)
    rail = f"""<aside class="post-rail" aria-label="文章目录">
 <div class="toc-card">
  <div class="toc-card__head">{icon('book')}<span>目录</span><span class="toc-card__count">{count} 节</span></div>
  <nav aria-label="文章目录"><ol class="toc">{items}</ol></nav>
 </div>
</aside>"""
    mobile = f"""<details class="toc-mobile">
 <summary>{icon('book')}<span class="toc-mobile__label">文章目录</span><span class="toc-mobile__current">共 {count} 节</span>{icon('chevron-down', 'toc-mobile__chevron')}</summary>
 <nav aria-label="文章目录（小屏）"><ol class="toc">{items}</ol></nav>
</details>"""
    return rail, mobile


def render_post_row(post: dict) -> str:
    return f"""<article class="post-list__item">
 <a class="post-row" href="{esc(post['link'])}">
  <span class="thumb tint-{post['tint']}" aria-hidden="true">{post['cover_svg']}</span>
  <span class="post-row__body">
   <h2 class="post-row__title">{esc(post['title'])}</h2>
   <span class="post-row__summary">{esc(post['summary'])}</span>
   <span class="post-row__meta"><span>{icon('calendar')}<time datetime="{post['published']}">{post['published']}</time></span><span>{icon('folder')}{esc(' / '.join(c['name'] for c in post['categories']))}</span></span>
  </span>
  {icon('chevron-right', 'post-row__arrow')}
 </a>
</article>"""


def render_listing(post_keys: list[str], site: dict, back: str = "") -> str:
    rows = "\n".join(render_post_row(site["posts"][key]) for key in post_keys)
    end = f'\n <div class="listing-end">{back}</div>' if back else ""
    return f'<div class="listing">\n <div class="post-list">\n{rows}\n </div>{end}\n</div>'


def render_pager(prev: dict | None, next_: dict | None, pages: list[dict]) -> str:
    prev_label = prev["label"] if prev else "上一页"
    next_label = next_["label"] if next_ else "下一页"
    if prev:
        prev_html = f'<a class="pager__btn" rel="prev" href="{esc(prev["href"])}">{icon("chevron-left")}{esc(prev_label)}</a>'
    else:
        prev_html = f'<span class="pager__btn is-disabled" aria-disabled="true">{icon("chevron-left")}{prev_label}</span>'
    if next_:
        next_html = f'<a class="pager__btn" rel="next" href="{esc(next_["href"])}">{esc(next_label)}{icon("chevron-right")}</a>'
    else:
        next_html = f'<span class="pager__btn is-disabled" aria-disabled="true">{next_label}{icon("chevron-right")}</span>'
    nums: list[str] = []
    for page in pages:
        if page["current"]:
            nums.append(
                f'<span class="pager__num" aria-current="page" aria-label="第 {page["label"]} 页，当前页">{page["label"]}</span>'
            )
        else:
            nums.append(f'<a class="pager__num" href="{esc(page["href"])}" aria-label="第 {page["label"]} 页">{page["label"]}</a>')
    return f"""<nav class="pager" aria-label="分页导航">
 <div class="pager__group">{prev_html}{next_html}</div>
 <div class="pager__group">{"".join(nums)}</div>
</nav>"""


# ───────────────────────────── 页面：文章 ─────────────────────────────


def recovered_head_soup(post: dict) -> BeautifulSoup:
    """为恢复文章生成与旧文同样字段结构的 <head> 数据源。"""
    description = post.get("description") or post.get("summary") or ""
    image = SITE_ORIGIN + "/img/og_image.webp"
    tag_meta = "".join(
        f'<meta property="article:tag" content="{esc(tag["name"])}">'
        for tag in post["tags"]
    )
    ld_json = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "mainEntityOfPage": {"@type": "WebPage", "@id": post["canonical"]},
            "headline": post["title"],
            "image": [image],
            "datePublished": post.get("publishedAt") or post["published"],
            "dateModified": post.get("updatedAt") or post["updated"],
            "author": {"@type": "Person", "name": post["author"]},
            "publisher": {
                "@type": "Organization",
                "name": "鱼子酱",
                "logo": {"@type": "ImageObject", "url": SITE_ORIGIN + "/img/logo.svg"},
            },
            "description": description,
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")
    source = f"""<!doctype html>
<html lang="zh-CN"><head>
<title>{esc(post['title'])} - 鱼子酱</title>
<meta name="description" content="{esc(description)}">
<meta content="鱼子酱" name="application-name">
<meta content="/img/favicon.svg" name="msapplication-TileImage">
<meta content="yes" name="apple-mobile-web-app-capable">
<meta content="鱼子酱" name="apple-mobile-web-app-title">
<meta content="default" name="apple-mobile-web-app-status-bar-style">
<meta content="blog" property="og:type">
<meta content="{esc(post['title'])}" property="og:title">
<meta content="{esc(post['canonical'])}" property="og:url">
<meta content="鱼子酱" property="og:site_name">
<meta content="{esc(description)}" property="og:description">
<meta content="zh_CN" property="og:locale">
<meta content="{esc(image)}" property="og:image">
<meta content="{esc(post.get('publishedAt') or post['published'])}" property="article:published_time">
<meta content="{esc(post.get('updatedAt') or post['updated'])}" property="article:modified_time">
<meta content="{esc(post['author'])}" property="article:author">
{tag_meta}
<meta content="summary" name="twitter:card">
<meta content="{esc(image)}" property="twitter:image:src">
<link href="/manifest.json" rel="manifest">
<link href="{esc(post['canonical'])}" rel="canonical">
<link href="/img/favicon.svg" rel="icon">
<script type="application/ld+json">{ld_json}</script>
</head><body></body></html>"""
    return BeautifulSoup(source, "lxml")


def render_related(site: dict, post: dict, index: int) -> str:
    tags = {tag["name"] for tag in post["tags"]}
    categories = {category["name"] for category in post["categories"]}
    matches = []
    for position, key in enumerate(site["home_order"]):
        if abs(position - index) <= 1:
            continue
        other = site["posts"][key]
        shared_tags = [t["name"] for t in other["tags"] if t["name"] in tags]
        shared_categories = [c["name"] for c in other["categories"] if c["name"] in categories]
        if shared_tags or shared_categories:
            topic = shared_tags[0] if shared_tags else shared_categories[-1]
            matches.append((len(shared_tags), len(shared_categories), key, topic))
    if not matches:
        return ""
    matches.sort(key=lambda item: item[:2], reverse=True)
    cards = []
    for _, _, key, topic in matches[:3]:
        other = site["posts"][key]
        cards.append(f"""<a href="{esc(other['link'])}">
 <span class="thumb tint-{other['tint']}" aria-hidden="true">{other['cover_svg']}</span>
 <span><strong>{esc(other['title'])}</strong><small>{esc(topic)} · {other['reading']} 分钟</small></span>
 {icon('chevron-right')}
</a>""")
    return f'<nav class="related" aria-label="相关阅读"><h2>相关阅读</h2>{"".join(cards)}</nav>'


def render_post(site: dict, post: dict) -> str:
    old = recovered_head_soup(post) if post.get("recovered") else old_soup(post["rel"])
    crumbs: list[tuple[str, str | None]] = [("首页", "/"), ("分类", "/categories/")]
    for category in post["categories"]:
        crumbs.append((category["name"], category["href"]))
    meta_items = [
        ("calendar", f'<time datetime="{post["published"]}">{post["published"]}</time>'),
        ("clock", f'{post["reading"]} 分钟读完'),
        ("pen", f'约 {post["words"]} 字'),
    ]
    header = render_masthead(site["brand_svg"], "post", None, crumbs, esc(post["title"]), esc(post["summary"]), meta_items)
    rail, mobile = render_toc(post["toc"]) if post["toc"] else ("", "")
    tag_chips = "".join(f'<a class="tag-chip" href="{esc(tag["href"])}"><span aria-hidden="true">#</span>{esc(tag["name"])}</a>' for tag in post["tags"])
    taxonomy = (
        f'<div class="post__taxonomy"><span class="post__taxonomy-label">{icon("tag")}标签</span>{tag_chips}</div>'
        if post["tags"]
        else ""
    )
    footer = f"""<footer class="post__footer">
 {taxonomy}
 <div class="post__fineprint"><span>{icon('pen')}作者 {esc(post['author'])}</span><span>{icon('clock')}最后更新 <time datetime="{post['updated']}">{post['updated']}</time></span></div>
</footer>"""
    tools = """<div class="reader-tools" hidden>
 <div role="group" aria-label="正文字号">
  <button data-size="small" aria-label="小号字">小</button>
  <button data-size="normal" aria-label="默认字号">中</button>
  <button data-size="large" aria-label="大号字">大</button>
 </div>
 <button class="copy-link"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7L12 5M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7L12 19"/></svg><span aria-live="polite">复制链接</span></button>
</div>"""
    paper = f'<div class="post__paper">{tools}{mobile}\n<div class="prose">{post["prose_html"]}</div>\n{footer}\n</div>'

    order = site["home_order"]
    index = order.index(post["key"])
    newer = site["posts"][order[index - 1]] if index > 0 else None
    older = site["posts"][order[index + 1]] if index + 1 < len(order) else None
    nav_items: list[str] = []
    if newer:
        single = " is-single" if older is None else ""
        nav_items.append(
            f'<a class="post-nav__item is-prev{single}" href="{esc(newer["link"])}" rel="prev"><span class="post-nav__label is-prev">{icon("chevron-left")}上一篇</span><span class="post-nav__title">{esc(newer["title"])}</span><span class="post-nav__date">{newer["published"]}</span></a>'
        )
    if older:
        single = " is-single" if newer is None else ""
        nav_items.append(
            f'<a class="post-nav__item is-next{single}" href="{esc(older["link"])}" rel="next"><span class="post-nav__label">{'下一篇'}{icon("chevron-right")}</span><span class="post-nav__title">{esc(older["title"])}</span><span class="post-nav__date">{older["published"]}</span></a>'
        )
    post_nav = f'<nav class="post-nav" aria-label="相邻文章">{"".join(nav_items)}</nav>' if nav_items else ""
    main = f"""<main id="main" class="wrap page-main">
 <div class="post-layout">
  <article class="post">
   {paper}
   {post_nav}
   {render_related(site, post, index)}
  </article>
  {rail}
 </div>
</main>"""
    return render_shell(old, "page page--post", header, main, progress=True)


# ───────────────────────────── 页面：关于 ─────────────────────────────


def render_about(site: dict) -> str:
    rel = "about/index.html"
    old = old_soup(rel)
    article = old.select_one("article.article")
    content = article.select_one(".content")
    prose_html, toc = prepare_content(content, old, "关于鱼子酱")
    header = render_masthead(
        site["brand_svg"],
        "about",
        "about",
        [("首页", "/"), ("关于", None)],
        "关于鱼子酱",
        "关于这个名字，以及一段聚魂幡的传说。",
    )
    rail, mobile = render_toc(toc)
    footer = f"""<footer class="post__footer story-end">
 <div class="story-end__ornament" aria-hidden="true">✦ ✦ ✦</div>
 <div class="author-card">
  <img class="author-card__avatar" src="/img/head.webp" alt="" width="58" height="58" loading="lazy" decoding="async">
  <div class="author-card__text"><span class="author-card__name">Ethan Wilkins</span><span class="author-card__role">数据科学工程师 · 本站作者</span></div>
  <a class="author-card__link" href="https://github.com/phoenixlucky" target="_blank" rel="noopener">{icon('external')}GitHub</a>
 </div>
</footer>"""
    paper = f'<div class="post__paper">{mobile}\n<div class="prose">{prose_html}</div>\n{footer}\n</div>'
    main = f"""<main id="main" class="wrap page-main">
 <div class="post-layout">
  <article class="post">
   {paper}
  </article>
  {rail}
 </div>
</main>"""
    return render_shell(old, "page page--about", header, main, progress=True)


# ───────────────────────────── 页面：归档 ─────────────────────────────


def render_archive(site: dict, rel: str) -> str:
    route = route_from_rel(rel)
    old = old_soup("archives/index.html")
    entries = site["archives"][route]
    meta = site["archive_meta"][route]
    posts = site["posts"]
    kind = meta["kind"]
    year = meta["year"]
    month = meta["month"]
    page = meta["page"]
    total_pages = meta["total_pages"]
    total = meta["total"]
    variant = "index"
    base_route = route if page == 1 else route.rsplit("/page/", 1)[0]
    if total_pages > 0:
        pages_paths = [
            (base_route + "/") if number == 1 else f"{base_route}/page/{number}/"
            for number in range(1, total_pages + 1)
        ]
    else:
        pages_paths = []

    title_html = meta["page_title"]
    if kind == "all":
        if page == 1:
            crumbs: list[tuple[str, str | None]] = [("首页", "/"), ("归档", None)]
        else:
            crumbs = [("首页", "/"), ("归档", "/archives/"), (f"第 {page} 页", None)]
    elif kind == "year":
        if page == 1:
            crumbs = [("首页", "/"), ("归档", "/archives/"), (year, None)]
        else:
            crumbs = [("首页", "/"), ("归档", "/archives/"), (year, f"/archives/{year}/"), (f"第 {page} 页", None)]
    else:
        if page == 1:
            crumbs = [("首页", "/"), ("归档", "/archives/"), (year, f"/archives/{year}/"), (f"{int(month)} 月", None)]
        else:
            crumbs = [
                ("首页", "/"),
                ("归档", "/archives/"),
                (year, f"/archives/{year}/"),
                (f"{int(month)} 月", f"/archives/{year}/{month}/"),
                (f"第 {page} 页", None),
            ]

    meta_items: list[tuple[str, str]] = [("book", f"<strong>{total}</strong> 篇文章")]
    if total_pages > 1:
        meta_items.append(("layers", f"第 <strong>{page}</strong> / {total_pages} 页"))
    header = render_masthead(site["brand_svg"], variant, "archives", crumbs, title_html, meta_items=meta_items)

    periods = []
    for path, period in site["archive_meta"].items():
        if period["page"] != 1 or period["kind"] == "all":
            continue
        current = ' aria-current="page"' if path == base_route else ""
        if period["kind"] == "year":
            periods.append(f'<a class="period-year" href="{path}/"{current}>{period["year"]} 年</a>')
        else:
            periods.append(
                f'<a href="{path}/"{current}>{period["year"]} 年 {int(period["month"])} 月'
                f'<small>{period["total"]} 篇</small></a>'
            )
    picker = f"""<details class="periods">
 <summary>{icon("calendar")}按月查找{icon("chevron-down")}</summary>
 <nav aria-label="按年月查看文章"><a class="period-year" href="/archives/">全部归档</a>{"".join(periods)}</nav>
</details>"""
    rows_by_year: dict[str, list[str]] = {}
    for entry in entries:
        post = posts[entry["key"]]
        date = entry["date"]
        entry_year, month_num, day_num = date.split("-")
        cats = entry["cats"] or [c["name"] for c in post["categories"]]
        rows_by_year.setdefault(entry_year, []).append(
            f"""<li class="timeline__item">
 <a class="timeline__row" href="{esc(post['link'])}">
  <time class="timeline__date" datetime="{date}"><span class="timeline__month">{int(month_num)} 月</span><span class="timeline__day">{int(day_num):02d}</span></time>
  <span class="timeline__dot" aria-hidden="true"></span>
  <span class="timeline__content"><span class="timeline__title">{esc(post['title'])}</span><span class="timeline__meta"><span class="timeline__cat">{icon('folder')}{esc(' / '.join(cats))}</span><span>{icon('clock')}{post['reading']} 分钟读完</span></span></span>
  {icon('chevron-right', 'timeline__arrow')}
 </a>
</li>"""
        )
    sections = []
    for display_year, rows in rows_by_year.items():
        picker_block = f"\n   {picker}" if not sections else ""
        sections.append(f"""<div class="chronicle">
   <h2 class="chronicle__year"><span class="chronicle__num">{display_year}</span><span class="chronicle__unit">年</span></h2>{picker_block}
   <ol class="timeline">{"".join(rows)}</ol>
  </div>""")
    pager = ""
    if pages_paths:
        pages = [{"href": path, "label": str(i + 1), "current": i + 1 == page} for i, path in enumerate(pages_paths)]
        prev = {"href": pages_paths[page - 2], "label": "上一页"} if page > 1 else None
        next_ = {"href": pages_paths[page], "label": "下一页"} if page < total_pages else None
        pager = "\n " + render_pager(prev, next_, pages)
    main = f"""<main id="main" class="wrap page-main">
 <section class="archive" aria-label="文章时间线">
  {"".join(sections)}{pager}
 </section>
</main>"""
    return render_shell(old, "page page--archives", header, main, head_title=meta["head_title"])


# ───────────────────────────── 页面：分类 ─────────────────────────────


CAT_STYLE = {
    "AI": ("teal", "layers"),
    "前端开发": ("orange", "code"),
    "前端设计": ("pink", "palette"),
    "数据分析资料": ("blue", "chart"),
    "网页技术": ("purple", "bolt"),
}


def render_categories_index(site: dict) -> str:
    rel = "categories/index.html"
    old = old_soup(rel)
    cats = site["categories"]
    child_total = sum(len(c["children"]) for c in cats)
    header = render_masthead(
        site["brand_svg"],
        "index",
        "categories",
        [("首页", "/"), ("分类", None)],
        "分类",
        "按主题整理的文章地图，从主分类一路读到子分类。",
        [
            ("folder", f"<strong>{len(cats)}</strong> 个主分类"),
            ("layers", f"<strong>{child_total}</strong> 个子分类"),
            ("book", f"<strong>{len(site['home_order'])}</strong> 篇文章"),
        ],
    )
    featured = max(cats, key=lambda c: c["count"])
    ordered = [featured] + [c for c in cats if c is not featured]
    cards: list[str] = []
    for cat in ordered:
        tint, icon_name = CAT_STYLE.get(cat["name"], ("blue", "folder"))
        is_featured = cat is featured
        cls = "cat-card cat-card--featured" if is_featured else "cat-card"
        subcats = "".join(
            f'<li><a class="subcat" href="{esc(child["href"])}">{esc(child["name"])}<em>{child["count"]}</em></a></li>'
            for child in cat["children"]
        )
        if is_featured:
            subcat_note = (
                f"，分为 {len(cat['children'])} 个子分类" if cat["children"] else ""
            )
            note = f'<p class="cat-card__note">收录 {cat["count"]} 篇文章{subcat_note}。</p>'
        else:
            note = ""
        subcats_html = f'<ul class="subcats">{subcats}</ul>' if subcats else ""
        glyph = icon(icon_name, "cat-card__glyph") if is_featured else ""
        lines = [
            f'<div class="{cls}">',
            f' <div class="cat-card__top"><span class="cat-card__icon tint-{tint}">{icon(icon_name)}</span><span class="cat-card__count"><strong>{cat["count"]}</strong><span>篇</span></span></div>',
            f' <h2 class="cat-card__title"><a href="{esc(cat["href"])}">{esc(cat["name"])}{icon("chevron-right")}</a></h2>',
        ]
        for extra in (note, subcats_html, glyph):
            if extra:
                lines.append(f" {extra}")
        lines.append("</div>")
        const = "\n".join(lines)
        cards.append(const)
    main = f"""<main id="main" class="wrap page-main">
 <section aria-labelledby="all-categories">
  <div class="section-head"><h2 id="all-categories">{icon('grid')}全部分类</h2><span class="section-head__meta">{len(cats)} 个主分类 · {child_total} 个子分类</span></div>
  <div class="cat-grid">
{"".join(cards)}
  </div>
 </section>
</main>"""
    return render_shell(old, "page page--categories", header, main)


def render_category_detail(site: dict, rel: str) -> str:
    if old_page_exists(rel):
        old = old_soup(rel)
    else:
        old = old_soup("categories/AI/index.html")
    key = route_from_rel(rel)
    parent = None
    current = None
    for cat in site["categories"]:
        if cat["key"] == key:
            current = cat
            break
        for child in cat["children"]:
            if child["key"] == key:
                parent = cat
                current = child
                break
    assert current is not None, key
    posts_keys = site["tax_posts"][key]
    crumbs: list[tuple[str, str | None]] = [("首页", "/"), ("分类", "/categories/")]
    if parent:
        crumbs.append((parent["name"], parent["href"]))
        crumbs.append((current["name"], None))
        lead = f"「{parent['name']}」下的 {current['name']} 分类，共 {len(posts_keys)} 篇文章。"
    else:
        crumbs.append((current["name"], None))
        if current["children"]:
            lead = f"共 {len(posts_keys)} 篇文章，涵盖 {len(current['children'])} 个子分类。"
        else:
            lead = f"共 {len(posts_keys)} 篇文章，按发布时间从新到旧排列。"
    header = render_masthead(site["brand_svg"], "post", "categories", crumbs, esc(current["name"]), esc(lead))
    back = f'<a class="more-link" href="/categories/">{icon("layers")}查看全部分类{icon("chevron-right")}</a>'
    main = f"""<main id="main" class="wrap page-main">
 {render_listing(posts_keys, site, back)}
</main>"""
    return render_shell(old, "page page--category", header, main, head_title=f"分类: {current['name']} - 鱼子酱")


# ───────────────────────────── 页面：标签 ─────────────────────────────


TINTS = ["blue", "purple", "pink", "teal", "orange"]


def render_tags_index(site: dict) -> str:
    rel = "tags/index.html"
    old = old_soup(rel)
    tags = sorted(enumerate(site["tags"]), key=lambda pair: (-pair[1]["count"], pair[0]))
    header = render_masthead(
        site["brand_svg"],
        "index",
        "tags",
        [("首页", "/"), ("标签", None)],
        "标签",
        "从一个关键词出发，找到感兴趣的文章。",
        [
            ("hash", f"<strong>{len(tags)}</strong> 个标签"),
            ("book", f"<strong>{len(site['home_order'])}</strong> 篇文章"),
        ],
    )
    pills: list[str] = []
    for index, (_, tag) in enumerate(tags):
        count = tag["count"]
        classes = ["tag-pill"]
        if count >= 4:
            classes.extend(["tag-pill--lg", "tag-pill--hot"])
        else:
            classes.append(f"tint-{TINTS[index % len(TINTS)]}")
            if count >= 2:
                classes.append("tag-pill--md")
        pills.append(
            f'<a class="{" ".join(classes)}" href="{esc(tag["href"])}" aria-label="{esc(tag["name"])}，{count} 篇文章"><span class="tag-pill__hash" aria-hidden="true">#</span>{esc(tag["name"])}<span class="tag-pill__count" aria-hidden="true">{count}</span></a>'
        )
    main = f"""<main id="main" class="wrap page-main">
 <section aria-labelledby="all-tags">
  <div class="section-head"><h2 id="all-tags">{icon('hash')}全部标签</h2><span class="section-head__meta">按文章数量从多到少排列</span></div>
  <div class="cloud-card">
   <div class="tag-cloud">
{"".join(pills)}
   </div>
   <div class="cloud-foot"><span>共 {len(tags)} 个标签</span><span>字号越大，收录的文章越多</span></div>
  </div>
 </section>
</main>"""
    return render_shell(old, "page page--tags", header, main)


def render_tag_detail(site: dict, rel: str) -> str:
    if old_page_exists(rel):
        old = old_soup(rel)
    else:
        old = old_soup("tags/AI/index.html")
    key = route_from_rel(rel)
    tag = next(t for t in site["tags"] if t["key"] == key)
    posts_keys = site["tax_posts"][key]
    lead = f"{len(posts_keys)} 篇文章带有「{tag['name']}」标签。"
    title_html = f'<span class="hero__mark">#</span>{esc(tag["name"])}'
    header = render_masthead(site["brand_svg"], "post", "tags", [("首页", "/"), ("标签", "/tags/"), (tag["name"], None)], title_html, esc(lead))
    back = f'<a class="more-link" href="/tags/">{icon("hash")}查看全部 {len(site["tags"])} 个标签{icon("chevron-right")}</a>'
    main = f"""<main id="main" class="wrap page-main">
 {render_listing(posts_keys, site, back)}
</main>"""
    return render_shell(old, "page page--tag", header, main, head_title=f"标签: {tag['name']} - 鱼子酱")


# ───────────────────────────── 页面：旧分页与搜索索引 ─────────────────────────────


def render_more(site: dict) -> str:
    rel = "page/2/index.html"
    old = old_soup(rel)
    header = render_masthead(
        site["brand_svg"],
        "index",
        None,
        [("首页", "/"), ("更多文章", None)],
        "更多文章",
        "继续浏览较早写下的文章。",
        [("layers", "第 <strong>2</strong> 页")],
    )
    rows = "\n".join(render_post_row(site["posts"][key]) for key in site["more_keys"])
    pages = [
        {"href": "/", "label": "1", "current": False},
        {"href": "/page/2/", "label": "2", "current": True},
    ]
    pager = render_pager({"href": "/", "label": "上一页"}, None, pages)
    main = f"""<main id="main" class="wrap page-main">
 <div class="listing">
  <div class="post-list">
{rows}
  </div>
  {pager}
 </div>
</main>"""
    return render_shell(old, "page page--more", header, main, head_title="更多文章 - 鱼子酱")


def build_search_index(site: dict) -> list[dict]:
    def searchable_text(prose_html: str) -> str:
        """只取正文文字；去掉行号、语言标识与复制按钮，避免片段里混入界面文字。"""
        fragment = BeautifulSoup(prose_html, "lxml")
        for noise in fragment.select("td.gutter, .code-block__bar"):
            noise.decompose()
        return " ".join(fragment.get_text(" ", strip=True).split())

    entries: list[dict] = []
    for key in site["home_order"]:
        post = site["posts"][key]
        entries.append(
            {
                "title": post["title"],
                "link": post["link"],
                "summary": post["summary"],
                "category": " / ".join(c["name"] for c in post["categories"]),
                "date": post["published"],
                "tags": [t["name"] for t in post["tags"]],
                "kind": "文章",
                "text": searchable_text(post["prose_html"]),
            }
        )
    pages = [
        ("首页", "/", "鱼子酱的次元，个人博客首页。", "首页 鱼子酱 个人博客 最新文章 我的网站 GitHub"),
        ("归档", "/archives/", "全部文章的时间线归档。", "归档 时间线 全部文章 按时间"),
        ("分类", "/categories/", "按主题浏览全部分类。", "分类 主题 " + " ".join(c["name"] for c in site["categories"])),
        ("标签", "/tags/", "按关键词浏览全部标签。", "标签 关键词 " + " ".join(t["name"] for t in site["tags"])),
        ("关于", "/about/", "关于鱼子酱，以及一段聚魂幡的传说。", "关于 鱼子酱 Ethan Wilkins 聚魂幡 传说 冥主 梓妃"),
    ]
    for title, link, summary, text in pages:
        entries.append({"title": title, "link": link, "summary": summary, "kind": "页面", "text": text})
    return entries


def render_home(site: dict) -> str:
    """以 678a706 的首页为模板，把最新文章卡片换成合并后的全站文章。

    首页「我的网站」侧栏由静态 index.html 直接维护（含外链增删），
    重新生成时必须沿用现有 aside#sites，不能从旧基线把它回滚。
    """
    template = git("show", f"{BASELINE}:index.html").decode("utf-8")
    soup = BeautifulSoup(template, "lxml")
    home_version = ASSET_VERSION
    soup.select_one('link[href^="/css/home.css"]')["href"] = f"/css/home.css?v={home_version}"
    soup.select_one('script[src="/js/home.js"]')["src"] = f"/js/home.js?v={home_version}"
    soup.select_one(".search span").string = "搜索文章"
    soup.select_one("dialog form").insert_after(soup.new_tag("div", id="search-status", role="status"))
    browse = soup.new_tag("a", href="#main", attrs={"class": "browse"})
    browse.append("浏览文章")
    browse.append(BeautifulSoup(
        '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 4v16m-7-7 7 7 7-7"/></svg>',
        "html.parser",
    ).svg)
    soup.select_one(".actions").insert(0, browse)
    existing_path = ROOT / "index.html"
    if existing_path.exists():
        existing = BeautifulSoup(existing_path.read_text(encoding="utf-8"), "lxml")
        existing_sites = existing.select_one("aside#sites")
        baseline_sites = soup.select_one("aside#sites")
        if existing_sites is not None and baseline_sites is not None:
            replacement = BeautifulSoup(str(existing_sites), "lxml").select_one("aside#sites")
            if replacement is not None:
                baseline_sites.replace_with(replacement)
    section = soup.select_one("main > section")
    assert section is not None
    soup.main["id"] = "main"
    soup.body["data-search-index"] = "/content.json"
    for child in list(section.children):
        if (
            isinstance(child, Tag)
            and child.name == "a"
            and "article" in (child.get("class") or [])
        ):
            child.decompose()

    scenes = ("orbit", "peaks", "beacon", "aurora")
    for position, key in enumerate(site["home_order"]):
        scene = scenes[position % len(scenes)]
        post = site["posts"][key]
        category = post["categories"][0]["name"] if post["categories"] else ""
        category_html = f' <i></i> {icon("folder")} {esc(category)}' if category else ""
        arrow = icon("chevron-right")
        read_link = f'<span class="read-more">阅读全文{arrow}</span>' if position == 0 else ""
        card_html = (
            f'<a class="article" href="{esc(post["link"])}">'
            f'<img class="cover" src="/img/{scene}.svg" alt="" width="320" height="208">'
            f'<div><h3>{esc(post["title"])}</h3><p>{esc(post["summary"])}</p>'
            f'<small>{icon("calendar")} {esc(post["published"])}{category_html}{read_link}</small></div>'
            f'{"" if read_link else arrow}</a>'
        )
        card = BeautifulSoup(card_html, "html.parser").select_one("a.article")
        if card is None:
            raise RuntimeError(f"首页卡片生成失败：{post['title']}")
        section.append(card)
    return str(soup)


def render_legacy_more(site: dict) -> str:
    """旧的 /page/2/ 现在指向完整归档入口，保留一个正常的共享外壳页面。"""
    old = old_soup("page/2/index.html")
    header = render_masthead(
        site["brand_svg"],
        "index",
        None,
        [("首页", "/"), ("更多文章", None)],
        "更多文章",
        "原来的「更多文章」分页已经并入按时间线排列的完整归档。",
        [("book", f"<strong>{len(site['home_order'])}</strong> 篇文章")],
    )
    main = f"""<main id="main" class="wrap page-main">
 <div class="listing">
  <div class="listing-end">
   <p>全部文章现在都按发布时间列在归档时间线里。</p>
   <a class="more-link" href="/archives/">{icon("layers")}查看全部 {len(site["home_order"])} 篇文章归档{icon("chevron-right")}</a>
  </div>
 </div>
</main>"""
    return render_shell(old, "page page--more", header, main, head_title="更多文章 - 鱼子酱")


def build_content_json(site: dict) -> None:
    """首页搜索用的 content.json 同步成完整 65 篇与新的分类/标签列表。"""
    path = ROOT / "content.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    search_entries = build_search_index(site)
    payload["posts"] = [
        {"title": entry["title"], "text": entry["text"], "link": entry["link"]}
        for entry in search_entries
        if entry["kind"] == "文章"
    ]
    payload["tags"] = [
        {"name": tag["name"], "slug": tag["name"], "link": tag["href"]}
        for tag in site["tags"]
    ]
    categories = []
    for category in site["categories"]:
        categories.append(
            {"name": category["name"], "slug": category["name"], "link": category["href"]}
        )
        for child in category["children"]:
            categories.append(
                {
                    "name": child["name"],
                    "slug": f"{category['name']}/{child['name']}",
                    "link": child["href"],
                }
            )
    payload["categories"] = categories
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
        newline="\n",
    )


# ───────────────────────────── 入口 ─────────────────────────────


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    site = load_site()
    apply_legacy_editorial_fixes(site)
    merge_recovered_site(site)
    build_archives(site)

    catalog = [
        {field: site["posts"][key][field] for field in ("link", "title", "published")}
        for key in site["home_order"]
    ]
    (ROOT / "js/reading-catalog.js").write_text(
        "window.readingCatalog = " + json.dumps(catalog, ensure_ascii=False) + ";\n",
        encoding="utf-8", newline="\n",
    )
    reading_assets = f"""<script>try{{if(localStorage.getItem('night.theme')==='dark')document.documentElement.dataset.theme='dark'}}catch{{}}</script>
<link rel="stylesheet" href="/css/reading.css?v={ASSET_VERSION}">
<script defer src="/js/reading-catalog.js?v={ASSET_VERSION}"></script>
<script defer src="/js/reading.js?v={ASSET_VERSION}"></script>
</head>"""

    outputs: dict[str, str] = {}
    counts: Counter[str] = Counter()
    for key, post in site["posts"].items():
        outputs[post["rel"]] = render_post(site, post)
        counts["post"] += 1

    outputs["about/index.html"] = render_about(site)
    counts["about"] += 1

    for route, meta in site["archive_meta"].items():
        outputs[meta["rel"]] = render_archive(site, meta["rel"])
        counts["archive"] += 1

    outputs["categories/index.html"] = render_categories_index(site)
    counts["category"] += 1
    for category in site["categories"]:
        for entry in [category, *category["children"]]:
            rel = entry["key"].lstrip("/") + "/index.html"
            outputs[rel] = render_category_detail(site, rel)
            counts["category"] += 1

    outputs["tags/index.html"] = render_tags_index(site)
    counts["tag"] += 1
    for tag in site["tags"]:
        rel = tag["key"].lstrip("/") + "/index.html"
        outputs[rel] = render_tag_detail(site, rel)
        counts["tag"] += 1

    outputs["page/2/index.html"] = render_legacy_more(site)
    counts["legacy"] += 1

    expected = (
        len(site["posts"])
        + 1
        + len(site["archive_meta"])
        + 1
        + sum(1 + len(category["children"]) for category in site["categories"])
        + 1
        + len(site["tags"])
        + 1
    )
    if len(outputs) != expected:
        raise RuntimeError(f"页面数量不符：输出 {len(outputs)}，预期 {expected}")

    # 页内所有被引用的位图统一为 WebP；旧的夜航 PNG 只作为源文件保留。
    for rel, text in list(outputs.items()):
        outputs[rel] = (
            text.replace("/img/og_image.png", "/img/og_image.webp")
            .replace("</head>", reading_assets, 1)
            .replace("/img/head.jpg", "/img/head.webp")
            .replace("/img/favicon.svg", f"/img/favicon.svg?v={ASSET_VERSION}")
        )

    for rel, text in outputs.items():
        target = ROOT / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")

    homepage = (
        render_home(site)
        .replace("</head>", reading_assets, 1)
        .replace("/img/og_image.png", "/img/og_image.webp")
        .replace("/img/head.jpg", "/img/head.webp")
        .replace("/img/favicon.svg", f"/img/favicon.svg?v={ASSET_VERSION}")
    )
    (ROOT / "index.html").write_text(homepage, encoding="utf-8", newline="\n")

    index_entries = build_search_index(site)
    (ROOT / "search-index.json").write_text(
        json.dumps(index_entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n"
    )
    build_content_json(site)
    print(f"已输出 {len(outputs)} 个子页面：{counts}")
    print(f"搜索索引 {len(index_entries)} 条（{len(site['home_order'])} 篇文章 + {len(index_entries) - len(site['home_order'])} 个页面）")
    for post in sorted(site["posts"].values(), key=lambda p: p["order"]):
        print(f"  {post['published']}  {len(post['toc']):2d} 节目录  {post['title']}")


if __name__ == "__main__":
    main()
