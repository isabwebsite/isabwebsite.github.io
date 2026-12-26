'use strict';
(() => {
  const lang = document.body.dataset.lang || 'en';
  const zh = lang === 'zh';
  const supported = ['en','zh','es','ar','hi','ko','vi','fr','bn','pt','sw'];
  const query = new URLSearchParams(location.search);
  // Keep links shared from the older one-page guide usable.
  const preferred = query.get('lang');
  const root = location.pathname === '/';
  let hash = location.hash.slice(1);
  try { hash=decodeURIComponent(hash); } catch { hash=''; }
  const oldSections = {food:'food',events:'events',journal:'home',practical:'',transport:'move',life:'weekend',about:'about',home:'home'};
  const resolvedLang = supported.includes(preferred) ? preferred : lang;
  if (root && /^(place|practical|journal|ride|note|event)\/[a-z0-9-]+$/.test(hash)) {
    location.replace('/'+resolvedLang+'/guides/'+hash+'/'); return;
  }
  if (root && Object.hasOwn(oldSections,hash)) {
    const topic=oldSections[hash];
    location.replace('/'+resolvedLang+'/'+(topic==='home'?'':topic==='about'?'about/':'notes/'+(topic?'?topic='+topic:'')));return;
  }
  if (root && preferred && supported.includes(preferred) && preferred!==lang) {location.replace('/'+preferred+'/');return;}
  const languages = document.querySelector('.language-menu');
  if (languages) {
    const updateLanguageLinks = () => {
      const current = new URL(location.href);
      for (const link of languages.querySelectorAll('a[hreflang]')) {
        const target = new URL(link.href);
        target.search = '';
        if (target.pathname.endsWith('/notes/') || target.pathname.includes('/topics/')) {
          for (const key of ['topic', 'q']) {
            if (current.searchParams.has(key)) target.searchParams.set(key, current.searchParams.get(key));
          }
        }
        const isBook = path => /^\/(?:[a-z]{2}\/)?handbook\/$/.test(path);
        const sameArticle = (current.pathname.includes('/guides/') &&
          current.pathname.split('/').slice(2).join('/') === target.pathname.split('/').slice(2).join('/')) ||
          (isBook(target.pathname) && (isBook(current.pathname) || document.querySelector('.book-header')));
        const section = /^#section-(\d+)$/.exec(current.hash);
        if (sameArticle && section && Number(section[1]) <= Number(link.dataset.sections)) {
          target.hash = current.hash;
        } else if (target.pathname.endsWith('/explore/careers/') &&
                   /^#(?:help|resource)-[a-z]+$/.test(current.hash) &&
                   document.getElementById(current.hash.slice(1))) {
          target.hash = current.hash;
        } else if (/\/explore\/(events|broadway|sports|winter|summer)\/$/.test(target.pathname) && (/^#m\d{4}-\d{2}$/.test(current.hash) || (target.pathname.endsWith('/sports/') && ['#football','#basketball'].includes(current.hash)))) {
          target.hash = current.hash;
        } else {
          target.hash = '';
        }
        link.href = target.href;
      }
    };
    languages.addEventListener('toggle', () => { if (languages.open) updateLanguageLinks(); });
    window.addEventListener('hashchange', updateLanguageLinks);
    document.addEventListener('click', event => {
      if (languages.open && !languages.contains(event.target)) languages.open = false;
    });
    languages.addEventListener('keydown', event => {
      if (event.key === 'Escape') {
        languages.open = false;
        languages.querySelector('summary').focus();
      }
    });
  }

  // Do not match short identifiers such as OPT inside "options".
  const normalize = text => text.normalize('NFKC').toLowerCase()
    .replace(/\b([fj])[-‐‑ ]?1\b/g, (_, letter) => letter + '1')
    .replace(/\bi[-‐‑ ]?20\b/g, 'i20');
  const abbreviations = new Set(['opt','cpt','ssn','itin','ta','ra','ucs','sds','sls','cv','f1','j1','i20','paid','rcl','sgo']);
  const terms = text => normalize(text).trim().split(/\s+/).filter(Boolean).map(word =>
    abbreviations.has(word) ? new RegExp('(?:^|[^a-z0-9])' + word + '(?![a-z0-9])') : word);
  const indexItems = selector => [...document.querySelectorAll(selector)].map(item =>
    ({item, text: normalize(item.dataset.search)}));
  const filterItems = (entries, words, topic = 'all') => {
    let count = 0;
    for (const {item, text} of entries) {
      const match = (topic === 'all' || item.dataset.category === topic) &&
        words.every(word => typeof word === 'string' ? text.includes(word) : word.test(text));
      item.hidden = !match;
      if (match) count++;
    }
    return count;
  };
  const resourceInput = document.getElementById('resource-query');
  if (resourceInput) {
    // Retain only completed item IDs for this tab, shared by all translations.
    const checks = [...document.querySelectorAll('[data-graduation]')];
    const progress = document.getElementById('graduation-progress');
    const storageKey = 'isab.graduation.v1';
    const updateProgress = () => {
      const done = checks.filter(box => box.checked).map(box => box.dataset.graduation);
      progress.querySelector('bdi').textContent =
        done.length.toLocaleString(lang) + ' / ' + checks.length.toLocaleString(lang);
      progress.hidden = false;
      try {
        if (done.length) sessionStorage.setItem(storageKey, done.join(','));
        else sessionStorage.removeItem(storageKey);
      } catch { /* The checklist still works when browser storage is unavailable. */ }
    };
    const restore = () => {
      try {
        const done = new Set((sessionStorage.getItem(storageKey) || '').split(','));
        for (const box of checks) box.checked = done.has(box.dataset.graduation);
      } catch { /* Keep the current controls usable. */ }
      updateProgress();
    };
    if (checks.length && progress) {
      for (const box of checks) box.addEventListener('change', updateProgress);
      restore();
      window.addEventListener('pageshow', event => { if (event.persisted) restore(); });
    }
    const cards = indexItems('#resource-list [data-resource]');
    const groups = [...document.querySelectorAll('.resource-group')];
    const status = document.getElementById('resource-count');
    const clear = document.getElementById('resource-clear');
    const apply = () => {
      const words = terms(resourceInput.value);
      const count = filterItems(cards, words);
      for (const group of groups) {
        group.hidden = !group.querySelector('[data-resource]:not([hidden])');
      }
      document.querySelector('.resource-nav').hidden = words.length > 0;
      document.getElementById('resource-empty').hidden = count > 0;
      status.textContent = words.length ? status.dataset.label + ' · ' + count.toLocaleString(lang) : '';
    };
    resourceInput.closest('.resource-search').hidden = false;
    resourceInput.addEventListener('input', apply);
    clear.addEventListener('click', () => {
      resourceInput.value = '';
      apply();
      resourceInput.focus();
    });
    window.addEventListener('hashchange', () => {
      const target = document.getElementById(location.hash.slice(1));
      if (target && target.closest('#resource-list') && (target.hidden || target.closest('[hidden]'))) {
        resourceInput.value = '';
        apply();
        target.scrollIntoView();
      }
    });
    apply();
  }
  const input = document.getElementById('search');
  if (input) {
    const items = indexItems('.catalog-item');
    const hits = document.getElementById('resource-hits');
    const resources = indexItems('#resource-hits [data-resource]');
    const status = document.getElementById('results-count');
    let topic = query.get('topic') || 'all';
    const buttons = [...document.querySelectorAll('[data-topic]')];
    if (!buttons.some(b => b.dataset.topic === topic)) topic = 'all';
    input.value = query.get('q') || '';
    const apply = () => {
      const words = terms(input.value);
      const count = filterItems(items, words, topic);
      const matches = words.length ? filterItems(resources, words, topic) : 0;
      if (hits) hits.hidden = matches === 0;
      for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.topic === topic));
      const unit = lang === 'en' && count === 1 ? 'note' : document.body.dataset.notes;
      const notes = count.toLocaleString(lang) + ' ' + (zh ? '篇笔记' : unit);
      const extra = matches ? status.dataset.resources + ' · ' + matches.toLocaleString(lang) : '';
      status.textContent = [count || !matches ? notes : '', extra].filter(Boolean).join('  /  ');
      document.getElementById('empty-state').hidden = count + matches > 0;
      const url = new URL(location.href);
      url.searchParams.delete('topic');
      url.searchParams.delete('q');
      if (topic !== 'all') url.searchParams.set('topic',topic);
      if (input.value.trim()) url.searchParams.set('q',input.value.trim());
      history.replaceState(null,'',url);
    };
    for (const button of buttons) button.addEventListener('click', () => {topic = button.dataset.topic; apply();});
    input.addEventListener('input',apply);
    document.getElementById('search-form').addEventListener('submit',e=>{e.preventDefault();apply();});
    apply();
  }
  const dateParts=Object.fromEntries(new Intl.DateTimeFormat('en-CA',{timeZone:'America/Chicago',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()).map(p=>[p.type,p.value]));
  const today=`${dateParts.year}-${dateParts.month}-${dateParts.day}`;
  for(const link of document.querySelectorAll('[data-show-until]')){
    if(link.dataset.showUntil<today)link.remove();
  }
  for(const element of document.querySelectorAll('[data-event-end]')){
    const past=element.dataset.eventState==='past'||Boolean(element.dataset.eventEnd&&element.dataset.eventEnd<today);
    if(element.hasAttribute('data-event-notice'))element.hidden=!past;
    else if(past)element.textContent=zh?'往期回顾':document.body.dataset.past;
  }
  document.querySelector('[data-print]')?.addEventListener('click',()=>window.print());
  document.querySelector('[data-copy-url]')?.addEventListener('click',async()=>{
    const status=document.getElementById('copy-status');
    try{await navigator.clipboard.writeText(location.href);status.textContent=zh?'链接已复制。':document.body.dataset.copied;}
    catch{status.textContent=zh?'暂时无法复制，可复制浏览器中的网址。':document.body.dataset.copyError;}
  });
})();
