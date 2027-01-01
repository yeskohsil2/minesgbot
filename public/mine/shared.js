const MineShared = (() => {
const tg = window.parent.Telegram?.WebApp;
const t = {HapticFeedback:tg?.HapticFeedback, safeAreaInset:tg?.safeAreaInset, contentSafeAreaInset:tg?.contentSafeAreaInset};
const D = () => "m¢";
var r = typeof window < `u` ? window.matchMedia?.(`(prefers-reduced-motion: reduce)`) : null;

function i() {
    return !!r?.matches;
}

function a() {
    return typeof navigator > `u` ? !1 : Number(navigator.hardwareConcurrency) > 0 && navigator.hardwareConcurrency <= 4 || Number(navigator.deviceMemory) > 0 && navigator.deviceMemory <= 2;
}

var o = !1;

function s() {
    return o;
}

function c() {
    if (typeof document > `u`) return;
    let e = document.documentElement.style, n = t?.safeAreaInset, r = t?.contentSafeAreaInset, i = e => `${Math.max(0, Math.round(Number(e) || 0))}px`;
    n && typeof n == `object` && (e.setProperty(`--sa-sys-top`, i(n.top)), e.setProperty(`--sa-sys-bottom`, i(n.bottom)),
    e.setProperty(`--sa-sys-left`, i(n.left)), e.setProperty(`--sa-sys-right`, i(n.right))),
    r && typeof r == `object` && (e.setProperty(`--sa-ui-top`, i(r.top)), e.setProperty(`--sa-ui-bottom`, i(r.bottom)),
    e.setProperty(`--sa-ui-left`, i(r.left)), e.setProperty(`--sa-ui-right`, i(r.right)));
}

var d = !1, f = 0;

function p() {
    return d;
}

function _(e = `light`) {
    let n = !1;
    try {
        let r = t?.HapticFeedback;
        r && (e === `selection` ? r.selectionChanged && (r.selectionChanged(), n = !0) : e === `success` || e === `cashout` || e === `win` ? r.notificationOccurred && (r.notificationOccurred(`success`),
        n = !0) : e === `error` || e === `miss` || e === `lose` ? r.notificationOccurred && (r.notificationOccurred(`error`),
        n = !0) : e === `warning` ? r.notificationOccurred && (r.notificationOccurred(`warning`),
        n = !0) : e === `perfect` ? r.impactOccurred && (r.impactOccurred(`medium`), n = !0) : r.impactOccurred && (r.impactOccurred(e),
        n = !0));
    } catch {}
    if (!n) try {
        typeof navigator < `u` && typeof navigator.vibrate == `function` && (e === `perfect` ? navigator.vibrate([ 18, 22, 32 ]) : e === `cashout` || e === `success` || e === `win` ? navigator.vibrate([ 22, 28, 40 ]) : e === `miss` || e === `error` || e === `lose` ? navigator.vibrate(42) : e === `heavy` ? navigator.vibrate(30) : e === `medium` ? navigator.vibrate(20) : navigator.vibrate(14));
    } catch {}
}

function v({appEl: e = null, isBlocked: n = () => !1, isModalOpen: r = () => !1, onCloseModal: i = null, onNavigateBack: a = null, ignoreSelector: o = `input, textarea`, shouldIgnoreStart: s = null, onPageShow: c = null} = {}) {
    let l = e || (typeof document < `u` ? document.querySelector(`.app`) : null), u = null, p = -1e3, m = 0, g = 0, _ = 0, v = () => {
        document.removeEventListener(`touchmove`, C, {
            passive: !1
        }), g && (cancelAnimationFrame(g), g = 0);
    }, y = () => {
        if (g = 0, !u || u.modal || !l) return;
        let e = _;
        l.style.transform = `translate3d(${e.toFixed(1)}px, 0, 0)`, l.style.opacity = String(Math.max(.55, 1 - e / u.w * .45));
    }, b = e => {
        l && (clearTimeout(m), g && (cancelAnimationFrame(g), g = 0), e ? (l.style.transition = `transform .24s cubic-bezier(.22,1,.36,1), opacity .24s ease`,
        l.style.transform = `translate3d(0,0,0)`, l.style.opacity = `1`, m = setTimeout(() => {
            l.style.transition = ``, l.style.transform = ``, l.style.opacity = ``;
        }, 260)) : (l.style.transition = ``, l.style.transform = ``, l.style.opacity = ``));
    }, x = e => {
        e.persisted && (clearTimeout(f), f = 0, d = !1, b(!1)), c?.(e);
    }, S = e => {
        performance.now() - p < 250 && (e.preventDefault(), e.stopPropagation());
    };
    function C(e) {
        if (!u || e.touches.length !== 1) return;
        let n = e.touches[0], r = n.clientX - u.sx, i = n.clientY - u.sy;
        if (!u.dir) {
            if (Math.hypot(r, i) < 12) return;
            if (r > 0 && r > Math.abs(i) * 1.35) u.dir = `x`, u.dragging = !0, !u.modal && l && (clearTimeout(m),
            l.style.transition = `none`); else {
                u.dir = `y`, v();
                return;
            }
        }
        if (u.dir !== `x` || (e.cancelable && e.preventDefault(), u.modal || !l)) return;
        let a = Math.max(0, r);
        if (_ = a, g || (g = requestAnimationFrame(y)), !u.ticked && a >= u.threshold) {
            u.ticked = !0;
            try {
                t?.HapticFeedback?.selectionChanged?.();
            } catch {}
        } else u.ticked && a < u.threshold && (u.ticked = !1);
    }
    let w = e => {
        if (v(), e.touches.length !== 1 || d || n() || o && e.target?.closest?.(o)) {
            u = null;
            return;
        }
        let t = e.touches[0];
        if (s?.(t, e)) {
            u = null;
            return;
        }
        let i = window.innerWidth || 360;
        u = {
            sx: t.clientX,
            sy: t.clientY,
            st: performance.now(),
            dir: ``,
            dragging: !1,
            modal: !!r(),
            ticked: !1,
            w: i,
            threshold: Math.max(80, i * .28)
        }, document.addEventListener(`touchmove`, C, {
            passive: !1
        });
    }, T = (e, t) => {
        if (v(), !u) return;
        let r = u;
        if (u = null, !r.dragging) return;
        if (p = performance.now(), t) {
            r.modal || b(!0);
            return;
        }
        let o = e.changedTouches?.[0], s = o ? o.clientX - r.sx : 0, c = o ? Math.abs(o.clientY - r.sy) : 0, f = s / Math.max(1, performance.now() - r.st), g = window.innerWidth || r.w || 360, _ = f > .35 && s > 48, y = s > Math.max(80, g * .28);
        if ((_ || y) && s > c * 1.2) {
            if (r.modal) {
                i?.();
                return;
            }
            if (!d && !n()) {
                l && (l.style.transition = `transform .2s cubic-bezier(.22,1,.36,1), opacity .2s ease`,
                l.style.transform = `translate3d(${g}px, 0, 0)`, l.style.opacity = `0.35`, m = setTimeout(() => b(!0), 3e3)),
                a?.();
                return;
            }
        }
        r.modal || b(!0);
    }, E = e => T(e, !1), D = e => T(e, !0);
    return window.addEventListener(`pageshow`, x), document.addEventListener(`click`, S, !0),
    document.addEventListener(`touchstart`, w, {
        passive: !0
    }), document.addEventListener(`touchend`, E, {
        passive: !0
    }), document.addEventListener(`touchcancel`, D, {
        passive: !0
    }), {
        resetVisual: b,
        destroy() {
            v(), clearTimeout(m), window.removeEventListener(`pageshow`, x), document.removeEventListener(`click`, S, !0),
            document.removeEventListener(`touchstart`, w, {
                passive: !0
            }), document.removeEventListener(`touchend`, E, {
                passive: !0
            }), document.removeEventListener(`touchcancel`, D, {
                passive: !0
            });
        }
    };
}

function y({onHide: e = null, onShow: n = null, onPageShow: r = null} = {}) {
    let i = () => {
        document.body?.classList.toggle(`is-hidden`, !!(document.hidden || o));
    }, a = () => {
        i(), document.hidden ? e?.({
            reason: `visibilitychange`
        }) : o || n?.({
            reason: `visibilitychange`,
            persisted: !1
        });
    }, c = () => {
        e?.({
            reason: `pagehide`
        });
    }, l = e => {
        o = !1, i(), r?.(e), document.hidden || n?.({
            reason: `pageshow`,
            persisted: !!e.persisted
        });
    }, u = () => {
        o = !0, i(), e?.({
            reason: `deactivated`
        });
    }, d = () => {
        o = !1, i(), document.hidden || n?.({
            reason: `activated`,
            persisted: !1
        });
    };
    i(), document.addEventListener(`visibilitychange`, a), window.addEventListener(`pagehide`, c),
    window.addEventListener(`pageshow`, l);
    try {
        t?.onEvent?.(`deactivated`, u), t?.onEvent?.(`activated`, d);
    } catch {}
    return {
        isDeactivated: s,
        destroy() {
            document.removeEventListener(`visibilitychange`, a), window.removeEventListener(`pagehide`, c),
            window.removeEventListener(`pageshow`, l);
            try {
                t?.offEvent?.(`deactivated`, u), t?.offEvent?.(`activated`, d);
            } catch {}
        }
    };
}
var A = [ 10, 25, 50, 100 ], j = new Intl.NumberFormat(`ru-RU`, {
    maximumFractionDigits: 2
});

function M(e, t) {
    return typeof t == `number` ? t : Math.max(0, String(e).length - 1);
}

function N(e, t = 100, n) {
    let r = M(t, n);
    return (e / t).toFixed(r);
}

function P(e, t = 100) {
    return String(e / t);
}

function F(e, t = 100) {
    let n = e / t;
    return n >= 1e6 ? +(n / 1e6).toFixed(1) + `M` : n >= 1e5 ? Math.round(n / 1e3) + `K` : j.format(n);
}

function I(e, t = 100, n) {
    let r = String(e).replace(`,`, `.`).trim();
    if (!/^\d*\.?\d*$/.test(r) || r === `` || r === `.`) return 0;
    let i = M(t, n), [a = ``, o = ``] = r.split(`.`), s = (o + `0`.repeat(i)).slice(0, i);
    return parseInt(a || `0`, 10) * t + (s ? parseInt(s, 10) : 0);
}

function L(e, {minBet: t = 100, maxBet: n = 3e5, balance: r = 1 / 0} = {}) {
    return Math.max(t, Math.min(Math.floor(e), r, n));
}

function ee(e, {minBet: t = 100, maxBet: n = 3e5, percents: r = A} = {}) {
    return e < t ? [] : [ ...new Set(r.map(r => L(Math.floor(e * r / 100), {
        minBet: t,
        maxBet: n,
        balance: e
    }))) ];
}

function R(e, t) {
    if (!e) return;
    let n = e._b || (e._b = e.closest(`b`));
    if (!n) return;
    let r = String(t).length, i = r >= 7 && r <= 9, a = r > 9;
    (n.classList.contains(`sm`) !== i || n.classList.contains(`xs`) !== a) && (n.classList.toggle(`sm`, i),
    n.classList.toggle(`xs`, a), e._dirtyRh = !0);
}

function z(e, t, n = [ t ]) {
    if (!e) return;
    let r = !1;
    for (let t = 0; t < n.length; t++) n[t] && e.classList.contains(n[t]) && (e.classList.remove(n[t]),
    r = !0);
    t && (r && e.offsetWidth, e.classList.add(t));
}

var te = Array.from({
    length: 20
}, (e, t) => t % 10).join(`\n`), B = e => e >= `0` && e <= `9`;

function V(e = []) {
    let t = new Set, n = new Set, r = 0;
    function a(e) {
        let t = parseFloat(getComputedStyle(e).fontSize) || 14;
        return Math.max(8, Math.ceil(t * 1.1));
    }
    function o(e, t, n) {
        e.pos = t;
        let r = e.strip.style;
        r.transition = n ? `` : `none`, r.willChange = n ? `transform` : ``, r.transform = `translate3d(0,` + -t * e.rh + `px,0)`;
    }
    function s(e) {
        e._cols && e._cols.forEach(t => {
            t.rh = e._rh, o(t, t.pos, !1);
        });
    }
    function c() {
        r = 0;
        let e = !document.hidden && !i();
        for (let t of n) !t._dead && t._targetPos !== void 0 && (o(t, t._targetPos, e),
        t._targetPos = void 0);
        n.clear();
    }
    function l(e, t) {
        document.hidden || i() ? (e._targetPos = void 0, n.delete(e), o(e, t % 10, !1)) : (e._targetPos = t,
        n.add(e), r || (r = requestAnimationFrame(c)));
    }
    function u(e, t, r) {
        let i = e.pos % 10, a;
        t === i ? (e._targetPos = void 0, n.delete(e)) : (r ? a = e.pos + (t - i + 10) % 10 : (a = e.pos - (i - t + 10) % 10) < 0 && (o(e, e.pos + 10, !1),
        a += 10), a > 19 ? (e._targetPos = void 0, n.delete(e), o(e, t, !1)) : l(e, a));
    }
    function d(e) {
        if (!e || t.has(e)) return;
        t.add(e);
        let n = e => {
            e.propertyName === `transform` && e.target._col && function(e) {
                e._dead || e._targetPos !== void 0 || (e.pos < 10 ? e.strip.style.willChange = `` : o(e, e.pos % 10, !1));
            }(e.target._col);
        };
        e.addEventListener(`transitionend`, n), e.addEventListener(`transitioncancel`, n);
    }
    function f(e) {
        if (!e || e._rh && !e._dirtyRh) return !1;
        e._dirtyRh = !1;
        let t = a(e);
        return e._rh !== t && (e._rh = t, e.style.setProperty(`--rh`, t + `px`), !0);
    }
    function p(e, t) {
        if (!e) return;
        d(e);
        let r = f(e);
        if (t = String(t), !r && e._str === t) return;
        e._str = t;
        let i = parseFloat(t.replace(/[^0-9.,+-]/g, ``).replace(`,`, `.`)) || 0, a = e._num === void 0 || i >= e._num;
        e._num = i;
        let c = Array.from(t), l = e._chars || [];
        if (!(l.length === c.length && l.every((e, t) => B(e) ? B(c[t]) : e === c[t]))) {
            e._cols && e._cols.forEach(e => {
                e._dead = !0, n.delete(e);
            });
            let t = document.createDocumentFragment(), r = l.length > 0;
            e._cols = [], c.forEach((n, i) => {
                if (B(n)) {
                    let a = document.createElement(`span`);
                    a.className = `dg`;
                    let o = document.createElement(`span`);
                    o.className = `strip`, o.textContent = te, a.appendChild(o), t.appendChild(a);
                    let s = +n;
                    if (r) {
                        let e = l[l.length - c.length + i];
                        s = e !== void 0 && B(e) ? +e : 0;
                    }
                    let u = {
                        strip: o,
                        pos: s,
                        rh: e._rh,
                        _dead: !1,
                        _targetPos: void 0
                    };
                    o._col = u, e._cols.push(u);
                } else {
                    let e = document.createElement(`span`);
                    e.className = `ch`, e.textContent = n, t.appendChild(e);
                }
            }), e._cols.forEach(e => o(e, e.pos, !1)), e.replaceChildren(t), e._chars = c;
            let i = 0;
            for (let t of c) B(t) && u(e._cols[i++], +t, a);
            return;
        }
        r && s(e), e._chars = c;
        let p = 0;
        for (let t of c) B(t) && u(e._cols[p++], +t, a);
    }
    for (let t of e) d(t);
    return {
        roll: p,
        setRoll: p,
        reset: function(e) {
            e && (e._cols && e._cols.forEach(e => {
                e._dead = !0, n.delete(e);
            }), e._cols = null, e._chars = null, e._num = void 0, e._str = void 0);
        },
        sync: function() {
            let e = [];
            for (let n of t) n._cols && n._cols.length && e.push(n);
            if (!e.length) return;
            let n = e.map(a);
            for (let t = 0; t < e.length; t++) {
                let r = e[t];
                r._dirtyRh = !1, r._rh !== n[t] && (r._rh = n[t], r.style.setProperty(`--rh`, n[t] + `px`),
                s(r));
            }
        },
        syncStep: f,
        syncStepsBatch: function(e) {
            let t = [];
            for (let n = 0; n < e.length; n++) {
                let r = e[n];
                r && (!r._rh || r._dirtyRh) && t.push(r);
            }
            if (!t.length) return;
            let n = t.map(a);
            for (let e = 0; e < t.length; e++) {
                let r = t[e];
                r._dirtyRh = !1, r._rh !== n[e] && (r._rh = n[e], r.style.setProperty(`--rh`, n[e] + `px`),
                s(r));
            }
        },
        flush: function() {
            r && (cancelAnimationFrame(r), c());
        },
        register: d
    };
}

var H = null;

function ne(e, t, {count: n = 16, starHTML: r = null, size: o = 28, duration: s = 820, stagger: c = 50, steps: l = 14, spreadX: u = null, spreadY: d = null, toRect: f = null, lowEnd: p = a(), maxActive: m = 0, onFirstHit: h = null, onDone: g = null} = {}) {
    if (!t || i() || document.hidden || typeof Element.prototype.animate != `function`) {
        h?.(), g?.();
        return;
    }
    let _ = p ? Math.max(1, Math.ceil(n / 2)) : n, v = m > 0;
    if (v) {
        let e = m - (H ? H.childElementCount : 0);
        if (e <= 0) {
            h?.(), g?.();
            return;
        }
        _ = Math.min(_, e);
    }
    let y;
    if (e && typeof e.getBoundingClientRect == `function`) y = e.getBoundingClientRect(); else if (e && typeof e.left == `number`) y = e; else if (e && typeof e.x == `number`) y = {
        left: e.x,
        top: e.y,
        width: 0,
        height: 0
    }; else {
        h?.(), g?.();
        return;
    }
    let b = f || t.getBoundingClientRect(), x = b.left + b.width / 2 - o / 2, S = b.top + b.height / 2 - o / 2, C = r ?? D(), w;
    v ? (H || (H = document.createElement(`div`), H.className = `fly-layer`), H.isConnected || document.body.appendChild(H),
    w = H) : (w = document.createElement(`div`), w.className = `fly-layer`);
    let T = document.createDocumentFragment(), E = [];
    for (let e = 0; e < _; e++) {
        let e = document.createElement(`span`);
        e.className = `fly-star`, e.innerHTML = C, T.appendChild(e), E.push(e);
    }
    w.appendChild(T), v || document.body.appendChild(w);
    let O = !0, k = _, A = !1, j = null, M = [], N = () => {
        if (!A) {
            A = !0, clearTimeout(P);
            for (let e = 0; e < M.length; e++) {
                let t = M[e];
                if (t) {
                    t.onfinish = t.oncancel = null;
                    try {
                        t.cancel();
                    } catch {}
                }
            }
            M.length = 0;
            for (let e = 0; e < E.length; e++) E[e].remove();
            !v && w.isConnected && w.remove(), v && H && H.childElementCount === 0 && H.remove(),
            O && (O = !1, h?.()), g?.();
        }
    }, P = setTimeout(N, s + 120 + _ * c + 500), F = u ?? Math.min(y.width || 60, 140), I = d ?? Math.min(y.height || 32, 40);
    E.forEach((e, n) => {
        let r = y.left + y.width / 2 - o / 2 + (Math.random() - .5) * F, i = y.top + y.height / 2 - o / 2 + (Math.random() - .5) * I, a = x - r, u = S - i, d = Math.hypot(a, u) || 1, f = (Math.random() - .5) * d * .7, p = (r + x) / 2 - u / d * f, m = (i + S) / 2 + a / d * f, g = (Math.random() - .5) * 540, _ = [];
        for (let e = 0; e <= l; e++) {
            let t = e / l, n = 1 - t, a = n * n * r + 2 * n * t * p + t * t * x, o = n * n * i + 2 * n * t * m + t * t * S, s = t < .15 ? .4 + t / .15 * .8 : 1.2 - (t - .15) / .85 * .65;
            _.push({
                offset: t,
                opacity: t < .08 ? t / .08 : 1,
                transform: `translate(${a}px, ${o}px) rotate(${g * t}deg) scale(${s})`
            });
        }
        let v = e.animate(_, {
            duration: s + Math.random() * 120,
            delay: n * c,
            easing: `cubic-bezier(.45, 0, .7, 1)`,
            fill: `both`
        });
        M.push(v);
        let b = !1, C = n => {
            b || A || (b = !0, e.remove(), n && (j?.cancel(), j = t.animate?.([ {
                transform: `scale(1)`
            }, {
                transform: `scale(1.35)`
            }, {
                transform: `scale(1)`
            } ], {
                duration: 220,
                easing: `ease-out`
            }), O && (O = !1, h?.())), --k === 0 && N());
        };
        v.onfinish = () => C(!0), v.oncancel = () => C(!1);
    });
}

function U({el: e, from: t, to: n, duration: r = 1e3, format: a = e => N(e), odometer: o = null, onTick: s = null, onDone: c = null} = {}) {
    let l = 0, u = !1, d = () => {
        let t = a(n);
        o ? (o.reset(e), o.roll(e, t)) : e && (e.textContent = t), s?.(n, t), c?.();
    };
    if (!e || t === n || i() || document.hidden) return d(), {
        cancel() {
            u = !0;
        }
    };
    let f = performance.now(), p = null, m = i => {
        if (u) return;
        let c = Math.min(1, (i - f) / r), h = 1 - (1 - c) ** 3, g = t + (n - t) * h, _ = a(g);
        p ? p.nodeValue !== _ && (p.nodeValue = _) : (o?.reset(e), p = document.createTextNode(_),
        e.replaceChildren(p)), s?.(g, _), c < 1 ? l = requestAnimationFrame(m) : (l = 0,
        d());
    };
    return l = requestAnimationFrame(m), {
        cancel() {
            u || (u = !0, l && (cancelAnimationFrame(l), l = 0), o?.reset(e));
        }
    };
}

var re = e => new Promise(t => setTimeout(t, e)), W = () => new Promise(e => requestAnimationFrame(() => e()));

function ie(e, t) {
    let n = 0, r = !1, i = Math.max(1, e), a = () => {
        n = 0, r || (--i > 0 ? n = requestAnimationFrame(a) : t());
    };
    return n = requestAnimationFrame(a), () => {
        r = !0, n && (cancelAnimationFrame(n), n = 0);
    };
}

function ae(e, {duration: t = 3500, okClass: n = `ok`} = {}) {
    let r = 0, i = () => {
        clearTimeout(r), r = 0, e && e.classList.remove(`show`);
    }, a = (i, a = {}) => {
        if (!e) return;
        let o = typeof a == `boolean`, s = o ? a : !!a?.ok, c = !o && a?.okClass || n, l = !o && typeof a?.duration == `number` ? a.duration : t;
        e.textContent = i, e.classList.toggle(c, s), e.classList.add(`show`), clearTimeout(r),
        r = setTimeout(() => {
            r = 0, e.classList.remove(`show`);
        }, l);
    };
    return a.show = a, a.hide = i, a;
}

function oe({el: e, textEl: t, retryEl: n} = {}) {
    let r = null, i = null, a = () => {
        n && i && (n.removeEventListener(`click`, i), i = null);
    };
    return {
        el: e,
        text: t,
        retry: n,
        status(r) {
            e?.classList.remove(`is-error`), n?.classList.add(`hidden`), t && (t.textContent = r);
        },
        fail(o, s = !0) {
            return e?.classList.add(`is-error`), t && (t.textContent = o), n?.classList.toggle(`hidden`, !s),
            s ? (r || (r = new Promise(e => {
                a(), i = () => {
                    a(), r = null, this.status(`Повторная попытка…`), e();
                }, n?.addEventListener(`click`, i, {
                    once: !0
                });
            })), r) : new Promise(() => {});
        },
        hide({removeAfterMs: t = 500} = {}) {
            a(), e?.classList.add(`is-hidden`), document.body?.classList.remove(`is-booting`),
            e && t >= 0 && setTimeout(() => e.remove(), t);
        }
    };
}

function en({storageKey: e = `ugs_sound`, idleSuspendMs: t = 5e3, isActive: n = null, isBlocked: r = null} = {}) {
    let i = !0;
    try {
        i = localStorage.getItem(e) !== `0`;
    } catch {}
    let a = null, o = 0, c = new Map;
    function l() {
        clearTimeout(o), o = 0, a && a.state === `running` && a.suspend().catch(() => {});
    }
    function u(e = t) {
        clearTimeout(o), o = setTimeout(() => {
            o = 0, a && a.state === `running` && (n?.() ? u(e) : a.suspend().catch(() => {}));
        }, e);
    }
    function d() {
        if (!i || typeof document < `u` && document.hidden || s() || r?.()) return null;
        if (!a && typeof window < `u`) {
            let e = window.AudioContext || window.webkitAudioContext;
            e && (a = new e);
        }
        return a && a.state === `suspended` && a.resume().catch(() => {}), a && u(t), a;
    }
    function f(t, {unlock: n = !1} = {}) {
        i = !!t;
        try {
            localStorage.setItem(e, i ? `1` : `0`);
        } catch {}
        return i ? n && d() : l(), i;
    }
    function p(e, ...t) {
        e.onended = () => {
            try {
                e.disconnect();
            } catch {}
            for (let e of t) try {
                e.disconnect();
            } catch {}
        };
    }
    return {
        isSoundOn: function() {
            return i;
        },
        setSoundOn: f,
        toggleSound: function({unlock: e = !0} = {}) {
            return f(!i, {
                unlock: e
            });
        },
        ensure: d,
        getContext: () => a,
        resume: async function() {
            let e = d();
            if (!e) return null;
            if (e.state === `suspended`) try {
                await e.resume();
            } catch {}
            return u(t), e.state === `running` ? e : null;
        },
        bumpIdle: u,
        suspend: l,
        suspendAudio: l,
        disconnectChain: p,
        playTone: function(e, {type: n = `sine`, dur: r = .12, peak: i = .08, delay: a = 0, slideTo: o = 0, requireRunning: s = !1} = {}) {
            let c = d();
            if (!(!c || s && c.state !== `running`)) {
                u(t);
                try {
                    let t = c.currentTime + a, s = c.createOscillator(), l = c.createGain();
                    s.type = n, s.frequency.setValueAtTime(e, t), o > 0 && s.frequency.exponentialRampToValueAtTime(o, t + r),
                    l.gain.setValueAtTime(i, t), l.gain.exponentialRampToValueAtTime(8e-4, t + r), s.connect(l),
                    l.connect(c.destination), p(s, l), s.start(t), s.stop(t + r + .02);
                } catch {}
            }
        },
        getNoiseBuffer: function(e, t, n = null) {
            let r = a || d();
            if (!r) return null;
            let i = `${e}:${r.sampleRate}`, o = c.get(i);
            if (!o) {
                let e = Math.max(1, Math.floor(r.sampleRate * t));
                o = r.createBuffer(1, e, r.sampleRate);
                let a = o.getChannelData(0);
                if (n) for (let t = 0; t < e; t++) a[t] = n(t, e); else for (let t = 0; t < e; t++) a[t] = Math.random() * 2 - 1;
                c.set(i, o);
            }
            return o;
        },
        bindGestureUnlock: function(e = window) {
            let t = () => {
                i && d();
            };
            return e.addEventListener(`pointerdown`, t, {
                once: !0,
                passive: !0
            }), e.addEventListener(`keydown`, t, {
                once: !0,
                passive: !0
            }), () => {
                e.removeEventListener(`pointerdown`, t), e.removeEventListener(`keydown`, t);
            };
        }
    };
}

return {e: I, t: y, n: L, r: ne, a: p, o: _, c: D, l: F, d: ee, f: R, h: s, g: c, ee: t, te: ae, b: oe, S: z, re: N, w: i, T: en, ae: V, oe: U, E: re, se: v};
})();
