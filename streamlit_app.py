"""CensusScope | India, 2011. Run with streamlit run streamlit_app.py."""

from __future__ import annotations

import json
import math
import re
import textwrap
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent
STATE_CSV = "statewiseaggregated.csv"
DISTRICT_CSV = "districtwise_data_percentages11_incsv.csv"
NAV = ["State analysis", "District analysis", "Comparison"]
INK, MUTED, TEAL = "#142e3d", "#56707e", "#00796e"
COLORS = [TEAL, "#d27435", "#4865b5", "#995993", "#629133", "#b94659", "#7698b2"]
SCALE = ["#e0f4e9", "#9adcc6", "#47b8a9", "#138882", "#07596a", "#103b52"]
MISSING = "#d8e0e4"
RENAMES = {"NCT OF DELHI": "Delhi", "ORISSA": "Odisha", "PONDICHERRY": "Puducherry"}
SHORT = {
    "Andaman and Nicobar Islands": "A&N Islands",
    "Dadra and Nagar Haveli": "Dadra & Nagar Haveli",
    "Jammu and Kashmir": "Jammu & Kashmir",
    "Daman and Diu": "Daman & Diu",
}
MERGED = ("Dadra and Nagar Haveli", "Daman and Diu")
MAP_STATES = {
    "INAN": "Andaman and Nicobar Islands",
    "INTG": "Andhra Pradesh",
    "INLA": "Jammu and Kashmir",
    "INOR": "Odisha",
    "INUT": "Uttarakhand",
    "INDH": "Combined UTs",
}
AGES = ["Age_Group_0_29", "Age_Group_30_49", "Age_Group_50", "Age not stated"]

# Each indicator has a count and an explicit denominator. The two original
# percentage exports sometimes use different bases for the same field.
GROUPS = {
    "Education": {
        "Literate": "Literate population",
        "Male_Literate": "Literate males",
        "Female_Literate": "Literate females",
        "Graduate_Education": "Graduate education",
        "Higher_Education": "Higher education",
        "Secondary_Education": "Secondary education",
        "Middle_Education": "Middle school",
        "Primary_Education": "Primary education",
        "Below_Primary_Education": "Below primary",
        "Other_Education": "Other education",
        "Literate_Education": "Literate (education table)",
        "Illiterate_Education": "Illiterate (education table)",
        "Total_Education": "Education records per 100 residents",
    },
    "Demographics": {
        "Female": "Female population",
        "Male": "Male population",
        "Urban_Households": "Urban households",
        "Rural_Households": "Rural households",
    },
    "Age groups": dict(zip(AGES, ["Ages 0–29", "Ages 30–49", "Ages 50+", "Age not stated"])),
    "Employment": {
        "Workers": "Workers",
        "Male_Workers": "Male workers",
        "Female_Workers": "Female workers",
        "Main_Workers": "Main workers",
        "Marginal_Workers": "Marginal workers",
        "Non_Workers": "Non-workers",
        "Cultivator_Workers": "Cultivators",
        "Agricultural_Workers": "Agricultural workers",
        "Household_Workers": "Household industry workers",
        "Other_Workers": "Other workers",
    },
    "Household amenities": {
        "Housholds_with_Electric_Lighting": "Electric lighting",
        "Households_with_Internet": "Internet access",
        "LPG_or_PNG_Households": "LPG or PNG",
        "Households_with_Computer": "Computer",
        "Households_with_Television": "Television",
        "Households_with_Bicycle": "Bicycle",
        "Households_with_Car_Jeep_Van": "Car, jeep or van",
        "Households_with_Scooter_Motorcycle_Moped": "Two-wheeler",
        "Households_with_Telephone_Mobile_Phone": "Mobile or landline",
        "Households_with_Telephone_Mobile_Phone_Landline_only": "Landline only",
        "Households_with_Telephone_Mobile_Phone_Mobile_only": "Mobile only",
        "Households_with_Telephone_Mobile_Phone_Both": "Mobile and landline",
        "Households_with_TV_Computer_Laptop_Telephone_mobile_phone_and_Scooter_Car": "TV, computer, phone and vehicle",
        "Ownership_Owned_Households": "Owned home",
        "Ownership_Rented_Households": "Rented home",
    },
    "Water & sanitation": {
        "Main_source_of_drinking_water_Tapwater_Households": "Tap water",
        "Main_source_of_drinking_water_Handpump_Tubewell_Borewell_Households": "Hand pump, tube well or borewell",
        "Main_source_of_drinking_water_Un_covered_well_Households": "Uncovered well",
        "Main_source_of_drinking_water_Spring_Households": "Spring",
        "Main_source_of_drinking_water_River_Canal_Households": "River or canal",
        "Main_source_of_drinking_water_Tank_Pond_Lake_Households": "Tank, pond or lake",
        "Main_source_of_drinking_water_Tubewell_Borehole_Households": "Tube well or borehole",
        "Main_source_of_drinking_water_Other_sources_Households": "Other water sources",
        "Main_source_of_drinking_water_Other_sources_Spring_River_Canal_Tank_Pond_Lake_Other_sources__Households": "Surface water and other sources",
        "Location_of_drinking_water_source_Within_the_premises_Households": "Water on premises",
        "Location_of_drinking_water_source_Near_the_premises_Households": "Water near premises",
        "Location_of_drinking_water_source_Away_Households": "Water away from home",
        "Having_latrine_facility_within_the_premises_Total_Households": "Toilet on premises",
        "Type_of_latrine_facility_Pit_latrine_Households": "Pit latrine",
        "Type_of_latrine_facility_Other_latrine_Households": "Other latrine",
        "Type_of_latrine_facility_Night_soil_disposed_into_open_drain_Households": "Disposal into open drain",
        "Type_of_latrine_facility_Flush_pour_flush_latrine_connected_to_other_system_Households": "Flush to other system",
        "Not_having_latrine_facility_within_the_premises_Alternative_source_Open_Households": "Open defecation",
    },
    "Social categories": {
        "SC": "Scheduled Castes",
        "ST": "Scheduled Tribes",
        "Male_SC": "SC among males",
        "Female_SC": "SC among females",
        "Male_ST": "ST among males",
        "Female_ST": "ST among females",
    },
    "Religion": {
        "Hindus": "Hindus",
        "Muslims": "Muslims",
        "Christians": "Christians",
        "Sikhs": "Sikhs",
        "Buddhists": "Buddhists",
        "Jains": "Jains",
        "Others_Religions": "Other religions",
        "Religion_Not_Stated": "Religion not stated",
    },
    "Power parity": {
        "Power_Parity_Less_than_Rs_45000": "Below ₹45,000",
        **{
            f"Power_Parity_Rs_{lo}000_{hi}000": f"₹{lo},000–{hi},000"
            for lo, hi in [
                (45, 90),
                (90, 150),
                (45, 150),
                (150, 240),
                (240, 330),
                (150, 330),
                (330, 425),
                (425, 545),
                (330, 545),
            ]
        },
        "Power_Parity_Above_Rs_545000": "Above ₹545,000",
        "Total_Power_Parity": "Power parity records per 100 households",
    },
}
LABEL = {k: v for choices in GROUPS.values() for k, v in choices.items()}
BASE_TEXT = {
    "Population": "all residents",
    "Male": "all male residents",
    "Female": "all female residents",
    "Households": "all households",
    "Total_Power_Parity": "power parity records",
    "Total_Education": "education records",
}
RATIOS = {"Total_Power_Parity", "Total_Education"}


def base(key):
    if key.startswith(("Male_", "Female_")):
        return key.split("_")[0]
    if key.startswith("Power_Parity_"):
        return "Total_Power_Parity"
    if key.endswith("_Education") and key != "Total_Education":
        return "Total_Education"
    if "Households" in key or "Housholds" in key or key == "Total_Power_Parity":
        return "Households"
    return "Population"


def unit(key):
    return "" if key in RATIOS else "%"


def fmt(x, key):
    if not np.isfinite(x):
        return "—"
    decimals = 3 if 0 < abs(x) < 0.1 else 2
    return f"{x:,.{decimals}f}{unit(key)}"


def place(name):
    return RENAMES.get(name, name.title().replace(" And ", " and "))


def rates(data):
    return pd.DataFrame(
        {k: 100 * data[k] / data[base(k)].replace(0, np.nan) for k in LABEL}, index=data.index
    )


def pooled(data, key):
    denom = data[base(key)].sum()
    return 100 * data[key].sum() / denom if denom else np.nan


@st.cache_data(show_spinner=False)
def load_data():
    states = pd.read_csv(ROOT / STATE_CSV)
    districts = pd.read_csv(ROOT / DISTRICT_CSV)
    for frame in (states, districts):
        frame["State"] = frame["State name"].map(place)
        frame["Literate_Education"] = frame["Total_Education"] - frame["Illiterate_Education"]
        required = set(LABEL) | set(BASE_TEXT)
        if required.difference(frame):
            raise ValueError("Missing columns: " + ", ".join(sorted(required.difference(frame))))
    states = states.set_index("State").sort_index()
    districts = districts.rename(columns={"District name": "District"})
    return states, districts


def canonical(word):
    return re.sub("[^a-z0-9]", "", word.lower())


def map_files(state):
    if not state:
        return [ROOT / "india.json"]
    files = [p for p in ROOT.glob("*.geojson") if canonical(p.stem) == canonical(state)]
    if state == "Andhra Pradesh" and (ROOT / "telangana.geojson").is_file():
        files.append(ROOT / "telangana.geojson")
    return files


@st.cache_data(max_entries=36, show_spinner=False)
def boundaries(state):
    """Create small, offline vector paths with the same scale on both axes."""
    features = []
    for file in map_files(state):
        features.extend(json.loads(file.read_text(encoding="utf-8"))["features"])
    if not features:
        return []
    shapes = [shape(f["geometry"]) for f in features]
    bounds = np.array([p.bounds for p in shapes])
    left, bottom = bounds[:, :2].min(axis=0)
    right, top = bounds[:, 2:].max(axis=0)
    # Local equirectangular projection, with standard parallel at map centre.
    scale_x = math.cos(math.radians((bottom + top) / 2))
    width, height = (right - left) * scale_x, top - bottom
    scale = min(560 / width, 414 / height)
    x0, y0 = (580 - width * scale) / 2, (430 - height * scale) / 2

    def ring_path(ring):
        coords = np.asarray(ring.coords)[:, :2]
        xy = (coords - [left, top]) * [scale_x * scale, -scale] + [x0, y0]
        return "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in xy) + "Z"

    result = []
    for feature, geom in zip(features, shapes):
        small = geom.simplify(0.24 / scale, preserve_topology=True)
        polygons = small.geoms if small.geom_type == "MultiPolygon" else [small]
        path = "".join(ring_path(ring) for p in polygons for ring in [p.exterior, *p.interiors])
        result.append((feature["properties"], path))
    return result


def region_id(props, state, by_code, by_name):
    if not state:
        return MAP_STATES.get(props["id"], props["name"])
    # Codes repeat across files, including in the AP and Mizoram maps.
    # Resolve only within the chosen state. Never guess by fuzzy matching.
    name = canonical(props["district"])
    if name == "anantapuramu":
        name = "anantapur"
    return by_name.get(name) or by_code.get(str(props["dt_code"]).lstrip("0"))


def shade(v, lo, hi):
    if not np.isfinite(v):
        return MISSING
    f = (v - lo) / (hi - lo) if hi > lo else 0.5
    offset = np.clip(f, 0, 1) * (len(SCALE) - 1)
    i = min(int(offset), len(SCALE) - 2)
    rgb = [bytes.fromhex(c[1:]) for c in SCALE[i : i + 2]]
    return "#" + "".join(f"{round(a + (b - a) * (offset - i)):02x}" for a, b in zip(*rgb))


# Keep the map self-contained. No tile server or browser-side geography downloads.
MAP_JS = """
export default function({parentElement, data, setTriggerValue}) {
  const el = parentElement.querySelector('.frame'), svg = el.querySelector('svg');
  const tip = el.querySelector('output');
  svg.replaceChildren();
  tip.hidden=true;
  let x=0, y=0, z=1;
  function zoom(f, cx=290, cy=215) {
    const old=z;
    z=Math.min(12,Math.max(1,z*f));
    x=Math.max(0,Math.min(580-580/z,x+cx/old-cx/z));
    y=Math.max(0,Math.min(430-430/z,y+cy/old-cy/z));
    svg.style.touchAction=z>1?'none':'pan-y';
    svg.style.cursor=z>1?'grab':'default';
    svg.setAttribute("viewBox", [x,y,580/z,430/z].join(' '));
  }
  zoom(1);
  el.querySelector('.plus').onclick=()=>zoom(1.6);
  el.querySelector('.minus').onclick=()=>zoom(1/1.6);
  el.querySelector('.home').onclick=()=>zoom(0);
  let drag=null, moved=false;
  svg.onpointerdown=e=>{
    moved=false;
    if(z>1){drag=[e.clientX,e.clientY,x,y];e.target.setPointerCapture(e.pointerId);}
  };
  svg.onpointermove=e=>{
    if(!drag)return;
    const dx=e.clientX-drag[0],dy=e.clientY-drag[1];
    if(Math.abs(dx)+Math.abs(dy)<4)return;
    moved=true;
    const k=1/svg.getScreenCTM().a;
    x=drag[2]-dx*k; y=drag[3]-dy*k; zoom(1);
  };
  svg.onpointerup=svg.onpointercancel=()=>{drag=null};
  for (const row of data) {
    const p=document.createElementNS('http://www.w3.org/2000/svg','path');
    p.setAttribute('fill',row.color);
    p.setAttribute('d',row.path);
    p.setAttribute('aria-label',row.label);
    p.setAttribute('tabindex',0);
    p.setAttribute('role',row.target?'button':'img');
    p.onfocus=p.onpointerenter=()=>{tip.textContent=row.label;tip.hidden=false;};
    p.onblur=p.onpointerleave=()=>{tip.hidden=true;};
    if(row.target){
      p.onclick=()=>{if(!moved)setTriggerValue('region',row.target)};
      p.onkeydown=e=>{
        if(e.key==='Enter'||e.key===' '){e.preventDefault();setTriggerValue('region',row.target)}
      };
    }
    svg.appendChild(p);
  }
}
"""
MAP_HTML = """
<div class="frame">
  <svg role="group" aria-label="Interactive census map" viewBox="0 0 580 430"></svg>
  <div class="tools">
    <button class="plus" aria-label="Zoom in">+</button>
    <button class="minus" aria-label="Zoom out">−</button>
    <button class="home" aria-label="Reset map">↺</button>
  </div>
  <output hidden></output>
</div>
"""
MAP_CSS = """
.frame {position:relative; font:14px system-ui; color:#142e3d}
svg {width:100%;height:clamp(310px,36vw,400px);display:block;touch-action:pan-y}
path {stroke:#fff;stroke-width:.72;fill-rule:evenodd;vector-effect:non-scaling-stroke}
path[role=button] {cursor:pointer}
path:hover,path:focus {outline:none;stroke:#152f3d;stroke-width:1.8;filter:brightness(.93)}
output {position:absolute;bottom:1%;left:50%;transform:translateX(-50%);padding:7px 12px;
        color:white;background:#142e3df5;border-radius:7px;width:max-content;
        max-width:85%;box-sizing:border-box;pointer-events:none;font-weight:500}
.tools {position:absolute;right:3px;top:5px;display:grid;gap:4px}
button {cursor:pointer;border:1px solid #d6e2e4;color:#134a58;background:white;
        border-radius:7px;width:30px;height:30px;font-size:19px;line-height:24px}
button:hover {background:#dff4ed}
"""


def select_region():
    selection = st.session_state["india_map"].get("region")
    if selection in load_data()[0].index:
        st.session_state["district_state"] = selection
        st.session_state["view"] = NAV[1]


def draw_map(data, values, key, state=""):
    try:
        geo = boundaries(state)
    except (OSError, ValueError, KeyError) as exc:
        st.warning(f"Could not read the map file. {exc}")
        return
    if not geo:
        if not state:
            st.info("Add india.json beside this script to display the India map.")
            return
        st.info(
            f"The repository has no district boundary file for {state}. "
            "All district records remain available below."
        )
        mini_table(data, values, key)
        return
    by_code = {str(code): name for name, code in data["District code"].items()} if state else {}
    by_name = {canonical(name): name for name in data.index}
    lookup = values.to_dict()
    if not state:
        lookup["Combined UTs"] = pooled(data.loc[list(MERGED)], key)
    lo, hi = values.min(), values.max()
    regions, matched = [], set()
    for props, path in geo:
        name = region_id(props, state, by_code, by_name)
        v = lookup.get(name, np.nan)
        if name and name in lookup:
            matched.add(name)
        label = name or props.get("district", "Unmatched area")
        if not state and props["id"] in ("INLA", "INTG"):
            label = props["name"] + " · 2011 " + str(name)
        if name == "Combined UTs":
            label = "Dadra & Nagar Haveli + Daman & Diu"
        msg = fmt(v, key) if np.isfinite(v) else "No 2011 match"
        regions.append(
            {
                "path": path,
                "label": f"{label}  ·  {msg}",
                "color": shade(v, lo, hi),
                "target": name if not state and name in data.index else None,
            }
        )
    component = st.components.v2.component("census_geo", html=MAP_HTML, css=MAP_CSS, js=MAP_JS)
    if state:
        component(data=regions, key=f"district_map_{canonical(state)}")
    else:
        component(data=regions, key="india_map", on_region_change=select_region)
    ramp = ",".join(SCALE) if hi > lo else ",".join([shade(lo, lo, hi)] * 2)
    st.html(
        f'<div class="legend">{fmt(lo, key)} <i style="background:linear-gradient(90deg,{ramp})"></i> {fmt(hi, key)}</div>'
    )
    if state:
        note = f"{len(matched)} of {len(data)} districts matched."
        if len(matched) < len(geo):
            note += " Grey areas have no matching 2011 record."
        st.caption(note)
    else:
        st.caption("Select a state to explore its districts. Colours use 2011 groupings.")


STYLE = """
<style>
:root {--ink:#142e3d;--teal:#00796e;--muted:#58707b;--edge:#dce5e7}
[data-testid=stAppViewContainer] {background:#f4f7f8;color:var(--ink)}
[data-testid=stHeader] {background:transparent;height:2.2rem;pointer-events:none}
[data-testid=stHeader] button {pointer-events:auto}
[data-testid=stMainBlockContainer] {max-width:1440px;padding:2.6rem 4.2% 3.5rem}
[data-testid=stVerticalBlockBorderWrapper], [data-testid=stLayoutWrapper] {box-shadow:none}
[data-testid=stVerticalBlock][class*="st-key-pane_"] {background:white;border:1px solid var(--edge);
 border-radius:16px;padding:19px 22px;gap:.65rem}
[data-testid=stCaptionContainer], [data-testid=stCaptionContainer] p {opacity:1!important;font-size:13px;line-height:1.48;color:#526e79!important}
[data-testid=stWidgetLabel] p {font-weight:600;color:#435e6a;font-size:14px}
.react-aria-ComboBox>[role=group] {background:#fff;color:var(--ink);border-color:#d5e1e4;border-radius:9px}
.react-aria-ComboBox>[role=group]:focus-within {border-color:var(--teal)}
.react-aria-ComboBox input,.react-aria-ComboBox button {color:var(--ink)}
[data-testid=stMultiSelectTagsContainer] [data-tag] button {color:white}
[data-testid=stMultiSelectTagsContainer] [data-tag] {background:var(--teal);color:#fff}
[data-testid=stMultiSelectTagsContainer] [data-tag-index="1"] {background:#a85521}
[data-testid=stMultiSelectTagsContainer] [data-tag-index="2"] {background:#4865b5}
[data-testid=stMultiSelectTagsContainer] [data-tag-index="3"] {background:#995993}
[data-testid=stMultiSelectTagsContainer] [data-tag-index="4"] {background:#587c2e}
[data-testid=stMultiSelectTagsContainer] [data-tag-index="5"] {background:#b94659}
[role=tablist] {gap:1.8rem}
[data-testid=stTab] {height:46px;color:var(--muted)}
[data-testid=stTab] p {font-size:15px;font-weight:600}
[data-testid=stTab][aria-selected=true] {color:var(--teal)}
[data-testid=stTab] .react-aria-SelectionIndicator {background:var(--teal);height:3px;border-radius:3px}
[data-testid=stTab] .react-aria-SelectionIndicator {background:var(--teal) !important}
button[data-variant=segmented_control][aria-checked=true] {border-color:var(--teal)!important;background:#e5f5f0!important;color:#006d64!important}
button[data-variant=segmented_control][aria-checked=true] p {color:#005e55}
button[data-variant=segmented_control][aria-checked=false] {border-color:#dbe6e6;background:#fff;color:var(--muted)}
[data-testid=stPlotlyChart] {overflow:hidden}
.mast,.brand,.flag,.legend,.keyline {display:flex;align-items:center}
.mast {justify-content:space-between;gap:12px;flex-wrap:wrap}
.brand {gap:12px;font-size:29px;letter-spacing:-1.2px;font-weight:750;line-height:1.1;color:var(--ink)}
.brand b {color:var(--teal);font-weight:750}
.brand::before {content:"";width:40px;height:40px;display:block;border-radius:11px;
 background:linear-gradient(#78dec3,#78dec3) 8px 18px/6px 13px no-repeat,
 linear-gradient(#fff,#fff) 17px 8px/6px 23px no-repeat,
 linear-gradient(#f8bd71,#f8bd71) 26px 13px/6px 18px no-repeat,#075d5b}
.flag {gap:8px;letter-spacing:1.65px;font-size:11px;font-weight:750;text-transform:uppercase;
 padding:7px 11px;border:1px solid #cde1dd;background:#e6f3ef;color:#00655f;border-radius:6px}
.coverage {color:var(--muted);font-size:14px;font-weight:500}
.keyline {gap:19px;flex-wrap:wrap}
.kpis {display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--edge);
 background:white;border-radius:15px;padding:17px 0}
.kpi {padding:1px 22px;border-left:1px solid #e3eaeb}
.kpi:first-child {border:none}
.kpi span,.kpi small {display:block;font-size:13px;color:var(--muted);line-height:1.45}
.kpi span {font-weight:600}
.kpi strong {display:block;font-weight:680;color:var(--ink);font-size:28px;letter-spacing:-.8px;
 font-variant-numeric:tabular-nums;line-height:1.45}
.kpi:first-child strong {color:var(--teal)}
.cap {color:var(--ink);font-size:20px;font-weight:680;letter-spacing:-.38px;line-height:1.35}
.sub {font-size:13px;color:var(--muted);margin-top:3px}
.legend {justify-content:center;font-size:12px;color:var(--muted);font-weight:600;gap:10px}
.legend i {height:8px;border-radius:4px;width:47%;max-width:265px}
.finding {border-left:3px solid #159286;font-size:15px;color:#214353;line-height:1.55;
 background:#e6f4ef;padding:13px 17px;border-radius:0 10px 10px 0}
.finding b {color:#085e59}
@media(max-width:800px) {
 [data-testid=stMainBlockContainer] {padding:3rem 4% 2rem}
 [data-testid=stVerticalBlock][class*="st-key-pane_"] {padding:15px}
 .kpis {grid-template-columns:repeat(2,1fr);padding:10px 0;row-gap:10px}
 .kpi {padding:4px 12px}.kpi:nth-child(3){border:none}.kpi strong{font-size:23px}
 .keyline {gap:8px}.coverage{font-size:12px}.brand{font-size:25px}
 [role=tablist]{gap:14px}[data-testid=stTab] p {font-size:13px}
 .flag{font-size:10px;padding:6px 9px}.mast{gap:9px}
}
@media(prefers-color-scheme:dark) {
 [data-testid=stAppViewContainer] {background:#101c25;color:#e7f3f4}
 [data-testid=stVerticalBlock][class*="st-key-pane_"],.kpis {background:#fff;color:#142e3d}
 .brand,.coverage,[data-testid=stTab],[data-testid=stCaptionContainer] p,
 [data-testid=stWidgetLabel] p {color:#d6e6e9}
 .brand b,[data-testid=stTab][aria-selected=true] {color:#62d7c4}
 [class*="st-key-pane_"] [data-testid=stCaptionContainer] p,
 [class*="st-key-pane_"] [data-testid=stWidgetLabel] p {color:#53717b}
}
</style>
"""


def masthead(states, districts):
    st.html(STYLE)
    st.html(f"""
    <div class="mast">
      <div class="brand" role="heading" aria-level="1"><span>Census<b>Scope</b></span></div>
      <div class="keyline"><div class="coverage">{len(states)} states &amp; UTs &nbsp; · &nbsp; {len(districts)} districts</div>
      <div class="flag">India &nbsp; / &nbsp; 2011</div></div>
    </div>""")


def pane(key):
    return st.container(key=f"pane_{key}", border=True)


def heading(title, note=""):
    st.html(
        f'<div class="cap" role="heading" aria-level="2">{escape(title)}</div><div class="sub">{escape(note)}</div>'
    )


def metrics(items):
    cards = "".join(
        f'<div class="kpi"><span>{escape(label)}</span><strong>{escape(value)}</strong>'
        f"<small>{escape(note)}</small></div>"
        for label, value, note in items
    )
    st.html(f'<div class="kpis">{cards}</div>')


def finding(message):
    st.html(f'<div class="finding">{message}</div>')


def panel_controls(first, second):
    category = first.selectbox("Category", list(GROUPS), key="category")
    keys = list(GROUPS[category])
    if st.session_state.get("metric") not in keys:
        st.session_state["metric"] = keys[0]
    metric = second.selectbox("Indicator", keys, format_func=LABEL.get, key="metric")
    return category, metric


def indicator_note(key):
    if key in RATIOS:
        return "Count per 100. Multiple records can push this ratio above 100."
    extra = ""
    if key in ("Literate", "Male_Literate", "Female_Literate"):
        extra = " This includes children under seven."
    if base(key) == "Total_Power_Parity":
        extra = " Some displayed income bands overlap."
    return "Share of " + BASE_TEXT[base(key)] + "." + extra


def chart(fig, key, height, alt, **opts):
    fig.update_layout(
        height=height,
        template="plotly_white",
        font={"family": "Arial, sans-serif", "size": 13, "color": INK},
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin={"l": 8, "r": 10, "t": 25 if key == "radar" else 12, "b": 8},
        hoverlabel={"bgcolor": INK, "font_color": "white", "bordercolor": INK},
    )
    fig.update_xaxes(gridcolor="#e9eff1", automargin=True, zerolinecolor="#c5d6d9")
    fig.update_yaxes(gridcolor="#e9eff1", automargin=True, zerolinecolor="#c5d6d9")
    return st.plotly_chart(
        fig,
        theme=None,
        key=key,
        width="stretch",
        alt=alt,
        config={"displayModeBar": False, "scrollZoom": False},
        **opts,
    )


def mini_table(data, values, key):
    table = pd.DataFrame(
        {"District": data.index, LABEL[key]: values.values, "Population": data.Population.values}
    ).sort_values(LABEL[key], ascending=False)
    st.dataframe(table.round(2), hide_index=True, height=min(305, 38 + 35 * len(table)))


def overview(data, values, key, state):
    ordered = values.sort_values(ascending=False)
    top, low = ordered.index[0], ordered.index[-1]
    ref = state or "India"
    gap_unit = "points" if key in RATIOS else "percentage points"
    metrics(
        [
            (f"{ref} overall", fmt(pooled(data, key), key), "From combined counts"),
            ("Highest", fmt(ordered.iloc[0], key), top),
            ("Lowest", fmt(ordered.iloc[-1], key), low),
            ("Range", f"{ordered.max() - ordered.min():.2f}", gap_unit),
        ]
    )


def on_bar():
    points = st.session_state["bars"]["selection"]["points"]
    if points and points[0].get("customdata"):
        name = points[0]["customdata"][0]
        if name in load_data()[0].index:
            st.session_state["age_state"] = name


def rankings(values, key, state):
    noun = "District" if state else "State"
    heading(f"{noun} rankings", LABEL[key])
    n = min(8, len(values))
    if n < len(values):
        order = st.segmented_control(
            "Ranking order",
            [f"Top {n}", f"Bottom {n}", "All"],
            required=True,
            default=f"Top {n}",
            key="rank_order",
            label_visibility="collapsed",
        )
    else:
        order = "All"
    ranked = values.sort_values(ascending=order.startswith("Bottom"), kind="stable")
    if order != "All":
        ranked = ranked.iloc[:n]
    names = [SHORT.get(name, name) for name in ranked.index]
    names = ["<br>".join(textwrap.wrap(x, 18)) for x in names]
    hi, lo = values.max(), values.min()
    colors = [shade(val, lo - (hi - lo) * 0.42, hi) for val in ranked]
    fig = go.Figure(
        go.Bar(
            x=ranked.tolist(),
            y=names,
            orientation="h",
            width=0.56,
            marker_color=colors,
            marker_cornerradius=4,
            text=[fmt(v, key) for v in ranked],
            textposition="outside",
            textfont_color=INK,
            cliponaxis=False,
            customdata=[[x] for x in ranked.index],
            hovertemplate="<b>%{customdata[0]}</b><br>%{text}<extra></extra>",
        )
    )
    fig.update_layout(showlegend=False, clickmode="event+select")
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ", tickfont_size=12)
    fig.update_xaxes(range=[0, max(0.001, ranked.max() * 1.40)], visible=False)
    options = {"on_select": on_bar, "selection_mode": "points"} if not state else {}
    chart(
        fig,
        "district_bars" if state else "bars",
        max(382, len(ranked) * 48),
        f"{noun} rankings for {LABEL[key]}",
        **options,
    )
    if not state:
        st.caption("Select a bar to update the age breakdown below.")
    else:
        st.caption(f"Showing {len(ranked)} of {len(values)} districts in {state}.")


def map_and_ranks(data, values, key, state=""):
    overview(data, values, key, state)
    left, right = st.columns([1.14, 1], gap="medium")
    with left, pane("map"):
        heading(f"{state or 'India'} · {LABEL[key]}", indicator_note(key))
        draw_map(data, values, key, state)
    with right, pane("rank"):
        rankings(values, key, state)
    if len(values) > 1:
        above = int((values > pooled(data, key)).sum())
        what = "districts" if state else "states and UTs"
        ref = f"the {escape(state)} figure" if state else "the all-India figure"
        finding(
            f"<b>{above} of {len(values)} {what}</b> are above {ref} for "
            f"{escape(LABEL[key].lower())}. The median is <b>{fmt(values.median(), key)}</b>. "
            f"The middle half ranges from {fmt(values.quantile(0.25), key)} to {fmt(values.quantile(0.75), key)}."
        )


def age_breakdown(states):
    heading("Age breakdown", "Population by age group")
    selected = st.selectbox(
        "State or union territory",
        states.index,
        index=states.index.get_loc("Kerala"),
        key="age_state",
        persist_state="page",
        label_visibility="collapsed",
    )
    row = states.loc[selected]
    age = 100 * row[AGES].astype(float) / row.Population
    fig = go.Figure(
        go.Bar(
            x=[LABEL[c] for c in AGES],
            y=age.tolist(),
            width=0.57,
            text=[f"{v:.1f}%" for v in age],
            textposition="outside",
            marker_color=[TEAL, "#429f9e", "#7bc9b5", "#aec6c9"],
            marker_cornerradius=5,
            customdata=row[AGES].tolist(),
            hovertemplate="%{x}<br>%{customdata:,} people<extra></extra>",
        )
    )
    fig.update_yaxes(visible=False, range=[0, age.max() * 1.24])
    fig.update_xaxes(showgrid=False)
    chart(fig, "ages", 245, f"Age groups in {selected}")
    st.caption(f"{selected} recorded {row.Population:,} residents in 2011.")


def top_pie(states, values, key):
    heading(
        "Top seven by indicator",
        "Distribution of the underlying counts across the seven highest-ranked places.",
    )
    counts = states.loc[values.nlargest(7).index, key]
    if not counts.sum():
        st.info("No counts for the selected indicator.")
        return
    fig = go.Figure(
        go.Pie(
            labels=[SHORT.get(n, n) for n in counts.index],
            values=counts.tolist(),
            hole=0.63,
            sort=False,
            marker={"colors": COLORS, "line": {"color": "white", "width": 2}},
            textinfo="none",
            hovertemplate="<b>%{label}</b><br>%{value:,} · %{percent}<extra></extra>",
        )
    )
    fig.update_layout(
        legend={"orientation": "h", "y": -0.05, "x": 0.5, "xanchor": "center", "font_size": 12},
        annotations=[{"text": "Top 7", "x": 0.5, "y": 0.5, "showarrow": False, "font_size": 19}],
    )
    chart(fig, "top7", 331, "Count shares among the seven highest ranked states and UTs")


def distribution(values, key):
    heading("Distribution", "Each dot represents one state or union territory.")
    fig = go.Figure(
        go.Box(
            x=values.tolist(),
            boxpoints="all",
            jitter=0.5,
            pointpos=-1.5,
            text=values.index.tolist(),
            name="",
            line_color=TEAL,
            marker={"size": 7, "color": TEAL, "opacity": 0.78},
            fillcolor="#bfe9dc",
            hovertemplate="%{text}<br>%{x:.2f}" + unit(key) + "<extra></extra>",
        )
    )
    fig.update_xaxes(ticksuffix=unit(key))
    fig.update_yaxes(visible=False)
    chart(fig, "distribution", 185, f"Distribution of {LABEL[key]} across India")
    st.caption(f"Median {fmt(values.median(), key)}  ·  Standard deviation {values.std():.2f} points")


def related(category, key, size):
    return list(
        dict.fromkeys(
            [
                key,
                *GROUPS[category],
                "Female_Literate",
                "Workers",
                "Urban_Households",
                "Households_with_Internet",
                "LPG_or_PNG_Households",
                "Age_Group_0_29",
                "Graduate_Education",
            ]
        )
    )[:size]


def correlations(scores, category, key):
    heading("Indicator correlations", "Pearson correlation across states and union territories")
    keys = related(category, key, 6)
    matrix = scores[keys].corr()
    labels = [
        "<br>".join(textwrap.wrap(textwrap.shorten(LABEL[k], width=28, placeholder="…"), 14)) for k in keys
    ]
    # Numeric positions keep axes distinct even when two labels are truncated alike.
    fig = go.Figure(
        go.Heatmap(
            z=matrix.values.tolist(),
            zmin=-1,
            zmax=1,
            xgap=3,
            ygap=3,
            showscale=False,
            colorscale=[[0, "#c56235"], [0.5, "#f3f6f5"], [1, TEAL]],
            texttemplate="%{z:.2f}",
            textfont_size=12,
            customdata=[[LABEL[a] + " × " + LABEL[b] for a in keys] for b in keys],
            hovertemplate="%{customdata}<br>r = %{z:.3f}<extra></extra>",
        )
    )
    fig.update_xaxes(
        tickvals=list(range(len(keys))), ticktext=labels, tickangle=-35, tickfont_size=11, showgrid=False
    )
    fig.update_yaxes(
        tickvals=list(range(len(keys))),
        ticktext=labels,
        autorange="reversed",
        tickfont_size=11,
        showgrid=False,
    )
    chart(fig, "correlations", 407, "Correlation heatmap with values between minus one and one")
    r = matrix.loc[key].drop(key).dropna()
    if not r.empty:
        m = r.abs().idxmax()
        st.caption(
            f"Strongest link shown for {LABEL[key].lower()} is with {LABEL[m].lower()} (r = {r[m]:+.2f})."
        )


def data_table(data, scores, key, scope):
    with pane("table"):
        heading("District records" if scope else "State and union territory records")
        a, b = st.columns([3, 1])
        search = a.text_input("Search by name", placeholder="Type a place name", key=f"search_{scope}")
        limit = b.selectbox("Show rows", ["10", "20", "50", "All"], index=1, key="row_limit")
        columns = list(dict.fromkeys([key, "Literate", "Workers", "Female", "Male"]))
        table = scores[columns].sort_values(key, ascending=False).copy()
        table.columns = [LABEL[k] + (" (%)" if unit(k) else "") for k in columns]
        table.insert(1, "Population", data.Population)
        table.index.name = "District" if scope else "State / UT"
        table = table[table.index.str.contains(search.strip(), case=False, regex=False)].reset_index()
        if table.empty:
            st.info("No matching records. Try a shorter name.")
            return
        visible = table if limit == "All" else table.head(int(limit))
        st.dataframe(visible.round(3), hide_index=True, height=min(460, 38 + 35 * len(visible)))
        st.download_button(
            f"Download all {len(table)} matching rows",
            table.to_csv(index=False).encode("utf-8-sig"),
            f"censusscope-{canonical(scope or 'india')}.csv",
            mime="text/csv",
            on_click="ignore",
        )


def state_view(states, scores, category, key):
    values = scores[key]
    map_and_ranks(states, values, key)
    a, b = st.columns(2, gap="medium")
    with a, pane("age"):
        age_breakdown(states)
    with b, pane("top"):
        top_pie(states, values, key)
    a, b = st.columns([1, 1.35], gap="medium")
    with a:
        with pane("distribution"):
            distribution(values, key)
        with pane("insights"):
            heading("Highest and lowest shares" if key not in RATIOS else "Highest and lowest values")
            group = values.sort_values(ascending=False)
            st.write(
                f"**{group.index[0]}** is {group.iloc[0] - group.iloc[-1]:.2f} points above "
                f"**{group.index[-1]}** for {LABEL[key].lower()}."
            )
            st.caption(
                "The overall figure uses combined counts. The median weights each state and UT equally."
            )
    with b, pane("correlations"):
        correlations(scores, category, key)
    data_table(states, scores, key, "")


def district_view(districts, state, key):
    local = districts[districts.State == state].set_index("District").sort_index()
    scores = rates(local)
    map_and_ranks(local, scores[key], key, state)
    with pane("scatter"):
        heading(
            "District relationships", "Each circle represents one district. Its area reflects population."
        )
        options = ["Population", *[k for k in LABEL if k != key]]
        if st.session_state.get("xvar") not in options:
            st.session_state["xvar"] = "Population"
        other = st.selectbox(
            "Horizontal axis", options, key="xvar", format_func=lambda k: LABEL.get(k, "Population")
        )
        x = local.Population if other == "Population" else scores[other]
        y = scores[key]
        fig = go.Figure(
            go.Scatter(
                x=x.tolist(),
                y=y.tolist(),
                mode="markers",
                text=local.index.tolist(),
                marker={
                    "color": TEAL,
                    "size": local.Population.tolist(),
                    "sizemode": "area",
                    "sizemin": 5,
                    "sizeref": 2 * local.Population.max() / 40**2,
                    "opacity": 0.76,
                    "line": {"color": "white", "width": 1},
                },
                hovertemplate="<b>%{text}</b><br>"
                + LABEL.get(other, "Population")
                + (": %{x:,}" if other == "Population" else ": %{x:.2f}" + unit(other))
                + "<br>"
                + LABEL[key]
                + ": %{y:.2f}"
                + unit(key)
                + "<extra></extra>",
            )
        )
        fig.update_xaxes(
            title_text=LABEL.get(other, "Population"),
            ticksuffix="" if other == "Population" else unit(other),
        )
        fig.update_yaxes(title_text=LABEL[key], ticksuffix=unit(key))
        chart(fig, "district_scatter", 340, "District scatter plot for " + state)
        if len(local) >= 3 and x.nunique() > 1 and y.nunique() > 1:
            st.caption(f"Pearson correlation across {len(local)} districts is {x.corr(y):+.2f}.")
    data_table(local, scores, key, state)


def compare_bars(chosen, reference, key):
    heading("Indicator comparison", LABEL[key])
    mode = st.segmented_control(
        "Comparison scale",
        ["Actual", "Relative to India"],
        default="Actual",
        required=True,
        label_visibility="collapsed",
    )
    relative = mode != "Actual"
    if relative and not reference:
        st.info("Relative differences require a nonzero reference value.")
        return
    y = ((chosen / reference) - 1) * 100 if relative else chosen
    labels = [SHORT.get(n, n) for n in y.index]
    labels = ["<br>".join(textwrap.wrap(n, 14)) for n in labels]
    fig = go.Figure(
        go.Bar(
            x=labels,
            y=y.tolist(),
            width=0.56,
            marker_color=COLORS[: len(y)],
            text=[f"{n:+.1f}%" if relative else fmt(n, key) for n in y],
            textposition="outside",
            cliponaxis=False,
            marker_cornerradius=5,
            hovertemplate="%{x}<br>%{text}<extra></extra>",
        )
    )
    hi, lo = max(0, y.max()), min(0, y.min())
    pad = max(hi - lo, 0.01) * 0.18
    if not relative:
        hi = max(hi, reference)
        fig.add_hline(y=reference, line_dash="dot", line_color=MUTED, layer="below")
    fig.update_yaxes(range=[lo - pad if lo < 0 else 0, hi + pad], ticksuffix="%" if relative else unit(key))
    fig.update_xaxes(showgrid=False)
    chart(fig, "comparison_bars", 328, "Comparison of selected places")
    st.caption(
        "Relative difference = (selected value ÷ India value − 1) × 100."
        if relative
        else f"The dotted line marks the all-India value of {fmt(reference, key)}."
    )


def radar(scores, selected, category, key):
    heading("Indicator profiles", "Percentile ranks among all 35 states and UTs")
    keys = related(category, key, 5)
    ranks = (scores[keys].rank(method="average") - 1) * 100 / (len(scores) - 1)
    titles = [textwrap.shorten(LABEL[k], width=21, placeholder="…") for k in keys]
    theta = [f"{i + 1}" for i in range(len(keys))]
    fig = go.Figure()
    for name, color in zip(selected, COLORS):
        r = ranks.loc[name].tolist()
        details = [[LABEL[k], fmt(scores.loc[name, k], k)] for k in keys]
        fig.add_trace(
            go.Scatterpolar(
                name=SHORT.get(name, name),
                r=r + r[:1],
                theta=theta + theta[:1],
                customdata=details + details[:1],
                mode="lines+markers",
                marker_size=6,
                line={"color": color, "width": 2.5},
                fill="toself",
                fillcolor="rgba(" + ",".join(map(str, bytes.fromhex(color[1:]))) + ",0.06)",
                hovertemplate="<b>"
                + name
                + "</b><br>%{customdata[0]} · %{customdata[1]}<br>Percentile %{r:.0f}<extra></extra>",
            )
        )
    fig.update_layout(
        polar={
            "bgcolor": "#f6f9f9",
            "radialaxis": {
                "range": [0, 100],
                "tickvals": [25, 50, 75, 100],
                "tickfont_size": 10,
                "gridcolor": "#d1e2e1",
            },
            "angularaxis": {"rotation": 90, "direction": "clockwise", "tickfont_size": 13},
        },
        legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.08},
    )
    chart(fig, "radar", 365, "Radar of five indicator percentiles")
    st.caption("  ·  ".join(f"{i + 1}  {title}" for i, title in enumerate(titles)))


def scenario(chosen, all_values, key):
    heading("Development pathway", "Illustrative scenario using the 90th percentile as a benchmark")
    target = all_values.quantile(0.9)
    step = st.slider("Share of gap closed (%)", 0, 100, 70, 5)
    projected = chosen + (target - chosen).clip(lower=0) * (step / 100)
    fig = go.Figure()
    names = [SHORT.get(n, n) for n in chosen.index]
    for label, series, color in [("Observed", chosen, TEAL), ("Scenario", projected, "#df8d49")]:
        fig.add_trace(
            go.Bar(
                name=label,
                x=series.tolist(),
                y=names,
                orientation="h",
                marker_color=color,
                marker_cornerradius=3,
                hovertemplate="%{y} · %{x:.2f}" + unit(key) + "<extra></extra>",
            )
        )
    fig.update_layout(barmode="group", legend={"orientation": "h", "y": -0.1})
    fig.update_xaxes(ticksuffix=unit(key))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    chart(fig, "pathway", max(245, 65 * len(chosen)), "Actual and illustrative indicator values")
    st.caption(
        f"Values below {fmt(target, key)} move {step}% of the way to that benchmark. "
        "Other values stay fixed. This is a hypothetical calculation. Higher values are not always better."
    )


def comparison_view(states, scores, category, key):
    selected = st.multiselect(
        "Compare 2 to 6 states or union territories",
        states.index,
        default=["Kerala", "Maharashtra", "Uttar Pradesh"],
        key="selection",
        max_selections=6,
        persist_state="page",
    )
    if len(selected) < 2:
        st.info("Choose at least two places to compare.")
        return
    chosen = scores.loc[selected, key]
    ref = pooled(states, key)
    metrics(
        [
            ("India overall", fmt(ref, key), "From combined counts"),
            ("Highest selected", fmt(chosen.max(), key), chosen.idxmax()),
            ("Lowest selected", fmt(chosen.min(), key), chosen.idxmin()),
            (
                "Selected range",
                f"{chosen.max() - chosen.min():.2f}",
                "points" if key in RATIOS else "percentage points",
            ),
        ]
    )
    a, b = st.columns(2, gap="medium")
    with a, pane("compare"):
        compare_bars(chosen, ref, key)
    with b, pane("radar"):
        radar(scores, selected, category, key)
    highest = chosen.idxmax()
    lead = chosen.max() - ref
    finding(
        f"For {escape(LABEL[key].lower())}, <b>{escape(highest)}</b> has the highest selected "
        f"value at <b>{fmt(chosen.max(), key)}</b>, {abs(lead):.2f} points "
        f"{'above' if lead >= 0 else 'below'} the India figure. "
        f"{int((chosen > ref).sum())} of {len(selected)} selected places exceed that figure."
    )
    with pane("pathway"):
        scenario(chosen, scores[key], key)
    with pane("compare_table"):
        heading(f"{category} comparison", indicator_note(key))
        keys = [key] + [k for k in GROUPS[category] if k != key]
        table = scores.loc[selected, keys].T.copy()
        table["India"] = [pooled(states, k) for k in keys]
        table.index = [LABEL[k] + (" (%)" if unit(k) else "") for k in keys]
        table.index.name = "Indicator"
        st.dataframe(table.round(3), height=min(480, 38 + len(table) * 35))
        st.download_button(
            "Download comparison",
            table.to_csv().encode("utf-8-sig"),
            "censusscope-comparison.csv",
            "text/csv",
            on_click="ignore",
        )


def main():
    st.set_page_config(page_title="CensusScope · India 2011", page_icon="📊", layout="wide")
    try:
        states, districts = load_data()
    except (OSError, KeyError, ValueError) as exc:
        st.error(
            f"Could not load the CensusScope data. Place {STATE_CSV} and {DISTRICT_CSV} "
            f"beside this script. Details: {exc}"
        )
        return
    masthead(states, districts)
    tabs = st.tabs(NAV, key="view", on_change="rerun")
    active = next((i for i, t in enumerate(tabs) if t.open), 0)
    with tabs[active]:
        if active == 1:
            region, first, second = st.columns([1, 1, 1.35])
            state = region.selectbox(
                "State or union territory",
                states.index,
                index=states.index.get_loc("Uttar Pradesh"),
                key="district_state",
                persist_state="page",
            )
        else:
            first, second = st.columns([1, 1.65])
        category, key = panel_controls(first, second)
        if active == 0:
            state_view(states, rates(states), category, key)
        elif active == 1:
            district_view(districts, state, key)
        else:
            comparison_view(states, rates(states), category, key)
    with st.expander("Data sources and calculation notes"):
        st.markdown("""
**Source** · [CensusScope](https://github.com/Aditya-6561/CensusScope) · India, 2011.
The two CSVs supply state and district counts. Each indicator uses the same denominator at both
levels. The India figure divides the sum of counts by the sum of denominators. A simple mean
of the 35 state and UT percentages would weight each place equally.

**Literacy and education** · Literate population divides the literate count by the whole
population, including children under seven. Education categories use the separate education
table. A record count per 100 people or households can exceed 100.

**Boundaries** · The repository’s India map (Simplemaps) and district files include later
boundary changes. Andhra Pradesh includes Telangana and Jammu and Kashmir includes Ladakh
for the 2011 figures. The combined Dadra and Nagar Haveli and Daman and Diu shape shows
a pooled value. Its two 2011 UTs remain separate in the tables and district selector.

**District coverage** · Shapes match by normalized name or district code within the
selected state. Later splits may leave unmatched shapes or census districts without a
polygon. All records remain in the table, even when boundary files are unavailable.
        """)


if __name__ == "__main__":
    main()
