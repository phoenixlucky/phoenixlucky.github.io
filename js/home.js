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
const entries = [...document.querySelectorAll('.article,.site,.repo')].map(link => ({
  link, title: (link.querySelector('h3,strong') || link).textContent.trim(),
  text: link.textContent.toLowerCase()
}));
function filter() {
  const q = input.value.trim().toLowerCase();
  results.replaceChildren();
  for (const entry of entries) {
    if (!entry.text.includes(q)) continue;
    const item = entry.link.cloneNode(false);
    item.removeAttribute('class');
    item.textContent = entry.title;
    results.append(item);
  }
  if (!results.childElementCount) results.textContent = '没有匹配的文章或网站';
}
let loaded = false;
async function search() {
  input.value = '';
  filter();
  dialog.showModal();
  if (loaded) return;
  try {
    const {posts} = await (await fetch('/content.json')).json();
    for (const entry of entries) {
      const post = posts.find(p => p.link === entry.link.pathname);
      if (post) entry.text += ' ' + post.text.toLowerCase();
    }
    loaded = true;
    filter();
  } catch {
    // Keep local titles and summaries searchable offline.
  }
}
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
