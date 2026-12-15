// ===================================================================================
// ARENA ART (procedural): every arena texture is drawn by code at start-up.
// Identity from the official logo: gunmetal steel + rivets, fire orange, electric blue,
// hazard stripes and the four maths symbols (+ − × ÷).
// ===================================================================================
BA.modules['render/ArenaArt.js'] = (() => {
  const TS = 128;                 // texture tile size (scaled to the board tile at runtime)
  const BH = 160;                 // block height (2.5D: taller than a tile)
  const SYMBOLS = ['+', '−', '×', '÷'];

  function lin(c, x0, y0, x1, y1, stops) {
    const g = c.createLinearGradient(x0, y0, x1, y1);
    for (const [o, col] of stops) g.addColorStop(o, col);
    return g;
  }
  function rr(c, x, y, w, h, r) {
    c.beginPath();
    c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r);
    c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath();
  }
  function cham(c, x, y, w, h, k) {
    c.beginPath();
    c.moveTo(x + k, y); c.lineTo(x + w - k, y); c.lineTo(x + w, y + k); c.lineTo(x + w, y + h - k);
    c.lineTo(x + w - k, y + h); c.lineTo(x + k, y + h); c.lineTo(x, y + h - k); c.lineTo(x, y + k); c.closePath();
  }
  function screw(c, x, y, r) {
    c.save();
    c.fillStyle = '#0b0f18'; c.beginPath(); c.arc(x, y + 1, r, 0, Math.PI * 2); c.fill();
    c.fillStyle = lin(c, x - r, y - r, x + r, y + r, [[0, '#dfe7f3'], [1, '#55617a']]);
    c.beginPath(); c.arc(x, y, r * 0.85, 0, Math.PI * 2); c.fill();
    c.strokeStyle = 'rgba(20,26,38,.8)'; c.lineWidth = Math.max(1, r * 0.3);
    c.beginPath(); c.moveTo(x - r * 0.5, y); c.lineTo(x + r * 0.5, y); c.stroke();
    c.restore();
  }
  function glow(c, color, blur, fn) {
    c.save(); c.shadowColor = color; c.shadowBlur = blur; fn(); c.restore();
  }
  function hazard(c, x, y, w, h, step = 14) {
    c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip();
    c.fillStyle = '#15161c'; c.fillRect(x, y, w, h);
    c.fillStyle = '#ffc23d';
    for (let i = -h; i < w + h; i += step) {
      c.beginPath(); c.moveTo(x + i, y + h); c.lineTo(x + i + h, y); c.lineTo(x + i + h + step / 2, y); c.lineTo(x + i + step / 2, y + h); c.fill();
    }
    c.restore();
  }

  // ---------- floor ----------
  function drawFloor(c, ox, variant) {
    const s = TS;
    const base = variant === 1 ? ['#1a2234', '#10172a'] : ['#1e2840', '#131b2e'];
    c.fillStyle = lin(c, ox, 0, ox + s, s, [[0, base[0]], [1, base[1]]]);
    c.fillRect(ox, 0, s, s);
    // bevel
    c.fillStyle = 'rgba(160,196,255,.16)'; c.fillRect(ox, 0, s, 3); c.fillRect(ox, 0, 3, s);
    c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(ox, s - 3, s, 3); c.fillRect(ox + s - 3, 0, 3, s);
    // inner plate
    rr(c, ox + 12, 12, s - 24, s - 24, 10);
    c.fillStyle = 'rgba(255,255,255,.025)'; c.fill();
    c.strokeStyle = 'rgba(90,150,240,.22)'; c.lineWidth = 2; c.stroke();
    // tread marks
    c.strokeStyle = 'rgba(0,0,0,.25)'; c.lineWidth = 3;
    for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(ox + 30 + i * 12, 96); c.lineTo(ox + 40 + i * 12, 86); c.stroke(); }
    for (const [x, y] of [[10, 10], [s - 10, 10], [10, s - 10], [s - 10, s - 10]]) screw(c, ox + x, y, 4);
    // faint neon seam
    c.strokeStyle = 'rgba(41,211,255,.10)'; c.lineWidth = 1; c.strokeRect(ox + 1.5, 1.5, s - 3, s - 3);
    if (variant >= 2 && variant <= 5) {
      // engraved maths symbol (subtle, from the logo)
      glow(c, 'rgba(41,211,255,.6)', 12, () => {
        c.fillStyle = 'rgba(80,200,255,.20)';
        c.font = '900 70px "Baloo 2", Arial, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
        c.fillText(SYMBOLS[variant - 2], ox + s / 2, s / 2 + 4);
      });
    }
    if (variant === 6) {
      // spawn pad (white so it can be tinted with the player's colour)
      for (const [r, w, a] of [[50, 6, .9], [36, 3, .7], [20, 2, .6]]) {
        glow(c, 'rgba(255,255,255,.9)', 14, () => {
          c.strokeStyle = `rgba(255,255,255,${a})`; c.lineWidth = w;
          c.beginPath(); c.arc(ox + s / 2, s / 2, r, 0, Math.PI * 2); c.stroke();
        });
      }
      for (let k = 0; k < 4; k++) {
        const a0 = k * Math.PI / 2 + 0.25;
        c.strokeStyle = 'rgba(255,255,255,.85)'; c.lineWidth = 5;
        c.beginPath(); c.arc(ox + s / 2, s / 2, 58, a0, a0 + 0.9); c.stroke();
      }
    }
  }

  // ---------- blocks (2.5D: top face + front face) ----------
  function drawWall(c, ox, edge) {
    const s = TS, top = 40;
    // front face
    c.fillStyle = lin(c, 0, top, 0, BH, edge ? [[0, '#3a4152'], [1, '#161a24']] : [[0, '#4a5670'], [1, '#1c2232']]);
    c.fillRect(ox + 2, top, s - 4, BH - top - 2);
    c.fillStyle = 'rgba(0,0,0,.45)'; c.fillRect(ox + 2, BH - 8, s - 4, 6);
    // front panel
    cham(c, ox + 14, top + 12, s - 28, BH - top - 34, 8);
    c.fillStyle = edge ? 'rgba(0,0,0,.25)' : 'rgba(10,20,40,.35)'; c.fill();
    c.strokeStyle = 'rgba(150,180,230,.25)'; c.lineWidth = 2; c.stroke();
    if (edge) {
      hazard(c, ox + 6, BH - 36, s - 12, 14, 16);
      glow(c, '#ff7a18', 16, () => { c.fillStyle = '#ffb34d'; rr(c, ox + s / 2 - 16, top + 30, 32, 10, 5); c.fill(); });
    } else {
      glow(c, '#29d3ff', 14, () => { c.fillStyle = '#7fe9ff'; c.fillRect(ox + 22, top + 70, s - 44, 5); });
      c.fillStyle = 'rgba(0,0,0,.35)';
      for (let i = 0; i < 4; i++) c.fillRect(ox + 34 + i * 16, top + 30, 8, 22);
    }
    screw(c, ox + 10, top + 10, 4.5); screw(c, ox + s - 10, top + 10, 4.5);
    screw(c, ox + 10, BH - 16, 4.5); screw(c, ox + s - 10, BH - 16, 4.5);
    // top face
    c.fillStyle = lin(c, 0, 0, 0, top + 4, edge ? [[0, '#7d8798'], [1, '#4a5263']] : [[0, '#a9b6cc'], [1, '#64708a']]);
    rr(c, ox + 2, 2, s - 4, top + 4, 6); c.fill();
    c.fillStyle = 'rgba(255,255,255,.35)'; c.fillRect(ox + 8, 4, s - 16, 2);
    // hex bolt on top
    c.save(); c.translate(ox + s / 2, top / 2 + 3);
    c.fillStyle = edge ? '#2c3240' : '#3b4558';
    c.beginPath(); for (let k = 0; k < 6; k++) { const a = k * Math.PI / 3; c.lineTo(Math.cos(a) * 12, Math.sin(a) * 7); } c.closePath(); c.fill();
    c.restore();
    // edge lines
    c.strokeStyle = 'rgba(0,0,0,.6)'; c.lineWidth = 2; c.strokeRect(ox + 2, 2, s - 4, BH - 4);
    c.strokeStyle = 'rgba(200,225,255,.35)'; c.lineWidth = 1.5;
    c.beginPath(); c.moveTo(ox + 3, top + 4); c.lineTo(ox + s - 3, top + 4); c.stroke();
  }

  function drawCrateBody(c, x, y, s, crack) {
    const top = 34;
    // front
    c.fillStyle = lin(c, 0, y + top, 0, y + BH, [[0, '#d0782a'], [1, '#7a3a0c']]);
    c.fillRect(x + 6, y + top, s - 12, BH - top - 6);
    // steel frame + X brace
    c.strokeStyle = '#3a4152'; c.lineWidth = 9;
    c.strokeRect(x + 10, y + top + 4, s - 20, BH - top - 18);
    c.strokeStyle = 'rgba(40,20,6,.55)'; c.lineWidth = 7;
    c.beginPath(); c.moveTo(x + 16, y + top + 10); c.lineTo(x + s - 16, y + BH - 20);
    c.moveTo(x + s - 16, y + top + 10); c.lineTo(x + 16, y + BH - 20); c.stroke();
    // glowing maths core
    glow(c, '#ffd45c', 18, () => {
      c.fillStyle = '#20140a'; c.beginPath(); c.arc(x + s / 2, y + top + 52, 20, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#ffe08a'; c.font = '900 30px "Baloo 2", Arial, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText('?', x + s / 2, y + top + 54);
    });
    screw(c, x + 14, y + top + 8, 4); screw(c, x + s - 14, y + top + 8, 4);
    screw(c, x + 14, y + BH - 22, 4); screw(c, x + s - 14, y + BH - 22, 4);
    hazard(c, x + 6, y + BH - 14, s - 12, 8, 12);
    // top face
    c.fillStyle = lin(c, 0, y, 0, y + top + 4, [[0, '#f0b060'], [1, '#a8601e']]);
    rr(c, x + 6, y + 4, s - 12, top + 2, 6); c.fill();
    c.strokeStyle = '#3a4152'; c.lineWidth = 5; rr(c, x + 6, y + 4, s - 12, top + 2, 6); c.stroke();
    c.fillStyle = 'rgba(255,255,255,.35)'; c.fillRect(x + 14, y + 7, s - 28, 2);
    if (crack) {
      glow(c, '#ffb347', 10, () => {
        c.strokeStyle = '#fff1c0'; c.lineWidth = 3;
        c.beginPath(); c.moveTo(x + 30, y + 40); c.lineTo(x + 52, y + 78); c.lineTo(x + 44, y + 104); c.lineTo(x + 70, y + 140);
        c.moveTo(x + 96, y + 48); c.lineTo(x + 78, y + 90); c.lineTo(x + 92, y + 120); c.stroke();
      });
    }
  }

  function drawCrate(c, ox, stage) {
    const s = TS;
    if (stage <= 1) { drawCrateBody(c, ox, 0, s, stage === 1); return; }
    // breaking: split halves + burst
    c.save(); c.beginPath(); c.rect(ox, 0, s, BH); c.clip();
    const k = stage === 2 ? 1 : 2.2;
    glow(c, '#ff9d00', 40, () => {
      c.fillStyle = stage === 2 ? 'rgba(255,200,90,.85)' : 'rgba(255,160,60,.35)';
      c.beginPath(); c.arc(ox + s / 2, 96, stage === 2 ? 34 : 46, 0, Math.PI * 2); c.fill();
    });
    for (const [dx, dy, rot, sx] of [[-14 * k, 8 * k, -0.25 * k, 0], [14 * k, 10 * k, 0.28 * k, 1]]) {
      c.save(); c.translate(ox + s / 2 + dx, 90 + dy); c.rotate(rot); c.globalAlpha = stage === 2 ? 1 : 0.55;
      c.beginPath(); c.rect(sx ? 0 : -s / 2, -90, s / 2, BH); c.clip();
      drawCrateBody(c, -s / 2, -90, s, true);
      c.restore();
    }
    // debris
    c.fillStyle = stage === 2 ? '#c06a20' : 'rgba(192,106,32,.6)';
    for (let i = 0; i < 9; i++) {
      const a = i * 0.7 + stage, r = 30 + i * 6 * k * 0.5;
      c.fillRect(ox + s / 2 + Math.cos(a) * r, 90 + Math.sin(a) * r * 0.6, 8, 6);
    }
    c.restore();
  }

  // ---------- surroundings, lights, particles ----------
  function drawEnv(c) {
    const s = TS;
    c.fillStyle = '#070c19'; c.fillRect(0, 0, s, s);
    c.strokeStyle = 'rgba(60,120,220,.13)'; c.lineWidth = 2;
    const hx = (cx, cy, r) => { c.beginPath(); for (let k = 0; k < 6; k++) { const a = Math.PI / 6 + k * Math.PI / 3; c.lineTo(cx + r * Math.cos(a), cy + r * Math.sin(a)); } c.closePath(); c.stroke(); };
    const r = 18, w = r * Math.sqrt(3);
    for (let row = -1; row < 6; row++) for (let col = -1; col < 6; col++) hx(col * w + (row % 2 ? w / 2 : 0), row * r * 1.5, r);
    c.fillStyle = 'rgba(255,255,255,.04)'; c.fillRect(0, 0, s, 1);
  }
  function drawRadial(c, size, inner, outer) {
    const g = c.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
    g.addColorStop(0, inner); g.addColorStop(1, outer);
    c.fillStyle = g; c.fillRect(0, 0, size, size);
  }

  function sheet(scene, key, fw, fh, n, draw) {
    if (scene.textures.exists(key)) return;
    const tex = scene.textures.createCanvas(key, fw * n, fh);
    const c = tex.getContext();
    for (let i = 0; i < n; i++) draw(c, i * fw, i);
    tex.refresh();
    for (let i = 0; i < n; i++) tex.add(i, 0, i * fw, 0, fw, fh);
  }

  /** Create all arena textures once (safe to call again). */
  function ensureArenaTextures(scene) {
    sheet(scene, 'ba_floor', TS, TS, 7, (c, ox, i) => drawFloor(c, ox, i));
    sheet(scene, 'ba_wall', TS, BH, 2, (c, ox, i) => drawWall(c, ox, i === 1));
    sheet(scene, 'ba_crate', TS, BH, 4, (c, ox, i) => drawCrate(c, ox, i));
    sheet(scene, 'ba_env', TS, TS, 1, (c) => drawEnv(c));
    sheet(scene, 'ba_glow', 256, 256, 1, (c) => drawRadial(c, 256, 'rgba(255,255,255,1)', 'rgba(255,255,255,0)'));
    sheet(scene, 'ba_spark', 16, 16, 1, (c) => drawRadial(c, 16, 'rgba(255,255,255,1)', 'rgba(255,255,255,0)'));
    if (!scene.anims.exists('ba_crate_break')) {
      scene.anims.create({ key: 'ba_crate_break', frames: scene.anims.generateFrameNumbers('ba_crate', { start: 1, end: 3 }), frameRate: 14 });
    }
  }
  return { ensureArenaTextures, TS, BH };
})();

