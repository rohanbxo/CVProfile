document.addEventListener('DOMContentLoaded', () => {
    const root = document.documentElement;
    const $ = (id) => document.getElementById(id);
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    // Phones get a home screen and full-screen windows. Same query as in style.css, part 10.
    const PHONE = window.matchMedia('(max-width: 768px), (max-height: 480px) and (pointer: coarse)');
    const BAR = 36, DOCK = 96, MIN_W = 300, MIN_H = 200;

    // --- Windows --------------------------------------------------------
    // Every .app section of the page is a window. `order` lists the open ones
    // that are not minimised, back to front.
    const apps = new Map();
    let order = [];
    const clamp = (n, lo, hi) => Math.max(lo, Math.min(n, Math.max(lo, hi)));
    const picture = (icon) => `<img src="assets/icons/${icon}.webp" width="120" height="120" alt="" draggable="false">`;
    const glyph = (d) => `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="${d}"/></svg>`;

    document.querySelectorAll('.app').forEach((el) => {
        const { title, icon, status } = el.dataset;
        el.tabIndex = -1;
        el.insertAdjacentHTML('afterbegin', `<div class="titlebar">${picture(icon)}
            <button type="button" class="grip" aria-label="${title}: arrow keys move this window, Shift and arrow keys resize it">${title}</button>
            <button type="button" class="ctl min-btn" aria-label="Minimise ${title}">${glyph('M2 9h8')}</button>
            <button type="button" class="ctl max-btn" aria-label="Maximise ${title}">${glyph('M2 2h8v8H2z')}</button>
            <button type="button" class="ctl close" aria-label="Close ${title}">${glyph('M2 2l8 8M10 2l-8 8')}</button></div>`);
        if (status) el.insertAdjacentHTML('beforeend', `<div class="status">${status}</div>`);
        ['n', 's', 'w', 'e', 'nw', 'ne', 'sw', 'se'].forEach((side) => {
            el.insertAdjacentHTML('beforeend', `<div class="edge ${side}" data-side="${side}"></div>`);
        });
        el.querySelector('.app-body').tabIndex = 0;

        const win = { id: el.id, el, title, icon, state: 'closed', max: false, box: null, opener: null };
        apps.set(el.id, win);

        el.addEventListener('pointerdown', () => focusWindow(win));
        el.addEventListener('focusin', () => focusWindow(win));
        el.querySelector('.min-btn').addEventListener('click', () => minimise(win));
        el.querySelector('.max-btn').addEventListener('click', () => maximise(win));
        el.querySelector('.close').addEventListener('click', () => close(win));

        const bar = el.querySelector('.titlebar');
        bar.addEventListener('dblclick', (e) => { if (!e.target.closest('.ctl')) maximise(win); });
        bar.addEventListener('pointerdown', (e) => { if (!e.target.closest('.ctl')) dragWindow(e, win, ''); });
        el.querySelectorAll('.edge').forEach((edge) => {
            edge.addEventListener('pointerdown', (e) => dragWindow(e, win, edge.dataset.side));
        });
        el.querySelector('.grip').addEventListener('keydown', (e) => {
            const step = { ArrowLeft: [-20, 0], ArrowRight: [20, 0], ArrowUp: [0, -20], ArrowDown: [0, 20] }[e.key];
            if (!step || PHONE.matches || win.max) return;
            e.preventDefault();
            const b = win.box;
            place(win, e.shiftKey ? { ...b, w: b.w + step[0], h: b.h + step[1] } : { ...b, x: b.x + step[0], y: b.y + step[1] });
        });
    });

    // On the desktop each skill is a little keycap; the commas stay for the plain page.
    document.querySelectorAll('.skills dd').forEach((dd) => {
        const names = dd.textContent.split(/, (?![^(]*\))/);
        dd.replaceChildren(...names.flatMap((name, i) => {
            const key = document.createElement('span'), comma = document.createElement('span');
            key.className = 'key';
            key.textContent = name;
            comma.className = 'comma';
            comma.textContent = ', ';
            return i < names.length - 1 ? [key, comma] : [key];
        }));
    });

    // Tells Pip (pip.js) that windows opened, closed or moved.
    const changed = () => document.dispatchEvent(new Event('desk:change'));

    // Keep a window's size sensible and its title bar within reach.
    function place(win, box) {
        const W = window.innerWidth, H = window.innerHeight;
        const w = clamp(box.w, MIN_W, W), h = clamp(box.h, MIN_H, H - BAR);
        win.box = { w, h, x: clamp(box.x, 90 - w, W - 90), y: clamp(box.y, BAR, H - DOCK) };
        const b = win.max ? { x: 0, y: BAR, w: W, h: H - BAR - DOCK } : win.box;
        for (const k in b) win.el.style.setProperty(`--${k}`, `${Math.round(b[k])}px`);
        changed();
    }

    let opened = 0;
    function firstBox(win) {
        const W = window.innerWidth, room = window.innerHeight - BAR - DOCK;
        const w = Math.min(+win.el.dataset.w, W - 40), h = Math.min(+win.el.dataset.h, room - 16);
        const step = (opened++ % 5) * 30;
        return {
            w, h,
            x: clamp((W - w) / 2 - 40 + step, 20, W - w - 20),
            y: BAR + clamp((room - h) * 0.46 - 20 + step, 8, room - h - 8),
        };
    }

    // Redraw everything that depends on which windows are open.
    function sync() {
        const front = order[order.length - 1];
        const plain = root.classList.contains('plain');
        const covered = PHONE.matches && !!front && !plain;
        apps.forEach((win) => {
            const open = win.state === 'open';
            win.el.classList.toggle('open', open);
            win.el.classList.toggle('front', win === front);
            win.el.classList.toggle('max', win.max);
            win.el.style.zIndex = open && !PHONE.matches ? 10 + order.indexOf(win) : '';
            win.el.inert = !plain && (!open || (covered && win !== front));
            if (plain) { win.el.removeAttribute('role'); win.el.removeAttribute('aria-label'); }
            else { win.el.setAttribute('role', 'dialog'); win.el.setAttribute('aria-label', win.title); }
        });
        document.querySelectorAll('.chrome').forEach((el) => { el.inert = covered; });
        $('front').textContent = front ? front.title : '';
        drawDock();
        changed();
    }

    function focusWindow(win) {
        if (win.state !== 'open' || order[order.length - 1] === win) return;
        order = order.filter((w) => w !== win).concat(win);
        sync();
    }

    function open(id, opener) {
        if (id === 'quick') return showPlain(true);
        const win = apps.get(id);
        if (!win) return;
        if (root.classList.contains('plain')) showPlain(false);
        win.el.getAnimations().forEach((a) => a.cancel());
        win.el.classList.remove('leaving');
        if (win.state !== 'open') {
            const wasMinimised = win.state === 'minimised';
            win.state = 'open';
            place(win, win.box || firstBox(win));
            order.push(win);
            if (opener) win.opener = opener;
            sync();
            if (wasMinimised) swoop(win, true);
            else {
                win.el.classList.add('opening');
                win.el.addEventListener('animationend', () => win.el.classList.remove('opening'), { once: true });
            }
        }
        focusWindow(win);
        win.el.focus({ preventScroll: true });
    }

    function leave(win, state) {
        win.state = state;
        order = order.filter((w) => w !== win);
        win.el.classList.remove('opening');
        // Give the keyboard somewhere sensible to go next.
        const back = win.opener && win.opener.isConnected && win.opener.offsetParent ? win.opener : null;
        sync();
        const next = order[order.length - 1];
        const target = back && !back.closest('[inert]') ? back : next ? next.el : $('orb');
        target.focus({ preventScroll: true });
    }

    function close(win) {
        if (win.state !== 'open') return;
        win.max = false;
        leave(win, 'closed');
        play(win, [{ opacity: 1 }, { opacity: 0, transform: 'scale(0.95)' }], 150);
    }

    function minimise(win) {
        if (win.state !== 'open') return;
        leave(win, 'minimised');
        swoop(win, false);
    }

    function maximise(win) {
        if (PHONE.matches) return;
        win.max = !win.max;
        const btn = win.el.querySelector('.max-btn');
        btn.setAttribute('aria-label', `${win.max ? 'Restore' : 'Maximise'} ${win.title}`);
        place(win, win.box);
        sync();
    }

    // Play a leaving animation, then hide the window.
    function play(win, frames, duration) {
        if (reducedMotion.matches) return;
        win.el.classList.add('leaving');
        const a = win.el.animate(frames, { duration, easing: 'ease-in' });
        a.onfinish = () => win.el.classList.remove('leaving');
    }

    // The window narrows and pours into (or out of) its dock icon.
    function swoop(win, out) {
        if (reducedMotion.matches || PHONE.matches) return;
        const target = document.querySelector(`#dock [data-open="${win.id}"]`);
        if (!target) return;
        win.el.classList.add('leaving');
        const a = win.el.getBoundingClientRect(), b = target.getBoundingClientRect();
        win.el.classList.remove('leaving');
        const dx = b.left + b.width / 2 - (a.left + a.width / 2), dy = b.top + b.height / 2 - (a.top + a.height / 2);
        const frames = [
            { transform: 'none', opacity: 1, clipPath: 'polygon(0 0, 100% 0, 100% 100%, 0 100%)' },
            { transform: `translate(${dx * 0.35}px, ${dy * 0.3}px) scale(0.8, 0.85)`, opacity: 0.95, clipPath: 'polygon(0 0, 100% 0, 68% 100%, 32% 100%)', offset: 0.45 },
            { transform: `translate(${dx}px, ${dy}px) scale(0.07)`, opacity: 0.2, clipPath: 'polygon(10% 0, 90% 0, 60% 100%, 40% 100%)' },
        ];
        if (out) win.el.animate(frames.reverse().map(({ offset, ...f }, i) => (i === 1 ? { ...f, offset: 0.55 } : f)), { duration: 320, easing: 'ease-out' });
        else play(win, frames, 360);
    }

    // Drag the title bar to move, or an edge to resize.
    function dragWindow(e, win, side) {
        if (e.button || PHONE.matches || win.max) return;
        const from = { ...win.box }, sx = e.clientX, sy = e.clientY;
        const handle = e.currentTarget;
        handle.setPointerCapture(e.pointerId);
        const move = (ev) => {
            const dx = ev.clientX - sx, dy = ev.clientY - sy, b = { ...from };
            if (!side) { b.x += dx; b.y += dy; }
            if (side.includes('e')) b.w = Math.max(MIN_W, from.w + dx);
            if (side.includes('s')) b.h = Math.max(MIN_H, from.h + dy);
            if (side.includes('w')) { b.w = Math.max(MIN_W, from.w - dx); b.x = from.x + from.w - b.w; }
            if (side.includes('n')) {
                b.h = clamp(from.h - dy, MIN_H, from.y + from.h - BAR);
                b.y = from.y + from.h - b.h;
            }
            place(win, b);
        };
        const stop = () => {
            handle.removeEventListener('pointermove', move);
            handle.removeEventListener('pointerup', stop);
            handle.removeEventListener('pointercancel', stop);
        };
        handle.addEventListener('pointermove', move);
        handle.addEventListener('pointerup', stop);
        handle.addEventListener('pointercancel', stop);
    }

    // --- Dock -----------------------------------------------------------
    const dock = $('dock');
    const addMirror = (btn) => {
        const copy = btn.querySelector('img').cloneNode(true);
        copy.classList.add('mirror');
        btn.querySelector('img').after(copy);
    };
    dock.querySelectorAll('button').forEach(addMirror);

    // Windows without a place of their own in the dock get one while they are open.
    function drawDock() {
        apps.forEach((win) => {
            let btn = dock.querySelector(`[data-open="${win.id}"]`);
            if (!btn && win.state !== 'closed') {
                const li = document.createElement('li');
                li.className = 'guest';
                li.innerHTML = `<button type="button" data-open="${win.id}" aria-label="${win.title}">${picture(win.icon)}<span class="tip" aria-hidden="true">${win.title}</span></button>`;
                dock.append(li);
                btn = li.firstChild;
                addMirror(btn);
            }
            if (!btn) return;
            if (win.state === 'closed' && btn.parentNode.className === 'guest') btn.parentNode.remove();
            btn.classList.toggle('running', win.state !== 'closed');
        });
    }

    // Icons grow as the pointer passes.
    dock.addEventListener('pointermove', (e) => {
        if (e.pointerType !== 'mouse' || PHONE.matches || reducedMotion.matches) return;
        dock.classList.remove('settle');
        dock.querySelectorAll('button').forEach((btn) => {
            const r = btn.getBoundingClientRect();
            const near = Math.max(0, 1 - Math.abs(e.clientX - (r.left + r.width / 2)) / 130);
            btn.style.setProperty('--grow', (1 + 0.5 * near * near * (3 - 2 * near)).toFixed(3));
        });
    });
    dock.addEventListener('pointerleave', () => {
        dock.classList.add('settle');
        dock.querySelectorAll('button').forEach((btn) => btn.style.removeProperty('--grow'));
    });

    // --- Desktop icons --------------------------------------------------
    const icons = [...document.querySelectorAll('.icon')];
    const moved = new Map();
    let justDragged = false;

    function placeIcon(icon, x, y) {
        icon.style.setProperty('--x', `${clamp(x, 0, window.innerWidth - 96)}px`);
        icon.style.setProperty('--y', `${clamp(y, 0, window.innerHeight - BAR - 100)}px`);
    }

    // Columns from the top left, clear of the menu button; the bin sits bottom right.
    function layIcons() {
        // On wide screens the first columns stand beside the dock, so they may reach lower.
        const space = window.innerHeight - BAR - 28 - (window.innerWidth < 1000 ? DOCK : 14);
        const rows = Math.max(1, Math.min(icons.length - 1, Math.floor(space / 88)));
        const gap = Math.min(98, space / rows);
        icons.forEach((icon, i) => {
            const at = moved.get(icon);
            if (at) placeIcon(icon, at.x, at.y);
            else if (icon.dataset.open === 'bin') placeIcon(icon, window.innerWidth - 112, window.innerHeight - BAR - 108);
            else placeIcon(icon, 12 + Math.floor(i / rows) * 102, 28 + (i % rows) * gap);
        });
    }

    icons.forEach((icon) => {
        const moveTo = (x, y) => { moved.set(icon, { x, y }); placeIcon(icon, x, y); };
        icon.addEventListener('pointerdown', (e) => {
            if (e.button || PHONE.matches) return;
            const ox = icon.offsetLeft, oy = icon.offsetTop, sx = e.clientX, sy = e.clientY;
            let dragging = false;
            icon.setPointerCapture(e.pointerId);
            const move = (ev) => {
                const dx = ev.clientX - sx, dy = ev.clientY - sy;
                if (!dragging && Math.hypot(dx, dy) < 6) return;
                dragging = true;
                icon.classList.add('dragging');
                moveTo(ox + dx, oy + dy);
            };
            const stop = () => {
                icon.classList.remove('dragging');
                icon.removeEventListener('pointermove', move);
                icon.removeEventListener('pointerup', stop);
                icon.removeEventListener('pointercancel', stop);
                justDragged = dragging;
                setTimeout(() => { justDragged = false; });
            };
            icon.addEventListener('pointermove', move);
            icon.addEventListener('pointerup', stop);
            icon.addEventListener('pointercancel', stop);
        });
        icon.addEventListener('keydown', (e) => {
            const step = { ArrowLeft: [-20, 0], ArrowRight: [20, 0], ArrowUp: [0, -20], ArrowDown: [0, 20] }[e.key];
            if (!step || !e.shiftKey || PHONE.matches) return;
            e.preventDefault();
            moveTo(icon.offsetLeft + step[0], icon.offsetTop + step[1]);
        });
    });

    // --- Main menu ------------------------------------------------------
    const orb = $('orb'), menu = $('menu');
    function toggleMenu(show, keepFocus) {
        if (show === !menu.hidden) return;
        menu.hidden = !show;
        orb.setAttribute('aria-expanded', String(show));
        if (show) menu.querySelector('button').focus({ preventScroll: true });
        else if (!keepFocus) orb.focus({ preventScroll: true });
    }
    orb.addEventListener('click', () => toggleMenu(menu.hidden));
    document.addEventListener('pointerdown', (e) => {
        if (!menu.contains(e.target) && !orb.contains(e.target)) toggleMenu(false, true);
    });
    menu.addEventListener('focusout', (e) => {
        if (e.relatedTarget && !menu.contains(e.relatedTarget) && e.relatedTarget !== orb) toggleMenu(false, true);
    });
    menu.addEventListener('keydown', (e) => {
        const items = [...menu.querySelectorAll('button, a')];
        const i = items.indexOf(document.activeElement);
        const to = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: items.length - 1 }[e.key];
        if (to === undefined) return;
        e.preventDefault();
        items[(to + items.length) % items.length].focus();
    });
    menu.addEventListener('click', (e) => { if (e.target.closest('a')) toggleMenu(false, true); });
    $('show-desktop').addEventListener('click', () => {
        toggleMenu(false);
        [...order].reverse().forEach(minimise);
        orb.focus({ preventScroll: true });
    });

    // --- Quick CV: the same sections as one plain page --------------------
    function showPlain(on) {
        root.classList.toggle('plain', on);
        sync();
        window.scrollTo(0, 0);
        if (on) $('leave-plain').focus({ preventScroll: true });
        else {
            layAll();
            const front = order[order.length - 1];
            (front ? front.el : orb).focus({ preventScroll: true });
        }
    }
    $('leave-plain').addEventListener('click', () => showPlain(false));

    // --- Anything marked data-open opens a window -------------------------
    document.addEventListener('click', (e) => {
        const link = e.target.closest('[data-open]');
        if (!link) return;
        e.preventDefault();
        if (justDragged) return;
        const id = link.dataset.open, win = apps.get(id);
        const inMenu = menu.contains(link);
        if (inMenu) toggleMenu(false, true);
        // A dock icon also puts its front window away, like a taskbar button.
        if (dock.contains(link) && win && win.state === 'open' && order[order.length - 1] === win) minimise(win);
        else open(id, inMenu ? orb : link);
    });

    // --- Start-up screen ------------------------------------------------
    // The room covers this page until it has loaded, so in
    // there the second starts at that point.
    const boot = $('boot');
    let booting = !reducedMotion.matches && !window.location.hash;
    function endBoot() {
        if (!booting) return false;
        booting = false;
        boot.classList.add('done');
        setTimeout(() => boot.remove(), 300);
        return true;
    }
    if (booting) {
        document.addEventListener('pointerdown', endBoot, { once: true });
        document.addEventListener('keydown', (e) => { if (e.key !== 'Escape') endBoot(); }, { once: true });
        if (window.parent === window) setTimeout(endBoot, 900);
        else window.addEventListener('load', () => setTimeout(endBoot, 900));
    } else boot.remove();

    // --- Secret: the bin plays the old site's opening crawl once more -------
    let crawl = null;
    function endCrawl() {
        crawl.remove();
        crawl = null;
        $('crawl-button').focus({ preventScroll: true });
    }
    $('crawl-button').addEventListener('click', () => {
        crawl = document.createElement('div');
        crawl.className = 'crawl';
        crawl.innerHTML = '<div class="crawl-text"></div><button type="button" class="gel">Close</button>';
        // The words are the page's own.
        crawl.firstChild.append(...['h1', '.role', '.tagline'].map((s) => $('about').querySelector(s).cloneNode(true)), document.querySelector('.force').cloneNode(true));
        document.body.append(crawl);
        const here = crawl;
        crawl.firstChild.addEventListener('animationend', () => { if (crawl === here) endCrawl(); });
        crawl.addEventListener('click', endCrawl);
        // Close is the only control, so Tab stays on it (and Esc stays with us).
        crawl.addEventListener('keydown', (e) => { if (e.key === 'Tab') e.preventDefault(); });
        crawl.lastChild.focus({ preventScroll: true });
    });
    document.addEventListener('focusin', (e) => { if (crawl && !crawl.contains(e.target)) crawl.lastChild.focus(); });

    // --- Secret: the bubbles pop ------------------------------------------
    $('icons').parentNode.addEventListener('pointerdown', (e) => {
        if (e.target.closest('button')) return;
        const bubble = [...document.querySelectorAll('.wallpaper i')].find((b) => {
            const r = b.getBoundingClientRect();
            return Math.hypot(e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2) < r.width / 2 + 6;
        });
        if (!bubble || bubble.classList.contains('popped')) return;
        bubble.classList.add('popped');
        setTimeout(() => bubble.classList.remove('popped'), 9000);
    });

    // --- Escape ---------------------------------------------------------
    // Close the top thing first: start-up screen or crawl, menu, then front window, then the Quick CV
    // page. With nothing left to close, the key goes on to the room (below).
    // Must be registered before the room's listener.
    document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape' || e.defaultPrevented) return;
        if (e.repeat) { e.preventDefault(); return; } // holding the key must not fall through to the room
        if (endBoot()) { /* the start-up screen was still showing */ }
        else if (crawl) endCrawl();
        else if (!menu.hidden) toggleMenu(false);
        else if (root.classList.contains('plain')) showPlain(false);
        else if (order.length) close(order[order.length - 1]);
        else return;
        e.preventDefault();
    });

    // --- Framed inside Rohan's Room -------------------------------------
    // Keys pressed in here never reach the page that frames this one, so
    // pass Escape up to it ("back to the room"). Only when framed, and only
    // to the room itself (its addresses, and local development).
    const ROOM_ORIGINS = ['https://beerohan.com', 'https://rohans-room.rohanburugapalli.workers.dev', 'http://localhost:5173'];
    if (window.parent !== window) {
        const framedBy = window.location.ancestorOrigins && window.location.ancestorOrigins[0]
            || (document.referrer && new URL(document.referrer).origin);
        if (ROOM_ORIGINS.includes(framedBy)) {
            document.addEventListener('keydown', (e) => {
                if (e.key !== 'Escape' || e.defaultPrevented) return;
                window.parent.postMessage({ type: 'cvprofile:escape' }, framedBy);
            });
        }
    }

    // --- Copy email (falls back to the mail app) -------------------------
    const toast = $('toast');
    let toastTimer;
    function showToast(message) {
        toast.textContent = message;
        toast.classList.add('show');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove('show'), 3000);
    }
    document.querySelectorAll('[data-copy]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const email = btn.dataset.copy;
            const mail = () => { window.location.href = `mailto:${email}`; };
            if (!navigator.clipboard || !navigator.clipboard.writeText) return mail();
            navigator.clipboard.writeText(email).then(() => showToast('Email copied to clipboard!')).catch(mail);
        });
    });

    // --- Clock (the visitor's own time) -----------------------------------
    const clock = $('clock');
    function tick() {
        const now = new Date();
        const day = now.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
        clock.textContent = `${day}  ${now.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })}`;
        setTimeout(tick, 60000 - (now % 60000) + 50);
    }
    tick();

    // --- Start ------------------------------------------------------------
    function layAll() {
        layIcons();
        apps.forEach((win) => { if (win.box) place(win, win.box); });
    }
    window.addEventListener('resize', layAll);
    PHONE.addEventListener('change', () => { layAll(); sync(); });
    layIcons();
    sync();

    // A link such as …/CVProfile/#experience or #quick opens straight there.
    const wanted = window.location.hash.slice(1);
    if (wanted === 'quick' || apps.has(wanted)) open(wanted);
    else if (!PHONE.matches) open('about');
});
