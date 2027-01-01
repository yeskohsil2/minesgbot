let pickPendingPayout = 0;
const pickView = (() => {
    const cfg = Shaft.config;
    const canvas = byId("mine");
    const ctx = canvas.getContext("2d");
    const go = byId("pick-go");
    const input = byId("pick-bet");
    const result = byId("mine-result");
    const hp = byId("pick-hp").firstElementChild;
    const icons = ["wood", "stone", "diamond", "iron", "cross"];
    const reel = ["cross", "wood", "cross", "iron", "stone", "wood", "diamond", "cross", "stone"];
    const layers = Object.fromEntries(cfg.layers.map(l => [l.id, l]));
    const textures = new Map();
    const chips = [];
    let data, sim, strip, started, lastFrame, preview;
    let speed = 1, frame = 0, epoch = 0, active = false;

    function sprite(size, paint) {
        const tile = document.createElement("canvas");
        tile.width = tile.height = size;
        paint(tile.getContext("2d"));
        return tile;
    }

    function tile(block) {
        const key = block.tex + (block.row % 3 + block.col) % 3;
        if (textures.has(key)) return textures.get(key);
        const image = sprite(64, c => {
            const {kind, tex} = block;
            const layer = layers[tex] || layers[block.layerId];
            let seed = (block.col + 1) * 41 + block.row;
            const roll = n => Math.floor(((seed = seed * 16807 % 2147483647) / 2147483647) * n);
            const fill = (color,x,y,w,h) => {
                c.fillStyle = color;
                c.fillRect(x,y,w,h);
            };
            fill("#0f0b21",0,0,64,64);
            fill(layer.dark,1,1,62,62);
            fill(layer.fill,2,2,60,56);
            for (let i = 0; i < 42; i++) {
                fill(["#ffffff13","#e1c6ff24","#08042044","#21113248"][roll(4)], 2+roll(13)*4, 2+roll(13)*4, 4+roll(2)*4, 4+roll(2)*4);
            }
            fill("#ffffff26",1,1,62,3);
            fill("#ffffff18",1,1,3,56);
            if (tex === "grass") {
                for (let x = 1; x < 63; x += 6) {
                    const h = 7+roll(4)*3;
                    fill("#204636",x,2,6,h+4);
                    fill(roll(2) ? "#459958" : "#58b856",x,1,6,h);
                    fill("#a4e261",x,1,6,4);
                }
            }
            if (kind === "ore") {
                const ore = cfg.ores[block.oreKey];
                for (const [x,y] of [[10,13],[38,9],[24,28],[8,44],[42,40]]) {
                    fill("#140f2a",x-3,y-2,17,16);
                    fill(ore.color,x,y,12,11);
                    fill(ore.glow,x,y,8,5);
                    fill("#fff",x,y,4,4);
                    fill("#210b254d",x+7,y+5,5,6);
                }
            }
            if (kind === "tnt") {
                fill("#d33547",2,2,60,58);
                for (let x=4;x<62;x+=12) fill("#ff7358",x,4,6,52);
                fill("#fff1d9",2,19,60,24);
                c.font = "900 20px monospace";
                c.fillStyle = "#32182a";
                c.fillText("TNT",14,38);
            }
            if (kind === "arrow" || kind === "workbench") {
                fill(kind === "arrow" ? "#3953ad" : "#ab552d",3,3,58,54);
                fill("#efcf7144",6,6,52,4);
                c.fillStyle = "#fff4bf";
                c.font = "bold 37px sans-serif";
                c.textAlign = "center";
                c.fillText(kind === "arrow" ? "↑" : "⚒",32,43);
            }
        });
        textures.set(key,image);
        return image;
    }

    function tool(key, x, y, size, angle = 0) {
        ctx.save();
        ctx.translate(x,y);
        ctx.rotate(angle);
        ctx.scale(size/16,size/16);
        ctx.translate(-8,-8);
        if (key === "cross") {
            ctx.lineCap = "round";
            ctx.lineWidth = 2.5;
            ctx.strokeStyle = "#ff5273";
            ctx.beginPath();
            ctx.moveTo(4,4); ctx.lineTo(12,12);
            ctx.moveTo(12,4); ctx.lineTo(4,12);
            ctx.stroke();
        } else {
            const ore = cfg.pickaxes[key];
            const pixels = [
                "     +++++      ",
                "        ++++  h ",
                "          +++h  ",
                "           +++  ",
                "          h +++ ",
                "         h   ++ ",
                "        h    ++ ",
                "       h      + ",
                "      h       + ",
                "     h        + ",
                "    h           ",
                "   h            ",
                "  h             ",
                " h              "
            ];
            for (const edge of [true,false]) pixels.forEach((line,j) => {
                for (let i=0;i<line.length;i++) {
                    if (line[i] === " ") continue;
                    const head = line[i] === "+";
                    ctx.fillStyle = edge ? "#09091d" : head ? ore.color : "#e8913c";
                    if (edge) ctx.fillRect(i-.8,j+.2,2.6,2.6);
                    else {
                        ctx.fillRect(i-.25,j+.75,1.5,1.5);
                        ctx.fillStyle = head ? ore.edge : "#7b3a22";
                        ctx.fillRect(i-.25,j+1.8,1.5,.45);
                        ctx.fillStyle = "#ffffff8c";
                        ctx.fillRect(i-.25,j+.75,1.5,.33);
                    }
                }
            });
        }
        ctx.restore();
    }

    function backdrop() {
        const sky = ctx.createRadialGradient(350,280,15,350,230,440);
        sky.addColorStop(0,"#574291");
        sky.addColorStop(.55,"#241745");
        sky.addColorStop(1,"#0d0b20");
        ctx.fillStyle = sky;
        ctx.fillRect(0,0,700,600);
        for (let i=0;i<70;i++) {
            ctx.fillStyle = i%3 ? "#ad92ff44" : "#f4deffbb";
            ctx.fillRect(i*137%700,i*83%530,3,3);
            if (i%2) continue;
            ctx.fillStyle = "#130e30a0";
            ctx.fillRect(i*10,0,22,75+i*43%53);
        }
    }

    function drawReel(progress) {
        const at = strip ? 2 + 16*(1-(1-progress)**3) : 2;
        const items = strip || icons;
        for (let i=0;i<items.length;i++) {
            const x = 350 + (i-at)*137;
            if (x < -65 || x > 765) continue;
            const focus = Math.max(0, 1-Math.abs(i-at));
            const size = 99 + 36*focus;
            ctx.fillStyle = focus > .5 ? "#443887" : "#120d2bcc";
            ctx.strokeStyle = focus > .5 ? "#9beeff" : "#ffffff35";
            ctx.lineWidth = focus > .5 ? 4 : 2;
            ctx.beginPath();
            ctx.roundRect(x-size/2,180-size/2,size,size,25);
            ctx.fill();
            ctx.stroke();
            tool(items[i],x,180,size*.8);
        }
        ctx.fillStyle="#a6faff";
        ctx.beginPath();
        ctx.moveTo(335,95); ctx.lineTo(365,95); ctx.lineTo(350,112); ctx.fill();
    }

    function burst(x,y,label,color) {
        chips.push({x:x+.5,y:y+.4,label,color,at:sim.ticks});
    }

    const effects = {
        onOre(x,y,m,key) { burst(x,y,"+"+m.toFixed(2)+"×",cfg.ores[key].glow); },
        onExplosion(x,y) { burst(x,y,"TNT","#ff9264"); },
        onWorkbench(x,y) { burst(x,y,"Улучшение","#ffe182"); },
        onArrow(x,y) { burst(x,y,"Размер ↑","#78dfff"); },
        onBlockBreak(b) { burst(b.col,b.row,"",layers[b.layerId].top); }
    };

    function drawMine(game, falling) {
        const p = game.pickaxe;
        const top = falling ? Math.max(-3,p.y-2.35) : -3;
        backdrop();
        ctx.imageSmoothingEnabled = false;
        for (let y=Math.max(0,Math.floor(top));y<top+6;y++) {
            for (const b of game.rows[y] || []) {
                if (!b) continue;
                const dx=b.col*100, dy=Math.round((y-top)*100);
                ctx.drawImage(tile(b),dx,dy,100,100);
                if (b.hp < b.maxHp) {
                    ctx.strokeStyle="#0c081bbf";
                    ctx.lineWidth=5;
                    ctx.beginPath();
                    ctx.moveTo(dx+20,dy);
                    ctx.lineTo(dx+60,dy+45);
                    ctx.lineTo(dx+42,dy+60);
                    ctx.lineTo(dx+86,dy+100);
                    ctx.stroke();
                }
            }
        }
        if (!falling) return;
        if (!game.done) tool(p.key,p.x*100,(p.y-top)*100,p.radius*236,p.rot);
        for (let i=chips.length-1;i>=0;i--) {
            const c=chips[i], age=(game.ticks-c.at)/40;
            if (age>=1) { chips.splice(i,1); continue; }
            const x=c.x*100, y=(c.y-top)*100;
            ctx.globalAlpha=1-age;
            ctx.fillStyle=c.color;
            if (c.label) {
                ctx.font="900 30px system-ui";
                ctx.textAlign="center";
                ctx.lineWidth=7;
                ctx.strokeStyle="#100b22";
                ctx.strokeText(c.label,x,y-age*120);
                ctx.fillText(c.label,x,y-age*120);
            } else {
                for (let k=0;k<6;k++) ctx.fillRect(x+Math.cos(k)*age*95,y+Math.sin(k)*age*95+age*age*120,11,11);
            }
        }
        ctx.globalAlpha=1;
    }

    function label(id, text) {
        const el = byId(id);
        if (el.textContent !== text) el.textContent = text;
    }

    function stats(game) {
        const p = game?.pickaxe;
        label("tool-name",p ? cfg.pickaxes[p.key].name + " · " + p.hp : "Выбор кирки");
        label("mine-score",(game?.totalMult || 0).toFixed(2)+"×");
        label("mine-depth",(game?.maxRowReached || 0)+" м");
        hp.style.transform = "scaleX("+(p ? p.hp/p.maxHp : 1)+")";
    }

    function updateGo() {
        if (active) return;
        const ready = data?.misses === cfg.pityMissLimit && Number(input.value) <= data.limit;
        label("pick-go", !data ? "Обновить" : ready ? "Кинуть · гарант" : "Кинуть кирку");
    }
    input.oninput = updateGo;

    function controls(busy) {
        active = busy;
        for (const button of document.querySelectorAll("#pick-speed button,#pick-stakes button,#pick-bet")) button.disabled=busy;
        go.disabled=busy;
        if (busy) label("pick-go","В полёте");
        else updateGo();
    }

    function summary() {
        pickPendingPayout=0;
        renderUserHeader();
        const last=data.last;
        const paid=last?.payout || 0;
        result.dataset.win=String(paid>last?.bet);
        if (last) {
            result.textContent = last.outcome === "cross" ? "Промах · −"+formatNumber(last.bet)+" m¢"
                : "Добыто "+formatNumber(paid)+" m¢ · "+(last.mult/100).toFixed(2)+"× · "+last.depth+" м";
            label("mine-score",(last.mult/100).toFixed(2)+"×");
            label("mine-depth",last.depth+" м");
            label("tool-name",last.outcome === "cross" ? "Промах" : "Руда · "+last.ores);
            hp.style.transform="scaleX(0)";
        }
        label("pick-pity","Гарант · "+data.misses+"/7"+(data.limit ? " до "+formatNumber(data.limit)+" m¢" : ""));
        [...byId("pick-dots").children].forEach((el,i)=>el.classList.toggle("l",i<data.misses));
        byId("pick-log").replaceChildren(...data.recent.map(mult=>{
            const chip=document.createElement("b");
            chip.classList.toggle("l",mult>100);
            chip.textContent=(mult/100).toFixed(2)+"×";
            return chip;
        }));
        controls(false);
    }

    function tick(now) {
        if (document.hidden || state.tab !== "pick") return;
        frame=requestAnimationFrame(tick);
        if (now-lastFrame<1000/45) return;
        lastFrame=now;
        const round=data.last;
        const elapsed=(now-started)/1000;
        const duration=round.end-round.start;
        const intro=duration-round.ticks/(60*round.speed);
        if (elapsed<intro || !sim) {
            drawMine(sim || preview,false);
            drawReel(reducedMotion.matches ? 1 : Math.min(1,Math.max(0,elapsed/(intro*.8))));
        } else {
            const target=Math.min(round.ticks,Math.floor((elapsed-intro)*60*round.speed));
            while (!sim.done && sim.ticks<target) sim.step();
            drawMine(sim,true);
            stats(sim);
            label("mine-result","Блоки · "+sim.blocksBroken+"    Руда · "+sim.oresBroken);
        }
        if (elapsed>=duration) {
            cancelAnimationFrame(frame);
            summary();
            triggerHaptic(round.payout>round.bet ? "success" : "light");
            sim=null;
        }
    }

    function show(next) {
        data=next;
        state.user.balance=data.balance;
        const r=data.last;
        chips.length=0;
        strip=null;
        stats(null);
        if (!r || r.end<=data.now) {
            drawMine(preview,false);
            drawReel(1);
            summary();
            return;
        }
        pickPendingPayout=r.payout;
        renderUserHeader();
        controls(true);
        input.value=r.bet;
        sim=Shaft.roll(r.seed,r.guaranteed).sim;
        if (sim) sim.hooks=effects;
        strip=Array.from({length:21},(_,i)=>reel[(i+r.seed)%reel.length]);
        strip[18]=r.outcome;
        started=performance.now()-(data.now-r.start)*1000;
        lastFrame=0;
        label("mine-result","Выбираем кирку…");
        result.dataset.win="false";
        frame=requestAnimationFrame(tick);
    }

    async function load(body) {
        const token=++epoch;
        controls(true);
        label("pick-go",body ? "Бросок…" : "Загрузка…");
        try {
            const next=await apiRequest(body ? "/api/pick/play" : "/api/pick",body ? "POST" : "GET",body);
            if (epoch===token) show(next);
        } catch (err) {
            if (epoch!==token) return;
            showToast(err.message,"error");
            if (body) return load();
            data=null;
            controls(false);
        }
    }

    go.onclick=()=>{
        if (active) return;
        if (!data) return load();
        const amount=Number(input.value);
        if (!Number.isSafeInteger(amount) || amount<cfg.minBet || amount>cfg.maxBet) {
            showToast("Ставка от 100 до 300 000 m¢","error");
            return;
        }
        if (amount>state.user.balance) return showToast("Недостаточно mCoin","error");
        triggerHaptic("medium");
        load({id:data.id+1,amount,speed});
    };

    byId("pick-speed").onclick=e=>{
        const button=e.target.closest("button");
        if (!button || active) return;
        speed=Number(button.dataset.speed);
        for (const el of button.parentElement.children) el.setAttribute("aria-pressed",String(el===button));
    };
    byId("pick-stakes").onclick=e=>{
        if (active || e.target.tagName!=="BUTTON") return;
        const val=e.target.textContent;
        input.value=Math.min(cfg.maxBet,val==="МАКС" ? state.user.balance : val==="×2" ? Number(input.value)*2 : Number(val));
        updateGo();
    };
    byId("pick-ores").innerHTML=Object.values(cfg.ores).map(o=>
        `<div style="color:${o.glow}">${o.name}<b>+${o.mult.toFixed(2)}×</b></div>`
    ).join("");

    function view(open) {
        epoch++;
        cancelAnimationFrame(frame);
        if (!open) {
            if (pickPendingPayout) {
                pickPendingPayout=0;
                renderUserHeader();
            }
            return;
        }
        if (!preview) preview=Shaft.roll(2,false).sim;
        drawMine(preview,false);
        drawReel(1);
        load();
    }
    document.addEventListener("visibilitychange",()=>{
        if (state.tab==="pick") view(!document.hidden);
    });
    return view;
})();
