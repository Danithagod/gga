"""Built-in 100% offline playable HTML5 starter games for GGA Game Studio.

Covers all three Kaggle reference viewport aspect ratios:
- `neon_drift_001` (`racing`, `1600x1000`)
- `orb_dash_001` (`dodging_arcade`, `640x640`)
- `grid_pulse_001` (`match_grid_puzzle`, `1600x900`)

Every starter exposes a live, accurate `window.__TRAIN_STATE__` hook with
normalized `player_xy`, `goal_xy`, `score`, `delta_score`, `phase`, `game_over`,
and deterministic `reset()`.
"""

from __future__ import annotations

from dataclasses import dataclass

from gga_core.protocol_helpers import Genre


@dataclass(frozen=True)
class StarterGameTemplate:
    game_id: str
    title: str
    genre: Genre
    viewport: tuple[int, int]
    description: str
    controls: str
    html: str


NEON_DRIFT_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Neon Drift 001</title>
<style>
  html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #0d1016; }
  canvas { display: block; vertical-align: top; }
</style>
</head>
<body>
<canvas id="game" width="1600" height="1000" tabindex="0"></canvas>
<script>
(() => {
  const canvas = document.getElementById('game');
  const ctx = canvas.getContext('2d');
  const W = 1600, H = 1000;
  const keys = new Set();

  let phase = 'menu';
  let score = 0;
  let lastScore = 0;
  let elapsed = 0;
  let scrollY = 0;
  let spawnGrace = 1.0;
  let car = { x: W * 0.5, y: H * 0.68, w: 38, h: 64, vx: 0 };
  let orbs = [];
  let hazards = [];
  let seed = 1337;

  function rand() {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  }

  function trackCenter(y) {
    return W * 0.5 + Math.sin((y + scrollY) * 0.0042) * 210 + Math.cos((y + scrollY) * 0.0019) * 90;
  }
  const TRACK_HALF = 235;

  function spawnEntities() {
    orbs = [];
    hazards = [];
    for (let i = 0; i < 6; i++) {
      const oy = 80 + i * 150;
      const ocx = trackCenter(oy);
      orbs.push({ x: ocx + (rand() - 0.5) * 240, y: oy, r: 16 });
      // Keep initial hazards safely ahead of the car so tick 1 can never insta-crash
      const hy = -260 + i * 115;
      const hcx = trackCenter(hy);
      hazards.push({ x: hcx + (rand() - 0.5) * 280, y: hy, s: 42 });
    }
  }

  function resetGame(autoStart = false) {
    seed = 1337;
    score = 0;
    lastScore = 0;
    elapsed = 0;
    scrollY = 0;
    spawnGrace = 1.0;
    car = { x: trackCenter(H * 0.68), y: H * 0.68, w: 38, h: 64, vx: 0 };
    phase = autoStart ? 'active' : 'menu';
    lastTs = performance.now();
    spawnEntities();
    syncTrainState(0);
  }

  function nearestOrb() {
    let best = orbs[0] || { x: W * 0.5, y: H * 0.3 };
    let bestD = Infinity;
    for (const o of orbs) {
      const d = Math.hypot(o.x - car.x, o.y - car.y);
      if (d < bestD) { bestD = d; best = o; }
    }
    return best;
  }

  function syncTrainState(delta) {
    const g = nearestOrb();
    window.__TRAIN_STATE__ = {
      score,
      delta_score: delta,
      phase,
      game_over: phase === 'game_over',
      player_xy: [+(car.x / W).toFixed(3), +(car.y / H).toFixed(3)],
      goal_xy: [+(g.x / W).toFixed(3), +(g.y / H).toFixed(3)],
      reset: () => resetGame(false)
    };
  }

  function startIfReady() {
    if (phase === 'menu') { phase = 'active'; spawnGrace = 1.0; lastTs = performance.now(); }
    else if (phase === 'game_over') { resetGame(true); }
  }

  window.addEventListener('keydown', (e) => {
    if ([' ', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key)) e.preventDefault();
    keys.add(e.key);
    if (e.key === ' ' || e.key === 'Enter') startIfReady();
    if (e.key === 'r' || e.key === 'R') resetGame(true);
  });
  window.addEventListener('keyup', (e) => keys.delete(e.key));
  canvas.addEventListener('mousedown', () => { canvas.focus(); startIfReady(); });

  let lastTs = performance.now();
  function update(dt) {
    let deltaScore = 0;
    if (phase === 'active') {
      elapsed += dt;
      spawnGrace = Math.max(0, spawnGrace - dt);
      const boost = keys.has(' ') ? 1.45 : 1.0;
      scrollY += 290 * boost * dt;
      const speed = 520;
      if (keys.has('ArrowLeft') || keys.has('a') || keys.has('A')) car.x -= speed * dt;
      if (keys.has('ArrowRight') || keys.has('d') || keys.has('D')) car.x += speed * dt;
      if (keys.has('ArrowUp') || keys.has('w') || keys.has('W')) car.y -= 320 * dt;
      if (keys.has('ArrowDown') || keys.has('s') || keys.has('S')) car.y += 320 * dt;
      car.y = Math.max(180, Math.min(H - 110, car.y));

      const cx = trackCenter(car.y);
      car.x = Math.max(cx - TRACK_HALF + 28, Math.min(cx + TRACK_HALF - 28, car.x));

      for (const o of orbs) {
        o.y += 280 * boost * dt;
        if (o.y > H + 40) {
          o.y = -40;
          o.x = trackCenter(o.y) + (rand() - 0.5) * 290;
        }
        if (Math.hypot(o.x - car.x, o.y - car.y) < 42) {
          score += 10;
          deltaScore += 10;
          o.y = -50;
          o.x = trackCenter(o.y) + (rand() - 0.5) * 290;
        }
      }

      for (const hz of hazards) {
        hz.y += 300 * boost * dt;
        if (hz.y > H + 50) {
          hz.y = -60;
          hz.x = trackCenter(hz.y) + (rand() - 0.5) * 320;
        }
        if (spawnGrace <= 0 && Math.abs(hz.x - car.x) < 34 && Math.abs(hz.y - car.y) < 44) {
          phase = 'game_over';
        }
      }
    }
    syncTrainState(deltaScore);
  }

  function draw() {
    ctx.fillStyle = '#12151c';
    ctx.fillRect(0, 0, W, H);

    // Asphalt winding ribbon
    ctx.beginPath();
    for (let y = 0; y <= H; y += 20) {
      const x = trackCenter(y) - TRACK_HALF;
      if (y === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    for (let y = H; y >= 0; y -= 20) {
      ctx.lineTo(trackCenter(y) + TRACK_HALF, y);
    }
    ctx.closePath();
    ctx.fillStyle = '#1c212b';
    ctx.fill();

    // Road shoulders & center dashes
    ctx.strokeStyle = '#6c778b';
    ctx.lineWidth = 6;
    for (const side of [-TRACK_HALF, TRACK_HALF]) {
      ctx.beginPath();
      for (let y = 0; y <= H; y += 20) {
        const x = trackCenter(y) + side;
        if (y === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
    }
    ctx.strokeStyle = '#384152';
    ctx.lineWidth = 4;
    ctx.setLineDash([28, 28]);
    ctx.lineDashOffset = -scrollY;
    ctx.beginPath();
    for (let y = 0; y <= H; y += 20) {
      const x = trackCenter(y);
      if (y === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.setLineDash([]);

    // Gold orbs
    for (const o of orbs) {
      ctx.fillStyle = '#f5b82e';
      ctx.beginPath();
      ctx.arc(o.x, o.y, o.r, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#fff1b8';
      ctx.beginPath();
      ctx.arc(o.x - 4, o.y - 4, 5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Red hazard blocks
    for (const hz of hazards) {
      ctx.fillStyle = '#d9383a';
      ctx.fillRect(hz.x - hz.s / 2, hz.y - hz.s / 2, hz.s, hz.s);
      ctx.strokeStyle = '#ff8a8a';
      ctx.lineWidth = 2;
      ctx.strokeRect(hz.x - hz.s / 2 + 4, hz.y - hz.s / 2 + 4, hz.s - 8, hz.s - 8);
    }

    // Green player car
    ctx.fillStyle = '#22c55e';
    ctx.fillRect(car.x - car.w / 2, car.y - car.h / 2, car.w, car.h);
    ctx.fillStyle = '#0d2618';
    ctx.fillRect(car.x - 12, car.y - 14, 24, 18);

    // Top HUD
    ctx.fillStyle = '#e5ebf5';
    ctx.font = 'bold 28px monospace';
    ctx.fillText(`SCORE ${score}   TIME ${elapsed.toFixed(1)}s`, 36, 52);

    if (phase === 'menu' || phase === 'game_over') {
      ctx.fillStyle = 'rgba(10, 12, 16, 0.78)';
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = '#f3f6fb';
      ctx.font = 'bold 58px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(phase === 'menu' ? 'NEON DRIFT' : 'CRASHED — GAME OVER', W / 2, H / 2 - 40);
      ctx.fillStyle = '#22c55e';
      ctx.fillRect(W / 2 - 140, H / 2 + 12, 280, 62);
      ctx.fillStyle = '#0a120d';
      ctx.font = 'bold 26px monospace';
      ctx.fillText(phase === 'menu' ? 'CLICK OR SPACE' : 'SPACE TO RETRY', W / 2, H / 2 + 52);
      ctx.textAlign = 'left';
    }
  }

  function loop(ts) {
    const dt = Math.min(0.05, Math.max(0.001, (ts - lastTs) / 1000));
    lastTs = ts;
    update(dt);
    draw();
    requestAnimationFrame(loop);
  }

  resetGame(false);
  requestAnimationFrame(loop);
})();
</script>
</body>
</html>
"""

ORB_DASH_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Orb Dash 001</title>
<style>
  html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #0b0f14; }
  canvas { display: block; vertical-align: top; }
</style>
</head>
<body>
<canvas id="c" width="640" height="640" tabindex="0"></canvas>
<script>
(() => {
  const c = document.getElementById('c');
  const ctx = c.getContext('2d');
  const W = 640, H = 640;
  const keys = new Set();

  let phase = 'menu';
  let score = 0;
  let player = { x: 180, y: 320, r: 15 };
  let orb = { x: 460, y: 320, r: 13 };
  let drones = [];
  let seed = 4242;

  function rand() {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  }

  function placeOrb() {
    orb.x = 70 + rand() * (W - 140);
    orb.y = 90 + rand() * (H - 160);
  }

  function resetGame(autoStart = false) {
    seed = 4242;
    score = 0;
    phase = autoStart ? 'active' : 'menu';
    player = { x: 180, y: 320, r: 15 };
    placeOrb();
    drones = [
      { x: 320, y: 120, vx: 135, vy: 110, r: 16 },
      { x: 500, y: 500, vx: -145, vy: -95, r: 16 },
      { x: 140, y: 520, vx: 120, vy: -140, r: 16 }
    ];
    syncState(0);
  }

  function syncState(delta) {
    window.__TRAIN_STATE__ = {
      score,
      delta_score: delta,
      phase,
      game_over: phase === 'game_over',
      player_xy: [+(player.x / W).toFixed(3), +(player.y / H).toFixed(3)],
      goal_xy: [+(orb.x / W).toFixed(3), +(orb.y / H).toFixed(3)],
      reset: () => resetGame(false)
    };
  }

  window.addEventListener('keydown', (e) => {
    if ([' ', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key)) e.preventDefault();
    keys.add(e.key);
    if (e.key === ' ' || e.key === 'Enter') {
      if (phase === 'menu') phase = 'active';
      else if (phase === 'game_over') resetGame(true);
    }
  });
  window.addEventListener('keyup', (e) => keys.delete(e.key));
  c.addEventListener('mousedown', (e) => {
    c.focus();
    if (phase !== 'active') { resetGame(true); return; }
    const rect = c.getBoundingClientRect();
    const tx = (e.clientX - rect.left) * (W / rect.width);
    const ty = (e.clientY - rect.top) * (H / rect.height);
    const dx = tx - player.x, dy = ty - player.y;
    const len = Math.hypot(dx, dy) || 1;
    player.x = Math.max(24, Math.min(W - 24, player.x + (dx / len) * 48));
    player.y = Math.max(54, Math.min(H - 24, player.y + (dy / len) * 48));
  });

  let prev = performance.now();
  function frame(ts) {
    const dt = Math.min(0.05, Math.max(0.001, (ts - prev) / 1000));
    prev = ts;
    let delta = 0;
    if (phase === 'active') {
      const spd = 250;
      if (keys.has('ArrowLeft') || keys.has('a')) player.x -= spd * dt;
      if (keys.has('ArrowRight') || keys.has('d')) player.x += spd * dt;
      if (keys.has('ArrowUp') || keys.has('w')) player.y -= spd * dt;
      if (keys.has('ArrowDown') || keys.has('s')) player.y += spd * dt;
      player.x = Math.max(24, Math.min(W - 24, player.x));
      player.y = Math.max(54, Math.min(H - 24, player.y));

      for (const d of drones) {
        d.x += d.vx * dt; d.y += d.vy * dt;
        if (d.x < 24 || d.x > W - 24) d.vx *= -1;
        if (d.y < 54 || d.y > H - 24) d.vy *= -1;
        if (Math.hypot(d.x - player.x, d.y - player.y) < d.r + player.r - 3) {
          phase = 'game_over';
        }
      }
      if (Math.hypot(orb.x - player.x, orb.y - player.y) < orb.r + player.r + 4) {
        score += 1;
        delta = 1;
        placeOrb();
      }
    }
    syncState(delta);

    ctx.fillStyle = '#0f131b';
    ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = '#1f2634';
    ctx.lineWidth = 2;
    ctx.strokeRect(12, 46, W - 24, H - 58);

    ctx.fillStyle = '#e5ebf5';
    ctx.font = 'bold 20px monospace';
    ctx.fillText(`ORB DASH   SCORE: ${score}`, 16, 30);

    // Goal orb
    ctx.fillStyle = '#38bdf8';
    ctx.beginPath(); ctx.arc(orb.x, orb.y, orb.r, 0, Math.PI * 2); ctx.fill();

    // Hazards
    ctx.fillStyle = '#f97316';
    for (const d of drones) {
      ctx.beginPath(); ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2); ctx.fill();
    }

    // Player
    ctx.fillStyle = '#22c55e';
    ctx.beginPath(); ctx.arc(player.x, player.y, player.r, 0, Math.PI * 2); ctx.fill();

    if (phase !== 'active') {
      ctx.fillStyle = 'rgba(10, 13, 18, 0.80)';
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = '#f3f6fb';
      ctx.font = 'bold 38px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(phase === 'menu' ? 'ORB DASH' : 'GAME OVER', W / 2, H / 2 - 20);
      ctx.fillStyle = '#38bdf8';
      ctx.font = 'bold 18px monospace';
      ctx.fillText('PRESS SPACE OR CLICK TO PLAY', W / 2, H / 2 + 28);
      ctx.textAlign = 'left';
    }
    requestAnimationFrame(frame);
  }

  resetGame(false);
  requestAnimationFrame(frame);
})();
</script>
</body>
</html>
"""

GRID_PULSE_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Grid Pulse 001</title>
<style>
  html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #101319; }
  canvas { display: block; vertical-align: top; }
</style>
</head>
<body>
<canvas id="g" width="1600" height="900" tabindex="0"></canvas>
<script>
(() => {
  const c = document.getElementById('g');
  const ctx = c.getContext('2d');
  const W = 1600, H = 900;
  const COLS = 8, ROWS = 6, TILE = 104, GAP = 10;
  const BOARD_W = COLS * TILE + (COLS - 1) * GAP;
  const BOARD_H = ROWS * TILE + (ROWS - 1) * GAP;
  const OX = Math.floor((W - BOARD_W) / 2);
  const OY = Math.floor((H - BOARD_H) / 2) + 28;
  const COLORS = ['#ef4444', '#22c55e', '#38bdf8', '#f59e0b'];

  let phase = 'menu';
  let score = 0;
  let movesLeft = 30;
  let cursor = { r: 2, c: 3 };
  let grid = [];
  let seed = 9001;

  function randInt(n) {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return Math.floor((seed / 4294967296) * n);
  }

  function fillGrid() {
    grid = Array.from({ length: ROWS }, () =>
      Array.from({ length: COLS }, () => randInt(COLORS.length))
    );
  }

  function clusterAt(r, col) {
    const target = grid[r][col];
    const visited = new Set([`${r},${col}`]);
    const stack = [[r, col]];
    const cells = [];
    while (stack.length) {
      const [cr, cc] = stack.pop();
      cells.push([cr, cc]);
      for (const [dr, dc] of [[1,0],[-1,0],[0,1],[0,-1]]) {
        const nr = cr + dr, nc = cc + dc, k = `${nr},${nc}`;
        if (nr >= 0 && nr < ROWS && nc >= 0 && nc < COLS && !visited.has(k) && grid[nr][nc] === target) {
          visited.add(k);
          stack.push([nr, nc]);
        }
      }
    }
    return cells;
  }

  function bestClusterCell() {
    let best = [cursor.r, cursor.c], bestLen = 0;
    for (let r = 0; r < ROWS; r++) {
      for (let col = 0; col < COLS; col++) {
        const len = clusterAt(r, col).length;
        if (len > bestLen) { bestLen = len; best = [r, col]; }
      }
    }
    return best;
  }

  function cellCenter(r, col) {
    return [OX + col * (TILE + GAP) + TILE / 2, OY + r * (TILE + GAP) + TILE / 2];
  }

  function syncState(delta) {
    const [px, py] = cellCenter(cursor.r, cursor.c);
    const [gr, gc] = bestClusterCell();
    const [gx, gy] = cellCenter(gr, gc);
    window.__TRAIN_STATE__ = {
      score,
      delta_score: delta,
      phase,
      game_over: phase === 'game_over',
      player_xy: [+(px / W).toFixed(3), +(py / H).toFixed(3)],
      goal_xy: [+(gx / W).toFixed(3), +(gy / H).toFixed(3)],
      reset: () => resetGame(false)
    };
  }

  function resetGame(autoStart = false) {
    seed = 9001;
    score = 0;
    movesLeft = 30;
    cursor = { r: 2, c: 3 };
    phase = autoStart ? 'active' : 'menu';
    fillGrid();
    syncState(0);
  }

  function activateCell(r, col) {
    if (phase !== 'active') { resetGame(true); return; }
    cursor = { r, c: col };
    const cluster = clusterAt(r, col);
    let delta = 0;
    if (cluster.length >= 2) {
      delta = cluster.length * cluster.length * 5;
      score += delta;
      for (const [cr, cc] of cluster) grid[cr][cc] = randInt(COLORS.length);
    }
    movesLeft -= 1;
    if (movesLeft <= 0) phase = 'game_over';
    syncState(delta);
  }

  window.addEventListener('keydown', (e) => {
    if ([' ', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key)) e.preventDefault();
    if (phase !== 'active') {
      if (e.key === ' ' || e.key === 'Enter') resetGame(true);
      return;
    }
    if (e.key === 'ArrowLeft') cursor.c = Math.max(0, cursor.c - 1);
    else if (e.key === 'ArrowRight') cursor.c = Math.min(COLS - 1, cursor.c + 1);
    else if (e.key === 'ArrowUp') cursor.r = Math.max(0, cursor.r - 1);
    else if (e.key === 'ArrowDown') cursor.r = Math.min(ROWS - 1, cursor.r + 1);
    else if (e.key === ' ' || e.key === 'Enter') activateCell(cursor.r, cursor.c);
    syncState(0);
  });

  c.addEventListener('mousedown', (e) => {
    c.focus();
    if (phase !== 'active') { resetGame(true); return; }
    const rect = c.getBoundingClientRect();
    const x = (e.clientX - rect.left) * (W / rect.width);
    const y = (e.clientY - rect.top) * (H / rect.height);
    const col = Math.floor((x - OX) / (TILE + GAP));
    const r = Math.floor((y - OY) / (TILE + GAP));
    if (r >= 0 && r < ROWS && col >= 0 && col < COLS) activateCell(r, col);
  });

  function draw() {
    ctx.fillStyle = '#10131a';
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#e5ebf5';
    ctx.font = 'bold 28px monospace';
    ctx.fillText(`GRID PULSE   SCORE: ${score}   MOVES LEFT: ${movesLeft}`, OX, 56);

    for (let r = 0; r < ROWS; r++) {
      for (let col = 0; col < COLS; col++) {
        const x = OX + col * (TILE + GAP);
        const y = OY + r * (TILE + GAP);
        ctx.fillStyle = COLORS[grid[r][col]];
        ctx.fillRect(x, y, TILE, TILE);
        if (r === cursor.r && col === cursor.c && phase === 'active') {
          ctx.strokeStyle = '#ffffff';
          ctx.lineWidth = 5;
          ctx.strokeRect(x - 3, y - 3, TILE + 6, TILE + 6);
        }
      }
    }

    if (phase !== 'active') {
      ctx.fillStyle = 'rgba(10, 13, 18, 0.80)';
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = '#f3f6fb';
      ctx.font = 'bold 54px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(phase === 'menu' ? 'GRID PULSE' : `FINAL SCORE: ${score}`, W / 2, H / 2 - 20);
      ctx.fillStyle = '#22c55e';
      ctx.font = 'bold 24px monospace';
      ctx.fillText('CLICK OR PRESS SPACE TO START', W / 2, H / 2 + 40);
      ctx.textAlign = 'left';
    }
    requestAnimationFrame(draw);
  }

  resetGame(false);
  requestAnimationFrame(draw);
})();
</script>
</body>
</html>
"""


STARTER_GAMES: tuple[StarterGameTemplate, ...] = (
    StarterGameTemplate(
        game_id="neon_drift_001",
        title="Neon Drift 001",
        genre=Genre.RACING,
        viewport=(1600, 1000),
        description="Steer the green car along the winding track, collect gold orbs (+10), and avoid red hazard blocks.",
        controls="Click or press Space to start. Use Arrow keys or WASD to steer, hold Space to boost, R to retry.",
        html=NEON_DRIFT_HTML,
    ),
    StarterGameTemplate(
        game_id="orb_dash_001",
        title="Orb Dash 001",
        genre=Genre.DODGING_ARCADE,
        viewport=(640, 640),
        description="Move the green avatar around the 640x640 arena to collect blue energy orbs while dodging patrolling orange drones.",
        controls="Click or press Space to start. Use Arrow keys, WASD, or click to dash toward the pointer.",
        html=ORB_DASH_HTML,
    ),
    StarterGameTemplate(
        game_id="grid_pulse_001",
        title="Grid Pulse 001",
        genre=Genre.MATCH_GRID_PUZZLE,
        viewport=(1600, 900),
        description="Click or activate connected clusters of 2+ matching colored tiles to maximize score within 30 moves.",
        controls="Click or press Space to start. Click any tile cluster or move with Arrow keys and press Space/Enter.",
        html=GRID_PULSE_HTML,
    ),
)
