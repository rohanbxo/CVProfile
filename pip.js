// Pip, the glass orb who lives on the desktop.
// Pip floats between free spots: above the front window, beside the dock, or in open sky.
// It sits below the windows and only takes clicks while it is resting, so it never
// covers text or gets in the way of a button. If this file fails, the desktop still works.
document.addEventListener('DOMContentLoaded', () => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const PHONE = window.matchMedia('(max-width: 768px), (max-height: 480px) and (pointer: coarse)'); // as in main.js
    const REST = [7000, 15000], NAP_AFTER = 40000;
    const LINES = [
        'Hi! I’m Pip. I live here.',
        'The briefcase has Rohan’s experience in it. I peeked.',
        'In a hurry? Quick CV puts everything on one page.',
        'I grow my own daisies.',
        'Try popping the big bubbles.',
        'Move the window while I’m sitting on it!',
        'It’s always morning in here.',
        'There’s something old in the Recycle Bin.',
    ];
    const PHONE_LINES = LINES.filter((l) => !l.startsWith('Move'));

    const pip = document.createElement('div');
    pip.className = 'pip';
    pip.dataset.mood = 'hello';
    const layer = (name, cls, mood) => `<img class="${cls}" ${mood ? `data-mood="${mood}"` : ''} src="assets/pip/${name}.webp" alt="" draggable="false">`;
    pip.innerHTML = `<div class="pip-bob"><div class="pip-tilt">
        ${layer('hand', 'hand l')}${layer('hand', 'hand')}
        ${layer('body', 'body', 'hello happy')}${layer('body-asleep', 'body', 'asleep')}
        ${layer('face', 'face', 'hello')}${layer('face-happy', 'face', 'happy')}${layer('face-asleep', 'face', 'asleep')}
        <button type="button" class="pip-hit" aria-label="Pip, who lives on this desktop. Say hello"></button>
    </div></div>`;
    const says = document.createElement('div');
    says.className = 'pip-says';
    says.setAttribute('role', 'status');
    const hit = pip.querySelector('.pip-hit');

    let at = { x: 0, y: 0 }, perch = null, line = 0;
    let restTimer, stillTimer, moodTimer, sayTimer, napTimer, clicks = [];
    const between = (a, b) => a + Math.random() * (b - a);
    const size = () => pip.offsetWidth || 100;

    // --- Finding a place to rest ------------------------------------------
    // Windows are measured by layout, because they grow and shrink as they open and close.
    function rectOf(el) {
        if (!el.classList.contains('app')) return el.getBoundingClientRect();
        const left = el.offsetLeft, top = el.offsetTop, width = el.offsetWidth, height = el.offsetHeight;
        return { left, top, width, height, right: left + width, bottom: top + height };
    }
    const frontWindow = () => document.querySelector('.app.open.front');
    function taken() {
        return [...document.querySelectorAll('.icon, .app.open, .phone-hello strong, .menubar, .dock ul, .menu:not([hidden])')].map(rectOf).filter((r) => r.width);
    }
    function free(x, y, s, rects, gap = 6) {
        return x >= 4 && y >= 0 && x + s <= window.innerWidth - 4 && y + s <= window.innerHeight - 4
            && rects.every((r) => x + s + gap < r.left || x > r.right + gap || y + s + gap < r.top || y > r.bottom + gap);
    }

    function findPerch() {
        const W = window.innerWidth, H = window.innerHeight, rects = taken();
        pip.style.removeProperty('--s');
        const s = size();
        const win = !PHONE.matches && frontWindow();
        if (win && Math.random() < 0.6) {
            const r = rectOf(win), share = between(0.12, 0.6);
            const spot = { win, share, x: r.left + share * (r.width - s), y: r.top - s + 3 };
            const others = rects.filter((o) => o.left !== r.left || o.top !== r.top);
            if (free(spot.x, spot.y, s, others, 0)) return spot;
        }
        for (let i = 0; i < 60; i++) {
            const x = between(8, W - s - 8), y = between(40, H - s - 8);
            if (free(x, y, s, rects)) return { x, y };
        }
        if (PHONE.matches) { // small screens: a small Pip beside the name
            const name = document.querySelector('.phone-hello strong'), range = document.createRange();
            range.selectNodeContents(name);
            const right = range.getBoundingClientRect();
            const small = Math.min(66, W - right.right - 6);
            if (small >= 36 && right.top > 56) {
                pip.style.setProperty('--s', `${small}px`);
                return { x: right.right + 3, y: Math.max(50, right.top + right.height / 2 - small * 0.6) };
            }
        }
        return null; // nowhere to go: step out of sight for now
    }

    // --- Moving -------------------------------------------------------------
    function moveTo(spot, ms) {
        const dx = spot.x - at.x;
        clearTimeout(stillTimer);
        pip.classList.remove('still');
        pip.style.transitionDuration = `${ms}ms`;
        pip.style.transform = `translate(${Math.round(spot.x)}px, ${Math.round(spot.y)}px)`;
        pip.style.setProperty('--tilt', `${ms > 400 ? Math.max(-14, Math.min(14, dx / 22)) : 0}deg`);
        at = { x: spot.x, y: spot.y };
        stillTimer = setTimeout(() => {
            pip.classList.add('still');
            pip.style.setProperty('--tilt', pip.dataset.mood === 'asleep' ? '8deg' : '0deg');
        }, reducedMotion.matches ? 0 : ms * 0.92);
    }

    function wander(first) {
        clearTimeout(restTimer);
        if (pip.hidden) return;
        const spot = findPerch();
        pip.classList.toggle('away', !spot);
        if (spot) {
            const far = Math.hypot(spot.x - at.x, spot.y - at.y);
            perch = spot;
            moveTo(spot, first ? 0 : Math.max(900, Math.min(3600, far * 4.5)));
        }
        if (!reducedMotion.matches) restTimer = setTimeout(() => (pip.dataset.mood === 'asleep' ? null : wander()), between(...REST));
    }

    // Windows opened, closed or moved: ride along on ours, or make room.
    let queued = false;
    document.addEventListener('desk:change', () => {
        if (queued || pip.hidden) return;
        queued = true;
        requestAnimationFrame(() => {
            queued = false;
            if (perch && perch.win) {
                const r = rectOf(perch.win), s = size();
                if (perch.win.classList.contains('open') && perch.win.classList.contains('front') && r.top - s > 30) {
                    const x = Math.max(4, Math.min(window.innerWidth - s - 4, r.left + perch.share * (r.width - s)));
                    if (Math.abs(x - at.x) + Math.abs(r.top - s + 3 - at.y) > 1) moveTo({ x, y: r.top - s + 3 }, 140);
                    return;
                }
                wander();
            } else if (!free(at.x, at.y, size(), taken(), 0)) wander();
        });
    });
    let settleTimer;
    const settle = () => { clearTimeout(settleTimer); settleTimer = setTimeout(wander, 200); };
    window.addEventListener('resize', settle);
    // On small phones the home screen scrolls under Pip.
    document.addEventListener('scroll', (e) => {
        if (!PHONE.matches || (e.target.closest && e.target.closest('.app'))) return;
        pip.classList.add('away');
        settle();
    }, { capture: true, passive: true });

    // --- Moods ----------------------------------------------------------------
    function mood(name) {
        pip.dataset.mood = name;
        clearTimeout(moodTimer);
    }
    function puff(n) {
        if (reducedMotion.matches) return;
        for (let i = 0; i < n; i++) {
            const b = document.createElement('i');
            b.className = 'pip-puff';
            b.style.cssText = `--dx:${between(-60, 60)}px;--ds:${between(0.6, 1.9)};animation-delay:${i * 60}ms`;
            b.addEventListener('animationend', () => b.remove());
            pip.append(b);
        }
    }
    function awake() {
        clearTimeout(napTimer);
        napTimer = setTimeout(() => {
            if (pip.hidden) return;
            mood('asleep');
            pip.style.setProperty('--tilt', '8deg');
        }, NAP_AFTER);
        if (pip.dataset.mood !== 'asleep') return;
        mood('hello');
        pip.style.setProperty('--tilt', '0deg');
        if (!reducedMotion.matches) restTimer = setTimeout(wander, between(...REST));
    }
    // Breathing out the odd bubble while asleep, and blinking while awake.
    setInterval(() => {
        if (pip.hidden || document.hidden || reducedMotion.matches) return;
        if (pip.dataset.mood === 'asleep') puff(1);
        else {
            pip.classList.add('blink');
            setTimeout(() => pip.classList.remove('blink'), 130);
        }
    }, 4300);

    function say(text) {
        says.textContent = text;
        const s = size(), w = says.offsetWidth, h = says.offsetHeight;
        const over = at.y - h - 6 > 40;
        const x = over ? at.x + s / 2 - w / 2 : at.x + s + w + 8 < window.innerWidth ? at.x + s + 4 : at.x - w - 4;
        says.style.left = `${Math.max(8, Math.min(window.innerWidth - w - 8, x))}px`;
        says.style.top = `${over ? at.y - h + 6 : Math.max(44, at.y + s * 0.3)}px`;
        says.classList.add('show');
        clearTimeout(sayTimer);
        sayTimer = setTimeout(() => says.classList.remove('show'), 4200);
    }

    hit.addEventListener('click', () => {
        const now = Date.now();
        const lines = PHONE.matches ? PHONE_LINES : LINES;
        clicks = clicks.filter((t) => now - t < 2500).concat(now);
        awake();
        mood('happy');
        clearTimeout(restTimer);
        if (clicks.length >= 5) { // a secret
            clicks = [];
            puff(14);
            pip.classList.add('spin');
            setTimeout(() => pip.classList.remove('spin'), 900);
            say('Wheeee!');
        } else say(lines[line++ % lines.length]);
        moodTimer = setTimeout(() => mood('hello'), 1900);
        if (!reducedMotion.matches) restTimer = setTimeout(wander, 6000);
    });

    // --- Watching the pointer ---------------------------------------------------
    let looking = false;
    document.addEventListener('pointermove', (e) => {
        awake();
        if (looking || pip.hidden) return;
        looking = true;
        requestAnimationFrame(() => {
            looking = false;
            const s = size(), dx = e.clientX - at.x - s / 2, dy = e.clientY - at.y - s * 0.7, d = Math.hypot(dx, dy) || 1;
            const reach = Math.min(1, d / 160) * s * 0.055;
            pip.style.setProperty('--lx', `${(dx / d * reach).toFixed(1)}px`);
            pip.style.setProperty('--ly', `${(dy / d * reach * 0.8).toFixed(1)}px`);
        });
    }, { passive: true });
    ['pointerdown', 'keydown'].forEach((type) => document.addEventListener(type, awake, { passive: true }));

    // --- Hide and show (in the main menu; remembered where the browser allows it) ---
    const toggle = document.getElementById('toggle-pip');
    function show(on) {
        pip.hidden = !on;
        says.classList.remove('show');
        toggle.textContent = on ? 'Hide Pip' : 'Show Pip';
        clearTimeout(restTimer);
        if (on) { mood('hello'); awake(); wander(true); }
    }
    toggle.addEventListener('click', () => {
        show(pip.hidden);
        try { localStorage.setItem('daybreak:pip', pip.hidden ? 'hidden' : 'shown'); } catch (e) { /* storage may be blocked in a frame */ }
        document.getElementById('orb').click(); // close the menu
    });

    // Pip arrives once everything else has loaded.
    const arrive = () => {
        let hidden = false;
        try { hidden = localStorage.getItem('daybreak:pip') === 'hidden'; } catch (e) { /* as above */ }
        document.getElementById('windows').before(pip);
        document.body.append(says);
        show(!hidden);
    };
    if (document.readyState === 'complete') arrive();
    else window.addEventListener('load', arrive);
});
