(() => {
  'use strict';
  const catalog = window.readingCatalog;
  const byPath = new Map(catalog.map(post => [decodeURI(post.link), post]));
  const current = byPath.get(decodeURI(location.pathname.replace(/index\.html$/, '')));
  const prose = document.querySelector('.post__paper > .prose');
  const root = document.documentElement;
  const shelf = document.createElement('div');
  shelf.className = 'wrap shelf';
  shelf.innerHTML = `
    <div class="shelf-row" role="group" aria-label="阅读工具">
      <button data-view="recent"><svg viewBox="0 0 24 24"><path d="M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l4 2"/></svg>阅读足迹</button>
      <button data-view="saved"><svg viewBox="0 0 24 24"><path d="M6 3h12v18l-6-4-6 4Z"/></svg>收藏夹</button>
      <button data-view="heat"><svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4m8-4v4M8 15h1m3 0h1m3 0h1"/></svg>创作热力图</button>
      <button class="wander"><svg viewBox="0 0 24 24"><path d="M3 6h2c6 0 7 12 13 12h3m-3-3 3 3-3 3M3 18h2q2 0 4-3m6-7q1-2 4-2h2m-3-3 3 3-3 3"/></svg>随机漫游</button>
      <button class="theme"><svg viewBox="0 0 24 24"><path d="M20.8 14A9 9 0 0 1 10 3.2 9 9 0 1 0 20.8 14Z"/></svg><span></span></button>
    </div>
    <div id="shelf-panel" hidden></div><div role="status"></div>`;
  document.querySelector('header').after(shelf);
  const panel = shelf.querySelector('#shelf-panel');
  const tabs = [...shelf.querySelectorAll('[data-view]')];
  shelf.querySelectorAll('svg').forEach(svg => svg.setAttribute('aria-hidden', 'true'));
  const theme = shelf.querySelector('.theme');
  function syncTheme() {
    theme.querySelector('span').textContent = root.dataset.theme === 'dark' ? '浅色模式' : '深色模式';
  }
  syncTheme();
  theme.onclick = () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    syncTheme();
    try { localStorage.setItem('night.theme', root.dataset.theme); } catch { /* 当前页生效 */ }
  };
  const choices = catalog.filter(item => item !== current);
  shelf.querySelector('.wander').onclick = () => {
    location.assign(choices[Math.floor(Math.random() * choices.length)].link);
  };

  const memory = {};
  function read(key) {
    if (memory[key]) return memory[key];
    try {
      const items = JSON.parse(localStorage.getItem('night.' + key) || '[]');
      return items.filter(item => item && byPath.has(item.path));
    } catch { return []; }
  }
  function write(key, items) {
    try {
      localStorage.setItem('night.' + key, JSON.stringify(items));
    } catch {
      memory[key] = items;
      shelf.querySelector('[role=status]').textContent = '浏览器存储不可用，阅读记录和收藏仅在本页有效。';
    }
  }
  function element(parent, tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    parent.append(node);
    return node;
  }
  let view = '';
  let bookmark;
  const path = current && decodeURI(current.link);
  function syncBookmark() {
    if (!bookmark) return;
    const saved = read('saved').some(item => item.path === path);
    bookmark.textContent = saved ? '★ 已收藏' : '☆ 收藏';
    bookmark.setAttribute('aria-pressed', saved);
  }
  function toggleSaved(target) {
    const items = read('saved');
    const rest = items.filter(item => item.path !== target);
    if (rest.length === items.length) rest.unshift({path: target});
    write('saved', rest);
    syncBookmark();
    if (view === 'saved') render();
  }
  function render() {
    panel.replaceChildren();
    panel.hidden = !view;
    tabs.forEach(tab => tab.setAttribute('aria-expanded', tab.dataset.view === view));
    if (!view) return;
    if (view === 'heat') return heatmap();
    const items = read(view);
    const recent = view === 'recent';
    element(panel, 'p', recent ? '最近阅读的 20 篇文章 · 仅保存在此浏览器' : '我的收藏 · 仅保存在此浏览器');
    if (!items.length) {
      element(panel, 'p', recent ? '还没有阅读记录，打开文章后会自动记录进度。' : '还没有收藏，在文章开头点击「☆ 收藏」即可添加。');
    }
    for (const item of items) {
      const post = byPath.get(item.path);
      const row = element(panel, 'div', '');
      row.className = 'shelf-item';
      const link = element(row, 'a', post.title);
      link.href = post.link;
      if (recent) {
        element(row, 'span', item.percent + '%');
        if (item.percent > 0) {
          link.hash = 'resume';
          if (post === current) link.onclick = event => {
            event.preventDefault();
            view = '';
            render();
            resume(item);
          };
        }
      }
      const remove = element(row, 'button', recent ? '移除' : '取消收藏');
      remove.setAttribute('aria-label', remove.textContent + ' ' + post.title);
      remove.onclick = () => {
        if (recent) {
          if (post === current) tracking = false;
          write(view, items.filter(entry => entry !== item));
          render();
        } else toggleSaved(item.path);
        tabs.find(tab => tab.dataset.view === view).focus({preventScroll:true});
      };
    }
  }
  tabs.forEach(tab => {
    tab.setAttribute('aria-controls', panel.id);
    tab.onclick = () => {
      view = view === tab.dataset.view ? '' : tab.dataset.view;
      render();
    };
  });
  render();
  window.addEventListener('pageshow', event => {
    if (!event.persisted) return;
    try { root.dataset.theme = localStorage.getItem('night.theme') || 'light'; } catch { /* 当前页生效 */ }
    syncTheme();
    syncBookmark();
    if (view) render();
  });
  window.addEventListener('storage', event => {
    if (event.key === 'night.theme') {
      root.dataset.theme = event.newValue;
      syncTheme();
    }
    if (event.key === 'night.saved' || event.key === 'night.recent') {
      syncBookmark();
      if (view !== 'heat') render();
    }
  });

  // 以正文块和块内比例定位，换字号或屏幕宽度后仍能接近原段落。
  let tracking = true;
  function resume(item) {
    const block = prose.children[item.block];
    if (!block) return;
    const rect = block.getBoundingClientRect();
    window.scrollTo({top: scrollY + rect.top + rect.height * item.offset - 80, behavior:'instant'});
  }
  if (prose && current) {
    bookmark = document.createElement('button');
    bookmark.className = 'bookmark';
    document.querySelector('.copy-link').before(bookmark);
    bookmark.onclick = () => toggleSaved(path);
    syncBookmark();
    const entries = read('recent');
    const previous = entries.find(item => item.path === path);
    function record(item) {
      write('recent', [item, ...read('recent').filter(entry => entry.path !== path)].slice(0, 20));
    }
    record(previous || {path, percent:0});
    if (previous?.percent && location.hash === '#resume') {
      resume(previous);
      history.replaceState(null, '', location.pathname + location.search);
    } else if (previous?.percent && !location.hash) {
      const go = element(document.querySelector('.reader-tools'), 'button', '继续阅读 ' + previous.percent + '%');
      go.className = 'continue';
      go.onclick = () => resume(previous);
    }
    let timer;
    function save() {
      clearTimeout(timer);
      const rect = prose.getBoundingClientRect();
      if (!tracking || rect.top > 80 || view || !prose.children.length) return;
      const block = Array.from(prose.children).findIndex(child => child.getBoundingClientRect().bottom > 80);
      const index = block < 0 ? prose.children.length - 1 : block;
      const box = prose.children[index].getBoundingClientRect();
      const offset = Math.max(0, Math.min(1, (80 - box.top) / (box.height || 1)));
      const percent = Math.min(100, Math.max(1, Math.round(100 * (80 - rect.top) / Math.max(1, rect.height - innerHeight + 80))));
      record({path, block:index, offset, percent});
    }
    window.addEventListener('scroll', () => {
      clearTimeout(timer);
      timer = setTimeout(save, 180);
    }, {passive:true});
    window.addEventListener('pagehide', save);
  }

  function heatmap() {
    const years = [...new Set(catalog.map(post => post.published.slice(0,4)))].sort().reverse();
    const year = element(panel, 'select', '');
    year.setAttribute('aria-label', '发文年份');
    years.forEach(y => year.add(new Option(y + ' 年', y)));
    const summary = element(panel, 'span', '');
    const grid = element(panel, 'div', '');
    grid.className = 'heat-grid';
    const detail = element(panel, 'div', '');
    detail.className = 'heat-detail';
    detail.setAttribute('aria-live', 'polite');
    function draw() {
      grid.replaceChildren();
      const y = Number(year.value);
      const posts = catalog.filter(post => post.published.startsWith(year.value));
      const days = new Map();
      posts.forEach(post => {
        if (!days.has(post.published)) days.set(post.published, []);
        days.get(post.published).push(post);
      });
      summary.textContent = '  共 ' + posts.length + ' 篇 · ' + days.size + ' 天有更新';
      function show(date) {
        detail.replaceChildren();
        detail.scrollTop = 0;
        grid.querySelectorAll('button').forEach(cell => cell.setAttribute('aria-pressed', cell.dataset.date === date));
        element(detail, 'strong', date + ' · ' + days.get(date).length + ' 篇');
        days.get(date).forEach(post => element(detail, 'a', post.title).href = post.link);
      }
      for (let month = 0; month < 12; month++) {
        const group = element(grid, 'div', '');
        element(group, 'b', (month + 1) + '月');
        const first = new Date(Date.UTC(y, month, 1));
        for (let i = 0; i < (first.getUTCDay()+6)%7; i++) element(group, 'span', '');
        for (let day = first; day.getUTCMonth() === month; day.setUTCDate(day.getUTCDate()+1)) {
          const date = day.toISOString().slice(0,10);
          const count = days.get(date)?.length || 0;
          const cell = element(group, count ? 'button' : 'span', count || '');
          cell.dataset.level = Math.min(count, 3);
          cell.title = date + ' · ' + count + ' 篇';
          if (count) {
            cell.dataset.date = date;
            cell.setAttribute('aria-label', cell.title);
            cell.onclick = () => {
              show(date);
              detail.scrollIntoView({block: 'nearest'});
            };
          }
        }
      }
      show(posts[0].published);
    }
    year.onchange = draw;
    draw();
  }
})();
