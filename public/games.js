const gameEl = id => document.getElementById(id);
const animationFiles = new Map();
const animationPlayers = new Map();
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
let maskAvatar = "";
let crashRound = null;
let myCrashBet = null;
let crashPending = false;
let crashFrame = 0;
let crashClock = 0;
let lastCrashPaint = 0;
let lastCrashSync = 0;
let privacyVersion = 0;

function animationData(name) {
    if (!animationFiles.has(name)) {
        animationFiles.set(name, fetch("/animations/" + name + ".json").then(res => res.text()));
    }
    return animationFiles.get(name);
}

async function syncAnimation(el) {
    const visible = () => !document.hidden && (el.dataset.anim === "mask" || el.getClientRects().length > 0);
    let player = animationPlayers.get(el);
    if (!visible()) {
        player?.pause();
        return;
    }
    const name = el.dataset.anim;
    if (!player) {
        const data = await animationData(name);
        if (!visible() || animationPlayers.has(el)) return;
        player = lottie.loadAnimation({
            container: el, renderer: "svg", animationData: JSON.parse(data),
            loop: name === "rocket", autoplay: false
        });
        player.setSubframe(false);
        animationPlayers.set(el, player);
        player.goToAndStop(45, true);
        if (name === "mask") {
            const svg = el.querySelector("svg").cloneNode(true);
            svg.setAttribute("xmlns", "http://www.w3.org/2000/svg");
            maskAvatar = "data:image/svg+xml," + encodeURIComponent(svg.outerHTML);
            document.querySelectorAll("img[data-mask]").forEach(img => img.src = maskAvatar);
        }
    }
    if (reducedMotion.matches) return;
    if (name === "rocket") player.play();
    if (name === "settings" && player.isPaused) player.goToAndPlay(0, true);
    if (name === "explosion") player.goToAndPlay(0, true);
}

function syncGameArt() {
    document.querySelectorAll("[data-anim]").forEach(el => syncAnimation(el).catch(() => {
        el.textContent = {settings:"⚙️", games:"🎮", tasks:"📝", profile:"👤", mask:"🎭", rocket:"🚀", explosion:"💥"}[el.dataset.anim];
    }));
}

function playerImage(player, cls, style = "") {
    const src = player.anonymous ? maskAvatar : getAvatarUrl(player.avatar, player.name, player.id);
    return '<img class="' + cls + '" style="' + style + '" ' + (player.anonymous ? 'data-mask ' : '') +
        'src="' + escapeHtml(src) + '" alt="">';
}

function renderPlayingCounts(playing) {
    for (const game of ["crash", "arena"]) {
        const badge = gameEl(game + "-playing");
        const count = playing[game];
        const single = count % 10 === 1 && count % 100 !== 11;
        const text = count ? count + (single ? " играет" : " играют") : "Никто не играет";
        if (badge.textContent === text) continue;
        badge.textContent = text;
        badge.classList.toggle("playing", count > 0);
        badge.hidden = false;
    }
}

gameEl("profile-settings").onclick = function () {
    openModal("modal-settings");
    gameEl("modal-settings").querySelector(".modal-close-btn").focus();
};

function setPrivacyButton(value) {
    const button = gameEl("privacy-toggle");
    button.disabled = false;
    button.setAttribute("aria-pressed", String(value));
    button.title = value ? "Выключить анонимность" : "Включить анонимность";
    button.setAttribute("aria-label", button.title);
}

gameEl("privacy-toggle").onclick = async function () {
    const before = this.getAttribute("aria-pressed") === "true";
    this.disabled = true;
    privacyVersion++;
    try {
        const data = await apiRequest("/api/anonymous", "POST", {anonymous: !before});
        setPrivacyButton(data.anonymous);
        animationPlayers.get(this.querySelector("[data-anim]"))?.goToAndPlay(0, true);
        triggerHaptic("success");
        showToast(data.anonymous ? "Теперь ты Аноним в обеих играх" : "Анонимность выключена", "ok");
        pollActiveRound();
        if (state.tab === "crash") loadCrash();
    } catch (err) {
        setPrivacyButton(before);
        showToast(err.message, "error");
    } finally {
        privacyVersion++;
    }
};

function selectGameTab(tab) {
    const nav = ["tasks", "profile"].includes(tab) ? tab : "games";
    const selected = gameEl("tab-" + nav);
    selected.classList.add("active");
    document.querySelector(".glass-tabs").style.setProperty("--slot", ["games","tasks","profile"].indexOf(nav));
    if (!reducedMotion.matches) animationPlayers.get(selected.querySelector("[data-anim]"))?.goToAndPlay(0, true);
    cancelAnimationFrame(crashFrame);
    if (arenaWs?.readyState === WebSocket.OPEN) arenaWs.send(tab === "crash" ? "crash" : "leave_crash");
    if (tab === "crash") loadCrash();
    if (tab === "arena") pollActiveRound();
    else if (state.activeRound) {
        state.activeRound = null;
        hideArenaBall();
    }
    syncGameArt();
    window.scrollTo({top:0, behavior:"instant"});
}

function crashMultiplier(value) {
    return (value / 100).toFixed(2) + "×";
}

function historyChips(items) {
    return items.map(item => {
        const btn = document.createElement("button");
        btn.className = "crash-chip " + (item.point >= 500 ? "high" : item.point >= 200 ? "mid" : "");
        btn.textContent = crashMultiplier(item.point);
        btn.onclick = () => showCrashProof(item);
        return btn;
    });
}

async function showCrashProof(item = crashRound) {
    if (!item) return;
    openModal("modal-crash");
    gameEl("proof-title").textContent = "Краш · Раунд #" + item.id;
    gameEl("proof-hash").textContent = item.hash;
    gameEl("proof-copy").onclick = async () => {
        try {
            await navigator.clipboard.writeText(item.hash);
            showToast("Хеш скопирован", "ok");
        } catch {
            showToast("Выдели хеш для копирования", "error");
        }
    };
    gameEl("proof-history").replaceChildren(...historyChips(crashRound.history));
    const record = item.seed ? item : crashRound.history.find(h => h.id === item.id);
    gameEl("proof-seed").textContent = record?.seed || "Откроется после взрыва";
    const result = gameEl("proof-result");
    result.textContent = "";
    if (!record) return;
    const [hash, digest] = await Promise.all([computeSha256(record.id + ":" + record.seed), computeSha256(record.seed)]);
    if (gameEl("proof-hash").textContent !== item.hash) return;
    const unit = parseInt(digest.slice(0, 13), 16) / 2 ** 52;
    const point = Math.max(100, Math.round(97 / (1 - unit)));
    result.textContent = hash === item.hash && point === record.point ?
        "✓ Хеш и результат совпадают · " + crashMultiplier(point) : "Результат не совпадает";
}

function renderCrashPlayers(players) {
    gameEl("crash-count").textContent = players.length;
    gameEl("crash-players").innerHTML = players.map(p => `
        <div class="arena-player-card">
            <div class="arena-player-left">
                ${playerImage(p,"arena-player-avatar")}
                <div class="arena-player-name">${escapeHtml(p.name)}</div>
            </div>
            <div class="arena-player-right">
                <div class="arena-player-bet-val">${formatNumber(p.bet)} m¢</div>
                <div class="arena-player-share-val">${p.at ? crashMultiplier(p.at) + " · " + formatNumber(p.payout) + " m¢" : ""}</div>
            </div>
        </div>`).join("") || '<div class="empty-placeholder">Пока нет ставок</div>';
}

function paintCrash() {
    cancelAnimationFrame(crashFrame);
    if (!crashRound || state.tab !== "crash" || document.hidden) return;
    const r = crashRound;
    const elapsed = (performance.now() - crashClock) / 1000;
    const flying = r.phase === "flying";
    const waiting = r.phase === "waiting";
    const open = waiting && elapsed < 0 && !myCrashBet;
    const cashout = flying && myCrashBet && !myCrashBet.at;
    const btn = gameEl("crash-action");
    const multiplier = flying ? Math.floor(100 * Math.exp(Math.max(0,elapsed) * Math.log(10) / 6.6)) : r.point;
    const label = waiting ? String(Math.max(0,Math.ceil(-elapsed))) : crashMultiplier(multiplier);
    if (gameEl("crash-number").textContent !== label) gameEl("crash-number").textContent = label;
    btn.disabled = crashPending || !(open || cashout);
    btn.classList.toggle("cashout", Boolean(cashout));
    const action = cashout ? "Забрать" : open ? "Поставить" : waiting ? "Принято" : myCrashBet?.at ? "Забрано" : "Ожидание";
    if (btn.textContent !== action) btn.textContent = action;
    const info = gameEl("crash-result");
    info.classList.toggle("won", Boolean(myCrashBet?.at));
    const text = myCrashBet?.at ? "Забрано " + formatNumber(myCrashBet.payout) + " m¢ · " + crashMultiplier(myCrashBet.at)
        : cashout ? "К выплате " + formatNumber(Math.min(Number.MAX_SAFE_INTEGER, Math.floor(myCrashBet.bet * multiplier / 100))) + " m¢"
        : myCrashBet ? (waiting ? "Ставка " : "Потеряно ") + formatNumber(myCrashBet.bet) + " m¢"
        : waiting ? "Приём ставок" : "Дождись следующего раунда";
    if (info.textContent !== text) info.textContent = text;
    if (r.phase !== "crashed") crashFrame = requestAnimationFrame(function update(now) {
        if (now - lastCrashPaint < (waiting ? 90 : 32)) {
            crashFrame = requestAnimationFrame(update);
            return;
        }
        lastCrashPaint = now;
        paintCrash();
    });
}

function receiveCrash(data) {
    const r = data.crash;
    if (typeof data.balance === "number") {
        state.user.balance = data.balance;
        renderUserHeader();
    }
    if (state.tab !== "crash" || !r) return;
    if (crashRound && (r.id < crashRound.id || r.now < crashRound.now)) return;
    const changed = r.id !== crashRound?.id || r.phase !== crashRound?.phase;
    crashRound = r;
    myCrashBet = data.mine;
    lastCrashSync = performance.now();
    crashClock = lastCrashSync + (r.start - r.now) * 1000;
    if (changed) {
        gameEl("crash-stage").className = "stage stage--" + r.phase;
        gameEl("crash-phase").textContent = {waiting:"До старта",flying:"Ракета в полёте",crashed:"Ракета взорвалась"}[r.phase];
        gameEl("crash-id").textContent = "Раунд #" + r.id;
        gameEl("crash-history").replaceChildren(...historyChips(r.history));
        if (r.phase === "crashed") {
            triggerHaptic("heavy");
            if (gameEl("modal-crash").classList.contains("open") && gameEl("proof-hash").textContent === r.hash) showCrashProof(r);
        }
        syncGameArt();
    }
    renderCrashPlayers(r.players);
    paintCrash();
}

async function loadCrash() {
    try {
        receiveCrash(await apiRequest("/api/crash"));
    } catch (err) {
        gameEl("crash-action").disabled = true;
        gameEl("crash-phase").textContent = err.message;
    }
}

gameEl("crash-action").onclick = async () => {
    if (crashPending || !crashRound) return;
    const amount = Number(gameEl("crash-amount").value);
    const action = crashRound.phase === "waiting" ? "bet" : "cashout";
    if (action === "bet" && (!Number.isSafeInteger(amount) || amount <= 0 || amount > state.user.balance)) {
        showToast("Проверь сумму ставки и баланс", "error");
        return;
    }
    crashPending = true;
    paintCrash();
    try {
        receiveCrash(await apiRequest("/api/crash/" + crashRound.id + "/" + action, "POST", {amount}));
        triggerHaptic("success");
    } catch (err) {
        showToast(err.message, "error");
        await loadCrash();
    } finally {
        crashPending = false;
        paintCrash();
    }
};

gameEl("crash-presets").onclick = event => {
    if (event.target.tagName !== "BUTTON") return;
    const field = gameEl("crash-amount");
    const value = event.target.textContent;
    field.value = value === "МАКС" ? state.user.balance : value === "×2" ? Number(field.value) * 2 : Number(value);
    triggerHaptic("light");
};

document.addEventListener("visibilitychange", () => {
    syncGameArt();
    if (document.hidden) cancelAnimationFrame(crashFrame);
    else if (state.tab === "crash") loadCrash();
});
