---
title: "DrissionPage 4.1 入门：浏览器模式与数据包模式"
date: "2025-08-05 17:09:40"
updated: "2026-12-16"
published_at: "2025-08-05T09:09:40.337771859Z"
slug: "drissionpage4.1入门"
permalink: "/archives/drissionpage4.1%E5%85%A5%E9%97%A8"
author: "Ethan Wilkins"
categories: ["编程基础"]
tags: ["爬虫"]
excerpt: "对照 DrissionPage 4.1.1.x 公开接口，说明安装、ChromiumPage/SessionPage/WebPage 选择、模式切换、元素定位与浏览器配置，并纠正旧教程的失效写法。"
cover: ""
cover_file: null
halo_post: "eba23eb1-d0df-4bfc-910c-387fc13c22e4"
halo_head_snapshot: "4f6a467e-2789-492a-98bb-65f702fb7bd1"
halo_base_snapshot: "31092900-5354-44b7-ab8e-ff1f3878c8a2"
halo_raw_type: "markdown"
restored_by: "base+patch"
in_current_site: false
---
## 一、它解决什么问题

DrissionPage 是一个 Python 网页自动化工具，可以控制 Chromium 内核浏览器，也可以直接收发 HTTP 数据包。它把两种常见需求放在相近的接口下：

- **浏览器模式（d 模式）**：驱动 Chrome、Edge 等 Chromium 内核浏览器，适合需要执行 JavaScript、点击、输入或等待动态渲染的页面。
- **数据包模式（s 模式）**：对 `requests` 和 `lxml` 的封装，不启动浏览器，适合接口请求、静态 HTML 和大批量抓取。

本文示例以 PyPI 的 **DrissionPage 4.1.1.x** 为准；已对照 4.1.1.1 和 4.1.1.4 的发行包核对导入名、构造参数与方法名。旧版教程里的 `DrissionPage()`、`set_driver_mode()`、`wp.headers` 等写法不属于 4.1.1 的公开接口。

## 二、安装与选择页面类

```bash
python -m pip install DrissionPage
# 需要升级时：
python -m pip install --upgrade DrissionPage
```

先按任务选择入口类，不要把所有功能都塞进同一个对象：

| 需求 | 推荐入口 | 说明 |
|---|---|---|
| 只操作浏览器、不切换请求模式 | `ChromiumPage` | 浏览器对象与一个标签页封装在一起 |
| 只发 HTTP 请求并解析页面 | `SessionPage` | 轻量，不启动浏览器 |
| 需要在浏览器与数据包模式之间切换 | `WebPage` | 自身及生成的标签页支持 `change_mode()` |
| 需要统一管理多个标签页 | `Chromium` | 用 `latest_tab`、`new_tab()` 等取得标签页对象 |

```python
from DrissionPage import SessionPage

page = SessionPage()
page.get("https://example.com")
print(page.title)
page.close()
```

```python
from DrissionPage import ChromiumPage

page = ChromiumPage()
page.get("https://example.com")
print(page.title)
page.quit()          # 关闭浏览器；仅关闭当前页可用 close()
```

`ChromiumPage()` 会按本机配置自动寻找浏览器；如果环境中有多个浏览器或安装在非默认位置，可用下一节的 `ChromiumOptions` 指定。

## 三、用 WebPage 在两种模式间切换

`WebPage` 的 `mode` 取值为 `'d'` 或 `'s'`，默认 `'d'`。`change_mode()` 省略参数时在当前模式间切换，也可以显式传 `'s'` 或 `'d'`；默认会携带 Cookie，并在切回可访问状态时打开当前 URL。

```python
from DrissionPage import WebPage

page = WebPage(mode="d")
page.get("https://example.com")
print(page.title)        # 浏览器中的标题

page.change_mode("s")    # 切到数据包模式
print(page.title)        # 会话中的标题

page.change_mode("d")    # 再切回浏览器模式
page.quit()
```

应用场景：先在浏览器中完成需要 JavaScript 的登录，再切到 s 模式用同一会话请求后续页面。为降低对目标站点的干扰，应遵守其 `robots.txt`、服务条款和访问频率限制，不使用绕过访问控制或干扰他人系统的方式。

## 四、初始化浏览器选项

浏览器启动参数由 `ChromiumOptions` 管理，常见设置都有独立方法；不需要使用已经标注“即将废弃”的 `set_paths()`。

```python
from DrissionPage import ChromiumOptions, ChromiumPage

co = ChromiumOptions()
# 仅当自动寻找浏览器失败时需要，路径换成自己的浏览器可执行文件：
co.set_browser_path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
co.headless()                         # 无界面运行
co.set_download_path(r"D:\downloads") # 默认下载目录
co.incognito()                        # 无痕模式

page = ChromiumPage(addr_or_opts=co)
page.get("https://example.com")
print(page.title)
page.quit()
```

`headless()`、`incognito()` 均可传 `False` 关闭对应设置；更多选项见官方文档的“浏览器配置”章节。

## 五、定位、提取与操作元素

`ele()` 返回单个元素（默认取第一个匹配），`eles()` 返回匹配列表；找不到时默认会等待到超时。定位语法仍以浏览器当前的 DOM 为准：

```python
title = page.ele("tag:h1")
search_box = page.ele("#searchInput")      # CSS：# 表示按 id 查找
items = page.eles(".product-item")         # CSS：按 class 查找
buttons = page.eles("tag:button")           # 按标签名
login = page.ele("@value=登录")             # 按属性值查找

print(title.text)                          # 可见文本
print(title.attr("class"))                 # 指定属性
print(title.attrs)                         # 全部属性组成的字典
print(title.html)                          # 外部 HTML
```

浏览器模式下可以对元素执行交互：

```python
search_box.input("DrissionPage", clear=True)  # 先清空再输入
login.click()
page.wait.ele_displayed("tag:h2", timeout=10)  # 等待元素显示
```

注意三点：

1. `input()` 默认 `clear=False`，不会自动清空原内容；需要清空时显式传 `clear=True`。
2. 等待方法名是 `ele_displayed()`（过去式），不是 `ele_display()`。
3. `.text`、`.html`、`.attrs` 是属性；`input()`、`click()`、`attr()` 才是方法。不同版本的定位语法细节可能扩展，优先使用官方文档验证过的 CSS 或简单定位符。

## 六、关于状态与下载

- Cookie 用 `page.cookies()` 读取，不是 `page.headers`；浏览器模式的请求头由浏览器维护，文章不需要也不建议伪造。
- `WebPage.change_mode()` 默认 `copy_cookies=True`，可在模式切换时转交 Cookie；也可以显式使用 `cookies_to_session()`、`cookies_to_browser()`。
- 下载目录优先通过 `ChromiumOptions.set_download_path()` 配置。下载涉及浏览器行为，具体等待和命名接口以所用版本的官方“下载”文档为准。

## 七、学习资源

- [GitHub 项目源码](https://github.com/g1879/drissionpage)：查看版本、Issue 与发行说明。
- [DrissionPage 官方文档](https://drissionpage.cn/)：安装、导入、浏览器控制、SessionPage、下载与 API 参考。
- [官方教程与社区入口](https://drissionpage.cn/tutorials/xingqiu)：视频、社群和进阶资料。

旧版 Gitee 文档站与 Gitee 教程仓库已返回 404，请以上述当前官方入口为准。升级后若某项接口变化，以对应版本的发行说明和官方文档为准。
