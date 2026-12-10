/* ROcat dropdowns: every <select class="select"> gets a styled, animated menu.
   The real <select> stays in the page (hidden), so .value and change events work as before. */
'use strict';

(function () {
  let open = null;   // { sel, btn, menu, idx }

  function label(sel) {
    const o = sel.options[sel.selectedIndex];
    return o ? o.textContent : '';
  }
  function sync(sel) {
    const b = sel._ddBtn;
    if (b) {
      b.querySelector('.dd-val').textContent = label(sel); b.disabled = sel.disabled;
      const th = b.querySelector('.dd-thumb');
      if (th && window.lookThumbStyle) th.setAttribute('style', window.lookThumbStyle(sel.value));
    }
  }
  // look dropdowns open a card grid (like the Looks tab) instead of a plain list
  function pick(sel, i) {
    const changed = sel.selectedIndex !== i;
    sel.selectedIndex = i;
    sync(sel);
    if (changed) { sel.dispatchEvent(new Event('input', { bubbles: true })); sel.dispatchEvent(new Event('change', { bubbles: true })); }
  }

  function enhance(sel) {
    if (sel._ddBtn || !sel.classList.contains('select')) return;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = sel.className + ' dd-btn';
    btn.setAttribute('style', sel.getAttribute('style') || '');
    if (sel.title) btn.title = sel.title;
    const isLook = sel.classList.contains('look-select');
    btn.innerHTML = (isLook ? '<span class="dd-thumb"></span>' : '') + '<span class="dd-val"></span><svg class="dd-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';
    sel.classList.add('dd-native');
    sel.tabIndex = -1;
    sel.setAttribute('aria-hidden', 'true');
    sel.after(btn);
    sel._ddBtn = btn;
    // keep the label right when code sets .value directly
    const proto = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value');
    Object.defineProperty(sel, 'value', { configurable: true, get() { return proto.get.call(this); }, set(v) { proto.set.call(this, v); sync(this); } });
    sel.addEventListener('change', () => sync(sel));
    new MutationObserver(() => sync(sel)).observe(sel, { childList: true, subtree: true, attributes: true });
    btn.addEventListener('click', e => {
      e.stopPropagation();
      if (isLook && window.openLookPick) { close(true); return window.openLookPick(sel, i => pick(sel, i)); }
      open && open.sel === sel ? close() : show(sel);
    });
    btn.addEventListener('keydown', e => {
      if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key) && !open) { e.preventDefault(); btn.click(); }
    });
    sync(sel);
  }

  function show(sel) {
    close(true);
    const btn = sel._ddBtn;
    const menu = document.createElement('div');
    menu.className = 'dd-menu';
    menu.setAttribute('role', 'listbox');
    const opts = [...sel.options];
    menu.innerHTML = opts.map((o, i) => `<div class="dd-opt ${i === sel.selectedIndex ? 'on' : ''} ${o.disabled ? 'off' : ''}" role="option" data-i="${i}">
        <span>${o.textContent.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))}</span>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg></div>`).join('');
    document.body.append(menu);
    place(btn, menu);
    btn.classList.add('open');
    open = { sel, btn, menu, idx: Math.max(0, sel.selectedIndex) };
    hover(open.idx, false);
    requestAnimationFrame(() => menu.classList.add('show'));
    menu.addEventListener('mousedown', e => e.preventDefault());
    menu.addEventListener('click', e => {
      e.stopPropagation();
      const o = e.target.closest('.dd-opt');
      if (o && !o.classList.contains('off')) choose(+o.dataset.i);
    });
    menu.addEventListener('mousemove', e => { const o = e.target.closest('.dd-opt'); if (o) hover(+o.dataset.i, false); });
  }

  function place(btn, menu) {
    // sizes below are in screen pixels; the menu itself is scaled by the app's zoom (z)
    const z = window.UIZ || 1;
    const r = btn.getBoundingClientRect();
    menu.style.minWidth = r.width / z + 'px';
    const h = Math.min(menu.scrollHeight * z, 300 * z);
    const below = innerHeight - r.bottom - 10, above = r.top - 10;
    const up = below < h && above > below;
    menu.style.maxHeight = Math.min(300, ((up ? above : below) - 6) / z) + 'px';
    const mw = Math.max(r.width, menu.getBoundingClientRect().width);
    menu.style.left = Math.min(r.left, innerWidth - mw - 8) / z + 'px';
    if (up) { menu.style.bottom = (innerHeight - r.top + 6) / z + 'px'; menu.classList.add('up'); }
    else menu.style.top = (r.bottom + 6) / z + 'px';
  }

  function hover(i, scroll = true) {
    if (!open) return;
    const items = open.menu.querySelectorAll('.dd-opt');
    if (!items.length) return;
    open.idx = Math.max(0, Math.min(items.length - 1, i));
    items.forEach((x, k) => x.classList.toggle('hl', k === open.idx));
    if (scroll) items[open.idx].scrollIntoView({ block: 'nearest' });
    else if (open.sel.selectedIndex >= 0 && i === open.sel.selectedIndex) items[open.idx].scrollIntoView({ block: 'center' });
  }

  function choose(i) {
    if (!open) return;
    const sel = open.sel;
    const changed = sel.selectedIndex !== i;
    sel.selectedIndex = i;
    sync(sel);
    close();
    sel._ddBtn.focus();
    if (changed) { sel.dispatchEvent(new Event('input', { bubbles: true })); sel.dispatchEvent(new Event('change', { bubbles: true })); }
  }

  function close(instant) {
    if (!open) return;
    const { menu, btn } = open;
    btn.classList.remove('open');
    open = null;
    if (instant) return menu.remove();
    menu.classList.remove('show');
    menu.classList.add('hide');
    setTimeout(() => menu.remove(), 180);
  }

  document.addEventListener('click', () => close());
  window.addEventListener('resize', () => close(true));
  document.addEventListener('scroll', e => { if (open && !open.menu.contains(e.target)) close(); }, true);
  document.addEventListener('keydown', e => {
    if (!open) return;
    const k = e.key;
    if (k === 'Escape') { e.preventDefault(); e.stopPropagation(); const b = open.btn; close(); b.focus(); }
    else if (k === 'ArrowDown') { e.preventDefault(); hover(open.idx + 1); }
    else if (k === 'ArrowUp') { e.preventDefault(); hover(open.idx - 1); }
    else if (k === 'Home') { e.preventDefault(); hover(0); }
    else if (k === 'End') { e.preventDefault(); hover(1e9); }
    else if (k === 'Enter' || k === ' ') { e.preventDefault(); choose(open.idx); }
    else if (k === 'Tab') close();
    else if (k.length === 1) {
      const items = [...open.menu.querySelectorAll('.dd-opt')];
      const n = items.findIndex((x, j) => j > open.idx && x.textContent.trim().toLowerCase().startsWith(k.toLowerCase()));
      const m = n >= 0 ? n : items.findIndex(x => x.textContent.trim().toLowerCase().startsWith(k.toLowerCase()));
      if (m >= 0) hover(m);
    }
  }, true);

  // enhance every dropdown now and whenever a page re-renders
  const scan = root => (root.querySelectorAll ? root.querySelectorAll('select.select') : []).forEach(enhance);
  new MutationObserver(muts => {
    for (const m of muts) m.addedNodes.forEach(n => { if (n.nodeType === 1) { if (n.matches?.('select.select')) enhance(n); else scan(n); } });
    if (open && !document.body.contains(open.btn)) close(true);
  }).observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener('DOMContentLoaded', () => scan(document));
  window.ddClose = close;
})();
