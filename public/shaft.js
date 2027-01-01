const Shaft = (() => {
    const D = {
        moneyUnits: 1,
        minBet: 100,
        maxBet: 3e5,
        maxWinMult: 500,
        maxWinUnits: 1e7,
        pityMissLimit: 7,
        reelWeights: {
            cross: 48,
            wood: 25,
            stone: 15,
            iron: 8.5,
            diamond: 3.5
        },
        pickaxeOrder: [ `wood`, `stone`, `iron`, `diamond` ],
        pickaxes: {
            wood: {
                tier: 0,
                name: `Деревянная`,
                hp: 14,
                color: `#d49556`,
                edge: `#7d4e21`
            },
            stone: {
                tier: 1,
                name: `Каменная`,
                hp: 26,
                color: `#aeb8cc`,
                edge: `#5a6378`
            },
            iron: {
                tier: 2,
                name: `Железная`,
                hp: 44,
                color: `#e6efff`,
                edge: `#7892bf`
            },
            diamond: {
                tier: 3,
                name: `Алмазная`,
                hp: 72,
                color: `#38e8ff`,
                edge: `#0082a8`
            }
        },
        shaft: {
            cols: 7,
            baseRadius: .4,
            bigScale: 1.55,
            bigDuration: 5.5,
            gravity: 23,
            maxFallSpeed: 15.5,
            bounceY: .42,
            minBounceVy: -4.5,
            bounceX: .7,
            wallBounce: .76,
            bounceJitter: 2.1,
            hitCooldown: .055,
            fixedDt: 1 / 60,
            maxSimTicks: 18e3
        },
        layers: [ {
            id: `dirt`,
            name: `Земля`,
            fromRow: 0,
            hp: 1,
            fill: `#4b3428`,
            top: `#588c42`,
            dark: `#301f18`
        }, {
            id: `stone`,
            name: `Камень`,
            fromRow: 6,
            hp: 2,
            fill: `#3c3f58`,
            top: `#535878`,
            dark: `#25273a`
        }, {
            id: `deepslate`,
            name: `Сланец`,
            fromRow: 16,
            hp: 3,
            fill: `#2a2645`,
            top: `#3f3966`,
            dark: `#18152b`
        }, {
            id: `obsidian`,
            name: `Обсидиан`,
            fromRow: 28,
            hp: 4,
            fill: `#23163b`,
            top: `#3c2566`,
            dark: `#120a21`
        }, {
            id: `magma`,
            name: `Магматит`,
            fromRow: 44,
            hp: 5,
            fill: `#2c1324`,
            top: `#592038`,
            dark: `#170812`
        } ],
        ores: {
            iron: {
                name: `Железо`,
                minRow: 1,
                maxRow: 24,
                hp: 1,
                mult: .12,
                weight: 42,
                color: `#e6b08a`,
                glow: `#ffe1c7`,
                tex: `ore_iron`
            },
            redstone: {
                name: `Редстоун`,
                minRow: 3,
                maxRow: 40,
                hp: 2,
                mult: .28,
                weight: 30,
                color: `#ff3b5c`,
                glow: `#ff8097`,
                tex: `ore_redstone`
            },
            gold: {
                name: `Золото`,
                minRow: 7,
                maxRow: 64,
                hp: 2,
                mult: .66,
                weight: 20,
                color: `#ffc83d`,
                glow: `#fff099`,
                tex: `ore_gold`
            },
            diamond: {
                name: `Алмаз`,
                minRow: 13,
                maxRow: 999,
                hp: 3,
                mult: 2,
                weight: 11,
                color: `#38e8ff`,
                glow: `#b0f6ff`,
                tex: `ore_diamond`
            },
            emerald: {
                name: `Изумруд`,
                minRow: 21,
                maxRow: 999,
                hp: 4,
                mult: 5.55,
                weight: 5,
                color: `#39ff88`,
                glow: `#b5ffd2`,
                tex: `ore_emerald`
            }
        },
        oreSpawn: {
            baseChance: .2,
            perRowIncrease: .0035,
            maxChance: .42
        },
        specials: {
            tnt: {
                hp: 1,
                blastRadius: 1.95,
                baseChance: .048,
                perRowIncrease: 7e-4,
                maxChance: .09,
                minRow: 1
            },
            arrow: {
                hp: 1,
                baseChance: .032,
                minRow: 1
            },
            workbench: {
                hp: 1,
                baseChance: .011,
                minRow: 4,
                maxPerRound: 3
            }
        }
    };

    function clamp(e, t, n) {
        return e < t ? t : e > n ? n : e;
    }

    function random(e) {
        let t = e >>> 0;
        return function() {
            t = t + 1831565813 >>> 0;
            let e = Math.imul(t ^ t >>> 15, 1 | t);
            return (((e = e + Math.imul(e ^ e >>> 7, 61 | e) ^ e) ^ e >>> 14) >>> 0) / 4294967296;
        };
    }

    function layer(e, t = D) {
        let n = t.layers, r = n[0];
        for (let t = 0; t < n.length; t++) e >= n[t].fromRow && (r = n[t]);
        return r;
    }

    function spin(e, t = Math.random, n = D) {
        let r = n.reelWeights, i = [ ...e >= n.pityMissLimit ? [] : [ [ `cross`, Math.max(0, r.cross) ] ], [ `wood`, Math.max(0, r.wood) ], [ `stone`, Math.max(0, r.stone) ], [ `iron`, Math.max(0, r.iron) ], [ `diamond`, Math.max(0, r.diamond) ] ], a = 0;
        for (let e = 0; e < i.length; e++) a += i[e][1];
        let o = t() * a;
        for (let e = 0; e < i.length; e++) if ((o -= i[e][1]) <= 0) return i[e][0];
        return i[i.length - 1][0];
    }

    function simulate(e, t = Math.random, n = null, r = D) {
        let i = r.shaft.cols, a = r.pickaxes[e], o = Math.round(r.maxWinMult * 100), s = {
            rng: t,
            hooks: n,
            cols: i,
            rows: [],
            workbenchesSpawned: 0,
            totalMultX100: 0,
            totalMult: 0,
            maxRowReached: 0,
            blocksBroken: 0,
            oresBroken: 0,
            tntExploded: 0,
            upgrades: 0,
            ticks: 0,
            done: !1,
            time: 0,
            pickaxe: {
                key: e,
                tier: a.tier,
                hp: a.hp,
                maxHp: a.hp,
                x: i * .5 + (t() - .5) * .7,
                y: -1.15,
                vx: (t() - .5) * 2.6,
                vy: 1.5,
                rot: (t() - .5) * .5,
                vrot: (t() < .5 ? -1 : 1) * (4.5 + t() * 3),
                bigTimer: 0,
                radius: r.shaft.baseRadius,
                hitTimers: new Map
            }
        };
        function c(e) {
            let n = r.ores, i = 0, a = [];
            for (let t in n) {
                let r = n[t];
                e >= r.minRow && e <= r.maxRow && r.weight > 0 && (a.push(t), i += r.weight);
            }
            if (!a.length) return null;
            let o = t() * i;
            for (let e = 0; e < a.length; e++) {
                let t = a[e];
                if ((o -= n[t].weight) <= 0) return t;
            }
            return a[a.length - 1];
        }
        function l(e, n) {
            if (n === 0) return `grass`;
            let r = t();
            return e === `dirt` ? n >= 5 && r < .25 ? `stone` : r < .18 ? `gravel` : `dirt` : e === `stone` ? n >= 13 && r < .2 ? `deepslate` : n <= 8 && r < .1 ? `dirt` : r < .28 ? `gravel` : `stone` : e === `deepslate` ? n >= 25 && r < .16 ? `obsidian` : r < .16 ? `gravel` : r < .24 ? `stone` : `deepslate` : e === `obsidian` ? n >= 40 && r < .18 ? `magma` : r < .24 ? `deepslate` : `obsidian` : r < .28 ? `obsidian` : `magma`;
        }
        function u(e) {
            let n = layer(e, r), a = r.specials, o = e === 0 ? 0 : Math.min(r.oreSpawn.maxChance, r.oreSpawn.baseChance + e * r.oreSpawn.perRowIncrease), u = e >= a.tnt.minRow ? Math.min(a.tnt.maxChance, a.tnt.baseChance + e * a.tnt.perRowIncrease) : 0, d = e >= a.arrow.minRow ? a.arrow.baseChance : 0, f = e >= a.workbench.minRow && s.workbenchesSpawned < a.workbench.maxPerRound ? a.workbench.baseChance : 0, p = Array(i);
            for (let m = 0; m < i; m++) {
                let i = t(), h = 0;
                if (f > 0 && s.workbenchesSpawned < a.workbench.maxPerRound && (h += f, i < h)) s.workbenchesSpawned++,
                p[m] = {
                    col: m,
                    row: e,
                    kind: `workbench`,
                    tex: `workbench`,
                    layerId: n.id,
                    hp: a.workbench.hp,
                    maxHp: a.workbench.hp,
                    mult: 0,
                    multX100: 0,
                    hitFlash: 0
                }; else if (u > 0 && (h += u, i < h)) p[m] = {
                    col: m,
                    row: e,
                    kind: `tnt`,
                    tex: `tnt`,
                    layerId: n.id,
                    hp: a.tnt.hp,
                    maxHp: a.tnt.hp,
                    mult: 0,
                    multX100: 0,
                    hitFlash: 0
                }; else if (d > 0 && (h += d, i < h)) p[m] = {
                    col: m,
                    row: e,
                    kind: `arrow`,
                    tex: `arrow`,
                    layerId: n.id,
                    hp: a.arrow.hp,
                    maxHp: a.arrow.hp,
                    mult: 0,
                    multX100: 0,
                    hitFlash: 0
                }; else {
                    if (o > 0 && (h += o, i < h)) {
                        let t = c(e);
                        if (t) {
                            let i = r.ores[t], a = Math.max(i.hp, Math.min(n.hp, i.hp + Math.floor(e / 35)));
                            p[m] = {
                                col: m,
                                row: e,
                                kind: `ore`,
                                oreKey: t,
                                tex: i.tex || `ore_` + t,
                                layerId: n.id,
                                hp: a,
                                maxHp: a,
                                mult: i.mult,
                                multX100: Math.round(i.mult * 100),
                                hitFlash: 0
                            };
                            continue;
                        }
                    }
                    p[m] = {
                        col: m,
                        row: e,
                        kind: `normal`,
                        tex: l(n.id, e),
                        layerId: n.id,
                        hp: n.hp,
                        maxHp: n.hp,
                        mult: 0,
                        multX100: 0,
                        hitFlash: 0
                    };
                }
            }
            return p;
        }
        s.ensureRows = function(e) {
            for (;s.rows.length <= e; ) s.rows.push(u(s.rows.length));
        };
        function d(e, t, n, r) {
            if (e <= 0) return;
            let i = s.totalMultX100;
            s.totalMultX100 = Math.min(o, s.totalMultX100 + e), s.totalMult = s.totalMultX100 / 100;
            let a = (s.totalMultX100 - i) / 100;
            s.hooks?.onOre && a > 0 && s.hooks.onOre(t, n, a, r);
        }
        function f(e, t) {
            let n = [ {
                col: e,
                row: t,
                hop: 0
            } ], a = new Set([ e + `,` + t ]), o = r.specials.tnt.blastRadius, c = o * o, l = Math.ceil(o);
            for (;n.length > 0; ) {
                let e = n.shift();
                s.tntExploded++, s.hooks?.onExplosion && s.hooks.onExplosion(e.col, e.row, o, e.hop);
                let t = Math.max(0, e.row - l), u = e.row + l;
                s.ensureRows(u + 4);
                let f = Math.max(0, e.col - l), p = Math.min(i - 1, e.col + l);
                for (let i = t; i <= u; i++) for (let t = f; t <= p; t++) {
                    let o = t - e.col, l = i - e.row;
                    if (o * o + l * l > c) continue;
                    let u = s.rows[i][t];
                    if (u) {
                        if (u.kind === `tnt`) {
                            s.rows[i][t] = null, s.blocksBroken++;
                            let r = t + `,` + i;
                            a.has(r) || (a.add(r), n.push({
                                col: t,
                                row: i,
                                hop: e.hop + 1
                            }));
                        } else u.kind !== `workbench` && (u.kind === `arrow` ? (s.rows[i][t] = null, s.blocksBroken++,
                        s.pickaxe.bigTimer = r.shaft.bigDuration, s.hooks?.onArrow && s.hooks.onArrow(t, i)) : u.kind === `ore` ? (s.rows[i][t] = null,
                        s.blocksBroken++, s.oresBroken++, d(u.multX100, t, i, u.oreKey), s.hooks?.onBlockBreak && s.hooks.onBlockBreak(u, !0)) : (s.rows[i][t] = null,
                        s.blocksBroken++, s.hooks?.onBlockBreak && s.hooks.onBlockBreak(u, !0)));
                    }
                }
            }
        }
        function p(e) {
            !e || s.pickaxe.hp <= 0 || (--e.hp, e.hitFlash = 1, --s.pickaxe.hp, e.hp <= 0 ? (s.rows[e.row][e.col] = null,
            s.blocksBroken++, e.kind === `tnt` ? (s.hooks?.onBlockBreak && s.hooks.onBlockBreak(e, !1),
            f(e.col, e.row)) : e.kind === `arrow` ? (s.pickaxe.bigTimer = r.shaft.bigDuration,
            s.hooks?.onBlockBreak && s.hooks.onBlockBreak(e, !1), s.hooks?.onArrow && s.hooks.onArrow(e.col, e.row)) : e.kind === `workbench` ? (s.hooks?.onBlockBreak && s.hooks.onBlockBreak(e, !1),
            function(e, t) {
                let n = r.pickaxeOrder, i = Math.min(n.length - 1, s.pickaxe.tier + 1), a = n[i], o = r.pickaxes[a];
                s.pickaxe.key = a, s.pickaxe.tier = i, s.pickaxe.maxHp = o.hp, s.pickaxe.hp = o.hp,
                s.upgrades++, s.hooks?.onWorkbench && s.hooks.onWorkbench(e, t, a);
            }(e.col, e.row)) : (e.kind === `ore` && (s.oresBroken++, d(e.multX100, e.col, e.row, e.oreKey)),
            s.hooks?.onBlockBreak && s.hooks.onBlockBreak(e, !1))) : s.hooks?.onBlockHit && s.hooks.onBlockHit(e),
            s.pickaxe.hp <= 0 && (s.pickaxe.hp = 0, s.done = !0, s.hooks?.onBreakPickaxe && s.hooks.onBreakPickaxe(s.pickaxe)));
        }
        return s.ensureRows(20), s.step = function() {
            if (s.done) return;
            let e = r.shaft.fixedDt, n = s.pickaxe;
            if (s.ticks++, s.time += e, s.ticks >= r.shaft.maxSimTicks) {
                s.done = !0, s.hooks?.onBreakPickaxe && s.hooks.onBreakPickaxe(n);
                return;
            }
            n.bigTimer > 0 && (n.bigTimer = Math.max(0, n.bigTimer - e));
            let a = r.shaft.baseRadius * (n.bigTimer > 0 ? r.shaft.bigScale : 1);
            if (n.radius += (a - n.radius) * .25, n.hitTimers.size > 0) for (let [t, r] of n.hitTimers) r - e <= 0 ? n.hitTimers.delete(t) : n.hitTimers.set(t, r - e);
            n.vy = Math.min(r.shaft.maxFallSpeed, n.vy + r.shaft.gravity * e), n.x += n.vx * e,
            n.y += n.vy * e, n.rot += n.vrot * e, n.x - n.radius < 0 ? (n.x = n.radius, n.vx = Math.abs(n.vx) * r.shaft.wallBounce + .5,
            n.vrot = -n.vrot * .85) : n.x + n.radius > i && (n.x = i - n.radius, n.vx = -Math.abs(n.vx) * r.shaft.wallBounce - .5,
            n.vrot = -n.vrot * .85);
            let o = Math.max(0, Math.floor(n.y));
            o > s.maxRowReached && (s.maxRowReached = o), o + 18 >= s.rows.length && s.ensureRows(o + 24);
            let c = Math.max(0, Math.floor(n.x - n.radius)), l = Math.min(i - 1, Math.floor(n.x + n.radius)), u = Math.max(0, Math.floor(n.y - n.radius)), d = Math.floor(n.y + n.radius), f = [], m = n.radius * n.radius;
            for (let e = u; e <= d; e++) {
                let t = s.rows[e];
                if (t) for (let r = c; r <= l; r++) {
                    let i = t[r];
                    if (!i) continue;
                    let a = clamp(n.x, r, r + 1), o = clamp(n.y, e, e + 1), s = n.x - a, c = n.y - o, l = s * s + c * c;
                    if (l < m) {
                        let t = Math.sqrt(l), a, o, u;
                        t > 1e-5 ? (a = s / t, o = c / t, u = n.radius - t) : (a = 0, o = -1, u = n.radius),
                        f.push({
                            b: i,
                            nx: a,
                            ny: o,
                            pen: u,
                            row: e,
                            col: r
                        });
                    }
                }
            }
            if (f.length > 0) {
                f.sort((e, t) => t.pen - e.pen || e.row - t.row || e.col - t.col);
                let e = !1;
                for (let i = 0; i < f.length && !s.done; i++) {
                    let a = f[i], o = s.rows[a.row]?.[a.col];
                    if (!o) continue;
                    let c = o.col + `,` + o.row, l = !n.hitTimers.has(c);
                    if (!e) {
                        n.x += a.nx * a.pen, n.y += a.ny * a.pen;
                        let i = n.vx * a.nx + n.vy * a.ny;
                        i < 0 && (a.ny < -.35 ? (n.vy = Math.min(r.shaft.minBounceVy, -Math.abs(n.vy) * r.shaft.bounceY - 2.6),
                        n.vx = clamp(n.vx * .72 + (t() - .5) * r.shaft.bounceJitter * 2, -6.5, 6.5), n.vrot = (n.vx >= 0 ? 1 : -1) * (4.5 + t() * 5)) : (n.vx -= (1 + r.shaft.bounceX) * i * a.nx,
                        n.vy -= (1 + r.shaft.bounceY) * i * a.ny, n.vx += (t() - .5) * 1.4, n.vrot = -n.vrot * .7 + (t() - .5) * 4)),
                        e = !0;
                    }
                    l && (n.hitTimers.set(c, r.shaft.hitCooldown), p(o));
                }
                n.x = clamp(n.x, n.radius, i - n.radius);
            }
        }, s;
    }

    function roll(seed, guaranteed) {
        const rng = random(seed);
        const outcome = spin(guaranteed ? D.pityMissLimit : 0, rng);
        return {outcome, sim: outcome === "cross" ? null : simulate(outcome, rng)};
    }

    function result(seed, guaranteed) {
        const {outcome, sim} = roll(seed, guaranteed);
        if (sim) while (!sim.done) sim.step();
        return JSON.stringify({
            outcome, ticks: sim?.ticks ?? 0, mult: sim?.totalMultX100 ?? 0,
            depth: sim?.maxRowReached ?? 0, ores: sim?.oresBroken ?? 0,
            blocks: sim?.blocksBroken ?? 0, upgrades: sim?.upgrades ?? 0
        });
    }

    return {roll, result, config: D, clamp, random, simulate};
})();
