"""
Offline Interactive 3D Tactical Airspace Viewer (Pure HTML5 Canvas + JS 3D Engine).

Requires ZERO external internet/CDN dependencies so it works 100% offline inside
Streamlit or as a standalone HTML file during classroom/laboratory demonstrations.
"""

import json
from typing import Dict, Optional
import pandas as pd

from src.config import SCENARIO_METADATA, ScenarioConfig


def _serialize_frames(traj_df: pd.DataFrame) -> list:
    frames = []
    for _, row in traj_df.iterrows():
        frames.append({
            "t": round(float(row["time_sec"]), 2),
            "tx": round(float(row["true_x"]), 2),
            "ty": round(float(row["true_y"]), 2),
            "tz": round(float(row["true_z"]), 2),
            "rx": round(float(row["rep_x"]), 2),
            "ry": round(float(row["rep_y"]), 2),
            "rz": round(float(row["rep_z"]), 2),
            "roll": round(float(row["roll_deg"]), 1),
            "pitch": round(float(row["pitch_deg"]), 1),
            "yaw": round(float(row["yaw_deg"]), 1),
            "spd": round(float(row["speed_mps"]), 2),
            "ek": round(float(row["position_disagreement_ek"]), 2),
            "prog": round(float(row["mission_progress_pct"]), 1),
            "mode": str(row["control_mode"]),
            "nav": str(row["nav_status"]),
            "comm": str(row["comm_status"]),
            "atk": bool(row["attack_active"]),
            "safe": bool(row["is_safe"]),
            "auth": str(row["cmd_auth_event"]),
        })
    return frames


def build_interactive_3d_html(
    traj_df: pd.DataFrame,
    scenario_key: str,
    config: Optional[ScenarioConfig] = None,
    baseline_df: Optional[pd.DataFrame] = None,
    height_px: int = 600,
    all_scenarios: Optional[Dict[str, pd.DataFrame]] = None,
) -> str:
    """
    Serializes 3D simulation trajectory, industrial buildings, cylindrical airspace zones,
    and telemetry states into a self-contained interactive 3D viewer HTML string.
    When `all_scenarios` is supplied, adds an interactive 6-scenario dropdown switcher.
    """
    cfg = config or ScenarioConfig()
    meta = SCENARIO_METADATA.get(scenario_key, {"label": scenario_key, "color": "#ea580c"})

    scenarios_map = {}
    if all_scenarios:
        for k, df_k in all_scenarios.items():
            m_k = SCENARIO_METADATA.get(k, {"label": k, "color": "#ea580c"})
            scenarios_map[k] = {
                "label": m_k["label"],
                "color": m_k["color"],
                "frames": _serialize_frames(df_k),
            }
    else:
        scenarios_map[scenario_key] = {
            "label": meta["label"],
            "color": meta["color"],
            "frames": _serialize_frames(traj_df),
        }

    base_pts = []
    if baseline_df is not None:
        for _, r in baseline_df.iloc[::2].iterrows():
            base_pts.append([round(float(r["true_x"]), 1), round(float(r["true_y"]), 1), round(float(r["true_z"]), 1)])

    zones_data = [
        {
            "name": cfg.core_restricted_zone.name,
            "cx": cfg.core_restricted_zone.center_x,
            "cy": cfg.core_restricted_zone.center_y,
            "r": cfg.core_restricted_zone.radius,
            "h": cfg.core_restricted_zone.max_alt,
            "color": "#ef4444",
            "alpha": 0.16,
        },
        {
            "name": cfg.early_warning_zone.name,
            "cx": cfg.early_warning_zone.center_x,
            "cy": cfg.early_warning_zone.center_y,
            "r": cfg.early_warning_zone.radius,
            "h": 95.0,
            "color": "#f59e0b",
            "alpha": 0.07,
        },
        {
            "name": cfg.safe_diversion_zone.name,
            "cx": cfg.safe_diversion_zone.center_x,
            "cy": cfg.safe_diversion_zone.center_y,
            "r": cfg.safe_diversion_zone.radius,
            "h": 70.0,
            "color": "#22c55e",
            "alpha": 0.15,
        },
        {
            "name": cfg.civilian_hazard_zone.name,
            "cx": cfg.civilian_hazard_zone.center_x,
            "cy": cfg.civilian_hazard_zone.center_y,
            "r": cfg.civilian_hazard_zone.radius,
            "h": 75.0,
            "color": "#a855f7",
            "alpha": 0.12,
        },
    ]

    buildings_data = [
        {
            "name": b.name,
            "cx": b.center_x,
            "cy": b.center_y,
            "wx": b.width_x,
            "dy": b.depth_y,
            "hz": b.height_z,
            "color": b.color_hex,
        }
        for b in cfg.facility_buildings
    ]

    payload_json = json.dumps({
        "initialScenarioKey": scenario_key,
        "scenarios": scenarios_map,
        "hasSwitcher": bool(all_scenarios and len(scenarios_map) > 1),
        "baseline": base_pts,
        "zones": zones_data,
        "buildings": buildings_data,
        "waypoints": [list(wp) for wp in cfg.mission_waypoints],
    })

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }}
  body {{ background: #0b1120; color: #e2e8f0; overflow: hidden; user-select: none; }}
  #wrapper {{ position: relative; width: 100%; height: {height_px}px; display: flex; flex-direction: column; }}
  #canvas-box {{ position: relative; flex: 1; width: 100%; overflow: hidden; cursor: grab; }}
  #canvas-box:active {{ cursor: grabbing; }}
  canvas {{ display: block; width: 100%; height: 100%; }}
  .hud-top-left {{
    position: absolute; top: 12px; left: 12px;
    background: rgba(15, 23, 42, 0.86); border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 10px; padding: 10px 14px; font-size: 12px; line-height: 1.55;
    backdrop-filter: blur(6px); min-width: 265px; pointer-events: none;
  }}
  .hud-title {{ font-size: 13px; font-weight: 700; color: #38bdf8; margin-bottom: 4px; }}
  .badge {{ display: inline-block; padding: 1px 7px; border-radius: 999px; font-weight: 600; font-size: 11px; }}
  .badge-safe {{ background: rgba(34,197,94,0.2); color: #4ade80; border: 1px solid #22c55e; }}
  .badge-warn {{ background: rgba(239,68,68,0.25); color: #f87171; border: 1px solid #ef4444; }}
  .badge-atk {{ background: rgba(245,158,11,0.25); color: #fbbf24; border: 1px solid #f59e0b; }}
  .badge-idle {{ background: rgba(100,116,139,0.25); color: #cbd5e1; border: 1px solid #64748b; }}
  .hud-legend {{
    position: absolute; top: 12px; right: 12px;
    background: rgba(15, 23, 42, 0.84); border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 10px; padding: 9px 12px; font-size: 11px; line-height: 1.6;
  }}
  .leg-row {{ display: flex; align-items: center; gap: 7px; }}
  .swatch {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}
  .hud-safety-footer {{
    position: absolute; bottom: 10px; left: 12px;
    background: rgba(15, 23, 42, 0.84); border: 1px solid rgba(234, 179, 8, 0.45);
    color: #fde047; border-radius: 7px; padding: 4px 10px; font-size: 11px;
    font-weight: 600; pointer-events: none; backdrop-filter: blur(4px);
  }}
  select#scenario-select {{
    background: #1e293b; color: #f8fafc; border: 1px solid #38bdf8;
    border-radius: 6px; padding: 4px 8px; font-size: 12px; cursor: pointer;
  }}
  .controls-bar {{
    height: 48px; background: #0f172a; border-top: 1px solid #1e293b;
    display: flex; align-items: center; gap: 10px; padding: 0 14px; font-size: 12px;
  }}
  button {{
    background: #1e293b; color: #f1f5f9; border: 1px solid #334155;
    border-radius: 6px; padding: 5px 10px; font-size: 12px; cursor: pointer;
    transition: background 0.15s;
  }}
  button:hover {{ background: #334155; }}
  button.primary {{ background: #0284c7; border-color: #0ea5e9; font-weight: 600; }}
  button.primary:hover {{ background: #0369a1; }}
  input[type=range] {{ flex: 1; accent-color: #38bdf8; cursor: pointer; }}
  .hint {{ color: #94a3b8; font-size: 11px; }}
</style>
</head>
<body>
<div id="wrapper">
  <div id="canvas-box">
    <canvas id="scene"></canvas>
    <div class="hud-top-left" id="hud"></div>
    <div class="hud-legend">
      <div style="font-weight:700;color:#cbd5e1;margin-bottom:3px;">3D Airspace Legend</div>
      <div class="leg-row"><span class="swatch" style="background:#ef4444"></span>Restricted Industrial Core</div>
      <div class="leg-row"><span class="swatch" style="background:#f59e0b"></span>Outer Early-Warning Buffer</div>
      <div class="leg-row"><span class="swatch" style="background:#22c55e"></span>Safe Containment Pad</div>
      <div class="leg-row"><span class="swatch" style="background:#a855f7"></span>Civilian Corridor (No-Harm)</div>
      <div class="leg-row"><span class="swatch" style="background:#3b82f6"></span>Baseline Reference Path</div>
      <div class="leg-row"><span class="swatch" id="leg-actual"></span>Actual True 3D Trajectory</div>
      <div class="leg-row"><span class="swatch" style="background:#facc15"></span>Reported Telemetry p_rep(k)</div>
      <div style="margin-top:4px;color:#94a3b8;font-size:10px;">Drag: Orbit 3D | Wheel: Zoom</div>
    </div>
    <div class="hud-safety-footer">
      Safety &amp; Academic Boundary: 100% Offline Synthetic Simulation &mdash; Zero RF/GNSS Transmission
    </div>
  </div>
  <div class="controls-bar">
    <select id="scenario-select" style="display:none;"></select>
    <button id="btn-play" class="primary">Pause</button>
    <button id="btn-speed">1x</button>
    <input type="range" id="scrubber" min="0" value="0" step="1" />
    <span id="time-label" style="min-width:85px;text-align:right;font-variant-numeric:tabular-nums;">0.0s</span>
    <button onclick="setCam(-0.72, 0.52, 1.0)">3D Iso</button>
    <button onclick="setCam(0.0, 1.48, 0.95)">Top 2D</button>
    <button onclick="setCam(-1.57, 0.08, 1.05)">Side Alt</button>
    <button id="btn-chase">Chase: Off</button>
  </div>
</div>

<script>
const DATA = {payload_json};
let activeKey = DATA.initialScenarioKey;
let activeScenario = DATA.scenarios[activeKey];
document.getElementById('leg-actual').style.background = activeScenario.color;

const canvas = document.getElementById('scene');
const ctx = canvas.getContext('2d');
const hud = document.getElementById('hud');
const scrubber = document.getElementById('scrubber');
const btnPlay = document.getElementById('btn-play');
const btnSpeed = document.getElementById('btn-speed');
const btnChase = document.getElementById('btn-chase');
const timeLabel = document.getElementById('time-label');
const scenarioSelect = document.getElementById('scenario-select');

scrubber.max = Math.max(0, activeScenario.frames.length - 1);

if (DATA.hasSwitcher) {{
  scenarioSelect.style.display = 'inline-block';
  Object.keys(DATA.scenarios).forEach(k => {{
    const opt = document.createElement('option');
    opt.value = k;
    opt.textContent = DATA.scenarios[k].label;
    if (k === activeKey) opt.selected = true;
    scenarioSelect.appendChild(opt);
  }});
  scenarioSelect.onchange = (e) => {{
    activeKey = e.target.value;
    activeScenario = DATA.scenarios[activeKey];
    document.getElementById('leg-actual').style.background = activeScenario.color;
    frameIdx = 0;
    scrubber.max = Math.max(0, activeScenario.frames.length - 1);
    playing = true;
    btnPlay.textContent = 'Pause';
  }};
}}

let frameIdx = 0;
let playing = true;
let speedMult = 1;
let chaseMode = false;
let camAzimuth = -0.72;
let camElevation = 0.52;
let camZoom = 1.0;
let dragging = false;
let lastMouseX = 0, lastMouseY = 0;
let rotorAngle = 0;

function setCam(az, el, zm) {{
  chaseMode = false;
  btnChase.textContent = 'Chase: Off';
  camAzimuth = az; camElevation = el; camZoom = zm;
}}

btnChase.onclick = () => {{
  chaseMode = !chaseMode;
  btnChase.textContent = chaseMode ? 'Chase: ON' : 'Chase: Off';
}};

btnPlay.onclick = () => {{
  playing = !playing;
  btnPlay.textContent = playing ? 'Pause' : 'Play';
  if (playing && frameIdx >= activeScenario.frames.length - 1) frameIdx = 0;
}};

btnSpeed.onclick = () => {{
  speedMult = speedMult === 1 ? 2 : (speedMult === 2 ? 4 : 1);
  btnSpeed.textContent = speedMult + 'x';
}};

scrubber.oninput = (e) => {{
  playing = false;
  btnPlay.textContent = 'Play';
  frameIdx = parseInt(e.target.value, 10);
}};

const box = document.getElementById('canvas-box');
box.addEventListener('mousedown', (e) => {{ dragging = true; lastMouseX = e.clientX; lastMouseY = e.clientY; }});
window.addEventListener('mouseup', () => {{ dragging = false; }});
window.addEventListener('mousemove', (e) => {{
  if (!dragging) return;
  const dx = e.clientX - lastMouseX;
  const dy = e.clientY - lastMouseY;
  lastMouseX = e.clientX; lastMouseY = e.clientY;
  camAzimuth -= dx * 0.007;
  camElevation = Math.max(0.05, Math.min(1.52, camElevation + dy * 0.007));
}});
box.addEventListener('wheel', (e) => {{
  e.preventDefault();
  camZoom = Math.max(0.5, Math.min(2.6, camZoom * (e.deltaY < 0 ? 1.09 : 0.92)));
}}, {{ passive: false }});

function resize() {{
  const dpr = window.devicePixelRatio || 1;
  canvas.width = box.clientWidth * dpr;
  canvas.height = box.clientHeight * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
window.addEventListener('resize', resize);
resize();

// Project world ENU (x in [0,600], y in [0,600], z in [0,150]) to 2D screen coordinates
function project(wx, wy, wz, targetCenter) {{
  const cx = targetCenter[0], cy = targetCenter[1], cz = targetCenter[2];
  // Scale z slightly (1.45x) for crisp 3D altitude legibility
  const dx = wx - cx;
  const dy = wy - cy;
  const dz = (wz - cz) * 1.45;

  const cosA = Math.cos(camAzimuth), sinA = Math.sin(camAzimuth);
  const cosE = Math.cos(camElevation), sinE = Math.sin(camElevation);

  const rx = dx * cosA - dy * sinA;
  const ry = dx * sinA + dy * cosA;

  const camX = rx;
  const camY = ry * sinE - dz * cosE;
  const camZ = ry * cosE + dz * sinE + 900 / camZoom;

  const fov = 760;
  const scale = fov / Math.max(80, camZ);
  const screenX = box.clientWidth * 0.5 + camX * scale;
  const screenY = box.clientHeight * 0.54 + camY * scale;
  return [screenX, screenY, camZ, scale];
}}

function drawLine3D(p1, p2, target, color, width, dash=[]) {{
  const a = project(p1[0], p1[1], p1[2], target);
  const b = project(p2[0], p2[1], p2[2], target);
  ctx.save();
  ctx.beginPath();
  ctx.setLineDash(dash);
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.moveTo(a[0], a[1]);
  ctx.lineTo(b[0], b[1]);
  ctx.stroke();
  ctx.restore();
}}

function drawCylinderZone(z, target) {{
  const segs = 36;
  const botPts = [], topPts = [];
  for (let i = 0; i <= segs; i++) {{
    const ang = (i / segs) * Math.PI * 2;
    const px = z.cx + z.r * Math.cos(ang);
    const py = z.cy + z.r * Math.sin(ang);
    botPts.push(project(px, py, 0, target));
    topPts.push(project(px, py, z.h, target));
  }}
  // Translucent ground footprint
  ctx.save();
  ctx.beginPath();
  botPts.forEach((p, idx) => idx === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1]));
  ctx.closePath();
  ctx.fillStyle = z.color;
  ctx.globalAlpha = z.alpha;
  ctx.fill();
  ctx.globalAlpha = 0.75;
  ctx.strokeStyle = z.color;
  ctx.lineWidth = 1.6;
  ctx.stroke();

  // Top ring
  ctx.beginPath();
  topPts.forEach((p, idx) => idx === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1]));
  ctx.closePath();
  ctx.globalAlpha = 0.45;
  ctx.setLineDash([4, 4]);
  ctx.stroke();
  ctx.setLineDash([]);

  // Vertical pillars every 6 segments
  ctx.globalAlpha = 0.28;
  for (let i = 0; i < segs; i += 6) {{
    ctx.beginPath();
    ctx.moveTo(botPts[i][0], botPts[i][1]);
    ctx.lineTo(topPts[i][0], topPts[i][1]);
    ctx.stroke();
  }}
  ctx.restore();

  // Zone label at top center
  const lbl = project(z.cx, z.cy, z.h + 6, target);
  ctx.save();
  ctx.fillStyle = z.color;
  ctx.font = '600 11px Segoe UI, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText(z.name, lbl[0], lbl[1]);
  ctx.restore();
}}

function drawBuilding3D(b, target) {{
  const x0 = b.cx - b.wx / 2, x1 = b.cx + b.wx / 2;
  const y0 = b.cy - b.dy / 2, y1 = b.cy + b.dy / 2;
  const h = b.hz;
  const v = [
    project(x0, y0, 0, target), project(x1, y0, 0, target),
    project(x1, y1, 0, target), project(x0, y1, 0, target),
    project(x0, y0, h, target), project(x1, y0, h, target),
    project(x1, y1, h, target), project(x0, y1, h, target),
  ];
  const faces = [
    {{ idx: [0,1,5,4], shade: 0.78 }},
    {{ idx: [1,2,6,5], shade: 0.65 }},
    {{ idx: [2,3,7,6], shade: 0.72 }},
    {{ idx: [3,0,4,7], shade: 0.85 }},
    {{ idx: [4,5,6,7], shade: 1.00 }},
  ];
  faces.sort((fa, fb) => {{
    const za = fa.idx.reduce((s, i) => s + v[i][2], 0) / 4;
    const zb = fb.idx.reduce((s, i) => s + v[i][2], 0) / 4;
    return zb - za;
  }});
  ctx.save();
  faces.forEach(f => {{
    ctx.beginPath();
    f.idx.forEach((vi, k) => k === 0 ? ctx.moveTo(v[vi][0], v[vi][1]) : ctx.lineTo(v[vi][0], v[vi][1]));
    ctx.closePath();
    ctx.fillStyle = b.color;
    ctx.globalAlpha = 0.82 * f.shade;
    ctx.fill();
    ctx.globalAlpha = 0.9;
    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 0.8;
    ctx.stroke();
  }});
  ctx.restore();
}}

function drawQuadcopter3D(f, target) {{
  const x = f.tx, y = f.ty, z = f.tz;
  const armLen = 9.5;
  const yawRad = (f.yaw || 0) * Math.PI / 180;

  // Ground shadow drop line
  drawLine3D([x, y, 0], [x, y, z], target, 'rgba(255,255,255,0.28)', 1.0, [3, 3]);
  const gPt = project(x, y, 0, target);
  ctx.save();
  ctx.beginPath();
  ctx.arc(gPt[0], gPt[1], 4, 0, Math.PI * 2);
  ctx.fillStyle = 'rgba(15,23,42,0.75)';
  ctx.fill();
  ctx.restore();

  // If position disagreement e(k) > 3m, draw yellow discrepancy vector to reported_pos
  if (f.ek > 3.0) {{
    drawLine3D([x, y, z], [f.rx, f.ry, f.rz], target, '#facc15', 1.4, [4, 3]);
    const rp = project(f.rx, f.ry, f.rz, target);
    ctx.save();
    ctx.beginPath();
    ctx.arc(rp[0], rp[1], 4, 0, Math.PI * 2);
    ctx.fillStyle = '#facc15';
    ctx.fill();
    ctx.restore();
  }}

  // 4 quadrotor arms in world XY rotated by yaw
  const angles = [yawRad + Math.PI/4, yawRad + 3*Math.PI/4, yawRad - Math.PI/4, yawRad - 3*Math.PI/4];
  const center2d = project(x, y, z, target);

  angles.forEach((ang) => {{
    const rx = x + armLen * Math.cos(ang);
    const ry = y + armLen * Math.sin(ang);
    drawLine3D([x, y, z], [rx, ry, z], target, '#f8fafc', 2.2);
    const tip = project(rx, ry, z, target);
    const rRad = Math.max(4, 1800 / Math.max(200, tip[2]));
    ctx.save();
    ctx.beginPath();
    ctx.ellipse(tip[0], tip[1], rRad, rRad * 0.55, 0, 0, Math.PI * 2);
    ctx.strokeStyle = f.atk ? '#fb923c' : '#38bdf8';
    ctx.lineWidth = 1.6;
    ctx.stroke();
    // Spinning blade line
    ctx.beginPath();
    ctx.moveTo(tip[0] - rRad * Math.cos(rotorAngle), tip[1] - rRad * 0.5 * Math.sin(rotorAngle));
    ctx.lineTo(tip[0] + rRad * Math.cos(rotorAngle), tip[1] + rRad * 0.5 * Math.sin(rotorAngle));
    ctx.strokeStyle = '#e2e8f0';
    ctx.lineWidth = 1.1;
    ctx.stroke();
    ctx.restore();
  }});

  // Central fuselage glow
  ctx.save();
  ctx.beginPath();
  ctx.arc(center2d[0], center2d[1], 5.2, 0, Math.PI * 2);
  ctx.fillStyle = f.safe ? activeScenario.color : '#ef4444';
  ctx.fill();
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 1.5;
  ctx.stroke();
  ctx.restore();
}}

function render() {{
  ctx.clearRect(0, 0, box.clientWidth, box.clientHeight);
  const frames = activeScenario.frames;
  const f = frames[frameIdx] || frames[0];
  const target = chaseMode ? [f.tx, f.ty, f.tz] : [300, 300, 35];

  // 1. Ground 3D Grid (0..600m, every 60m)
  for (let g = 0; g <= 600; g += 60) {{
    drawLine3D([g, 0, 0], [g, 600, 0], target, 'rgba(51,65,85,0.55)', g % 120 === 0 ? 1.2 : 0.6);
    drawLine3D([0, g, 0], [600, g, 0], target, 'rgba(51,65,85,0.55)', g % 120 === 0 ? 1.2 : 0.6);
  }}
  // Vertical altitude reference pole at origin (0,0,0..120m)
  drawLine3D([0, 0, 0], [0, 0, 120], target, '#64748b', 1.5);
  [0, 40, 80, 120].forEach(zTick => {{
    const p = project(0, 0, zTick, target);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '10px Segoe UI';
    ctx.fillText(zTick + 'm', p[0] - 26, p[1] + 3);
  }});

  // 2. Cylindrical 3D Airspace Zones
  DATA.zones.forEach(z => drawCylinderZone(z, target));

  // 3. 3D Industrial Buildings
  DATA.buildings.forEach(b => drawBuilding3D(b, target));

  // 4. Baseline Reference 3D Trajectory
  if (DATA.baseline.length > 1) {{
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash([5, 5]);
    DATA.baseline.forEach((pt, i) => {{
      const sp = project(pt[0], pt[1], pt[2], target);
      i === 0 ? ctx.moveTo(sp[0], sp[1]) : ctx.lineTo(sp[0], sp[1]);
    }});
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.72)';
    ctx.lineWidth = 2.0;
    ctx.stroke();
    ctx.restore();
  }}

  // 5. Reported Telemetry Trajectory up to current frame (dotted yellow)
  if (frameIdx > 1) {{
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash([2, 4]);
    for (let i = 0; i <= frameIdx; i += 2) {{
      const fr = frames[i];
      const sp = project(fr.rx, fr.ry, fr.rz, target);
      i === 0 ? ctx.moveTo(sp[0], sp[1]) : ctx.lineTo(sp[0], sp[1]);
    }}
    ctx.strokeStyle = 'rgba(250, 204, 21, 0.78)';
    ctx.lineWidth = 1.6;
    ctx.stroke();
    ctx.restore();
  }}

  // 6. True 3D Trajectory Ribbon + Ground Shadow up to current frame
  if (frameIdx > 0) {{
    ctx.save();
    ctx.beginPath();
    for (let i = 0; i <= frameIdx; i++) {{
      const fr = frames[i];
      const sp = project(fr.tx, fr.ty, 0, target);
      i === 0 ? ctx.moveTo(sp[0], sp[1]) : ctx.lineTo(sp[0], sp[1]);
    }}
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.30)';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    ctx.beginPath();
    for (let i = 0; i <= frameIdx; i++) {{
      const fr = frames[i];
      const sp = project(fr.tx, fr.ty, fr.tz, target);
      i === 0 ? ctx.moveTo(sp[0], sp[1]) : ctx.lineTo(sp[0], sp[1]);
    }}
    ctx.strokeStyle = activeScenario.color;
    ctx.lineWidth = 3.0;
    ctx.stroke();
    ctx.restore();
  }}

  // 7. Animated 3D Quadcopter
  drawQuadcopter3D(f, target);

  // 8. Update HUD Overlay
  const atkBadge = f.atk
    ? '<span class="badge badge-atk">CYBER EFFECT ACTIVE</span>'
    : '<span class="badge badge-idle">MONITORING</span>';
  const safeBadge = f.safe
    ? '<span class="badge badge-safe">WITHIN 3D LIMITS</span>'
    : '<span class="badge badge-warn">SAFETY BREACH</span>';

  let authLine = '';
  if (f.auth && f.auth !== 'NONE') {{
    authLine = `<div><b>Auth Check:</b> <span style="color:#38bdf8">${{f.auth}}</span></div>`;
  }}

  hud.innerHTML = `
    <div class="hud-title">${{activeScenario.label}}</div>
    <div style="margin-bottom:5px;">${{atkBadge}} ${{safeBadge}}</div>
    <div><b>Time:</b> ${{f.t.toFixed(1)}} s &nbsp;|&nbsp; <b>Speed:</b> ${{f.spd.toFixed(1)}} m/s</div>
    <div><b>True 3D Pos:</b> (${{f.tx.toFixed(1)}}, ${{f.ty.toFixed(1)}}, ${{f.tz.toFixed(1)}}) m</div>
    <div><b>Disagreement e(k):</b> <span style="color:${{f.ek > 8 ? '#facc15' : '#cbd5e1'}}">${{f.ek.toFixed(2)}} m</span></div>
    <div><b>Control Mode:</b> ${{f.mode}}</div>
    <div><b>Nav / Comm:</b> ${{f.nav}} / ${{f.comm}}</div>
    ${{authLine}}
    <div><b>Mission Progress:</b> ${{f.prog.toFixed(1)}}%</div>
  `;

  scrubber.value = frameIdx;
  timeLabel.textContent = f.t.toFixed(1) + 's / ' + frames[frames.length - 1].t.toFixed(1) + 's';
}}

let tickAccum = 0;
function loop() {{
  rotorAngle += 0.65;
  const maxIdx = activeScenario.frames.length - 1;
  if (playing) {{
    tickAccum += speedMult * 0.45;
    if (tickAccum >= 1) {{
      const stepAdv = Math.floor(tickAccum);
      tickAccum -= stepAdv;
      frameIdx = Math.min(maxIdx, frameIdx + stepAdv);
      if (frameIdx >= maxIdx) {{
        playing = false;
        btnPlay.textContent = 'Replay';
      }}
    }}
  }}
  render();
  requestAnimationFrame(loop);
}}
loop();
</script>
</body>
</html>"""
    return html
