'use strict';
const language = document.documentElement.lang === 'es' ? 'es' : 'en';
const nav = document.querySelector('#nav'), menu = document.querySelector('#menu');
if (nav && menu) {
  menu.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    menu.setAttribute('aria-expanded', String(open));
  });
  nav.querySelectorAll('a').forEach(a => a.addEventListener('click', () => {
    nav.classList.remove('open'); menu.setAttribute('aria-expanded', 'false');
  }));
}
function filters(attr, fn) {
  document.querySelectorAll('['+attr+']').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('['+attr+']').forEach(n => {
      n.classList.toggle('active', n === b);
      n.setAttribute('aria-pressed', String(n === b));
    });
    fn(b.getAttribute(attr));
  }));
}
const boards = [...document.querySelectorAll('.board')];
if (boards.length && document.querySelector('#board-count')) {
  let filter='all', expanded=false;
  const more=document.querySelector('#more-boards');
  function updateBoards() {
    const matches = boards.filter(b => filter === 'all' || b.dataset.size === filter);
    boards.forEach((b) => b.hidden = !matches.includes(b) || (!expanded && filter === 'all' && Number(b.dataset.index)>=8));
    document.querySelector('#board-count').textContent = matches.length + (language==='en'?' boards':' tablas');
    if(more) more.hidden = filter !== 'all' || expanded || matches.length <= 8;
  }
  filters('data-board-filter', value => {filter=value; expanded=false; updateBoards();});
  if(more) more.addEventListener('click', () => {
    expanded=true; updateBoards();
    const firstNew=boards[8]?.querySelector('a');
    firstNew?.focus({preventScroll:true}); firstNew?.scrollIntoView({block:'nearest'});
  });
  updateBoards();
}
filters('data-place-filter', value => {
  document.querySelectorAll('.place').forEach(p => p.hidden=value!=='all' && p.dataset.category!==value);
});
