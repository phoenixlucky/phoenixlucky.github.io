const menu = document.querySelector('.menu');
const nav = document.querySelector('nav');
document.addEventListener('click', event => {
  const open = menu.contains(event.target) && !nav.classList.contains('open');
  nav.classList.toggle('open', open);
  menu.setAttribute('aria-expanded', String(open));
});

const dialog = document.querySelector('dialog');
const input = dialog.querySelector('input');
const results = document.querySelector('#results');
const searchStatus = dialog.querySelector('#search-status');
const entries = [...document.querySelectorAll('.article,.site,.repo')].map(link => {
  const title = (link.querySelector('h3,strong') || link).textContent.trim();
  const meta = link.querySelector('small')?.cloneNode(true);
  meta?.querySelector('.read-more')?.remove();
  const detail = meta?.textContent.trim().replace(/\s+/g, ' · ') || '';
  const summary = link.querySelector('p')?.textContent || '';
  return {
    link, title, detail: link.matches('.article') ? detail : '网站',
    text: [title, summary, meta?.textContent].join(' ').toLowerCase()
  };
});
let indexState = 'idle';
function filter() {
  const q = input.value.trim().toLowerCase();
  const matches = entries.filter(entry => entry.text.includes(q));
  if (q) {
    const rank = entry => entry.title.toLowerCase().includes(q) ? 0 : 1;
    matches.sort((a, b) => rank(a) - rank(b));
  }
  results.replaceChildren();
  results.scrollTop = 0;
  for (const entry of matches) {
    const item = entry.link.cloneNode(false);
    item.removeAttribute('class');
    const title = document.createElement('strong');
    const start = q ? entry.title.toLowerCase().indexOf(q) : -1;
    if (start < 0) {
      title.textContent = entry.title;
    } else {
      const mark = document.createElement('mark');
      mark.textContent = entry.title.slice(start, start + q.length);
      title.append(entry.title.slice(0, start), mark, entry.title.slice(start + q.length));
    }
    const meta = document.createElement('small');
    meta.textContent = entry.detail;
    item.append(title, meta, entry.link.querySelector(':scope > svg:last-child, .read-more svg').cloneNode(true));
    results.append(item);
  }
  const count = q ? '找到 ' + matches.length + ' 条结果' : '文章与网站';
  searchStatus.textContent = count;
  if (indexState === 'loading') searchStatus.append(' · 正在加载全文');
  if (indexState === 'error') {
    const retry = document.createElement('button');
    retry.textContent = '重试';
    retry.onclick = loadIndex;
    searchStatus.append(' · 全文加载失败', retry);
  }
  if (!matches.length) results.textContent = '没有匹配的文章或网站，试试其他关键词';
}
async function loadIndex() {
  indexState = 'loading';
  filter();
  try {
    const response = await fetch('/content.json');
    if (!response.ok) throw new Error('Search index unavailable');
    const {posts} = await response.json();
    for (const entry of entries) {
      const post = posts.find(p => p.link === entry.link.pathname);
      if (post) entry.text += ' ' + post.text.toLowerCase();
    }
    indexState = 'loaded';
  } catch {
    indexState = 'error';
  }
  filter();
}
function search() {
  input.value = '';
  if (indexState === 'idle') loadIndex();
  else filter();
  dialog.showModal();
}
dialog.querySelector('form').addEventListener('submit', event => {
  if (event.submitter) return;
  event.preventDefault();
  results.querySelector('a')?.click();
});
dialog.querySelector('form button').type = 'button';
dialog.querySelector('form button').onclick = () => dialog.close();
input.addEventListener('input',filter);
document.querySelector('.search').addEventListener('click',search);
dialog.addEventListener('click',event => {
  if (event.target === dialog || event.target.closest('a')) dialog.close();
});
document.addEventListener('keydown',event => {
  if (event.key === '/' && !dialog.open) {
    event.preventDefault();
    search();
  }
  if (event.key === 'Escape') {
    if (dialog.open) { event.preventDefault(); dialog.close(); }
    nav.classList.remove('open');
    menu.setAttribute('aria-expanded','false');
  }
});
