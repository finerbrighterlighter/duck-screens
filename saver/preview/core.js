// Saver runner. Each mode: Saver.mode(name, { set, title, seconds, setup(stage, W, H), draw(t) }).
// draw(t) must depend only on t (seconds since the mode started) and on state made in setup,
// so ?t= can freeze any frame for a screenshot.
// Heavy modes may add <canvas class="mode-layer"> to document.body (position fixed, inset 0, z-index 1,
// pointer-events none); the runner removes it when the mode changes. The SVG stage stays underneath.
// URL: ?set=duck|classic|mac  ?mode=name (loop one mode)  ?order=a,b,c  ?t=12.5 (freeze one frame)
//      ?clean=1 (no label, no controls: for a real screensaver)
// A mode joins a set with def.set ("duck" when not given).
// Controls: a bar with set, previous, pause, next and speed; it shows on mouse move or tap and hides
// after 3 s. Keys: ← → mode, space pause, F speed (1×, 2×, 4×), 1 2 3 set.
const Saver = (() => {
  const modes = [];
  const byName = {};
  const q = new URLSearchParams(location.search);
  const SETS = [["duck", "Duck"], ["classic", "Classic"], ["mac", "Mac"]];
  const SPEEDS = [1, 2, 4];
  let stage, hud, ui, idx = 0, cur = null, paused = false, switching = false;
  let set = q.get("set") || "duck", speed = 1, vt = 0, last = 0;

  function mode(name, def) { def.name = name; modes.push(def); byName[name] = def; }

  function size() { return [window.innerWidth, window.innerHeight]; }

  function list() {
    if (q.get("mode")) return [byName[q.get("mode")]];
    if (q.get("order")) return q.get("order").split(",").map((n) => byName[n]).filter(Boolean);
    return modes.filter((m) => (m.set || "duck") === set);
  }

  function begin(i) {
    idx = (i + list().length) % list().length;
    cur = list()[idx];
    const [W, H] = size();
    stage.setAttribute("viewBox", `0 0 ${W} ${H}`);
    stage.innerHTML = "";
    // A mode may add its own <canvas class="mode-layer"> (fixed, full screen) for heavy drawing; remove the last one's.
    document.querySelectorAll(".mode-layer").forEach((e) => e.remove());
    cur.setup(stage, W, H);
    hud.textContent = `${idx + 1}/${list().length} · ${cur.title || cur.name}`;
    vt = 0;
    paint();
  }

  // Fade out, switch, fade in. No mode draws while switching (a mode must never see a negative t).
  function next(step = 1, to = null) {
    if (switching) return;
    switching = true;
    stage.style.opacity = 0;
    document.querySelectorAll(".mode-layer").forEach((e) => { e.style.transition = "opacity .6s"; e.style.opacity = 0; });
    setTimeout(() => { begin(to === null ? idx + step : to); stage.style.opacity = 1; switching = false; }, 600);
  }

  function chooseSet(s) {
    if (s === set && !q.get("mode") && !q.get("order")) return;
    set = s; q.delete("mode"); q.delete("order"); q.set("set", s);
    history.replaceState(null, "", "?" + q.toString());
    next(0, 0);
  }

  function togglePause() { paused = !paused; paint(); }
  function cycleSpeed() { speed = SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length]; paint(); }

  // Virtual time: real frame time × speed, so pause and fast forward never jump.
  // A long gap (hidden tab) counts as at most 0.1 s.
  function loop(now) {
    requestAnimationFrame(loop);   // schedule first: an error in a mode must not stop the loop
    const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
    last = now;
    if (paused || switching) return;
    vt += dt * speed;
    try {
      cur.draw(vt);
    } catch (e) {
      hud.textContent = `${cur.name}: ${e.message}`;
      console.error(e);
    }
    if (!q.get("mode") && vt > (cur.seconds || 30)) next();
  }

  // ---------- controls ----------
  function buildUI() {
    const css = document.createElement("style");
    css.textContent = `
      #ctl { position: fixed; right: 18px; bottom: 18px; z-index: 3; display: flex; gap: 6px;
             align-items: center; padding: 6px; border-radius: 14px; background: rgba(13,17,23,.72);
             backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px); font: 500 13px "JetBrains Mono", monospace;
             color: #e8e8e8; transition: opacity .4s; cursor: default; user-select: none; }
      #ctl.hide { opacity: 0; pointer-events: none; }
      #ctl button { font: inherit; color: inherit; background: transparent; border: 0; border-radius: 9px;
                    min-width: 40px; height: 36px; padding: 0 10px; cursor: pointer; }
      #ctl button:hover { background: rgba(255,255,255,.12); }
      #ctl button.on { background: #ffdc00; color: #0d1117; }
      #ctl .sep { width: 1px; height: 22px; background: rgba(255,255,255,.18); margin: 0 4px; }
      #ctl .name { padding: 0 8px; min-width: 9em; text-align: center; color: #b9bcc2; white-space: nowrap; }
      body.ui-idle { cursor: none; }`;
    document.head.appendChild(css);
    ui = document.createElement("div");
    ui.id = "ctl";
    ui.innerHTML =
      SETS.map(([s, label], i) => `<button data-set="${s}" title="${label} set (${i + 1})">${label}</button>`).join("") +
      `<span class="sep"></span>` +
      `<button data-a="prev" title="Previous (←)" aria-label="Previous">⏮</button>` +
      `<button data-a="pause" title="Pause (space)" aria-label="Pause">⏸</button>` +
      `<button data-a="next" title="Next (→)" aria-label="Next">⏭</button>` +
      `<button data-a="speed" title="Speed (F)" aria-label="Speed">1×</button>` +
      `<span class="sep"></span><span class="name"></span>`;
    document.body.appendChild(ui);
    ui.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.set) chooseSet(b.dataset.set);
      else if (b.dataset.a === "prev") next(-1);
      else if (b.dataset.a === "next") next(1);
      else if (b.dataset.a === "pause") togglePause();
      else if (b.dataset.a === "speed") cycleSpeed();
      wake();
    });
    let timer = 0;
    const wake = () => {
      ui.classList.remove("hide"); document.body.classList.remove("ui-idle");
      clearTimeout(timer);
      timer = setTimeout(() => { if (!ui.matches(":hover")) { ui.classList.add("hide"); document.body.classList.add("ui-idle"); } }, 3000);
    };
    ["mousemove", "pointerdown", "touchstart"].forEach((ev) => addEventListener(ev, wake, { passive: true }));
    wake();
  }

  function paint() {
    if (!ui) return;
    ui.querySelectorAll("[data-set]").forEach((b) => b.classList.toggle("on", !q.get("mode") && !q.get("order") && b.dataset.set === set));
    const p = ui.querySelector('[data-a="pause"]');
    p.textContent = paused ? "▶" : "⏸"; p.title = paused ? "Play (space)" : "Pause (space)";
    ui.querySelector('[data-a="speed"]').textContent = speed + "×";
    if (cur) ui.querySelector(".name").textContent = `${idx + 1}/${list().length} · ${cur.title || cur.name}`;
  }

  function start() {
    stage = document.getElementById("stage");
    hud = document.getElementById("hud");
    if (q.get("clean")) document.body.classList.add("clean");
    if (q.has("t")) {
      // Frozen frame. Headless Chromium can report a smaller window first, so redraw on every resize.
      const freeze = () => { begin(idx); cur.draw(parseFloat(q.get("t"))); document.title = "ready"; };
      freeze();
      addEventListener("resize", freeze);
      return;
    }
    if (!q.get("clean")) { buildUI(); hud.style.display = "none"; }
    begin(0);
    addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") next(1);
      else if (e.key === "ArrowLeft") next(-1);
      else if (e.key === " ") { e.preventDefault(); togglePause(); }
      else if (e.key === "f" || e.key === "F") cycleSpeed();
      else if (["1", "2", "3"].includes(e.key)) chooseSet(SETS[+e.key - 1][0]);
    });
    addEventListener("resize", () => begin(idx));
    last = performance.now();
    requestAnimationFrame(loop);
  }

  return { mode, start, modes };
})();
