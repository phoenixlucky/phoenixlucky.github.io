#!/usr/bin/env python3
"""离线审计全部已发布文章的结构、格式残留、锚点与本地资源。

用法：python tools/audit_articles.py [--json 报告路径]
返回码：0 表示无硬性结构错误（可另有警告）；1 表示发现硬性错误。
内容事实与外部链接可达性不在本脚本内判定，见 docs/ 下的人工审阅报告。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

ROOT = Path(__file__).resolve().parent.parent


def audit(limit: int = 80) -> tuple[dict, list[dict]]:
    hard: list[dict] = []
    warn: list[dict] = []

    def add(bucket: list[dict], kind: str, title: str, detail: str) -> None:
        bucket.append({"kind": kind, "title": title, "detail": detail})

    # 以生成器导出的阅读目录为准，历史文章和定时新增文章一视同仁。
    catalog_text = (ROOT / "js/reading-catalog.js").read_text(encoding="utf-8")
    match = re.fullmatch(r"window\.readingCatalog = (.*);\s*", catalog_text, flags=re.S)
    if not match:
        add(hard, "reading-catalog", "js/reading-catalog.js", "无法解析阅读目录")
        catalog: list[dict] = []
    else:
        catalog = json.loads(match.group(1))
    pages = sorted(
        ROOT / unquote(urlsplit(entry["link"]).path).strip("/") / "index.html"
        for entry in catalog
    )
    stats = Counter()
    external: dict[str, set[str]] = defaultdict(set)
    summaries: list[dict] = []
    for path in pages:
        raw = path.read_text(encoding="utf-8")
        soup = BeautifulSoup(raw, "lxml")
        prose = soup.select_one("article.post .prose")
        title = soup.h1.get_text(" ", strip=True) if soup.h1 else "（无标题）"
        stats["articles"] += 1
        if prose is None:
            add(hard, "missing-prose", title, path.relative_to(ROOT).as_posix())
            continue

        # 文档元数据
        if len(soup.find_all("h1")) != 1:
            add(hard, "h1-count", title, str(len(soup.find_all("h1"))))
        if title != title.strip() or "  " in title:
            add(warn, "title-whitespace", title, repr(title))
        desc = soup.select_one('meta[name="description"]')
        if not desc or not desc.get("content", "").strip():
            add(hard, "meta-description", title, "missing/empty")
        canon = soup.select_one('link[rel="canonical"]')
        expected = "/" + path.parent.relative_to(ROOT).as_posix() + "/"
        if not canon or unquote(urlsplit(canon.get("href", "")).path) != expected:
            add(hard, "canonical", title, f"{canon and canon.get('href')} != {expected}")
        # 标题层级、唯一 ID 与目录锚点
        headings = prose.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
        levels = [int(h.name[1]) for h in headings]
        stats["headings"] += len(levels)
        if levels:
            if levels[0] != 2:
                add(hard, "heading-start", title, f"first h{levels[0]}")
            for a, b in zip(levels, levels[1:]):
                if b > a + 1:
                    add(hard, "heading-skip", title, f"h{a} → h{b}")
                    break
        else:
            add(warn, "no-headings", title, f"length {len(prose.get_text(strip=True))}")
        ids: Counter[str] = Counter(tag["id"] for tag in prose.find_all(id=True))
        for ident, count in ids.items():
            if count > 1:
                add(hard, "duplicate-id", title, f"{ident} ×{count}")
        toc_links = [a.get("href") for a in soup.select(".post-layout a[href^='#']")]
        for href in toc_links:
            if len(href) > 1 and href[1:] not in ids:
                add(hard, "toc-dead-anchor", title, href)
        for h in headings:
            hid = h.get("id", "")
            text = h.get_text(" ", strip=True)
            if not hid or not text:
                add(hard, "heading-empty-or-id", title, repr(text[:60]))
            elif toc_links and "#" + hid not in toc_links:
                add(hard, "heading-not-in-toc", title, f"{hid}: {text[:50]}")
            if h.find("code") is None and re.search(r"\*\*|`", text):
                add(warn, "literal-operators-in-heading", title, text[:100])
        # 近重复的开篇 H2（保留为格式提示，不自动删去作者小标题）
        if headings and headings[0].name == "h2":
            a = re.sub(r"[^\w\u4e00-\u9fff]", "", headings[0].get_text()).lower()
            b = re.sub(r"[^\w\u4e00-\u9fff]", "", title).lower()
            if a == b:
                add(warn, "redundant-opening-heading", title, headings[0].get_text(" ", strip=True)[:100])

        # 表格：排除代码高亮内部的布局 table
        wrappers = prose.select("div.table-scroll")
        stats["data-tables"] += len(wrappers)
        wrapped_ids = {id(t) for w in wrappers for t in w.find_all("table")}
        for w in wrappers:
            if w.get("tabindex") != "0" or w.get("role") != "group" or not w.get("aria-label"):
                add(hard, "table-wrapper-a11y", title, str(w.attrs))
        for table in prose.find_all("table"):
            if table.find_parent("figure", class_="code-block"):
                continue
            if id(table) not in wrapped_ids:
                add(hard, "table-unwrapped", title, table.get_text(" ", strip=True)[:80])
                continue
            rows = [tr.find_all(["th", "td"], recursive=False) for tr in table.find_all("tr")]
            if not rows or not rows[0]:
                add(hard, "table-empty", title, "")
                continue
            widths = [len(r) for r in rows]
            if len(set(widths)) > 1 and not table.find(attrs={"colspan": True}) and not table.find(attrs={"rowspan": True}):
                add(hard, "table-ragged", title, str(widths))
            if not all(c.name == "th" for c in rows[0]):
                add(warn, "table-header-row", title, "first row is not entirely th")
            if not table.find("thead"):
                add(warn, "table-no-thead", title, str(widths))
            empty = []
            for ri, row in enumerate(rows, 1):
                for ci, cell in enumerate(row, 1):
                    # 有子元素（如颜色示例 span）不算空；纯空白才算。
                    if not cell.get_text(strip=True) and not cell.find(True):
                        empty.append(f"r{ri}c{ci}")
            if empty:
                add(warn, "table-blank-cells", title, ", ".join(empty))

        # 代码块：行号、内容、标签、复制按钮、围栏残留
        for fig in prose.find_all("figure"):
            classes = fig.get("class") or []
            if "code-block" not in classes:
                add(warn, "figure-unknown", title, str(classes))
                continue
            stats["code-blocks"] += 1
            lang = fig.get("data-lang", "")
            if not lang or lang == "?":
                add(hard, "code-lang-missing", title, "")
            if not all(fig.select_one(sel) is not None for sel in (".code-block__bar", ".code-block__lang", "button.code-copy", ".code-block__scroll")):
                add(hard, "code-ui-incomplete", title, lang)
            gutter = fig.select("td.gutter pre span.line")
            lines = fig.select("td.code pre span.line")
            if len(gutter) != len(lines):
                add(hard, "code-linecount", title, f"{lang}: {len(gutter)} vs {len(lines)}")
            code = "\n".join(x.get_text() for x in lines)
            if not code.strip():
                add(warn, "code-empty", title, lang)
            if "```" in code or "\ufffd" in code:
                add(hard, "code-corruption", title, f"{lang}: fence/replacement char")
            if fig.select("td.code div, td.code p, td.code h1, td.code h2"):
                add(hard, "code-nested-block", title, lang)
        if prose.find("pre") and not prose.select("figure.code-block"):
            add(hard, "pre-outside-code-block", title, "")

        # 可见文本中的 Markdown/实体/LaTeX 残留（代码内不算）
        for node in prose.find_all(string=True):
            if isinstance(node, Comment) or node.find_parent(["pre", "code", "script", "style", "svg"]):
                continue
            txt = str(node)
            for pattern, label in [
                (r"\*\*", "**"), (r"(?<!`)`(?!`)", "backtick"), (r"&(?:nbsp|amp|lt|gt|quot);", "entity"),
                (r"\\\*\\\*", "escaped **"), (r"\\(?:frac|bar|text|min|max|log|sigma|mu)\b", "TeX command"),
                (r"\]\([^)]+\)", "markdown link"), (r"\ufffd", "replacement char"),
            ]:
                if re.search(pattern, txt):
                    add(hard, "visible-markup-" + label, title, repr(txt.strip()[:140]))
        # 图片/媒体与占位符
        for img in prose.find_all("img"):
            stats["content-images"] += 1
            src = img.get("src", "")
            if not src or src.startswith(("data:", "/", "http")):
                pass
            if not src.strip():
                add(hard, "img-empty-src", title, str(img)[:120])
            if not img.has_attr("alt"):
                add(warn, "img-no-alt", title, src[:120])
        for ph in prose.select(".image-missing"):
            add(warn, "known-missing-original-image", title, ph.get_text(strip=True))
        for tag in prose.find_all(["iframe", "video", "audio", "canvas", "object", "embed"]):
            add(warn, "embedded-media-not-audited", title, tag.name)

        # 链接与跟踪参数
        for a in prose.find_all("a", href=True):
            href = a.get("href", "").strip()
            text = a.get_text(" ", strip=True)
            if not href:
                add(hard, "empty-href", title, str(a)[:100])
            elif href.startswith("#"):
                if len(href) > 1 and href[1:] not in ids:
                    add(hard, "dead-fragment", title, href)
            elif href.startswith(("http:", "https:", "//")):
                stats["external-link-occurrences"] += 1
                external[href].add(title)
                parts = urlsplit("https:" + href if href.startswith("//") else href)
                for key, _ in [pair.split("=", 1) if "=" in pair else (pair, "") for pair in parts.query.split("&") if pair]:
                    if key.lower().startswith("utm_") or key.lower() in {"gclid", "fbclid", "srsltid", "mc_cid", "mc_eid"}:
                        add(hard, "tracking-parameter", title, href[:160])
                if not text and not a.find(["img", "svg"]):
                    add(hard, "empty-link-text", title, href[:100])
            elif re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", href):
                add(warn, "non-web-link-scheme", title, href[:100])
            else:
                candidate = unquote(urlsplit(href).path)
                target = ROOT / candidate.lstrip("/") if candidate.startswith("/") else path.parent / candidate
                if target.is_dir():
                    target = target / "index.html"
                stats["local-links-checked"] += 1
                if not target.exists():
                    add(hard, "local-link-missing", title, href)
            if not text and not a.find(["img", "svg"]):
                add(hard, "empty-link-text", title, href[:100])

        # 摘要格式与可疑硬编码信息（后者只提示，不输出完整凭据样式串）
        lead = soup.select_one(".hero__lead")
        summary = lead.get_text(" ", strip=True) if lead else ""
        if not summary:
            add(hard, "summary-missing", title, "")
        bad_summary = []
        if re.search(r"[│┌└┐┘├┤┬┴┼▼]", summary):
            bad_summary.append("ASCII/box diagram")
        if re.search(r"…$", summary):
            bad_summary.append("ends mid-summary with ellipsis")
        if re.search(r"\\(?:frac|bar|text|dots|to|mu|sigma|max|min|log)\b", summary):
            bad_summary.append("raw TeX")
        if bad_summary:
            add(warn, "summary-format", title, ", ".join(bad_summary))
        summaries.append({"title": title, "length": len(summary), "text": summary})
        plain = prose.get_text(" ", strip=True)
        # 只审计代码块中真正可执行的示例；正文解释“不要使用 -p密码”不算风险。
        code_only = "\n".join(
            "\n".join(x.get_text() for x in fig.select("td.code pre span.line"))
            for fig in prose.select("figure.code-block")
        )
        if re.search(r"(?:^|\s)-p(?:[A-Za-z0-9_!@#$%^&*.]{3,}|密码|YourPassword)", code_only) or re.search(r"-p(?:123456|密码|YourPassword)", code_only):
            add(warn, "hardcoded-password-example", title, "代码块中的命令行 -p 参数含示例口令")
        if re.search(r"/root/|/home/[A-Za-z0-9_.-]+/|[A-Za-z]:\\\\Users\\\\", plain):
            add(warn, "personal-absolute-path", title, "正文或代码含本机绝对路径")
        # 元数据与本地资源计数
        stats["toc-anchors"] += len([h for h in headings if h.get("id")])

    # 站点产物与索引一致性
    home = BeautifulSoup((ROOT / "index.html").read_text(encoding="utf-8"), "lxml")
    stats["home-post-cards"] = len(home.select("main a.article"))
    content = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
    stats["content-json-posts"] = len(content.get("posts", []))
    search = json.loads((ROOT / "search-index.json").read_text(encoding="utf-8"))
    stats["search-index-entries"] = len(search)
    generated = [
        p for p in ROOT.rglob("index.html")
        if p.relative_to(ROOT).parts[0] not in {".git", ".cache", "recovered", "tools", "source"}
    ]
    stats["generated-pages-total"] = len(generated)
    stats["subpages-index-html"] = len(generated) - int((ROOT / "index.html") in generated)
    expected_articles = len(catalog)
    if stats["articles"] != expected_articles:
        add(hard, "pipeline-count", "articles", f"{stats['articles']} != {expected_articles}")
    if (
        stats["home-post-cards"] != expected_articles
        or stats["content-json-posts"] != expected_articles
        or stats["search-index-entries"] != expected_articles + 5
    ):
        add(hard, "pipeline-count", "home/content/search", f"{stats['home-post-cards']}/{stats['content-json-posts']}/{stats['search-index-entries']}")
    report = {
        "stats": dict(stats),
        "external_unique_urls": len(external),
        "external_urls": sorted(external),
        "hard_errors": hard,
        "warnings": warn,
        "summaries": summaries,
    }
    return report, hard


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", dest="json_path")
    args = parser.parse_args()
    report, hard = audit()
    print("文章离线审计：")
    for key, value in report["stats"].items():
        print(f"  {key}: {value}")
    print(f"  外链出现 {report['stats'].get('external-link-occurrences', 0)} 次，去重后 {report['external_unique_urls']} 个")
    warn_groups = Counter(w["kind"] for w in report["warnings"])
    print(f"硬性错误 {len(hard)} 项；提示 {len(report['warnings'])} 项：{dict(warn_groups)}")
    for item in hard[:80]:
        print(f"  [ERROR] {item['kind']} · {item['title']} :: {item['detail']}")
    for item in report["warnings"][:80]:
        print(f"  [WARN ] {item['kind']} · {item['title']} :: {item['detail']}")
    if args.json_path:
        Path(args.json_path).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 1 if hard else 0


if __name__ == "__main__":
    raise SystemExit(main())
