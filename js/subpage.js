/* 子页面交互：零依赖、渐进增强。
   负责移动导航、全文搜索（含加载/失败/空结果）、代码复制、阅读进度与目录定位。 */
(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const isEditable = node => {
    if (!(node instanceof Element)) return false;
    return node.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(node.tagName);
  };

  /* ───────────── 移动端导航 ───────────── */

  const menu = $('.menu');
  const nav = $('#nav');
  if (menu && nav) {
    const setNav = open => {
      nav.classList.toggle('open', open);
      menu.setAttribute('aria-expanded', String(open));
    };
    menu.addEventListener('click', event => {
      event.stopPropagation();
      setNav(!nav.classList.contains('open'));
    });
    nav.addEventListener('click', event => {
      if (event.target.closest('a')) setNav(false);
    });
    document.addEventListener('click', event => {
      if (!nav.classList.contains('open')) return;
      if (nav.contains(event.target) || menu.contains(event.target)) return;
      setNav(false);
    });
    window.addEventListener('resize', () => {
      if (window.innerWidth > 700) setNav(false);
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && nav.classList.contains('open')) {
        setNav(false);
        menu.focus();
      }
    });
  }

  /* ───────────── 全文搜索 ───────────── */

  (() => {
    const dialog = $('#search-dialog');
    if (!dialog) return;

    const form = $('.search-form', dialog);
    const input = $('input[type="search"]', dialog);
    const results = $('#search-results', dialog);
    const openers = $$('[data-search-open]');
    const indexUrl = document.body.dataset.searchIndex || '/search-index.json';
    let indexState = 'idle'; // idle → loading → ready | error
    let entries = [];
    let pending = null;
    let activeIndex = -1;
    let lastOpener = null;

    const make = (tag, className, text) => {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    };

    const escapeRegExp = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

    const appendHighlighted = (parent, text, terms) => {
      if (!terms.length) {
        parent.append(document.createTextNode(text));
        return;
      }
      const ordered = [...terms].sort((a, b) => b.length - a.length);
      const matcher = new RegExp('(' + ordered.map(escapeRegExp).join('|') + ')', 'gi');
      for (const part of text.split(matcher)) {
        if (!part) continue;
        if (terms.includes(part.toLowerCase())) {
          parent.append(make('mark', '', part));
        } else {
          parent.append(document.createTextNode(part));
        }
      }
    };

    const makeSnippet = (text, terms) => {
      const source = String(text || '').replace(/\s+/g, ' ').trim();
      if (!terms.length) return source.length > 96 ? source.slice(0, 96) + '…' : source;
      const lower = source.toLowerCase();
      let hit = -1;
      let hitLength = 0;
      for (const term of terms) {
        const position = lower.indexOf(term);
        if (position !== -1 && (hit === -1 || position < hit)) {
          hit = position;
          hitLength = term.length;
        }
      }
      if (hit === -1) return source.length > 96 ? source.slice(0, 96) + '…' : source;
      const radius = 36;
      const start = Math.max(0, hit - radius);
      const end = Math.min(source.length, hit + hitLength + radius * 2);
      return (start > 0 ? '…' : '') + source.slice(start, end).trim() + (end < source.length ? '…' : '');
    };

    const renderState = (kind, title, detail, action) => {
      const box = make('div', 'search-state');
      box.setAttribute('role', 'status');
      if (kind === 'loading') {
        const spinner = make('span', 'search-spinner');
        spinner.setAttribute('aria-hidden', 'true');
        box.append(spinner);
      } else {
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 24 24');
        svg.setAttribute('aria-hidden', 'true');
        const paths = {
          error: '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.2m0 3.4v.1"/>',
          empty: '<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5M8 10.5h5"/>',
        };
        svg.innerHTML = paths[kind] || paths.empty;
        box.append(svg);
      }
      box.append(make('h3', '', title));
      if (detail) box.append(make('p', '', detail));
      if (action) {
        const button = make('button', '', action.label);
        button.type = 'button';
        button.dataset.searchAction = action.id;
        if (action.icon) button.insertAdjacentHTML('afterbegin', action.icon);
        box.append(button);
      }
      results.append(box);
    };

    const renderResultList = (list, terms, emptyQuery) => {
      const summary = make('p', 'search-summary');
      summary.setAttribute('role', 'status');
      summary.setAttribute('aria-live', 'polite');
      const label = make('span', '', emptyQuery ? '全部内容' : '找到 ');
      if (!emptyQuery) {
        const strong = make('strong', '', String(list.length));
        label.append(strong, document.createTextNode(' 条相关内容'));
      }
      const count = make('span', '', emptyQuery ? `共 ${list.length} 条` : '按 Enter 打开第一条');
      summary.append(label, count);
      results.append(summary);

      const ul = make('ul', 'search-list');
      list.forEach((entry, index) => {
        const li = document.createElement('li');
        const link = make('a', 'search-result');
        link.href = entry.link;
        link.dataset.index = String(index);

        const title = make('span', 'search-result__title');
        appendHighlighted(title, entry.title, terms);
        link.append(title);

        const meta = make('span', 'search-result__meta');
        meta.append(make('span', 'kind', entry.kind || '文章'));
        if (entry.category) meta.append(make('span', '', entry.category));
        if (entry.date) meta.append(make('span', '', entry.date));
        link.append(meta);

        let snippetText = emptyQuery ? (entry.summary || entry.text || '') : (entry.text || entry.summary || '');
        if (!emptyQuery && entry.tags && entry.tags.length) {
          // 命中标签或分类而正文没有该词时，片段改从标签与摘要中取，解释命中原因
          const hay = snippetText.toLowerCase();
          if (!terms.some(term => hay.includes(term))) {
            const extra = [entry.category, entry.tags.join('、'), entry.summary].filter(Boolean).join(' · ');
            const extraHay = extra.toLowerCase();
            if (terms.some(term => extraHay.includes(term))) snippetText = extra;
          }
        }
        const snippet = make('span', 'search-result__snippet');
        if (emptyQuery) {
          snippet.textContent = makeSnippet(snippetText, []);
        } else {
          appendHighlighted(snippet, makeSnippet(snippetText, terms), terms);
        }
        link.append(snippet);
        li.append(link);
        ul.append(li);
      });
      results.append(ul);
    };

    const render = () => {
      results.replaceChildren();
      activeIndex = -1;
      if (indexState === 'idle' || indexState === 'loading') {
        renderState('loading', '正在检索文章…', '第一次打开时需要载入全文索引，请稍候。');
        return;
      }
      if (indexState === 'error') {
        renderState(
          'error',
          '搜索索引暂时无法载入',
          '请检查网络连接后重试。文章页面本身仍可正常阅读。',
          {
            id: 'retry',
            label: '重新加载',
            icon: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v5h-5"/></svg>',
          }
        );
        return;
      }
      const query = input.value.trim().toLowerCase();
      const terms = query.split(/\s+/).filter(Boolean);
      if (!terms.length) {
        renderResultList(entries, [], true);
        return;
      }
      const matches = entries.filter(entry => terms.every(term => entry.haystack.includes(term)));
      if (!matches.length) {
        renderState(
          'empty',
          '没有找到相关文章',
          `没有与“${input.value.trim()}”匹配的内容。换一个关键词，或试试标题里的英文术语。`,
          { id: 'clear', label: '清空关键词' }
        );
        return;
      }
      renderResultList(matches, terms, false);
    };

    const loadIndex = () => {
      if (indexState === 'loading' && pending) return pending;
      indexState = 'loading';
      render();
      pending = (async () => {
        try {
          const response = await fetch(indexUrl);
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          const data = await response.json();
          if (!Array.isArray(data)) throw new Error('Unexpected search index');
          entries = data.map(entry => ({
            ...entry,
            haystack: [
              entry.title,
              entry.text || '',
              entry.summary || '',
              entry.category || '',
              ...(Array.isArray(entry.tags) ? entry.tags : []),
            ].join('\n').toLowerCase(),
          }));
          indexState = 'ready';
        } catch (error) {
          console.warn('[search] 索引载入失败：', error);
          indexState = 'error';
          entries = [];
        }
        pending = null;
        if (dialog.open) render();
      })();
      return pending;
    };

    const setActive = index => {
      const links = $$('.search-result', results);
      if (!links.length) return;
      activeIndex = (index + links.length) % links.length;
      links.forEach((link, i) => link.classList.toggle('is-active', i === activeIndex));
      links[activeIndex].scrollIntoView({ block: 'nearest' });
    };

    const openSearch = opener => {
      lastOpener = opener instanceof HTMLElement ? opener : null;
      input.value = '';
      if (!dialog.open) {
        if (typeof dialog.showModal === 'function') dialog.showModal();
        else dialog.setAttribute('open', '');
      }
      if (indexState === 'idle') loadIndex();
      else render();
      window.requestAnimationFrame(() => {
        input.focus();
        input.select();
      });
    };

    openers.forEach(button => button.addEventListener('click', () => openSearch(button)));

    input.addEventListener('input', render);
    input.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown') {
        event.preventDefault();
        setActive(activeIndex < 0 ? 0 : activeIndex + 1);
      } else if (event.key === 'ArrowUp') {
        event.preventDefault();
        setActive(activeIndex <= 0 ? -1 : activeIndex - 1);
      }
    });

    form.addEventListener('submit', event => {
      event.preventDefault();
      const links = $$('.search-result', results);
      if (!links.length) return;
      const target = links[activeIndex >= 0 ? activeIndex : 0];
      if (target) {
        dialog.close();
        window.location.assign(target.getAttribute('href'));
      }
    });

    dialog.addEventListener('click', event => {
      if (event.target === dialog) {
        dialog.close();
        return;
      }
      const closeButton = event.target.closest('.search-close');
      if (closeButton) {
        dialog.close();
        return;
      }
      const action = event.target.closest('[data-search-action]');
      if (action) {
        const name = action.dataset.searchAction;
        if (name === 'retry') loadIndex();
        if (name === 'clear') {
          input.value = '';
          input.focus();
          render();
        }
        return;
      }
      if (event.target.closest('a.search-result')) dialog.close();
    });

    dialog.addEventListener('close', () => {
      if (lastOpener && document.contains(lastOpener)) lastOpener.focus({ preventScroll: true });
    });

    window.addEventListener('online', () => {
      if (dialog.open && indexState === 'error') loadIndex();
    });

    document.addEventListener('keydown', event => {
      if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey) return;
      if (dialog.open || isEditable(event.target)) return;
      event.preventDefault();
      openSearch(document.activeElement);
    });
  })();

  /* ───────────── 代码复制 ───────────── */

  const legacyCopy = (text, trigger) => {
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '0';
    area.style.left = '-9999px';
    area.style.opacity = '0';
    document.body.append(area);
    area.focus();
    area.select();
    area.setSelectionRange(0, area.value.length);
    let copied = false;
    try {
      copied = document.execCommand('copy');
    } catch (error) {
      copied = false;
    }
    area.remove();
    trigger.focus({ preventScroll: true });
    return copied;
  };

  const copyText = async (text, trigger) => {
    let copied = false;
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(text);
        copied = true;
      } catch (error) {
        copied = false;
      }
    }
    return copied || legacyCopy(text, trigger);
  };

  const reader = $('.reader-tools');
  if (reader) {
    const sizes = $$('[data-size]', reader);
    const prose = $('.post__paper > .prose');
    const preference = 'night.reader.size';
    const setSize = size => {
      prose.dataset.size = size;
      sizes.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.size === size)));
    };
    let saved;
    try { saved = localStorage.getItem(preference); } catch { /* 存储不可用 */ }
    setSize(sizes.some(button => button.dataset.size === saved) ? saved : 'normal');
    sizes.forEach(button => button.addEventListener('click', () => {
      setSize(button.dataset.size);
      try { localStorage.setItem(preference, button.dataset.size); } catch { /* 仅本页生效 */ }
      window.dispatchEvent(new Event('resize'));
    }));

    const link = $('.copy-link', reader);
    const label = $('span', link);
    let timer;
    link.addEventListener('click', async () => {
      const copied = await copyText(location.origin + location.pathname, link);
      clearTimeout(timer);
      label.textContent = copied ? '已复制' : '复制失败';
      timer = setTimeout(() => { label.textContent = '复制链接'; }, 2200);
    });
    reader.hidden = false;
  }

  $$('.code-block').forEach(block => {
    const button = $('.code-copy', block);
    if (!button) return;
    let resetTimer = 0;

    button.addEventListener('click', async () => {
      const text = $$('.line', $('td.code', block))
        .map(line => line.textContent)
        .join('\n');
      const copied = await copyText(text, button);

      window.clearTimeout(resetTimer);
      button.classList.remove('is-copied', 'is-failed');
      button.classList.add(copied ? 'is-copied' : 'is-failed');
      button.textContent = copied ? '已复制' : '复制失败';
      button.setAttribute('aria-label', copied ? '代码已复制' : '复制失败，请手动选择代码');
      resetTimer = window.setTimeout(() => {
        button.classList.remove('is-copied', 'is-failed');
        button.textContent = '复制';
        button.setAttribute('aria-label', '复制代码');
      }, copied ? 1800 : 2600);
    });
  });

  /* ───────────── 表格横向滚动提示 ───────────── */

  const syncTableHints = () => {
    $$('.table-hint').forEach(hint => {
      const table = hint.nextElementSibling;
      if (!table || !table.classList.contains('table-scroll')) return;
      hint.classList.toggle('is-visible', table.scrollWidth > table.clientWidth + 1);
    });
  };

  syncTableHints();
  window.addEventListener('load', syncTableHints, { once: true });
  window.addEventListener('resize', syncTableHints, { passive: true });

  /* ───────────── 阅读进度、目录定位与返回顶部 ───────────── */

  (() => {
    const progressBar = $('.reading-progress span');
    const prose = $('.prose');
    const toTop = $('.to-top');
    const headings = $$('.prose h2[id], .prose h3[id], .prose h4[id], .prose h5[id], .prose h6[id]');
    const tocLinks = $$('.toc a[data-toc-target]');
    const tocNow = $('.toc-mobile__current');
    let ticking = false;

    const update = () => {
      ticking = false;
      const y = window.scrollY || window.pageYOffset || 0;

      if (progressBar && prose) {
        const rect = prose.getBoundingClientRect();
        const top = y + rect.top;
        const height = prose.offsetHeight;
        const viewport = window.innerHeight;
        let ratio = 0;
        if (height > viewport * 0.5) {
          const distance = Math.max(height - viewport + 120, 1);
          ratio = (y - top + 120) / distance;
        } else {
          ratio = y >= top ? 1 : 0;
        }
        ratio = Math.min(1, Math.max(0, ratio));
        progressBar.style.transform = `scaleX(${ratio.toFixed(4)})`;
      }

      if (toTop) toTop.hidden = y <= 480;

      if (headings.length && tocLinks.length) {
        let current = null;
        const marker = Math.min(160, window.innerHeight * 0.28);
        for (const heading of headings) {
          if (heading.getBoundingClientRect().top <= marker) current = heading;
          else break;
        }
        if (y + window.innerHeight >= document.documentElement.scrollHeight - 2) {
          current = headings[headings.length - 1];
        }
        const currentId = current ? current.id : '';
        let currentText = '';
        for (const link of tocLinks) {
          const active = Boolean(currentId) && link.getAttribute('data-toc-target') === currentId;
          link.classList.toggle('is-active', active);
          if (active) {
            link.setAttribute('aria-current', 'location');
            currentText = link.textContent.trim();
          } else {
            link.removeAttribute('aria-current');
          }
        }
        if (tocNow && currentText) tocNow.textContent = currentText;
      }
    };

    const requestUpdate = () => {
      // 后台标签页不会调度 requestAnimationFrame；此时直接更新，避免状态停在旧值
      if (document.hidden) {
        ticking = false;
        update();
        return;
      }
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(update);
    };

    window.addEventListener('scroll', requestUpdate, { passive: true });
    window.addEventListener('resize', requestUpdate, { passive: true });
    update();

    if (toTop) {
      toTop.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: reduceMotion.matches ? 'auto' : 'smooth' });
        const brand = $('.brand');
        if (brand) brand.focus({ preventScroll: true });
      });
    }
  })();
})();
