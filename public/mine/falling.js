(() => {
const bridge = window.parent.minesPick;
if (!bridge) {
    location.replace("/app?view=pick" + location.hash);
    return;
}
const {e, t, n, r, a, o, c, l, d, f, h, g, ee, te, b, S, re, w, T, ae, oe, E, se} = MineShared;
const {config: D, clamp: O, random: k, simulate: j} = Shaft;
var M = {
    grass: `/assets/grass-CLxuLJl1.jpg`,
    dirt: `/assets/dirt-BvVtCXLN.jpg`,
    stone: `/assets/stone-C2AdTh2K.jpg`,
    gravel: `/assets/gravel-BMCYW1FI.jpg`,
    deepslate: `/assets/deepslate-DeDcXM9A.jpg`,
    obsidian: `/assets/obsidian-B86ZUPTD.jpg`,
    magma: `/assets/magma-CPWYp_hG.jpg`,
    ore_iron: `/assets/ore_iron-Cuk627lr.jpg`,
    ore_redstone: `/assets/ore_redstone-Cgcb2N4F.jpg`,
    ore_gold: `/assets/ore_gold-CY8rQv6q.jpg`,
    ore_diamond: `/assets/ore_diamond-MvNimtC9.jpg`,
    ore_emerald: `/assets/ore_emerald-CcRTd7wA.jpg`,
    tnt: `/assets/tnt-DG4kUL7f.jpg`,
    workbench: `/assets/workbench-D2p8zDwo.jpg`,
    arrow: `/assets/arrow-C9r7nX5t.jpg`,
    pick_wood: `/assets/pick_wood-Dp-94rpV.png`,
    pick_stone: `/assets/pick_stone-QV5JMS6c.png`,
    pick_iron: `/assets/pick_iron-Ceb5k57b.png`,
    pick_diamond: `/assets/pick_diamond-D8Ax-gpT.png`
}, le = [ `cross`, `wood`, `stone`, `iron`, `diamond` ], N = -2.7, ue = {}, P = [];

for (let e in M) e.startsWith(`pick_`) || P.push(e);

var F = !1, I = [];

function L(e) {
    let t = ue[e];
    return t && t.complete && t.naturalWidth > 0 ? t : null;
}

var R = Object.create(null);

function de() {
    R = Object.create(null);
    for (let e = 0; e < D.layers.length; e++) {
        let t = D.layers[e];
        R[t.id] = t;
    }
}

de();

var z = [ [ [ 7, 6 ], [ 8, 6 ], [ 8, 7 ], [ 7, 8 ], [ 8, 9 ], [ 9, 9 ] ], [ [ 6, 4 ], [ 7, 5 ], [ 9, 5 ], [ 6, 7 ], [ 9, 8 ], [ 10, 10 ], [ 6, 10 ], [ 7, 11 ] ], [ [ 4, 3 ], [ 5, 4 ], [ 10, 4 ], [ 11, 3 ], [ 4, 8 ], [ 5, 8 ], [ 10, 7 ], [ 11, 8 ], [ 5, 11 ], [ 4, 12 ], [ 11, 11 ], [ 12, 12 ] ], [ [ 2, 2 ], [ 3, 3 ], [ 12, 2 ], [ 13, 4 ], [ 2, 7 ], [ 3, 9 ], [ 12, 9 ], [ 13, 7 ], [ 3, 13 ], [ 8, 13 ], [ 13, 13 ], [ 8, 2 ] ] ], B = 5;

var V = e => document.getElementById(e), H = {
    app: V(`app`),
    gameEl: V(`game`),
    boardEl: V(`board`),
    canvas: V(`canvas`),
    balanceEl: V(`balance`),
    balanceBox: V(`balanceBox`),
    balanceBtn: V(`balanceBtn`),
    betInput: V(`bet`),
    betBox: V(`betBox`),
    chipsEl: V(`chips`),
    halfBtn: V(`halfBtn`),
    doubleBtn: V(`doubleBtn`),
    mainBtn: V(`mainBtn`),
    statsEl: V(`stats`),
    sTitle: V(`sTitle`),
    sDepth: V(`sDepth`),
    sMult: V(`sMult`),
    sPayLbl: V(`sPayLbl`),
    sPay: V(`sPay`),
    speedSel: V(`speedSel`),
    pityBox: V(`pityBox`),
    pityDots: V(`pityDots`),
    pityTxt: V(`pityTxt`),
    pityHint: V(`pityHint`),
    pickPill: V(`pickPill`),
    pickIco: V(`pickIco`),
    pickName: V(`pickName`),
    pickHp: V(`pickHp`),
    hpFill: V(`hpFill`),
    bigBadge: V(`bigBadge`),
    bigTime: V(`bigTime`),
    historyEl: V(`history`),
    resultBanner: V(`resultBanner`),
    resMult: V(`resMult`),
    resPay: V(`resPay`),
    soundBtn: V(`soundBtn`),
    profileBtn: V(`profileBtn`),
    toastEl: V(`toast`),
    fitParts: [ `top`, `stats`, `settings`, `mainBtn` ].map(V)
};

g();


let roundId = 0;
function normalize(data) {
    roundId = Math.max(roundId, data.id);
    return {...data, miss_streak:data.misses, pity_max_bet:data.limit};
}

function roundData(data) {
    const last = data.last;
    return {...last, balance:data.balance, balance_after_bet:data.balance - last.payout,
        mult_x100:last.mult, miss_streak:data.misses, pity_max_bet:data.limit};
}

async function loadState() {
    return normalize(await bridge.load());
}

var W = function() {
    let t = {
        balance: 0,
        serverBalance: 0,
        missStreak: 0,
        pityMaxBet: 0,
        speedMult: 1,
        phase: `idle`,
        pendingReq: !1,
        activeBet: 0,
        activeRound: null,
        activeSim: null,
        previewSim: null,
        lastResult: null,
        reel: {
            active: !1,
            outcome: `wood`,
            elapsed: 0,
            duration: 1,
            strip: [],
            targetIdx: 0,
            pos: 0,
            lastTickIdx: -1,
            revealHold: 0,
            missFlash: 0
        },
        camY: N,
        shakeAmt: 0,
        particles: [],
        shockwaves: [],
        floatTexts: [],
        shatterPieces: [],
        flashingBlocks: [],
        simAcc: 0,
        lastFrameTs: 0,
        rafId: 0,
        lastIdleDrawAt: 0,
        lastActiveAt: typeof performance < `u` ? performance.now() : Date.now(),
        lastRenderedCamY: N,
        lastFallMult: -1,
        lastFallDepth: -1,
        endBannerTimer: 0,
        booted: !1,
        tileCacheDirty: !0,
        fullFrameNeeded: !0,
        balUI: {
            shown: 0,
            anim: null,
            hold: !1,
            session: 0,
            safety: 0
        },
        pillState: {
            active: !1,
            key: ``,
            hp: -1,
            maxHp: -1,
            bigTxt: ``
        },
        dec() {
            return Math.max(0, String(D.moneyUnits).length - 1);
        },
        maxBetDigits() {
            return String(Math.floor(D.maxBet / D.moneyUnits)).length;
        },
        fmt(e) {
            return re(e, D.moneyUnits, t.dec());
        },
        fmtMult(e) {
            return e >= 100 ? e.toFixed(1) : e.toFixed(2);
        },
        fmtBet(e) {
            let n = e / D.moneyUnits;
            return Number.isInteger(n) ? String(n) : n.toFixed(t.dec()).replace(/0+$/, ``).replace(/\.$/, ``);
        },
        fmtChip(e) {
            return l(e, D.moneyUnits);
        },
        parseBet(n) {
            return e(n, D.moneyUnits, t.dec());
        },
        clampBet(e) {
            return n(e, {
                minBet: D.minBet,
                maxBet: D.maxBet,
                balance: t.balance
            });
        },
        isPityEligibleForBet(e) {
            return t.pityMaxBet > 0 && e > 0 && e <= t.pityMaxBet;
        },
        isPityReadyForBet(e) {
            return t.missStreak >= D.pityMissLimit && t.isPityEligibleForBet(e);
        }
    };
    return t;
}(), G = function({isActive: e = null, isBlocked: t = null} = {}) {
    let n = T({
        storageKey: `mines_pick_sound`,
        idleSuspendMs: 5e3,
        isActive: e,
        isBlocked: t
    }), r = 0, i = 0;
    function a() {
        return n.getNoiseBuffer(`falling_noise`, .35);
    }
    return {
        isSoundOn: n.isSoundOn,
        setSoundOn: n.setSoundOn,
        toggleSound: n.toggleSound,
        ensure: n.ensure,
        suspendAudio: n.suspendAudio,
        bindGestureUnlock: n.bindGestureUnlock,
        sfxTick: function() {
            let e = n.ensure();
            if (e && e.state === `running`) try {
                let t = e.currentTime, r = e.createOscillator(), i = e.createGain();
                r.type = `sine`;
                let a = 320 + Math.random() * 55;
                r.frequency.setValueAtTime(a, t), r.frequency.exponentialRampToValueAtTime(a * .55, t + .028),
                i.gain.setValueAtTime(1e-4, t), i.gain.linearRampToValueAtTime(.028, t + .004),
                i.gain.exponentialRampToValueAtTime(1e-4, t + .032), r.connect(i), i.connect(e.destination),
                n.disconnectChain(r, i), r.start(t), r.stop(t + .036);
            } catch {}
        },
        sfxMiss: function() {
            let e = n.ensure();
            if (e && e.state === `running`) try {
                let t = e.currentTime;
                [ 185, 138 ].forEach((r, i) => {
                    let a = t + i * .095, o = e.createOscillator(), s = e.createGain();
                    o.type = `sine`, o.frequency.setValueAtTime(r, a), o.frequency.exponentialRampToValueAtTime(r * .86, a + .12),
                    s.gain.setValueAtTime(1e-4, a), s.gain.linearRampToValueAtTime(.042, a + .015),
                    s.gain.exponentialRampToValueAtTime(1e-4, a + .14), o.connect(s), s.connect(e.destination),
                    n.disconnectChain(o, s), o.start(a), o.stop(a + .15);
                });
            } catch {}
        },
        sfxPickaxeDrop: function(e) {
            let t = n.ensure();
            if (t && t.state === `running`) try {
                let r = t.currentTime, i = 290 + e * 55;
                [ i, i * 1.25 ].forEach((e, i) => {
                    let a = r + i * .06, o = t.createOscillator(), s = t.createGain();
                    o.type = `sine`, o.frequency.setValueAtTime(e, a), s.gain.setValueAtTime(1e-4, a),
                    s.gain.linearRampToValueAtTime(.038, a + .012), s.gain.exponentialRampToValueAtTime(1e-4, a + .14),
                    o.connect(s), s.connect(t.destination), n.disconnectChain(o, s), o.start(a), o.stop(a + .15);
                });
            } catch {}
        },
        sfxBlockHit: function(e, t, i, o = `stone`) {
            let s = performance.now();
            if (s - r < 34 && !t) return;
            r = s;
            let c = n.ensure();
            if (c && c.state === `running`) try {
                let r = c.currentTime, s = o === `dirt` || o === `grass` || o === `gravel`, l = a();
                if (l) {
                    let t = c.createBufferSource();
                    t.buffer = l;
                    let i = c.createBiquadFilter();
                    i.type = `bandpass`;
                    let a = s ? 520 + Math.random() * 180 : 900 + Math.random() * 260;
                    i.frequency.setValueAtTime(a, r), i.Q.setValueAtTime(s ? .9 : 1.4, r);
                    let o = c.createGain(), u = e ? s ? .055 : .048 : .026, d = e ? s ? .075 : .06 : .036;
                    o.gain.setValueAtTime(1e-4, r), o.gain.linearRampToValueAtTime(u, r + .005), o.gain.exponentialRampToValueAtTime(1e-4, r + d),
                    t.connect(i), i.connect(o), o.connect(c.destination), n.disconnectChain(t, i, o),
                    t.start(r, Math.random() * .18, d + .01);
                }
                let u = c.createOscillator(), d = c.createGain();
                u.type = `sine`;
                let f = s ? 135 + Math.random() * 35 : 210 + Math.random() * 55;
                if (u.frequency.setValueAtTime(e ? f * 1.12 : f, r), u.frequency.exponentialRampToValueAtTime(f * .48, r + .048),
                d.gain.setValueAtTime(1e-4, r), d.gain.linearRampToValueAtTime(e ? .045 : .028, r + .004),
                d.gain.exponentialRampToValueAtTime(1e-4, r + .052), u.connect(d), d.connect(c.destination),
                n.disconnectChain(u, d), u.start(r), u.stop(r + .056), t && e) {
                    let e = c.createOscillator(), t = c.createGain();
                    e.type = `sine`;
                    let a = 440 + Math.min(340, i * 110);
                    e.frequency.setValueAtTime(a, r + .01), e.frequency.exponentialRampToValueAtTime(a * 1.18, r + .11),
                    t.gain.setValueAtTime(1e-4, r + .01), t.gain.linearRampToValueAtTime(.032, r + .024),
                    t.gain.exponentialRampToValueAtTime(1e-4, r + .13), e.connect(t), t.connect(c.destination),
                    n.disconnectChain(e, t), e.start(r + .01), e.stop(r + .14);
                }
            } catch {}
        },
        sfxBoom: function(e = 0) {
            let t = performance.now();
            if (e === 0 && t - i < 40) return;
            e === 0 && (i = t);
            let r = n.ensure();
            if (r && r.state === `running`) try {
                let t = r.currentTime + Math.min(e, 5) * .05, i = a();
                if (i) {
                    let e = r.createBufferSource();
                    e.buffer = i;
                    let a = r.createBiquadFilter();
                    a.type = `lowpass`, a.frequency.setValueAtTime(340, t), a.frequency.exponentialRampToValueAtTime(60, t + .28);
                    let o = r.createGain();
                    o.gain.setValueAtTime(1e-4, t), o.gain.linearRampToValueAtTime(.095, t + .012),
                    o.gain.exponentialRampToValueAtTime(1e-4, t + .3), e.connect(a), a.connect(o), o.connect(r.destination),
                    n.disconnectChain(e, a, o), e.start(t), e.stop(t + .32);
                }
                let o = r.createOscillator(), s = r.createGain();
                o.type = `sine`, o.frequency.setValueAtTime(98, t), o.frequency.exponentialRampToValueAtTime(34, t + .24),
                s.gain.setValueAtTime(1e-4, t), s.gain.linearRampToValueAtTime(.095, t + .01), s.gain.exponentialRampToValueAtTime(1e-4, t + .26),
                o.connect(s), s.connect(r.destination), n.disconnectChain(o, s), o.start(t), o.stop(t + .27);
            } catch {}
        },
        sfxUpgrade: function() {
            let e = n.ensure();
            if (e && e.state === `running`) try {
                let t = e.currentTime;
                [ 392, 493.88, 587.33 ].forEach((r, i) => {
                    let a = t + i * .065, o = e.createOscillator(), s = e.createGain();
                    o.type = `sine`, o.frequency.setValueAtTime(r, a), s.gain.setValueAtTime(1e-4, a),
                    s.gain.linearRampToValueAtTime(.042, a + .015), s.gain.exponentialRampToValueAtTime(1e-4, a + .2),
                    o.connect(s), s.connect(e.destination), n.disconnectChain(o, s), o.start(a), o.stop(a + .22);
                });
            } catch {}
        },
        sfxArrow: function() {
            let e = n.ensure();
            if (e && e.state === `running`) try {
                let t = e.currentTime, r = e.createOscillator(), i = e.createGain();
                r.type = `sine`, r.frequency.setValueAtTime(280, t), r.frequency.exponentialRampToValueAtTime(520, t + .14),
                i.gain.setValueAtTime(1e-4, t), i.gain.linearRampToValueAtTime(.04, t + .016), i.gain.exponentialRampToValueAtTime(1e-4, t + .16),
                r.connect(i), i.connect(e.destination), n.disconnectChain(r, i), r.start(t), r.stop(t + .17);
            } catch {}
        },
        sfxEnd: function(e) {
            let t = n.ensure();
            if (t && t.state === `running`) try {
                let r = t.currentTime;
                (e >= 5 ? [ 392, 493.88, 587.33, 783.99 ] : e >= 1 ? [ 392, 493.88 ] : [ 210, 175 ]).forEach((i, a) => {
                    let o = r + a * .07, s = t.createOscillator(), c = t.createGain();
                    s.type = `sine`, s.frequency.setValueAtTime(i, o), c.gain.setValueAtTime(1e-4, o),
                    c.gain.linearRampToValueAtTime(e >= 5 ? .048 : .036, o + .015), c.gain.exponentialRampToValueAtTime(1e-4, o + .22),
                    s.connect(c), c.connect(t.destination), n.disconnectChain(s, c), s.start(o), s.stop(o + .24);
                });
            } catch {}
        }
    };
}({
    isActive: () => W.phase === `spinning` || W.phase === `falling`,
    isBlocked: () => h()
}), K = te(H.toastEl), q = b({
    el: V(`splash`),
    textEl: V(`splashText`),
    retryEl: V(`splashRetry`)
}), Y = function({dom: e, state: t, sound: n, isWalletOpen: i = () => !1, onReelLanded: a = () => {}}) {
    let o = e.canvas.getContext(`2d`, {
        alpha: !1
    }) || e.canvas.getContext(`2d`), s = ae([ e.balanceEl, e.sMult, e.sPay ]), l = 360, u = 480, p = 1, m = 44, g = 20, _ = null, te = `400 14px 'Russo One', sans-serif`, ne = `400 18px 'Russo One', sans-serif`, v = null, y = null, b = 0, x = 0, re = 0, ie = 0, C = Object.create(null), T = [], E = ``, se = ``, k = 0;
    function ce(n = 1e3) {
        let r = t.balUI;
        r.anim && (r.anim.cancel(), r.anim = null);
        let i = r.shown, a = t.balance;
        i === a || document.hidden || w() ? (r.shown = a, s.reset(e.balanceEl), s.roll(e.balanceEl, t.fmt(t.balance))) : (S(e.balanceBox, a > i ? `up` : `down`, [ `up`, `down` ]),
        r.anim = oe({
            el: e.balanceEl,
            from: i,
            to: a,
            duration: n,
            format: e => t.fmt(e),
            odometer: s,
            onTick: e => {
                r.shown = e;
            },
            onDone: () => {
                r.anim = null, r.shown = a;
            }
        }));
    }
    function A() {
        let n = d(t.balance, {
            minBet: D.minBet,
            maxBet: D.maxBet
        }), r = n.join(`|`), i = c();
        (r !== E || i !== se) && (E = r, se = i, e.chipsEl.replaceChildren(...n.map(e => {
            let n = document.createElement(`button`);
            return n.type = `button`, n.className = `chip`, n.dataset.value = e, n.innerHTML = `<span class="chip-t">` + t.fmtChip(e) + `</span><span class="chip-star">` + i + `</span>`,
            n;
        })));
        let a = t.parseBet(e.betInput.value);
        for (let t of e.chipsEl.children) t.classList.toggle(`active`, Number(t.dataset.value) === a);
    }
    function j() {
        let n = `stats`, r, i, a, o, c = `Выплата`;
        if (t.phase === `falling` && t.activeSim) {
            let e = t.activeSim.totalMult, s = Math.min(Math.floor(t.activeBet * t.activeSim.totalMultX100 / 100), D.maxWinUnits);
            n = `stats` + (e >= 5 ? ` jackpot` : e >= 1 ? ` win` : ``), r = `Текущий раунд`,
            i = t.activeSim.maxRowReached + `м`, a = t.fmtMult(e), o = t.fmt(s);
        } else if (t.phase === `spinning` || t.phase === `requesting`) n = `stats`, r = `Выбор кирки…`,
        i = `0м`, o = a = `0.00`; else if (t.lastResult) {
            let e = t.lastResult.payout >= t.lastResult.bet && t.lastResult.payout > 0;
            n = `stats ` + (t.lastResult.mult >= 5 ? `jackpot` : e ? `win` : `lose`), r = t.lastResult.miss ? `Промах (Крест)` : `Итог раунда`,
            i = t.lastResult.depth + `м`, a = t.fmtMult(t.lastResult.mult), c = e ? `Выигрыш` : `Выплата`,
            o = (e ? `+` : ``) + t.fmt(t.lastResult.payout);
        } else {
            let n = t.parseBet(e.betInput.value);
            r = `Макс. выигрыш`, i = `Max`, a = t.fmtMult(D.maxWinMult), o = t.fmt(Math.min(Math.floor(n * D.maxWinMult), D.maxWinUnits));
        }
        e.statsEl.className !== n && (e.statsEl.className = n), e.sTitle.textContent !== r && (e.sTitle.textContent = r),
        e.sDepth.textContent !== i && (e.sDepth.textContent = i), e.sPayLbl.textContent !== c && (e.sPayLbl.textContent = c),
        f(e.sMult, a), f(e.sPay, o), s.syncStep(e.sMult), s.syncStep(e.sPay), s.roll(e.sMult, a),
        s.roll(e.sPay, o);
    }
    function M() {
        let n = t.pillState;
        if (t.phase === `falling` && t.activeSim) {
            let r = t.activeSim.pickaxe, i = D.pickaxes[r.key];
            if (n.active || (n.active = !0, e.pickPill.classList.remove(`is-idle`)), n.key !== r.key) {
                n.key = r.key;
                let t = `pick_` + r.key, a = L(t) || ue[t];
                a ? e.pickIco.replaceChildren(a) : e.pickIco.textContent = `⛏️`, e.pickName.textContent = i.name,
                e.pickName.style.color = i.color;
            }
            if (n.hp !== r.hp || n.maxHp !== r.maxHp) {
                n.hp = r.hp, n.maxHp = r.maxHp, e.pickHp.textContent = `${r.hp}/${r.maxHp} HP`;
                let t = O(r.hp / Math.max(1, r.maxHp) * 100, 0, 100);
                e.hpFill.style.transform = `scaleX(` + t / 100 + `)`, e.hpFill.style.background = t > 50 ? `linear-gradient(90deg,#39ff88,#38e8ff)` : t > 25 ? `linear-gradient(90deg,#ffc83d,#ff8a47)` : `linear-gradient(90deg,#ff3b5c,#ff7088)`;
            }
            let a = r.bigTimer > 0 ? r.bigTimer.toFixed(1) + `s` : ``;
            n.bigTxt !== a && (n.bigTxt = a, a ? (e.bigBadge.classList.remove(`hidden`), e.bigTime.textContent = a) : e.bigBadge.classList.add(`hidden`));
        } else n.active && (n.active = !1, n.bigTxt = ``, e.pickPill.classList.add(`is-idle`),
        e.bigBadge.classList.add(`hidden`));
    }
    function F() {
        let n = t.parseBet(e.betInput.value), r = t.phase !== `idle`;
        e.app.classList.toggle(`playing`, r), e.mainBtn.classList.remove(`poor`, `wait`),
        t.phase === `requesting` || t.phase === `spinning` ? (e.mainBtn.classList.add(`wait`),
        e.mainBtn.disabled = !0, e.mainBtn.textContent = `Крутим слот…`) : t.phase === `falling` ? (e.mainBtn.classList.add(`wait`),
        e.mainBtn.disabled = !0, e.mainBtn.textContent = `Кирка в шахте…`) : n >= D.minBet && n <= t.balance && n <= D.maxBet ? (e.mainBtn.disabled = !1,
        e.mainBtn.textContent = t.isPityReadyForBet(n) ? `Кинуть (Гарант!)` : `Кинуть кирку`) : (e.mainBtn.classList.add(`poor`),
        e.mainBtn.disabled = !1, e.mainBtn.textContent = t.balance < D.minBet ? `К заданиям` : `Кинуть кирку`);
    }
    function I(e, t) {
        let n = o.createLinearGradient(0, 0, 0, u);
        return n.addColorStop(0, e), n.addColorStop(1, t), n;
    }
    function de() {
        if (m <= 0) return;
        let e = Math.max(1, Math.ceil(m * p)), n = e + 2, r = P.length + z.length, i = Math.ceil(r / B), a = B * n, o = i * n;
        v || (v = document.createElement(`canvas`), y = v.getContext(`2d`)), v.width !== a || v.height !== o ? (v.width = a,
        v.height = o) : (y.setTransform(1, 0, 0, 1, 0, 0), y.clearRect(0, 0, a, o)), b = e,
        x = m, re = p, C = Object.create(null), T = Array(z.length);
        let s = b / m, c = y;
        for (let e = 0; e < P.length; e++) {
            let t = P[e], r = L(t);
            if (!r) continue;
            let i = e % B * n + 1, a = Math.floor(e / B) * n + 1;
            c.save(), c.setTransform(1, 0, 0, 1, 0, 0), c.beginPath(), c.rect(i, a, b, b), c.clip(),
            c.setTransform(s, 0, 0, s, i, a), c.imageSmoothingEnabled = !1, c.drawImage(r, 0, 0, m, m),
            c.fillStyle = `rgba(255,255,255,.11)`, c.fillRect(0, 0, m, 1), c.fillRect(0, 0, 1, m),
            c.fillStyle = `rgba(0,0,0,.28)`, c.fillRect(0, m - 1, m, 1), c.fillRect(m - 1, 0, 1, m),
            c.restore(), C[t] = {
                x: i,
                y: a
            };
        }
        let l = m / 16, u = Math.ceil(l * 1.15);
        for (let e = 0; e < z.length; e++) {
            let t = P.length + e, r = t % B * n + 1, i = Math.floor(t / B) * n + 1;
            c.save(), c.setTransform(1, 0, 0, 1, 0, 0), c.beginPath(), c.rect(r, i, b, b), c.clip(),
            c.setTransform(s, 0, 0, s, r, i), c.fillStyle = `rgba(11,12,16,.78)`;
            for (let t = 0; t <= e; t++) {
                let e = z[t];
                for (let t = 0; t < e.length; t++) c.fillRect(Math.floor(e[t][0] * l), Math.floor(e[t][1] * l), u, u);
            }
            c.restore(), T[e] = {
                x: r,
                y: i
            };
        }
        t.tileCacheDirty = !1;
    }
    function et() {
        let n = e.boardEl.getBoundingClientRect(), r = Math.max(200, Math.round(n.width)), i = Math.max(220, Math.round(n.height)), a = Math.min(window.devicePixelRatio || 1, 2), s = D.shaft.cols, c = Math.round(r * a), d = Math.round(i * a);
        if (r === l && i === u && a === p && ie === s && e.canvas.width === c && e.canvas.height === d && _) return;
        l = r, u = i, p = a, ie = s, e.canvas.width = c, e.canvas.height = d, o.setTransform(p, 0, 0, p, 0, 0);
        let f = Math.max(14, Math.min(34, l * .06));
        m = Math.floor((l - f * 2) / s), g = Math.floor((l - m * s) / 2), _ = [ I(`#1b1c20`, `#16171b`), I(`#1b1c20`, `#141519`), I(`#1b1a1f`, `#1d1418`) ],
        te = `400 ${Math.max(12, Math.floor(m * .33))}px 'Russo One', sans-serif`, ne = `400 ${Math.max(15, Math.floor(m * .42))}px 'Russo One', sans-serif`,
        (m !== x || p !== re) && (t.tileCacheDirty = !0), t.fullFrameNeeded = !0, Z();
    }
    function V(e) {
        return g + e * m;
    }
    function H(e) {
        return (e - t.camY) * m;
    }
    function U(e, t, n, r, i, a = 0) {
        let o = D.pickaxes[t] || D.pickaxes.wood;
        e.save(), e.translate(n, r), e.rotate(a);
        let s = L(`pick_` + t);
        if (s) {
            let t = i * 2.34;
            e.imageSmoothingEnabled = !0, e.imageSmoothingQuality = `high`, e.drawImage(s, -t / 2, -t / 2, t, t),
            e.restore();
            return;
        }
        let c = i * 1.08;
        e.strokeStyle = `#4e2f16`, e.lineWidth = Math.max(4, c * .24), e.lineCap = `round`,
        e.beginPath(), e.moveTo(-c * .68, c * .68), e.lineTo(c * .36, -c * .36), e.stroke(),
        e.fillStyle = o.color, e.beginPath(), e.arc(c * .2, -c * .2, c * .42, 0, Math.PI * 2),
        e.fill(), e.restore();
    }
    function W(e, t, n, r) {
        e.save(), e.translate(t, n), e.strokeStyle = `#e6192e`, e.lineWidth = Math.max(7, r * .42),
        e.lineCap = `butt`;
        let i = r * .62;
        e.beginPath(), e.moveTo(-i, -i), e.lineTo(i, i), e.moveTo(i, -i), e.lineTo(-i, i),
        e.stroke(), e.restore();
    }
    function G(e, t, n) {
        let r = e.tex || (e.kind === `ore` ? `ore_` + e.oreKey : e.kind === `normal` ? e.row === 0 ? `grass` : e.layerId : e.kind), i = C[r];
        if (i && v) o.drawImage(v, i.x, i.y, b, b, t, n, m, m); else {
            let i = L(r);
            if (i) o.drawImage(i, t, n, m, m); else {
                let r = R[e.layerId] || D.layers[0];
                o.fillStyle = r.fill, o.fillRect(t, n, m, m);
            }
            o.fillStyle = `rgba(255,255,255,.11)`, o.fillRect(t, n, m, 1), o.fillRect(t, n, 1, m),
            o.fillStyle = `rgba(0,0,0,.28)`, o.fillRect(t, n + m - 1, m, 1), o.fillRect(t + m - 1, n, 1, m);
        }
        if (e.hp < e.maxHp) {
            let r = 1 - e.hp / e.maxHp, i = Math.min(3, Math.max(0, Math.ceil(r * 4) - 1)), a = T[i];
            a && v && o.drawImage(v, a.x, a.y, b, b, t, n, m, m);
        }
        e.hitFlash > 0 && (o.fillStyle = `#fff`, o.globalAlpha = e.hitFlash * .42, o.fillRect(t, n, m, m),
        o.globalAlpha = 1);
    }
    function K() {
        let e = (0 - t.camY) * m, n = Math.max(56, Math.min(78, m * 1.48)), r = e - n * .65 - Math.max(12, m * .28);
        return !(r + n < -20 || r - n > u + 20);
    }
    function q(e) {
        let n = D.shaft.cols * m, r = H(0), i = Math.max(56, Math.min(78, m * 1.48)), a = g + n / 2, s = r - i * .65 - Math.max(12, m * .28);
        if (s + i < -20 || s - i > u + 20) return;
        let c = t.reel, l = c.missFlash > 0, d = i * .66, f = i * .42;
        o.save(), o.fillStyle = l ? `#e6192e` : `#ffc83d`;
        let p = d + 4;
        o.beginPath(), o.moveTo(a - p - 9, s - 6), o.lineTo(a - p, s), o.lineTo(a - p - 9, s + 6),
        o.closePath(), o.fill(), o.beginPath(), o.moveTo(a + p + 9, s - 6), o.lineTo(a + p, s),
        o.lineTo(a + p + 9, s + 6), o.closePath(), o.fill();
        let h = i * 1.05;
        if (c.active && c.strip.length > 0) {
            let e = Math.floor(c.pos), t = c.pos - e;
            for (let n = -1; n <= 1; n++) {
                let r = O(e + n, 0, c.strip.length - 1), i = c.strip[r], l = n - t, u = O(1 - Math.abs(l) * 1.15, 0, 1);
                if (u <= .02) continue;
                let d = s + l * h, p = .78 + .22 * u;
                o.save(), o.globalAlpha = u, i === `cross` ? W(o, a, d, f * p) : U(o, i, a, d, f * p, 0),
                o.restore();
            }
        } else {
            let n = c.missFlash > 0 ? `cross` : t.activeSim ? t.activeSim.pickaxe.key : le[1 + Math.floor(e / 1400) % 4], r = w(), i = r ? 0 : Math.sin(e * .004) * 2.5, l = r ? 0 : Math.sin(e * .003) * .12;
            n === `cross` ? W(o, a, s, f) : U(o, n, a, s + i, f, l);
        }
        o.restore();
    }
    function J(e) {
        let t = H(0), n = Math.max(0, Math.floor(t) - 1);
        n <= 0 || (o.save(), o.beginPath(), o.rect(0, 0, l, n), o.clip(), o.fillStyle = _ ? _[0] : `#1b1c20`,
        o.fillRect(0, 0, l, n), q(e), o.restore());
    }
    function Y(e) {
        let n = t.activeSim || t.previewSim;
        if (!n) return;
        t.tileCacheDirty && de();
        let r = D.shaft.cols, i = r * m, a = O(t.camY / 55, 0, 1);
        o.fillStyle = _ ? _[a > .7 ? 2 : +(a > .6)] : `#1b1c20`, o.fillRect(0, 0, l, u);
        let s = 0, c = 0;
        t.shakeAmt > .005 && (s = (Math.random() - .5) * t.shakeAmt * m, c = (Math.random() - .5) * t.shakeAmt * m),
        o.save(), o.translate(s, c);
        let d = Math.max(0, H(0));
        o.fillStyle = `rgba(8,9,12,.58)`, o.fillRect(g, d, i, u - d + 40), o.strokeStyle = `rgba(255,255,255,.08)`,
        o.lineWidth = 2, o.beginPath(), o.moveTo(g - 1, d), o.lineTo(g - 1, u + 20), o.moveTo(g + i + 1, d),
        o.lineTo(g + i + 1, u + 20), o.stroke();
        let f = Math.max(0, Math.floor(t.camY) - 1), p = Math.min(n.rows.length - 1, Math.ceil(t.camY + u / m) + 2);
        if (g >= 26) {
            o.fillStyle = `rgba(255,255,255,.24)`, o.font = `600 10px 'Russo One', sans-serif`,
            o.textAlign = `right`, o.textBaseline = `middle`;
            for (let e = Math.max(5, Math.ceil(f / 5) * 5); e <= p; e += 5) o.fillText(e + `м`, g - 6, H(e + .5));
        }
        q(e), o.imageSmoothingEnabled = !1;
        for (let e = f; e <= p; e++) {
            let t = n.rows[e];
            if (!t) continue;
            let i = Math.floor(H(e));
            for (let e = 0; e < r; e++) {
                let n = t[e];
                n && G(n, g + e * m, i);
            }
        }
        if (t.phase === `falling` && t.activeSim && !t.activeSim.done) {
            let e = t.activeSim.pickaxe;
            U(o, e.key, V(e.x), H(e.y), e.radius * m, e.rot);
        }
        if (t.shockwaves.length > 0) {
            for (let e = 0; e < t.shockwaves.length; e++) {
                let n = t.shockwaves[e];
                if (n.delay > 0) continue;
                let r = 1 - n.life / n.maxLife, i = (n.r + (n.maxR - n.r) * r) * m;
                o.strokeStyle = n.color, o.globalAlpha = Math.max(0, (1 - r) * .85), o.lineWidth = Math.max(2, (1 - r) * 8),
                o.beginPath(), o.arc(V(n.x), H(n.y), i, 0, Math.PI * 2), o.stroke();
            }
            o.globalAlpha = 1;
        }
        if (t.particles.length > 0) {
            for (let e = 0; e < t.particles.length; e++) {
                let n = t.particles[e];
                o.fillStyle = n.color, o.globalAlpha = O(n.life / n.maxLife, 0, 1);
                let r = n.size * m;
                o.fillRect(V(n.x) - r / 2, H(n.y) - r / 2, r, r);
            }
            o.globalAlpha = 1;
        }
        if (t.shatterPieces.length > 0) for (let e = 0; e < t.shatterPieces.length; e++) {
            let n = t.shatterPieces[e];
            o.save(), o.translate(V(n.x), H(n.y)), o.rotate(n.rot), o.fillStyle = n.color, o.globalAlpha = O(n.life / n.maxLife, 0, 1);
            let r = n.size * m;
            o.fillRect(-r / 2, -r / 2, r, r * .7), o.restore();
        }
        if (t.floatTexts.length > 0) {
            o.textAlign = `center`, o.textBaseline = `middle`, o.lineWidth = 4, o.strokeStyle = `rgba(17,18,22,.9)`;
            let e = null;
            for (let n = 0; n < t.floatTexts.length; n++) {
                let r = t.floatTexts[n], i = O(r.life / r.maxLife * 1.4, 0, 1);
                e !== r.big && (e = r.big, o.font = r.big ? ne : te), o.globalAlpha = i;
                let a = V(r.x), s = H(r.y);
                o.strokeText(r.text, a, s), o.fillStyle = r.color, o.fillText(r.text, a, s);
            }
            o.globalAlpha = 1;
        }
        o.restore(), t.fullFrameNeeded = t.tileCacheDirty, t.lastRenderedCamY = t.camY,
        t.lastIdleDrawAt = e;
    }
    function tt() {
        return t.particles.length > 0 || t.shatterPieces.length > 0 || t.shockwaves.length > 0 || t.floatTexts.length > 0 || t.flashingBlocks.length > 0 || t.shakeAmt > .005 || t.reel.missFlash > 0 || t.tileCacheDirty;
    }
    function X() {
        return (t.phase === `idle` || t.phase === `requesting`) && !tt();
    }
    function nt() {
        return document.hidden || h() || i() ? !1 : t.phase === `spinning` || t.phase === `falling` || tt() || t.fullFrameNeeded ? !0 : !(!K() || (t.phase === `idle` || t.phase === `requesting`) && w());
    }
    function Z() {
        t.rafId || document.hidden || h() || i() || (t.previewSim || t.activeSim) && (t.fullFrameNeeded || !X() || !w() && K()) && (t.rafId = requestAnimationFrame(Q));
    }
    function Q(e) {
        if (t.rafId = 0, document.hidden || h() || i()) {
            t.lastFrameTs = 0;
            return;
        }
        if ((t.phase !== `idle` && t.phase !== `requesting` || tt() || t.camY !== t.lastRenderedCamY) && (t.fullFrameNeeded = !0),
        !t.fullFrameNeeded && X()) {
            if (t.lastFrameTs = 0, i() || w() || !K()) return;
            (!t.lastIdleDrawAt || e - t.lastIdleDrawAt >= 30) && (t.lastIdleDrawAt = e, J(e)),
            nt() && (t.rafId = requestAnimationFrame(Q));
            return;
        }
        let r = t.lastFrameTs ? Math.min(.05, (e - t.lastFrameTs) / 1e3) : 0;
        if (t.lastFrameTs = e, t.shakeAmt > 0 && (t.shakeAmt = Math.max(0, t.shakeAmt - r * 1.6)),
        t.reel.missFlash > 0 && (t.reel.missFlash = Math.max(0, t.reel.missFlash - r * 1.2)),
        t.flashingBlocks.length > 0) for (let e = t.flashingBlocks.length - 1; e >= 0; e--) {
            let n = t.flashingBlocks[e];
            n.hitFlash = Math.max(0, n.hitFlash - r * 8.4), n.hitFlash <= 0 && (t.flashingBlocks[e] = t.flashingBlocks[t.flashingBlocks.length - 1],
            t.flashingBlocks.pop());
        }
        if (t.phase === `spinning` && t.reel.active) {
            let e = t.reel;
            e.elapsed += r;
            let i = O(e.elapsed / e.duration, 0, 1);
            e.pos = function(e) {
                return 1 - (1 - e) ** 3;
            }(i) * e.targetIdx;
            let o = Math.floor(e.pos);
            if (o !== e.lastTickIdx && (e.lastTickIdx = o, n.sfxTick()), i >= 1) {
                e.revealHold += r;
                let n = t.speedMult >= 3 ? .14 : .28;
                e.revealHold >= n && a();
            }
        }
        if (t.phase === `falling` && t.activeSim && !t.activeSim.done) {
            let e = D.shaft.fixedDt;
            t.simAcc += r * t.speedMult;
            let n = 8 * t.speedMult, i = 0;
            for (;t.simAcc >= e && i < n && !t.activeSim.done; ) t.activeSim.step(), t.simAcc -= e,
            i++;
            let a = Math.max(N, t.activeSim.pickaxe.y - u / m * .34);
            t.camY += (a - t.camY) * Math.min(1, r * 9 * Math.max(1, t.speedMult * .65)), t.phase === `falling` && t.activeSim && !t.activeSim.done && (M(),
            t.activeSim.totalMultX100 !== t.lastFallMult || t.activeSim.maxRowReached !== t.lastFallDepth) && (t.lastFallMult = t.activeSim.totalMultX100,
            t.lastFallDepth = t.activeSim.maxRowReached, j());
        }
        for (let e = t.particles.length - 1; e >= 0; e--) {
            let n = t.particles[e];
            n.life -= r, n.life <= 0 ? (t.particles[e] = t.particles[t.particles.length - 1],
            t.particles.pop()) : (n.vy += 16 * r, n.x += n.vx * r, n.y += n.vy * r);
        }
        for (let e = t.shatterPieces.length - 1; e >= 0; e--) {
            let n = t.shatterPieces[e];
            n.life -= r, n.life <= 0 ? (t.shatterPieces[e] = t.shatterPieces[t.shatterPieces.length - 1],
            t.shatterPieces.pop()) : (n.vy += 18 * r, n.x += n.vx * r, n.y += n.vy * r, n.rot += n.vrot * r);
        }
        for (let e = t.shockwaves.length - 1; e >= 0; e--) {
            let n = t.shockwaves[e];
            n.delay > 0 ? n.delay -= r : (n.life -= r, n.life <= 0 && t.shockwaves.splice(e, 1));
        }
        for (let e = t.floatTexts.length - 1; e >= 0; e--) {
            let n = t.floatTexts[e];
            n.life -= r, n.life <= 0 ? t.floatTexts.splice(e, 1) : n.y -= 1.35 * r;
        }
        Y(e), nt() ? t.rafId = requestAnimationFrame(Q) : t.lastFrameTs = 0;
    }
    let rt = () => ee?.viewportStableHeight || window.visualViewport?.height || window.innerHeight;
    function it() {
        clearTimeout(k);
        let t = document.documentElement.clientWidth, n = Math.round(rt()), r = t >= 860 && n >= 580;
        e.app.style.setProperty(`--vh`, n + `px`), e.app.classList.toggle(`desk`, r);
        let i = getComputedStyle(e.app), a = t - parseFloat(i.paddingLeft) - parseFloat(i.paddingRight), o = n - parseFloat(i.paddingTop) - parseFloat(i.paddingBottom), c = parseFloat(getComputedStyle(e.gameEl).rowGap) || 0, l = r ? 0 : parseFloat(getComputedStyle(e.mainBtn).marginBottom) || 0;
        r ? e.gameEl.style.removeProperty(`--gw`) : e.gameEl.style.setProperty(`--gw`, a + `px`);
        let u = r ? 0 : e.fitParts.reduce((e, t) => e + t.offsetHeight, 0), d, f, p = 0;
        if (r) d = Math.min(o, a - 328 - c, 760), f = d = Math.floor(Math.max(Math.min(d, a, o), 240)); else {
            p = u + l + c * 4, d = Math.floor(a);
            let e = Math.min(a, 270), t = Math.round(a * 1.32);
            f = Math.floor(Math.max(Math.min(t, o - p), e));
        }
        e.app.style.setProperty(`--bs`, d + `px`), e.app.style.setProperty(`--bh`, f + `px`),
        e.app.classList.toggle(`over`, !r && p + f > o + 1), s.sync(), et();
    }
    function $() {
        clearTimeout(k), k = setTimeout(it, 80);
    }
    return {
        setBalance: function(n, r = !1, i = !1) {
            let a = t.balance;
            t.balance = Math.max(0, Math.floor(Number(n) || 0));
            let o = t.balUI;
            i ? o.hold = !0 : (clearTimeout(o.safety), o.session++, o.anim && (o.anim.cancel(),
            o.anim = null), o.hold = !1, o.shown = t.balance, s.roll(e.balanceEl, t.fmt(t.balance)),
            !r && t.balance !== a && S(e.balanceBox, t.balance > a ? `up` : `down`, [ `up`, `down` ])),
            A(), F();
        },
        flushBalanceReceive: function() {
            let n = t.balUI;
            clearTimeout(n.safety), n.session++, n.anim && (n.anim.cancel(), n.anim = null),
            (n.hold || n.shown !== t.balance) && (n.hold = !1, n.shown = t.balance, s.reset(e.balanceEl),
            s.roll(e.balanceEl, t.fmt(t.balance)));
        },
        payoutToBalance: function(n = 12) {
            let i = t.balUI;
            clearTimeout(i.safety);
            let a = ++i.session, o = !1, s = () => {
                o || a !== i.session || (o = !0, clearTimeout(i.safety), i.hold = !1, ce(1e3));
            };
            i.safety = setTimeout(s, 2200);
            let l = e.balanceBox.querySelector(`.js-star`) || e.balanceBox, u = e.boardEl.getBoundingClientRect();
            r(e.boardEl, l, {
                count: n,
                starHTML: c(),
                size: 26,
                duration: 700,
                stagger: 45,
                steps: 14,
                spreadX: u.width * .3,
                spreadY: u.height * .25,
                lowEnd: !1,
                maxActive: 60,
                onFirstHit: s
            });
        },
        renderChips: A,
        invalidateChips: function() {
            E = ``;
        },
        renderPity: function() {
            let n = D.pityMissLimit;
            e.pityDots.children.length !== n && e.pityDots.replaceChildren(...Array.from({
                length: n
            }, () => {
                let e = document.createElement(`span`);
                return e.className = `pity-dot`, e;
            }));
            let r = t.parseBet(e.betInput.value), i = t.isPityReadyForBet(r), a = t.missStreak >= n && t.pityMaxBet > 0 && r > t.pityMaxBet;
            e.pityBox.classList.toggle(`ready`, i);
            for (let r = 0; r < n; r++) e.pityDots.children[r].classList.toggle(`on`, r < t.missStreak);
            e.pityTxt.textContent = i ? `100%` : `${t.missStreak}/${n}`, e.pityHint.textContent = i ? `кирка!` : a ? `до ${t.fmtBet(t.pityMaxBet)} m¢` : `промахи`;
        },
        renderStats: j,
        syncPickPill: M,
        syncMainBtn: F,
        pushHistory: function(n, r) {
            let i = document.createElement(`div`), a = `t-low`;
            for (r ? a = `t-miss` : n >= 25 ? a = `t-jackpot` : n >= 8 ? a = `t-hot` : n >= 3 ? a = `t-gold` : n >= 1 && (a = `t-mid`),
            i.className = `hist-pill ` + a, i.textContent = r ? `✕ 0×` : t.fmtMult(n) + `×`,
            e.historyEl.prepend(i); e.historyEl.children.length > 6; ) e.historyEl.lastElementChild.remove();
        },
        showResultBanner: function(n, r, i) {
            e.resultBanner.className = `result-banner show ` + (i || r < t.activeBet ? `lose` : n >= 5 ? `jackpot` : `win`),
            e.resMult.textContent = i ? `ПРОМАХ ✕` : t.fmtMult(n) + `×`, e.resPay.textContent = i ? `0.00` : `+` + t.fmt(r),
            clearTimeout(t.endBannerTimer), t.endBannerTimer = setTimeout(() => e.resultBanner.classList.remove(`show`), 2600);
        },
        spawnBlockParticles: function(e, n) {
            let r = Math.min(n, 180 - t.particles.length);
            if (r <= 0) return;
            let i = `#7c5338`;
            i = e.kind === `ore` ? D.ores[e.oreKey]?.color || `#ffc83d` : e.kind === `tnt` ? `#e53935` : e.kind === `arrow` ? `#ffc83d` : e.kind === `workbench` ? `#c88d48` : e.tex === `grass` ? `#5db846` : e.tex === `dirt` ? `#8c5d3c` : e.tex === `stone` ? `#8f9399` : e.tex === `gravel` ? `#8f8885` : e.tex === `deepslate` ? `#52555e` : e.tex === `obsidian` ? `#522987` : e.tex === `magma` ? `#ff7b24` : R[e.layerId]?.top || `#7c8194`;
            for (let n = 0; n < r; n++) {
                let n = Math.random() * Math.PI * 2, r = 1.2 + Math.random() * 3.8;
                t.particles.push({
                    x: e.col + .25 + Math.random() * .5,
                    y: e.row + .25 + Math.random() * .5,
                    vx: Math.cos(n) * r,
                    vy: Math.sin(n) * r - 1.8,
                    size: .08 + Math.random() * .11,
                    color: i,
                    life: .35 + Math.random() * .3,
                    maxLife: .65
                });
            }
        },
        markActive: function(e = !0) {
            t.lastActiveAt = performance.now(), e && t.booted && !document.hidden && !h() && !i() && Z();
        },
        ensureLoop: Z,
        stopLoop: function() {
            t.rafId && (cancelAnimationFrame(t.rafId), t.rafId = 0), t.lastFrameTs = 0;
        },
        fit: it,
        scheduleFit: $,
        setupResizeHandling: function() {
            window.addEventListener(`resize`, $), window.addEventListener(`orientationchange`, $),
            typeof ResizeObserver == `function` && new ResizeObserver($).observe(document.documentElement),
            ee?.onEvent?.(`viewportChanged`, $);
        },
        flushOdometer: () => s.flush()
    };
}({
    dom: H,
    state: W,
    sound: G,

    onReelLanded: function() {
        let e = W.activeRound;
        if (!e || W.reel.outcome === `cross`) {
            W.missStreak = O(e ? Number(e.miss_streak) : W.missStreak + 1, 0, D.pityMissLimit),
            W.pityMaxBet = W.missStreak > 0 && e ? Math.max(0, Math.floor(Number(e.pity_max_bet) || 0)) : 0,
            Y.renderPity(), W.reel.missFlash = 1, W.shakeAmt = .28, G.sfxMiss(), o(`heavy`),
            W.floatTexts.push({
                x: D.shaft.cols * .5,
                y: -1.3,
                text: `ПРОМАХ ✕`,
                color: `#ff3b5c`,
                life: 1,
                maxLife: 1,
                big: !0
            }), W.lastResult = {
                bet: W.activeBet,
                mult: 0,
                payout: 0,
                depth: 0,
                miss: !0
            }, Y.pushHistory(0, !0), Y.showResultBanner(0, 0, !0), Y.setBalance(W.serverBalance, !0),
            W.activeRound = null, W.phase = `idle`, W.reel.active = !1, W.lastActiveAt = performance.now(),
            W.fullFrameNeeded = !0, Y.syncMainBtn(), Y.syncPickPill(), Y.renderStats();
            return;
        }
        W.missStreak = O(Number(e.miss_streak) || 0, 0, D.pityMissLimit), W.pityMaxBet = W.missStreak > 0 ? Math.max(0, Math.floor(Number(e.pity_max_bet) || 0)) : 0,
        Y.renderPity();
        let t = D.pickaxes[W.reel.outcome];
        G.sfxPickaxeDrop(t.tier), o(`medium`), W.lastFallMult = -1, W.lastFallDepth = -1,
        W.activeSim = W.previewSim, W.activeSim.hooks = {
            onBlockHit(e) {
                W.flashingBlocks.indexOf(e) === -1 && W.flashingBlocks.push(e), G.sfxBlockHit(!1, e.kind === `ore`, e.mult, e.tex || e.layerId),
                Y.spawnBlockParticles(e, 5), W.shakeAmt = Math.max(W.shakeAmt, .06);
            },
            onBlockBreak(e, t) {
                t || G.sfxBlockHit(!0, e.kind === `ore`, e.mult, e.tex || e.layerId), Y.spawnBlockParticles(e, t ? 7 : 10),
                t || (W.shakeAmt = Math.max(W.shakeAmt, e.kind === `ore` ? .11 : .07));
            },
            onOre(e, t, n, r) {
                let i = D.ores[r];
                W.floatTexts.push({
                    x: e + .5,
                    y: t + .3,
                    text: `+${n.toFixed(2)}×`,
                    color: i?.color || `#ffc83d`,
                    life: 1.05,
                    maxLife: 1.05,
                    big: n >= .8
                });
            },
            onExplosion(e, t, n, r) {
                G.sfxBoom(r), o(`heavy`), W.shakeAmt = Math.max(W.shakeAmt, .34), W.shockwaves.push({
                    x: e + .5,
                    y: t + .5,
                    r: .2,
                    maxR: n + .55,
                    life: .42,
                    maxLife: .42,
                    color: `#ff6b3d`,
                    delay: r * .05
                });
                let i = Math.min(20, 180 - W.particles.length);
                for (let n = 0; n < i; n++) {
                    let n = Math.random() * Math.PI * 2, r = 2.5 + Math.random() * 6.5;
                    W.particles.push({
                        x: e + .5,
                        y: t + .5,
                        vx: Math.cos(n) * r,
                        vy: Math.sin(n) * r - 1.5,
                        size: .12 + Math.random() * .18,
                        color: Math.random() < .45 ? `#ffc83d` : Math.random() < .7 ? `#ff513b` : `#fff2c2`,
                        life: .45 + Math.random() * .35,
                        maxLife: .8
                    });
                }
                W.floatTexts.push({
                    x: e + .5,
                    y: t + .2,
                    text: r > 0 ? `ЦЕПНОЙ БУМ!` : `БУМ!`,
                    color: `#ff8a47`,
                    life: .9,
                    maxLife: .9,
                    big: !0
                });
            },
            onArrow(e, t) {
                G.sfxArrow(), o(`medium`), W.shockwaves.push({
                    x: e + .5,
                    y: t + .5,
                    r: .15,
                    maxR: 1.8,
                    life: .35,
                    maxLife: .35,
                    color: `#a864ff`,
                    delay: 0
                }), W.floatTexts.push({
                    x: e + .5,
                    y: t + .2,
                    text: `▲▲ РАЗМЕР+`,
                    color: `#d4a6ff`,
                    life: 1.05,
                    maxLife: 1.05,
                    big: !0
                });
            },
            onWorkbench(e, t, n) {
                let r = D.pickaxes[n];
                G.sfxUpgrade(), o(`heavy`), W.shakeAmt = Math.max(W.shakeAmt, .24), W.shockwaves.push({
                    x: e + .5,
                    y: t + .5,
                    r: .2,
                    maxR: 2.4,
                    life: .48,
                    maxLife: .48,
                    color: `#ffc83d`,
                    delay: 0
                }), W.floatTexts.push({
                    x: e + .5,
                    y: t + .1,
                    text: `ВЕРСТАК! ${r.name.toUpperCase()}`,
                    color: `#ffc83d`,
                    life: 1.35,
                    maxLife: 1.35,
                    big: !0
                });
            },
            onBreakPickaxe(e) {
                let t = D.pickaxes[e.key];
                W.shakeAmt = Math.max(W.shakeAmt, .26);
                for (let n = 0; n < 18; n++) {
                    let r = Math.random() * Math.PI * 2, i = 2 + Math.random() * 5;
                    W.shatterPieces.push({
                        x: e.x,
                        y: e.y,
                        vx: Math.cos(r) * i,
                        vy: Math.sin(r) * i - 2.2,
                        rot: Math.random() * 6.28,
                        vrot: (Math.random() - .5) * 14,
                        size: .1 + Math.random() * .14,
                        color: n % 3 == 0 ? `#a87442` : t.color,
                        life: .85,
                        maxLife: .85
                    });
                }
                ot();
            }
        }, W.phase = `falling`, W.reel.active = !1, Y.syncMainBtn(), Y.syncPickPill(), Y.renderStats();
    }
}), tt = function(e = null) {
    if (F) return I;
    F = !0, I = [];
    for (let t in M) {
        let n = new Image;
        n.alt = ``, n.draggable = !1, n.decoding = `async`, ue[t] = n, I.push(new Promise(r => {
            let i = !1, a = () => {
                i || (i = !0, e?.(t, n), typeof n.decode == `function` ? n.decode().catch(() => {}).finally(r) : r());
            };
            n.onload = a, n.onerror = () => {
                i || (i = !0, r());
            }, n.src = M[t], n.complete && n.naturalWidth > 0 && a();
        }));
    }
    return I;
}(() => {
    W.tileCacheDirty = !0, W.fullFrameNeeded = !0, W.booted && Y.ensureLoop();
}), X = 0, nt = 0;


H.balanceBtn.onclick = () => {
    if (!W.pendingReq) bridge.profile();
};

function Q() {
    const on = G.isSoundOn();
    H.soundBtn.classList.toggle("is-on", on);
    H.soundBtn.textContent = on ? "🔊" : "🔇";
}
Q();
H.soundBtn.addEventListener(`click`, () => {
    G.toggleSound({
        unlock: !0
    }), Q(!0);
});

async function $(e = !1, t = !1) {
    if (!t && (W.phase !== `idle` || W.pendingReq)) return;
    let r = ++nt, i = X;
    try {
        let a = await loadState();
        if (r !== nt || i !== X || !t && (W.phase !== `idle` || W.pendingReq)) return;
        W.serverBalance = Math.max(0, Math.floor(Number(a?.balance) || 0)), W.missStreak = O(Number(a?.miss_streak) || 0, 0, D.pityMissLimit),
        W.pityMaxBet = W.missStreak > 0 ? Math.max(0, Math.floor(Number(a?.pity_max_bet) || 0)) : 0,
        Y.setBalance(W.serverBalance, e), Y.renderPity(), Y.syncMainBtn(), Y.renderStats();
    } catch {}
}

async function at() {
    if (a() || W.phase !== `idle` || W.pendingReq) return;
    if (W.balance < D.minBet) {
        bridge.earn();
        return;
    }
    let e = W.parseBet(H.betInput.value), t;
    if (e < D.minBet || e > D.maxBet) {
        S(H.betBox, `shake`), K(`Ставка от ${W.fmtBet(D.minBet)} до ${W.fmtBet(D.maxBet)} m¢`);
        return;
    }
    if (e > W.balance) {
        S(H.betBox, `shake`), K(`Недостаточно m¢ на балансе`);
        return;
    }
    document.activeElement === H.betInput && H.betInput.blur(), G.ensure(), o(`medium`),
    Y.flushBalanceReceive(), H.resultBanner.classList.remove(`show`),
    X++, W.pendingReq = !0, W.phase = `requesting`, W.activeBet = e, W.lastActiveAt = performance.now(),
    W.fullFrameNeeded = !0, Y.syncMainBtn(), Y.renderStats();
    try {
        t = roundData(normalize(await bridge.play({id:roundId + 1, amount:e, speed:W.speedMult})));
    } catch (e) {
        K(e?.message || `Не удалось начать раунд`), await $(!0, !0),
        W.pendingReq = !1, W.phase = `idle`, Y.syncMainBtn(), Y.renderStats();
        return;
    }
    startRound(t);
}

function startRound(t, elapsed = 0) {
    W.pendingReq = false;
    W.activeBet = t.bet;
    W.activeRound = t;
    W.serverBalance = t.balance;
    Y.setBalance(t.balance_after_bet);
    const {outcome:i, sim} = Shaft.roll(t.seed, t.guaranteed);
    const s = [];
    for (let e = 0; e < 18; e++) s.push(le[Math.floor(Math.random() * le.length)]);
    s[16] = i;
    let c = W.reel;
    c.active = !0, c.outcome = i, c.elapsed = 0, c.duration = W.speedMult >= 3 ? .52 : W.speedMult === 2 ? .72 : 1.02,
    c.strip = s, c.targetIdx = 16, c.pos = 0, c.lastTickIdx = -1, c.revealHold = 0,
    c.missFlash = 0, W.particles = [], W.shockwaves = [], W.floatTexts = [], W.shatterPieces = [],
    W.flashingBlocks = [], W.activeSim = null, W.previewSim = sim || j("wood", k(t.seed + 1 >>> 0), null);
    W.camY = N;
    c.elapsed = elapsed;
    c.revealHold = Math.max(0, elapsed - c.duration);
    W.simAcc = Math.max(0, c.revealHold - (t.speed === 3 ? .14 : .28)) * t.speed;
    W.lastActiveAt = performance.now();
    W.fullFrameNeeded = true;
    W.phase = `spinning`, Y.syncMainBtn(), Y.syncPickPill(), Y.renderStats(), Y.ensureLoop();
}

function ot() {
    let e = W.activeRound, t = e ? Number(e.mult_x100) / 100 : W.activeSim.totalMult, n = e ? Math.max(0, Math.floor(Number(e.payout) || 0)) : 0, r = e ? Number(e.depth ?? W.activeSim.maxRowReached) : W.activeSim.maxRowReached;
    W.lastResult = {
        bet: W.activeBet,
        mult: t,
        payout: n,
        depth: r,
        miss: !1
    }, Y.pushHistory(t, !1), Y.showResultBanner(t, n, !1), n > 0 ? (Y.setBalance(W.serverBalance, !0, !0),
    Y.payoutToBalance(t >= 5 ? 14 : t >= 1 ? 10 : 6)) : Y.setBalance(W.serverBalance, !0),
    G.sfxEnd(t), t >= 3 && o(`heavy`), W.activeRound = null, W.phase = `idle`, W.lastActiveAt = performance.now(),
    W.fullFrameNeeded = !0, Y.syncMainBtn(), Y.syncPickPill(), Y.renderStats();
}


function st() {
    if (!W.pendingReq) bridge.back();
}
function lt(e = !1) {
    document.hidden || h() || (W.lastActiveAt = performance.now(), W.fullFrameNeeded = !0,
    Y.ensureLoop(), e && W.booted && $(!0));
}

H.profileBtn.addEventListener(`click`, st), H.mainBtn.addEventListener(`click`, at),
H.speedSel.addEventListener(`click`, e => {
    let t = e.target.closest(`button[data-speed]`);
    t && (W.speedMult = Number(t.dataset.speed) || 1, H.speedSel.querySelectorAll(`button`).forEach(e => e.classList.toggle(`active`, e === t)),
    o(`light`));
}), H.betInput.addEventListener(`input`, () => {
    let e = H.betInput.value, t = e.replace(/[^\d.,]/g, ``).replace(/,/g, `.`), n = t.indexOf(`.`);
    n !== -1 && (t = t.slice(0, n + 1) + t.slice(n + 1).replace(/\./g, ``));
    let [r = ``, i] = t.split(`.`);
    r = r.slice(0, W.maxBetDigits());
    let a = i === void 0 || W.dec() === 0 ? r : r + `.` + i.slice(0, W.dec());
    a !== e && (H.betInput.value = a), Y.renderChips(), Y.renderPity(), Y.syncMainBtn(),
    W.phase === `idle` && !W.lastResult && Y.renderStats();
}), H.betInput.addEventListener(`blur`, () => {
    let e = W.parseBet(H.betInput.value);
    e > 0 && (H.betInput.value = W.fmtBet(W.clampBet(e)), Y.renderChips(), Y.renderPity(),
    Y.syncMainBtn(), Y.renderStats());
}), H.betInput.addEventListener(`keydown`, e => {
    e.key === `Enter` && (H.betInput.blur(), at());
}), H.halfBtn.addEventListener(`click`, () => {
    if (W.phase !== `idle`) return;
    let e = W.parseBet(H.betInput.value) || D.minBet;
    H.betInput.value = W.fmtBet(Math.max(D.minBet, Math.floor(e / 2))), Y.renderChips(),
    Y.renderPity(), Y.syncMainBtn(), Y.renderStats();
}), H.doubleBtn.addEventListener(`click`, () => {
    if (W.phase !== `idle`) return;
    let e = W.parseBet(H.betInput.value) || D.minBet;
    H.betInput.value = W.fmtBet(W.clampBet(e * 2)), Y.renderChips(), Y.renderPity(),
    Y.syncMainBtn(), Y.renderStats();
}), H.chipsEl.addEventListener(`click`, e => {
    if (W.phase !== `idle`) return;
    let t = e.target.closest(`.chip`);
    t && (H.betInput.value = W.fmtBet(Number(t.dataset.value)), Y.renderChips(), Y.renderPity(),
    Y.syncMainBtn(), Y.renderStats());
}), window.addEventListener(`keydown`, e => {
    e.code !== `Space` || e.repeat || document.activeElement === H.betInput || document.body.classList.contains(`is-booting`) || a() || (e.preventDefault(),
    at());
}), window.addEventListener(`pointerdown`, () => Y.markActive(!0), {
    passive: !0
}), window.addEventListener(`keydown`, () => Y.markActive(!0), {
    passive: !0
}), Y.setupResizeHandling(), se({
    appEl: H.app,
    isBlocked: () => W.pendingReq,
    onNavigateBack: st
}), t({
    onHide() {
        Y.stopLoop(), G.suspendAudio(), Y.flushOdometer();
    },
    onShow({reason: e, persisted: t}) {
        (e !== `pageshow` || t) && lt(!0);
    }
});

var ut = !1;

function dt() {
    ut || (ut = !0, q.hide(), W.lastActiveAt = performance.now(), Q());
}
async function loadInitial() {
    for (;;) try {
        return await loadState();
    } catch (e) {
        await q.fail(e?.message || `Не удалось загрузить данные`);
    }
}

async function nn() {
    q.status(`Загрузка игры…`), Y.setBalance(0, !0), Y.renderPity(), Y.renderStats();
    let e = Promise.race([ document.fonts?.ready || Promise.resolve(), E(800) ]), t = Promise.race([ Promise.all(tt), E(1200) ]);

    const [a] = await Promise.all([loadInitial(), e, t]);
    W.previewSim = j("wood", k(1337), null);
    let o = W.parseBet(H.betInput.value);
    H.betInput.value = W.fmtBet(Math.min(Math.max(o || D.minBet, D.minBet), D.maxBet)),
    X++, W.serverBalance = Math.max(0, Math.floor(Number(a?.balance) || 0)), W.missStreak = O(Number(a?.miss_streak) || 0, 0, D.pityMissLimit),
    W.pityMaxBet = W.missStreak > 0 ? Math.max(0, Math.floor(Number(a?.pity_max_bet) || 0)) : 0,
    Y.setBalance(W.serverBalance, !0), Y.renderPity(), Y.renderStats(), Y.fit(), W.booted = !0,
    W.lastActiveAt = performance.now(), W.fullFrameNeeded = !0, Y.ensureLoop(), await new Promise(e => requestAnimationFrame(() => requestAnimationFrame(e)));
    const resume = a.last && a.last.end > a.now;
    a.recent.slice(resume ? 1 : 0).reverse().forEach(mult => Y.pushHistory(mult / 100, mult === 0));
    if (resume) {
        H.betInput.value = W.fmtBet(a.last.bet);
        H.speedSel.querySelector('[data-speed="' + a.last.speed + '"]').click();
        startRound(roundData(a), a.now - a.last.start);
    }
    dt();
}

(async () => {
    try {
        await nn();
    } catch (e) {
        console.error(`[Init]`, e), dt(), K(`Игра загрузилась не полностью. Перезапустите её.`);
    }
})();

})();
