window.minesPick = {
    load: () => apiRequest("/api/pick"),
    play: body => apiRequest("/api/pick/play", "POST", body),
    back: () => switchView("games"),
    profile: () => switchView("profile"),
    earn: () => switchView("tasks")
};

function pickView(active) {
    const current = document.getElementById("pick-frame");
    if (active === Boolean(current)) return;
    const back = window.Telegram?.WebApp?.BackButton;
    if (!active) {
        current.remove();
        back?.offClick(window.minesPick.back);
        back?.hide();
        fetchUserProfile();
        return;
    }
    const frame = document.createElement("iframe");
    frame.id = "pick-frame";
    frame.title = "Кирка";
    frame.src = "/app/pick";
    document.body.append(frame);
    back?.onClick(window.minesPick.back);
    back?.show();
}
