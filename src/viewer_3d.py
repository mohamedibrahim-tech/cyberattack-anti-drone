"""
Offline Interactive 3D Tactical Airspace Viewer (Pure HTML5 Canvas + JS 3D Engine).

Features:
- Globally depth-sorted 3D industrial buildings (Main Turbine Hall with windows,
  tiered SCADA Control Tower with blinking beacon, Cylindrical Cooling Towers,
  High-Voltage Substation, Radar Dish with rotating sweep, Civilian Housing & Highway).
- Realistic 3D tilted Quadcopter UAV (fuselage, landing skids, camera gimbal,
  4 motor arms, spinning translucent rotor discs, green/red navigation LEDs)
  AND animated 3D flapping Bird Flock for biological false-alarm testing.
- Live 3D Waypoint markers and animated Reconnaissance Laser Scanning Cone +
  5.0s Hover Progress Ring when the intruder executes its mission over the Core.
"""

import json
from typing import Dict, Optional
import pandas as pd

from src.config import SCENARIO_METADATA, ScenarioConfig


def _serialize_frames(traj_df: pd.DataFrame) -> list:
    frames = []
    has_loiter = "loiter_time_sec" in traj_df.columns
    has_entity = "entity_type" in traj_df.columns
    has_tclass = "target_classification" in traj_df.columns
    has_mdop = "micro_doppler_sig" in traj_df.columns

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
            "loiter": round(float(row["loiter_time_sec"]), 2) if has_loiter else 0.0,
            "done": bool(row["mission_completed"]),
            "landed": bool(row["landed"]),
            "mode": str(row["control_mode"]),
            "nav": str(row["nav_status"]),
            "comm": str(row["comm_status"]),
            "atk": bool(row["attack_active"]),
            "safe": bool(row["is_safe"]),
            "auth": str(row["cmd_auth_event"]),
            "etype": str(row["entity_type"]) if has_entity else "uav",
            "tclass": str(row["target_classification"]) if has_tclass else "HOSTILE_UAV",
            "mdop": str(row["micro_doppler_sig"]) if has_mdop else "ROTOR_BLADE_FLASH",
        })
    return frames


def build_interactive_3d_html(
    traj_df: pd.DataFrame,
    scenario_key: str,
    config: Optional[ScenarioConfig] = None,
    baseline_df: Optional[pd.DataFrame] = None,
    height_px: int = 620,
    all_scenarios: Optional[Dict[str, pd.DataFrame]] = None,
) -> str:
    cfg = config or ScenarioConfig()
    meta = SCENARIO_METADATA.get(scenario_key, {"label": scenario_key, "color": "#f97316"})

    scenarios_map = {}
    if all_scenarios:
        for k, df_k in all_scenarios.items():
            m_k = SCENARIO_METADATA.get(k, {"label": k, "color": "#f97316"})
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
            "name": "Restricted Core (No-Fly)",
            "cx": cfg.core_restricted_zone.center_x,
            "cy": cfg.core_restricted_zone.center_y,
            "r": cfg.core_restricted_zone.radius,
            "h": cfg.core_restricted_zone.max_alt,
            "color": "#ef4444",
            "alpha": 0.14,
        },
        {
            "name": "Early-Warning Radar Zone",
            "cx": cfg.early_warning_zone.center_x,
            "cy": cfg.early_warning_zone.center_y,
            "r": cfg.early_warning_zone.radius,
            "h": 90.0,
            "color": "#f59e0b",
            "alpha": 0.055,
        },
        {
            "name": "Safe Landing Pad [H]",
            "cx": cfg.safe_diversion_zone.center_x,
            "cy": cfg.safe_diversion_zone.center_y,
            "r": cfg.safe_diversion_zone.radius,
            "h": 68.0,
            "color": "#22c55e",
            "alpha": 0.14,
        },
        {
            "name": "Civilian Area (No-Harm)",
            "cx": cfg.civilian_hazard_zone.center_x,
            "cy": cfg.civilian_hazard_zone.center_y,
            "r": cfg.civilian_hazard_zone.radius,
            "h": 72.0,
            "color": "#a855f7",
            "alpha": 0.11,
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
            "stype": getattr(b, "shape_type", "box"),
        }
        for b in cfg.facility_buildings
    ]

    scaled_wps = [list(wp) for wp in cfg.get_scaled_waypoints()]

    payload_json = json.dumps({
        "initialScenarioKey": scenario_key,
        "scenarios": scenarios_map,
        "hasSwitcher": bool(all_scenarios and len(scenarios_map) > 1),
        "baseline": base_pts,
        "zones": zones_data,
        "buildings": buildings_data,
        "waypoints": scaled_wps,
        "launch": list(cfg.launch_point),
        "loiterReq": cfg.target_loiter_required_sec,
    })

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }}
  body {{ background: #070d1a; color: #e2e8f0; overflow: hidden; user-select: none; }}
  #wrapper {{ position: relative; width: 100%; height: {height_px}px; display: flex; flex-direction: column; border-radius: 10px; overflow: hidden; border: 1px solid #1e293b; }}
  #canvas-box {{ position: relative; flex: 1; width: 100%; overflow: hidden; cursor: grab; }}
  #canvas-box:active {{ cursor: grabbing; }}
  canvas {{ display: block; width: 100%; height: 100%; }}
  .hud-top-left {{
    position: absolute; top: 12px; left: 12px;
    background: rgba(10, 18, 34, 0.88); border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 10px; padding: 11px 14px; font-size: 12px; line-height: 1.55;
    backdrop-filter: blur(8px); min-width: 285px; pointer-events: none;
    box-shadow: 0 8px 24px rgba(0,0,0,0.45);
  }}
  .hud-title {{ font-size: 13px; font-weight: 700; color: #38bdf8; margin-bottom: 5px; }}
  .badge {{ display: inline-block; padding: 1px 8px; border-radius: 999px; font-weight: 600; font-size: 10.5px; margin-right: 4px; }}
  .badge-safe {{ background: rgba(34,197,94,0.2); color: #4ade80; border: 1px solid #22c55e; }}
  .badge-warn {{ background: rgba(239,68,68,0.25); color: #f87171; border: 1px solid #ef4444; }}
  .badge-atk {{ background: rgba(249,115,22,0.25); color: #fb923c; border: 1px solid #f97316; }}
  .badge-bio {{ background: rgba(234,179,8,0.22); color: #fde047; border: 1px solid #eab308; }}
  .badge-idle {{ background: rgba(100,116,139,0.25); color: #cbd5e1; border: 1px solid #64748b; }}
  .prog-wrap {{ width: 100%; height: 7px; background: #1e293b; border-radius: 99px; overflow: hidden; margin-top: 4px; }}
  .prog-bar {{ height: 100%; border-radius: 99px; transition: width 0.1s; }}
  .hud-legend {{
    position: absolute; top: 12px; right: 12px;
    background: rgba(10, 18, 34, 0.85); border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 10px; padding: 9px 12px; font-size: 11px; line-height: 1.6;
    backdrop-filter: blur(6px);
  }}
  .leg-row {{ display: flex; align-items: center; gap: 7px; }}
  .swatch {{ width: 11px; height: 11px; border-radius: 3px; display: inline-block; }}
  .hud-safety-footer {{
    position: absolute; bottom: 10px; left: 12px;
    background: rgba(10, 18, 34, 0.86); border: 1px solid rgba(234, 179, 8, 0.45);
    color: #fde047; border-radius: 7px; padding: 4px 10px; font-size: 11px;
    font-weight: 600; pointer-events: none;
  }}
  select#scenario-select {{
    background: #1e293b; color: #f8fafc; border: 1px solid #38bdf8;
    border-radius: 6px; padding: 4px 8px; font-size: 12px; cursor: pointer;
  }}
  .controls-bar {{
    height: 48px; background: #0b1324; border-top: 1px solid #1e293b;
    display: flex; align-items: center; gap: 9px; padding: 0 14px; font-size: 12px;
  }}
  button {{
    background: #1e293b; color: #f1f5f9; border: 1px solid #334155;
    border-radius: 6px; padding: 5px 10px; font-size: 11.5px; cursor: pointer;
    transition: all 0.15s;
  }}
  button:hover {{ background: #334155; }}
  button.primary {{ background: #0284c7; border-color: #38bdf8; font-weight: 600; }}
  button.primary:hover {{ background: #0369a1; }}
  input[type=range] {{ flex: 1; accent-color: #38bdf8; cursor: pointer; }}
</style>
</head>
<body>
<div id="wrapper">
  <div id="canvas-box">
    <canvas id="scene"></canvas>
    <div class="hud-top-left" id="hud"></div>
    <div class="hud-legend">
      <div style="font-weight:700;color:#e2e8f0;margin-bottom:3px;">3D Tactical Airspace</div>
      <div class="leg-row"><span class="swatch" style="background:#ef4444"></span>Protected Power Plant Core</div>
      <div class="leg-row"><span class="swatch" style="background:#f59e0b"></span>Early-Warning Radar Buffer</div>
      <div class="leg-row"><span class="swatch" style="background:#22c55e"></span>Safe Landing Helipad [H]</div>
      <div class="leg-row"><span class="swatch" style="background:#a855f7"></span>Civilian Area &amp; Highway</div>
      <div class="leg-row"><span class="swatch" style="background:#3b82f6"></span>Baseline Reference Route</div>
      <div class="leg-row"><span class="swatch" id="leg-actual"></span>Active 3D Flight Path</div>
      <div class="leg-row"><span class="swatch" style="background:#facc15"></span>Reported Position p_rep(k)</div>
      <div style="margin-top:4px;color:#94a3b8;font-size:10px;">Mouse Drag: 360&deg; Orbit | Scroll: Zoom</div>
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
    <span id="time-label" style="min-width:86px;text-align:right;font-variant-numeric:tabular-nums;">0.0s</span>
    <button onclick="setCam(0.55, 0.46, 1.06)">3D Iso</button>
    <button onclick="setCam(0.45, 0.34, 1.45)">Close 3D</button>
    <button onclick="setCam(0.0, 1.52, 0.96)">Top Radar</button>
    <button onclick="setCam(0.0, 0.08, 1.08)">Side Alt</button>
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
let camAzimuth = 0.55;
let camElevation = 0.46;
let camZoom = 1.06;
let dragging = false;
let lastMouseX = 0, lastMouseY = 0;
let animPhase = 0;

function setCam(az, el, zm) {{
  chaseMode = false;
  btnChase.textContent = 'Chase: Off';
  camAzimuth = az; camElevation = el; camZoom = zm;
}}

btnChase.onclick = () => {{
  chaseMode = !chaseMode;
  btnChase.textContent = chaseMode ? 'Chase: ON' : 'Chase: Off';
  if (chaseMode) camZoom = 1.65;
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
  camElevation = Math.max(0.06, Math.min(1.52, camElevation + dy * 0.007));
}});
box.addEventListener('wheel', (e) => {{
  e.preventDefault();
  camZoom = Math.max(0.55, Math.min(3.0, camZoom * (e.deltaY < 0 ? 1.09 : 0.92)));
}}, {{ passive: false }});

function resize() {{
  const dpr = window.devicePixelRatio || 1;
  canvas.width = box.clientWidth * dpr;
  canvas.height = box.clientHeight * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
window.addEventListener('resize', resize);
resize();

function project(wx, wy, wz, targetCenter) {{
  const dx = wx - targetCenter[0];
  const dy = wy - targetCenter[1];
  const dz = (wz - targetCenter[2]) * 1.45;

  const cosA = Math.cos(camAzimuth), sinA = Math.sin(camAzimuth);
  const cosE = Math.cos(camElevation), sinE = Math.sin(camElevation);

  // Right-handed ENU orbit camera: +rx = Right, +ry = Forward (into scene), +dz = Up
  const rx =  dx * cosA + dy * sinA;
  const ry = -dx * sinA + dy * cosA;

  const up    = ry * sinE + dz * cosE;
  const depth = ry * cosE - dz * sinE + 900 / camZoom;

  const fov = 780;
  const scale = fov / Math.max(80, depth);
  return [box.clientWidth * 0.51 + rx * scale, box.clientHeight * 0.55 - up * scale, depth, scale];
}}

function shadeHex(hex, factor) {{
  const n = parseInt(hex.replace('#',''), 16);
  const r = Math.min(255, Math.max(0, Math.round(((n >> 16) & 255) * factor)));
  const g = Math.min(255, Math.max(0, Math.round(((n >> 8) & 255) * factor)));
  const b = Math.min(255, Math.max(0, Math.round((n & 255) * factor)));
  return `rgb(${{r}},${{g}},${{b}})`;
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

function drawPoly3D(pts3d, target, fillStyle, strokeStyle, lineWidth=1.0, alpha=1.0) {{
  const p2 = pts3d.map(p => project(p[0], p[1], p[2], target));
  ctx.save();
  ctx.beginPath();
  p2.forEach((p, i) => i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1]));
  ctx.closePath();
  ctx.globalAlpha = alpha;
  if (fillStyle) {{ ctx.fillStyle = fillStyle; ctx.fill(); }}
  if (strokeStyle) {{ ctx.strokeStyle = strokeStyle; ctx.lineWidth = lineWidth; ctx.stroke(); }}
  ctx.restore();
}}

function drawGroundAndPads(target) {{
  // 1. Tactical Ground Baseplate
  drawPoly3D([[0,0,0],[600,0,0],[600,600,0],[0,600,0]], target, 'rgba(15, 23, 42, 0.72)', '#1e293b', 1.5);

  // Grid lines & coordinate labels
  for (let g = 0; g <= 600; g += 60) {{
    const major = (g % 120 === 0);
    drawLine3D([g, 0, 0], [g, 600, 0], target, major ? 'rgba(71,85,105,0.52)' : 'rgba(51,65,85,0.28)', major ? 1.1 : 0.6);
    drawLine3D([0, g, 0], [600, g, 0], target, major ? 'rgba(71,85,105,0.52)' : 'rgba(51,65,85,0.28)', major ? 1.1 : 0.6);
  }}

  // 2. Industrial Facility Concrete Apron under Core
  drawPoly3D([[368,368,0.1],[476,368,0.1],[476,474,0.1],[368,474,0.1]], target, 'rgba(30, 41, 59, 0.92)', '#475569', 1.0);

  // 3. Civilian Highway Road running through Civilian Corridor
  drawPoly3D([[375,140,0.15],[565,205,0.15],[558,222,0.15],[368,157,0.15]], target, '#1e293b', '#475569', 0.8);
  drawLine3D([371,148.5,0.2], [561,213.5,0.2], target, '#eab308', 1.1, [5, 5]);

  // 4. Safe Containment Helipad [H] at (155, 445)
  const hSegs = 28;
  const hRing = [];
  for (let i = 0; i < hSegs; i++) {{
    const a = (i / hSegs) * Math.PI * 2;
    hRing.push([155 + 22 * Math.cos(a), 445 + 22 * Math.sin(a), 0.2]);
  }}
  drawPoly3D(hRing, target, 'rgba(22, 163, 74, 0.28)', '#4ade80', 1.8);
  // Draw 'H' marking on Helipad
  drawLine3D([149, 438, 0.3], [149, 452, 0.3], target, '#4ade80', 2.2);
  drawLine3D([161, 438, 0.3], [161, 452, 0.3], target, '#4ade80', 2.2);
  drawLine3D([149, 445, 0.3], [161, 445, 0.3], target, '#4ade80', 2.2);

  // 5. Launch Pad [L] at (55, 60)
  const lPt = DATA.launch;
  drawPoly3D([
    [lPt[0]-10, lPt[1]-10, 0.2], [lPt[0]+10, lPt[1]-10, 0.2],
    [lPt[0]+10, lPt[1]+10, 0.2], [lPt[0]-10, lPt[1]+10, 0.2]
  ], target, 'rgba(56, 189, 248, 0.22)', '#38bdf8', 1.5);
  const lp2 = project(lPt[0], lPt[1], 2.0, target);
  ctx.fillStyle = '#38bdf8';
  ctx.font = '700 10px Segoe UI';
  ctx.textAlign = 'center';
  ctx.fillText('LAUNCH', lp2[0], lp2[1] + 13);

  // 6. Ground 3D Radar Station & Rotating Radar Sweep at (372, 382)
  const rSweepAng = animPhase * 0.45;
  const rx = 372, ry = 382;
  const sweepEnd = [rx + 185 * Math.cos(rSweepAng), ry + 185 * Math.sin(rSweepAng), 0.4];
  const sweepSide = [rx + 185 * Math.cos(rSweepAng - 0.24), ry + 185 * Math.sin(rSweepAng - 0.24), 0.4];
  drawPoly3D([[rx, ry, 0.4], sweepEnd, sweepSide], target, 'rgba(56, 189, 248, 0.11)', null, 0);
  drawLine3D([rx, ry, 10], sweepEnd, target, 'rgba(56, 189, 248, 0.35)', 1.0);

  // Vertical Altitude Scale Pole at (0, 0, 0..120m)
  drawLine3D([0, 0, 0], [0, 0, 125], target, '#64748b', 1.8);
  [0, 30, 60, 90, 120].forEach(zTick => {{
    const p = project(0, 0, zTick, target);
    drawLine3D([0, 0, zTick], [10, 0, zTick], target, '#94a3b8', 1.2);
    ctx.fillStyle = zTick === 120 ? '#f87171' : '#94a3b8';
    ctx.font = '600 10px Segoe UI';
    ctx.textAlign = 'right';
    ctx.fillText(zTick + 'm', p[0] - 6, p[1] + 3);
  }});
}}

function drawCylinderZone(z, target) {{
  const segs = 40;
  const botPts = [], topPts = [];
  for (let i = 0; i <= segs; i++) {{
    const ang = (i / segs) * Math.PI * 2;
    const px = z.cx + z.r * Math.cos(ang);
    const py = z.cy + z.r * Math.sin(ang);
    botPts.push(project(px, py, 0.25, target));
    topPts.push(project(px, py, z.h, target));
  }}
  ctx.save();
  ctx.beginPath();
  botPts.forEach((p, idx) => idx === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1]));
  ctx.closePath();
  ctx.fillStyle = z.color;
  ctx.globalAlpha = z.alpha;
  ctx.fill();
  ctx.globalAlpha = 0.85;
  ctx.strokeStyle = z.color;
  ctx.lineWidth = 1.8;
  ctx.stroke();

  ctx.beginPath();
  topPts.forEach((p, idx) => idx === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1]));
  ctx.closePath();
  ctx.globalAlpha = 0.42;
  ctx.setLineDash([4, 4]);
  ctx.stroke();
  ctx.setLineDash([]);

  ctx.globalAlpha = 0.22;
  for (let i = 0; i < segs; i += 5) {{
    ctx.beginPath();
    ctx.moveTo(botPts[i][0], botPts[i][1]);
    ctx.lineTo(topPts[i][0], topPts[i][1]);
    ctx.stroke();
  }}
  ctx.restore();

  // Crisp pill label at top
  const lbl = project(z.cx, z.cy, z.h + 7, target);
  ctx.save();
  ctx.font = '600 10.5px Segoe UI, sans-serif';
  const tw = ctx.measureText(z.name).width + 12;
  ctx.fillStyle = 'rgba(10, 18, 34, 0.82)';
  ctx.strokeStyle = z.color;
  ctx.lineWidth = 1.0;
  ctx.beginPath();
  ctx.roundRect(lbl[0] - tw/2, lbl[1] - 10, tw, 16, 4);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = z.color;
  ctx.textAlign = 'center';
  ctx.fillText(z.name, lbl[0], lbl[1] + 2);
  ctx.restore();
}}

// Collects all 3D building polygons for global back-to-front depth sorting
function collectBuildingPolys(target) {{
  const polys = [];

  function pushQuad(pts3d, fill, stroke='#64748b', lw=0.75) {{
    const proj = pts3d.map(p => project(p[0], p[1], p[2], target));
    const avgZ = proj.reduce((s, p) => s + p[2], 0) / proj.length;
    polys.push({{ proj, avgZ, fill, stroke, lw }});
  }}

  function addBox(cx, cy, z0, wx, dy, hz, baseColor, addWindows=false) {{
    const x0 = cx - wx/2, x1 = cx + wx/2;
    const y0 = cy - dy/2, y1 = cy + dy/2;
    const z1 = z0 + hz;
    pushQuad([[x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1]], shadeHex(baseColor, 0.92));
    pushQuad([[x1,y0,z0],[x1,y1,z0],[x1,y1,z1],[x1,y0,z1]], shadeHex(baseColor, 0.72));
    pushQuad([[x1,y1,z0],[x0,y1,z0],[x0,y1,z1],[x1,y1,z1]], shadeHex(baseColor, 0.80));
    pushQuad([[x0,y1,z0],[x0,y0,z0],[x0,y0,z1],[x0,y1,z1]], shadeHex(baseColor, 1.02));
    pushQuad([[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]], shadeHex(baseColor, 1.18), '#94a3b8', 0.9);

    if (addWindows && hz >= 15) {{
      for (let wz = z0 + 5; wz < z1 - 4; wz += 6.5) {{
        pushQuad([[x0+3, y0-0.15, wz],[x1-3, y0-0.15, wz],[x1-3, y0-0.15, wz+2.2],[x0+3, y0-0.15, wz+2.2]], '#fde047', null, 0);
        pushQuad([[x0-0.15, y0+3, wz],[x0-0.15, y1-3, wz],[x0-0.15, y1-3, wz+2.2],[x0-0.15, y0+3, wz+2.2]], '#38bdf8', null, 0);
      }}
    }}
  }}

  function addCylinderSilo(cx, cy, rTop, rBot, hz, baseColor) {{
    const segs = 14;
    const topRing = [];
    for (let i = 0; i < segs; i++) {{
      const a0 = (i / segs) * Math.PI * 2;
      const a1 = ((i + 1) / segs) * Math.PI * 2;
      const shade = 0.72 + 0.40 * (0.5 + 0.5 * Math.cos(a0 - 0.8));
      const p0 = [cx + rBot * Math.cos(a0), cy + rBot * Math.sin(a0), 0];
      const p1 = [cx + rBot * Math.cos(a1), cy + rBot * Math.sin(a1), 0];
      const p2 = [cx + rTop * Math.cos(a1), cy + rTop * Math.sin(a1), hz];
      const p3 = [cx + rTop * Math.cos(a0), cy + rTop * Math.sin(a0), hz];
      pushQuad([p0, p1, p2, p3], shadeHex(baseColor, shade), shadeHex(baseColor, shade * 0.85), 0.5);
      topRing.push(p3);
    }}
    pushQuad(topRing, '#1e293b', '#cbd5e1', 1.0);
  }}

  DATA.buildings.forEach(b => {{
    if (b.stype === 'silo') {{
      addCylinderSilo(b.cx, b.cy, b.wx * 0.36, b.wx * 0.50, b.hz, b.color);
    }} else if (b.stype === 'tower') {{
      addBox(b.cx, b.cy, 0, b.wx, b.dy, b.hz * 0.72, b.color, true);
      addBox(b.cx, b.cy, b.hz * 0.72, b.wx * 1.28, b.dy * 1.28, b.hz * 0.18, '#1e293b', true);
      addBox(b.cx, b.cy, b.hz * 0.90, b.wx * 0.7, b.dy * 0.7, b.hz * 0.10, '#475569', false);
    }} else if (b.stype === 'substation') {{
      addBox(b.cx, b.cy, 0, b.wx, b.dy, b.hz * 0.65, b.color, false);
      addBox(b.cx - 5, b.cy, b.hz * 0.65, 5, 5, b.hz * 0.45, '#38bdf8', false);
      addBox(b.cx + 5, b.cy, b.hz * 0.65, 5, 5, b.hz * 0.45, '#38bdf8', false);
    }} else {{
      addBox(b.cx, b.cy, 0, b.wx, b.dy, b.hz, b.color, true);
    }}
  }});

  // Add Radar Station pedestal at (372, 382)
  addBox(372, 382, 0, 7, 7, 8, '#334155', false);

  polys.sort((a, b) => b.avgZ - a.avgZ);
  polys.forEach(poly => {{
    ctx.save();
    ctx.beginPath();
    poly.proj.forEach((p, i) => i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1]));
    ctx.closePath();
    ctx.fillStyle = poly.fill;
    ctx.fill();
    if (poly.stroke && poly.lw > 0) {{
      ctx.strokeStyle = poly.stroke;
      ctx.lineWidth = poly.lw;
      ctx.stroke();
    }}
    ctx.restore();
  }});

  // Blinking red beacon on top of SCADA Control Tower (386, 446, 42m)
  drawLine3D([386, 446, 42], [386, 446, 51], target, '#cbd5e1', 1.6);
  const bcn = project(386, 446, 51.5, target);
  const pulse = 0.5 + 0.5 * Math.sin(animPhase * 3.2);
  ctx.save();
  ctx.beginPath();
  ctx.arc(bcn[0], bcn[1], 3.2 + 2.0 * pulse, 0, Math.PI * 2);
  ctx.fillStyle = `rgba(239, 68, 68, ${{0.45 + 0.55 * pulse}})`;
  ctx.fill();
  ctx.restore();
}}

function drawWaypointsAndMissionCone(f, target) {{
  // Draw planned mission waypoints for hostile scenarios
  if (f.etype === 'uav' && activeKey !== 'benign_authorized_uav') {{
    const labels = ['CLIMB', 'WP1', 'WP2', 'TARGET (5s HOVER)'];
    DATA.waypoints.forEach((wp, i) => {{
      const p = project(wp[0], wp[1], wp[2], target);
      const isTarget = (i === DATA.waypoints.length - 1);
      ctx.save();
      ctx.beginPath();
      ctx.arc(p[0], p[1], isTarget ? 5.5 : 3.5, 0, Math.PI * 2);
      ctx.fillStyle = isTarget ? 'rgba(239, 68, 68, 0.35)' : 'rgba(56, 189, 248, 0.28)';
      ctx.fill();
      ctx.strokeStyle = isTarget ? '#f87171' : '#38bdf8';
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.fillStyle = isTarget ? '#fca5a5' : '#94a3b8';
      ctx.font = isTarget ? '700 10px Segoe UI' : '600 9.5px Segoe UI';
      ctx.textAlign = 'center';
      ctx.fillText(labels[i] || ('WP'+i), p[0], p[1] - 8);
      ctx.restore();
    }});
  }}

  // Active Reconnaissance / Payload Scanning Laser Cone over Main Turbine Hall!
  if (f.loiter > 0.05 || f.mode === 'TARGET_LOITER') {{
    const x = f.tx, y = f.ty, z = f.tz;
    const roofZ = 26.0;
    const coneR = 16 + 4 * Math.sin(animPhase * 4.0);
    const segs = 20;
    for (let i = 0; i < segs; i += 2) {{
      const a0 = (i / segs) * Math.PI * 2 + animPhase * 0.8;
      const a1 = ((i + 1) / segs) * Math.PI * 2 + animPhase * 0.8;
      const c0 = [x + coneR * Math.cos(a0), y + coneR * Math.sin(a0), roofZ];
      const c1 = [x + coneR * Math.cos(a1), y + coneR * Math.sin(a1), roofZ];
      drawPoly3D([[x, y, z - 1.5], c0, c1], target, f.done ? 'rgba(239, 68, 68, 0.26)' : 'rgba(56, 189, 248, 0.22)', null, 0);
    }}
    // Floating Mission Execution Banner right above the drone
    const topP = project(x, y, z + 14, target);
    const loiterPct = Math.min(100, Math.round((f.loiter / DATA.loiterReq) * 100));
    const txt = f.done
      ? 'UNAUTHORIZED MISSION COMPLETED (100%)'
      : `EXECUTING MISSION (SCANNING PLANT): ${{f.loiter.toFixed(1)}}s / ${{DATA.loiterReq.toFixed(1)}}s (${{loiterPct}}%)`;
    ctx.save();
    ctx.font = '700 11px Segoe UI';
    const tw = ctx.measureText(txt).width + 18;
    ctx.fillStyle = f.done ? 'rgba(185, 28, 28, 0.92)' : 'rgba(14, 116, 144, 0.92)';
    ctx.strokeStyle = f.done ? '#fca5a5' : '#67e8f9';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(topP[0] - tw/2, topP[1] - 12, tw, 20, 6);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#ffffff';
    ctx.textAlign = 'center';
    ctx.fillText(txt, topP[0], topP[1] + 2);
    ctx.restore();
  }}
}}

// Realistic 3D Quadcopter Model with pitch/roll/yaw transform
function drawRealisticQuadcopter3D(f, target) {{
  const x = f.tx, y = f.ty, z = f.tz;
  const yaw = (f.yaw || 0) * Math.PI / 180;
  const pitch = (f.pitch || 0) * Math.PI / 180;
  const roll = (f.roll || 0) * Math.PI / 180;

  // Local body-frame (bx, by, bz) -> World ENU (wx, wy, wz)
  function toWorld(bx, by, bz) {{
    // Apply roll around X, pitch around Y, yaw around Z
    const y1 = by * Math.cos(roll) - bz * Math.sin(roll);
    const z1 = by * Math.sin(roll) + bz * Math.cos(roll);
    const x2 = bx * Math.cos(pitch) + z1 * Math.sin(pitch);
    const z2 = -bx * Math.sin(pitch) + z1 * Math.cos(pitch);
    const wx = x + x2 * Math.cos(yaw) - y1 * Math.sin(yaw);
    const wy = y + x2 * Math.sin(yaw) + y1 * Math.cos(yaw);
    return [wx, wy, z + z2];
  }}

  // 1. Ground shadow & altitude laser drop-line
  drawLine3D([x, y, 0.2], [x, y, z], target, 'rgba(148, 163, 184, 0.35)', 1.1, [3, 3]);
  const gPt = project(x, y, 0.2, target);
  ctx.save();
  ctx.beginPath();
  ctx.ellipse(gPt[0], gPt[1], 9, 5, 0, 0, Math.PI * 2);
  ctx.fillStyle = 'rgba(2, 6, 23, 0.65)';
  ctx.fill();
  ctx.restore();

  // 2. Disagreement e(k) yellow vector to reported_pos
  if (f.ek > 3.0) {{
    drawLine3D([x, y, z], [f.rx, f.ry, f.rz], target, '#facc15', 1.5, [4, 3]);
    const rp = project(f.rx, f.ry, f.rz, target);
    ctx.save();
    ctx.beginPath();
    ctx.arc(rp[0], rp[1], 4.5, 0, Math.PI * 2);
    ctx.fillStyle = '#facc15';
    ctx.fill();
    ctx.fillStyle = '#fde047';
    ctx.font = '600 9.5px Segoe UI';
    ctx.fillText('Believed p_hat', rp[0] + 7, rp[1] + 3);
    ctx.restore();
  }}

  // 3. Landing Skids underneath fuselage
  drawLine3D(toWorld(-5, -4.5, -3.2), toWorld(5, -4.5, -3.2), target, '#94a3b8', 2.0);
  drawLine3D(toWorld(-5, 4.5, -3.2), toWorld(5, 4.5, -3.2), target, '#94a3b8', 2.0);
  drawLine3D(toWorld(0, -4.5, 0), toWorld(0, -4.5, -3.2), target, '#64748b', 1.5);
  drawLine3D(toWorld(0, 4.5, 0), toWorld(0, 4.5, -3.2), target, '#64748b', 1.5);

  // 4. Four Carbon Rotor Arms + Motor Pods + Spinning Translucent Rotor Discs + LEDs
  const armConfigs = [
    {{ bx:  9.5, by:  9.5, led: '#22c55e' }},  // Front-Left (Green LED)
    {{ bx:  9.5, by: -9.5, led: '#22c55e' }},  // Front-Right (Green LED)
    {{ bx: -9.5, by:  9.5, led: '#ef4444' }},  // Rear-Left (Red LED)
    {{ bx: -9.5, by: -9.5, led: '#ef4444' }},  // Rear-Right (Red LED)
  ];

  armConfigs.forEach((ac, idx) => {{
    const hub = toWorld(ac.bx * 0.25, ac.by * 0.25, 0.4);
    const tip = toWorld(ac.bx, ac.by, 1.1);
    drawLine3D(hub, tip, target, '#cbd5e1', 2.8);

    // 3D Rotor disc polygon in body XY plane
    const rDisc = 5.4;
    const discPts = [];
    for (let s = 0; s < 14; s++) {{
      const a = (s / 14) * Math.PI * 2;
      discPts.push(toWorld(ac.bx + rDisc * Math.cos(a), ac.by + rDisc * Math.sin(a), 1.5));
    }}
    drawPoly3D(discPts, target, f.atk ? 'rgba(251, 146, 60, 0.24)' : 'rgba(56, 189, 248, 0.22)', f.atk ? '#fb923c' : '#38bdf8', 1.2);

    // Spinning propeller blades
    if (!f.landed) {{
      const bAng = animPhase * 6.5 + idx * 1.1;
      const b1 = toWorld(ac.bx + rDisc * Math.cos(bAng), ac.by + rDisc * Math.sin(bAng), 1.55);
      const b2 = toWorld(ac.bx - rDisc * Math.cos(bAng), ac.by - rDisc * Math.sin(bAng), 1.55);
      drawLine3D(b1, b2, target, '#f8fafc', 1.6);
    }}

    // Navigation LED
    const ledP = project(tip[0], tip[1], tip[2], target);
    ctx.save();
    ctx.beginPath();
    ctx.arc(ledP[0], ledP[1], 2.6, 0, Math.PI * 2);
    ctx.fillStyle = ac.led;
    ctx.fill();
    ctx.restore();
  }});

  // 5. Realistic 3D Central Fuselage Shell + Front Camera Gimbal
  const bodyTop = [toWorld(6.5, 0, 2.2), toWorld(2, 4.2, 1.6), toWorld(-6.5, 3.2, 1.4), toWorld(-6.5, -3.2, 1.4), toWorld(2, -4.2, 1.6)];
  const bodyBot = [toWorld(6.5, 0, -0.8), toWorld(2, 4.2, -0.8), toWorld(-6.5, 3.2, -0.8), toWorld(-6.5, -3.2, -0.8), toWorld(2, -4.2, -0.8)];
  drawPoly3D(bodyBot, target, '#1e293b', '#475569', 1.0);
  drawPoly3D(bodyTop, target, f.safe ? activeScenario.color : '#dc2626', '#f8fafc', 1.3);

  // Front Heading Arrow & Camera Gimbal Pod
  const nose = toWorld(14.5, 0, 0.8);
  const front = toWorld(6.5, 0, 0.8);
  drawLine3D(front, nose, target, '#38bdf8', 2.2);
  const camPod = project(...toWorld(5.8, 0, -1.3), target);
  ctx.save();
  ctx.beginPath();
  ctx.arc(camPod[0], camPod[1], 3.2, 0, Math.PI * 2);
  ctx.fillStyle = '#0f172a';
  ctx.fill();
  ctx.strokeStyle = '#38bdf8';
  ctx.lineWidth = 1.2;
  ctx.stroke();

  // Live Altitude tag next to UAV
  const tagP = project(x, y, z + 5.5, target);
  ctx.fillStyle = '#e2e8f0';
  ctx.font = '700 10px Segoe UI';
  ctx.textAlign = 'left';
  ctx.fillText(`Alt: ${{z.toFixed(1)}}m`, tagP[0] + 12, tagP[1]);
  ctx.restore();
}}

// Animated 3D Flapping Bird Flock for Biological Target Filtering Scenario
function drawAnimatedBirdFlock3D(f, target) {{
  const x = f.tx, y = f.ty, z = f.tz;
  const yaw = (f.yaw || 0) * Math.PI / 180;
  const offsets = [[0, 0, 0, 0], [-9, -8, -1.5, 0.9], [-10, 9, 1.2, 1.8]];

  drawLine3D([x, y, 0.2], [x, y, z], target, 'rgba(234, 179, 8, 0.25)', 1.0, [3, 3]);

  offsets.forEach(([ox, oy, oz, phaseShift]) => {{
    const bx = x + ox * Math.cos(yaw) - oy * Math.sin(yaw);
    const by = y + ox * Math.sin(yaw) + oy * Math.cos(yaw);
    const bz = z + oz;
    const flapZ = 4.2 * Math.sin(animPhase * 3.6 + phaseShift);

    const head = [bx + 4.5 * Math.cos(yaw), by + 4.5 * Math.sin(yaw), bz];
    const tail = [bx - 4.5 * Math.cos(yaw), by - 4.5 * Math.sin(yaw), bz];
    const wingL = [bx - 1.2 * Math.cos(yaw) - 7.5 * Math.sin(yaw), by - 1.2 * Math.sin(yaw) + 7.5 * Math.cos(yaw), bz + flapZ];
    const wingR = [bx - 1.2 * Math.cos(yaw) + 7.5 * Math.sin(yaw), by - 1.2 * Math.sin(yaw) - 7.5 * Math.cos(yaw), bz + flapZ];

    drawPoly3D([head, wingL, tail], target, '#facc15', '#fef08a', 1.1);
    drawPoly3D([head, wingR, tail], target, '#eab308', '#fef08a', 1.1);
  }});

  const lbl = project(x, y, z + 9, target);
  ctx.save();
  ctx.fillStyle = '#fde047';
  ctx.font = '700 10.5px Segoe UI';
  ctx.textAlign = 'center';
  ctx.fillText(`BIO TARGET (BIRD FLOCK) — Alt: ${{z.toFixed(1)}}m | 0 RF`, lbl[0], lbl[1]);
  ctx.restore();
}}

function render() {{
  // Rich tactical sky-to-ground gradient
  const grad = ctx.createLinearGradient(0, 0, 0, box.clientHeight);
  grad.addColorStop(0, '#050a15');
  grad.addColorStop(1, '#0f1b31');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, box.clientWidth, box.clientHeight);

  const frames = activeScenario.frames;
  const f = frames[frameIdx] || frames[0];
  const target = chaseMode ? [f.tx, f.ty, f.tz] : [295, 310, 34];

  // 1. Ground Terrain, Roads, Helipad, Radar Sweep & Altitude Pole
  drawGroundAndPads(target);

  // 2. Cylindrical 3D Airspace Zones
  DATA.zones.forEach(z => drawCylinderZone(z, target));

  // 3. Globally Depth-Sorted 3D Industrial & Civilian Buildings
  collectBuildingPolys(target);

  // 4. Baseline Reference 3D Trajectory
  if (DATA.baseline.length > 1 && f.etype === 'uav' && activeKey !== 'benign_authorized_uav') {{
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash([5, 5]);
    DATA.baseline.forEach((pt, i) => {{
      const sp = project(pt[0], pt[1], pt[2], target);
      i === 0 ? ctx.moveTo(sp[0], sp[1]) : ctx.lineTo(sp[0], sp[1]);
    }});
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.68)';
    ctx.lineWidth = 2.0;
    ctx.stroke();
    ctx.restore();
  }}

  // 5. Reported Telemetry Trajectory (dotted yellow)
  if (frameIdx > 1 && f.etype === 'uav') {{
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

  // 6. True 3D Trajectory Ribbon + Ground Shadow
  if (frameIdx > 0) {{
    ctx.save();
    ctx.beginPath();
    for (let i = 0; i <= frameIdx; i++) {{
      const fr = frames[i];
      const sp = project(fr.tx, fr.ty, 0.25, target);
      i === 0 ? ctx.moveTo(sp[0], sp[1]) : ctx.lineTo(sp[0], sp[1]);
    }}
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.28)';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    ctx.beginPath();
    for (let i = 0; i <= frameIdx; i++) {{
      const fr = frames[i];
      const sp = project(fr.tx, fr.ty, fr.tz, target);
      i === 0 ? ctx.moveTo(sp[0], sp[1]) : ctx.lineTo(sp[0], sp[1]);
    }}
    ctx.strokeStyle = activeScenario.color;
    ctx.lineWidth = 3.2;
    ctx.stroke();
    ctx.restore();
  }}

  // 7. Waypoint Gates & Active 3D Mission Scanning Laser Cone
  drawWaypointsAndMissionCone(f, target);

  // 8. Realistic 3D Quadcopter OR Animated 3D Bird Flock
  if (f.etype === 'bird') {{
    drawAnimatedBirdFlock3D(f, target);
  }} else {{
    drawRealisticQuadcopter3D(f, target);
  }}

  // 9. Update HUD Overlay
  let statusBadge = '<span class="badge badge-idle">RADAR MONITORING</span>';
  if (f.etype === 'bird') {{
    statusBadge = '<span class="badge badge-bio">BIO TARGET IGNORED (0 FP)</span>';
  }} else if (f.atk) {{
    statusBadge = '<span class="badge badge-atk">CYBER EFFECT ACTIVE</span>';
  }} else if (activeKey === 'benign_authorized_uav') {{
    statusBadge = '<span class="badge badge-safe">AUTHORIZED CORRIDOR</span>';
  }}

  const safeBadge = f.safe
    ? '<span class="badge badge-safe">3D SAFE</span>'
    : '<span class="badge badge-warn">SAFETY BREACH</span>';

  let authLine = '';
  if (f.auth && f.auth !== 'NONE') {{
    authLine = `<div><b>Command Auth:</b> <span style="color:#38bdf8">${{f.auth}}</span></div>`;
  }}

  const barColor = f.done ? '#ef4444' : (f.etype === 'bird' ? '#eab308' : '#38bdf8');
  hud.innerHTML = `
    <div class="hud-title">${{activeScenario.label}}</div>
    <div style="margin-bottom:5px;">${{statusBadge}} ${{safeBadge}}</div>
    <div><b>Radar Class:</b> <span style="color:#38bdf8">${{f.tclass}}</span></div>
    <div><b>Micro-Doppler:</b> ${{f.mdop}}</div>
    <div><b>Time:</b> ${{f.t.toFixed(1)}} s &nbsp;|&nbsp; <b>Speed:</b> ${{f.spd.toFixed(1)}} m/s</div>
    <div><b>3D Pos:</b> (${{f.tx.toFixed(1)}}, ${{f.ty.toFixed(1)}}, <span style="color:#38bdf8;font-weight:700">${{f.tz.toFixed(1)}}m</span>)</div>
    <div><b>Disagreement e(k):</b> <span style="color:${{f.ek > 8 ? '#facc15' : '#cbd5e1'}}">${{f.ek.toFixed(2)}} m</span></div>
    <div><b>Mode:</b> ${{f.mode}} &nbsp;|&nbsp; <b>Comm:</b> ${{f.comm}}</div>
    ${{authLine}}
    <div style="margin-top:3px;"><b>Intruder Mission:</b> ${{f.prog.toFixed(1)}}% (Hover: ${{f.loiter.toFixed(1)}}s / ${{DATA.loiterReq.toFixed(1)}}s)</div>
    <div class="prog-wrap"><div class="prog-bar" style="width:${{f.prog}}%;background:${{barColor}};"></div></div>
  `;

  scrubber.value = frameIdx;
  timeLabel.textContent = f.t.toFixed(1) + 's / ' + frames[frames.length - 1].t.toFixed(1) + 's';
}}

let tickAccum = 0;
function loop() {{
  animPhase += 0.08;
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
