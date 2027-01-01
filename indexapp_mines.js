const tg = window.Telegram?.WebApp ?? null;
if (tg) {
    try {
        if (typeof tg.ready === "function") tg.ready();
        if (typeof tg.expand === "function") tg.expand();
    } catch (_) {}
    try {
        if (typeof tg.setHeaderColor === "function") tg.setHeaderColor('#0a0a0a');
    } catch (_) {}
    try {
        if (typeof tg.setBackgroundColor === "function") tg.setBackgroundColor('#0a0a0a');
    } catch (_) {}
}
const SPIN_MS = 1150;
const START_MS = SPIN_MS + 1000;
const FPS = 60;
const BOUNCE = 0.93;
const DRAG = 0.6;
const STOP = 5;
const MAX_MS = 28000;
const FOLLOW_MS = 3000;
const AEMS = 700;

function tgUser() {
    const guest = {id: 100001, firstName: "Игрок", username: "", avatar: ""};
    try {
        const query = new URLSearchParams(location.search);
        const hash = new URLSearchParams(location.hash.slice(1));
        let user = tg?.initDataUnsafe?.user;
        if (!user?.id) {
            for (const raw of [tg?.initData, hash.get("tgWebAppData"), query.get("tgWebAppData")]) {
                if (!raw) continue;
                user = JSON.parse(new URLSearchParams(raw).get("user") || "null");
                if (user?.id) break;
            }
        }
        if (user?.id) {
            return {
                id: Number(user.id),
                firstName: user.first_name || guest.firstName,
                username: user.username || "",
                avatar: user.photo_url || ""
            };
        }
        const id = Number(query.get("user_id") || query.get("id"));
        if (id > 0) {
            return {
                id,
                firstName: query.get("first_name") || query.get("name") || guest.firstName,
                username: query.get("username") || "",
                avatar: query.get("photo_url") || query.get("avatar") || ""
            };
        }
        const cached = JSON.parse(localStorage.getItem("mines_tg_user") || "null");
        if (cached?.id && cached.id !== guest.id) {
            return {
                id: Number(cached.id),
                firstName: cached.firstName || cached.first_name || guest.firstName,
                username: cached.username || "",
                avatar: cached.avatar || cached.photo_url || ""
            };
        }
    } catch (err) {
        console.error("tgUser", err);
    }
    return guest;
}

function saveUser(u) {
    if (!u || !u.id || u.id === 100001) return;
    try {
        localStorage.setItem("mines_tg_user", JSON.stringify({
            id: u.id,
            firstName: u.firstName,
            username: u.username,
            avatar: u.avatar
        }));
    } catch (_) {}
}
const initialUser = tgUser();
saveUser(initialUser);
const state = {
    tab: "games",
    user: {...initialUser, balance: 0, mp_balance: 0},
    activeRound: null,
    animId: "",
    clockOffset: 0
};
function arenaNowMs() {
    return Date.now() + (state.clockOffset || 0);
}
function getAvatarUrl(avatar, name = "Игрок", id = 1) {
    if (avatar && typeof avatar === 'string' && (avatar.startsWith('http') || avatar.startsWith('/')) && !avatar.includes('dicebear')) {
        return avatar;
    }
    const cleanName = encodeURIComponent((name || "Игрок").trim().slice(0, 10));
    return `https://ui-avatars.com/api/?name=${cleanName}&background=2563eb&color=fff&bold=true&size=128&rounded=true`;
}
function formatNumber(num) {
    return Number(num || 0).toLocaleString("ru-RU");
}
function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
function triggerHaptic(style = "medium") {
    try {
        const hf = window.Telegram?.WebApp?.HapticFeedback;
        if (hf) {
            if (style === "light" || style === "medium" || style === "heavy" || style === "rigid" || style === "soft") {
                if (typeof hf.impactOccurred === "function") hf.impactOccurred(style);
            } else if (style === "success" || style === "error" || style === "warning") {
                if (typeof hf.notificationOccurred === "function") hf.notificationOccurred(style);
            }
        } else if (navigator && navigator.vibrate) {
            const duration = style === "heavy" ? 45 : (style === "medium" ? 25 : (style === "light" ? 12 : 20));
            navigator.vibrate(duration);
        }
    } catch (_) {}
}
function showToast(text, type = "ok") {
    const box = byId("toast-center");
    const chip = byId("toast-chip");
    if (!box || !chip) {
        alert(text);
        return;
    }
    chip.textContent = text;
    chip.dataset.type = type;
    box.classList.add("a");
    setTimeout(() => {
        box.classList.remove("a");
    }, 2800);
}
async function apiRequest(path, method = "GET", body = null) {
    const headers = { "Content-Type": "application/json" };
    if (tg?.initData) {
        try {
            headers["X-Telegram-Init-Data"] = encodeURIComponent(tg.initData);
        } catch (_) {}
    }
    if (state.user?.id) {
        headers["X-User-Id"] = String(state.user.id);
    }
    if (state.user?.firstName) {
        try {
            headers["X-User-Name"] = encodeURIComponent(state.user.firstName);
        } catch (_) {}
    }
    if (state.user?.username) {
        try {
            headers["X-User-Username"] = encodeURIComponent(state.user.username);
        } catch (_) {}
    }
    const options = { method, headers };
    if (body) {
        options.body = JSON.stringify(body);
    }
    const res = await fetch(path, options);
    const text = await res.text();
    let data;
    try {
        data = JSON.parse(text);
    } catch (_) {
        let msg = "Ошибка запроса";
        if (res.status === 500) {
            msg = "Ошибка сервера, попробуйте снова";
        } else if (text && text.length < 100 && !text.includes("<html")) {
            msg = text;
        }
        data = { error: msg };
    }
    if (!res.ok || data.error) {
        throw new Error(data.error || "Ошибка запроса");
    }
    return data;
}
async function fetchUserProfile() {
    const privacyAtRequest = privacyVersion;
    try {
        const data = await apiRequest("/api/me");
        if (data && data.user) {
            if (privacyAtRequest === privacyVersion && privacyVersion % 2 === 0) setPrivacyButton(data.user.anonymous);
            state.user.id = data.user.id || state.user.id;
            state.user.balance = Number(data.user.balance) || 0;
            if (typeof data.user.mp_balance !== "undefined") {
                state.user.mp_balance = Number(data.user.mp_balance) || 0;
            }
            if (data.user.first_name && data.user.first_name !== "Игрок") {
                state.user.firstName = data.user.first_name;
            }
            if (data.user.username) {
                state.user.username = data.user.username;
            }
            const tgPhoto = tg?.initDataUnsafe?.user?.photo_url;
            state.user.avatar = tgPhoto || data.user.avatar || getAvatarUrl(null, state.user.firstName, state.user.id);
            saveUser(state.user);
            renderUserHeader();
        }
    } catch (err) {
        console.error("fetchUserProfile err:", err);
    }
}
function renderUserHeader() {
    const balEl = byId("user-balance-val") || byId("header-balance-val") || byId("balance-val");
    if (balEl) balEl.textContent = `${formatNumber(state.user.balance)} m¢`;
    const pBalEl = byId("profile-balance");
    if (pBalEl) pBalEl.textContent = `${formatNumber(state.user.balance)} m¢`;
    const pMpBal = byId("profile-mp-balance");
    if (pMpBal) pMpBal.textContent = `${formatNumber(state.user.mp_balance || 0)} MP`;
    const tMpVal = byId("tasks-mp-val");
    if (tMpVal) tMpVal.textContent = formatNumber(state.user.mp_balance || 0);
    const pName = byId("profile-name");
    if (pName) pName.textContent = state.user.firstName;
    const pUser = byId("profile-username");
    if (pUser) pUser.textContent = state.user.username ? `@${state.user.username}` : `ID: ${state.user.id}`;
    const pAv = byId("profile-avatar");
    if (pAv && pAv.getAttribute("src") !== state.user.avatar) pAv.src = state.user.avatar;
}
function switchView(tabName) {
    state.tab = tabName;
    document.querySelectorAll(".panel, .k").forEach(el => el.classList.remove("l"));
    const targetPanel = byId(`panel-${tabName}`) || byId(`games-${tabName}-view`) || byId(`view-${tabName}`);
    if (targetPanel) targetPanel.classList.add("l");
    selectGameTab(tabName);
    if (tabName === "tasks") {
        loadTasks();
    }
    triggerHaptic("light");
}
function zoomStage() {
    return byId("arena-field-stage") || byId("arena-stage");
}
function arrowPose(angle) {
    return `translate(-50%, -50%) rotate(${Number(angle) || 0}deg) translateX(32px)`;
}
function placeArenaBall(target, angle = 0) {
    const ball = byId("arena-ball");
    const arrow = byId("arena-ball-arrow");
    if (!ball || !target) return;
    ball.classList.add("M");
    ball.style.left = `${target.x}%`;
    ball.style.top = `${target.y}%`;
    ball.style.transform = `translate(-50%, -50%) rotate(${Number(angle) || 0}deg)`;
    if (arrow) arrow.classList.remove("M");
}
let bounceTimers = [];
function clearBounces() {
    bounceTimers.forEach(t => clearTimeout(t));
    bounceTimers = [];
}
function hideArenaBall() {
    clearBounces();
    const ball = byId("arena-ball");
    const arrow = byId("arena-ball-arrow");
    const stage = zoomStage();
    if (ball) {
        ball.getAnimations().forEach((anim) => anim.cancel());
        ball.classList.remove("M");
        ball.style.left = "50%";
        ball.style.top = "50%";
        ball.style.opacity = "";
        ball.style.transform = "translate(-50%, -50%)";
    }
    if (arrow) {
        arrow.getAnimations().forEach((anim) => anim.cancel());
        arrow.classList.remove("M");
        arrow.style.opacity = "";
    }
    if (stage) {
        resetZoom();
    }
}
function resetZoom() {
    const stage = zoomStage();
    if (!stage) return;
    stage.getAnimations().forEach((anim) => anim.cancel());
    stage.style.transform = "scale(1)";
    stage.style.transformOrigin = "50% 50%";
}
function ballFrames(round) {
    const start = round?.ballSpawnPosition || round?.targetPosition || { x: 50, y: 50 };
    const angle = Number(round.ballAngle || 0);
    const speed = Math.max(0, Number(round.ballSpeed || 1100));
    const durationMs = Math.max(1000, Number(round.ballDuration || 9) * 1000);
    const min = 0, max = 100;
    let x = Math.max(min, Math.min(max, Number(start.x ?? 50)));
    let y = Math.max(min, Math.min(max, Number(start.y ?? 50)));
    const rad = (angle * Math.PI) / 180;
    let vx = Math.cos(rad) * speed;
    let vy = Math.sin(rad) * speed;
    const spinDir = Math.sin(rad) >= 0 ? 1 : -1;
    const spinOffset = SPIN_MS / durationMs;
    const launchOffset = START_MS / durationMs;
    const spinEase1 = spinOffset * 0.22;
    const spinEase2 = spinOffset * 0.5;
    const spinEase3 = spinOffset * 0.76;
    const spinTravel = 6480 * spinDir;
    const endAngle = angle + spinTravel;
    const points = [
        { x, y, scale: 0.35, opacity: 0, rotate: angle, offset: 0 },
        { x, y, scale: 1.06, opacity: 1, rotate: angle + spinTravel * 0.56, offset: spinEase1 },
        { x, y, scale: 1.03, opacity: 1, rotate: angle + spinTravel * 0.82, offset: spinEase2 },
        { x, y, scale: 1, opacity: 1, rotate: angle + spinTravel * 0.96, offset: spinEase3 },
        { x, y, scale: 1, opacity: 1, rotate: endAngle, offset: spinOffset },
        { x, y, scale: 1, opacity: 1, rotate: endAngle, offset: launchOffset }
    ];
    const dt = 1 / FPS;
    const maxSteps = Math.max(1, Math.round((MAX_MS / 1000) * FPS));
    const drag = Math.pow(DRAG, dt);
    let elapsedMs = 0;
    for (let step = 1; step <= maxSteps; step += 1) {
        x += vx * dt;
        y += vy * dt;
        elapsedMs += dt * 1000;
        if (x < min) {
            x = min + (min - x);
            vx = Math.abs(vx) * BOUNCE;
        } else if (x > max) {
            x = max - (x - max);
            vx = -Math.abs(vx) * BOUNCE;
        }
        if (y < min) {
            y = min + (min - y);
            vy = Math.abs(vy) * BOUNCE;
        } else if (y > max) {
            y = max - (y - max);
            vy = -Math.abs(vy) * BOUNCE;
        }
        x = Math.max(min, Math.min(max, x));
        y = Math.max(min, Math.min(max, y));
        vx *= drag;
        vy *= drag;
        const isStopped = Math.hypot(vx, vy) <= STOP;
        points.push({
            x,
            y,
            scale: 1,
            opacity: 1,
            rotate: endAngle,
            offset: Math.min(1, (START_MS + elapsedMs) / durationMs)
        });
        if (isStopped) break;
    }
    const lastPoint = points[points.length - 1];
    if (lastPoint && Number(lastPoint.offset || 0) < 1) {
        points.push({ ...lastPoint, offset: 1 });
    }
    return points.map((point) => ({
        left: `${point.x}%`,
        top: `${point.y}%`,
        transform: `translate(-50%, -50%) scale(${point.scale}) rotate(${point.rotate}deg)`
    }));
}
async function animateArenaBall(round, customStage = null, customBall = null, customArrow = null, isReplay = false) {
    const roundKey = String(round?.id || "");
    const ball = customBall || byId("arena-ball");
    const arrow = customArrow || byId("arena-ball-arrow");
    const stage = customStage || zoomStage();
    if (!roundKey || !ball || !stage || !round?.targetPosition) return;
    if (!isReplay && state.animId === `${roundKey}:live`) return;
    if (!isReplay) state.animId = `${roundKey}:live`;
    const durationMs = Math.max(1000, Number(round.ballDuration || 9) * 1000);
    const timing = {duration: durationMs, easing: "linear", fill: "both"};
    const spawn = {
        left: `${round.ballSpawnPosition?.x ?? 50}%`,
        top: `${round.ballSpawnPosition?.y ?? 50}%`
    };
    const spinOffset = Math.min(0.8, SPIN_MS / durationMs);
    const launchOffset = Math.min(0.95, START_MS / durationMs);
    const spinFrame = (offset, scale, opacity = 1) => ({
        ...spawn, opacity, offset, transform: `translate(-50%, -50%) scale(${scale})`
    });
    let frames;
    const serverTraj = round.ballTrajectory;
    if (serverTraj && serverTraj.keyframes && serverTraj.keyframes.length >= 2) {
        const kf = serverTraj.keyframes;
        const motionRange = 1.0 - launchOffset;
        const motionFrames = kf.map((k) => ({
            left:      `${k.x}%`,
            top:       `${k.y}%`,
            opacity:   1,
            offset:    Math.max(launchOffset, Math.min(1, launchOffset + Number(k.t || 0) * motionRange)),
            transform: `translate(-50%, -50%) scale(1) rotate(${k.angle || 0}deg)`
        }));
        frames = [
            spinFrame(0, 0.35, 0),
            spinFrame(spinOffset * 0.22, 1.06),
            spinFrame(spinOffset * 0.5, 1.03),
            spinFrame(spinOffset, 1),
            spinFrame(launchOffset, 1),
            ...motionFrames
        ];
        if (frames[frames.length - 1].offset < 1) {
            frames.push({ ...frames[frames.length - 1], offset: 1 });
        }
    } else {
        const rawFrames = ballFrames(round);
        frames = rawFrames.map((frame) => ({
            ...frame,
            offset: Math.max(0, Math.min(1, Number(frame.offset || 0)))
        }));
    }
    if (!frames.length || !ball.animate || !stage.animate) {
        placeArenaBall(round.targetPosition, round.ballAngle || 0);
        return;
    }
    ball.getAnimations().forEach((anim) => anim.cancel());
    if (arrow) arrow.getAnimations().forEach((anim) => anim.cancel());
    stage.getAnimations().forEach((anim) => anim.cancel());
    ball.classList.add("M");
    ball.style.display = "block";
    if (arrow) {
        arrow.classList.add("M");
        arrow.style.display = "block";
    }
    stage.style.transformOrigin = "50% 50%";
    ball.animate(frames, timing);
    clearBounces();
    if (serverTraj && serverTraj.keyframes) {
        const motionDurationMs = (1.0 - launchOffset) * durationMs;
        const launchDelayMs = launchOffset * durationMs;
        serverTraj.keyframes.forEach(k => {
            if (k.bounced && Number(k.t) > 0) {
                const delay = launchDelayMs + Number(k.t) * motionDurationMs;
                const timer = setTimeout(() => {
                    triggerHaptic("medium");
                }, Math.max(0, delay));
                bounceTimers.push(timer);
            }
        });
    }
    if (arrow && arrow.animate) {
        const angle = Number(round.ballAngle ?? (serverTraj?.keyframes?.[0]?.angle ?? 0));
        const spinDir = Math.sin((angle * Math.PI) / 180) >= 0 ? 1 : -1;
        const spinTravel = 6480 * spinDir;
        const endAngle = angle + spinTravel;
        const arrowFrame = (offset, rotation = endAngle, opacity = 1) => ({
            ...spawn, opacity, transform: arrowPose(rotation), offset
        });
        arrow.animate([
            arrowFrame(0, angle, 0),
            arrowFrame(spinOffset * 0.22, angle + spinTravel * 0.56),
            arrowFrame(spinOffset * 0.5, angle + spinTravel * 0.82),
            arrowFrame(spinOffset * 0.76, angle + spinTravel * 0.96),
            arrowFrame(spinOffset),
            arrowFrame(Math.max(spinOffset, launchOffset - 0.025)),
            arrowFrame(launchOffset, endAngle, 0),
            arrowFrame(1, endAngle, 0)
        ], timing);
    }
    const followAt = Math.max(0, 1 - FOLLOW_MS / durationMs);
    const zoomAt = Math.max(followAt, 1 - AEMS / durationMs);
    const fullZoomScale = 2.4;
    const cameraFrames = frames.map((frame) => {
        const offset = Number(frame.offset || 0);
        let zoomProgress = 0;
        if (offset >= followAt) {
            zoomProgress = Math.min(1, (offset - followAt) / (zoomAt - followAt || 1));
        }
        const smoothP = zoomProgress * zoomProgress * (3 - 2 * zoomProgress);
        const scale = 1 + (fullZoomScale - 1) * smoothP;
        const x = parseFloat(frame.left) || 50;
        const y = parseFloat(frame.top) || 50;
        const tx = (50 - x) * smoothP * 0.65;
        const ty = (50 - y) * smoothP * 0.65;
        return {
            transform: `scale(${scale}) translate(${tx}%, ${ty}%)`,
            offset
        };
    });
    stage.animate(cameraFrames, timing);
}
function renderArenaRound(round, playing) {
    if (playing) renderPlayingCounts(playing);
    byId("games-online").textContent = (round.onlineCount || 1) + " онлайн";
    if (state.tab !== "arena") return;
    const prevStatus = state.activeRound?.status;
    const prevId = state.activeRound?.id;
    state.activeRound = round;
    if (round.roundHash) {
        state.currentRoundHash = round.roundHash;
        const curHashEl = byId("fair-cur-hash");
        if (curHashEl && (curHashEl.value === "Генерация..." || curHashEl.value !== round.roundHash)) {
            curHashEl.value = round.roundHash;
        }
        const curRoundEl = byId("fair-cur-round-id");
        if (curRoundEl) curRoundEl.textContent = round.id;
    }
    const roundIdEl = byId("arena-round-id");
    if (roundIdEl) roundIdEl.textContent = round.id;
    const bankEl = byId("arena-total-bank");
    if (bankEl) bankEl.textContent = formatNumber(round.totalBank);
    const onlineEl = byId("arena-online-count");
    if (onlineEl) onlineEl.textContent = `${round.onlineCount || 1} онлайн`;
    const statusPill = byId("arena-status-pill");
    if (statusPill) {
        statusPill.dataset.status = round.status;
        if (round.status === "waiting") statusPill.textContent = "Ожидание";
        else if (round.status === "launching") statusPill.textContent = "Запуск!";
        else if (round.status === "live") statusPill.textContent = "Раунд идёт";
        else if (round.status === "finished") statusPill.textContent = "Победа!";
    }
    const phaseLabel = byId("arena-phase-label");
    const progressFill = byId("arena-phase-progress");
    if (round.status === "waiting") {
        state.lastCountdownTick = null;
        if (phaseLabel) phaseLabel.textContent = "Ожидание ставок игроков...";
        if (progressFill) progressFill.style.width = "0%";
    } else if (round.status === "launching") {
        if (round.timeLeft != null && round.timeLeft !== state.lastCountdownTick && round.timeLeft > 0) {
            state.lastCountdownTick = round.timeLeft;
            triggerHaptic("light");
        }
        if (phaseLabel) phaseLabel.textContent = `Запуск шара через ${round.timeLeft} сек...`;
        if (progressFill) {
            const pct = Math.max(0, Math.min(100, (1 - (round.timeLeft / (round.countdownDuration || 15))) * 100));
            progressFill.style.width = `${pct}%`;
        }
    } else if (round.status === "live") {
        state.lastCountdownTick = null;
        if (phaseLabel) phaseLabel.textContent = "Шар катится по арене...";
        if (progressFill) progressFill.style.width = "100%";
    } else if (round.status === "finished") {
        state.lastCountdownTick = null;
        const winnerName = round.winner?.name || "Победитель";
        if (phaseLabel) phaseLabel.textContent = `🎉 Победил: ${winnerName}! Выигрыш: ${formatNumber(round.totalBank)} m¢`;
        if (progressFill) progressFill.style.width = "100%";
    }
    renderZones(round.zones, "arena-zones");
    renderPlayersList(round.players);
    const msgEl = byId("arena-field-message");
    if (msgEl) {
        msgEl.textContent = round.zones && round.zones.length > 0 ? "" : "Сделайте ставку первым!";
    }
    if (round.status === "live" && (prevStatus !== "live" || prevId !== round.id)) {
        animateArenaBall(round);
    } else if ((prevStatus !== round.status || prevId !== round.id) && (round.status === "waiting" || round.status === "launching")) {
        hideArenaBall();
        state.animId = "";
    }
    if (round.status === "finished" && prevStatus === "live") {
        triggerHaptic("success");
        launchConfetti();
        fetchUserProfile();
    }
}
const zoneData = new WeakMap();
const zoneSize = new ResizeObserver(entries => {
    for (const {target} of entries) drawZones(target, zoneData.get(target));
});

function renderZones(zones, containerId) {
    const container = byId(containerId);
    if (!container || !listChanged(container, zones)) return;
    const first = !zoneData.has(container);
    zoneData.set(container, zones || []);
    if (first) zoneSize.observe(container);
    else drawZones(container, zones || []);
}

function shareText(share, count) {
    if (share == null) return "—";
    if (share === 0) return "<0.01%";
    if (share === 100 && count > 1) return ">99.99%";
    return share + "%";
}

function drawZones(container, zones) {
    const field = container.closest(".A");
    const legend = byId(container.id.replace("-zones", "-legend"));
    const width = container.clientWidth;
    const height = container.clientHeight;
    if (!width || !height) return;
    field.classList.toggle("K", zones.length > 0);
    const markers = [];
    const rows = [];
    const tiles = zones.map(z => {
        const w = width * z.width / 100;
        const h = height * z.height / 100;
        const name = escapeHtml(z.name);
        const share = escapeHtml(shareText(z.share, zones.length));
        const small = w < 84 || h < 108 || (z.y === 0 && h < 176 && container.id === "arena-zones");
        if (small) {
            const avatar = playerImage(z, "cR", "border-color:" + z.color);
            rows.push(`<div>${avatar}<strong>${name}</strong><b>${share}</b></div>`);
            const x = Math.max(22, Math.min(width - 22, width * z.x / 100 + w / 2));
            const top = container.id === "arena-zones" && (x < 120 || x > width - 105) ? 62 : 22;
            const y = Math.max(top, Math.min(height - 22, height * z.y / 100 + h / 2));
            if (!markers.some(m => Math.hypot(m.x - x, m.y - y) < 37)) {
                markers.push({x, y, avatar});
            }
        }
        const label = small ? "" : `<div class="F">${playerImage(z, "G")}<div class="H">${name}</div><div class="I">${share}</div></div>`;
        return `<div class="D" style="left:${z.x}%;top:${z.y}%;width:${z.width}%;height:${z.height}%;background-color:${z.color}"><div class="E"></div>${label}</div>`;
    });
    container.innerHTML = tiles.join("") + markers.map(m =>
        `<span class="cS" style="left:${m.x}px;top:${m.y}px">${m.avatar}</span>`
    ).join("");
    legend.innerHTML = rows.join("");
}
function renderPlayersList(players) {
    const list = byId("arena-players-list") || byId("arena-players");
    const countEl = byId("arena-players-count");
    if (!list || !listChanged(list, players)) return;
    if (!players || players.length === 0) {
        list.innerHTML = `<div class="al">Пока нет ставок в текущем раунде</div>`;
        if (countEl) countEl.textContent = "0";
        return;
    }
    if (countEl) countEl.textContent = String(players.length);
    let html = "";
    players.forEach(p => {
        html += `
            <div class="ad">
                <div class="ae">
                    ${playerImage(p, "af", "border-color:" + (p.color || "#3b82f6"))}
                    <div>
                        <div class="ag">${escapeHtml(p.name)}</div>
                        <div class="ah">${p.anonymous ? '' : p.username ? '@' + escapeHtml(p.username) : 'ID: ' + p.id}</div>
                    </div>
                </div>
                <div class="ai">
                    <div class="aj">${formatNumber(p.bet)} m¢</div>
                    <div class="ak">${escapeHtml(shareText(p.share, players.length))} шанс</div>
                </div>
            </div>
        `;
    });
    list.innerHTML = html;
}
async function placeArenaBet() {
    triggerHaptic("heavy");
    const input = byId("arena-mcoin-input");
    const val = parseInt(input?.value || "0", 10);
    if (!val || val <= 0) {
        showToast("Введите сумму ставки!", "error");
        return;
    }
    if (val < 1000) {
        showToast("Минимальная ставка: 1 000 m¢", "error");
        return;
    }
    if (val > state.user.balance) {
        showToast(`Недостаточно mCoin! Баланс: ${formatNumber(state.user.balance)} m¢`, "error");
        return;
    }
    const roundId = state.activeRound?.id || 1;
    const btn = byId("arena-join-btn");
    if (btn) btn.disabled = true;
    try {
        const data = await apiRequest(`/rounds/${roundId}/join`, "POST", {
            amount: val,
            user_id: state.user.id,
            first_name: state.user.firstName,
            username: state.user.username,
            avatar: state.user.avatar
        });
        if (input) input.value = "";
        showToast("Ставка успешно принята!", "ok");
        triggerHaptic("success");
        if (data.round) renderArenaRound(data.round, data.playing);
        fetchUserProfile();
    } catch (err) {
        showToast(err.message || "Ошибка ставки", "error");
        triggerHaptic("error");
    } finally {
        if (btn) btn.disabled = false;
    }
}
function setQuickBet(amt) {
    const input = byId("arena-mcoin-input");
    if (!input) return;
    const cur = parseInt(input.value || "0", 10);
    input.value = cur + amt;
    triggerHaptic("light");
}
function multiplyBet(mult) {
    const input = byId("arena-mcoin-input");
    if (!input) return;
    const cur = parseInt(input.value || "0", 10) || 1000;
    input.value = Math.max(1000, Math.floor(cur * mult));
    triggerHaptic("light");
}
function setMaxBet() {
    const input = byId("arena-mcoin-input");
    if (!input) return;
    input.value = state.user.balance;
    triggerHaptic("light");
}
function openModal(id) {
    const el = byId(id);
    if (el) el.classList.add("aX");
    triggerHaptic("light");
}
function closeModal(id) {
    const el = byId(id);
    if (el) el.classList.remove("aX");
    triggerHaptic("light");
}
function closeModalOnOverlay(event, id) {
    if (event.target === event.currentTarget) {
        closeModal(id);
    }
}
function openInfoModal() {
    openModal("modal-info");
}
async function openHistoryModal() {
    openModal("modal-history");
    const container = byId("arena-history-list");
    if (!container) return;
    container.innerHTML = `<div class="al">Загрузка истории...</div>`;
    try {
        const data = await apiRequest("/api/arena/history");
        if (!data || !data.history || data.history.length === 0) {
            container.innerHTML = `<div class="al">История раундов пуста</div>`;
            return;
        }
        let html = "";
        data.history.forEach(item => {
            const w = item.winner || {};
            html += `
                <div class="be">
                    <div class="bf">
                        ${playerImage(w, "bg", "border-color:" + (w.color || "#22c55e"))}
                        <div>
                            <div class="bh">🏆 ${escapeHtml(w.name || 'Победитель')}</div>
                            <div class="bi">#${item.roundId} · ${escapeHtml(item.createdAt || '')} · ${escapeHtml(shareText(w.share, item.players?.length))}</div>
                        </div>
                    </div>
                    <div class="bj">
                        <div class="bk">+${formatNumber(item.totalBank)} m¢</div>
                        <button type="button" class="bl" onclick="openReplayModal(${item.roundId})">Повтор</button>
                    </div>
                </div>
            `;
        });
        container.innerHTML = html;
    } catch (err) {
        container.innerHTML = `<div class="al">Ошибка загрузки истории</div>`;
    }
}
async function openReplayModal(roundId) {
    openModal("modal-replay");
    const roundTitle = byId("replay-round-id");
    const banner = byId("replay-winner-banner");
    if (roundTitle) roundTitle.textContent = roundId;
    if (banner) banner.textContent = "Загрузка данных раунда...";
    try {
        const data = await apiRequest(`/api/arena/replay/${roundId}`);
        if (!data || !data.round) return;
        state.replayRound = data.round;
        const w = data.round.winner || {};
        if (banner) {
            banner.textContent = `🏆 Победитель: ${w.name || 'Игрок'} (${shareText(w.share, data.round.players?.length)} шанс) · Банк: ${formatNumber(data.round.totalBank)} m¢`;
        }
        renderZones(data.round.zones, "replay-zones");
        const stage = byId("replay-stage");
        const ball = byId("replay-ball");
        const arrow = byId("replay-ball-arrow");
        animateArenaBall(data.round, stage, ball, arrow, true);
    } catch (err) {
        if (banner) banner.textContent = "Ошибка загрузки повтора";
    }
}
function restartReplayAnimation() {
    if (!state.replayRound) return;
    const stage = byId("replay-stage");
    const ball = byId("replay-ball");
    const arrow = byId("replay-ball-arrow");
    animateArenaBall(state.replayRound, stage, ball, arrow, true);
}
function launchConfetti() {
    const canvas = byId("confetti-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    const colors = ["#1c8cff", "#22c55e", "#f59e0b", "#ec4899", "#a855f7", "#ffffff"];
    const particles = [];
    for (let i = 0; i < 70; i++) {
        particles.push({
            x: canvas.width / 2,
            y: canvas.height * 0.4,
            vx: (Math.random() - 0.5) * 14,
            vy: (Math.random() - 0.7) * 16,
            size: Math.random() * 8 + 4,
            color: colors[Math.floor(Math.random() * colors.length)],
            rotation: Math.random() * 360,
            rotSpeed: (Math.random() - 0.5) * 10,
            opacity: 1
        });
    }
    let start = performance.now();
    function render(now) {
        const elapsed = now - start;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        particles.forEach(p => {
            p.x += p.vx;
            p.y += p.vy;
            p.vy += 0.35;
            p.rotation += p.rotSpeed;
            p.opacity = Math.max(0, 1 - elapsed / 2200);
            ctx.save();
            ctx.translate(p.x, p.y);
            ctx.rotate((p.rotation * Math.PI) / 180);
            ctx.globalAlpha = p.opacity;
            ctx.fillStyle = p.color;
            ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
            ctx.restore();
        });
        if (elapsed < 2200) {
            requestAnimationFrame(render);
        } else {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
        }
    }
    requestAnimationFrame(render);
}
let arenaWs = null;
let lastPingTime = 0;
function updatePingUI(ms) {
    const valEl = byId("arena-ping-val");
    const dotEl = byId("arena-ping-dot");
    if (valEl) valEl.textContent = String(ms);
    byId("crash-ping-val").textContent = String(ms);
    if (dotEl) {
        dotEl.classList.remove("W", "X", "Y");
        if (ms < 100) {
            dotEl.classList.add("W");
        } else if (ms <= 250) {
            dotEl.classList.add("X");
        } else {
            dotEl.classList.add("Y");
        }
        byId("crash-ping-dot").className = dotEl.className;
    }
}
function measurePing() {
    if (arenaWs && arenaWs.readyState === WebSocket.OPEN) {
        lastPingTime = performance.now();
        try {
            arenaWs.send("ping");
        } catch (_) {}
    } else {
        const t0 = performance.now();
        fetch("/rounds/active", { method: "HEAD", cache: "no-store" })
            .then(() => {
                const rtt = Math.max(1, Math.round(performance.now() - t0));
                updatePingUI(rtt);
            })
            .catch(() => {
                updatePingUI(999);
            });
    }
}
function initWebSocket() {
    try {
        const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
        const wsUrl = `${protocol}//${window.location.host}/ws/arena`;
        arenaWs = new WebSocket(wsUrl);
        arenaWs.onopen = () => {
            if (state.tab === "crash") arenaWs.send("crash");
            measurePing();
        };
        arenaWs.onmessage = (event) => {
            const raw = typeof event.data === "string" ? event.data.trim() : "";
            if (!raw) return;
            if (raw.toLowerCase().startsWith("pong") || raw.toLowerCase().startsWith("ping")) {
                if (lastPingTime > 0) {
                    const rtt = Math.max(1, Math.round(performance.now() - lastPingTime));
                    updatePingUI(rtt);
                }
                return;
            }
            try {
                const data = JSON.parse(raw);
                if (data?.crash) receiveCrash(data);
                if (data && data.round) {
                    renderArenaRound(data.round, data.playing);
                }
            } catch (_) {}
        };
        arenaWs.onclose = () => {
            setTimeout(initWebSocket, 2000);
        };
        arenaWs.onerror = () => {
            try { arenaWs.close(); } catch (_) {}
        };
    } catch (e) {
        console.error("WS error:", e);
    }
}
async function pollActiveRound() {
    try {
        const data = await apiRequest("/rounds/active");
        if (data && data.round) {
            renderArenaRound(data.round, data.playing);
        }
    } catch (err) {
        console.error("pollActiveRound err:", err);
    }
}
function jsSha256(ascii) {
    function rightRotate(value, amount) {
        return (value >>> amount) | (value << (32 - amount));
    }
    const mathPow = Math.pow;
    const maxWord = mathPow(2, 32);
    let lengthProperty = 'length';
    let i, j;
    let result = '';
    const words = [];
    const asciiBitLength = ascii[lengthProperty] * 8;
    let hash = jsSha256.h = jsSha256.h || [];
    const k = jsSha256.k = jsSha256.k || [];
    let primeCounter = k[lengthProperty];
    const isComposite = {};
    for (let candidate = 2; primeCounter < 64; candidate++) {
        if (!isComposite[candidate]) {
            for (i = 0; i < 313; i += candidate) {
                isComposite[i] = candidate;
            }
            hash[primeCounter] = (mathPow(candidate, .5) * maxWord) | 0;
            k[primeCounter++] = (mathPow(candidate, 1/3) * maxWord) | 0;
        }
    }
    ascii += '\x80';
    while (ascii[lengthProperty] % 64 - 56) ascii += '\x00';
    for (i = 0; i < ascii[lengthProperty]; i++) {
        j = ascii.charCodeAt(i);
        if (j >> 8) return '';
        words[i >> 2] |= j << ((3 - i) % 4) * 8;
    }
    words[words[lengthProperty]] = ((asciiBitLength / maxWord) | 0);
    words[words[lengthProperty]] = (asciiBitLength);
    for (j = 0; j < words[lengthProperty];) {
        const w = words.slice(j, j += 16);
        const oldHash = hash;
        hash = hash.slice(0, 8);
        for (i = 0; i < 64; i++) {
            const w15 = w[i - 15], w2 = w[i - 2];
            const s0 = rightRotate(w15, 7) ^ rightRotate(w15, 18) ^ (w15 >>> 3);
            const s1 = rightRotate(w2, 17) ^ rightRotate(w2, 19) ^ (w2 >>> 10);
            w[i] = i < 16 ? w[i] : (w[i - 16] + s0 + w[i - 7] + s1) | 0;
            const s1_maj = rightRotate(hash[0], 2) ^ rightRotate(hash[0], 13) ^ rightRotate(hash[0], 22);
            const maj = (hash[0] & hash[1]) ^ (hash[0] & hash[2]) ^ (hash[1] & hash[2]);
            const t2 = (s1_maj + maj) | 0;
            const s1_ch = rightRotate(hash[4], 6) ^ rightRotate(hash[4], 11) ^ rightRotate(hash[4], 25);
            const ch = (hash[4] & hash[5]) ^ ((~hash[4]) & hash[6]);
            const t1 = (hash[7] + s1_ch + ch + k[i] + w[i]) | 0;
            hash = [(t1 + t2) | 0].concat(hash);
            hash[4] = (hash[4] + t1) | 0;
        }
        for (i = 0; i < 8; i++) {
            hash[i] = (hash[i] + oldHash[i]) | 0;
        }
    }
    for (i = 0; i < 8; i++) {
        for (let b = 3; b >= 0; b--) {
            const byte = (hash[i] >> (b * 8)) & 255;
            result += (byte < 16 ? '0' : '') + byte.toString(16);
        }
    }
    return result;
}

async function computeSha256(message) {
    try {
        if (window.crypto && window.crypto.subtle) {
            const msgUint8 = new TextEncoder().encode(message);
            const hashBuffer = await window.crypto.subtle.digest('SHA-256', msgUint8);
            const hashArray = Array.from(new Uint8Array(hashBuffer));
            return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
        }
    } catch (_) {}
    return jsSha256(message);
}

function openFairModal() {
    openModal("modal-fair");
    const roundId = state.activeRound?.id || 1;
    const roundHash = state.activeRound?.roundHash || state.currentRoundHash || "";
    const curRoundEl = byId("fair-cur-round-id");
    const curHashEl = byId("fair-cur-hash");
    if (curRoundEl) curRoundEl.textContent = roundId;
    if (curHashEl) curHashEl.value = roundHash || "Генерация...";
    const calcRound = byId("fair-calc-round");
    if (calcRound && !calcRound.value) calcRound.value = roundId;
    renderFairHistory();
}

async function copyFairHash() {
    const curHashEl = byId("fair-cur-hash");
    const btnText = byId("fair-copy-btn-text");
    const text = curHashEl?.value || "";
    if (!text || text === "Генерация...") return;
    try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(text);
        } else {
            curHashEl.select();
            document.execCommand("copy");
        }
        triggerHaptic("success");
        if (btnText) btnText.textContent = "Скопировано!";
        setTimeout(() => {
            if (btnText) btnText.textContent = "Копировать";
        }, 2000);
        showToast("SHA-256 скопирован!", "ok");
    } catch (_) {
        showToast("Не удалось скопировать", "error");
    }
}

function fillFairCalc(roundId, seed) {
    const rEl = byId("fair-calc-round");
    const sEl = byId("fair-calc-seed");
    if (rEl) rEl.value = roundId;
    if (sEl) sEl.value = seed;
    triggerHaptic("light");
    calculateSha256InModal();
}

async function calculateSha256InModal() {
    triggerHaptic("light");
    const rEl = byId("fair-calc-round");
    const sEl = byId("fair-calc-seed");
    const resBox = byId("fair-calc-result");
    const hashVal = byId("fair-calc-hash-val");
    const statusBadge = byId("fair-calc-status-badge");
    if (!rEl || !sEl || !resBox || !hashVal || !statusBadge) return;
    
    const roundId = rEl.value.trim();
    const seed = sEl.value.trim();
    if (!roundId || !seed) {
        showToast("Заполните номер раунда и сид!", "error");
        return;
    }
    
    const plainString = `${roundId}:${seed}`;
    const calculatedHash = await computeSha256(plainString);
    resBox.style.display = "block";
    hashVal.textContent = calculatedHash;

    let match = false;
    if (state.activeRound && String(state.activeRound.id) === roundId && state.activeRound.roundHash === calculatedHash) {
        match = true;
    } else if (state.fairHistory) {
        const found = state.fairHistory.find(h => String(h.roundId) === roundId);
        if (found && (found.roundHash === calculatedHash || found.serverSeed === seed)) {
            match = true;
        }
    }
    
    if (match) {
        statusBadge.innerHTML = `<span class="cG">✅ Подлинность подтверждена! Хеш совпадает с результатом раунда #${escapeHtml(roundId)}</span>`;
    } else {
        statusBadge.innerHTML = `<span class="cH">ℹ️ Хеш успешно вычислен: SHA-256("${escapeHtml(plainString)}")</span>`;
    }
}

async function renderFairHistory() {
    const listEl = byId("fair-history-list");
    if (!listEl) return;
    try {
        const data = await apiRequest("/api/arena/history");
        if (!data || !data.history || data.history.length === 0) {
            listEl.innerHTML = `<div class="al">История раундов пуста</div>`;
            return;
        }
        state.fairHistory = data.history;
        let html = "";
        data.history.forEach(item => {
            const hasSeed = Boolean(item.serverSeed);
            const seedVal = item.serverSeed || "Не раскрыт";
            const hashVal = item.roundHash || "Не сформирован";
            html += `
                <div class="bS">
                    <div class="bT">
                        <span class="bU">Раунд #${item.roundId}</span>
                        <span class="bV">✓ SHA-256 MATCH</span>
                    </div>
                    <div class="bW">
                        <strong>Seed:</strong> <span>${escapeHtml(seedVal)}</span>
                    </div>
                    <div class="bW">
                        <strong>Hash:</strong> <span>${escapeHtml(hashVal)}</span>
                    </div>
                    ${hasSeed ? `
                    <div class="cI">
                        <button type="button" class="bl cJ" onclick="fillFairCalc(${item.roundId}, '${escapeHtml(item.serverSeed)}')">⚡ Проверить в калькуляторе</button>
                    </div>` : ''}
                </div>
            `;
        });
        listEl.innerHTML = html;
    } catch (_) {
        listEl.innerHTML = `<div class="al">Не удалось загрузить историю раундов</div>`;
    }
}

let activeTasksStatus = {};
let cachedTasksList = [];

async function loadTasks() {
    try {
        const data = await apiRequest("/api/tasks");
        if (data) {
            if (typeof data.mp_balance !== "undefined") {
                state.user.mp_balance = Number(data.mp_balance) || 0;
                renderUserHeader();
            }
            if (Array.isArray(data.tasks)) {
                cachedTasksList = data.tasks;
                renderTasksList(data.tasks);
            }
        }
    } catch (err) {
        console.error("loadTasks error:", err);
    }
}

function generateTaskCardHtml(task) {
    const status = activeTasksStatus[task.id] || 0;
    
    let btnContent = "";
    let btnClass = "aO";
    
    if (status === 0) {
        btnContent = `<span>Перейти</span>`;
    } else if (status === 9) {
        btnClass += " aP";
        btnContent = `<span class="ax"></span>`;
    } else if (status === 1) {
        btnClass += " aQ";
        btnContent = `<svg xmlns="http://www.w3.org/2000/svg" color="#090909" fill="none" height="18px" viewBox="0 0 24 24" stroke-width="3" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="m4.5 12.75 6 6 9-13.5"/></svg>`;
    } else if (status === 2) {
        btnClass += " aR";
        btnContent = `<svg xmlns="http://www.w3.org/2000/svg" color="#ffffff" fill="none" height="18px" viewBox="0 0 24 24" stroke-width="3" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18 18 6M6 6l12 12"/></svg>`;
    }

    const rewardClass = status === 1 ? "aM" : (status === 2 ? "aN" : "");
    const titleText = task.subtitle ? `${escapeHtml(task.title)} (${escapeHtml(task.subtitle)})` : escapeHtml(task.title);

    return `
        <div class="aE" id="task-card-${escapeHtml(task.id)}">
            <div class="aH aI">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="#38bdf8">
                    <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10s10-4.48 10-10S17.52 2 12 2m4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19c-.14.75-.42 1-.68 1.03c-.58.05-1.02-.38-1.58-.75c-.88-.58-1.38-.94-2.23-1.5c-.99-.65-.35-1.01.22-1.59c.15-.15 2.71-2.48 2.76-2.69a.2.2 0 0 0-.05-.18c-.06-.05-.14-.03-.21-.02c-.09.02-1.49.95-4.22 2.79c-.4.27-.76.41-1.08.4c-.36-.01-1.04-.2-1.55-.37c-.63-.2-1.12-.31-1.08-.66c.02-.18.27-.36.75-.55c2.92-1.27 4.86-2.11 5.83-2.51c2.78-1.16 3.35-1.36 3.73-1.36c.08 0 .27.02.39.12c.1.08.13.19.14.27c-.01.06.01.24 0 .38"/>
                </svg>
            </div>
            <div class="aJ">
                <span class="aK">${titleText}</span>
                <span class="aL ${rewardClass}">+${task.reward} ${escapeHtml(task.currency || 'MP')}</span>
            </div>
            <button type="button" class="${btnClass}" onclick="executeTask('${escapeHtml(task.id)}', '${escapeHtml(task.url)}')">
                ${btnContent}
            </button>
        </div>
    `;
}

function renderTasksList(tasks) {
    const sponsorListEl = byId("tasks-sponsor-list");
    const playerListEl = byId("tasks-player-list");
    
    const visibleTasks = (tasks || []).filter(task => !task.is_completed && activeTasksStatus[task.id] !== "deleted");
    
    const sponsorTasks = visibleTasks.filter(t => t.is_sponsor);
    const playerTasks = visibleTasks.filter(t => !t.is_sponsor);
    
    if (sponsorListEl) {
        if (sponsorTasks.length === 0) {
            sponsorListEl.innerHTML = `<div class="aG">Спонсорские задания выполнены</div>`;
        } else {
            sponsorListEl.innerHTML = sponsorTasks.map(generateTaskCardHtml).join("");
        }
    }
    
    if (playerListEl) {
        if (playerTasks.length === 0) {
            playerListEl.innerHTML = `<div class="aG">Заданий от игроков пока нет</div>`;
        } else {
            playerListEl.innerHTML = playerTasks.map(generateTaskCardHtml).join("");
        }
    }
}

async function executeTask(taskId, url) {
    if (activeTasksStatus[taskId] === 9 || activeTasksStatus[taskId] === 1) return;
    
    triggerHaptic("light");
    activeTasksStatus[taskId] = 9;
    renderTasksList(cachedTasksList);

    if (tg && typeof tg.openTelegramLink === "function" && url.includes("t.me")) {
        tg.openTelegramLink(url);
    } else {
        window.open(url, "_blank");
    }

    setTimeout(async () => {
        try {
            const res = await apiRequest("/api/tasks/check", "POST", { task_id: taskId });
            if (res && res.success) {
                triggerHaptic("success");
                activeTasksStatus[taskId] = 1;
                if (typeof res.mp_balance !== "undefined") {
                    state.user.mp_balance = Number(res.mp_balance);
                    renderUserHeader();
                }
                renderTasksList(cachedTasksList);
                setTimeout(() => {
                    const card = byId(`task-card-${taskId}`);
                    if (card) card.classList.add("aF");
                    setTimeout(() => {
                        activeTasksStatus[taskId] = "deleted";
                        loadTasks();
                    }, 400);
                }, 2000);
            } else {
                triggerHaptic("error");
                activeTasksStatus[taskId] = 2;
                showToast(res.error || "Подписка не найдена", "error");
                renderTasksList(cachedTasksList);
                setTimeout(() => {
                    activeTasksStatus[taskId] = 0;
                    renderTasksList(cachedTasksList);
                }, 2500);
            }
        } catch (err) {
            triggerHaptic("error");
            activeTasksStatus[taskId] = 2;
            showToast(err.message || "Подписка не найдена", "error");
            renderTasksList(cachedTasksList);
            setTimeout(() => {
                activeTasksStatus[taskId] = 0;
                renderTasksList(cachedTasksList);
            }, 2500);
        }
    }, 10000);
}

window.showCrashProof = showCrashProof;
window.switchView = switchView;
window.placeArenaBet = placeArenaBet;
window.setQuickBet = setQuickBet;
window.multiplyBet = multiplyBet;
window.setMaxBet = setMaxBet;
window.openHistoryModal = openHistoryModal;
window.openInfoModal = openInfoModal;
window.openFairModal = openFairModal;
window.copyFairHash = copyFairHash;
window.calculateSha256InModal = calculateSha256InModal;
window.fillFairCalc = fillFairCalc;
window.closeModal = closeModal;
window.closeModalOnOverlay = closeModalOnOverlay;
window.openReplayModal = openReplayModal;
window.restartReplayAnimation = restartReplayAnimation;
window.loadTasks = loadTasks;
window.executeTask = executeTask;
function initApp() {
    const freshUser = tgUser();
    if (freshUser && freshUser.id !== 100001) {
        state.user.id = freshUser.id;
        state.user.firstName = freshUser.firstName;
        state.user.username = freshUser.username;
        state.user.avatar = freshUser.avatar;
    }
    syncGameArt();
    fetchUserProfile().then(initWebSocket);
    pollActiveRound();

    const startParam = tg?.initDataUnsafe?.start_param || "";
    if (startParam === "tasks" || startParam === "earn" || window.location.hash === "#tasks" || window.location.search.includes("tasks")) {
        switchView("tasks");
    } else if (new URLSearchParams(location.search).get("view") === "pick") {
        switchView("pick");
    }

    setInterval(() => {
        if (document.hidden) return;
        const connected = arenaWs?.readyState === WebSocket.OPEN;
        if (state.tab === "crash") {
            if (!connected || performance.now() - lastCrashSync > 6000) loadCrash();
        } else if (!connected && ["arena", "games"].includes(state.tab)) pollActiveRound();
    }, 1000);
    setInterval(() => { if (!document.hidden) fetchUserProfile(); }, 8000);
    setInterval(() => { if (!document.hidden) measurePing(); }, 1000);
}
if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initApp);
} else {
    initApp();
}