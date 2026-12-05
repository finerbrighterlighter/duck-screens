// Saver runner. Each mode: Saver.mode(name, { title, seconds, setup(stage, W, H), draw(t) }).
// draw(t) must depend only on t (seconds since the mode started) and on state made in setup,
// so ?t= can freeze any frame for a screenshot.
// Heavy modes may add <canvas class="mode-layer"> to document.body (position fixed, inset 0, z-index 1,
// pointer-events none); the runner removes it when the mode changes. The SVG stage stays underneath.
// URL: ?mode=name (loop one mode)  ?t=12.5 (freeze one frame)  ?clean=1 (no label)  ?order=a,b,c
//      ?set=classic (only the classic-Windows homage modes; without it, only the duck modes)
// A mode joins a set with def.set ("duck" when not given).
const Saver = (() => {
  const modes = [];
  const byName = {};
  const q = new URLSearchParams(location.search);
  let stage, hud, idx = 0, cur = null, t0 = 0, paused = false, pauseAt = 0, switching = false;

  function mode(name, def) { def.name = name; modes.push(def); byName[name] = def; }

  function size() { return [window.innerWidth, window.innerHeight]; }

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
    t0 = performance.now();
  }

  function list() {
    if (q.get("mode")) return [byName[q.get("mode")]];
    if (q.get("order")) return q.get("order").split(",").map((n) => byName[n]).filter(Boolean);
    const set = q.get("set") || "duck";
    return modes.filter((m) => (m.set || "duck") === set);
  }

  // Fade out, switch, fade in. No mode draws while switching (a mode must never see a negative t).
  function next(step = 1) {
    if (switching) return;
    switching = true;
    stage.style.opacity = 0;
    document.querySelectorAll(".mode-layer").forEach((e) => { e.style.transition = "opacity .6s"; e.style.opacity = 0; });
    setTimeout(() => { begin(idx + step); stage.style.opacity = 1; switching = false; }, 600);
  }

  function loop(now) {
    requestAnimationFrame(loop);   // schedule first: an error in a mode must not stop the loop
    if (paused || switching) return;
    const t = Math.max(0, (now - t0) / 1000);
    try {
      cur.draw(t);
    } catch (e) {
      hud.textContent = `${cur.name}: ${e.message}`;
      console.error(e);
    }
    if (!q.get("mode") && t > (cur.seconds || 30)) next();
  }

  function start() {
    stage = document.getElementById("stage");
    hud = document.getElementById("hud");
    if (q.get("clean")) document.body.classList.add("clean");
    begin(0);
    if (q.has("t")) {
      // Frozen frame. Headless Chromium can report a smaller window first, so redraw on every resize.
      const freeze = () => { begin(idx); cur.draw(parseFloat(q.get("t"))); document.title = "ready"; };
      freeze();
      addEventListener("resize", freeze);
      return;
    }
    addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") next(1);
      if (e.key === "ArrowLeft") next(-1);
      if (e.key === " ") { paused = !paused; if (!paused) t0 += performance.now() - pauseAt; else pauseAt = performance.now(); }
    });
    addEventListener("resize", () => begin(idx));
    requestAnimationFrame(loop);
  }

  return { mode, start, modes };
})();
