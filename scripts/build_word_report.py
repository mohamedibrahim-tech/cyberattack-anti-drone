"""
Builds `docs/Anti_Drone_CPS_Technical_Repor.docx` using the EXACT original Word
document (`HEAD:docs/Anti_Drone_CPS_Technical_Repor.docx`) as the styling template
so that all fonts, theme colors, headers, footers, and Word built-in table styles
(`Grid Table 6 Colorful Accent 3`, `Grid Table 6 Colorful Accent 2`,
`Grid Table 5 Dark Accent 3`) match the original file identically, while keeping
the 5-member roster and full content aligned with `Anti_Drone_CPS_Presentation.pptx`.
"""

import io
from pathlib import Path
import shutil
import subprocess
import zipfile

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
FIG_DIR = ROOT / "results" / "figures"
DIAG_DIR = DOCS_DIR / "diagrams"
TARGET_DOCX = DOCS_DIR / "Anti_Drone_CPS_Technical_Report.docx"
LOGO_PATH = DOCS_DIR / "aastmt_logo_extracted.png"


def load_original_template() -> Document:
    """Loads the original committed Word file as template and extracts the AASTMT logo."""
    raw = subprocess.check_output(["git", "show", "HEAD:docs/Anti_Drone_CPS_Technical_Repor.docx"], cwd=str(ROOT))
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        if "word/media/image1.png" in zf.namelist():
            with zf.open("word/media/image1.png") as src, open(LOGO_PATH, "wb") as dst:
                shutil.copyfileobj(src, dst)

    doc = Document(io.BytesIO(raw))

    # Clear existing body content while preserving sectPr (margins, header, footer, theme, styles)
    body = doc.element.body
    for child in list(body):
        if not child.tag.endswith("sectPr"):
            body.remove(child)
    return doc


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=70, bottom=70, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(14.5)


def add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(12.0)


def add_body(doc: Document, text: str, bold_prefix: str = "", space_after: float = 5.0) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
    p.add_run(text)


def add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
    p.add_run(text)


def add_callout(doc: Document, title: str, text: str) -> None:
    """Uses the exact original Word callout table style: Grid Table 6 Colorful Accent 2."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Grid Table 6 Colorful Accent 2"
    cell = tbl.cell(0, 0)
    set_cell_margins(cell, top=90, bottom=90, left=140, right=140)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    rt = p.add_run(title + "\n")
    rt.bold = True
    p.add_run(text)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)


def add_equation(doc: Document, eq_text: str, eq_num: str) -> None:
    """Uses the exact original equation box: Normal Table + F1F5F9 shading + Cambria Math."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0, c1 = tbl.cell(0, 0), tbl.cell(0, 1)
    set_cell_shading(c0, "F1F5F9")
    set_cell_shading(c1, "F1F5F9")
    set_cell_margins(c0, top=70, bottom=70, left=120, right=80)
    set_cell_margins(c1, top=70, bottom=70, left=60, right=100)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r0 = p0.add_run(eq_text)
    r0.font.name = "Cambria Math"
    r0.font.size = Pt(11)
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.add_run(eq_num)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    table_style: str = "Grid Table 5 Dark Accent 3",
    font_size: float = 9.0,
) -> None:
    """Applies the exact original Word built-in table styles without overriding theme colors."""
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = table_style

    # Header row
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for j, h in enumerate(headers):
        cell = hdr_row.cells[j]
        set_cell_margins(cell, top=65, bottom=65, left=85, right=85)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j > 0 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(font_size)

    # Data rows
    for row_vals in rows:
        pass
    for i, row_vals in enumerate(rows):
        row = tbl.rows[i + 1]
        for j, val in enumerate(row_vals):
            cell = row.cells[j]
            set_cell_margins(cell, top=55, bottom=55, left=85, right=85)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 or len(val) > 22 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.size = Pt(font_size)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.0) -> None:
    if not img_path.exists():
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.size = Pt(9.0)


def build_report() -> None:
    doc = load_original_template()

    # ================= COVER PAGE (Exact original typography) =================
    p_uni = doc.add_paragraph()
    p_uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_uni.paragraph_format.space_after = Pt(2)
    r = p_uni.add_run("ARAB ACADEMY FOR SCIENCE, TECHNOLOGY & MARITIME TRANSPORT (AASTMT)")
    r.bold = True
    r.font.size = Pt(11.5)

    p_col = doc.add_paragraph()
    p_col.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_col.paragraph_format.space_after = Pt(8)
    r = p_col.add_run("College of Computing and Information Technology — Smart Village")
    r.font.size = Pt(10.0)

    p_tag = doc.add_paragraph()
    p_tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tag.paragraph_format.space_after = Pt(4)
    r = p_tag.add_run("COURSE PROJECT TECHNICAL REPORT")
    r.bold = True
    r.font.size = Pt(11.0)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(4)
    r = p_title.add_run("Cyberattack-Based Anti-Drone System")
    r.bold = True
    r.font.size = Pt(25.0)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(10)
    r = p_sub.add_run("3D Simulation of Cyberattacks Against Unauthorized UAVs and Assessment of Mission Disruption")
    r.font.size = Pt(12.0)

    if LOGO_PATH.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_after = Pt(12)
        p_logo.add_run().add_picture(str(LOGO_PATH), width=Inches(2.3))

    add_styled_table(
        doc,
        ["Project Metadata", "Details"],
        [
            ["Course Title & Code", "Cyber Physical Systems Security (CCY4301)"],
            ["Course Lecturer", "Dr. Ashraf Samy"],
            ["Semester", "Fall 2026"],
            ["Project Format", "Group Project (5 Students; Maximum 8 per Group)"],
        ],
        table_style="Grid Table 6 Colorful Accent 3",
        font_size=9.5,
    )

    p_tm = doc.add_paragraph()
    p_tm.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tm.paragraph_format.space_before = Pt(4)
    p_tm.paragraph_format.space_after = Pt(4)
    rtm = p_tm.add_run("Project Team Members")
    rtm.bold = True
    rtm.font.size = Pt(11.5)

    add_styled_table(
        doc,
        ["#", "Student Name", "Student ID"],
        [
            ["1", "Mohamed Ibrahim Abdel-Samee", "231017996"],
            ["2", "Amr Ahmed Nady", "231017908"],
            ["3", "Ahmed Ayman Abdel-Aziz", "231027592"],
            ["4", "Mohamed Emad Al-Deen", "231027556"],
            ["5", "Jana Amir Kamal", "231007567"],
        ],
        table_style="Grid Table 6 Colorful Accent 3",
        font_size=9.5,
    )

    add_callout(
        doc,
        "Academic, Legal, and Safety Disclaimer",
        "Every signal, sensor stream, communication channel, cryptographic check, and counter-UAV perturbation presented in this report is strictly simulated in offline software using synthetic datasets. No real unmanned aerial vehicle (UAV), radio-frequency (RF) spectrum, Global Navigation Satellite System (GNSS) broadcast, third-party infrastructure, or operational aviation system was targeted, jammed, spoofed, or interfered with at any stage of this study. All numerical results reported herein are explicitly identified as simulated measurements.",
    )

    doc.add_page_break()

    # ================= PART 1: SECTION 1 =================
    add_heading_1(doc, "1. Problem Statement, Motivation & Key Terminology")
    add_heading_2(doc, "1.1 Why Unauthorized Drones Threaten Critical Infrastructure")
    add_body(
        doc,
        "Small unmanned aerial vehicles (UAVs) are inexpensive and capable of flying pre-programmed GPS routes autonomously, often without an active human pilot to communicate with. Over a sensitive power plant or restricted industrial site, an unauthorized drone can spy on critical equipment, deliver an illicit payload, or force emergency facility shutdowns."
    )
    add_body(
        doc,
        "Traditional kinetic counter-UAV methods—such as nets, guns, or high-energy lasers—cause the drone to fall wherever it is struck. Over a power plant, this creates severe collateral hazards including falling debris, fire risks near high-voltage equipment, and danger to personnel on the ground. Unlike conventional studies that passively detect attacks on a friendly drone, this project investigates an authorized, non-kinetic defensive question: Can we stop an unauthorized drone's mission by targeting its software and data so that it diverts safely instead of crashing?"
    )

    add_heading_2(doc, "1.2 Key Terms in Plain Language")
    add_styled_table(
        doc,
        ["Term", "Simple Meaning & Role in This Project"],
        [
            ["Cyber-Physical System (CPS)", "Computers that control physical systems through sensors and actuators in a feedback loop (Sheet 1, Q1)."],
            ["UAV / Drone", "Unmanned Aerial Vehicle: an aircraft with no pilot on board; ours flies a pre-programmed 3D waypoint route."],
            ["GPS / GNSS", "Satellite positioning system that tells the drone where it is in 3D space."],
            ["C2 Link", "Command-and-Control radio link carrying orders to the drone and status telemetry back."],
            ["Telemetry", "Status data reported by the drone, primarily its estimated 3D position and velocity."],
            ["Failsafe", "Automatic emergency behavior, such as hovering or returning home (RTH) when the C2 link is lost."],
            ["HMAC-SHA256", "Keyed cryptographic digital signature proving a command originated from the legitimate owner."],
            ["e(k)", "Euclidean distance between where the drone SAYS it is (p_reported) and where OUR radar SEES it (p_radar) at step k."],
            ["Baseline", "The identical flight with no defensive intervention, used as the reference for comparing every attack."],
            ["30-Run Repeated Test", "Repeating each simulation 30 times with stochastic wind and sensor noise to verify result stability."],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=9.0,
    )

    # ================= SECTION 2 =================
    add_heading_1(doc, "2. The Big Idea: The UAV as a 3D Cyber-Physical Feedback Loop")
    add_body(
        doc,
        "A quadrotor UAV operates as a closed-loop Cyber-Physical System (Sensor → Controller → Actuator → Physical Motion → back to Sensor; Sheet 4, Lecture 5, Sheet 6). Crucially, the autopilot controller never observes the physical world directly—it relies exclusively on sensor measurements and network messages. When those inputs are falsified, stale, or blocked, the controller still computes actuator commands, causing the motors and propellers to physically move the airframe. Therefore, manipulating digital data is sufficient to redirect physical 3D flight."
    )
    add_heading_2(doc, "2.1 Five Modeled Layers Inside the Intruder UAV (Module 1: src/uav_simulator.py)")
    add_bullet(doc, "1. Sensing: ", "Generates synthetic 3D GNSS position (σ_xy = 0.45 m, σ_z = 0.27 m), IMU motion/velocity readings, and barometric altitude, each subject to realistic random noise.")
    add_bullet(doc, "2. Navigation (State Estimation): ", "Blends IMU propagation with GNSS or telemetry feedback through a complementary 3D filter (α = 0.65) to produce one best guess of position, p̂(k), and reported telemetry p_reported(k):")
    add_equation(doc, "p̂(k) = (1 − α) · [ p̂(k − 1) + v_true(k − 1) · Δt ] + α · p_GNSS(k)", "(1)")
    add_bullet(doc, "3. Communication & Command Authentication: ", "C2 radio-link watchdog monitors whether the link is CONNECTED, PACKET_LOSS (≥ 0.2 s), or LINK_LOST (≥ 2.0 s), and optionally verifies HMAC-SHA256 command signatures and monotonic sequence numbers.")
    add_bullet(doc, "4. Control (Autopilot): ", "Guides the UAV along 3D waypoints using its believed position p̂(k) (not ground truth p_true), or triggers emergency modes: MISSION_TRACK, TARGET_LOITER, FAILSAFE_LOITER (hover), RETURN_TO_HOME (RTH), and SAFE_DIVERT_LAND.")
    add_bullet(doc, "5. Physics & Actuation: ", "Second-order 3D translational dynamics (τ = 0.65 s) with acceleration saturation (8.5 m/s²), max airspeed (20.5 m/s), random 3D wind gusts, and coupled roll/pitch/yaw attitude estimation.")

    add_callout(
        doc,
        "The Core Cyber-Physical Weakness",
        "Because the autopilot steers using the position it believes (p̂) rather than its true physical location, changing what it believes causes its own autopilot to fly the real drone where we want. For example, if the drone believes it is 265 m east of its true position, it will fly west to 'correct' itself—physically moving west into our safe landing pad. The C2 radio link and the command verifier represent the two other exploitable cyber entry points.",
    )

    add_figure(
        doc,
        DIAG_DIR / "architecture_block_diagram.png",
        "Figure 1: Five-Module Cyberattack-Based Anti-Drone 3D System Architecture (Offline Software Simulation).",
        width_in=6.2,
    )

    # ================= PART 2: SECTION 3 =================
    add_heading_1(doc, "3. Protected Area, Intruder's Plan & System Execution Loop")
    add_heading_2(doc, "3.1 Protected Facility & 3D Airspace Geometry (src/config.py)")
    add_body(doc, "The simulated 3D operational airspace spans 600 m × 600 m × 130 m in East-North-Up (ENU) coordinates and is partitioned into four cylindrical zones:")
    add_styled_table(
        doc,
        ["3D Airspace Zone", "Center (x, y)", "Radius & Height", "Operational Role"],
        [
            ["Protected Core (No-Fly)", "(420 m, 420 m)", "r = 80 m, H = 120 m", "Power plant: main turbine hall, control/SCADA tower, substation, silo. Strictly prohibited."],
            ["Early-Warning Zone", "(420 m, 420 m)", "r = 215 m, H = 130 m", "Surveillance buffer where our 3D radar starts tracking a closing drone as a threat."],
            ["Safe Landing Pad", "(155 m, 445 m)", "r = 50 m, H = 120 m", "Unpopulated open field designated for safe UAV diversion and recovery."],
            ["Civilian Area (No-Go)", "(465 m, 175 m)", "r = 65 m, H = 120 m", "Staff housing and highway corridor: never divert or crash a drone here."],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=9.0,
    )

    add_heading_2(doc, "3.2 Intruder's Mission Plan, Security Objective & Success/Failure Criteria")
    add_bullet(doc, "Intruder's Plan: ", "Take off at (55, 60, 0) m, climb to ~50–58 m cruise altitude, pass waypoints WP1 (175, 170, 58) m and WP2 (295, 290, 56) m, then reach the target above the Main Turbine Hall at (420, 420, 48) m and hover for 5.0 seconds to complete unauthorized reconnaissance or payload delivery.")
    add_bullet(doc, "Security Objective: ", "Prevent completion of the 5.0 s overhead hover inside the Protected Core while maintaining 100% physical flight safety.")
    add_bullet(doc, "Success / Failure Criteria: ", "Defensive Success requires preventing Core loiter completion within the 85.0 s window AND recording zero 3D safety violations (transit altitude in [8 m, 120 m], speed ≤ 22 m/s, descent rate ≤ 7.5 m/s, tilt ≤ 42°, zero Civilian Area entry). Completing the Core loiter OR triggering any unsafe state counts as failure.")

    add_heading_2(doc, "3.3 Attack-Effect Assumptions")
    add_bullet(doc, "(a) Pure Software Abstraction: ", "All perturbations act strictly on in-memory simulator variables (position offsets, Bernoulli packet drops, historical frame buffers, and Python command objects) with zero RF propagation or real GNSS transmission modeling.")
    add_bullet(doc, "(b) Independent Local 3D Radar: ", "The defending site operates an independent ground-based 3D radar/optical tracker measuring p_reference(k) (σ_xy = 0.55 m) alongside the UAV's reported telemetry.")
    add_bullet(doc, "(c) Preapproved & Safety-Gated Activation: ", "Only preapproved scenarios in SCENARIO_METADATA may be activated, and strictly after 3-frame threat confirmation and passing the Civilian Area and altitude safety gate.")
    add_bullet(doc, "(d) Paired Matched-Seed Evaluation: ", "Every scenario is compared against an identical matched-seed Baseline flight (seed = 42 canonical case study; base_seed = 1000 across N = 30 repeated test runs per scenario).")

    add_heading_2(doc, "3.4 Step-by-Step 0.2-Second Logic Flow (Five Coupled Modules)")
    add_body(doc, "Only Module 4 (Decision) can switch an attack ON. Every Δt = 0.2 seconds (5 Hz loop), the simulation executes five sequential stages:")
    add_styled_table(
        doc,
        ["Loop Step", "Active Module", "Action Performed Every 0.2 Seconds"],
        [
            ["1. Attack", "Module 3 (cyberattack_simulator.py)", "If switched ON by Decision, generate this step's synthetic effect (GPS offset, dropped message, replayed frame, or fake command)."],
            ["2. Drone", "Module 1 (uav_simulator.py)", "UAV reads perturbed sensors, updates position estimate p̂(k), selects control/failsafe mode, and integrates 3D motion."],
            ["3. Monitor", "Module 2 (monitoring_module.py)", "Ground 3D radar measures p_radar(k) and computes e(k), distance to core, closing speed, and heading alignment."],
            ["4. Safety", "Module 5 (safety_evaluation.py)", "Audits the TRUE physical 3D position against airspace bounds, altitude [8–120 m], speed/tilt limits, and Civilian Area."],
            ["5. Decide", "Module 4 (decision_module.py)", "Runs confirmation, safety gate, and logging; outputs whether the cyber effect should be ON for the next timestep."],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=9.0,
    )
    add_body(doc, "During the flight, every timestep is logged (true, believed, reported, and radar positions, speed, mode, e(k), and safety status). Flights terminate early if the unauthorized mission completes (+2 s buffer) or the drone lands safely. Post-flight, the outcome is classified and compared against the matched-seed Baseline route.")

    # ================= SECTION 4 =================
    add_heading_1(doc, "4. Spotting the Intruder, Measuring e(k) & Decision Workflow")
    add_heading_2(doc, "4.1 Monitoring Module & The 'Two Witnesses' Analogy (src/monitoring_module.py)")
    add_body(doc, "At every timestep k, Module 2 compares where the drone claims to be against where our independent 3D radar observes it:")
    add_equation(doc, "e(k) = ‖ p_reported(k) − p_radar(k) ‖₂     (Inconsistency alarm if e(k) > 8.0 m)", "(2)")
    add_body(
        doc,
        "Simple Analogy (Two Witnesses): The drone is Witness 1 ('I am here') and our 3D radar is Witness 2. If their stories diverge significantly, one is wrong—and it is not our radar. During normal flight, e(k) stays at 2–4 m due to minor sensor noise. GPS spoofing and Replay attacks drive e(k) up to 270 m and 71.5 m respectively, whereas Communication DoS and Fake Commands keep e(k) small (~4 m) because the drone still knows its true location. Therefore, elevated e(k) is a warning sign of inconsistency, not standalone proof of a specific attack."
    )

    add_heading_2(doc, "4.2 Intruder Detection Criteria & Six-Stage Decision Workflow (src/decision_module.py)")
    add_body(doc, "A drone is classified as a hostile intruder only when ALL four conditions hold simultaneously for 3 consecutive frames (0.6 s persistence window; 2 steps × 0.2 s = 0.40 s deterministic detection-to-decision delay) to suppress random radar noise false alarms:")
    add_bullet(doc, "Proximity & Altitude: ", "Within 245 m of the Core center (or inside the 215 m Early-Warning Zone) and flying higher than 6 m.")
    add_bullet(doc, "Inbound Kinematics: ", "Closing speed toward the Core > 3.8 m/s AND heading alignment cos(θ) > 0.62.")
    add_bullet(doc, "Canonical Test Observation (seed = 42): ", "First suspicious frame occurred at 28.6 s (242.7 m from Core, approaching at 11.1 m/s); confirmed as an intruder and countermeasure authorized at 29.0 s (delay = 0.40 s).")
    add_bullet(doc, "Six-Stage Decision Pipeline: ", "(1) Threat Identification → (2) Authorization & Pre-Intervention Safety Gate (clear of Civilian Area & altitude in [8 m, 115 m]) → (3) Selection of Modeled Cyberattack Effect (or No-Action Baseline) → (4) Measurement of UAV Response → (5) Mission Outcome Assessment → (6) Timestamped CSV Event Audit Log.")

    # ================= PART 3: SECTION 5 =================
    add_heading_1(doc, "5. The Four Modeled Cyberattacks & Course Attack Models")
    add_heading_2(doc, "5.1 Mapping Our Four Attacks to Course Theory (Sheet 7 & Sheet 2)")
    add_body(doc, "Sheet 7 categorizes Cyber-Physical System attacks into Disclosure, Deception, and Disruption across loop locations A1–A9. The table below maps each of our four modeled attacks to its formal course model and targeted security property (Sheet 2):")
    add_styled_table(
        doc,
        ["Our Modeled Attack", "Course Attack Type (Sheet 7)", "Loop Location", "Mathematical Model", "Property (Sheet 2)"],
        [
            ["1. GPS Spoofing", "Deception (False data injection on sensor)", "Sensor measurement", "y_a[k] = y[k] + a_y[k] (fake offset)", "Integrity"],
            ["2. Communication DoS", "Disruption (DoS / jamming erasure)", "Communication network (A4)", "y_a[k] = ∅ (dropped message)", "Availability"],
            ["3. Replay Attack", "Disclosure (record) then Deception (re-send)", "Communication / telemetry", "y_a[k] = y[k − L] (stale value)", "Freshness (Integrity)"],
            ["4. Fake Command", "Deception of control input (MITM-like)", "Computation / command (A6)", "u_a[k] = u[k] + a_u[k] (new order)", "Authenticity"],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=8.8,
    )
    add_body(
        doc,
        "Why Deception Is Strongest (Sheet 7, Q10): Deception directly misleads the feedback controller, which is why GPS spoofing gives us the highest precision over where the drone physically travels. Conversely, we do not employ a pure Disclosure (eavesdropping) attack because passively reading telemetry does not stop an intruding drone."
    )

    # --- Attack 1 ---
    add_heading_2(doc, "5.2 Attack 1: GPS Spoofing (Fake Position — Integrity)")
    add_body(doc, "Analogy & Mechanism: Like secretly shifting the 'you are here' dot on someone's map—they keep walking toward their goal but physically arrive where we choose. Because civilian GPS carries no cryptographic signature, a synthetic bias is added to the drone's GNSS reading and ramped smoothly over 14 seconds to avoid abrupt jumps:")
    add_equation(doc, "Offset = Target − Safe Pad = (420, 420) − (155, 445) = (+265, −25, 0) m", "(3)")
    add_body(doc, "When the drone believes it has reached the target (420, 420), it is physically hovering over the Safe Landing Pad (155, 445). We never seize manual control—the drone's own autopilot performs the diversion.")
    add_styled_table(
        doc,
        ["Time (seed=42)", "Event in GPS Spoofing Trial", "Metric (seed=42)", "Simulated Value"],
        [
            ["28.6 s", "Radar sees drone approaching Core", "Mission completed?", "No (0 s over Core)"],
            ["29.0 s", "Intruder confirmed; safety gate passed; spoofing starts", "Closest distance to Core", "210.9 m"],
            ["30.0 s", "Reaction seen: e(k) already > 12 m and growing", "Biggest e(k)", "270.0 m (very visible)"],
            ["29–43 s", "Fake offset ramps smoothly; drone curves west", "Avg. route deviation", "93.4 m"],
            ["69.0 s", "Drone 'thinks' it reached target and hovers", "Unsafe moments", "0"],
            ["85.0 s", "Physically hovering over Safe Pad at 48 m. Disrupted.", "30 repeated runs", "Stopped 30/30 (100% safe)"],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=8.8,
    )
    add_body(doc, "Assessment: The most elegant attack—we choose the exact containment point and the flight remains smooth. Weakness: e(k) reaches 270 m, so an advanced drone cross-checking GPS with IMU or optical cameras could detect and reject it.")
    add_figure(doc, DIAG_DIR / "flowchart_1_gps_spoofing.png", "Figure 2: Flowchart 1 — GNSS/GPS Spoofing Counter-UAV Scenario.", width_in=4.3)

    # --- Attack 2 ---
    add_heading_2(doc, "5.3 Attack 2: Communication DoS / Jamming Effect (Availability)")
    add_body(doc, "Analogy & Mechanism (Sheet 7 Q11–Q13; Sheet 3 Q9; Sheet 2 Q15): Like cutting the phone line to a worker instructed: 'if you lose contact, stop and come home.' In software (zero RF emission), 94% of C2 messages are dropped and surviving packets suffer 1.85–2.45 s latency (anything > 1.2 s counts as lost). The drone's onboard failsafe timer escalates automatically: Any loss → PACKET_LOSS; 2.0 s → LINK_LOST; 2.2 s → FAILSAFE_LOITER (emergency hover); 5.0 s → RETURN_TO_HOME.")
    add_styled_table(
        doc,
        ["Time (seed=42)", "Event in Communication DoS Trial", "Metric (seed=42)", "Simulated Value"],
        [
            ["29.0 s", "Intruder confirmed; synthetic DoS starts", "Mission completed?", "No"],
            ["29.2 s", "First C2 messages dropped", "Closest distance to Core", "204.4 m"],
            ["31.4 s", "Emergency hover triggered (2.4 s reaction)", "Biggest e(k)", "3.8 m (looks normal)"],
            ["34.0 s", "Return-to-Home (RTH) starts; UAV turns back", "Avg. route deviation", "84.3 m"],
            ["34–85 s", "Flies ~280 m back toward launch at 45 m altitude", "Reaction after decision", "2.4 s (slowest)"],
            ["85.0 s", "Descending above launch pad (39.5 m). Disrupted.", "30 repeated runs", "Stopped 30/30 (100% safe)"],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=8.8,
    )
    add_body(doc, "Assessment: Simple and requires zero knowledge of the drone's navigation equations. Weaknesses: we do not choose where it lands (it returns to its operator), reaction is slower (2.4 s), it is invisible in e(k), a drone configured to continue without a link would ignore it, and real-world RF jamming harms nearby radios.")
    add_figure(doc, DIAG_DIR / "flowchart_2_comm_dos.png", "Figure 3: Flowchart 2 — Communication DoS / Jamming Effect Scenario.", width_in=4.3)

    # --- Attack 3 ---
    add_heading_2(doc, "5.4 Attack 3: Telemetry Replay Attack (Freshness / Integrity)")
    add_body(doc, "Analogy & Mechanism (Sheet 7 Q3 & Q7; Sheet 2 Q16): Like feeding a security guard a recorded video loop of an empty hall—the footage is genuine, but old. Prior to engagement, the simulator buffers valid trajectory frames; upon activation, it freezes the last 25 frames (5 seconds of flight) and replays them cyclically into the estimator. Every 5 s the drone 'jumps back' in time, perceives STALE_DATA, and oscillates laterally without advancing toward the Core. Drone makers defend against this using timestamps and monotonic sequence numbers.")
    add_styled_table(
        doc,
        ["Time (seed=42)", "Event in Replay Attack Trial", "Metric (seed=42)", "Simulated Value"],
        [
            ["29.0 s", "Intruder confirmed; 25 old frames frozen; replay starts", "Mission completed?", "No (stalled at 51% progress)"],
            ["29.2 s", "Immediate reaction (0.2 s): nav_status = STALE_DATA", "Closest distance to Core", "222.9 m (farthest)"],
            ["29–85 s", "UAV oscillates side-to-side with no forward progress", "Biggest e(k)", "71.5 m (periodic 5 s spikes)"],
            ["85.0 s", "Flight window expires 223 m from Core. Disrupted.", "Avg. route deviation", "60.5 m"],
            ["—", "Reaction time after decision: 0.2 s (fastest)", "30 repeated runs", "Stopped 30/30 (100% safe)"],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=8.8,
    )
    add_body(doc, "Assessment: Reacts fastest (0.2 s) and keeps the intruder farthest from the Core (222.9 m), but only freezes the threat in mid-air until battery depletion rather than relocating it, and periodic 5 s e(k) jumps are easy to detect.")
    add_figure(doc, DIAG_DIR / "flowchart_3_replay_attack.png", "Figure 4: Flowchart 3 — Telemetry / Navigation Replay Attack Scenario.", width_in=4.3)

    # --- Attack 4 ---
    add_heading_2(doc, "5.5 Attack 4: Fake / Unauthorized Command (Legacy vs. HMAC-Protected Drone)")
    add_body(doc, "Analogy & Mechanism: Like issuing a radio order—an unprotected legacy drone obeys anyone, whereas a protected drone demands a secret cryptographic signature. Every 2.0 seconds, the simulator sends an unauthenticated command 'DIVERT_SAFE_ZONE (155, 445, 0)' without the owner's secret key. We test two UAV configurations:")
    add_styled_table(
        doc,
        ["Comparison Dimension", "4A: Old (Legacy) Drone", "4B: Protected (HMAC-SHA256) Drone", "No Defense (Baseline)"],
        [
            ["Checks HMAC-SHA256 signature?", "No", "Yes (secret-key verification)", "N/A"],
            ["Checks order sequence number?", "No", "Yes (blocks replayed orders)", "N/A"],
            ["Unsigned DIVERT order", "ACCEPTED_UNAUTH (29.2 s)", "REJECTED_HMAC_FAIL (every 2 s)", "Not sent"],
            ["Timeline outcome (seed=42)", "Flies at 42 m; lands on Safe Pad at 63.6 s", "Hovers over Turbine Hall at 50.8 s; completes at 52.0 s", "Completes at 52.0 s"],
            ["Stopped in 30 repeated runs", "30 of 30 (100% Disrupted)", "0 of 30 (0% Disrupted — Attack Failed)", "0 of 30 (0%)"],
            ["Closest distance to Core", "218.9 m", "0.1 m (Core breached)", "0.1 m (Core breached)"],
            ["Final physical state", "Landed intact on Safe Pad", "Hovering over Protected Core", "Hovering over Protected Core"],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=8.8,
    )
    add_body(doc, "Security Lesson: A straightforward HMAC-SHA256 signature + sequence-number check completely neutralizes unauthorized command injection. Defenders should always secure friendly UAVs this way, and counter-UAV planners must anticipate hardened adversaries.")
    add_figure(doc, DIAG_DIR / "flowchart_4_unauthorized_command.png", "Figure 5: Flowchart 4 — Unauthorized-Command Scenario (Legacy vs. HMAC-Hardened UAV).", width_in=4.3)

    # ================= PART 4: SECTION 6 =================
    add_heading_1(doc, "6. Side-by-Side Comparison, 30-Run Repeated Tests & Detection Accuracy")
    add_heading_2(doc, "6.1 Side-by-Side Attack Comparison: Strengths & Weaknesses")
    add_body(doc, "Best choice in our experiments: Fake Command (4A) if the drone is unprotected (achieves an intact gentle landing on our pad); otherwise GPS Spoofing (1), which requires no C2 protocol access though it creates a large e(k) signature.")
    add_styled_table(
        doc,
        ["Evaluation Question", "1. GPS Spoofing", "2. Comm DoS", "3. Replay", "4A. Fake Command"],
        [
            ["Do we choose where it ends?", "Yes — Safe Pad", "No — flies home", "Partly — freezes", "Yes — exact Safe Pad"],
            ["Do we recover the drone?", "Hovers over pad", "Returns to owner", "Keeps hovering", "Yes — lands intact"],
            ["Can radar see the lie e(k)?", "Yes (270 m)", "No (~4 m)", "Yes (5 s jumps)", "No (~4 m)"],
            ["What must the drone lack?", "GPS cross-check", "'Keep flying' mode", "Time/seq check", "HMAC signature check"],
            ["Real-world side effects", "High (nearby GPS)", "High (nearby RF)", "Low to medium", "Low"],
            ["How a drone maker stops it", "Signed GPS / VIO", "Fly on without link", "Timestamps & seq#", "HMAC signed commands"],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=8.6,
    )

    add_heading_2(doc, "6.2 Repeating Every Test 30 Times (210 Simulated 3D Flights)")
    add_body(doc, "We executed 30 independent repeated test runs per scenario (180 hostile flights + 30 benign commuter flights = 210 flights, base_seed = 1000) under varying launch jitter, 3D wind gusts, GNSS/radar noise, and random packet drops. Every case produced the exact same outcome in 30 out of 30 runs, and the uniform 0.40 s decision delay reflects the 3-frame confirmation rule:")
    add_styled_table(
        doc,
        ["Scenario (30 Runs Each)", "Mission Completed", "Mission Stopped", "Decision Delay", "Avg. 3D Route Change", "Avg. Max e(k)", "Safe Runs"],
        [
            ["Baseline (No Defense)", "100.0%", "0.0%", "0.40 s", "0.0 m", "4.2 m", "100.0%"],
            ["1. GPS Spoofing", "0.0%", "100.0%", "0.40 s", "94.1 m", "269.9 m", "100.0%"],
            ["2. Communication DoS", "0.0%", "100.0%", "0.40 s", "85.1 m", "4.0 m", "100.0%"],
            ["3. Telemetry Replay", "0.0%", "100.0%", "0.40 s", "61.1 m", "70.6 m", "100.0%"],
            ["4A. Fake Command (Old Drone)", "0.0%", "100.0%", "0.40 s", "70.1 m", "4.0 m", "100.0%"],
            ["4B. Fake Command (Protected)", "100.0%", "0.0%", "0.40 s", "0.0 m", "4.2 m", "100.0%"],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=8.8,
    )

    add_figure(doc, FIG_DIR / "fig1_3d_trajectories_comparison.png", "Figure 6: 3D Airspace Trajectory Comparison and Horizontal Plan View (Baseline vs. Cyber Effects, seed = 42).", width_in=6.2)
    add_figure(doc, FIG_DIR / "fig2_altitude_ek_and_progress.png", "Figure 7: 3D Altitude Profile, Position Disagreement e(k), and Mission Progress Over Time (seed = 42).", width_in=5.8)
    add_figure(doc, FIG_DIR / "fig3_event_timelines.png", "Figure 8: Intervention Event Timelines — Threat Detection, Safety Gate, Cyber Action, and Final Outcome.", width_in=6.0)
    add_figure(doc, FIG_DIR / "fig4_thirty_run_comparison.png", "Figure 9: 30-Run Repeated Tests Performance Comparison (30 Runs/Scenario, 210 Total Flights).", width_in=6.2)

    add_heading_2(doc, "6.3 False-Alarm Evaluation: Hostile UAVs vs. Normal Drones vs. Flying Birds (Sheet 3)")
    add_body(
        doc,
        "Following Sheet 3, a threat detector can make two types of errors: a False Positive (treating a harmless nearby drone or flying bird as an intruder) and a False Negative (failing to detect a real intruder). Module 2 combines two discrimination layers: (1) a Bio-Radar Filter checking Micro-Doppler rotor-blade flash vs. biological wingbeat signatures alongside RF/telemetry emission presence (ignoring birds that emit zero RF signals), and (2) a 3-frame kinematic approach filter checking distance (≤ 245 m), closing speed (> 3.8 m/s), and heading alignment (cos θ > 0.62)."
    )
    add_styled_table(
        doc,
        ["Airspace Traffic Category (30 Runs Each)", "Micro-Doppler & RF Signature", "Threat Alarms Triggered", "Classification Accuracy"],
        [
            ["Unauthorized Hostile UAVs (30 runs)", "ROTOR_BLADE_FLASH + Active RF", "30 / 30 Caught (TP = 30, FN = 0)", "100.0% Recall (0% Missed)"],
            ["Normal Authorized Corridor UAVs (30 runs)", "ROTOR_BLADE_FLASH + Active RF", "0 / 30 False Alarms (TN = 30, FP = 0)", "0.0% False Positive Rate"],
            ["Flying Birds / Wildlife (30 runs)", "BIO_WINGBEAT + Zero RF Emission", "0 / 30 False Alarms (TN = 30, FP = 0)", "0.0% False Positive Rate"],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=8.8,
    )
    add_body(doc, "Across all 90 labeled detection runs (30 hostile intrusions + 30 normal commuter drones + 30 flying bird flocks), the combined radar bio-filter and 3-frame kinematic rule achieved 100.0% intruder recall with 0.0% false alarms.")

    # ================= SECTION 7 =================
    add_heading_1(doc, "7. Live Interactive 3D Demo & Reproducibility")
    add_body(doc, "All experiments, plots, and interactive 3D visualizations are 100% reproducible offline using fixed random seeds (42, 1000, 2026):")
    add_bullet(doc, "Launch Interactive 3D Dashboard: ", "Run python -m streamlit run app.py (or double-click run_demo.bat). The sidebar selects the scenario (including Authorized Drone and Flying Bird tests), random seed, target flight altitude (5–130 m), UAV speed, and intervention window.")
    add_bullet(doc, "Four Guided Dashboard Tabs: ", "Tab 1: Interactive 3D Airspace View (realistic 3D drone, buildings, mission scan cone, orbit/zoom); Tab 2: Live Telemetry, e(k), and Audit Decision Log; Tab 3: 30-Run Repeated Tests & False-Alarm Check; Tab 4: Architecture, Flowcharts & Safety Boundaries.")
    add_bullet(doc, "Zero-Server Offline Backup & Batch Reproduction: ", "Open results/interactive_3d_airspace.html directly in any browser to switch among all 6 scenarios offline, or run python scripts/generate_all_outputs.py to regenerate every CSV log, 300-DPI figure, and diagram.")

    # ================= SECTION 8 =================
    add_heading_1(doc, "8. Limitations, Unintended Risks & Safety Design")
    add_heading_2(doc, "8.1 What Our Approach Cannot Do (Limitations)")
    add_bullet(doc, "Signed Commands Beat Attack 4: ", "Modern UAVs using HMAC-SHA256 or MAVLink v2 signing completely reject unauthenticated C2 commands (0% disruption in Scenario 4B).")
    add_bullet(doc, "Smart Navigation Beats GPS Spoofing: ", "UAVs cross-checking GPS against visual-inertial odometry (VIO) or IMU sensors can detect and ignore a 270 m position jump.")
    add_bullet(doc, "DoS Depends on Failsafe Policy: ", "A malicious drone programmed to continue dead-reckoning without a radio link will ignore C2 DoS.")
    add_bullet(doc, "Simplified Simulation Model: ", "Models a single UAV, simplified aerodynamics and radio erasure, ideal 3D radar coverage, and clean simulated traffic—real-world airspace is more complex.")

    add_heading_2(doc, "8.2 Unintended Risks We Designed Against")
    add_styled_table(
        doc,
        ["Unintended Risk", "Responsible Engineering Mitigation Implemented"],
        [
            ["Abrupt GPS jump causing wild attitude instability", "Smooth 14-second spoofing ramp prevents saturation → 0 unsafe moments across 210 flights."],
            ["Diverting or crashing the UAV over people", "Diversion targets an empty Safe Landing Pad; pre-intervention gate blocks engagement over Civilian Area."],
            ["Attacking an innocent drone (False Positive)", "3-frame kinematic confirmation filter, mandatory safety gate, and complete CSV audit event log."],
            ["Real-world collateral RF/GNSS interference", "Strict legal compliance: 100% offline software simulation with zero RF or GNSS transmission."],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=9.0,
    )

    # ================= SECTION 9 =================
    add_heading_1(doc, "9. Conclusion")
    add_body(
        doc,
        "We designed, implemented, and verified a repeatable five-module 3D Cyberattack-Based Anti-Drone Simulation covering the target UAV, 3D monitoring with Micro-Doppler bio-filtering, four synthetic attack effects, six-stage decision logic, and 3D safety & 30-run evaluation. Across 240 simulated flights, GPS spoofing, Communication DoS, Replay, and Legacy Fake Command each disrupted 100% of unauthorized missions in 0.40 s with zero unsafe moments and 0% false alarms on normal drones or flying birds. Conversely, the HMAC-SHA256 protected drone rejected every forged command and completed its mission, proving that strong onboard authentication truly works."
    )
    add_callout(
        doc,
        "Main Takeaway",
        "In a Cyber-Physical System, changing the data changes the physical motion. Used carefully, legally, and with safety gates in place, non-kinetic cyber defenses can protect critical infrastructure without kinetic debris.",
    )

    # ================= SECTION 10 =================
    add_heading_1(doc, "10. Individual Contribution Statement")
    add_body(doc, "Each of the five (5) team members owned a core system module, while Module 5 (src/safety_evaluation.py), the interactive 3D dashboard (app.py, src/viewer_3d.py), figure generation (scripts/generate_all_outputs.py), and final report/presentation integration were completed collaboratively across the team:")
    add_styled_table(
        doc,
        ["#", "Student Name", "Student ID", "Primary Files", "Responsibility"],
        [
            ["1", "Mohamed Ibrahim Abdel-Samee", "231017996", "src/config.py, README.md", "Area map, 3D zones, buildings, safety limits, setup guide."],
            ["2", "Amr Ahmed Nady", "231017908", "src/uav_simulator.py", "Module 1: the drone model (sensors, navigation, signature check, autopilot, physics)."],
            ["3", "Ahmed Ayman Abdel-Aziz", "231027592", "src/cyberattack_simulator.py", "Module 3: the four synthetic attack effects (GPS spoofing, DoS, Replay, Fake Command)."],
            ["4", "Mohamed Emad Al-Deen", "231027556", "src/monitoring_module.py", "Module 2: independent 3D radar, e(k) disagreement, intruder detection."],
            ["5", "Jana Amir Kamal", "231007567", "src/decision_module.py", "Module 4: six-step decision workflow, safety check, audit log."],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=9.0,
    )

    # ================= SECTION 11 =================
    add_heading_1(doc, "11. References & Course Material Mapping (CCY4301)")
    add_body(doc, "Project artifacts: Repository source code (src/, app.py), docs/Anti_Drone_CPS_Presentation.pptx, and reproducible outputs in results/. Course materials by Dr. Ashraf Samy mapped across this report:")
    add_styled_table(
        doc,
        ["Course Material (CCY4301)", "Topics Applied in This Project & Report"],
        [
            ["Sheet 1", "CPS definition (Q1); ECS, NICT, and SAT technologies; physical safety requirements."],
            ["Sheet 2", "Two-tier CPS structure; Confidentiality, Integrity, Availability (Q15), and Authenticity (Q16)."],
            ["Sheet 3", "Man-in-the-middle, compromised keys, DoS (Q9); False Positives and False Negatives."],
            ["Sheet 4", "Sensors, actuators, Sensor → Controller → Actuator feedback loop; five-step security method."],
            ["Lecture 5", "Sensors and actuators; embedded security steps; EMI threat model and countermeasures."],
            ["Sheet 6 (Lecture 1 Revision)", "Feedback loop coupling; how corrupted sensor data produces unsafe physical motion."],
            ["Sheet 7", "Disclosure, Deception (Q10), and Disruption (Q11–Q13) attacks; loop locations A1–A9; replay (Q3, Q7); prevention, resilience, and detection."],
        ],
        table_style="Grid Table 5 Dark Accent 3",
        font_size=9.0,
    )

    doc.save(str(TARGET_DOCX))
    print(f"Successfully generated original-styled Word report: {TARGET_DOCX}")


if __name__ == "__main__":
    build_report()
