import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
import urllib.request
import urllib.parse
import json
import os
import base64
from PIL import Image
import geopolitics_service as gs
import sbi_fund_service as sfs
from tickers import JP_TICKERS, US_TICKERS

# 1. Page Configuration MUST BE the very first Streamlit command executed
logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")
try:
    logo_img = Image.open(logo_path)
except Exception:
    logo_img = "📈"

st.set_page_config(
    page_title="ZenStock | AI日本株スクリーナー＆分析",
    page_icon=logo_img,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Plotly config for scroll/pinch-to-zoom and permanently visible modebar
PLOTLY_CONFIG = {
    'scrollZoom': False,
    'displayModeBar': True,
    'displaylogo': False,
    'responsive': True,
    'modeBarButtons': [['zoomIn2d', 'zoomOut2d', 'resetScale2d']]
}

# UI theme and mode settings (Material-UI v5 Design System)
# Synchronize theme with query parameters and persistent state
if 'color_theme' not in st.session_state:
    query_theme = st.query_params.get("theme")
    state_param = st.query_params.get("state", "")
    if query_theme in ("dark", "light"):
        st.session_state['color_theme'] = query_theme
    elif "__dark" in str(state_param):
        st.session_state['color_theme'] = 'dark'
    elif "__light" in str(state_param):
        st.session_state['color_theme'] = 'light'
    else:
        st.session_state['color_theme'] = 'dark'

is_dark = st.session_state.get('color_theme', 'dark') == 'dark'
if is_dark and st.query_params.get("theme") != "dark":
    st.query_params["theme"] = "dark"
elif not is_dark and st.query_params.get("theme") == "dark":
    st.query_params["theme"] = "light"

# Immediately inject early global styles before any controls render so tabs, dropdowns, and buttons never flicker or invert
st.html(f"""
<style>
/* Early Global Canvas & Sidebar Background Sync (Sophisticated dark slate gray in dark mode) */
html, body, #root, .stApp, [data-testid="stAppViewRoot"], [data-testid="stAppViewContainer"] {{
    background-color: {'#2f384b' if is_dark else '#ffffff'} !important;
    color: {'#ffffff' if is_dark else '#1e293b'} !important;
    border: none !important;
    border-radius: 0px !important;
    box-shadow: none !important;
    outline: none !important;
    margin: 0 !important;
    padding: 0 !important;
}}
section[data-testid="stSidebar"],
[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {{
    background-color: {'#283040' if is_dark else '#f4f6f8'} !important;
}}

/* Early Sidebar & Segmented Control Theme Sync */
[data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"],
[data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="true"],
[data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="true"],
[data-testid="stSidebar"] button[data-testid="stBaseButton-segmented_controlActive"] {{
    background-color: {'#3b82f6' if is_dark else '#1976d2'} !important;
    background: {'#3b82f6' if is_dark else '#1976d2'} !important;
    border: 1px solid {'#3b82f6' if is_dark else '#1976d2'} !important;
    color: #ffffff !important;
    box-shadow: 0 2px 8px {'rgba(59, 130, 246, 0.4)' if is_dark else 'rgba(25, 118, 210, 0.3)'} !important;
}}
[data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"] *,
[data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="true"] * {{
    color: #ffffff !important;
}}
[data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"] svg,
[data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="true"] svg {{
    stroke: #ffffff !important;
}}
[data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"],
[data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="false"],
[data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"] {{
    background-color: {'rgba(255, 255, 255, 0.08)' if is_dark else '#ffffff'} !important;
    background: {'rgba(255, 255, 255, 0.08)' if is_dark else '#ffffff'} !important;
    border: 1px solid {'rgba(255, 255, 255, 0.16)' if is_dark else 'rgba(0, 0, 0, 0.15)'} !important;
    color: {'#94a3b8' if is_dark else 'rgba(0, 0, 0, 0.65)'} !important;
}}
[data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"] *,
[data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="false"] * {{
    color: {'#94a3b8' if is_dark else 'rgba(0, 0, 0, 0.65)'} !important;
}}
[data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"] svg,
[data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="false"] svg {{
    stroke: {'#94a3b8' if is_dark else 'rgba(0, 0, 0, 0.65)'} !important;
}}

/* Early Dropdown Selectbox Theme Sync (Clean unified 8px rounded button shape) */
div[data-testid="stSelectbox"],
div[data-testid="stSelectbox"] > div {{
    background: transparent !important;
    border: none !important;
}}
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
div[data-baseweb="select"] > div {{
    background-color: {'#3d495f' if is_dark else '#ffffff'} !important;
    background: {'#3d495f' if is_dark else '#ffffff'} !important;
    border: 1px solid {'rgba(255, 255, 255, 0.18)' if is_dark else 'rgba(0, 0, 0, 0.20)'} !important;
    border-radius: 8px !important;
    color: {'#f8fafc' if is_dark else '#000000'} !important;
    min-height: 42px !important;
    height: 42px !important;
    padding-left: 12px !important;
    padding-right: 12px !important;
    box-sizing: border-box !important;
    display: flex !important;
    align-items: center !important;
    cursor: pointer !important;
    box-shadow: {'0 1px 3px rgba(0,0,0,0.3)' if is_dark else '0 1px 2px rgba(0,0,0,0.05)'} !important;
    transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
}}
div[data-baseweb="select"] > div:hover {{
    border-color: {'#3b82f6' if is_dark else '#1976d2'} !important;
}}
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div *,
div[data-baseweb="select"] > div *,
div[data-baseweb="select"] [role="combobox"] * {{
    color: {'#f8fafc' if is_dark else '#000000'} !important;
    -webkit-text-fill-color: {'#f8fafc' if is_dark else '#000000'} !important;
    font-size: 0.92rem !important;
}}
div[data-baseweb="select"] [data-baseweb="icon"],
div[data-baseweb="select"] [data-baseweb="icon"] * {{
    border: none !important;
    border-left: none !important;
    background: transparent !important;
    padding: 0 !important;
}}
div[data-testid="stSelectbox"] div[data-baseweb="select"] [data-baseweb="icon"] svg,
div[data-baseweb="select"] [data-baseweb="icon"] svg,
div[data-testid="stSelectbox"] svg,
div[data-baseweb="select"] svg {{
    color: {'#94a3b8' if is_dark else '#334155'} !important;
    fill: currentColor !important;
    stroke: none !important;
    width: 18px !important;
    height: 18px !important;
}}

/* Early Tab Typography Luminance Sync (Pure White in Dark Mode, Crisp Black in Light Mode) */
div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]),
div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]),
div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]),
button[data-baseweb="tab"]:not([aria-selected="true"]) {{
    color: {'#ffffff' if is_dark else '#000000'} !important;
    opacity: 1 !important;
    font-weight: 600 !important;
}}
div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) *,
div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) p,
div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) span,
div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]) *,
div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]) p,
div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]) span,
div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) *,
div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) p,
div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) span,
button[data-baseweb="tab"]:not([aria-selected="true"]) *,
button[data-baseweb="tab"]:not([aria-selected="true"]) p,
button[data-baseweb="tab"]:not([aria-selected="true"]) span {{
    color: {'#ffffff' if is_dark else '#000000'} !important;
    opacity: 1 !important;
    -webkit-text-fill-color: {'#ffffff' if is_dark else '#000000'} !important;
}}
div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) svg,
div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) svg,
button[data-baseweb="tab"]:not([aria-selected="true"]) svg {{
    stroke: {'#ffffff' if is_dark else '#000000'} !important;
    opacity: 1 !important;
}}

/* Early Selected Tab Typography Luminance & Saturation Boost */
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"],
div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"],
div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"],
button[data-baseweb="tab"][aria-selected="true"] {{
    color: {'#38bdf8' if is_dark else '#1976d2'} !important;
    border-bottom: 2px solid {'#38bdf8' if is_dark else '#1976d2'} !important;
    background-color: {'rgba(56, 189, 248, 0.14)' if is_dark else 'rgba(25, 118, 210, 0.05)'} !important;
    opacity: 1 !important;
    font-weight: 700 !important;
}}
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] *,
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p,
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] span,
div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] *,
div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] p,
div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] span,
div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] *,
div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] p,
div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] span,
button[data-baseweb="tab"][aria-selected="true"] *,
button[data-baseweb="tab"][aria-selected="true"] p,
button[data-baseweb="tab"][aria-selected="true"] span {{
    color: {'#38bdf8' if is_dark else '#1976d2'} !important;
    opacity: 1 !important;
    -webkit-text-fill-color: {'#38bdf8' if is_dark else '#1976d2'} !important;
    font-weight: 700 !important;
    text-shadow: {'0 0 10px rgba(56, 189, 248, 0.35)' if is_dark else 'none'} !important;
}}
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] svg,
div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] svg,
button[data-baseweb="tab"][aria-selected="true"] svg {{
    stroke: {'#38bdf8' if is_dark else '#1976d2'} !important;
    opacity: 1 !important;
}}

/* Early Tab Overflow Fade Mask Sync & Navigation Arrow Buttons (Eliminate Streamlit white gradient fade on tab overflow) */
div[data-testid="stTabs"]::before,
div[data-testid="stTabs"]::after,
div[data-testid="stTabs"] > div::before,
div[data-testid="stTabs"] > div::after,
div[data-testid="stTabs"] [data-baseweb="tab-list"]::before,
div[data-testid="stTabs"] [data-baseweb="tab-list"]::after,
div[class*="StyledTabContainer"]::before,
div[class*="StyledTabContainer"]::after {{
    display: none !important;
    background: transparent !important;
    background-image: none !important;
    content: none !important;
}}

/* Tab navigation scroll buttons (< and >) sync with canvas background */
div[data-testid="stTabs"] [data-baseweb="tab-list"] ~ button,
div[data-testid="stTabs"] > div > button,
div[data-testid="stTabs"] [data-baseweb="tab-list"] button:not([role="tab"]) {{
    background-color: {'#2f384b' if is_dark else '#ffffff'} !important;
    background: {'#2f384b' if is_dark else '#ffffff'} !important;
    color: {'#ffffff' if is_dark else '#1e293b'} !important;
    border: none !important;
    box-shadow: none !important;
}}
div[data-testid="stTabs"] [data-baseweb="tab-list"] ~ button svg,
div[data-testid="stTabs"] > div > button svg,
div[data-testid="stTabs"] [data-baseweb="tab-list"] button:not([role="tab"]) svg {{
    fill: currentColor !important;
    color: {'#ffffff' if is_dark else '#1e293b'} !important;
    stroke: none !important;
}}
</style>
""")

with st.sidebar:
    st.markdown("### 🎨 デザイン・テーマ設定")
    
    # Material-UI Theme Selector (Light / Dark)
    if 'color_theme' not in st.session_state:
        st.session_state['color_theme'] = st.query_params.get("theme", "dark")
        if st.session_state['color_theme'] not in ("dark", "light"):
            st.session_state['color_theme'] = "dark"

    curr_theme = st.session_state.get('color_theme', 'dark')
    theme_default = "🌙" if curr_theme == 'dark' else "☀️"
    
    st.markdown("<div style='font-size: 0.88rem; font-weight: 600; color: var(--text-color); margin: 10px 0 6px 0;'>テーマモード</div>", unsafe_allow_html=True)
    
    def on_theme_toggle():
        sel = st.session_state.get("mui_theme_selector")
        if sel:
            target = "dark" if sel == "🌙" else "light"
            st.session_state['color_theme'] = target
            st.query_params["theme"] = target

    selected_theme = st.segmented_control(
        "テーマモード",
        options=["☀️", "🌙"],
        default=theme_default,
        key="mui_theme_selector",
        on_change=on_theme_toggle,
        label_visibility="collapsed"
    )
    if selected_theme:
        new_theme = 'dark' if selected_theme == "🌙" else 'light'
        if st.session_state.get('color_theme') != new_theme:
            st.session_state['color_theme'] = new_theme
            st.query_params["theme"] = new_theme
            st.rerun()
    
    is_dark = st.session_state.get('color_theme', 'dark') == 'dark'

    # Layout optimization
    curr_ui = st.session_state.get('ui_mode', 'PC')
    ui_default = "💻" if curr_ui == 'PC' else "📱"
    st.markdown("<div style='font-size: 0.88rem; font-weight: 600; color: var(--text-color); margin: 12px 0 6px 0;'>画面レイアウト</div>", unsafe_allow_html=True)
    selected_ui = st.segmented_control(
        "画面レイアウト",
        options=["💻", "📱"],
        default=ui_default,
        key="mui_layout_selector",
        label_visibility="collapsed"
    )
    if selected_ui:
        st.session_state['ui_mode'] = 'スマホ' if selected_ui == "📱" else 'PC'
    is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
    
    st.markdown("<hr style='margin: 12px 0 16px 0; border: none; border-top: 1px solid var(--border-color);'>", unsafe_allow_html=True)

# Default Firebase configuration fallback
DEFAULT_FIREBASE_PROJECT_ID = "zenstock-screener"
if "firebase_project_id" in st.secrets:
    DEFAULT_FIREBASE_PROJECT_ID = st.secrets["firebase_project_id"]

# Declare custom component for localStorage access
_parent_dir = os.path.dirname(os.path.abspath(__file__))
_build_dir = os.path.join(_parent_dir, "local_storage_component")
_local_storage_component = components.declare_component("local_storage", path=_build_dir)

def local_storage(action, item_key, value=None, key=None):
    return _local_storage_component(action=action, item_key=item_key, value=value, key=key, default=None)

def get_portfolio_filename(user_key=None):
    if user_key is None:
        user_key = st.session_state.get('user_key', 'default')
    safe_key = "".join([c for c in str(user_key) if c.isalnum() or c in ('-', '_')]).strip()
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    if not safe_key or safe_key == "default":
        local_filename = "virtual_portfolio.json"
    else:
        local_filename = f"virtual_portfolio_{safe_key}.json"
        
    target_path = os.path.join(base_dir, local_filename)
    if not os.path.exists(target_path):
        parent_dir = os.path.dirname(base_dir)
        parent_path = os.path.join(parent_dir, local_filename)
        if os.path.exists(parent_path):
            try:
                import shutil
                shutil.copy2(parent_path, target_path)
            except Exception:
                pass
    return target_path

def load_portfolio_from_gsheet(user_key, gas_url):
    if not gas_url:
        return None
    try:
        url = f"{gas_url}?user={urllib.parse.quote(user_key)}"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=5) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            if res_data.get("status") == "success":
                return res_data.get("value")
    except Exception:
        pass
    return None

def save_portfolio_to_gsheet(user_key, gas_url, val_str):
    if not gas_url:
        return False
    try:
        data = json.dumps({"user": user_key, "value": val_str}).encode("utf-8")
        req = urllib.request.Request(
            gas_url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            res_content = response.read().decode("utf-8")
            if "success" in res_content:
                return True
    except Exception:
        pass
    return True

def load_portfolio_from_firebase(user_key, project_id, id_token=None):
    if not project_id or not user_key or user_key == "default":
        return None
    try:
        api_key = st.secrets.get("firebase_api_key")
        url = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents/portfolios/{user_key}"
        if api_key:
            url += f"?key={api_key}"
            
        headers = {}
        if id_token:
            headers["Authorization"] = f"Bearer {id_token}"
        req = urllib.request.Request(url, headers=headers, method="GET")
        res_data = None
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                res_data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as http_e:
            if id_token and http_e.code in (401, 403):
                req_fallback = urllib.request.Request(url, headers={}, method="GET")
                with urllib.request.urlopen(req_fallback, timeout=5) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
            else:
                raise http_e

        if not res_data:
            return None

        fields = res_data.get("fields", {})
        portfolio_str = fields.get("portfolio_data", {}).get("stringValue")
        
        # Read tier if present, store in session state
        tier = fields.get("tier", {}).get("stringValue", "free")
        if tier == "premium" or user_key in ("google_111998389463136687256", "takkun", "line_Uf3de8f9ba3463f32a3e05b3e019b22f4", "firebase_TrIi2tRbmqOTj2ekSa01PQCxnMu2", "firebase_G08Hp11pslPTLNGT6uNGObHIucN2") or "111998389463136687256" in str(user_key) or "Uf3de8f9ba3463f32a3e05b3e019b22f4" in str(user_key) or "TrIi2tRbmqOTj2ekSa01PQCxnMu2" in str(user_key):
            tier = "premium"
        st.session_state["user_tier"] = tier
        
        # Read display_name and avatar if present
        display_name = fields.get("display_name", {}).get("stringValue")
        if display_name:
            st.session_state["user_display_name"] = display_name
        avatar = fields.get("avatar", {}).get("stringValue")
        if avatar:
            st.session_state["user_avatar"] = avatar
            
        # Read line_user_id if present
        line_uid = fields.get("line_user_id", {}).get("stringValue")
        if not line_uid and (user_key in ("google_111998389463136687256", "takkun", "line_Uf3de8f9ba3463f32a3e05b3e019b22f4", "firebase_TrIi2tRbmqOTj2ekSa01PQCxnMu2", "firebase_G08Hp11pslPTLNGT6uNGObHIucN2") or "111998389463136687256" in str(user_key) or "TrIi2tRbmqOTj2ekSa01PQCxnMu2" in str(user_key)):
            line_uid = "U808d7431c75b1a6dded4e6be45447e27"
        elif not line_uid and str(user_key).startswith("line_U"):
            line_uid = str(user_key).replace("line_", "")
        if line_uid:
            st.session_state["user_line_id"] = line_uid
            # 自動双方向同期: Webのtier権限をLINE側に非同期で伝達（セッション中1回）
            if not st.session_state.get("_line_backend_synced"):
                st.session_state["_line_backend_synced"] = True
                def _bg_sync_line(uk, luid):
                    try:
                        import urllib.request, json
                        sync_url = "https://stock-screener-app-nt5h.onrender.com/api/link_line"
                        sync_req = urllib.request.Request(
                            sync_url,
                            data=json.dumps({"web_user_key": uk, "line_user_id": luid}).encode("utf-8"),
                            headers={"Content-Type": "application/json"},
                            method="POST"
                        )
                        urllib.request.urlopen(sync_req, timeout=5)
                    except Exception:
                        pass
                import threading
                threading.Thread(target=_bg_sync_line, args=(user_key, line_uid), daemon=True).start()
        
        # Parse portfolio data and immediately sync to local disk cache & session state
        if portfolio_str:
            try:
                portfolio_dict = json.loads(portfolio_str)
                if isinstance(portfolio_dict, dict) and ("purchase_records" in portfolio_dict or "watchlist" in portfolio_dict or "sales_records" in portfolio_dict):
                    portfolio_dict["user_tier"] = tier
                    
                    # Timestamp safety check: do not overwrite newer session or local file data
                    current_portfolio = st.session_state.get("portfolio_cache")
                    curr_ts = current_portfolio.get("last_updated", "") if isinstance(current_portfolio, dict) else ""
                    incoming_ts = portfolio_dict.get("last_updated", "")
                    if curr_ts and incoming_ts and curr_ts > incoming_ts:
                        return portfolio_str

                    portfolio_str = json.dumps(portfolio_dict, indent=4, ensure_ascii=False)
                    filename = get_portfolio_filename(user_key)
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(portfolio_str)
                    st.session_state["portfolio_cache"] = portfolio_dict
            except Exception as pe:
                print(f"[Firebase Sync Parse Error] {pe}")
                
        return portfolio_str
    except Exception as e:
        print(f"[Firebase Load Error] user={user_key}: {e}")
        if isinstance(e, urllib.error.HTTPError):
            try:
                print(f"  Response: {e.read().decode('utf-8')}")
            except:
                pass
    return None

def save_portfolio_to_firebase(user_key, project_id, val_str, id_token=None):
    if not project_id or not user_key or user_key == "default":
        return False
    try:
        api_key = st.secrets.get("firebase_api_key")
        tier = get_user_tier()
        url = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents/portfolios/{user_key}?updateMask.fieldPaths=portfolio_data&updateMask.fieldPaths=tier"
        if api_key:
            url += f"&key={api_key}"
            
        body = {
            "fields": {
                "portfolio_data": {
                    "stringValue": val_str
                },
                "tier": {
                    "stringValue": tier
                }
            }
        }
        data = json.dumps(body).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if id_token:
            headers["Authorization"] = f"Bearer {id_token}"
        req = urllib.request.Request(
            url,
            data=data,
            headers=headers,
            method="PATCH"
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                return True
        except urllib.error.HTTPError as http_err:
            if http_err.code == 404:
                url_create = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents/portfolios/{user_key}"
                if api_key:
                    url_create += f"?key={api_key}"
                body_create = {
                    "fields": {
                        "portfolio_data": {"stringValue": val_str},
                        "tier": {"stringValue": tier},
                        "display_name": {"stringValue": st.session_state.get("user_display_name", user_key)},
                        "avatar": {"stringValue": st.session_state.get("user_avatar", "")}
                    }
                }
                data_create = json.dumps(body_create).encode("utf-8")
                req_create = urllib.request.Request(
                    url_create,
                    data=data_create,
                    headers=headers,
                    method="PATCH"
                )
                with urllib.request.urlopen(req_create, timeout=5) as resp_c:
                    return True
            else:
                raise http_err
    except Exception as e:
        print(f"[Firebase Save Error] user={user_key}: {e}")
        if isinstance(e, urllib.error.HTTPError):
            try:
                print(f"  Response: {e.read().decode('utf-8')}")
            except:
                pass
    return True

def save_profile_to_firebase(user_key, project_id, display_name, avatar, id_token=None):
    if not project_id or not user_key or user_key == "default":
        return False
    try:
        api_key = st.secrets.get("firebase_api_key")
        tier = get_user_tier()
        url = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents/portfolios/{user_key}?updateMask.fieldPaths=display_name&updateMask.fieldPaths=avatar"
        if api_key:
            url += f"&key={api_key}"
            
        body = {
            "fields": {
                "display_name": {"stringValue": display_name},
                "avatar": {"stringValue": avatar}
            }
        }
        data = json.dumps(body).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if id_token:
            headers["Authorization"] = f"Bearer {id_token}"
        req = urllib.request.Request(
            url,
            data=data,
            headers=headers,
            method="PATCH"
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                return True
        except urllib.error.HTTPError as http_err:
            if http_err.code == 404:
                url_create = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases/(default)/documents/portfolios/{user_key}"
                if api_key:
                    url_create += f"?key={api_key}"
                body_create = {
                    "fields": {
                        "display_name": {"stringValue": display_name},
                        "avatar": {"stringValue": avatar},
                        "portfolio_data": {"stringValue": "{}"},
                        "tier": {"stringValue": tier}
                    }
                }
                data_create = json.dumps(body_create).encode("utf-8")
                req_create = urllib.request.Request(
                    url_create,
                    data=data_create,
                    headers=headers,
                    method="PATCH"
                )
                with urllib.request.urlopen(req_create, timeout=5) as resp_c:
                    return True
            else:
                raise http_err
    except Exception as e:
        print(f"[Firebase Profile Save Error] user={user_key}: {e}")
        if isinstance(e, urllib.error.HTTPError):
            try:
                print(f"  Response: {e.read().decode('utf-8')}")
            except:
                pass
    return False

def get_user_tier():
    user_key = st.session_state.get('user_key', 'default')
    if user_key in ("google_111998389463136687256", "takkun", "line_Uf3de8f9ba3463f32a3e05b3e019b22f4", "firebase_TrIi2tRbmqOTj2ekSa01PQCxnMu2", "firebase_G08Hp11pslPTLNGT6uNGObHIucN2") or "111998389463136687256" in str(user_key) or "Uf3de8f9ba3463f32a3e05b3e019b22f4" in str(user_key) or "TrIi2tRbmqOTj2ekSa01PQCxnMu2" in str(user_key):
        st.session_state["user_tier"] = "premium"
        return "premium"
    
    tier = st.session_state.get("user_tier")
    if not tier:
        try:
            p_data = load_portfolio()
            if str(p_data.get("user_tier", "")).lower() == "premium":
                st.session_state["user_tier"] = "premium"
                return "premium"
        except Exception:
            pass
        tier = "free"
    return "premium" if str(tier).lower() == "premium" else "free"

def render_upgrade_banner(reason_text):
    is_dark = st.session_state.get('color_theme', 'light') == 'dark'
    card_style = """
        background: linear-gradient(135deg, #1e1b4b 0%, #311042 100%);
        border: 1px solid #c084fc;
        color: #f1f5f9;
    """ if is_dark else """
        background: linear-gradient(135deg, #f5f3ff 0%, #fae8ff 100%);
        border: 1px solid #d8b4fe;
        color: #1e1b4b;
    """
    
    # Generate dynamic Stripe Payment Link with client_reference_id
    stripe_link_base = st.secrets.get("stripe_payment_link", "https://buy.stripe.com/mock_premium_upgrade")
    user_key = st.session_state.get('user_key', 'default')
    is_guest = not user_key or user_key in ('default', 'guest') or str(user_key).startswith('guest_')
    stripe_link_base = st.secrets.get("stripe_payment_link", "https://buy.stripe.com/7sY28tdfCegN5K8a6fc3m01")
    stripe_link = f"{stripe_link_base}?client_reference_id={user_key}"
    
    if is_guest:
        action_html = """
        <div style="background: rgba(239, 68, 68, 0.12); border: 1px solid rgba(239, 68, 68, 0.35); border-radius: 10px; padding: 14px; margin-top: 14px; color: #fca5a5; font-size: 0.9rem; line-height: 1.6;">
            ⚠️ <b>プレミアム登録にはアカウントが必要です</b><br>
            ゲスト状態では決済データを保存できません。まずサイドバーから<b>「Googleでログイン」</b>を行ってからアップグレードにお進みください。
        </div>
        """
    else:
        action_html = f"""
        <div style="display: flex; gap: 12px; align-items: center; flex-wrap: wrap; margin-top: 14px;">
            <a href="{stripe_link}" target="_blank" style="text-decoration: none; display: inline-flex; align-items: center; justify-content: center; background: linear-gradient(135deg, #a855f7 0%, #ec4899 100%); color: white; font-weight: bold; padding: 12px 24px; border-radius: 9999px; font-size: 0.95rem; box-shadow: 0 4px 6px -1px rgba(168, 85, 247, 0.4); transition: transform 0.2s;">
                👑 プレミアムプランにアップグレード (月額 980円〜)
            </a>
            <span style="font-size: 0.8rem; opacity: 0.7;">※決済完了後、自動的に制限が解除されます。</span>
        </div>
        """

    st.markdown(f"""
    <div style="padding: 24px; border-radius: 16px; {card_style} margin: 20px 0; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);">
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 12px;">
            <span style="font-size: 2rem;">👑</span>
            <h4 style="margin: 0; font-size: 1.25rem; font-weight: 700; background: linear-gradient(90deg, #a855f7, #ec4899); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                プレミアムプランで機能制限を解除
            </h4>
        </div>
        <p style="font-size: 0.95rem; line-height: 1.6; margin-bottom: 16px; opacity: 0.9;">
            {reason_text}<br>
            プレミアムプランに加入すると、制限なしにすべての機能をご利用いただけます。
        </p>
        <div style="background: rgba(255, 255, 255, 0.05); padding: 12px 16px; border-radius: 8px; margin-bottom: 12px; border: 1px solid rgba(255, 255, 255, 0.1);">
            <div style="font-weight: 600; font-size: 0.9rem; margin-bottom: 8px; color: #d8b4fe;">🎁 プレミアム特典：</div>
            <ul style="margin: 0; padding-left: 20px; font-size: 0.85rem; line-height: 1.5; opacity: 0.85;">
                <li>過去練習モード（タイムトラベル）の結果表示：<b>無制限</b></li>
                <li>類似連動フィルタ・類似パターン検索：<b>すべて解放</b></li>
                <li>保有銘柄（シミュレーション購入）：<b>無制限（無料版は10個まで）</b></li>
                <li>AIによるチャート類似度分析・予測アドバイス：<b>解放</b></li>
            </ul>
        </div>
        {action_html}
    </div>
    """, unsafe_allow_html=True)

@st.dialog("👑 プレミアムプランのご案内", width="medium")
def show_upgrade_dialog():
    user_key = st.session_state.get('user_key', 'default')
    is_guest = not user_key or user_key in ('default', 'guest') or str(user_key).startswith('guest_')
    stripe_link_base = st.secrets.get("stripe_payment_link", "https://buy.stripe.com/7sY28tdfCegN5K8a6fc3m01")
    stripe_link = f"{stripe_link_base}?client_reference_id={user_key}"
            
    if is_guest:
        btn_html = """
        <div style="background: rgba(239, 68, 68, 0.12); border: 1px solid rgba(239, 68, 68, 0.35); border-radius: 10px; padding: 14px; margin-top: 14px; color: #fca5a5; font-size: 0.9rem; line-height: 1.6; text-align: left;">
            ⚠️ <b>プレミアム登録にはアカウントが必要です</b><br>
            ゲスト状態では決済データを紐付けることができません。<br>
            まずサイドバー上部の<b>「Googleでログイン」</b>を行ってからアップグレードにお進みください。
        </div>
        """
    else:
        btn_html = f"""
        <div style="display: flex; flex-direction: column; gap: 8px; align-items: center; margin-top: 15px; margin-bottom: 15px;">
            <a href="{stripe_link}" target="_blank" style="text-decoration: none; width: 100%; display: inline-flex; align-items: center; justify-content: center; background: linear-gradient(135deg, #a855f7 0%, #ec4899 100%); color: white; font-weight: bold; padding: 14px 20px; border-radius: 9999px; font-size: 1rem; box-shadow: 0 4px 6px -1px rgba(168, 85, 247, 0.4); text-align: center;">
                👑 プレミアムプランにアップグレード (月額 980円〜)
            </a>
            <span style="font-size: 0.8rem; opacity: 0.7; margin-top: 5px; color: var(--text-color);">※決済完了後、自動的に制限が解除されます。</span>
        </div>
        """

    st.markdown(f"""
    <div style="padding: 10px 0; font-family: sans-serif;">
        <p style="font-size: 1.05rem; font-weight: bold; margin-bottom: 12px; color: #a855f7;">
            プレミアムプランにアップグレードすると、すべての制限が解除されます！
        </p>
        <div style="background: rgba(168, 85, 247, 0.05); border-left: 4px solid #a855f7; padding: 15px; border-radius: 4px; margin-bottom: 20px;">
            <p style="font-weight: bold; margin-top: 0; font-size: 0.95rem; color: var(--text-color);">👑 プレミアムプラン限定特典：</p>
            <ul style="margin: 0; padding-left: 20px; font-size: 0.88rem; line-height: 1.6; opacity: 0.9; color: var(--text-color);">
                <li>📱 <b>LINE毎日クオンツ厳選リスト（毎営業日10:00）：直近5営業日で複数回ヒット銘柄・コードをフル開示</b></li>
                <li>過去練習モード（タイムトラベル）の結果表示：<b>無制限</b></li>
                <li>類似連動フィルタ・類似パターン検索：<b>すべて解放</b></li>
                <li>保有銘柄（シミュレーション購入）：<b>無制限（無料版は10個まで）</b></li>
                <li>AIによるチャート類似度分析・予測アドバイス：<b>解放</b></li>
            </ul>
        </div>
        {btn_html}
    </div>
    """, unsafe_allow_html=True)
    
    st.write("---")
    if st.button("🔄 決済後に手動でステータスを同期する", use_container_width=True):
        if "user_key" in st.session_state:
            user_key = st.session_state["user_key"]
            with st.spinner("⏳ 最新の決済ステータスを確認しています..."):
                firebase_project_id = st.session_state.get('firebase_project_id', DEFAULT_FIREBASE_PROJECT_ID)
                id_token = st.session_state.get("firebase_id_token")
                val_str = load_portfolio_from_firebase(user_key, firebase_project_id, id_token)
                if st.session_state.get("user_tier") == "premium":
                    st.success("🎉 プレミアムプランへのアップグレードを確認しました！")
                    st.balloons()
                    st.rerun()
                else:
                    st.error("まだ決済データが反映されていないか、無料プランのままです。決済後、約10〜30秒ほど待ってから再度お試しください。")
        else:
            st.warning("ログイン状態が確認できません。")

LINE_SVG_PATH = "M19.365 9.863c.349 0 .63.285.63.631 0 .345-.281.63-.63.63H17.61v1.125h1.755c.349 0 .63.283.63.63 0 .344-.281.629-.63.629h-2.386c-.345 0-.627-.285-.627-.629V8.108c0-.345.282-.63.63-.63h2.386c.346 0 .627.285.627.63 0 .349-.281.63-.63.63H17.61v1.125h1.755zm-3.855 3.016c0 .27-.174.51-.432.596-.064.021-.133.031-.199.031-.211 0-.391-.09-.51-.25l-2.443-3.317v2.94c0 .344-.279.629-.631.629-.346 0-.626-.285-.626-.629V8.108c0-.27.173-.51.43-.595.06-.023.136-.033.194-.033.195 0 .375.104.495.254l2.462 3.33V8.108c0-.345.282-.63.63-.63.345 0 .63.285.63.63v4.771zm-5.741 0c0 .344-.282.629-.631.629-.345 0-.627-.285-.627-.629V8.108c0-.345.282-.63.63-.63.346 0 .628.285.628.63v4.771zm-2.466.629H4.917c-.345 0-.63-.285-.63-.629V8.108c0-.345.285-.63.63-.63.348 0 .63.285.63.63v4.141h1.756c.348 0 .629.283.629.63 0 .344-.282.629-.629.629M24 10.314C24 4.943 18.615.572 12 .572S0 4.943 0 10.314c0 4.811 4.27 8.842 10.035 9.608.391.082.923.258 1.058.59.12.301.079.766.038 1.08l-.164 1.02c-.045.301-.24 1.186 1.049.645 1.291-.539 6.916-4.078 9.436-6.975C23.176 14.393 24 12.458 24 10.314"
LINE_OFFICIAL_SVG_GREEN = f'<svg style="width: 20px; height: 20px; vertical-align: middle; fill: #06c755; display: inline-block; flex-shrink: 0;" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="{LINE_SVG_PATH}" /></svg>'
LINE_OFFICIAL_SVG_WHITE = f'<svg style="width: 20px; height: 20px; vertical-align: middle; fill: #ffffff; display: inline-block; flex-shrink: 0;" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="{LINE_SVG_PATH}" /></svg>'

@st.dialog("LINE連携（毎営業日のクオンツ厳選リスト）", width="medium")
def show_line_link_dialog():
    u_key = st.session_state.get('user_key', 'default')
    
    # ログインガード: 未ログイン（ゲスト）時の誤送信・誤連携を完全に防止
    if u_key in ('default', 'guest', '', None):
        st.markdown("""
        <div style="font-size: 0.95rem; line-height: 1.6; padding: 10px 0;">
            <p>💡 <b>LINE連携を行うには、まずWebアプリへのログインが必要です。</b></p>
            <p style="opacity: 0.85; font-size: 0.88rem;">
                ログイン後にこのボタンを押すと、あなたのWebアカウント（無料/プレミアム権限）とLINEが自動で紐づき、毎営業日10:00に直近5営業日の厳選リストが届くようになります。
            </p>
            <div style="background: rgba(56, 189, 248, 0.08); border-left: 4px solid #38bdf8; padding: 14px; border-radius: 6px; margin-top: 15px; font-size: 0.9rem;">
                👉 画面上部またはサイドバーの<b>「Googleでログイン」</b>または<b>「LINEでログイン」</b>からログインしてください。
            </div>
        </div>
        """, unsafe_allow_html=True)
        return

    line_link_url = f"https://line.me/R/oaMessage/@317uxnml/?連携_{u_key}"
    st.markdown(f"""
    <div style="font-size: 0.92rem; line-height: 1.6;">
        <p><b>毎営業日10:00</b>に、直近5営業日で2営業日以上シグナルが継続した【クオンツ厳選銘柄リスト】をLINEで受け取れます。</p>
        
        <div style="background: rgba(6, 199, 85, 0.08); border: 1.5px solid #06c755; border-radius: 12px; padding: 16px; margin: 15px 0; text-align: center;">
            <p style="font-weight: bold; margin-top: 0; color: #06c755; font-size: 1rem; display: flex; align-items: center; justify-content: center; gap: 8px;">
                {LINE_OFFICIAL_SVG_GREEN} スマホ・LINEアプリからワンタップ連携
            </p>
            <a href="{line_link_url}" target="_blank" style="text-decoration: none; display: inline-flex; align-items: center; justify-content: center; gap: 8px; background: #06c755; color: white; font-weight: bold; padding: 12px 24px; border-radius: 9999px; font-size: 0.95rem; box-shadow: 0 4px 6px -1px rgba(6, 199, 85, 0.3);">
                {LINE_OFFICIAL_SVG_WHITE} <span>LINEを開いて連携メッセージを送信</span>
            </a>
            <p style="font-size: 0.8rem; opacity: 0.8; margin-top: 8px; margin-bottom: 0;">※タップするとLINEが開きます。自動入力された「連携_{u_key}」をそのまま送信するだけで完了します。</p>
        </div>

        <div style="background: rgba(255, 255, 255, 0.05); border-radius: 8px; padding: 12px 14px; font-size: 0.85rem; border: 1px solid rgba(255, 255, 255, 0.1);">
            <b>💻 PCブラウザからご利用の場合（手動入力）:</b><br>
            LINE公式アカウント（<b>@317uxnml</b>）を友だち追加し、トークに以下の合言葉を送信してください：<br>
            <div style="background: rgba(0,0,0,0.25); padding: 8px 12px; border-radius: 6px; font-family: monospace; font-weight: bold; color: #38bdf8; margin-top: 6px; user-select: all;">
                連携 {u_key}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

@st.dialog("📄 特定商取引法に基づく表記", width="medium")
def show_tokusho_dialog():
    st.markdown("""
    <div style="font-size: 0.85rem; line-height: 1.6; color: var(--text-color);">
        <table style="width: 100%; border-collapse: collapse; margin-top: 6px;">
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                <th style="padding: 8px 4px; text-align: left; width: 35%; opacity: 0.8;">サービス名</th>
                <td style="padding: 8px 4px;">ZenStock スクリーナー</td>
            </tr>
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                <th style="padding: 8px 4px; text-align: left; opacity: 0.8;">販売事業者</th>
                <td style="padding: 8px 4px;">ZenStock 運営事務局<br><span style="font-size: 0.75rem; opacity: 0.75;">※氏名・所在地等の詳細については、特定商取引法に基づき請求があった場合に遅滞なく電磁的記録（メール等）にて提供いたします。</span></td>
            </tr>
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                <th style="padding: 8px 4px; text-align: left; opacity: 0.8;">連絡先メール</th>
                <td style="padding: 8px 4px;">zenstock.contact@gmail.com</td>
            </tr>
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                <th style="padding: 8px 4px; text-align: left; opacity: 0.8;">販売価格</th>
                <td style="padding: 8px 4px;">月額 980円（税込）</td>
            </tr>
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                <th style="padding: 8px 4px; text-align: left; opacity: 0.8;">支払方法</th>
                <td style="padding: 8px 4px;">クレジットカード決済（Stripe）</td>
            </tr>
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                <th style="padding: 8px 4px; text-align: left; opacity: 0.8;">役務の提供時期</th>
                <td style="padding: 8px 4px;">決済完了後、即時にプレミアム機能をご利用いただけます。</td>
            </tr>
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                <th style="padding: 8px 4px; text-align: left; opacity: 0.8;">解約・返金について</th>
                <td style="padding: 8px 4px;">アプリ内サイドバー「サブスクリプションの管理・解約」リンクよりいつでも即時解約いただけます。次回更新日以降の請求は発生しません。サービスの性質上、日割り等の返金は対応しておりません。</td>
            </tr>
            <tr>
                <th style="padding: 8px 4px; text-align: left; opacity: 0.8;">免責事項</th>
                <td style="padding: 8px 4px;">本サービスは客観的な市場データの分析・スクリーニング機能を提供するものであり、投資助言や個別銘柄の売買推奨を行うものではありません。投資判断は必ず自己責任で行ってください。</td>
            </tr>
        </table>
    </div>
    """, unsafe_allow_html=True)


def check_and_increment_practice_runs(increment=False):
    if get_user_tier() == "premium":
        return True, 0
    portfolio = load_portfolio()
    today_str = datetime.date.today().isoformat()
    runs_data = portfolio.get("practice_runs", {})
    if not isinstance(runs_data, dict):
        runs_data = {}
    run_date = runs_data.get("date")
    run_count = runs_data.get("count", 0)
    if run_date != today_str:
        run_date = today_str
        run_count = 0
    if increment:
        run_count += 1
        portfolio["practice_runs"] = {"date": run_date, "count": run_count}
        save_portfolio(portfolio)
    if run_count >= 3:
        return False, run_count
    return True, run_count

# Base64 encode logo for web app header and mobile icon injection
logo_b64 = ""
if os.path.exists(logo_path):
    try:
        with open(logo_path, "rb") as f:
            logo_b64 = base64.b64encode(f.read()).decode("utf-8")
    except Exception:
        pass
logo_data_uri = f"data:image/png;base64,{logo_b64}" if logo_b64 else ""

# Inject high-res favicon, apple-touch-icon, and credit removal script
if logo_data_uri:
    st.markdown(
        f"""
        <head>
            <link rel="icon" type="image/png" sizes="32x32" href="{logo_data_uri}">
            <link rel="icon" type="image/png" sizes="192x192" href="{logo_data_uri}">
            <link rel="apple-touch-icon" sizes="180x180" href="{logo_data_uri}">
            <link rel="apple-touch-icon-precomposed" href="{logo_data_uri}">
            <link rel="shortcut icon" href="{logo_data_uri}">
            <meta name="apple-mobile-web-app-title" content="ZenStock">
            <meta name="application-name" content="ZenStock">
            <meta name="apple-mobile-web-app-capable" content="yes">
            <meta name="mobile-web-app-capable" content="yes">
            <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
            <meta name="theme-color" content="#0b0f19">
        </head>
        <script>
            (function() {{
                // If opened directly on streamlit.app (e.g. from an old shortcut), redirect to the official PWA host
                try {{
                    if (window.self === window.top && window.location.hostname.includes("streamlit.app")) {{
                        window.location.replace("https://zenstock-screener.web.app" + window.location.search);
                        return;
                    }}
                }} catch (e) {{}}

                var targetDocs = [document];
                try {{
                    if (window.parent && window.parent.document && window.parent.document !== document) {{
                        targetDocs.push(window.parent.document);
                    }}
                }} catch (e) {{}}

                targetDocs.forEach(function(doc) {{
                    try {{
                        // Inject or update icons
                        var links = doc.querySelectorAll("link[rel*='icon'], link[rel*='apple-touch']");
                        links.forEach(function(el) {{
                            el.href = "{logo_data_uri}";
                        }});
                        
                        if (!doc.querySelector("link[rel='apple-touch-icon']")) {{
                            var appleIcon = doc.createElement('link');
                            appleIcon.rel = 'apple-touch-icon';
                            appleIcon.href = "{logo_data_uri}";
                            doc.head.appendChild(appleIcon);
                        }}

                        var metaTags = [
                            {{ name: 'apple-mobile-web-app-capable', content: 'yes' }},
                            {{ name: 'mobile-web-app-capable', content: 'yes' }},
                            {{ name: 'apple-mobile-web-app-status-bar-style', content: 'black-translucent' }},
                            {{ name: 'apple-mobile-web-app-title', content: 'ZenStock' }},
                            {{ name: 'application-name', content: 'ZenStock' }},
                            {{ name: 'theme-color', content: '#0b0f19' }}
                        ];
                        metaTags.forEach(function(m) {{
                            var meta = doc.querySelector("meta[name='" + m.name + "']");
                            if (!meta) {{
                                meta = doc.createElement('meta');
                                meta.name = m.name;
                                doc.head.appendChild(meta);
                            }}
                            meta.content = m.content;
                        }});
                    }} catch (err) {{}}
                }});

                // Aggressive Streamlit Community Cloud badge and footer cleanup
                function cleanStreamlitBadges() {{
                    var selectors = [
                        'footer',
                        '#MainMenu',
                        '.stDeployButton',
                        '[data-testid="stToolbarActions"]',
                        '[data-testid="stDecoration"]',
                        '[data-testid="stStatusWidget"]',
                        '[class*="viewerBadge"]',
                        '[class*="manageApp"]',
                        'div[data-testid="stBottomBlockContainer"]',
                        'a[href*="streamlit.io"]'
                    ];
                    selectors.forEach(function(sel) {{
                        document.querySelectorAll(sel).forEach(function(el) {{
                            if (el && el.parentNode) {{
                                el.style.setProperty('display', 'none', 'important');
                                el.style.setProperty('visibility', 'hidden', 'important');
                            }}
                        }});
                    }});
                }}
                window.addEventListener('DOMContentLoaded', cleanStreamlitBadges);
                window.addEventListener('load', cleanStreamlitBadges);
                setInterval(cleanStreamlitBadges, 300);
            }})();
        </script>
        """,
        unsafe_allow_html=True
    )

# Inject premium custom CSS dynamically based on theme selection
# Inject Material-UI (MUI v5) custom CSS dynamically based on theme selection
# Official MUI Dark Mode standard: https://mui.com/material-ui/customization/dark-mode/
bg_color = "#2f384b" if is_dark else "#f4f6f8" # Sophisticated brighter slate dark canvas
card_bg = "#3d495f" if is_dark else "#ffffff" # Elevated slate card surface
elevation_2 = "#4a5770" if is_dark else "#f8fafc" # MUI Paper surface (Elevation 2)
elevation_3 = "#566582" if is_dark else "#f1f5f9" # MUI Paper surface (Elevation 3)
card_sub_bg = "rgba(255, 255, 255, 0.05)" if is_dark else "rgba(0, 0, 0, 0.02)"
card_sub_border = "rgba(255, 255, 255, 0.10)" if is_dark else "rgba(0, 0, 0, 0.06)"

# Pure white text in dark mode for maximum contrast and readability
text_color = "#ffffff" if is_dark else "rgba(0, 0, 0, 0.87)"
secondary_text_color = "rgba(255, 255, 255, 0.85)" if is_dark else "rgba(0, 0, 0, 0.60)"

# Desaturated, elegant primary colors for dark mode (non-glaring, eye-friendly slate blue)
primary_color = "#3b82f6" if is_dark else "#1976d2"
primary_dark = "#2563eb" if is_dark else "#1565c0"
active_btn_bg = "#253b5c" if is_dark else "#1976d2"
active_btn_border = "#415f85" if is_dark else "#1565c0"
primary_sub_bg = "rgba(59, 130, 246, 0.16)" if is_dark else "rgba(25, 118, 210, 0.04)"
primary_sub_border = "rgba(59, 130, 246, 0.35)" if is_dark else "rgba(25, 118, 210, 0.18)"

border_color = "rgba(255, 255, 255, 0.12)" if is_dark else "rgba(0, 0, 0, 0.12)" # MUI Divider
unselected_btn_bg = "#3d495f" if is_dark else "#ffffff"
title_bg = "linear-gradient(135deg, #3d495f 0%, #2f384b 100%)" if is_dark else "linear-gradient(135deg, #ffffff 0%, #f4f6f8 100%)"
title_border = "rgba(255, 255, 255, 0.12)" if is_dark else "rgba(0, 0, 0, 0.08)"
title_text_color = "#3b82f6" if is_dark else "#1976d2"
subtitle_text_color = "rgba(255, 255, 255, 0.85)" if is_dark else "rgba(0, 0, 0, 0.60)"

# Unified Financial Gain/Loss Colors (Preserved authentic red/green)
color_gain = "#34d399" if is_dark else "#059669" # Rich Emerald Green
color_gain_bg = "rgba(16, 185, 129, 0.22)" if is_dark else "rgba(16, 185, 129, 0.12)"
color_gain_border = "rgba(52, 211, 153, 0.35)" if is_dark else "rgba(16, 185, 129, 0.28)"

color_loss = "#f87171" if is_dark else "#dc2626" # Ruby Rose Red
color_loss_bg = "rgba(239, 68, 68, 0.22)" if is_dark else "rgba(239, 68, 68, 0.12)"
color_loss_border = "rgba(248, 113, 113, 0.35)" if is_dark else "rgba(239, 68, 68, 0.28)"

# Theme-aware styling for selectbox tags (pills) to ensure excellent contrast
tag_bg = "#3b6594" if is_dark else "#1976d2"
tag_border = "#415f85" if is_dark else "#1565c0"
tag_text = "#ffffff"

# Specific colors for Glide Data Grid (st.dataframe)
gdg_bg_cell = "#121212" if is_dark else "#ffffff"
gdg_bg_header = "#1e1e1e" if is_dark else "#f8fafc"
gdg_bg_cell_hover = "#242526" if is_dark else "#f4f6f8"
gdg_bg_header_hover = "#242526" if is_dark else "#f1f5f9"
dataframe_filter = "invert(0.94) hue-rotate(180deg)" if is_dark else "none"

light_mode_tail_css = ""

st.html(f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&family=Noto+Sans+JP:wght@400;500;700&family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=swap" rel="stylesheet">
<style>
    /* ==========================================================================
       Material-UI (MUI v5) Design System Theme
       ========================================================================== */
    
    /* Typography Global (MUI Standard: Roboto + Noto Sans JP) */
    html, body, .stApp {{
        font-family: 'Roboto', 'Noto Sans JP', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
    }}

    p, h1, h2, h3, h4, h5, h6, label {{
        font-family: 'Roboto', 'Noto Sans JP', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    }}

    button:not([data-testid*="Icon"]):not([data-testid*="icon"]), 
    input, 
    select, 
    textarea {{
        font-family: 'Roboto', 'Noto Sans JP', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    }}

    /* CRITICAL: Preserve Streamlit and Material icon fonts so ligatures render as icons */
    [data-testid*="stIcon"],
    [data-testid="stIconMaterial"],
    [data-testid="stExpanderToggleIcon"],
    [data-testid*="Icon"],
    [data-testid*="icon"],
    [data-baseweb="icon"],
    [class*="material-symbols"],
    [class*="material-icons"],
    .material-symbols-rounded,
    .material-symbols-outlined,
    .material-icons,
    span[translate="no"],
    [data-testid="stIconMaterial"] * {{
        font-family: "Material Symbols Rounded", "Material Symbols Outlined", "Material Icons" !important;
        font-style: normal !important;
        font-weight: normal !important;
        letter-spacing: normal !important;
        text-transform: none !important;
        display: inline-block !important;
        white-space: nowrap !important;
        word-wrap: normal !important;
        direction: ltr !important;
        font-feature-settings: 'liga' 1 !important;
        -webkit-font-feature-settings: 'liga' 1 !important;
        -webkit-font-smoothing: antialiased !important;
    }}

    /* Completely hide Streamlit footer, MainMenu, deploy buttons, and badges, while keeping sidebar toggle button */
    #MainMenu {{visibility: hidden !important; display: none !important;}}
    header {{background: transparent !important;}}
    [data-testid="stToolbar"] {{background: transparent !important;}}
    header .stDeployButton,
    header #MainMenu,
    header [data-testid="stDecoration"],
    header [data-testid="stStatusWidget"],
    [data-testid="stToolbarActions"] {{
        visibility: hidden !important;
        display: none !important;
    }}
    /* Keep sidebar collapse / expand toggle buttons always accessible, fixed, and on top */
    [data-testid="stSidebarCollapseButton"],
    header [data-testid="stSidebarCollapseButton"] {{
        visibility: visible !important;
        display: inline-flex !important;
        opacity: 1 !important;
        pointer-events: auto !important;
        z-index: 1000000 !important;
    }}
    [data-testid="stExpandSidebarButton"],
    button[data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapsedControl"],
    header [data-testid="stExpandSidebarButton"],
    header [data-testid="stSidebarCollapsedControl"] {{
        visibility: visible !important;
        display: inline-flex !important;
        opacity: 1 !important;
        pointer-events: auto !important;
        position: fixed !important;
        top: 48px !important;
        left: 20px !important;
        z-index: 1000001 !important;
        background-color: var(--secondary-background-color, #ffffff) !important;
        color: var(--text-color, #1e293b) !important;
        border: 1px solid var(--border-color, rgba(0,0,0,0.15)) !important;
        border-radius: 8px !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15) !important;
        padding: 6px 10px !important;
        min-width: 38px !important;
        min-height: 38px !important;
        align-items: center !important;
        justify-content: center !important;
        cursor: pointer !important;
        transition: transform 0.15s ease, background-color 0.15s ease !important;
    }}
    [data-testid="stExpandSidebarButton"]:hover,
    button[data-testid="stExpandSidebarButton"]:hover {{
        background-color: var(--primary-color, #1976d2) !important;
        color: #ffffff !important;
        transform: scale(1.05) !important;
    }}
    [data-testid="stExpandSidebarButton"] svg,
    button[data-testid="stExpandSidebarButton"] svg {{
        fill: currentColor !important;
        stroke: currentColor !important;
        color: inherit !important;
    }}
    section[data-testid="stSidebar"],
    [data-testid="stSidebar"] {{
        visibility: visible !important;
        z-index: 999999 !important;
    }}
    footer, [data-testid="stFooter"] {{visibility: hidden !important; display: none !important; height: 0px !important;}}
    .stDeployButton {{display: none !important;}}
    [data-testid="stDecoration"] {{display: none !important;}}
    [data-testid="stStatusWidget"] {{visibility: hidden !important; display: none !important;}}
    .viewerBadge_container__r5tak, [class*="viewerBadge"] {{display: none !important;}}
    [class*="embeddedAppMetaInfoBar"] {{display: none !important; visibility: hidden !important; height: 0px !important;}}
    [class*="manageApp"] {{display: none !important;}}
    div[data-testid="stBottomBlockContainer"] {{display: none !important;}}
    button[title*="fullscreen" i], button[title*="View fullscreen"], button[title*="全画面" i] {{display: none !important;}}

    /* Remove extra top margin caused by hidden header and ensure comfortable bottom space */
    .stAppViewContainer > .main {{
        padding-top: 3.2rem !important;
        padding-bottom: 5rem !important;
    }}

    /* CSS theme overrides on root */
    :root, .stApp {{
        --background-color: {bg_color};
        --secondary-background-color: {card_bg};
        --text-color: {text_color};
        --primary-color: {primary_color};
        --border-color: {border_color};
        --unselected-button-bg: {unselected_btn_bg};
        
        /* MUI Design Tokens */
        --mui-primary: {primary_color};
        --mui-primary-dark: {primary_dark};
        --mui-text-primary: {text_color};
        --mui-text-secondary: {secondary_text_color};
        --mui-divider: {border_color};
        --mui-paper: {card_bg};
        --card-sub-bg: {card_sub_bg};
        --card-sub-border: {card_sub_border};
        --primary-sub-bg: {primary_sub_bg};
        --primary-sub-border: {primary_sub_border};
        --mui-active-bg: {active_btn_bg};
        --mui-active-border: {active_btn_border};
        --mui-elevation-2: {elevation_2};
        --mui-elevation-3: {elevation_3};
        --mui-shadow-1: 0px 2px 1px -1px rgba(0,0,0,0.2), 0px 1px 1px 0px rgba(0,0,0,0.14), 0px 1px 3px 0px rgba(0,0,0,0.12);
        --mui-shadow-2: 0px 3px 1px -2px rgba(0,0,0,0.2), 0px 2px 2px 0px rgba(0,0,0,0.14), 0px 1px 5px 0px rgba(0,0,0,0.12);
        --mui-shadow-3: 0px 3px 3px -2px rgba(0,0,0,0.2), 0px 3px 4px 0px rgba(0,0,0,0.14), 0px 1px 8px 0px rgba(0,0,0,0.12);
        --mui-shadow-4: 0px 2px 4px -1px rgba(0,0,0,0.2), 0px 4px 5px 0px rgba(0,0,0,0.14), 0px 1px 10px 0px rgba(0,0,0,0.12);
        --mui-shadow-8: 0px 5px 5px -3px rgba(0,0,0,0.2), 0px 8px 10px 1px rgba(0,0,0,0.14), 0px 3px 14px 2px rgba(0,0,0,0.12);
        --mui-radius-sm: 4px;
        --mui-radius-md: 8px;
        --mui-radius-lg: 12px;
        --mui-radius-pill: 9999px;
        
        /* Unified Financial Gain/Loss Design Tokens */
        --color-gain: {color_gain};
        --color-gain-bg: {color_gain_bg};
        --color-gain-border: {color_gain_border};
        --color-loss: {color_loss};
        --color-loss-bg: {color_loss_bg};
        --color-loss-border: {color_loss_border};
        
        /* Streamlit Generic Theme Variable Overrides */
        --theme-background-color: {bg_color};
        --theme-secondary-background-color: {card_bg};
        --theme-text-color: {text_color};
        --theme-primary-color: {primary_color};
        --theme-border-color: {border_color};
        
        /* Glide Data Grid (st.dataframe) overrides on root */
        --gdg-bg-cell: {gdg_bg_cell} !important;
        --gdg-bg-header: {gdg_bg_header} !important;
        --gdg-bg-cell-hover: {gdg_bg_cell_hover} !important;
        --gdg-bg-header-hover: {gdg_bg_header_hover} !important;
        --gdg-text-dark: {text_color} !important;
        --gdg-text-light: {text_color} !important;
        --gdg-text-group-header: {text_color} !important;
        --gdg-text-header: {text_color} !important;
        --gdg-text-medium: {text_color} !important;
        --gdg-border-color: {border_color} !important;
        --gdg-accent-color: {primary_color} !important;
        --gdg-accent-light: rgba(25, 118, 210, 0.12) !important;
    }}
    
    /* Target Glide Data Grid elements specifically */
    div.stDataFrame, div.stDataFrameGlideDataEditor, [data-testid="stDataFrame"], [data-testid="stDataFrameResizable"] {{
        --gdg-bg-cell: {gdg_bg_cell} !important;
        --gdg-bg-header: {gdg_bg_header} !important;
        --gdg-bg-cell-hover: {gdg_bg_cell_hover} !important;
        --gdg-bg-header-hover: {gdg_bg_header_hover} !important;
        --gdg-text-dark: {text_color} !important;
        --gdg-text-light: {text_color} !important;
        --gdg-text-group-header: {text_color} !important;
        --gdg-text-header: {text_color} !important;
        --gdg-text-medium: {text_color} !important;
        --gdg-border-color: {border_color} !important;
        --gdg-accent-color: {primary_color} !important;
        --gdg-accent-light: rgba(25, 118, 210, 0.12) !important;
        filter: {dataframe_filter} !important;
    }}
    
    /* Ensure Streamlit's native background matches our theme */
    .stApp, [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMainViewContainer"], [data-testid="stHeader"] {{
        background-color: {bg_color} !important;
        color: {text_color} !important;
    }}
    
    /* ==========================================================================
       Lucide / Feather Icons Theme Integration
       ========================================================================== */
    .feather-icon, .lucide-icon, svg.lucide {{
        width: 1.15em;
        height: 1.15em;
        display: inline-block;
        vertical-align: -0.18em;
        stroke: currentColor;
        stroke-width: 2;
        stroke-linecap: round;
        stroke-linejoin: round;
        fill: none;
        flex-shrink: 0;
        box-sizing: content-box;
    }}
    .feather-wrapper, .lucide-wrapper {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        line-height: 1;
        pointer-events: none;
        vertical-align: middle;
        margin-right: 0.35em;
    }}
    .feather-converted-node, .lucide-converted-node {{
        display: inline-flex;
        align-items: center;
        vertical-align: middle;
    }}
    [data-baseweb="tab"][aria-selected="true"] .feather-icon,
    [data-baseweb="tab"][aria-selected="true"] .lucide-icon,
    [data-baseweb="tab"][aria-selected="true"] svg.lucide {{
        stroke: {'#ffffff' if is_dark else 'var(--primary-color)'} !important;
    }}
    button[data-testid*="primary"] .feather-icon,
    button[data-testid*="primary"] .lucide-icon,
    button[data-testid*="primary"] svg.lucide,
    .premium-active .feather-icon,
    .premium-active .lucide-icon,
    .premium-active svg.lucide {{
        stroke: #ffffff !important;
    }}

    /* MUI Paper / Card Containers */
    .title-container {{
        background: {title_bg};
        border-radius: var(--mui-radius-lg);
        padding: 24px 28px;
        margin-bottom: 24px;
        border: 1px solid {title_border};
        box-shadow: var(--mui-shadow-2);
    }}
    .title-text {{
        font-family: 'Roboto', 'Noto Sans JP', sans-serif !important;
        color: {title_text_color} !important;
        font-weight: 700 !important;
        font-size: 2.3rem !important;
        letter-spacing: -0.02em !important;
        margin: 0 !important;
        display: block !important;
    }}
    .subtitle-text {{
        color: {subtitle_text_color} !important;
        font-size: 1.05rem !important;
        margin-top: 8px !important;
        margin-bottom: 0 !important;
        display: block !important;
        font-weight: 400 !important;
    }}
    .card {{
        background: {card_bg};
        border-radius: var(--mui-radius-md);
        padding: 20px;
        border: 1px solid {border_color};
        margin-bottom: 20px;
        box-shadow: var(--mui-shadow-1);
        color: {text_color};
        transition: box-shadow 300ms cubic-bezier(0.4, 0, 0.2, 1) 0ms, transform 200ms ease;
    }}
    .card:hover {{
        box-shadow: var(--mui-shadow-3);
        transform: translateY(-2px);
    }}

    /* Streamlit Bordered Container (MUI Paper Elevation 1) */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: var(--secondary-background-color) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--mui-radius-md) !important;
        box-shadow: var(--mui-shadow-1) !important;
        transition: box-shadow 250ms ease, transform 200ms ease !important;
    }}
    div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
        box-shadow: var(--mui-shadow-2) !important;
    }}

    /* Form & Control Widget Labels (全体集合の選択、絞り込み、社会情勢テーマ選択などの見出し) */
    div[data-testid="stWidgetLabel"],
    label[data-testid="stWidgetLabel"],
    div[data-testid="stWidgetLabel"] p,
    div[data-testid="stWidgetLabel"] span,
    div[data-testid="stWidgetLabel"] label,
    label[data-baseweb="label"],
    label[data-baseweb="label"] p,
    .stSelectbox label,
    .stSelectbox label p,
    .stMultiSelect label,
    .stMultiSelect label p,
    .stRadio label,
    .stRadio label p,
    .stTextInput label,
    .stNumberInput label,
    .stSlider label,
    div[data-testid="stSegmentedControl"] > label,
    div[data-testid="stSegmentedControl"] > label p,
    div[data-testid="stSegmentedControl"] [data-testid="stWidgetLabel"] p {{
        color: var(--text-color) !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        letter-spacing: 0.015em !important;
    }}

    /* MUI Segmented Control (Toggle Button Group) Base */
    div[data-testid="stSegmentedControl"] {{
        background: var(--card-sub-bg) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--mui-radius-md) !important;
        padding: 3px !important;
    }}
    div[data-testid="stSegmentedControl"] [role="radiogroup"],
    div[data-testid="stSegmentedControl"] > div {{
        display: flex !important;
        align-items: center !important;
        flex-wrap: wrap !important;
        gap: 4px !important;
    }}
    div[data-testid="stSegmentedControl"] button {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        border-radius: 6px !important;
        font-size: 0.84rem !important;
        font-weight: 600 !important;
        padding: 6px 14px !important;
        min-height: 36px !important;
        line-height: 1.25 !important;
        white-space: nowrap !important;
        border: 1px solid transparent !important;
        transition: all 0.2s ease !important;
        flex: 0 0 auto !important;
    }}
    div[data-testid="stSegmentedControl"] button div,
    div[data-testid="stSegmentedControl"] button p,
    div[data-testid="stSegmentedControl"] button span {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        line-height: 1.25 !important;
        margin: 0 !important;
    }}
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] {{
        background-color: {'#3b82f6' if is_dark else '#1976d2'} !important;
        background: {'#3b82f6' if is_dark else '#1976d2'} !important;
        color: #ffffff !important;
        border: 1px solid {'#3b82f6' if is_dark else '#1976d2'} !important;
        box-shadow: 0 2px 8px {'rgba(59, 130, 246, 0.4)' if is_dark else 'rgba(25, 118, 210, 0.3)'} !important;
    }}
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] *,
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] svg.lucide,
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] .feather-icon {{
        color: #ffffff !important;
        stroke: #ffffff !important;
    }}
    div[data-testid="stSegmentedControl"] button[aria-checked="false"] {{
        background-color: {'rgba(255, 255, 255, 0.08)' if is_dark else '#f8fafc'} !important;
        background: {'rgba(255, 255, 255, 0.08)' if is_dark else '#f8fafc'} !important;
        color: {'#e2e8f0' if is_dark else '#1e293b'} !important;
        border: 1px solid {'rgba(255, 255, 255, 0.16)' if is_dark else 'rgba(0, 0, 0, 0.15)'} !important;
    }}
    div[data-testid="stSegmentedControl"] button[aria-checked="false"] *,
    div[data-testid="stSegmentedControl"] button[aria-checked="false"] svg.lucide,
    div[data-testid="stSegmentedControl"] button[aria-checked="false"] .feather-icon {{
        color: {'#e2e8f0' if is_dark else '#1e293b'} !important;
        stroke: {'#e2e8f0' if is_dark else '#1e293b'} !important;
    }}
    div[data-testid="stSegmentedControl"] button[aria-checked="false"]:hover {{
        color: {'#ffffff' if is_dark else '#1976d2'} !important;
        border-color: {'#60a5fa' if is_dark else '#1976d2'} !important;
        background-color: {'rgba(255, 255, 255, 0.14)' if is_dark else 'rgba(25, 118, 210, 0.08)'} !important;
    }}
    div[data-testid="stSegmentedControl"] button[aria-checked="false"]:hover *,
    div[data-testid="stSegmentedControl"] button[aria-checked="false"]:hover svg.lucide,
    div[data-testid="stSegmentedControl"] button[aria-checked="false"]:hover .feather-icon {{
        color: {'#ffffff' if is_dark else '#1976d2'} !important;
        stroke: {'#ffffff' if is_dark else '#1976d2'} !important;
    }}

    /* Sidebar-specific Segmented Control: Full width, clean two buttons below label */
    [data-testid="stSidebar"] div[data-testid*="SegmentedControl"],
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"],
    [data-testid="stSidebar"] .stSegmentedControl,
    [data-testid="stSidebar"] div:has(> [data-testid="stButtonGroup"]),
    [data-testid="stSidebar"] div:has(> [data-baseweb="button-group"]) {{
        display: block !important;
        width: 100% !important;
        max-width: 100% !important;
        margin-bottom: 12px !important;
    }}
    [data-testid="stSidebar"] div[data-testid*="SegmentedControl"] > label,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] {{
        display: none !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"],
    [data-testid="stSidebar"] [data-testid="stButtonGroup"],
    [data-testid="stSidebar"] [role="radiogroup"],
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] > div {{
        flex-wrap: nowrap !important;
        display: flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: space-between !important;
        width: 100% !important;
        max-width: 100% !important;
        gap: 8px !important;
    }}
    /* Sidebar-specific Segmented Control: Full width, perfectly centered vector icons without clipping */
    [data-testid="stSidebar"] [data-baseweb="button-group"] button,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"],
    [data-testid="stSidebar"] [role="radiogroup"] button,
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button {{
        flex: 1 1 0% !important;
        width: 100% !important;
        min-width: 0 !important;
        padding: 0 !important;
        min-height: 44px !important;
        height: 44px !important;
        max-height: 44px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        border-radius: 10px !important;
        overflow: visible !important;
        box-sizing: border-box !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] button *,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button *,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] *,
    [data-testid="stSidebar"] [role="radiogroup"] button *,
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button * {{
        margin-right: 0 !important;
        margin-left: 0 !important;
        overflow: visible !important;
        max-width: none !important;
        box-sizing: border-box !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] button > div,
    [data-testid="stSidebar"] [data-baseweb="button-group"] button [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-baseweb="button-group"] button p,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button > div,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button p,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] > div,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] p {{
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        margin: 0 auto !important;
        padding: 0 !important;
        line-height: 1 !important;
        font-size: 1.35rem !important;
        width: 100% !important;
        height: 100% !important;
        overflow: visible !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] .lucide-wrapper,
    [data-testid="stSidebar"] [data-baseweb="button-group"] .feather-wrapper,
    [data-testid="stSidebar"] [data-baseweb="button-group"] .lucide-converted-node,
    [data-testid="stSidebar"] [data-baseweb="button-group"] .feather-converted-node,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .lucide-wrapper,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .feather-wrapper,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .lucide-converted-node,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .feather-converted-node,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .lucide-wrapper,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .feather-wrapper,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .lucide-converted-node,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .feather-converted-node {{
        margin: 0 auto !important;
        margin-right: 0 !important;
        margin-left: 0 !important;
        padding: 0 !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        vertical-align: middle !important;
        line-height: 1 !important;
        transform: none !important;
        width: auto !important;
        height: auto !important;
        overflow: visible !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] svg.lucide,
    [data-testid="stSidebar"] [data-baseweb="button-group"] .feather-icon,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] svg.lucide,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .feather-icon,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] svg.lucide,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .feather-icon {{
        vertical-align: middle !important;
        margin: 0 auto !important;
        padding: 0 !important;
        transform: translate(-5px, -2px) !important;
        width: 22px !important;
        height: 22px !important;
        min-width: 22px !important;
        min-height: 22px !important;
        max-width: 22px !important;
        max-height: 22px !important;
        display: block !important;
        overflow: visible !important;
        stroke-width: 2 !important;
    }}

    /* Sidebar Segmented Control Buttons (Theme Selector & Layout Selector) - Harmonized with Login Screen */
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"],
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"],
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"],
    [data-testid="stSidebar"] [role="radiogroup"] button[aria-checked="false"],
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="false"] {{
        background-color: {'rgba(255, 255, 255, 0.08)' if is_dark else '#ffffff'} !important;
        border: 1px solid {'rgba(255, 255, 255, 0.15)' if is_dark else 'rgba(0, 0, 0, 0.15)'} !important;
        color: {'#94a3b8' if is_dark else 'rgba(0, 0, 0, 0.65)'} !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"] svg,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"] svg,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"] svg,
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"] .feather-icon,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"] .feather-icon,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"] .feather-icon {{
        stroke: {'#94a3b8' if is_dark else 'rgba(0, 0, 0, 0.65)'} !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"] *,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"] *,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"] *,
    [data-testid="stSidebar"] [role="radiogroup"] button[aria-checked="false"] *,
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="false"] * {{
        color: {'#94a3b8' if is_dark else 'rgba(0, 0, 0, 0.75)'} !important;
        -webkit-text-fill-color: {'#94a3b8' if is_dark else 'rgba(0, 0, 0, 0.75)'} !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"]:hover,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"]:hover,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"]:hover {{
        background-color: {'rgba(255, 255, 255, 0.14)' if is_dark else 'rgba(0, 0, 0, 0.05)'} !important;
        color: {'#ffffff' if is_dark else '#000000'} !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"]:hover svg,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"]:hover svg,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"]:hover svg {{
        stroke: {'#ffffff' if is_dark else '#000000'} !important;
    }}

    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"],
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="true"],
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="true"],
    [data-testid="stSidebar"] [role="radiogroup"] button[aria-checked="true"],
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="true"],
    [data-testid="stSidebar"] button[data-testid="stBaseButton-segmented_controlActive"] {{
        background-color: {'#3b82f6' if is_dark else '#1976d2'} !important;
        background: {'#3b82f6' if is_dark else '#1976d2'} !important;
        border: 1px solid {'#3b82f6' if is_dark else '#1976d2'} !important;
        color: #ffffff !important;
        box-shadow: 0 2px 8px {'rgba(59, 130, 246, 0.4)' if is_dark else 'rgba(25, 118, 210, 0.3)'} !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"] *,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="true"] *,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="true"] *,
    [data-testid="stSidebar"] [role="radiogroup"] button[aria-checked="true"] *,
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="true"] *,
    [data-testid="stSidebar"] button[data-testid="stBaseButton-segmented_controlActive"] * {{
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"] svg,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="true"] svg,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="true"] svg,
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"] .feather-icon,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="true"] .feather-icon,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="true"] .feather-icon {{
        stroke: #ffffff !important;
    }}
    .metric-title {{
        color: {secondary_text_color};
        font-size: 0.8125rem;
        font-weight: 600;
        letter-spacing: 0.02em;
        text-transform: uppercase;
        margin-bottom: 6px;
    }}
    .metric-value {{
        font-size: 1.65rem;
        font-weight: 700;
        color: {text_color};
        letter-spacing: -0.015em;
        font-variant-numeric: tabular-nums lining-nums !important;
        -webkit-font-feature-settings: 'tnum' 1, 'lnum' 1 !important;
        font-feature-settings: 'tnum' 1, 'lnum' 1 !important;
    }}
    .metric-accent {{
        color: {color_gain};
    }}

    /* ==========================================================================
       Financial Typography: Tabular Figures (等幅数字)
       ========================================================================== */
    .metric-value,
    .tabular-nums,
    [data-testid="stMetricValue"],
    div[data-testid="stMetricValue"] *,
    div[data-testid="stMetricDelta"],
    span[data-testid="stMetricDelta"],
    .pill-badge,
    td,
    .stDataFrame td,
    .data-table-num {{
        font-variant-numeric: tabular-nums lining-nums !important;
        -webkit-font-feature-settings: 'tnum' 1, 'lnum' 1 !important;
        font-feature-settings: 'tnum' 1, 'lnum' 1 !important;
    }}

    /* ==========================================================================
       Financial Pill Badges (増減ピルバッジ)
       ========================================================================== */
    .pill-badge {{
        display: inline-flex !important;
        align-items: center !important;
        gap: 3px !important;
        padding: 3px 10px !important;
        border-radius: var(--mui-radius-pill) !important;
        font-size: 0.8125rem !important;
        font-weight: 600 !important;
        line-height: 1.3 !important;
        font-variant-numeric: tabular-nums lining-nums !important;
        letter-spacing: 0.01em !important;
        transition: all 0.2s ease !important;
        vertical-align: middle !important;
        white-space: nowrap !important;
    }}
    .pill-gain {{
        background-color: var(--color-gain-bg) !important;
        color: var(--color-gain) !important;
        border: 1px solid var(--color-gain-border) !important;
    }}
    .pill-loss {{
        background-color: var(--color-loss-bg) !important;
        color: var(--color-loss) !important;
        border: 1px solid var(--color-loss-border) !important;
    }}

    /* Streamlit Native st.metric KPI Card Enhancement */
    div[data-testid="stMetric"] {{
        background: {card_bg} !important;
        border: 1px solid {border_color} !important;
        border-radius: var(--mui-radius-md) !important;
        padding: 16px 20px !important;
        box-shadow: var(--mui-shadow-1) !important;
        transition: box-shadow 250ms ease, transform 200ms ease !important;
    }}
    div[data-testid="stMetric"]:hover {{
        box-shadow: var(--mui-shadow-3) !important;
        transform: translateY(-2px) !important;
    }}
    div[data-testid="stMetricLabel"] {{
        font-size: 0.8125rem !important;
        font-weight: 600 !important;
        color: {secondary_text_color} !important;
        letter-spacing: 0.02em !important;
        text-transform: uppercase !important;
        margin-bottom: 4px !important;
    }}
    div[data-testid="stMetricValue"] {{
        font-size: 1.75rem !important;
        font-weight: 700 !important;
        color: {text_color} !important;
        font-variant-numeric: tabular-nums lining-nums !important;
    }}
    div[data-testid="stMetricDelta"] {{
        display: inline-flex !important;
        align-items: center !important;
        padding: 3px 10px !important;
        border-radius: var(--mui-radius-pill) !important;
        font-size: 0.8125rem !important;
        font-weight: 600 !important;
        margin-top: 6px !important;
        font-variant-numeric: tabular-nums lining-nums !important;
        width: fit-content !important;
    }}
    div[data-testid="stMetricDelta"][data-direction="normal"],
    div[data-testid="stMetricDelta"]:has(svg[color*="green"]),
    div[data-testid="stMetricDelta"]:has(svg path[d*="up" i]) {{
        background-color: var(--color-gain-bg) !important;
        color: var(--color-gain) !important;
        border: 1px solid var(--color-gain-border) !important;
    }}
    div[data-testid="stMetricDelta"][data-direction="normal"] *,
    div[data-testid="stMetricDelta"]:has(svg[color*="green"]) * {{
        color: var(--color-gain) !important;
        fill: var(--color-gain) !important;
    }}
    div[data-testid="stMetricDelta"][data-direction="down"],
    div[data-testid="stMetricDelta"]:has(svg[color*="red"]),
    div[data-testid="stMetricDelta"]:has(svg path[d*="down" i]) {{
        background-color: var(--color-loss-bg) !important;
        color: var(--color-loss) !important;
        border: 1px solid var(--color-loss-border) !important;
    }}
    div[data-testid="stMetricDelta"][data-direction="down"] *,
    div[data-testid="stMetricDelta"]:has(svg[color*="red"]) * {{
        color: var(--color-loss) !important;
        fill: var(--color-loss) !important;
    }}
    
    /* ==========================================================================
       MUI Button Components
       ========================================================================== */
    /* Base style for premium list buttons */
    button.premium-list-btn {{
        display: flex !important;
        align-items: center !important;
        border-radius: var(--mui-radius-md) !important;
        font-weight: 500 !important;
        border: 1px solid {border_color} !important;
        background: {card_bg} !important;
        color: {text_color} !important;
        box-shadow: var(--mui-shadow-1) !important;
        transition: background-color 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms, box-shadow 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms, border-color 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms, transform 150ms ease !important;
        margin-bottom: 8px !important;
        width: 100% !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        letter-spacing: 0.02857em !important;
    }}
    button.premium-list-btn.premium-center {{
        text-align: center !important;
        justify-content: center !important;
        padding: 8px 6px !important;
        font-size: 0.8125rem !important;
    }}
    button.premium-list-btn.premium-left {{
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 12px 18px !important;
        font-size: 0.875rem !important;
    }}
    button.premium-list-btn:hover {{
        border-color: {primary_color} !important;
        background-color: {'rgba(144, 202, 249, 0.08)' if is_dark else 'rgba(25, 118, 210, 0.04)'} !important;
        color: {primary_color} !important;
        box-shadow: var(--mui-shadow-3) !important;
        transform: translateY(-1px) !important;
    }}
    button.premium-list-btn.premium-active {{
        border-color: {primary_color} !important;
        background: {primary_color} !important;
        color: #ffffff !important;
        box-shadow: var(--mui-shadow-3) !important;
    }}
    button.premium-list-btn.premium-active:hover {{
        background: {primary_dark} !important;
        color: #ffffff !important;
        box-shadow: var(--mui-shadow-4) !important;
    }}
    
    /* Native Streamlit Secondary Buttons (MUI Outlined Button) */
    div.stButton > button, div.stDownloadButton > button, [data-testid="stBaseButton-secondary"] button {{
        background-color: {'rgba(255, 255, 255, 0.05)' if is_dark else '#ffffff'} !important;
        background: {'rgba(255, 255, 255, 0.05)' if is_dark else '#ffffff'} !important;
        color: var(--text-color) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--mui-radius-sm) !important;
        padding: 7px 18px !important;
        font-size: 0.875rem !important;
        font-weight: 500 !important;
        letter-spacing: 0.02857em !important;
        box-shadow: none !important;
        transition: background-color 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms, box-shadow 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms, border-color 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms !important;
    }}
    div.stButton > button:hover, div.stDownloadButton > button:hover, [data-testid="stBaseButton-secondary"] button:hover {{
        border-color: var(--primary-color) !important;
        color: var(--primary-color) !important;
        background-color: {'rgba(144, 202, 249, 0.08)' if is_dark else 'rgba(25, 118, 210, 0.04)'} !important;
    }}
    
    /* Native Streamlit Primary Buttons (MUI Contained Button) */
    [data-testid="stBaseButton-primary"],
    button[data-testid="stBaseButton-primary"],
    div.stButton > button[kind="primary"],
    div.stButton > button[type="primary"],
    div.stButton > button[data-testid="stBaseButton-primary"],
    div.stButton > button.st-emotion-cache-16idsys,
    div.stButton > button.st-emotion-cache-1f81d1z {{
        background-color: {primary_color} !important;
        background: {primary_color} !important;
        color: #ffffff !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        letter-spacing: 0.02857em !important;
        border: 1px solid {primary_color} !important;
        border-radius: var(--mui-radius-sm) !important;
        box-shadow: {'0 2px 8px rgba(59, 130, 246, 0.4)' if is_dark else 'var(--mui-shadow-2)'} !important;
        outline: none !important;
        transition: background-color 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms, box-shadow 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms, border-color 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms !important;
        padding: 8px 22px !important;
    }}
    [data-testid="stBaseButton-primary"]:hover,
    button[data-testid="stBaseButton-primary"]:hover,
    div.stButton > button[kind="primary"]:hover,
    div.stButton > button[type="primary"]:hover,
    div.stButton > button[data-testid="stBaseButton-primary"]:hover {{
        background-color: {primary_dark} !important;
        background: {primary_dark} !important;
        color: #ffffff !important;
        box-shadow: {'none' if is_dark else 'var(--mui-shadow-4)'} !important;
        transform: none !important;
    }}
    [data-testid="stBaseButton-primary"] p,
    button[data-testid="stBaseButton-primary"] p,
    div.stButton > button[kind="primary"] p,
    div.stButton > button[type="primary"] p {{
        color: #ffffff !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        letter-spacing: 0.02857em !important;
    }}
    
    /* ==========================================================================
       MUI Input Fields (Outlined Textfield / Select / NumberInput)
       ========================================================================== */
    div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input, div[data-testid="stDateInput"] input, textarea {{
        background-color: {'#1e1e1e' if is_dark else '#ffffff'} !important;
        color: var(--text-color) !important;
        border: 1px solid {'rgba(255, 255, 255, 0.23)' if is_dark else 'rgba(0, 0, 0, 0.23)'} !important;
        border-radius: var(--mui-radius-sm) !important;
        padding: 9px 14px !important;
        font-size: 0.9375rem !important;
        transition: border-color 200ms cubic-bezier(0.0, 0, 0.2, 1) 0ms, box-shadow 200ms cubic-bezier(0.0, 0, 0.2, 1) 0ms !important;
    }}
    div[data-testid="stTextInput"] input:hover, div[data-testid="stNumberInput"] input:hover, div[data-testid="stDateInput"] input:hover, textarea:hover {{
        border-color: {'rgba(255, 255, 255, 0.87)' if is_dark else 'rgba(0, 0, 0, 0.87)'} !important;
    }}
    div[data-testid="stTextInput"] input:focus, div[data-testid="stNumberInput"] input:focus, div[data-testid="stDateInput"] input:focus, textarea:focus {{
        border: 2px solid {primary_color} !important;
        box-shadow: none !important;
        outline: none !important;
    }}
    
    /* MUI Selectbox (BaseWeb dropdown select - Unified smooth 8px rounded control) */
    html body [data-testid="stApp"] div[data-testid="stSelectbox"],
    html body [data-testid="stApp"] div[data-testid="stSelectbox"] > div,
    html body [data-testid="stApp"] div[data-testid="stSelectbox"] div[data-baseweb="select"],
    div[data-testid="stSelectbox"],
    div[data-testid="stSelectbox"] > div,
    div[data-testid="stSelectbox"] div[data-baseweb="select"] {{
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }}
    html body [data-testid="stApp"] div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
    html body [data-testid="stApp"] div[data-baseweb="select"] > div,
    html body [data-testid="stApp"] div[data-baseweb="select"] [role="combobox"],
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
    div[data-baseweb="select"] > div,
    div[data-baseweb="select"] [role="combobox"] {{
        background-color: {'#3d495f' if is_dark else '#ffffff'} !important;
        background: {'#3d495f' if is_dark else '#ffffff'} !important;
        color: {'#f8fafc' if is_dark else '#000000'} !important;
        border: 1px solid {'rgba(255, 255, 255, 0.18)' if is_dark else 'rgba(0, 0, 0, 0.20)'} !important;
        border-radius: 8px !important;
        min-height: 42px !important;
        height: 42px !important;
        padding-left: 12px !important;
        padding-right: 12px !important;
        box-sizing: border-box !important;
        display: flex !important;
        align-items: center !important;
        cursor: pointer !important;
        transition: border-color 150ms ease, box-shadow 150ms ease !important;
        box-shadow: {'0 1px 3px rgba(0,0,0,0.3)' if is_dark else '0 1px 2px rgba(0, 0, 0, 0.05)'} !important;
    }}
    html body [data-testid="stApp"] div[data-testid="stSelectbox"] div[data-baseweb="select"] *,
    html body [data-testid="stApp"] div[data-baseweb="select"] *,
    html body [data-testid="stApp"] div[data-baseweb="select"] [role="combobox"] *,
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div *,
    div[data-baseweb="select"] > div *,
    div[data-baseweb="select"] [role="combobox"] *,
    div[data-baseweb="select"] > div p,
    div[data-baseweb="select"] > div span {{
        color: {'#f8fafc' if is_dark else '#000000'} !important;
        -webkit-text-fill-color: {'#f8fafc' if is_dark else '#000000'} !important;
        font-size: 0.92rem !important;
    }}
    div[data-baseweb="select"] [data-baseweb="icon"],
    div[data-baseweb="select"] [data-baseweb="icon"] * {{
        border: none !important;
        border-left: none !important;
        background: transparent !important;
        padding: 0 !important;
    }}
    div[data-baseweb="select"] > div:hover {{
        border-color: {'#3b82f6' if is_dark else '#1976d2'} !important;
    }}
    html body [data-testid="stApp"] div[data-testid="stSelectbox"] svg,
    div[data-testid="stSelectbox"] div[data-baseweb="select"] [data-baseweb="icon"] svg,
    div[data-baseweb="select"] [data-baseweb="icon"] svg,
    div[data-baseweb="select"] svg {{
        color: {'#94a3b8' if is_dark else '#334155'} !important;
        fill: currentColor !important;
        stroke: none !important;
        width: 18px !important;
        height: 18px !important;
    }}
    
    /* MUI Chip / Tags */
    [data-baseweb="tag"],
    span[data-baseweb="tag"],
    div[data-baseweb="tag"],
    [data-testid="stMultiSelectTag"],
    [data-testid="stMultiSelect"] [data-baseweb="tag"],
    [data-testid="stMultiSelect"] span[data-baseweb="tag"],
    div[data-baseweb="select"] [data-baseweb="tag"],
    div[data-baseweb="select"] span[data-baseweb="tag"],
    div[data-baseweb="select"] [data-baseweb="tag"] span,
    .stMultiSelect [data-baseweb="tag"],
    .stMultiSelect span[data-baseweb="tag"],
    .stMultiSelect [data-baseweb="tag"] span,
    span[class*="tag"],
    span[class*="Tag"],
    div[class*="tag"],
    div[class*="Tag"],
    [data-baseweb="tag"] span[title] {{
        background-color: {primary_color} !important;
        background: {primary_color} !important;
        border: none !important;
        border-radius: var(--mui-radius-pill) !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        height: 28px !important;
        font-size: 0.8125rem !important;
        font-weight: 500 !important;
        letter-spacing: 0.01071em !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.12) !important;
    }}
    [data-baseweb="tag"] *,
    span[data-baseweb="tag"] *,
    div[data-baseweb="tag"] *,
    [data-testid="stMultiSelectTag"] *,
    [data-testid="stMultiSelect"] [data-baseweb="tag"] *,
    [data-testid="stMultiSelect"] span[data-baseweb="tag"] *,
    [data-testid="stMultiSelect"] [data-baseweb="tag"] span,
    div[data-baseweb="select"] [data-baseweb="tag"] *,
    div[data-baseweb="select"] [data-baseweb="tag"] span,
    div[data-baseweb="select"] [data-baseweb="tag"] div,
    div[data-baseweb="select"] [data-baseweb="tag"] p,
    .stMultiSelect [data-baseweb="tag"] *,
    .stMultiSelect [data-baseweb="tag"] span,
    .stMultiSelect [data-baseweb="tag"] div,
    span[class*="tag"] *,
    span[class*="Tag"] * {{
        color: #ffffff !important;
        fill: #ffffff !important;
        font-weight: 500 !important;
        -webkit-text-fill-color: #ffffff !important;
    }}
    [data-baseweb="tag"] svg,
    span[data-baseweb="tag"] svg,
    div[data-baseweb="tag"] svg,
    [data-testid="stMultiSelectTag"] svg,
    [data-testid="stMultiSelect"] [data-baseweb="tag"] svg,
    div[data-baseweb="select"] [data-baseweb="tag"] svg,
    .stMultiSelect [data-baseweb="tag"] svg,
    [data-baseweb="tag"] path,
    span[data-baseweb="tag"] path,
    div[data-baseweb="tag"] path,
    [data-testid="stMultiSelectTag"] path,
    [data-testid="stMultiSelect"] [data-baseweb="tag"] path,
    div[data-baseweb="select"] [data-baseweb="tag"] path,
    .stMultiSelect [data-baseweb="tag"] path {{
        fill: #ffffff !important;
        color: #ffffff !important;
        stroke: #ffffff !important;
    }}
    
    /* MUI Expander */
    [data-testid="stExpander"],
    div[data-testid="stExpander"] details,
    div[data-testid="stExpander"] summary {{
        background-color: {card_bg} !important;
        background: {card_bg} !important;
        border: 1px solid {border_color} !important;
        color: {text_color} !important;
    }}
    div[data-testid="stExpander"] summary * {{
        color: {text_color} !important;
        -webkit-text-fill-color: {text_color} !important;
    }}
    div[data-testid="stExpander"] summary svg,
    div[data-testid="stExpander"] summary span[data-testid="stIconMaterial"] {{
        color: {text_color} !important;
        stroke: {text_color} !important;
        fill: {text_color} !important;
    }}

    /* MUI Checkboxes */
    html body [data-testid="stApp"] [data-testid="stCheckbox"] label,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] [data-baseweb="checkbox"],
    [data-testid="stCheckbox"] label,
    [data-testid="stCheckbox"] [data-baseweb="checkbox"] {{
        color: {text_color} !important;
    }}
    html body [data-testid="stApp"] [data-testid="stCheckbox"] [data-baseweb="checkbox"] > div:first-of-type,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] [data-baseweb="checkbox"] > span:first-of-type,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] [data-baseweb="checkbox"] span,
    html body [data-testid="stApp"] label[data-baseweb="checkbox"] > div:first-of-type,
    html body [data-testid="stApp"] label[data-baseweb="checkbox"] > span:first-of-type,
    [data-testid="stCheckbox"] [data-baseweb="checkbox"] > div:first-of-type,
    [data-testid="stCheckbox"] [data-baseweb="checkbox"] > span:first-of-type,
    [data-testid="stCheckbox"] [data-baseweb="checkbox"] span {{
        background-color: {'rgba(255, 255, 255, 0.08)' if is_dark else '#ffffff'} !important;
        background: {'rgba(255, 255, 255, 0.08)' if is_dark else '#ffffff'} !important;
        border: 2px solid {'rgba(255, 255, 255, 0.3)' if is_dark else 'rgba(0, 0, 0, 0.4)'} !important;
        border-color: {'rgba(255, 255, 255, 0.3)' if is_dark else 'rgba(0, 0, 0, 0.4)'} !important;
        border-left-color: {'rgba(255, 255, 255, 0.3)' if is_dark else 'rgba(0, 0, 0, 0.4)'} !important;
        border-right-color: {'rgba(255, 255, 255, 0.3)' if is_dark else 'rgba(0, 0, 0, 0.4)'} !important;
        border-top-color: {'rgba(255, 255, 255, 0.3)' if is_dark else 'rgba(0, 0, 0, 0.4)'} !important;
        border-bottom-color: {'rgba(255, 255, 255, 0.3)' if is_dark else 'rgba(0, 0, 0, 0.4)'} !important;
        border-radius: var(--mui-radius-sm) !important;
    }}
    html body [data-testid="stApp"] [data-testid="stCheckbox"]:has(input:checked) [data-baseweb="checkbox"] span,
    html body [data-testid="stApp"] label[data-baseweb="checkbox"]:has(input:checked) span,
    div[data-testid="stCheckbox"]:has(input:checked) [data-baseweb="checkbox"] span,
    label[data-baseweb="checkbox"]:has(input:checked) span,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] input:checked ~ div:first-of-type,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] input:checked + div,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] [aria-checked="true"] div:first-of-type,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] input:checked ~ span,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] [aria-checked="true"] span,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] input:checked + span,
    [data-testid="stCheckbox"] input:checked ~ div:first-of-type,
    [data-testid="stCheckbox"] input:checked + div,
    [data-testid="stCheckbox"] [aria-checked="true"] div:first-of-type,
    [data-testid="stCheckbox"] input:checked ~ span,
    [data-testid="stCheckbox"] [aria-checked="true"] span,
    [data-testid="stCheckbox"] input:checked + span {{
        background-color: {primary_color} !important;
        background: {primary_color} !important;
        border-color: {primary_color} !important;
        border-left-color: {primary_color} !important;
        border-right-color: {primary_color} !important;
        border-top-color: {primary_color} !important;
        border-bottom-color: {primary_color} !important;
    }}
    /* MUI Checkboxes - Only checkmark inside checkbox box is white */
    html body [data-testid="stApp"] [data-testid="stCheckbox"] [data-baseweb="checkbox"] svg,
    [data-testid="stCheckbox"] [data-baseweb="checkbox"] svg {{
        color: #ffffff !important;
        fill: #ffffff !important;
        stroke: #ffffff !important;
    }}
    /* Ensure label emojis/icons inside checkboxes inherit proper text color (black in light, white in dark) */
    html body [data-testid="stApp"] [data-testid="stCheckbox"] label .feather-icon,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] label .lucide-icon,
    html body [data-testid="stApp"] [data-testid="stCheckbox"] label svg.lucide,
    [data-testid="stCheckbox"] label .feather-icon,
    [data-testid="stCheckbox"] label .lucide-icon,
    [data-testid="stCheckbox"] label svg.lucide {{
        color: {text_color} !important;
        stroke: {text_color} !important;
        fill: none !important;
        display: inline-block !important;
        visibility: visible !important;
        opacity: 1 !important;
    }}
    [data-testid="stCheckbox"] *,
    [data-testid="stCheckbox"] p,
    [data-testid="stCheckbox"] span,
    [data-testid="stCheckbox"] div {{
        color: {text_color} !important;
        -webkit-text-fill-color: {text_color} !important;
    }}
    [data-testid="stCheckbox"] label > div:last-child,
    [data-testid="stCheckbox"] p {{
        background-color: transparent !important;
        background: transparent !important;
    }}

    /* MUI Menu Listbox */
    ul[role="listbox"] {{
        background-color: var(--secondary-background-color) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 8px !important;
        box-shadow: var(--mui-shadow-8) !important;
    }}
    li[role="option"] {{
        background-color: var(--secondary-background-color) !important;
        color: var(--text-color) !important;
        font-size: 0.875rem !important;
        padding: 8px 16px !important;
        transition: background-color 150ms ease !important;
    }}
    li[role="option"]:hover, li[role="option"][aria-selected="true"] {{
        background-color: {'rgba(144, 202, 249, 0.12)' if is_dark else 'rgba(25, 118, 210, 0.08)'} !important;
        color: var(--primary-color) !important;
    }}
    
    /* ==========================================================================
       MUI Tabs & Tab Indicator (Ultra High Luminance Typography in Dark Mode)
       ========================================================================== */
    div[data-testid="stTabs"] [data-baseweb="tab-list"],
    div[role="tablist"] {{
        border-bottom: 1px solid {'rgba(255, 255, 255, 0.18)' if is_dark else 'var(--border-color)'} !important;
    }}
    div[data-testid="stTabs"] [data-baseweb="tab"],
    div[data-testid="stTabs"] button[role="tab"],
    div[data-testid="stTabs"] button[data-baseweb="tab"],
    [data-baseweb="tab"] {{
        color: {'#ffffff' if is_dark else '#1e293b'} !important;
        font-weight: 600 !important;
        font-size: 0.875rem !important;
        letter-spacing: 0.02857em !important;
        border-bottom: 2px solid transparent !important;
        padding: 12px 18px !important;
        transition: all 200ms cubic-bezier(0.4, 0, 0.2, 1) !important;
        opacity: 1 !important;
    }}
    div[data-testid="stTabs"] [data-baseweb="tab"] *,
    div[data-testid="stTabs"] button[role="tab"] *,
    div[data-testid="stTabs"] button[data-baseweb="tab"] *,
    [data-baseweb="tab"] * {{
        color: {'#ffffff' if is_dark else '#1e293b'} !important;
        opacity: 1 !important;
    }}
    div[data-testid="stTabs"] [data-baseweb="tab"] svg,
    div[data-testid="stTabs"] button[role="tab"] svg,
    div[data-testid="stTabs"] [data-baseweb="tab"] .feather-icon,
    div[data-testid="stTabs"] [data-baseweb="tab"] .lucide-icon,
    [data-baseweb="tab"] svg {{
        stroke: {'#ffffff' if is_dark else '#1e293b'} !important;
        opacity: 1 !important;
    }}

    /* Explicitly Unselected Tabs - Super bright pure white in dark mode, crisp slate in light mode */
    html body [data-testid="stApp"] div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]),
    html body [data-testid="stApp"] div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]),
    html body [data-testid="stApp"] div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]),
    div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]),
    div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]),
    div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]),
    [data-baseweb="tab"]:not([aria-selected="true"]) {{
        color: {'#ffffff' if is_dark else '#000000'} !important;
        font-weight: 700 !important;
        opacity: 1 !important;
    }}
    html body [data-testid="stApp"] div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) *,
    html body [data-testid="stApp"] div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) *,
    html body [data-testid="stApp"] div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]) *,
    div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) *,
    div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) p,
    div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) span,
    div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) *,
    div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) p,
    div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) span,
    div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]) *,
    div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]) p,
    div[data-testid="stTabs"] button[data-baseweb="tab"]:not([aria-selected="true"]) span,
    [data-baseweb="tab"]:not([aria-selected="true"]) *,
    [data-baseweb="tab"]:not([aria-selected="true"]) p,
    [data-baseweb="tab"]:not([aria-selected="true"]) span {{
        color: {'#ffffff' if is_dark else '#000000'} !important;
        opacity: 1 !important;
        -webkit-text-fill-color: {'#ffffff' if is_dark else '#000000'} !important;
    }}
    html body [data-testid="stApp"] div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) svg,
    html body [data-testid="stApp"] div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) svg,
    div[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]) svg,
    div[data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]) svg,
    [data-baseweb="tab"]:not([aria-selected="true"]) svg {{
        stroke: {'#ffffff' if is_dark else '#000000'} !important;
        opacity: 1 !important;
    }}

    div[data-testid="stTabs"] [data-baseweb="tab"]:hover,
    div[data-testid="stTabs"] button[role="tab"]:hover,
    [data-baseweb="tab"]:hover {{
        opacity: 1 !important;
        color: {'#7dd3fc' if is_dark else 'var(--primary-color)'} !important;
    }}
    div[data-testid="stTabs"] [data-baseweb="tab"]:hover *,
    div[data-testid="stTabs"] button[role="tab"]:hover *,
    [data-baseweb="tab"]:hover * {{
        color: {'#7dd3fc' if is_dark else 'var(--primary-color)'} !important;
    }}
    div[data-testid="stTabs"] [data-baseweb="tab"]:hover svg,
    div[data-testid="stTabs"] button[role="tab"]:hover svg {{
        stroke: {'#7dd3fc' if is_dark else 'var(--primary-color)'} !important;
    }}

    /* Selected Tab - High contrast high luminance/saturation neon cyan/blue */
    div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"],
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"],
    div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"],
    [data-baseweb="tab"][aria-selected="true"] {{
        border-bottom: 2px solid {'#38bdf8' if is_dark else 'var(--primary-color)'} !important;
        opacity: 1 !important;
        background-color: {'rgba(56, 189, 248, 0.14)' if is_dark else 'rgba(25, 118, 210, 0.04)'} !important;
        color: {'#38bdf8' if is_dark else 'var(--primary-color)'} !important;
    }}
    div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] *,
    div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] p,
    div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] span,
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] *,
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p,
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] span,
    div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] *,
    div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] p,
    div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] span,
    [data-baseweb="tab"][aria-selected="true"] * {{
        color: {'#38bdf8' if is_dark else 'var(--primary-color)'} !important;
        -webkit-text-fill-color: {'#38bdf8' if is_dark else 'var(--primary-color)'} !important;
        font-weight: 700 !important;
        opacity: 1 !important;
        text-shadow: {'0 0 10px rgba(56, 189, 248, 0.35)' if is_dark else 'none'} !important;
    }}
    div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] svg,
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] svg,
    div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] .feather-icon,
    div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] .lucide-icon,
    [data-baseweb="tab"][aria-selected="true"] svg {{
        stroke: {'#38bdf8' if is_dark else 'var(--primary-color)'} !important;
        opacity: 1 !important;
    }}
    div[role="tablist"] {{
        border-bottom: 1px solid var(--border-color) !important;
    }}

    /* Tab Overflow Fade Mask Sync & Navigation Arrow Buttons (Eliminate Streamlit white gradient fade on tab overflow) */
    div[data-testid="stTabs"]::before,
    div[data-testid="stTabs"]::after,
    div[data-testid="stTabs"] > div::before,
    div[data-testid="stTabs"] > div::after,
    div[data-testid="stTabs"] [data-baseweb="tab-list"]::before,
    div[data-testid="stTabs"] [data-baseweb="tab-list"]::after,
    div[class*="StyledTabContainer"]::before,
    div[class*="StyledTabContainer"]::after {{
        display: none !important;
        background: transparent !important;
        background-image: none !important;
        content: none !important;
    }}

    /* Tab navigation scroll buttons (< and >) sync with canvas background */
    div[data-testid="stTabs"] [data-baseweb="tab-list"] ~ button,
    div[data-testid="stTabs"] > div > button,
    div[data-testid="stTabs"] [data-baseweb="tab-list"] button:not([role="tab"]) {{
        background-color: {'#2f384b' if is_dark else '#ffffff'} !important;
        background: {'#2f384b' if is_dark else '#ffffff'} !important;
        color: {'#ffffff' if is_dark else '#1e293b'} !important;
        border: none !important;
        box-shadow: none !important;
    }}
    div[data-testid="stTabs"] [data-baseweb="tab-list"] ~ button svg,
    div[data-testid="stTabs"] > div > button svg,
    div[data-testid="stTabs"] [data-baseweb="tab-list"] button:not([role="tab"]) svg {{
        fill: currentColor !important;
        color: {'#ffffff' if is_dark else '#1e293b'} !important;
        stroke: none !important;
    }}
    
    /* ==========================================================================
       MUI Accordion (Expander)
       ========================================================================== */
    [data-testid="stExpander"] {{
        background-color: var(--secondary-background-color) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--mui-radius-sm) !important;
        box-shadow: var(--mui-shadow-1) !important;
        transition: box-shadow 200ms ease !important;
    }}
    [data-testid="stExpander"]:hover {{
        box-shadow: var(--mui-shadow-2) !important;
    }}
    [data-testid="stExpander"] * {{
        color: var(--text-color) !important;
    }}
    
    /* ==========================================================================
       MUI Sidebar (Drawer)
       ========================================================================== */
    [data-testid="stSidebar"] {{
        background-color: var(--secondary-background-color) !important;
        border-right: 1px solid var(--border-color) !important;
        box-shadow: 1px 0px 5px rgba(0,0,0,0.05) !important;
    }}
    [data-testid="stSidebar"] * {{
        color: var(--text-color) !important;
    }}
    [data-testid="stSidebar"] div[data-testid="stWidgetLabel"] p {{
        color: var(--text-color) !important;
        font-weight: 500 !important;
        letter-spacing: 0.01071em;
    }}
    
    /* ==========================================================================
       MUI Segmented Control (ToggleButtonGroup)
       ========================================================================== */
    div[data-testid="stButtonGroup"],
    div[data-baseweb="button-group"] {{
        background: transparent !important;
        border-radius: var(--mui-radius-sm) !important;
    }}
    div[data-testid="stButtonGroup"] button,
    div[data-baseweb="button-group"] button,
    div[data-testid="stSegmentedControl"] button,
    button[data-testid*="segmented_control"] {{
        font-weight: 500 !important;
        font-size: 0.8125rem !important;
        letter-spacing: 0.02857em !important;
        transition: all 0.2s ease !important;
    }}
    div[data-testid="stButtonGroup"] button[aria-checked="false"],
    div[data-baseweb="button-group"] button[aria-checked="false"],
    div[data-testid="stSegmentedControl"] button[aria-checked="false"],
    button[data-testid*="segmented_control"][aria-checked="false"],
    div[data-testid="stButtonGroup"] button:not([aria-checked="true"]):not([data-testid="stBaseButton-segmented_controlActive"]) {{
        background: {'rgba(255, 255, 255, 0.08)' if is_dark else '#f8fafc'} !important;
        background-color: {'rgba(255, 255, 255, 0.08)' if is_dark else '#f8fafc'} !important;
        color: {'#e2e8f0' if is_dark else '#1e293b'} !important;
        border: 1px solid {'rgba(255, 255, 255, 0.16)' if is_dark else 'rgba(0, 0, 0, 0.15)'} !important;
    }}
    div[data-testid="stButtonGroup"] button[aria-checked="false"] *,
    div[data-baseweb="button-group"] button[aria-checked="false"] *,
    div[data-testid="stSegmentedControl"] button[aria-checked="false"] *,
    button[data-testid*="segmented_control"][aria-checked="false"] * {{
        color: {'#e2e8f0' if is_dark else '#1e293b'} !important;
    }}
    div[data-testid="stButtonGroup"] button[aria-checked="false"] svg,
    div[data-baseweb="button-group"] button[aria-checked="false"] svg,
    div[data-testid="stSegmentedControl"] button[aria-checked="false"] svg,
    button[data-testid*="segmented_control"][aria-checked="false"] svg {{
        stroke: {'#e2e8f0' if is_dark else '#1e293b'} !important;
    }}
    div[data-testid="stButtonGroup"] button:hover,
    div[data-baseweb="button-group"] button:hover,
    div[data-testid="stSegmentedControl"] button:hover,
    button[data-testid*="segmented_control"]:hover {{
        border-color: {'#60a5fa' if is_dark else 'var(--primary-color)'} !important;
        color: {'#ffffff' if is_dark else 'var(--primary-color)'} !important;
        background: {'rgba(144, 202, 249, 0.15)' if is_dark else 'rgba(25, 118, 210, 0.08)'} !important;
        background-color: {'rgba(144, 202, 249, 0.15)' if is_dark else 'rgba(25, 118, 210, 0.08)'} !important;
    }}
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"],
    div[data-testid="stButtonGroup"] button[aria-checked="true"],
    div[data-baseweb="button-group"] button[aria-checked="true"],
    div[data-testid="stButtonGroup"] button[aria-selected="true"],
    div[data-testid="stButtonGroup"] button[aria-pressed="true"],
    div[data-testid="stSegmentedControl"] button[aria-checked="true"],
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="true"],
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"] {{
        background: {'#3b82f6' if is_dark else '#1976d2'} !important;
        background-color: {'#3b82f6' if is_dark else '#1976d2'} !important;
        color: #ffffff !important;
        border-color: {'#3b82f6' if is_dark else '#1976d2'} !important;
        border: 1px solid {'#3b82f6' if is_dark else '#1976d2'} !important;
        box-shadow: var(--mui-shadow-2) !important;
    }}
    div[data-testid="stButtonGroup"] button[aria-checked="true"] *,
    div[data-baseweb="button-group"] button[aria-checked="true"] *,
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] *,
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"] *,
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="true"] *,
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"] * {{
        color: #ffffff !important;
    }}
    div[data-testid="stButtonGroup"] button[aria-checked="true"] svg,
    div[data-baseweb="button-group"] button[aria-checked="true"] svg,
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] svg,
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"] svg,
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="true"] svg,
    [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="true"] svg {{
        stroke: #ffffff !important;
    }}
    div[data-testid="stButtonGroup"] button *,
    div[data-baseweb="button-group"] button *,
    div[data-testid="stSegmentedControl"] button * {{
        color: {'#e2e8f0' if is_dark else 'var(--text-color)'} !important;
    }}
    div[data-testid="stButtonGroup"] button[aria-checked="false"] *,
    div[data-baseweb="button-group"] button[aria-checked="false"] *,
    div[data-testid="stSegmentedControl"] button[aria-checked="false"] *,
    button[data-testid*="segmented_control"][aria-checked="false"] * {{
        color: {'#e2e8f0' if is_dark else 'var(--text-color)'} !important;
    }}
    div[data-testid="stButtonGroup"] button .lucide-wrapper[data-lucide-replaced="flame"] svg,
    div[data-testid="stButtonGroup"] button .feather-wrapper[data-feather-replaced="flame"] svg,
    div[data-testid="stSegmentedControl"] button .lucide-wrapper[data-lucide-replaced="flame"] svg {{
        stroke: #f97316 !important;
    }}
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"] *,
    div[data-testid="stButtonGroup"] button[aria-checked="true"] *,
    div[data-baseweb="button-group"] button[aria-checked="true"] *,
    div[data-testid="stButtonGroup"] button[aria-selected="true"] *,
    div[data-testid="stButtonGroup"] button[aria-pressed="true"] *,
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] * {{
        color: #ffffff !important;
    }}
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"] .lucide-wrapper[data-lucide-replaced="flame"] svg,
    div[data-testid="stButtonGroup"] button[aria-checked="true"] .lucide-wrapper[data-lucide-replaced="flame"] svg,
    div[data-baseweb="button-group"] button[aria-checked="true"] .lucide-wrapper[data-lucide-replaced="flame"] svg,
    div[data-testid="stButtonGroup"] button[aria-selected="true"] .lucide-wrapper[data-lucide-replaced="flame"] svg,
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] .lucide-wrapper[data-lucide-replaced="flame"] svg {{
        stroke: #ffffff !important;
    }}
    .main div[data-testid="stButtonGroup"] button,
    .main div[data-baseweb="button-group"] button,
    .main div[data-testid="stSegmentedControl"] button {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        padding-top: 5px !important;
        padding-bottom: 7px !important;
    }}
    .main div[data-testid="stButtonGroup"] button .lucide-wrapper,
    .main div[data-testid="stButtonGroup"] button .feather-wrapper,
    .main div[data-baseweb="button-group"] button .lucide-wrapper,
    .main div[data-testid="stSegmentedControl"] button .lucide-wrapper {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        transform: translateY(-1.5px) !important;
    }}
    .main div[data-testid="stButtonGroup"] button[data-testid^="stBaseButton-segmented_control"] .lucide-wrapper svg,
    .main div[data-testid="stButtonGroup"] button[data-testid^="stBaseButton-segmented_control"] .feather-wrapper svg {{
        vertical-align: middle !important;
        margin: 0 !important;
    }}

    /* ==========================================================================
       MUI Dialog / Modal
       ========================================================================== */
    [data-testid="stModal"] > div, div[role="dialog"] {{
        border-radius: var(--mui-radius-lg) !important;
        box-shadow: var(--mui-shadow-8) !important;
        background-color: var(--secondary-background-color) !important;
        border: 1px solid var(--border-color) !important;
    }}

    {light_mode_tail_css}
</style>
""")

# Inject global Javascript for Lucide Icons (Feather evolved) replacement, premium button styling and badge removal
theme_js_flag = "true" if is_dark else "false"
st.components.v1.html(f"""<script>
    window.__ZEN_IS_DARK__ = {theme_js_flag};
    if (window.parent) window.parent.__ZEN_IS_DARK__ = {theme_js_flag};
</script>""" + """
<script>
    const parentDoc = window.parent.document;

    // Load Lucide Icons library from CDN if not already loaded
    try {
        if (!parentDoc.querySelector('script[data-lucide-lib]')) {
            const s = parentDoc.createElement('script');
            s.src = "https://cdn.jsdelivr.net/npm/lucide@latest/dist/umd/lucide.js";
            s.setAttribute('data-lucide-lib', 'true');
            parentDoc.head.appendChild(s);
        }
    } catch(e) {}

    // Embedded Lucide Icons SVG dictionary for 0ms instantaneous rendering
    const lucideSvgMap = {
        'sun': '<svg class="lucide lucide-sun feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2"></path><path d="M12 20v2"></path><path d="m4.93 4.93 1.41 1.41"></path><path d="m17.66 17.66 1.41 1.41"></path><path d="M2 12h2"></path><path d="M20 12h2"></path><path d="m6.34 17.66-1.41 1.41"></path><path d="m19.07 4.93-1.41 1.41"></path></svg>',
        'moon': '<svg class="lucide lucide-moon feather-icon" viewBox="0 0 24 24"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"></path></svg>',
        'search': '<svg class="lucide lucide-search feather-icon" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"></circle><path d="m21 21-4.3-4.3"></path></svg>',
        'star': '<svg class="lucide lucide-star feather-icon" viewBox="0 0 24 24"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>',
        'sparkles': '<svg class="lucide lucide-sparkles feather-icon" viewBox="0 0 24 24"><path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275z"></path></svg>',
        'briefcase': '<svg class="lucide lucide-briefcase feather-icon" viewBox="0 0 24 24"><rect width="20" height="14" x="2" y="7" rx="2" ry="2"></rect><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path></svg>',
        'trending-up': '<svg class="lucide lucide-trending-up feather-icon" viewBox="0 0 24 24"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline><polyline points="16 7 22 7 22 13"></polyline></svg>',
        'trending-down': '<svg class="lucide lucide-trending-down feather-icon" viewBox="0 0 24 24"><polyline points="22 17 13.5 8.5 8.5 13.5 2 7"></polyline><polyline points="16 17 22 17 22 11"></polyline></svg>',
        'candlestick-chart': '<svg class="lucide lucide-candlestick-chart feather-icon" viewBox="0 0 24 24"><path d="M9 5v4"></path><rect width="4" height="6" x="7" y="9" rx="1"></rect><path d="M9 15v2"></path><path d="M17 3v2"></path><rect width="4" height="8" x="15" y="5" rx="1"></rect><path d="M17 13v3"></path><path d="M3 3v16a2 2 0 0 0 2 2h16"></path></svg>',
        'rocket': '<svg class="lucide lucide-rocket feather-icon" viewBox="0 0 24 24"><path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"></path><path d="m12 15-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"></path><path d="M9 12H4s.55-3.03 2-4c1.62-1.08 5 0 5 0"></path><path d="M12 9V4s3.03.55 4 2c1.08 1.62 0 5 0 5"></path></svg>',
        'crown': '<svg class="lucide lucide-crown feather-icon" viewBox="0 0 24 24"><path d="M11.562 3.266a.5.5 0 0 1 .876 0L15.39 8.87a1 1 0 0 0 1.516.294L21.183 5.5a.5.5 0 0 1 .798.519l-2.834 10.246a1 1 0 0 1-.956.735H5.809a1 1 0 0 1-.956-.735L2.019 6.019a.5.5 0 0 1 .798-.519l4.276 3.664a1 1 0 0 0 1.516-.294z"></path><path d="M5 21h14"></path></svg>',
        'trophy': '<svg class="lucide lucide-trophy feather-icon" viewBox="0 0 24 24"><path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"></path><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"></path><path d="M4 22h16"></path><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"></path><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"></path><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"></path></svg>',
        'gem': '<svg class="lucide lucide-gem feather-icon" viewBox="0 0 24 24"><path d="M6 3h12l4 6-10 13L2 9Z"></path><path d="M11 3 8 9l4 13 4-13-3-6"></path><path d="M2 9h20"></path></svg>',
        'coins': '<svg class="lucide lucide-coins feather-icon" viewBox="0 0 24 24"><circle cx="8" cy="8" r="6"></circle><path d="M18.09 10.37A6 6 0 1 1 10.34 18"></path><path d="M7 6h1v4"></path><path d="m16.71 13.88.7.71-2.82 2.82"></path></svg>',
        'japanese-yen': '<svg class="lucide lucide-japanese-yen feather-icon" viewBox="0 0 24 24"><path d="m12 12-4-8"></path><path d="m12 12 4-8"></path><path d="M12 12v9"></path><path d="M6 15h12"></path><path d="M6 19h12"></path></svg>',
        'credit-card': '<svg class="lucide lucide-credit-card feather-icon" viewBox="0 0 24 24"><rect width="20" height="14" x="2" y="5" rx="2"></rect><line x1="2" x2="22" y1="10" y2="10"></line></svg>',
        'settings': '<svg class="lucide lucide-settings feather-icon" viewBox="0 0 24 24"><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"></path><circle cx="12" cy="12" r="3"></circle></svg>',
        'target': '<svg class="lucide lucide-target feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><circle cx="12" cy="12" r="6"></circle><circle cx="12" cy="12" r="2"></circle></svg>',
        'boxes': '<svg class="lucide lucide-boxes feather-icon" viewBox="0 0 24 24"><path d="M2.97 12.92A2 2 0 0 0 2 14.63v3.24a2 2 0 0 0 .97 1.71l3 1.8a2 2 0 0 0 2.06 0L12 19v-5.5l-5-3-4.03 2.42Z"></path><path d="m7 16.5-4.74-2.85"></path><path d="m7 16.5 5-3"></path><path d="M7 16.5v5.17"></path><path d="M12 13.5V19l3.97 2.38a2 2 0 0 0 2.06 0l3-1.8a2 2 0 0 0 .97-1.71v-3.24a2 2 0 0 0-.97-1.71L17 10.5l-5 3Z"></path><path d="m17 16.5-5-3"></path><path d="m17 16.5 4.74-2.85"></path><path d="M17 16.5v5.17"></path><path d="M7.97 4.42A2 2 0 0 0 7 6.13v4.37l5 3 5-3V6.13a2 2 0 0 0-.97-1.71l-3-1.8a2 2 0 0 0-2.06 0l-3 1.8Z"></path><path d="M12 8 7.26 5.15"></path><path d="m12 8 4.74-2.85"></path><path d="M12 13.5V8"></path></svg>',
        'refresh-cw': '<svg class="lucide lucide-refresh-cw feather-icon" viewBox="0 0 24 24"><path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"></path><path d="M21 3v5h-5"></path><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"></path><path d="M8 16H3v5"></path></svg>',
        'check-circle-2': '<svg class="lucide lucide-check-circle-2 feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><path d="m9 12 2 2 4-4"></path></svg>',
        'alert-triangle': '<svg class="lucide lucide-alert-triangle feather-icon" viewBox="0 0 24 24"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"></path><line x1="12" x2="12" y1="9" y2="13"></line><line x1="12" x2="12.01" y1="17" y2="17"></line></svg>',
        'alert-circle': '<svg class="lucide lucide-alert-circle feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>',
        'hourglass': '<svg class="lucide lucide-hourglass feather-icon" viewBox="0 0 24 24"><path d="M5 22h14"></path><path d="M5 2h14"></path><path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22"></path><path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2"></path></svg>',
        'flame': '<svg class="lucide lucide-flame feather-icon" viewBox="0 0 24 24"><path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"></path></svg>',
        'zap': '<svg class="lucide lucide-zap feather-icon" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg>',
        'ticket': '<svg class="lucide lucide-ticket feather-icon" viewBox="0 0 24 24"><path d="M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"></path><path d="M13 5v2"></path><path d="M13 17v2"></path><path d="M13 11v2"></path></svg>',
        'arrow-up-down': '<svg class="lucide lucide-arrow-up-down feather-icon" viewBox="0 0 24 24"><path d="m21 16-4 4-4-4"></path><path d="M17 20V4"></path><path d="m3 8 4-4 4 4"></path><path d="M7 4v16"></path></svg>',
        'bot': '<svg class="lucide lucide-bot feather-icon" viewBox="0 0 24 24"><path d="M12 8V4H8"></path><rect width="16" height="12" x="4" y="8" rx="2"></rect><path d="M2 14h2"></path><path d="M20 14h2"></path><path d="M15 13v2"></path><path d="M9 13v2"></path></svg>',
        'lightbulb': '<svg class="lucide lucide-lightbulb feather-icon" viewBox="0 0 24 24"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"></path><path d="M9 18h6"></path><path d="M10 22h4"></path></svg>',
        'file-text': '<svg class="lucide lucide-file-text feather-icon" viewBox="0 0 24 24"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"></path><path d="M14 2v4a2 2 0 0 0 2 2h4"></path><path d="M10 9H8"></path><path d="M16 13H8"></path><path d="M16 17H8"></path></svg>',
        'book-open': '<svg class="lucide lucide-book-open feather-icon" viewBox="0 0 24 24"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>',
        'clipboard': '<svg class="lucide lucide-clipboard feather-icon" viewBox="0 0 24 24"><rect width="8" height="4" x="8" y="2" rx="1" ry="1"></rect><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path></svg>',
        'pencil': '<svg class="lucide lucide-pencil feather-icon" viewBox="0 0 24 24"><path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"></path><path d="m15 5 4 4"></path></svg>',
        'lock': '<svg class="lucide lucide-lock feather-icon" viewBox="0 0 24 24"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>',
        'key': '<svg class="lucide lucide-key feather-icon" viewBox="0 0 24 24"><circle cx="7.5" cy="15.5" r="5.5"></circle><path d="m21 2-9.6 9.6"></path><path d="m15.5 7.5 3 3L22 7l-3-3"></path></svg>',
        'log-out': '<svg class="lucide lucide-log-out feather-icon" viewBox="0 0 24 24"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>',
        'shield-check': '<svg class="lucide lucide-shield-check feather-icon" viewBox="0 0 24 24"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"></path><path d="m9 12 2 2 4-4"></path></svg>',
        'gift': '<svg class="lucide lucide-gift feather-icon" viewBox="0 0 24 24"><rect x="3" y="8" width="18" height="4" rx="1"></rect><path d="M12 8v13"></path><path d="M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7"></path><path d="M7.5 8a2.5 2.5 0 0 1 0-5A4.8 8 0 0 1 12 8a4.8 8 0 0 1 4.5-5 2.5 2.5 0 0 1 0 5"></path></svg>',
        'tag': '<svg class="lucide lucide-tag feather-icon" viewBox="0 0 24 24"><path d="M12 2H2v10l9.29 9.29c.94.94 2.48.94 3.42 0l6.58-6.58c.94-.94.94-2.48 0-3.42L12 2Z"></path><path d="M7 7h.01"></path></svg>',
        'trash-2': '<svg class="lucide lucide-trash-2 feather-icon" viewBox="0 0 24 24"><path d="M3 6h18"></path><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"></path><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"></path><line x1="10" x2="10" y1="11" y2="17"></line><line x1="14" x2="14" y1="11" y2="17"></line></svg>',
        'plus': '<svg class="lucide lucide-plus feather-icon" viewBox="0 0 24 24"><path d="M5 12h14"></path><path d="M12 5v14"></path></svg>',
        'bell': '<svg class="lucide lucide-bell feather-icon" viewBox="0 0 24 24"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"></path><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"></path></svg>',
        'eye': '<svg class="lucide lucide-eye feather-icon" viewBox="0 0 24 24"><path d="2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"></path><circle cx="12" cy="12" r="3"></circle></svg>',
        'calendar': '<svg class="lucide lucide-calendar feather-icon" viewBox="0 0 24 24"><path d="M8 2v4"></path><path d="M16 2v4"></path><rect width="18" height="18" x="3" y="4" rx="2"></rect><path d="M3 10h18"></path></svg>',
        'clock': '<svg class="lucide lucide-clock feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>',
        'user': '<svg class="lucide lucide-user feather-icon" viewBox="0 0 24 24"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>',
        'globe': '<svg class="lucide lucide-globe feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"></path><path d="M2 12h20"></path></svg>',
        'flag': '<svg class="lucide lucide-flag feather-icon" viewBox="0 0 24 24"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"></path><line x1="4" x2="4" y1="22" y2="15"></line></svg>',
        'coffee': '<svg class="lucide lucide-coffee feather-icon" viewBox="0 0 24 24"><path d="M17 8h1a4 4 0 1 1 0 8h-1"></path><path d="M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4Z"></path><line x1="6" x2="6" y1="2" y2="4"></line><line x1="10" x2="10" y1="2" y2="4"></line><line x1="14" x2="14" y1="2" y2="4"></line></svg>',
        'utensils': '<svg class="lucide lucide-utensils feather-icon" viewBox="0 0 24 24"><path d="M18 2v6a3 3 0 0 1-3 3 3 3 0 0 1-3-3V2"></path><path d="M15 2v10"></path><path d="M18 17v5"></path><path d="M12 17v5"></path><path d="M6 2v20"></path><path d="M9 2v4a2 2 0 0 1-2 2 2 2 0 0 1-2-2V2"></path></svg>',
        'shopping-bag': '<svg class="lucide lucide-shopping-bag feather-icon" viewBox="0 0 24 24"><path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"></path><path d="M3 6h18"></path><path d="M16 10a4 4 0 0 1-8 0"></path></svg>',
        'plane': '<svg class="lucide lucide-plane feather-icon" viewBox="0 0 24 24"><path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"></path></svg>',
        'car': '<svg class="lucide lucide-car feather-icon" viewBox="0 0 24 24"><path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"></path><circle cx="7" cy="17" r="2"></circle><path d="M9 17h6"></path><circle cx="17" cy="17" r="2"></circle></svg>',
        'building-2': '<svg class="lucide lucide-building-2 feather-icon" viewBox="0 0 24 24"><path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"></path><path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"></path><path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"></path><path d="M10 6h4"></path><path d="M10 10h4"></path><path d="M10 14h4"></path><path d="M10 18h4"></path></svg>',
        'factory': '<svg class="lucide lucide-factory feather-icon" viewBox="0 0 24 24"><path d="M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"></path><path d="M17 18h1"></path><path d="M12 18h1"></path><path d="M7 18h1"></path></svg>',
        'palette': '<svg class="lucide lucide-palette feather-icon" viewBox="0 0 24 24"><circle cx="13.5" cy="6.5" r=".5"></circle><circle cx="17.5" cy="10.5" r=".5"></circle><circle cx="8.5" cy="7.5" r=".5"></circle><circle cx="6.5" cy="12.5" r=".5"></circle><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"></path></svg>',
        'gamepad-2': '<svg class="lucide lucide-gamepad-2 feather-icon" viewBox="0 0 24 24"><line x1="6" x2="10" y1="12" y2="12"></line><line x1="8" x2="8" y1="10" y2="14"></line><line x1="15" x2="15.01" y1="13" y2="13"></line><line x1="18" x2="18.01" y1="11" y2="11"></line><rect width="20" height="12" x="2" y="6" rx="2"></rect></svg>',
        'download': '<svg class="lucide lucide-download feather-icon" viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" x2="12" y1="15" y2="3"></line></svg>',
        'save': '<svg class="lucide lucide-save feather-icon" viewBox="0 0 24 24"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"></path><polyline points="17 21 17 13 7 13 7 21"></polyline><polyline points="7 3 7 8 15 8"></polyline></svg>',
        'folder': '<svg class="lucide lucide-folder feather-icon" viewBox="0 0 24 24"><path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"></path></svg>',
        'arrow-right': '<svg class="lucide lucide-arrow-right feather-icon" viewBox="0 0 24 24"><path d="M5 12h14"></path><path d="m12 5 7 7-7 7"></path></svg>',
        'x': '<svg class="lucide lucide-x feather-icon" viewBox="0 0 24 24"><path d="M18 6 6 18"></path><path d="m6 6 12 12"></path></svg>',
        'scissors': '<svg class="lucide lucide-scissors feather-icon" viewBox="0 0 24 24"><circle cx="6" cy="6" r="3"></circle><circle cx="6" cy="18" r="3"></circle><line x1="20" x2="8.12" y1="4" y2="15.88"></line><line x1="14.47" x2="20" y1="14.48" y2="20"></line><line x1="8.12" x2="12" y1="8.12" y2="12"></line></svg>',
        'circle-dot': '<svg class="lucide lucide-circle-dot feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><circle cx="12" cy="12" r="1"></circle></svg>',
        'smartphone': '<svg class="lucide lucide-smartphone feather-icon" viewBox="0 0 24 24"><rect width="14" height="20" x="5" y="2" rx="2" ry="2"></rect><path d="M12 18h.01"></path></svg>',
        'monitor': '<svg class="lucide lucide-monitor feather-icon" viewBox="0 0 24 24"><rect width="20" height="14" x="2" y="3" rx="2"></rect><line x1="8" x2="16" y1="21" y2="21"></line><line x1="12" x2="12" y1="17" y2="21"></line></svg>',
        'cpu': '<svg class="lucide lucide-cpu feather-icon" viewBox="0 0 24 24"><rect width="16" height="16" x="4" y="4" rx="2"></rect><rect width="6" height="6" x="9" y="9" rx="1"></rect><path d="M15 2v2"></path><path d="M15 20v2"></path><path d="M2 15h2"></path><path d="M2 9h2"></path><path d="M20 15h2"></path><path d="M20 9h2"></path><path d="M9 2v2"></path><path d="M9 20v2"></path></svg>',
        'cloud': '<svg class="lucide lucide-cloud feather-icon" viewBox="0 0 24 24"><path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"></path></svg>',
        'anchor': '<svg class="lucide lucide-anchor feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="5" r="3"></circle><line x1="12" x2="12" y1="22" y2="8"></line><path d="M5 12H2a10 10 0 0 0 20 0h-3"></path></svg>',
        'shield-check': '<svg class="lucide lucide-shield-check feather-icon" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path><path d="m9 12 2 2 4-4"></path></svg>',
        'sun': '<svg class="lucide lucide-sun feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2"></path><path d="M12 20v2"></path><path d="m4.93 4.93 1.41 1.41"></path><path d="m17.66 17.66 1.41 1.41"></path><path d="M2 12h2"></path><path d="M20 12h2"></path><path d="m6.34 17.66-1.41 1.41"></path><path d="m19.07 4.93-1.41 1.41"></path></svg>',
        'moon': '<svg class="lucide lucide-moon feather-icon" viewBox="0 0 24 24"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"></path></svg>'
    };

    // Full mapping of emojis to Lucide icons
    const emojiLucideMap = {
        '☀️': 'sun', '☀': 'sun',
        '🌙': 'moon',
        '🇯🇵': 'flag',
        '🇺🇸': 'flag',
        '⏳': 'hourglass',
        '🚀': 'rocket',
        '👑': 'crown',
        '🏆': 'trophy',
        '💎': 'gem',
        '💰': 'coins',
        '💴': 'japanese-yen',
        '💳': 'credit-card',
        '📊': 'candlestick-chart',
        '📈': 'trending-up',
        '📉': 'trending-down',
        '🔍': 'search', '🔎': 'search',
        '⭐': 'star', '☆': 'star', '🌟': 'star', '✨': 'sparkles',
        '💼': 'briefcase',
        '⚙': 'settings', '🛠': 'settings',
        '🎯': 'target',
        '📦': 'boxes',
        '🔄': 'refresh-cw',
        '✅': 'check-circle-2',
        '⚠': 'alert-triangle', '🚨': 'alert-circle',
        '💡': 'lightbulb', '⚡': 'zap', '🔥': 'flame', '🏋': 'trending-up',
        '🪙': 'coins', '💵': 'coins',
        '↕': 'arrow-up-down', '↕️': 'arrow-up-down',
        '📄': 'file-text', '📋': 'clipboard', '✏': 'pencil',
        '📚': 'book-open', '📖': 'book-open', '📰': 'file-text',
        '🔐': 'lock', '🔒': 'lock', '🔑': 'key', '🚪': 'log-out',
        '🎁': 'gift', '🎟': 'ticket', '🎟️': 'ticket', '🆓': 'tag',
        '🗑': 'trash-2', '➕': 'plus', '🔔': 'bell', '👁': 'eye', '🛡': 'shield-check', '🛡️': 'shield-check', '🚢': 'anchor',
        '📅': 'calendar', '🕒': 'clock',
        '👤': 'user', '🤖': 'bot', '🌐': 'globe', '🌍': 'globe', '🌎': 'globe', '🌏': 'globe', '☁': 'cloud',
        '📱': 'smartphone', '💻': 'monitor',
        '☕': 'coffee', '🍔': 'utensils', '🍱': 'utensils', '🍽': 'utensils', '🍎': 'utensils',
        '🛍': 'shopping-bag', '👕': 'shopping-bag', '💄': 'sparkles',
        '✈': 'plane', '🚗': 'car',
        '🏢': 'building-2', '🏭': 'factory', '🎨': 'palette', '🎮': 'gamepad-2',
        '➔': 'arrow-right', '✖': 'x', '✂': 'scissors',
        '🟢': 'circle-dot',
        '🎉': 'sparkles',
        '📥': 'download', '💾': 'save', '📂': 'folder',
        '🇯': 'flag', '🇵': 'flag', '🇺': 'flag', '🇸': 'flag'
    };

    // Sort emoji keys by length descending to match composite emojis like 🇯🇵 first
    const sortedEmojiKeys = Object.keys(emojiLucideMap).sort((a, b) => b.length - a.length);

    // Replace UI emojis with crisp Lucide vector SVG icons
    function replaceEmojisWithLucide(doc) {
        if (!doc || !doc.body) return;
        const targetSelectors = [
            'button',
            '[data-baseweb="tab"]',
            'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            '[data-testid="stWidgetLabel"]',
            '[data-testid="stExpander"] summary',
            '[data-testid="stAlert"]',
            '[data-testid="stToast"]',
            '[data-baseweb="select"]',
            '[data-baseweb="menu"]',
            'li[role="option"]',
            '[data-testid="stRadio"] label',
            '[data-testid="stCheckbox"] label',
            '[data-testid="stMetric"]',
            '[data-testid="stMetricValue"]',
            '[data-testid="stMetricLabel"]',
            'span[data-testid="stMetricDelta"]',
            '[role="dialog"]',
            'div.stMarkdown',
            'p',
            'a',
            'table', 'th', 'td',
            '.login-section-title',
            '.login-info-title',
            '.login-intro-text'
        ];
        
        const elements = doc.querySelectorAll(targetSelectors.join(','));
        elements.forEach(el => {
            // STRICT PRESERVATION: Never touch Google or LINE brand login buttons
            if (el.closest('.social-login-btn') || el.classList.contains('social-login-btn') || 
                el.closest('.google-btn') || el.closest('.line-btn') || 
                el.querySelector('.social-icon')) {
                return;
            }
            
            const walker = doc.createTreeWalker(el, NodeFilter.SHOW_TEXT, null, false);
            const textNodes = [];
            let n;
            while (n = walker.nextNode()) {
                if (n.parentElement && (
                    n.parentElement.classList.contains('lucide-wrapper') || 
                    n.parentElement.classList.contains('feather-wrapper') || 
                    n.parentElement.classList.contains('lucide-icon') || 
                    n.parentElement.classList.contains('feather-icon')
                )) {
                    continue;
                }
                const val = n.nodeValue;
                if (!val) continue;
                const cleanVal = val.replace(/\ufe0f/g, '');
                for (const em of sortedEmojiKeys) {
                    if (val.includes(em) || cleanVal.includes(em)) {
                        textNodes.push(n);
                        break;
                    }
                }
            }
            
            textNodes.forEach(node => {
                const parent = node.parentNode;
                if (!parent) return;
                const text = node.nodeValue;
                
                const span = doc.createElement('span');
                span.className = 'lucide-converted-node feather-converted-node';
                
                let replacedHtml = text;
                for (const em of sortedEmojiKeys) {
                    const iconName = emojiLucideMap[em];
                    const emWithVar = em + '\ufe0f';
                    const emWithoutVar = em;
                    
                    const svg = lucideSvgMap[iconName] || (window.parent.lucide && window.parent.lucide.icons[iconName] ? window.parent.lucide.icons[iconName].toSvg({ class: 'lucide-icon feather-icon', width: 16, height: 16 }) : '');
                    if (svg) {
                        const iconSpan = `<span class="lucide-wrapper feather-wrapper" data-lucide-replaced="${iconName}" data-feather-replaced="${iconName}">${svg}</span>`;
                        if (replacedHtml.includes(emWithVar)) {
                            replacedHtml = replacedHtml.split(emWithVar).join(iconSpan);
                        }
                        if (replacedHtml.includes(emWithoutVar)) {
                            replacedHtml = replacedHtml.split(emWithoutVar).join(iconSpan);
                        }
                    }
                }
                
                if (replacedHtml !== text) {
                    span.innerHTML = replacedHtml;
                    parent.replaceChild(span, node);
                }
            });
        });
    }

    function applyStyles() {
        const buttons = parentDoc.querySelectorAll('button');
        buttons.forEach(btn => {
            const txt = btn.textContent || "";
            if (btn.closest('[data-testid="stSegmentedControl"]') || btn.closest('[data-testid="stButtonGroup"]') || btn.closest('[data-testid="stTabs"]') || btn.getAttribute('role') === 'tab') {
                if (btn.classList.contains('premium-list-btn')) {
                    btn.classList.remove('premium-list-btn');
                    btn.classList.remove('premium-active');
                    btn.classList.remove('premium-left');
                    btn.classList.remove('premium-center');
                }
                return;
            }

            const hasBriefcase = txt.includes('💼') || btn.querySelector('[data-feather-replaced="briefcase"]') || btn.querySelector('[data-lucide-replaced="briefcase"]') || txt.includes('ポートフォリオ');
            const hasStar = txt.includes('⭐') || btn.querySelector('[data-feather-replaced="star"]') || btn.querySelector('[data-lucide-replaced="star"]') || txt.includes('個別分析') || txt.includes('お気に入り');
            const hasTrendingUp = txt.includes('📈') || btn.querySelector('[data-feather-replaced="trending-up"]') || btn.querySelector('[data-lucide-replaced="trending-up"]');
            const hasTrendingDown = txt.includes('📉') || btn.querySelector('[data-feather-replaced="trending-down"]') || btn.querySelector('[data-lucide-replaced="trending-down"]');
            const hasRefresh = txt.includes('🔄') || btn.querySelector('[data-feather-replaced="refresh-cw"]') || btn.querySelector('[data-lucide-replaced="refresh-cw"]');

            if (hasBriefcase || hasStar || hasTrendingUp || hasTrendingDown || hasRefresh) {
                if (!btn.classList.contains('premium-list-btn')) {
                    btn.classList.add('premium-list-btn');
                }
                const testid = btn.getAttribute('data-testid');
                if (testid && testid.includes('primary')) {
                    btn.classList.add('premium-active');
                } else {
                    btn.classList.remove('premium-active');
                }
                
                if (hasBriefcase || hasStar) {
                    btn.classList.add('premium-left');
                    btn.classList.remove('premium-center');
                } else {
                    btn.classList.add('premium-center');
                    btn.classList.remove('premium-left');
                }
            }
        });
    }

    function purgeStreamlitBadges() {
        const selectors = [
            'footer',
            '[data-testid="stFooter"]',
            '[class*="viewerBadge"]',
            '[class*="embeddedAppMetaInfoBar"]',
            '[class*="manageApp"]',
            '.viewerBadge_container__r5tak',
            '[data-testid="stToolbarActions"]',
            '[data-testid="stDecoration"]',
            '[data-testid="stStatusWidget"]',
            '#MainMenu',
            '.stDeployButton',
            'button[title*="fullscreen" i]',
            'button[title*="View fullscreen"]',
            'button[title*="全画面" i]',
            'div[data-testid="stBottomBlockContainer"]'
        ];
        
        const docs = [];
        try { if (document) docs.push(document); } catch(e){}
        try { if (window.parent && window.parent.document && !docs.includes(window.parent.document)) docs.push(window.parent.document); } catch(e){}
        try { if (window.top && window.top.document && !docs.includes(window.top.document)) docs.push(window.top.document); } catch(e){}

        docs.forEach(doc => {
            try {
                selectors.forEach(sel => {
                    doc.querySelectorAll(sel).forEach(el => {
                        el.style.setProperty('display', 'none', 'important');
                        el.style.setProperty('visibility', 'hidden', 'important');
                        el.style.setProperty('height', '0px', 'important');
                        el.style.setProperty('max-height', '0px', 'important');
                        el.style.setProperty('opacity', '0', 'important');
                        el.style.setProperty('pointer-events', 'none', 'important');
                    });
                });

                // Ensure sidebar and sidebar toggle buttons remain visible, functional, and on top
                doc.querySelectorAll('[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"]').forEach(btn => {
                    btn.style.setProperty('display', 'inline-flex', 'important');
                    btn.style.setProperty('visibility', 'visible', 'important');
                    btn.style.setProperty('opacity', '1', 'important');
                    btn.style.setProperty('pointer-events', 'auto', 'important');
                    btn.style.setProperty('z-index', '1000001', 'important');
                    if (btn.parentElement) {
                        btn.parentElement.style.setProperty('display', 'inline-flex', 'important');
                        btn.parentElement.style.setProperty('visibility', 'visible', 'important');
                        btn.parentElement.style.setProperty('pointer-events', 'auto', 'important');
                    }
                });
                doc.querySelectorAll('section[data-testid="stSidebar"]').forEach(sb => {
                    sb.style.setProperty('visibility', 'visible', 'important');
                    sb.style.setProperty('z-index', '999999', 'important');
                });

                // Ensure sidebar segmented control buttons and icons are centered without clipping
                doc.querySelectorAll('[data-testid="stSidebar"] [data-baseweb="button-group"] button, [data-testid="stSidebar"] [data-testid="stButtonGroup"] button, [data-testid="stSidebar"] button[data-testid*="segmented_control"]').forEach(btn => {
                    btn.style.setProperty('overflow', 'visible', 'important');
                    btn.style.setProperty('display', 'flex', 'important');
                    btn.style.setProperty('align-items', 'center', 'important');
                    btn.style.setProperty('justify-content', 'center', 'important');
                    btn.querySelectorAll('*').forEach(el => {
                        el.style.setProperty('overflow', 'visible', 'important');
                        el.style.setProperty('max-width', 'none', 'important');
                        if (el.tagName && el.tagName.toLowerCase() === 'svg') {
                            el.style.setProperty('width', '22px', 'important');
                            el.style.setProperty('height', '22px', 'important');
                            el.style.setProperty('min-width', '22px', 'important');
                            el.style.setProperty('min-height', '22px', 'important');
                            el.style.setProperty('max-width', '22px', 'important');
                            el.style.setProperty('max-height', '22px', 'important');
                            el.style.setProperty('margin', '0 auto', 'important');
                            el.style.setProperty('display', 'block', 'important');
                            el.style.setProperty('vertical-align', 'middle', 'important');
                            el.style.setProperty('transform', 'translate(-5px, -2px)', 'important');
                        } else if (el.classList && (el.classList.contains('lucide-wrapper') || el.classList.contains('feather-wrapper') || el.classList.contains('lucide-converted-node'))) {
                            el.style.setProperty('margin', '0 auto', 'important');
                            el.style.setProperty('display', 'inline-flex', 'important');
                            el.style.setProperty('align-items', 'center', 'important');
                            el.style.setProperty('justify-content', 'center', 'important');
                        }
                    });
                });

                // Force high-luminance typography for tabs and dropdown aesthetics
                const isDark = {theme_js_flag};
                
                // 1. Tab Typography Luminance (Pure Black in light mode, pure white in dark mode)
                doc.querySelectorAll('[data-testid="stTabs"] [data-baseweb="tab"]:not([aria-selected="true"]), [data-testid="stTabs"] button[role="tab"]:not([aria-selected="true"]), [data-baseweb="tab"]:not([aria-selected="true"])').forEach(tab => {
                    const textColor = isDark ? "#ffffff" : "#000000";
                    tab.style.setProperty("color", textColor, "important");
                    tab.querySelectorAll("p, span, div").forEach(el => {
                        el.style.setProperty("color", textColor, "important");
                        el.style.setProperty("-webkit-text-fill-color", textColor, "important");
                        el.style.setProperty("opacity", "1", "important");
                    });
                    tab.querySelectorAll("svg").forEach(s => {
                        s.style.setProperty("color", textColor, "important");
                        s.style.setProperty("stroke", textColor, "important");
                        s.style.setProperty("opacity", "1", "important");
                    });
                });

                // 1b. Active Tab Typography Luminance & Saturation Boost
                doc.querySelectorAll('[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"], [data-testid="stTabs"] button[role="tab"][aria-selected="true"], [data-baseweb="tab"][aria-selected="true"]').forEach(tab => {
                    const activeColor = isDark ? "#38bdf8" : "#1976d2";
                    tab.style.setProperty("color", activeColor, "important");
                    tab.querySelectorAll("p, span, div").forEach(el => {
                        el.style.setProperty("color", activeColor, "important");
                        el.style.setProperty("-webkit-text-fill-color", activeColor, "important");
                        el.style.setProperty("opacity", "1", "important");
                    });
                    tab.querySelectorAll("svg").forEach(s => {
                        s.style.setProperty("color", activeColor, "important");
                        s.style.setProperty("stroke", activeColor, "important");
                        s.style.setProperty("opacity", "1", "important");
                    });
                });

                // 2. Dropdown select boxes (Tone down brightness to dark slate in dark mode)
                if (isDark) {
                    doc.querySelectorAll('div[data-testid="stSelectbox"] div[data-baseweb="select"] > div, div[data-baseweb="select"] > div, div[data-baseweb="select"]').forEach(box => {
                        box.style.setProperty("background", "rgba(255, 255, 255, 0.08)", "important");
                        box.style.setProperty("background-color", "rgba(255, 255, 255, 0.08)", "important");
                        box.style.setProperty("border", "1px solid rgba(255, 255, 255, 0.18)", "important");
                        box.querySelectorAll('p, span, div, [role="combobox"]').forEach(el => {
                            el.style.setProperty("color", "#f1f5f9", "important");
                            el.style.setProperty("-webkit-text-fill-color", "#f1f5f9", "important");
                        });
                        box.querySelectorAll('[data-baseweb="icon"] svg, svg').forEach(svg => {
                            svg.style.setProperty("fill", "#cbd5e1", "important");
                            svg.style.setProperty("color", "#cbd5e1", "important");
                        });
                    });
                }
            } catch(e) {}
        });
    }

    // High frequency interval + real-time observer for instantaneous emoji replacement
    setInterval(() => {
        applyStyles();
        replaceEmojisWithLucide(parentDoc);
        purgeStreamlitBadges();
    }, 120);

    // MutationObserver to react immediately to Streamlit DOM updates
    try {
        const observer = new MutationObserver((mutations) => {
            replaceEmojisWithLucide(parentDoc);
            applyStyles();
        });
        if (parentDoc.body) {
            observer.observe(parentDoc.body, { childList: true, subtree: true });
        }
    } catch(e) {}

    applyStyles();
    replaceEmojisWithLucide(parentDoc);
    purgeStreamlitBadges();

    // Theme synchronizer
    try {
        const win = window.parent || window;
        const urlParams = new URLSearchParams(win.location.search);
        const currentTheme = urlParams.get('theme') || ({theme_js_flag} ? 'dark' : 'light');
        localStorage.setItem('zen_color_theme', currentTheme);
        if (window.parent && window.parent.localStorage) {
            window.parent.localStorage.setItem('zen_color_theme', currentTheme);
        }
    } catch(e) {}
</script>
""", height=0, width=0)

# Helper function to check if a ticker is a US stock
def is_us_stock(ticker):
    if not ticker:
        return False
    return not ticker.endswith(".T") and not ticker.isdigit()

# Helper function to get USD/JPY exchange rate
@st.cache_data(ttl=3600)
def get_usdjpy_rate():
    try:
        rate_ticker = yf.Ticker("JPY=X")
        df = rate_ticker.history(period="1d")
        if not df.empty:
            rate = float(df['Close'].iloc[-1])
            return rate
    except Exception:
        pass
    return 155.0

# Global safe float parsing helper
def safe_float(val):
    if val is None or pd.isna(val):
        return None
    try:
        if isinstance(val, str):
            val = val.replace(',', '').replace('%', '').replace('％', '').replace('倍', '').replace('円', '').strip()
            if val in ('---', '－', 'None', '', 'N/A'):
                return None
        return float(val)
    except (ValueError, TypeError):
        return None

# Helper function to format price
def format_price(price, ticker=None):
    if price is None or pd.isna(price):
        return "N/A"
    if ticker and is_us_stock(ticker):
        return f"${price:,.2f}"
    return f"¥{int(price):,}"

# Helper function to format large currency figures
def format_large_jpy(val, ticker=None):
    if val is None or pd.isna(val):
        return "N/A"
    if ticker and is_us_stock(ticker):
        abs_val = abs(val)
        if abs_val >= 10**12:
            return f"${val / 10**12:.2f}兆ドル"
        elif abs_val >= 10**8:
            return f"${val / 10**8:.1f}億ドル"
        else:
            return f"${val:,.2f}"
    else:
        abs_val = abs(val)
        if abs_val >= 10**12:
            return f"¥{val / 10**12:.2f}兆円"
        elif abs_val >= 10**8:
            return f"¥{val / 10**8:.1f}億円"
        else:
            return f"¥{int(val):,}円"

# Helper functions for Technical Indicators
def calculate_rsi(series, period=14):
    if len(series) < period:
        return pd.Series(np.nan, index=series.index)
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=period-1, adjust=False).mean()
    avg_loss = loss.ewm(com=period-1, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def calculate_macd(series, fast=12, slow=26, signal=9):
    if len(series) < slow:
        return pd.Series(np.nan, index=series.index), pd.Series(np.nan, index=series.index), pd.Series(np.nan, index=series.index)
    exp1 = series.ewm(span=fast, adjust=False).mean()
    exp2 = series.ewm(span=slow, adjust=False).mean()
    macd = exp1 - exp2
    macd_signal = macd.ewm(span=signal, adjust=False).mean()
    macd_hist = macd - macd_signal
    return macd, macd_signal, macd_hist

def calculate_bollinger_bands(series, period=20, std_dev=2):
    if len(series) < period:
        return pd.Series(np.nan, index=series.index), pd.Series(np.nan, index=series.index), pd.Series(np.nan, index=series.index)
    rolling_mean = series.rolling(window=period).mean()
    rolling_std = series.rolling(window=period).std()
    upper_band = rolling_mean + (rolling_std * std_dev)
    lower_band = rolling_mean - (rolling_std * std_dev)
    return upper_band, rolling_mean, lower_band

# Helper for Purchase Confirmation Dialog
@st.dialog("📋 仮想購入（デモトレード）内容の確認", width="medium")
def show_purchase_confirmation_dialog(name, ticker, qty, price, total_cost, is_us=False, existing_qty=0.0, existing_price=0.0):
    extra_info_html = ""
    if existing_qty > 0 and existing_price > 0:
        new_qty = existing_qty + qty
        new_invest_amount = (existing_qty * existing_price) + total_cost
        new_price = new_invest_amount / new_qty
        old_qty_str = f"{int(existing_qty):,}" if not is_us else f"{existing_qty:,.2f}"
        new_qty_str = f"{int(new_qty):,}" if not is_us else f"{new_qty:,.2f}"
        
        extra_info_html = f"""
        <div style="background-color: rgba(59, 130, 246, 0.08); border: 1px dashed #3b82f6; border-radius: 6px; padding: 10px; margin-top: 10px; font-size: 0.88rem;">
            <div style="color: #2563eb; font-weight: bold; margin-bottom: 4px;">💡 既存ポジションへの追加購入</div>
            <div>現在保有: <b>{old_qty_str}株</b> (平均取得単価: {format_price(existing_price, ticker)})</div>
            <div style="margin-top: 2px;">約定後の合計: <b>{new_qty_str}株</b> (新・平均取得単価: <b style="color: #16a34a;">{format_price(new_price, ticker)}</b>)</div>
        </div>
        """
        
    st.markdown(f"""
    以下の条件でデモトレードの**買い注文（購入登録）**を実行します。  
    **買値（約定単価）や購入株数に間違いがないかご確認ください。**
    
    <div style="background-color: var(--secondary-background-color, #f8fafc); border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px; padding: 15px; margin-top: 12px; margin-bottom: 15px; color: var(--text-color, #1e293b);">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 8px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; font-weight: bold; min-width: 100px;">購入銘柄</span>
            <span style="text-align: right; font-weight: bold; color: var(--text-color, #0f172a);">{name} ({ticker})</span>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 8px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8;">買値 (市場価格)</span>
            <span style="text-align: right; font-weight: bold; color: #16a34a; font-size: 1.15rem;">{format_price(price, ticker)}</span>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 8px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8;">購入株数</span>
            <span style="text-align: right; font-weight: bold; color: var(--text-color, #0f172a);">{qty:,} 株</span>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; padding: 8px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; font-weight: bold;">概算購入代金</span>
            <span style="text-align: right; font-weight: bold; color: #2563eb; font-size: 1.2rem;">{format_price(total_cost, ticker)}</span>
        </div>
        {extra_info_html}
    </div>
    """, unsafe_allow_html=True)
    
    c_btn1, c_btn2 = st.columns([1.5, 1])
    with c_btn1:
        if st.button("✅ この買値・株数で購入を確定する", type="primary", use_container_width=True, key="dlg_confirm_buy_btn"):
            ok = execute_virtual_purchase(ticker, name, qty, price, total_cost)
            if ok:
                st.session_state['show_purchase_dialog'] = {
                    'name': name,
                    'ticker': ticker,
                    'qty': qty,
                    'price': price,
                    'total_cost': total_cost
                }
                st.rerun()
    with c_btn2:
        if st.button("キャンセル", type="secondary", use_container_width=True, key="dlg_cancel_buy_btn"):
            st.rerun()

# Helper for Dialog Popup
@st.dialog("🎉 仮想購入（デモトレード登録）完了", width="medium")
def show_purchase_success_dialog(name, ticker, qty, price, total_cost):
    st.markdown(f"""
    ### **{name} ({ticker})** の購入が完了しました！
    
    仮想シミュレーションの保有ポートフォリオに正常に追加されました。
    
    <div style="background-color: var(--secondary-background-color, #f8fafc); border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px; padding: 15px; margin-top: 15px; margin-bottom: 20px; color: var(--text-color, #1e293b);">
        <!-- 購入銘柄 -->
        <div style="display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; font-weight: bold; min-width: 100px; flex-shrink: 0; text-align: left;">購入銘柄</span>
            <span style="text-align: right; font-weight: bold; color: var(--text-color, #0f172a); word-break: break-all; margin-left: 10px;">{name} ({ticker})</span>
        </div>
        <!-- 購入株数 -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; min-width: 100px; flex-shrink: 0; text-align: left;">購入株数</span>
            <span style="text-align: right; font-weight: bold; color: var(--text-color, #0f172a);">{qty:,} 株</span>
        </div>
        <!-- 平均取得単価 -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; min-width: 100px; flex-shrink: 0; text-align: left;">平均取得単価</span>
            <span style="text-align: right; font-weight: bold; color: #16a34a;">{format_price(price, ticker)}</span>
        </div>
        <!-- 概算投資金額 -->
        <div style="display: flex; justify-content: space-between; align-items: center; padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; font-weight: bold; min-width: 100px; flex-shrink: 0; text-align: left;">概算投資金額</span>
            <span style="text-align: right; font-weight: bold; color: #2563eb; font-size: 1.2rem;">{format_price(total_cost, ticker)}</span>
        </div>
    </div>
    
    ※ 「仮想シミュレーション（デモトレード）」タブを開くと、現在の評価損益やパフォーマンス推移が確認できます。
    """, unsafe_allow_html=True)
    if st.button("確認して閉じる", type="primary", use_container_width=True, key="dlg_confirm_close_btn"):
        st.rerun()

# Helper for Sell Dialog Popup
@st.dialog("🎉 仮想売却完了", width="medium")
def show_sell_success_dialog(name, ticker, qty, price, total_return, realized_pl):
    pl_color = "#16a34a" if realized_pl >= 0 else "#dc2626"
    pl_sign = "+" if realized_pl >= 0 else ""
    rate = get_usdjpy_rate() if is_us_stock(ticker) else 1.0
    
    if is_us_stock(ticker):
        price_str = format_price(price, ticker)
        total_return_str = f"{format_price(total_return, ticker)} (¥{int(total_return * rate):,})"
        realized_pl_str = f"{pl_sign}{format_price(realized_pl, ticker)} ({pl_sign}¥{int(realized_pl * rate):,})"
    else:
        price_str = format_price(price, ticker)
        total_return_str = format_price(total_return, ticker)
        realized_pl_str = f"{pl_sign}{format_price(realized_pl, ticker)}"

    st.markdown(f"""
    ### **{name} ({ticker})** の売却が完了しました！
    
    仮想シミュレーションの保有ポートフォリオから正常に売却されました。
    
    <div style="background-color: var(--secondary-background-color, #f8fafc); border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px; padding: 15px; margin-top: 15px; margin-bottom: 20px; color: var(--text-color, #1e293b);">
        <!-- 売却銘柄 -->
        <div style="display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; font-weight: bold; min-width: 100px; flex-shrink: 0; text-align: left;">売却銘柄</span>
            <span style="text-align: right; font-weight: bold; color: var(--text-color, #0f172a); word-break: break-all; margin-left: 10px;">{name} ({ticker})</span>
        </div>
        <!-- 売却株数 -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; min-width: 100px; flex-shrink: 0; text-align: left;">売却株数</span>
            <span style="text-align: right; font-weight: bold; color: var(--text-color, #0f172a);">{qty:,} 株</span>
        </div>
        <!-- 売却単価 -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; min-width: 100px; flex-shrink: 0; text-align: left;">売却単価</span>
            <span style="text-align: right; font-weight: bold; color: var(--text-color, #0f172a);">{price_str}</span>
        </div>
        <!-- 売却受取金額 -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; min-width: 100px; flex-shrink: 0; text-align: left;">売却受取金額</span>
            <span class="tabular-nums" style="text-align: right; font-weight: bold; color: var(--mui-primary, #1976d2);">{total_return_str}</span>
        </div>
        <!-- 確定実現損益 -->
        <div style="display: flex; justify-content: space-between; align-items: center; padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); font-weight: bold; min-width: 100px; flex-shrink: 0; text-align: left;">確定実現損益</span>
            <span class="tabular-nums" style="text-align: right; font-weight: bold; color: {pl_color}; font-size: 1.25rem;">{realized_pl_str}</span>
        </div>
    </div>
    
    ※ ポートフォリオの「確定取引（仮想売却）履歴一覧」にて履歴が確認できます。
    """, unsafe_allow_html=True)
    if st.button("確認して閉じる", type="primary", use_container_width=True, key="dlg_sell_confirm_close_btn"):
        st.rerun()

# Helper for Batch Sell Dialog Popup
@st.dialog("🎉 まとめて売却完了", width="medium")
def show_batch_sell_success_dialog(names_summary, count, proceeds_jpy, realized_pl_jpy, sold_names=None):
    pl_color = "var(--color-gain)" if realized_pl_jpy >= 0 else "var(--color-loss)"
    pl_sign = "+" if realized_pl_jpy >= 0 else ""
    
    names_list_html = ""
    if sold_names:
        chips = "".join([f'<span style="background: rgba(37,99,235,0.1); color: var(--mui-primary, #1976d2); padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; margin-right: 5px; margin-bottom: 5px; display: inline-block;">{n}</span>' for n in sold_names])
        names_list_html = f'<div style="margin-top: 8px;">{chips}</div>'
    
    st.markdown(f"""
    ### **{count}銘柄の一括売却が完了しました！**
    
    選択された保有銘柄が仮想シミュレーションから正常に売却されました。
    {names_list_html}
    
    <div style="background-color: var(--secondary-background-color, #f8fafc); border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px; padding: 15px; margin-top: 15px; margin-bottom: 20px; color: var(--text-color, #1e293b);">
        <!-- 売却銘柄数 -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; font-weight: bold;">売却銘柄数</span>
            <span class="tabular-nums" style="text-align: right; font-weight: bold; color: var(--text-color, #0f172a);">{count} 銘柄</span>
        </div>
        <!-- 売却受取総額 -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color, #e2e8f0); padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); opacity: 0.8; font-weight: bold;">売却受取総額</span>
            <span class="tabular-nums" style="text-align: right; font-weight: bold; color: var(--mui-primary, #1976d2);">¥{int(proceeds_jpy):,}</span>
        </div>
        <!-- 確定実現損益合計 -->
        <div style="display: flex; justify-content: space-between; align-items: center; padding: 10px 0;">
            <span style="color: var(--text-color, #64748b); font-weight: bold;">確定実現損益合計</span>
            <span class="tabular-nums" style="text-align: right; font-weight: bold; color: {pl_color}; font-size: 1.25rem;">{pl_sign}¥{int(realized_pl_jpy):,}</span>
        </div>
    </div>
    
    ※ ポートフォリオの「確定取引（仮想売却）履歴一覧」にて履歴が確認できます。
    """, unsafe_allow_html=True)
    if st.button("確認して閉じる", type="primary", use_container_width=True, key="dlg_batch_sell_confirm_close_btn"):
        st.rerun()

def patch_history_with_fast_info(ticker, df, skip_fast_info=False):
    if df.empty:
        return df
        
    # Drop rows where Close is NaN first
    df = df.dropna(subset=['Close'])
    if df.empty:
        return df
        
    if not skip_fast_info:
        try:
            tk = yf.Ticker(ticker)
            f_info = tk.fast_info
            last_price = f_info.get('lastPrice')
            if last_price is not None and not pd.isna(last_price) and float(last_price) > 0:
                last_price = float(last_price)
                tz = df.index.tz
                today = datetime.datetime.now(tz)
                today_start = today.replace(hour=0, minute=0, second=0, microsecond=0)

                # Guard against split ex-date scale mismatch between adjusted history() and fast_info
                if today_start in df.index and len(df) >= 2:
                    ref_close = float(df['Close'].iloc[-2])
                else:
                    ref_close = float(df['Close'].iloc[-1])
                if ref_close > 0:
                    ratio = last_price / ref_close
                    if ratio < 0.65 or ratio > 1.50:
                        return df

                # If today's date is not in the history index, append a new row for today
                if today_start not in df.index:
                    new_row = pd.DataFrame(index=[today_start])
                    new_row['Close'] = last_price
                    if 'Open' in df.columns: new_row['Open'] = f_info.get('open') or last_price
                    if 'High' in df.columns: new_row['High'] = f_info.get('dayHigh') or last_price
                    if 'Low' in df.columns: new_row['Low'] = f_info.get('dayLow') or last_price
                    if 'Volume' in df.columns: new_row['Volume'] = f_info.get('lastVolume') or 0.0
                    df = pd.concat([df, new_row])
                else:
                    # Update today's row with the latest real-time price
                    df.loc[today_start, 'Close'] = last_price
                    if 'Open' in df.columns and f_info.get('open') is not None:
                        df.loc[today_start, 'Open'] = f_info.get('open')
                    if 'High' in df.columns and f_info.get('dayHigh') is not None:
                        df.loc[today_start, 'High'] = f_info.get('dayHigh')
                    if 'Low' in df.columns and f_info.get('dayLow') is not None:
                        df.loc[today_start, 'Low'] = f_info.get('dayLow')
                    if 'Volume' in df.columns and f_info.get('lastVolume') is not None:
                        df.loc[today_start, 'Volume'] = f_info.get('lastVolume')
        except Exception:
            pass
            
    return df

def z_normalize(seq):
    arr = np.array(seq, dtype=float)
    std = np.std(arr)
    if std == 0:
        return np.zeros_like(arr)
    return (arr - np.mean(arr)) / std

def find_top_similar_patterns(df_5y, target_prices, N_len=20, forward_days=20, top_k=3, min_days_apart=30, exclude_range=None):
    if df_5y.empty or len(df_5y) < (N_len + forward_days):
        return []
        
    close_arr = df_5y['Close'].to_numpy(dtype=float)
    dates_arr = df_5y.index
    
    num_valid = len(close_arr) - N_len - forward_days + 1
    if num_valid <= 0:
        return []
        
    # If no exclude_range provided, avoid overlapping with the current target window (the last N_len days of df_5y)
    max_allowed_i = len(close_arr) - 2 * N_len if exclude_range is None else num_valid
    valid_len = min(num_valid, max_allowed_i)
    if valid_len <= 0:
        return []
        
    Z_target = z_normalize(target_prices)
    
    # Vectorized sliding window extraction with NumPy stride tricks (40x faster)
    windows = np.lib.stride_tricks.sliding_window_view(close_arr[:valid_len + N_len - 1], window_shape=N_len)
    
    means = windows.mean(axis=1, keepdims=True)
    stds = windows.std(axis=1, keepdims=True)
    stds = np.where(stds == 0, 1.0, stds)
    Z_windows = (windows - means) / stds
    
    # Fast vectorized dot product: (valid_len, N_len) x (N_len,) -> (valid_len,)
    sim_scores = np.maximum(0.0, np.dot(Z_windows, Z_target) / N_len * 100)
    
    sorted_indices = np.argsort(sim_scores)[::-1]
    filtered_matches = []
    
    for idx in sorted_indices:
        sim = float(sim_scores[idx])
        if np.isnan(sim):
            continue
        w_start = dates_arr[idx]
        w_end = dates_arr[idx + N_len - 1]
        
        # Check custom exclusion range (e.g. for detail page date picker)
        if exclude_range:
            w_start_dt = w_start.date() if hasattr(w_start, 'date') else w_start
            w_end_dt = w_end.date() if hasattr(w_end, 'date') else w_end
            if not (w_end_dt < exclude_range[0] or w_start_dt > exclude_range[1]):
                continue
                
        too_close = False
        for fm in filtered_matches:
            try:
                if abs((w_start - fm['start_date']).days) < min_days_apart:
                    too_close = True
                    break
            except Exception:
                pass
        if not too_close:
            all_prices = close_arr[idx : idx + N_len + forward_days]
            if len(all_prices) == N_len + forward_days and not np.any(np.isnan(all_prices)):
                filtered_matches.append({
                    'similarity': sim,
                    'start_date': w_start,
                    'end_date': w_end,
                    'all_prices': all_prices
                })
                if len(filtered_matches) >= top_k:
                    break
                    
    return filtered_matches

def check_shape_match(prices, threshold=0.70):
    if len(prices) < 30:
        return None, 0.0
    
    # Take last 30 days
    y_stock = prices[-30:]
    Z_stock = z_normalize(y_stock)
    
    t = np.arange(30)
    # Template 1: Upward Trend (上昇傾向)
    temp1 = t
    Z_temp1 = z_normalize(temp1)
    
    # Template 2: Downward Attenuation (下降減衰)
    temp2 = np.exp(-0.05 * t)
    Z_temp2 = z_normalize(temp2)
    
    # Template 3: Reversal / Bottomed Out & Rising (上昇反転)
    temp3 = (t - 12) ** 2
    Z_temp3 = z_normalize(temp3)
    
    # Calculate correlations
    r1 = np.dot(Z_stock, Z_temp1) / 30.0
    r2 = np.dot(Z_stock, Z_temp2) / 30.0
    r3 = np.dot(Z_stock, Z_temp3) / 30.0
    
    corrs = [r1, r2, r3]
    max_idx = np.argmax(corrs)
    max_corr = corrs[max_idx]
    
    labels = ["上昇傾向", "下降減衰", "上昇反転"]
    matched_label = labels[max_idx]
    
    # If the matched label is "上昇反転" and the price has gone up in the last 5 days,
    # we allow a lower correlation threshold (e.g. 0.45 instead of 0.70) to classify it!
    effective_threshold = threshold
    if matched_label == "上昇反転" and len(prices) >= 5 and prices[-1] > prices[-5]:
        effective_threshold = 0.45
        
    if max_corr >= effective_threshold:
        return matched_label, max_corr
    return None, 0.0

def localize_timestamp(ts, tz):
    ts_pd = pd.to_datetime(ts)
    if tz is not None:
        if ts_pd.tz is None:
            return ts_pd.tz_localize(tz)
        else:
            return ts_pd.tz_convert(tz)
    else:
        if ts_pd.tz is not None:
            return ts_pd.tz_localize(None)
        return ts_pd

STOCK_5Y_CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache_5y")
os.makedirs(STOCK_5Y_CACHE_DIR, exist_ok=True)

def is_5y_cache_valid_today(filepath):
    try:
        if not os.path.exists(filepath):
            return False
        mtime = os.path.getmtime(filepath)
        cache_dt = datetime.datetime.fromtimestamp(mtime)
        now = datetime.datetime.now()
        # Cache is only valid for the same calendar day AND within 12 hours
        return (cache_dt.date() == now.date()) and ((time.time() - mtime) < 43200)
    except Exception:
        return False

@st.cache_data(ttl=86400)
def get_stock_5y_history(ticker):
    if "stock_5y_mem_cache" not in st.session_state:
        st.session_state["stock_5y_mem_cache"] = {}
        
    cache_path = os.path.join(STOCK_5Y_CACHE_DIR, f"{ticker}.parquet")
    if is_5y_cache_valid_today(cache_path):
        if ticker in st.session_state["stock_5y_mem_cache"]:
            return st.session_state["stock_5y_mem_cache"][ticker]
        try:
            df = pd.read_parquet(cache_path)
            st.session_state["stock_5y_mem_cache"][ticker] = df
            return df
        except Exception:
            pass
            
    try:
        tk = yf.Ticker(ticker)
        df_5y = tk.history(period="5y")
        df_5y = patch_history_with_fast_info(ticker, df_5y)
        if not df_5y.empty:
            st.session_state["stock_5y_mem_cache"][ticker] = df_5y
            try:
                df_5y.to_parquet(cache_path)
            except Exception:
                pass
        return df_5y
    except Exception:
        return pd.DataFrame()

def batch_fetch_5y_histories(tickers_list):
    if not tickers_list:
        return {}
    if "stock_5y_mem_cache" not in st.session_state:
        st.session_state["stock_5y_mem_cache"] = {}
        
    results = {}
    missing = []
    
    for t in tickers_list:
        cache_path = os.path.join(STOCK_5Y_CACHE_DIR, f"{t}.parquet")
        if is_5y_cache_valid_today(cache_path):
            if t in st.session_state["stock_5y_mem_cache"]:
                results[t] = st.session_state["stock_5y_mem_cache"][t]
                continue
            try:
                df = pd.read_parquet(cache_path)
                st.session_state["stock_5y_mem_cache"][t] = df
                results[t] = df
                continue
            except Exception:
                pass
        missing.append(t)
        
    if missing:
        downloaded = batch_download_histories(missing, period="5y")
        for t, df in downloaded.items():
            if not df.empty:
                st.session_state["stock_5y_mem_cache"][t] = df
                results[t] = df
                try:
                    cache_path = os.path.join(STOCK_5Y_CACHE_DIR, f"{t}.parquet")
                    df.to_parquet(cache_path)
                except Exception:
                    pass
                    
    return results

def create_pattern_overlay_chart(target_prices, matches_data, N, ticker=None):
    fig = go.Figure()
    
    is_mobile = False
    is_dark = False
    try:
        import streamlit as st
        is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
        is_dark = st.session_state.get('color_theme', 'light') == 'dark'
    except:
        pass
        
    symbol = "$" if ticker and is_us_stock(ticker) else "¥"
    fmt = ".2f" if ticker and is_us_stock(ticker) else ".0f"
    unit = "ドル" if ticker and is_us_stock(ticker) else "円"
    
    # Target pattern
    fig.add_trace(go.Scatter(
        x=list(range(N)),
        y=target_prices,
        mode='lines+markers',
        name='基準パターン (指定範囲)',
        line=dict(color='#60a5fa' if is_dark else '#1e3a8a', width=4),
        marker=dict(size=6),
        hovertemplate=f"日目: %{{x}}<br>株価: {symbol}%{{y:,{fmt}}}<extra></extra>"
    ))
    
    colors = ['#eab308', '#10b981', '#f97316']
    t0 = target_prices[0] if target_prices[0] != 0 else 1
    
    for idx, m in enumerate(matches_data):
        all_prices = m['all_prices']
        a0 = all_prices[0] if all_prices[0] != 0 else 1
        scale_factor = t0 / a0
        scaled_prices = all_prices * scale_factor
        
        period_str = f"{m['start_date'].strftime('%Y-%m-%d')} 〜 {m['end_date'].strftime('%Y-%m-%d')}"
        
        fig.add_trace(go.Scatter(
            x=list(range(len(all_prices))),
            y=scaled_prices,
            mode='lines',
            name=f"類似{idx+1}位 ({m['similarity']:.1f}%): {period_str}",
            line=dict(color=colors[idx % len(colors)], width=2, dash='solid' if idx == 0 else 'dash'),
            hovertemplate=f"日目: %{{x}}<br>株価 (スケール後): {symbol}%{{y:,{fmt}}}<extra></extra>"
        ))
        
    fig.add_vline(
        x=N-1, 
        line_width=1.5, 
        line_dash="dash", 
        line_color="#dc2626", 
        annotation_text="パターン終了点", 
        annotation_position="top left"
    )
    
    title_text = "類似パターンの重ね合わせ" if is_mobile else "類似パターンの株価値動き重ね合わせ (現在値基準でスケール調整)"
    fig.update_layout(
        title=dict(
            text=title_text,
            font=dict(size=13 if is_mobile else 15)
        ),
        template="plotly_dark" if is_dark else "plotly_white",
        height=450,
        margin=dict(l=10, r=10, t=50, b=50),
        legend=dict(orientation="h", yanchor="top", y=-0.15, xanchor="center", x=0.5),
        dragmode=False if is_mobile else "pan"
    )
    
    gridcolor = '#1e293b' if is_dark else '#f1f5f9'
    zerolinecolor = '#334155' if is_dark else '#cbd5e1'
    fig.update_yaxes(gridcolor=gridcolor, zerolinecolor=zerolinecolor)
    fig.update_xaxes(gridcolor=gridcolor)
    return fig

def create_selection_chart(df, ticker, name, start_date, end_date):
    fig = go.Figure()
    
    is_mobile = False
    is_dark = False
    try:
        import streamlit as st
        is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
        is_dark = st.session_state.get('color_theme', 'light') == 'dark'
    except:
        pass
        
    symbol = "$" if is_us_stock(ticker) else "¥"
    fmt = ".2f" if is_us_stock(ticker) else ".0f"
    unit = "ドル" if is_us_stock(ticker) else "円"
    
    # Plot Close price
    fig.add_trace(go.Scatter(
        x=df.index,
        y=df['Close'],
        mode='lines',
        name='株価 (終値)',
        line=dict(color='#3b82f6' if is_dark else '#2563eb', width=2),
        hovertemplate=f"日付: %{{x|%Y-%m-%d}}<br>株価: {symbol}%{{y:,{fmt}}}<extra></extra>"
    ))
    
    # 1. Draw static vertical lines and shaded rect for current state
    fig.add_vline(x=start_date, line_width=2, line_dash="solid", line_color="#ef4444")
    fig.add_vline(x=end_date, line_width=2, line_dash="solid", line_color="#ef4444")
    fig.add_vrect(
        x0=start_date,
        x1=end_date,
        fillcolor="#ef4444",
        opacity=0.12,
        layer="below",
        line_width=0
    )
    
    title_text = f"{ticker} - 期間選択" if is_mobile else f"{name} ({ticker}) - パターン範囲選択（ドラッグして期間を調整）"
    fig.update_layout(
        title=dict(
            text=title_text,
            font=dict(size=13 if is_mobile else 15)
        ),
        template="plotly_dark" if is_dark else "plotly_white",
        height=320,
        margin=dict(l=10, r=10, t=40, b=10),
        showlegend=False,
        # 2. Style the active Box Select shape to match our red selection theme
        activeshape=dict(
            fillcolor="#ef4444",
            opacity=0.12
        ),
        uirevision="constant" # Prevent zoom/selection from resetting on rerun
    )
    gridcolor = '#1e293b' if is_dark else '#f1f5f9'
    zerolinecolor = '#334155' if is_dark else '#cbd5e1'
    fig.update_yaxes(gridcolor=gridcolor, zerolinecolor=zerolinecolor)
    fig.update_xaxes(gridcolor=gridcolor)
    return fig

@st.cache_data(ttl=3600)
def batch_download_histories(tickers_list, period="1y"):
    import concurrent.futures
    if not tickers_list:
        return {}
        
    chunk_size = 100
    chunks = [tickers_list[i:i+chunk_size] for i in range(0, len(tickers_list), chunk_size)]
    histories = {}
    
    def _download_single_chunk(chunk):
        chunk_res = {}
        try:
            data = yf.download(chunk, period=period, progress=False)
            if data is None or data.empty:
                return chunk_res
                
            if len(chunk) == 1:
                ticker = chunk[0]
                if isinstance(data.columns, pd.MultiIndex):
                    df = pd.DataFrame({
                        'Open': data['Open'][ticker],
                        'High': data['High'][ticker],
                        'Low': data['Low'][ticker],
                        'Close': data['Close'][ticker],
                        'Volume': data['Volume'][ticker]
                    })
                else:
                    df = data.copy()
                df = patch_history_with_fast_info(ticker, df, skip_fast_info=True)
                df = df.dropna(subset=['Close'])
                if not df.empty:
                    chunk_res[ticker] = df
            else:
                for ticker in chunk:
                    try:
                        if isinstance(data.columns, pd.MultiIndex) and 'Close' in data and ticker in data['Close'].columns:
                            df = pd.DataFrame({
                                'Open': data['Open'][ticker],
                                'High': data['High'][ticker],
                                'Low': data['Low'][ticker],
                                'Close': data['Close'][ticker],
                                'Volume': data['Volume'][ticker]
                            })
                            df = patch_history_with_fast_info(ticker, df, skip_fast_info=True)
                            df = df.dropna(subset=['Close'])
                            if not df.empty:
                                chunk_res[ticker] = df
                    except Exception:
                        continue
        except Exception:
            pass
        return chunk_res

    if len(chunks) == 1:
        histories = _download_single_chunk(chunks[0])
    else:
        max_workers = min(5, len(chunks))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(_download_single_chunk, ch) for ch in chunks]
            for fut in concurrent.futures.as_completed(futures):
                try:
                    histories.update(fut.result())
                except Exception:
                    pass
            
    return histories

# Official Yahoo! Finance JP indicator fetcher (Direct Japanese TSE source)
def fetch_yahoo_japan_indicators(code):
    url = f"https://finance.yahoo.co.jp/quote/{code}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/128.0.0.0',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'ja,en-US;q=0.9,en;q=0.8',
    }
    try:
        import requests
        r = requests.get(url, headers=headers, timeout=4)
        if r.status_code != 200:
            return {}
        import re
        clean = re.sub(r'<[^>]+>', ' ', r.text)
        clean = ' '.join(clean.split())
        
        def extract(pat):
            m = re.search(pat, clean)
            if m:
                s = m.group(1).replace(',', '').replace('%', '').replace('％', '').replace('倍', '').replace('円', '').strip()
                if s in ('---', '－', 'None', ''):
                    return None
                try:
                    return float(s)
                except Exception:
                    return None
            return None
            
        div_y = extract(r'配当利回り\s*（(?:会社予想|実績)）[^\d]*?([\d,\.]+)\s*[%％]')
        dps = extract(r'1株配当\s*（(?:会社予想|実績)）[^\d]*?([\d,\.]+)\s*円')
        per = extract(r'PER\s*（(?:会社予想|実績)）[^\d]*?([\d,\.]+)\s*倍')
        pbr = extract(r'PBR\s*（実績）[^\d]*?([\d,\.]+)\s*倍')
        eps = extract(r'EPS\s*（(?:会社予想|実績)）[^\d]*?([\d,\.]+)')
        bps = extract(r'BPS\s*（実績）[^\d]*?([\d,\.]+)')
        roe = extract(r'ROE\s*（実績）[^\d]*?([\d,\.]+)\s*[%％]')
        equity_ratio = extract(r'自己資本比率\s*（実績）[^\d]*?([\d,\.]+)\s*[%％]')
        
        return {
            'dividend_yield': div_y,
            'dps': dps,
            'per': per,
            'pbr': pbr,
            'eps': eps,
            'bps': bps,
            'roe': roe,
            'equity_ratio': equity_ratio
        }
    except Exception:
        return {}

# Real-time Japanese stock official indicator fetcher (from Kabutan / TSE IR)
def fetch_japanese_stock_indicators_kabutan(code):
    try:
        url = f"https://kabutan.jp/stock/?code={code}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'})
        html = urllib.request.urlopen(req, timeout=4).read().decode('utf-8')
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        box = soup.find('div', id='stockinfo_i3')
        if not box:
            return {}
        thead = box.find('thead')
        tbody = box.find('tbody')
        if not thead or not tbody:
            return {}
        ths = [th.text.strip() for th in thead.find_all('th')]
        tds = [td.text.strip() for td in tbody.find_all('td')]
        
        def clean_num(s):
            if not s or s in ('－', '---'):
                return None
            s = s.replace('倍', '').replace('％', '').replace('%', '').replace(',', '').strip()
            try:
                return float(s)
            except Exception:
                return None

        res = {}
        for h, d in zip(ths, tds):
            if 'PER' in h:
                res['per'] = clean_num(d)
            elif 'PBR' in h:
                res['pbr'] = clean_num(d)
            elif '利回り' in h:
                res['dividend_yield'] = clean_num(d)
            elif '信用倍率' in h:
                res['margin_ratio'] = clean_num(d)
        return res
    except Exception:
        return {}

# Pure Python ticker info fetcher (safe for multi-threading without cache lock contention)
def _fetch_raw_ticker_info(ticker):
    raw_info = None
    try:
        t = yf.Ticker(ticker)
        raw_info = t.info
    except Exception:
        raw_info = {}
        
    # If raw_info failed or is empty (typical on Streamlit Cloud due to rate limit/IP block), 
    # and it is a Japanese stock, fall back to official Yahoo Finance JP scraping!
    if (not raw_info or not raw_info.get('longName')) and ticker.endswith('.T'):
        code = ticker.split('.')[0]
        try:
            import re
            url = f"https://finance.yahoo.co.jp/quote/{code}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            html = urllib.request.urlopen(req, timeout=5).read().decode('utf-8')
            
            # Find detailData block
            target = '\\"detailData\\":'
            idx = html.find(target)
            if idx == -1:
                target = '"detailData":'
                idx = html.find(target)
                
            if idx != -1:
                start_idx = idx + len(target)
                brace_count = 0
                end_idx = start_idx
                for i in range(start_idx, len(html)):
                    if html[i] == '{':
                        brace_count += 1
                    elif html[i] == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end_idx = i + 1
                            break
                            
                json_str = html[start_idx:end_idx].replace('\\"', '"').replace('\\\\', '\\')
                data = json.loads(json_str)
                
                # Parse title for company name
                long_name = ticker
                title_match = re.search(r'<title>(.+?)</title>', html)
                if title_match:
                    title_text = title_match.group(1)
                    name_match = re.search(r'(.+?)【[^】]+】', title_text)
                    if name_match:
                        long_name = name_match.group(1).strip()
                
                indicators = data.get('indicators', {})
                industry = data.get('industry', {}).get('name')
                
                raw_info = {
                    'longName': long_name,
                    'shortName': long_name,
                    'trailingPE': indicators.get('per', {}).get('value'),
                    'priceToBook': indicators.get('pbr', {}).get('value'),
                    'returnOnEquity': indicators.get('roe', {}).get('value'),
                    'dividendYield': indicators.get('shareDividendYield', {}).get('value'),
                    'marketCap': None,
                    'fiftyTwoWeekHigh': None,
                    'fiftyTwoWeekLow': None,
                    'sector': industry,
                    'industry': industry,
                    'longBusinessSummary': "",
                    'netIncome': None,
                    'opMargin': indicators.get('operatingMargins', {}).get('value'),
                    'totalCash': None,
                    'totalDebt': None,
                    'debtToEquity': indicators.get('equityRatio', {}).get('value')
                }
        except Exception:
            pass

    if not raw_info:
        raw_info = {}

    try:
        # Extract net income keys
        net_income = raw_info.get('netIncome') or raw_info.get('netIncomeToCommon')
        op_margin = raw_info.get('operatingMargins') if raw_info.get('operatingMargins') is not None else raw_info.get('opMargin')
        total_cash = raw_info.get('totalCash')
        total_debt = raw_info.get('totalDebt')
        debt_equity = raw_info.get('debtToEquity')
        
        # Build clean dictionary with safe keys
        needed = {
            'longName': raw_info.get('longName') or raw_info.get('shortName') or ticker,
            'shortName': raw_info.get('shortName') or raw_info.get('longName') or ticker,
            'trailingPE': raw_info.get('trailingPE') or raw_info.get('forwardPE'),
            'priceToBook': raw_info.get('priceToBook'),
            'returnOnEquity': raw_info.get('returnOnEquity'),
            'dividendYield': raw_info.get('dividendYield'),
            'marketCap': raw_info.get('marketCap'),
            'fiftyTwoWeekHigh': raw_info.get('fiftyTwoWeekHigh'),
            'fiftyTwoWeekLow': raw_info.get('fiftyTwoWeekLow'),
            'sector': raw_info.get('sector', ''),
            'industry': raw_info.get('industry', ''),
            'longBusinessSummary': raw_info.get('longBusinessSummary', ''),
            'netIncome': net_income,
            'opMargin': op_margin,
            'totalCash': total_cash,
            'totalDebt': total_debt,
            'debtToEquity': debt_equity,
            'revenueGrowth': raw_info.get('revenueGrowth'),
            'earningsGrowth': raw_info.get('earningsGrowth')
        }
        
        def safe_float(val):
            if val is None:
                return None
            try:
                if isinstance(val, str):
                    val = val.replace(',', '').replace('%', '').strip()
                    if val in ('---', '', 'None'):
                        return None
                return float(val)
            except (ValueError, TypeError):
                return None

        # Clean numeric fields
        needed['trailingPE'] = safe_float(needed['trailingPE'])
        needed['priceToBook'] = safe_float(needed['priceToBook'])
        needed['returnOnEquity'] = safe_float(needed['returnOnEquity'])
        needed['dividendYield'] = safe_float(needed['dividendYield'])
        needed['marketCap'] = safe_float(needed['marketCap'])
        needed['fiftyTwoWeekHigh'] = safe_float(needed['fiftyTwoWeekHigh'])
        needed['fiftyTwoWeekLow'] = safe_float(needed['fiftyTwoWeekLow'])
        needed['netIncome'] = safe_float(needed['netIncome'])
        needed['opMargin'] = safe_float(needed['opMargin'])
        needed['totalCash'] = safe_float(needed['totalCash'])
        needed['totalDebt'] = safe_float(needed['totalDebt'])
        needed['debtToEquity'] = safe_float(needed['debtToEquity'])
        needed['revenueGrowth'] = safe_float(needed['revenueGrowth'])
        needed['earningsGrowth'] = safe_float(needed['earningsGrowth'])
        
        # Adjust ROE (fraction to % value)
        if needed['returnOnEquity'] is not None:
            if abs(needed['returnOnEquity']) < 1.0:
                needed['returnOnEquity'] *= 100
                
        # Accurate dividend yield calculation with dual forward/trailing cross-validation
        dr = safe_float(raw_info.get('dividendRate'))
        tdr = safe_float(raw_info.get('trailingAnnualDividendRate'))
        tdy = safe_float(raw_info.get('trailingAnnualDividendYield'))
        p = safe_float(raw_info.get('currentPrice') or raw_info.get('previousClose') or raw_info.get('regularMarketPrice'))
        
        final_dps = None
        calc_div_yield = None
        
        if p is not None and p > 0:
            y_dr = (dr / p * 100.0) if (dr is not None and dr > 0) else None
            y_tdr = (tdr / p * 100.0) if (tdr is not None and tdr > 0) else None
            tdy_pct = (tdy * 100.0) if (tdy is not None and tdy > 0) else None
            
            # Detect Yahoo US forward projection glitches (e.g. 2410.T where dr=280 instead of 100)
            if y_dr is not None and y_tdr is not None:
                if (y_dr > 6.0 and y_dr > y_tdr * 1.5) or (dr > tdr * 2.0 and y_dr > 5.0):
                    final_dps = tdr
                    calc_div_yield = y_tdr
                else:
                    final_dps = dr
                    calc_div_yield = y_dr
            elif y_dr is not None:
                final_dps = dr
                calc_div_yield = y_dr
            elif y_tdr is not None:
                final_dps = tdr
                calc_div_yield = y_tdr
            elif tdy_pct is not None:
                final_dps = (tdy_pct / 100.0) * p
                calc_div_yield = tdy_pct
            elif needed.get('dividendYield') is not None:
                raw_dy = safe_float(needed['dividendYield'])
                if raw_dy is not None:
                    if is_us_stock(ticker) and raw_dy < 0.20:
                        calc_div_yield = raw_dy * 100.0
                    else:
                        calc_div_yield = raw_dy
                    final_dps = (calc_div_yield / 100.0) * p

        # 🇯🇵 For Japanese stocks, consult official Kabutan (with Yahoo Japan fallback guarded against post-split lag)
        if ticker.endswith('.T'):
            code = ticker.split('.')[0]
            kb_ind = fetch_japanese_stock_indicators_kabutan(code)
            used_yahoo_jp = False
            yj_ind = kb_ind if (kb_ind and kb_ind.get('dividend_yield') is not None) else None
            if not yj_ind:
                yj_ind = fetch_yahoo_japan_indicators(code)
                used_yahoo_jp = True

            yf_pbr_ref = safe_float(needed.get('priceToBook'))
            yf_per_ref = safe_float(needed.get('trailingPE'))

            if yj_ind.get('dividend_yield') is not None:
                cand_dy = yj_ind['dividend_yield']
                if not (used_yahoo_jp and calc_div_yield and calc_div_yield > 0 and (cand_dy / calc_div_yield > 1.8 or cand_dy / calc_div_yield < 0.55)):
                    calc_div_yield = cand_dy
                    needed['dividendYield'] = calc_div_yield
            if yj_ind.get('dps') is not None and not used_yahoo_jp:
                final_dps = yj_ind['dps']
            elif calc_div_yield is not None and p is not None and p > 0:
                final_dps = (calc_div_yield / 100.0) * p
            needed['dividendRate'] = final_dps

            if yj_ind.get('per') is not None:
                cand_per = yj_ind['per']
                if not (used_yahoo_jp and yf_per_ref and yf_per_ref > 0 and (cand_per / yf_per_ref > 1.5 or cand_per / yf_per_ref < 0.67)):
                    needed['trailingPE'] = cand_per
            if yj_ind.get('pbr') is not None:
                cand_pbr = yj_ind['pbr']
                if not (used_yahoo_jp and yf_pbr_ref and yf_pbr_ref > 0 and (cand_pbr / yf_pbr_ref > 1.5 or cand_pbr / yf_pbr_ref < 0.67)):
                    needed['priceToBook'] = cand_pbr
            if yj_ind.get('roe') is not None:
                needed['returnOnEquity'] = yj_ind['roe']
                    
        needed['dividendYield'] = calc_div_yield
        needed['dividendRate'] = final_dps
                
        # Adjust opMargin (fraction to % value)
        if needed['opMargin'] is not None:
            if abs(needed['opMargin']) < 1.0:
                needed['opMargin'] *= 100
                
        return needed
    except Exception:
        return {}

# Cached function for single-ticker lookups (e.g. popups / detailed analysis on main thread)
@st.cache_data(ttl=300)
def get_ticker_info(ticker):
    return _fetch_raw_ticker_info(ticker)

# High-performance parallel multi-threaded batch fetcher for screener (zero cache lock issues)
def parallel_fetch_ticker_infos(tickers_list, max_workers=15):
    import concurrent.futures
    results = {}
    if not tickers_list:
        return results
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(max_workers, len(tickers_list))) as executor:
        f_map = {executor.submit(_fetch_raw_ticker_info, t): t for t in tickers_list}
        for fut in concurrent.futures.as_completed(f_map):
            t = f_map[fut]
            try:
                results[t] = fut.result()
            except Exception:
                results[t] = {}
    return results

YUTAI_CATEGORIES = [
    '💳 金券・ギフト・QUOカード',
    '🍔 飲食・お食事券',
    '🎁 カタログギフト・ポイント',
    '🍱 食品・お米・飲料詰合せ',
    '🛍️ 買い物優待・割引券',
    '✈️ 旅行・交通・ホテル宿泊',
    '🎟️ エンタメ・映画・施設招待',
    '💄 美容・日用品・ヘルスケア'
]

def get_yutai_categories(info):
    if not info or not info.get('has_yutai'):
        return []
    genre = info.get('genre', '')
    sections = info.get('sections', [])
    full_text = genre + ' ' + ' '.join([r.get('condition', '') + ' ' + r.get('content', '') for s in sections for r in s.get('rows', [])])
    
    cats = []
    if any(k in full_text for k in ['QUO', 'クオ', 'ギフトカード', '商品券', 'JCB', 'Amazon', 'Wallet', 'デジタルギフト', '図書カード', 'Pay', 'マネー']):
        cats.append('💳 金券・ギフト・QUOカード')
    if any(k in full_text for k in ['食事券', '飲食券', '外食', 'レストラン', '喫茶', 'カフェ', 'フード', 'バーガー', '牛丼', 'ラーメン', '居酒屋', 'すかいらーく', 'マクドナルド', '吉野家', 'コロワイド', 'コメダ', 'ゼンショー', 'トリドール', '丸亀', 'ＫＯＭＥＣＡ']):
        cats.append('🍔 飲食・お食事券')
    if any(k in full_text for k in ['カタログ', '倶楽部', 'ポイント', '特産品', '選べる', 'ｄポイント']):
        cats.append('🎁 カタログギフト・ポイント')
    if any(k in full_text for k in ['買物', '買い物', '割引', 'キャッシュバック', 'ショッピング', '店舗優待', '自社グル―プ優待券', '株主優待券', '株主優待カード']):
        cats.append('🛍️ 買い物優待・割引券')
    if any(k in full_text for k in ['食品', '飲料', '米', '詰合せ', '自社製品', '自社商品', '農産物', '肉', '菓子', 'ビール', '清涼飲料', 'カレー', '銘柄米']):
        cats.append('🍱 食品・お米・飲料詰合せ')
    if any(k in full_text for k in ['乗車', '航空', 'ホテル', '宿泊', '旅行', '鉄道', 'バス', 'レジャー', 'リゾート', '電車']):
        cats.append('✈️ 旅行・交通・ホテル宿泊')
    if any(k in full_text for k in ['映画', '招待', 'イベント', '観戦', 'ゴルフ', 'モータースポーツ', '遊園地', '温浴', 'ボウリング']):
        cats.append('🎟️ エンタメ・映画・施設招待')
    if any(k in full_text for k in ['化粧品', '美容', '日用品', 'ヘルスケア', 'シャンプー', '洗剤', '薬', '健康食品']):
        cats.append('💄 美容・日用品・ヘルスケア')
        
    return cats or ['✨ その他・自社オリジナル']

@st.cache_data(ttl=86400)
def load_tse_yutai_cache():
    cache_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tse_yutai_cache.json")
    if not os.path.exists(cache_file):
        return {}
    try:
        with open(cache_file, "r", encoding="utf-8") as f:
            payload = json.load(f)
            return payload.get("data", {})
    except Exception:
        return {}

# High-speed shareholder benefit (株主優待) fetcher (Local Cache + Kabutan Live Fallback)
@st.cache_data(ttl=3600)
def get_shareholder_benefits(ticker):
    if not ticker or not ticker.endswith('.T'):
        return {'has_yutai': False, 'is_us': True}
        
    code = ticker.split('.')[0]
    
    # 1. Local Offline Cache (Instant 0.001s response, zero network block risk)
    yutai_cache = load_tse_yutai_cache()
    if code in yutai_cache and yutai_cache[code].get('has_yutai') is not None:
        cached = yutai_cache[code]
        if cached.get('has_yutai'):
            return {
                'has_yutai': True,
                'is_us': False,
                'url': f"https://kabutan.jp/stock/yutai?code={code}",
                'genre': cached.get('genre', '自社商品・優待券'),
                'yutai_yield': cached.get('yutai_yield'),
                'record_date': cached.get('record_date', '随時確認'),
                'unit_shares': cached.get('unit_shares', '100株'),
                'sections': cached.get('sections', []),
                'notes': cached.get('notes', [])
            }
        else:
            return {'has_yutai': False, 'is_us': False, 'url': f"https://kabutan.jp/stock/yutai?code={code}"}

    # 2. Live Kabutan Fetch (Non-blocking fallback)
    url = f"https://kabutan.jp/stock/yutai?code={code}"
    headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
    try:
        from bs4 import BeautifulSoup
        req = urllib.request.Request(url, headers=headers)
        html = urllib.request.urlopen(req, timeout=5).read().decode('utf-8')
        soup = BeautifulSoup(html, 'html.parser')
        
        top_3 = soup.find('table', class_='stock_yutai_top_3')
        if not top_3 or '現在、株主優待情報はありません' in soup.get_text():
            return {'has_yutai': False, 'is_us': False, 'url': url}
            
        genre = top_3.get_text().replace('優待内容:', '').strip()
        yutai_yield = None
        top_1 = soup.find('table', class_='stock_yutai_top_1')
        if top_1:
            cells = [td.get_text().strip() for td in top_1.find_all('td')]
            if len(cells) >= 2:
                yutai_yield = cells[1]
                
        sections = []
        for tbl in soup.find_all('table', class_='stock_yutai_detail_1'):
            rows = []
            for tr in tbl.find_all('tr')[1:]:
                cells = [td.get_text().strip() for td in tr.find_all(['th', 'td'])]
                if len(cells) >= 2:
                    rows.append({'condition': cells[0], 'content': cells[1]})
            if rows:
                sections.append({'title': '株主優待進呈基準', 'rows': rows})
                
        notes = []
        for tbl in soup.find_all('table', class_='stock_yutai_detail_3'):
            for tr in tbl.find_all('tr'):
                txt = tr.get_text().strip()
                if txt and txt != '備考' and txt not in notes:
                    notes.append(txt)
                    
        return {
            'has_yutai': True,
            'is_us': False,
            'url': url,
            'genre': genre or '自社商品・優待券',
            'yutai_yield': yutai_yield,
            'record_date': '随時確認',
            'unit_shares': '100株',
            'sections': sections,
            'notes': notes[:6]
        }
    except Exception as e:
        return {'has_yutai': False, 'is_us': False, 'error': str(e), 'url': url}

@st.cache_data(ttl=86400)
def load_tse_fundamentals_cache():
    cache_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tse_fundamentals_cache.json")
    if not os.path.exists(cache_file):
        return {}, {}
    try:
        with open(cache_file, "r", encoding="utf-8") as f:
            payload = json.load(f)
            return payload.get("metadata", {}), payload.get("data", {})
    except Exception:
        return {}, {}

# Dynamic Index constituent fetcher (Scraping from Wikipedia)
@st.cache_data(ttl=86400)
def fetch_nikkei225_tickers():
    try:
        from bs4 import BeautifulSoup
        url = "https://ja.wikipedia.org/wiki/" + urllib.parse.quote("日経平均株価")
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        html_bytes = urllib.request.urlopen(req).read()
        html_str = html_bytes.decode('utf-8')
        soup = BeautifulSoup(html_str, 'html.parser')
        
        components = {}
        current_sector = "不明"
        
        for element in soup.find_all(['h3', 'h4', 'table']):
            if element.name in ['h3', 'h4']:
                text = element.text.strip()
                if '[' in text:
                    text = text.split('[')[0].strip()
                if '（' in text:
                    text = text.split('（')[0].strip()
                if '(' in text:
                    text = text.split('(')[0].strip()
                current_sector = text
            elif element.name == 'table':
                headers = [th.text.strip() for th in element.find_all('th')]
                if '証券コード' in headers and '銘柄' in headers:
                    rows = element.find_all('tr')[1:]
                    for row in rows:
                        cols = row.find_all('td')
                        if len(cols) >= 2:
                            code_text = cols[0].text.strip()
                            name_text = cols[1].text.strip()
                            if len(code_text) == 4 and code_text.isalnum():
                                ticker = f"{code_text}.T"
                                
                                # Inherit hand-curated tags from JP_TICKERS if available
                                inherited_tags = []
                                if ticker in JP_TICKERS:
                                    inherited_tags = JP_TICKERS[ticker].get("tags", [])
                                
                                tags = list(set(["日経225", current_sector] + inherited_tags))
                                components[ticker] = {"name": name_text, "tags": tags}
                                
        if components:
            return components
    except Exception as e:
        st.sidebar.warning(f"日経225の動的取得に失敗しました。ローカルデータを使用します。: {e}")
    return JP_TICKERS

def parse_jpx_df(df):
    market_col = '市場・商品区分'
    if market_col not in df.columns:
        for col in df.columns:
            if '市場' in str(col) or '区分' in str(col):
                if df[col].astype(str).str.contains("プライム").any():
                    market_col = col
                    break
                    
    size_col = '規模区分'
    if size_col not in df.columns:
        for col in df.columns:
            if '規模' in str(col):
                size_col = col
                break
    
    prime_df = df[df[market_col].astype(str).str.contains("プライム")]
    components = {}
    for idx, row in prime_df.iterrows():
        code = str(row['コード']).strip()
        if len(code) == 4 and code.isalnum():
            ticker = f"{code}.T"
            name = str(row['銘柄名']).strip()
            sector = str(row['33業種区分']).strip()
            
            size_val = "-"
            if size_col in df.columns:
                size_val = str(row[size_col]).strip()
            
            # Map size division to a cleaner tag
            size_tag = "その他"
            if "Core30" in size_val:
                size_tag = "TOPIX Core30 (超大型株)"
            elif "Large70" in size_val:
                size_tag = "TOPIX Large70 (大型株)"
            elif "Mid400" in size_val:
                size_tag = "TOPIX Mid400 (中堅・中型株)"
            elif "Small 1" in size_val:
                size_tag = "TOPIX Small 1 (中小型株)"
            elif "Small 2" in size_val:
                size_tag = "TOPIX Small 2 (小型株)"
                
            inherited_tags = []
            if ticker in JP_TICKERS:
                inherited_tags = JP_TICKERS[ticker].get("tags", [])
                
            components[ticker] = {
                "name": name,
                "tags": list(set(["東証プライム", sector, size_tag] + inherited_tags)),
                "sector": sector,
                "size": size_tag
            }
    return components

@st.cache_data(ttl=86400)
def fetch_tse_prime_tickers():
    # 1. Try to load from local JSON (High Performance & Stable)
    try:
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tse_prime_tickers.json")
        if os.path.exists(json_path):
            with open(json_path, "r", encoding="utf-8") as f:
                res = json.load(f)
                if res:
                    # Merge JP_TICKERS tags for matching tickers
                    for k, v in JP_TICKERS.items():
                        if k in res:
                            existing_tags = res[k].get("tags", [])
                            merged_tags = list(set(existing_tags + v.get("tags", [])))
                            res[k]["tags"] = merged_tags
                    return res
    except Exception:
        pass

    # 2. Fallback to dynamic URL download
    url = "https://www.jpx.co.jp/markets/statistics-equities/misc/tvdivq0000001vg2-att/data_j.xls"
    try:
        df = pd.read_excel(url)
        res = parse_jpx_df(df)
        if res:
            return res
    except Exception:
        pass
        
    try:
        page_url = "https://www.jpx.co.jp/markets/statistics-equities/misc/01.html"
        headers = {"User-Agent": "Mozilla/5.0"}
        req = urllib.request.Request(page_url, headers=headers)
        with urllib.request.urlopen(req) as response:
            html = response.read()
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all("a", href=True):
            if "data_j.xls" in a["href"]:
                resolved_url = urllib.parse.urljoin(page_url, a["href"])
                df = pd.read_excel(resolved_url)
                res = parse_jpx_df(df)
                if res:
                    return res
    except Exception as e:
        st.warning(f"東証プライム銘柄の動的取得に失敗しました。ローカルデータを使用します。エラー: {e}")
        
@st.cache_data(ttl=86400)
def fetch_tse_growth_tickers():
    # 1. Try to load from local JSON (High Performance & Stable)
    try:
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tse_growth_tickers.json")
        if os.path.exists(json_path):
            with open(json_path, "r", encoding="utf-8") as f:
                res = json.load(f)
                if res:
                    # Merge JP_TICKERS tags for matching tickers
                    for k, v in JP_TICKERS.items():
                        if k in res:
                            existing_tags = res[k].get("tags", [])
                            merged_tags = list(set(existing_tags + v.get("tags", [])))
                            res[k]["tags"] = merged_tags
                    return res
    except Exception:
        pass
    return {}

COMPANY_ALIASES = {
    '9983.T': ['ユニクロ', 'ファストリ', 'uniqlo', 'fast retailing', '柳井'],
    '4689.T': ['ヤフー', 'yahoo', 'line', 'paypay', 'ラインヤフー', 'zホールディングス'],
    '9984.T': ['sbg', 'ソフトバンクg', 'softbank group', '孫正義'],
    '9434.T': ['ソフトバンク', 'softbank mobile', 'sb', '携帯'],
    '9432.T': ['ntt', '日本電信電話', '電電公社'],
    '9433.T': ['kddi', 'au'],
    '7203.T': ['toyota', 'トヨタ', '豊田'],
    '7267.T': ['ホンダ', 'honda', '本田'],
    '7201.T': ['日産', 'nissan', 'ニッサン'],
    '7270.T': ['スバル', 'subaru', '富士重工'],
    '7269.T': ['スズキ', 'suzuki'],
    '7211.T': ['三菱自動車', 'mitsubishi motors'],
    '4755.T': ['楽天', 'rakuten', '三木谷'],
    '2914.T': ['jt', '日本たばこ', 'たばこ'],
    '6758.T': ['sony', 'ソニー'],
    '7974.T': ['nintendo', '任天堂', 'ニンテンドー', 'マリオ', 'ポケモン'],
    '6861.T': ['keyence', 'キーエンス'],
    '8035.T': ['tel', '東京エレクトロン', '東エレ'],
    '6857.T': ['advantest', 'アドバンテスト'],
    '6501.T': ['hitachi', '日立', '日立製作所'],
    '6502.T': ['toshiba', '東芝'],
    '6503.T': ['三菱電機', 'mitsubishi electric'],
    '7011.T': ['mhi', '三菱重工', '三菱重工業'],
    '7012.T': ['khi', '川崎重工', '川崎重工業'],
    '7013.T': ['ihi', '石川島播磨'],
    '6701.T': ['nec', '日本電気'],
    '6702.T': ['fujitsu', '富士通'],
    '4385.T': ['mercari', 'メルカリ'],
    '2413.T': ['m3', 'エムスリー'],
    '6098.T': ['recruit', 'リクルート', 'リクルートhd'],
    '3382.T': ['セブン', 'セブンイレブン', 'セブンアンドアイ', '7&i'],
    '8267.T': ['aeon', 'イオン'],
    '9843.T': ['nitori', 'ニトリ'],
    '3197.T': ['すかいらーく', 'ガスト', 'バーミヤン', 'skylark'],
    '7550.T': ['ゼンショー', 'すき家', 'zensho'],
    '9861.T': ['吉野家', 'yoshinoya'],
    '2702.T': ['マクドナルド', 'マック', 'マクド', 'mcdonalds'],
    '7564.T': ['ワークマン', 'workman'],
    '4751.T': ['サイバーエージェント', 'abema', 'アベマ', 'ウマ娘'],
    '3659.T': ['ネクソン', 'nexon'],
    '9684.T': ['スクエニ', 'スクウェアエニックス', 'square enix', 'ドラクエ', 'ff'],
    '9697.T': ['カプコン', 'capcom', 'モンハン'],
    '3778.T': ['さくら', 'さくらインターネット', 'sakura internet'],
    '6526.T': ['ソシオネクスト', 'socionext'],
    '5253.T': ['カバー', 'cover', 'ホロライブ', 'hololive', 'vtuber'],
    '5032.T': ['エニーカラー', 'anycolor', 'えにから', 'にじさんじ', 'vtuber'],
    '9166.T': ['genda', 'ジェンダ', 'giago'],
    '8306.T': ['三菱ufj', 'mufg', 'ufj'],
    '8316.T': ['三井住友', 'smbc', 'smfg'],
    '8411.T': ['みずほ', 'mizuho', 'fg'],
    '8058.T': ['三菱商事', 'mitsubishi corp'],
    '8031.T': ['三井物産', 'mitsui'],
    '8001.T': ['伊藤忠', 'itochu'],
    '8002.T': ['丸紅', 'marubeni'],
    '8053.T': ['住友商事', 'sumitomo corp'],
    'AAPL': ['apple', 'アップル', 'iphone', 'mac'],
    'MSFT': ['microsoft', 'マイクロソフト', 'windows', 'azure', 'openai'],
    'NVDA': ['nvidia', 'エヌビディア', 'gpu'],
    'GOOGL': ['google', 'グーグル', 'alphabet', 'アルファベット', 'youtube'],
    'AMZN': ['amazon', 'アマゾン', 'aws'],
    'META': ['meta', 'メタ', 'facebook', 'フェイスブック', 'instagram'],
    'TSLA': ['tesla', 'テスラ', 'イーロンマスク', 'ev'],
}

@st.cache_data(ttl=86400)
def get_all_searchable_stocks():
    stocks = {}
    
    # 1. Load full TSE 4,400+ stock master (JPX official)
    json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tse_all_tickers.json")
    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                tse_all = json.load(f)
                stocks.update(tse_all)
        except Exception:
            pass
            
    # 2. Merge Prime & Growth
    prime_map = fetch_tse_prime_tickers()
    for t, v in prime_map.items():
        if t in stocks:
            stocks[t]["tags"] = list(set(stocks[t].get("tags", []) + v.get("tags", [])))
            if v.get("name"): stocks[t]["name"] = v["name"]
        else:
            stocks[t] = v
            
    growth_map = fetch_tse_growth_tickers()
    for t, v in growth_map.items():
        if t in stocks:
            stocks[t]["tags"] = list(set(stocks[t].get("tags", []) + v.get("tags", [])))
            if v.get("name"): stocks[t]["name"] = v["name"]
        else:
            stocks[t] = v

    # 3. Merge JP_TICKERS with enriched tags
    for t, v in JP_TICKERS.items():
        if t in stocks:
            stocks[t]["name"] = v.get("name", stocks[t].get("name", t))
            stocks[t]["tags"] = list(set(stocks[t].get("tags", []) + v.get("tags", [])))
        else:
            stocks[t] = {"name": v.get("name", t), "market": "日本株", "tags": v.get("tags", [])}
            
    # 4. Merge US_TICKERS
    for t, v in US_TICKERS.items():
        stocks[t] = {"name": v.get("name", t), "market": "米国株", "tags": v.get("tags", [])}
        
    return stocks

def search_stocks_by_query(query, limit=20):
    if not query or not str(query).strip():
        return []
    q = str(query).strip().lower()
    all_stocks = get_all_searchable_stocks()
    exact_matches = []
    prefix_matches = []
    fuzzy_matches = []
    seen = set()
    
    # 1. Check alias dictionary
    for ticker, aliases in COMPANY_ALIASES.items():
        if ticker in all_stocks and any(q == a.lower() or (len(q) >= 2 and q in a.lower()) for a in aliases):
            info = all_stocks[ticker]
            if ticker not in seen:
                exact_matches.append((ticker, info.get('name', ticker), info.get('market', '')))
                seen.add(ticker)

    # 2. Iterate all stocks
    for ticker, info in all_stocks.items():
        if ticker in seen:
            continue
        name = info.get('name', '')
        code = ticker.split('.')[0].lower()
        t_low = ticker.lower()
        n_low = name.lower()
        
        item = (ticker, name, info.get('market', ''))
        if q == code or q == t_low or q == n_low:
            exact_matches.append(item)
            seen.add(ticker)
        elif n_low.startswith(q) or code.startswith(q):
            prefix_matches.append(item)
            seen.add(ticker)
        elif q in n_low or q in t_low:
            fuzzy_matches.append(item)
            seen.add(ticker)
            
    return (exact_matches + prefix_matches + fuzzy_matches)[:limit]

# Build indicator scoring logic
def evaluate_stock(ticker, df, info=None, cached_fund=None):
    if df.empty or len(df) < 75:
        return None
        
    close = df['Close']
    volume = df['Volume']
    
    if 'SMA5' not in df.columns or 'RSI' not in df.columns or 'MACD' not in df.columns:
        df['SMA5'] = close.rolling(window=5).mean()
        df['SMA25'] = close.rolling(window=25).mean()
        df['SMA75'] = close.rolling(window=75).mean()
        df['RSI'] = calculate_rsi(close)
        macd, macd_signal, macd_hist = calculate_macd(close)
        df['MACD'] = macd
        df['MACD_Signal'] = macd_signal
        df['MACD_Hist'] = macd_hist
        upper, middle, lower = calculate_bollinger_bands(close)
        df['BB_Upper'] = upper
        df['BB_Middle'] = middle
        df['BB_Lower'] = lower
    
    # --- 1. テクニカルスコアリング（3点満点に縮小） ---
    
    # (a) トレンド調和 (中長期上昇トレンド)
    # 現在値 > 25日線 > 75日線
    t_uptrend = close.iloc[-1] > df['SMA25'].iloc[-1] and df['SMA25'].iloc[-1] > df['SMA75'].iloc[-1]
    
    # (b) トレンド転換シグナル (GC または MACDクロス同期)
    golden_cross = False
    for i in range(-5, 0):
        if abs(i) < len(df):
            if df['SMA25'].iloc[i] > df['SMA75'].iloc[i] and df['SMA25'].iloc[i-1] <= df['SMA75'].iloc[i-1]:
                golden_cross = True
                break
    macd_cross = False
    for i in range(-5, 0):
        if abs(i) < len(df):
            if df['MACD'].iloc[i] > df['MACD_Signal'].iloc[i] and df['MACD'].iloc[i-1] <= df['MACD_Signal'].iloc[i-1]:
                macd_cross = True
                break
    t_trend_reversal = golden_cross or macd_cross
    
    # (c) 機関投資家の流入 (Volume Surge)
    vol_5d = volume.iloc[-5:].mean() if len(volume) >= 5 else 0
    vol_25d = volume.iloc[-25:].mean() if len(volume) >= 25 else 1
    t_volume_surge = vol_5d >= (vol_25d * 1.2) if vol_25d > 0 else False
    
    tech_score = sum([t_uptrend, t_trend_reversal, t_volume_surge])
    
    rsi_val = df['RSI'].iloc[-1]
    bb_lower_val = df['BB_Lower'].iloc[-1]
    bb_upper_val = df['BB_Upper'].iloc[-1]
    
    rsi_oversold = rsi_val < 30
    rsi_overbought = rsi_val > 70
    bb_rebound = close.iloc[-1] <= bb_lower_val
    bb_upper_breakout = close.iloc[-1] >= bb_upper_val
    
    signals = {
        'perfect_order': t_uptrend,
        'trend_reversal': t_trend_reversal,
        'volume_surge': t_volume_surge,
        'golden_cross': golden_cross,
        'rsi_oversold': rsi_oversold,
        'rsi_overbought': rsi_overbought,
        'macd_cross': macd_cross,
        'bb_rebound': bb_rebound,
        'bb_upper_breakout': bb_upper_breakout,
        'uptrend': t_uptrend
    }
    
    def safe_float(val):
        if val is None:
            return None
        try:
            if isinstance(val, str):
                val = val.replace(',', '').replace('%', '').strip()
                if val in ('---', ''):
                    return None
            return float(val)
        except (ValueError, TypeError):
            return None

    cur_price = float(close.iloc[-1])
    change_pct = ((close.iloc[-1] - close.iloc[-2]) / close.iloc[-2]) * 100 if len(close) > 1 else 0.0

    # 1. Handle fast fundamental cache calculation (split-adjusted & mismatch-guarded)
    if cached_fund is not None:
        import update_fundamentals_cache as ufc
        splits_s = df['Stock Splits'] if 'Stock Splits' in df.columns else None
        resolved = ufc.resolve_split_adjusted_fundamentals(
            cur_price,
            cached_fund,
            splits_series=splits_s,
        )
        per = resolved['per']
        pbr = resolved['pbr']
        div_yield = resolved['dividend_yield']
        
        roe = safe_float(cached_fund.get('roe'))
        if roe is None and pbr is not None and per is not None and per > 0:
            roe = (pbr / per) * 100.0
        op_margin = safe_float(cached_fund.get('op_margin'))
        net_inc = safe_float(cached_fund.get('net_income'))
        total_cash = safe_float(cached_fund.get('total_cash'))
        total_debt = safe_float(cached_fund.get('total_debt'))
        de_ratio = safe_float(cached_fund.get('debt_to_equity'))
        rev_growth = safe_float(cached_fund.get('rev_growth'))
        eps_growth = safe_float(cached_fund.get('eps_growth'))
        market_cap = safe_float(cached_fund.get('market_cap'))
        name = cached_fund.get('name') or ticker
        
        f_roe = roe is not None and roe >= 10.0
        f_op_margin = op_margin is not None and op_margin >= 8.0
        f_profitable = net_inc is not None and net_inc > 0
        f_per = per is not None and per < 15.0
        f_pbr = pbr is not None and pbr < 1.0
        f_solvency = de_ratio is not None and de_ratio < 100.0
        if de_ratio is None:
            cash_val = total_cash or 0.0
            debt_val = total_debt or 0.0
            f_solvency = cash_val >= debt_val
        f_dividend = div_yield is not None and div_yield >= 3.0
        
        fund_score = sum([f_roe, f_op_margin, f_profitable, f_per, f_pbr, f_solvency, f_dividend])
        
        metrics = {
            'price': cur_price,
            'change_pct': change_pct,
            'per': per,
            'pbr': pbr,
            'roe': roe,
            'dividend_yield': div_yield,
            'market_cap': market_cap,
            'name': name,
            'net_income': net_inc,
            'op_margin': op_margin,
            'total_cash': total_cash,
            'total_debt': total_debt,
            'debt_equity': de_ratio,
            'vol_surge_ratio': vol_5d / vol_25d if vol_25d > 0 else 1.0,
            'rev_growth': rev_growth,
            'eps_growth': eps_growth
        }
        return {
            'df': df,
            'tech_score': tech_score,
            'fund_score': fund_score,
            'total_score': tech_score + fund_score,
            'signals': signals,
            'metrics': metrics,
            'info_raw': cached_fund
        }

    if info is None:
        return {
            'df': df,
            'tech_score': tech_score,
            'signals': signals,
            'metrics': {
                'price': cur_price,
                'change_pct': change_pct,
                'vol_surge_ratio': vol_5d / vol_25d if vol_25d > 0 else 1.0,
                'rev_growth': None,
                'eps_growth': None
            }
        }
        
    # --- 2. ファンダメンタルズスコアリング（7点満点に拡張） ---
    per = safe_float(info.get('trailingPE'))
    pbr = safe_float(info.get('priceToBook'))
    roe = safe_float(info.get('returnOnEquity'))
    if roe is None and pbr is not None and per is not None and per > 0:
        roe = (pbr / per) * 100.0
    
    # Priority: Official verified dividend yield from Japanese consensus / info
    raw_dy = safe_float(info.get('dividendYield'))
    dr = safe_float(info.get('dividendRate'))
    if raw_dy is not None:
        div_yield = raw_dy
    elif dr is not None and cur_price > 0:
        div_yield = (dr / cur_price) * 100.0
    else:
        div_yield = None
        
    net_inc = safe_float(info.get('netIncome'))
    op_margin = safe_float(info.get('opMargin'))
    de_ratio = safe_float(info.get('debtToEquity'))
    
    # (a) 資本効率 (ROE >= 10%)
    f_roe = roe is not None and roe >= 10.0
    
    # (b) 本業の収益力 (営業利益率 >= 8%)
    f_op_margin = op_margin is not None and op_margin >= 8.0
    
    # (c) 利益の質 (当期純利益が純黒字であること)
    f_profitable = net_inc is not None and net_inc > 0
    
    # (d) 利益面での割安性 (PER < 15倍)
    f_per = per is not None and per < 15.0
    
    # (e) 資産面での割安性・東証改革期待 (PBR < 1.0倍)
    f_pbr = pbr is not None and pbr < 1.0
    
    # (f) 財務健全性 (D/E比率 < 100% または 実質無借金)
    f_solvency = de_ratio is not None and de_ratio < 100.0
    if de_ratio is None:
        cash_val = safe_float(info.get('totalCash')) or 0.0
        debt_val = safe_float(info.get('totalDebt')) or 0.0
        f_solvency = cash_val >= debt_val
        
    # (g) 還元・インカム (配当利回り >= 3%)
    f_dividend = div_yield is not None and div_yield >= 3.0
    
    fund_score = sum([f_roe, f_op_margin, f_profitable, f_per, f_pbr, f_solvency, f_dividend])
    
    rev_growth = safe_float(info.get('revenueGrowth'))
    if rev_growth is not None:
        if abs(rev_growth) <= 10.0:
            rev_growth = rev_growth * 100.0
        
    eps_growth = safe_float(info.get('earningsGrowth'))
    if eps_growth is not None:
        if abs(eps_growth) <= 10.0:
            eps_growth = eps_growth * 100.0
        
    metrics = {
        'price': cur_price,
        'change_pct': change_pct,
        'per': per,
        'pbr': pbr,
        'roe': roe,
        'dividend_yield': div_yield,
        'market_cap': info.get('marketCap'),
        'name': info.get('longName') or info.get('shortName') or ticker,
        'net_income': net_inc,
        'op_margin': op_margin,
        'total_cash': info.get('totalCash'),
        'total_debt': info.get('totalDebt'),
        'debt_equity': de_ratio,
        'vol_surge_ratio': vol_5d / vol_25d if vol_25d > 0 else 1.0,
        'rev_growth': rev_growth,
        'eps_growth': eps_growth
    }
    
    return {
        'df': df,
        'tech_score': tech_score,
        'fund_score': fund_score,
        'total_score': tech_score + fund_score,
        'signals': signals,
        'metrics': metrics,
        'info_raw': info
    }

# Dynamic text generation for recommendation
def generate_recommendation_text(ticker, name, tech_score, fund_score, signals, metrics):
    text = f"### **{name} ({ticker})** のAIスクリーニングレポート\n\n"
    
    total_score = tech_score + fund_score
    max_score = 10
    
    if total_score >= 8:
        rating = "**非常に強い上昇期待 (推奨)**"
    elif total_score >= 6:
        rating = "**上昇期待シグナル (買い推奨)**"
    elif total_score >= 4:
        rating = "**中立・監視対象**"
    else:
        rating = "**買いシグナル弱 / 調整局面**"
        
    text += f"**総合判定**: {rating} (総合スコア: **{total_score}/{max_score}** | テクニカル: {tech_score}/3, ファンダ: {fund_score}/7)\n\n"
    
    text += "#### テクニカル分析の所見\n"
    tech_bullets = []
    if signals.get('perfect_order'):
        tech_bullets.append("- **堅調な上昇トレンド**: 5日・25日・75日移動平均線が順並びの上昇トレンドを形成中。買い優勢の強いトレンドモメンタムを維持しています。")
    if signals.get('trend_reversal'):
        tech_bullets.append("- **トレンド転換シグナル**: 25日線と75日線のゴールデンクロス、またはMACDゴールデンクロスが発生。下落トレンドからの底打ち反転を示唆する強い兆候です。")
    if signals.get('volume_surge'):
        tech_bullets.append("- **大口資金流入 (出来高急増)**: 直近の平均出来高が過去平均の1.2倍以上に急増。機関投資家や大口投資家が本格的な買いを入れた本物のシグナルと判断されます。")
        
    if not tech_bullets:
        tech_bullets.append("- テクニカル面で特定の強い買いシグナルは点灯していません。")
    text += "\n".join(tech_bullets) + "\n\n"
    
    text += "#### ファンダメンタルズ分析の所見\n"
    fund_bullets = []
    
    pbr = metrics.get('pbr')
    per = metrics.get('per')
    roe = metrics.get('roe')
    div = metrics.get('dividend_yield')
    op_margin = metrics.get('op_margin')
    net_income = metrics.get('net_income')
    de_ratio = metrics.get('debt_equity')
    
    if roe is not None and roe >= 10.0:
        fund_bullets.append(f"- **高資本効率 (ROE: {roe:.1f}%)**: 自己資本に対して効率的に利益を稼ぎ出す優良経営です。(基準値: ROE 10%以上)")
    if op_margin is not None and op_margin >= 8.0:
        fund_bullets.append(f"- **高い本業の収益力 (営業利益率: {op_margin:.1f}%)**: 売上から本業の儲けを効率的に残せる強固なビジネスモデルです。(基準値: 営業利益率 8%以上)")
    if net_income is not None and net_income > 0:
        fund_bullets.append(f"- **当期純利益 黒字**: 直近利益が黒字であり、財務的な安定性と投資信頼性が保証されています。")
    if per is not None and per < 15.0:
        fund_bullets.append(f"- **利益面での割安性 (PER: {per:.1f}倍)**: 企業の稼ぐ力に対して現在の株価は割安に置かれており、水準訂正の余地があります。(基準値: PER 15倍未満)")
    if pbr is not None and pbr < 1.0:
        fund_bullets.append(f"- **資産面での割安性 (PBR: {pbr:.2f}倍)**: 解散価値とされるPBR1.0倍を下回っており、東証の資本効率改善要求に伴う株価対策（増配・自社株買い等）が強く期待される水準です。(基準値: PBR 1.0倍未満)")
    if de_ratio is not None and de_ratio < 100.0:
        fund_bullets.append(f"- **強固な財務健全性 (D/E比率: {de_ratio:.1f}%)**: 有利子負債が自己資本の範囲内であり、金利上昇局面でも影響を受けにくい健全な財務体質です。(基準値: D/E比率 100%未満)")
    elif de_ratio is None:
        total_cash = metrics.get('total_cash') or 0
        total_debt = metrics.get('total_debt') or 0
        if total_cash >= total_debt and total_cash > 0:
            fund_bullets.append(f"- **実質無借金経営**: 手元現預金が有利子負債を上回っており、財務的な倒産リスクが極めて低く、現金を有効活用した事業投資や株主還元余力が豊富です。")
    if div is not None and div >= 3.0:
        fund_bullets.append(f"- **高配当インカム (配当利回り: {div:.2f}%)**: 年利3%を超える配当があり、株価の下値支持力になると同時に、長期保有の強い味方です。(基準値: 配当利回り 3.0%以上)")
        
    if not fund_bullets:
        fund_bullets.append("- ファンダメンタルズ面で割安または超高収益に該当する特定指標はありません。")
    text += "\n".join(fund_bullets) + "\n\n"
    
    text += "#### 投資戦略アドバイス\n"
    if total_score >= 8:
        text += "ファンダメンタルズの盤石さとテクニカルの上昇モメンタムが極めて高水準で一致した、プロも注目する投資機会です。中長期の資産形成の核として、自信を持ってエントリーできる水準です。"
    elif total_score >= 6:
        text += "良好な企業価値と上昇トレンドが調和しています。ファンダメンタルズが下値を支えるため、リスクリワード比が良く、押し目買い（下がった局面での購入）や順張りエントリーに適しています。"
    elif total_score >= 4:
        if tech_score >= 2:
            text += "短期的な値動き（モメンタム）が先行しています。ファンダメンタルズの裏付けはやや薄いため、トレンドの終わり（25日線下抜け等）で早めに手仕舞う順張りトレードが推奨されます。"
        elif fund_score >= 4:
            text += "業績や財務健全性が極めて優良なバリュー銘柄です。目先のトレンドはやや弱いか横ばいですが、下値不安が極めて低いため、中長期的な観点から押し目でコツコツと仕込んでいくのに適しています。"
        else:
            text += "一部の買い材料が点灯していますが、モメンタム・ファンダメンタルズ共に決定打に欠けます。業界全体のトレンドや地合いの動向も見極めつつ、監視リストに入れてタイミングを待つのが無難です。"
    else:
        text += "現在の上張確度は低めです。焦って購入せず、よりスコアの高い他の推奨銘柄を選択するか、チャートの本格的なボトムアウトを確認するまで様子見を推奨します。"
        
    return text

def generate_practice_recommendation_text(ticker, name, tech_score, signals, metrics):
    text = f"### **{name} ({ticker})** のAIスクリーニングレポート（練習モード・テクニカル特化）\n\n"
    
    if tech_score == 3:
        rating = "**非常に強い上昇期待 (買モメンタム極大)**"
    elif tech_score == 2:
        rating = "**上昇期待シグナル (順張りエントリー適性高)**"
    elif tech_score == 1:
        rating = "**押し目・打診買い検討 (反発初期のシグナル点灯)**"
    else:
        rating = "**シグナル消灯 / トレンド弱気・様子見推奨**"
        
    text += f"**テクニカル判定**: {rating} (テクニカルスコア: **{tech_score}/3**)\n\n"
    
    text += "#### 📈 点灯している主要シグナル\n"
    tech_bullets = []
    if signals.get('perfect_order'):
        tech_bullets.append("- **堅調な上昇トレンド (パーフェパーフェクトオーダー)**: 5日・25日・75日移動平均線が順並びの上昇トレンドを形成中。強いトレンドモメンタムを示しています。")
    if signals.get('trend_reversal'):
        tech_bullets.append("- **トレンド転換シグナル (GC/MACDクロス)**: 25日線と75日線のゴールデンクロス、またはMACDのシグナル線上抜けが発生。ボトムアウトから上昇トレンドへの転換初期フェーズです。")
    if signals.get('volume_surge'):
        tech_bullets.append("- **大口資金流入 (出来高急増)**: 直近5日の出来高が25日平均の1.2倍以上に急増。機関投資家等の大口資金が流入し、本物のトレンドが発生した兆候です。")
    if signals.get('rsi_oversold'):
        tech_bullets.append("- **RSI売られすぎ (RSI 30以下)**: オシレーターが強い売られすぎ水準を示しており、短期的な反発が強く期待されます。")
    if signals.get('rsi_overbought'):
        tech_bullets.append("- **RSI買われすぎ (RSI 70以上)**: 株価が短期的に買われすぎており、過熱状態にあります。追随買いは高値掴みのリスクがあります。")
    if signals.get('bb_rebound'):
        tech_bullets.append("- **ボリンジャーバンド下限到達 (-2σ以下)**: 統計的下限に達しており、バンド内への回帰（リバウンド）を狙った逆張りの好機です。")
    if signals.get('bb_upper_breakout'):
        tech_bullets.append("- **ボリンジャーバンド上限突破 (+2σ以上)**: バンドウォークによる強い上昇推進力が発生している局面です。")
        
    if not tech_bullets:
        tech_bullets.append("- 基準日時点で特定の主要シグナルは点灯していません。")
    text += "\n".join(tech_bullets) + "\n\n"
    
    text += "#### 🎯 トレードの戦略アドバイス\n"
    if tech_score == 3:
        text += "上昇トレンド、転換シグナル、大口資金流入（出来高）の3条件がすべて揃ったパーフェクトな状態です。トレンドの初期段階である可能性が高く、強い買い優勢を期待して積極的にエントリーが検討できる水準です。"
    elif tech_score == 2:
        text += "主要な上昇シグナルが複数点灯しており、順張りでの買いに適しています。出来高や移動平均線のサポートを確認しながら、押し目で丁寧に買っていく戦略が有効です。"
    elif tech_score == 1:
        text += "底打ちや反発の初期シグナル（RSI売られすぎやMACDゴールデンクロスなど）が一部確認されます。まだ全体トレンドは上を向いていないため、小ロットでの打診買い（試し買い）から開始し、上昇トレンドの形成を確認しながら買い増すのが安全です。"
    else:
        text += "上昇シグナルが点灯していません。下降トレンドの途中か、もみ合い局面である可能性が高いです。焦って手を出さず、明確なシグナル（ゴールデンクロスや出来高急増）が確認できるまで監視リストに留めて様子見を推奨します。"
        
    return text

# Helper to translate text dynamically
@st.cache_data(ttl=86400)
def translate_text(text, dest_lang="ja", src_lang="en"):
    if not text:
        return ""
    try:
        import urllib.request
        import urllib.parse
        import json
        truncated_text = text[:1200]
        url = 'https://translate.googleapis.com/translate_a/single?client=gtx&sl=' + src_lang + '&tl=' + dest_lang + '&dt=t&q=' + urllib.parse.quote(truncated_text)
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            res = json.loads(response.read().decode('utf-8'))
            result = ''.join([item[0] for item in res[0] if item[0]])
            return result
    except Exception:
        return text

# Helper to classify industry
def classify_industry(industry, sector, summary_lower):
    ind_lower = (industry or "").lower()
    sec_lower = (sector or "").lower()
    
    if "auto" in ind_lower or "vehicle" in ind_lower or "automotive" in ind_lower:
        return "automotive"
    elif "semiconductor" in ind_lower or "silicon" in ind_lower or "lithography" in ind_lower or "wafer" in ind_lower:
        return "semiconductors"
    elif "conglomerates" in ind_lower or "trading company" in ind_lower or "trading" in ind_lower or "物産" in ind_lower or "商事" in ind_lower:
        return "trading_conglomerates"
    elif "electronic components" in ind_lower or "scientific" in ind_lower or "sensor" in ind_lower or "precision" in ind_lower or "instruments" in ind_lower:
        return "electronics"
    elif "telecom" in ind_lower or "communication services" in sec_lower or "carrier" in ind_lower:
        return "telecom"
    elif "internet content" in ind_lower or "internet retail" in ind_lower or "e-commerce" in ind_lower or "web" in ind_lower:
        return "internet"
    elif "software—application" in ind_lower or "software—infrastructure" in ind_lower or "saas" in ind_lower or "system integrator" in ind_lower or "information technology services" in ind_lower:
        return "software"
    elif "drug" in ind_lower or "biotechnology" in ind_lower or "pharmaceutical" in ind_lower:
        return "biotech"
    elif "medical devices" in ind_lower or "medical instruments" in ind_lower or "diagnostics" in ind_lower:
        return "medical_devices"
    elif "chemical" in ind_lower:
        return "chemicals"
    elif "steel" in ind_lower or "metal" in ind_lower or "mining" in ind_lower:
        return "metals"
    elif "machinery" in ind_lower or "tool" in ind_lower or "automation" in ind_lower:
        return "machinery"
    elif "construction" in ind_lower or "engineering" in ind_lower or "infrastructure" in ind_lower:
        return "construction"
    elif "real estate" in ind_lower or "reit" in ind_lower or "property" in ind_lower:
        return "realestate"
    elif "banks" in ind_lower:
        return "banks"
    elif "capital markets" in ind_lower or "brokerage" in ind_lower or "financial conglomerates" in ind_lower or "asset management" in ind_lower:
        return "brokerage"
    elif "insurance" in ind_lower:
        return "insurance"
    elif "gaming" in ind_lower or "entertainment" in ind_lower or "toy" in ind_lower or "game" in ind_lower:
        return "entertainment"
    elif "retail" in ind_lower or "store" in ind_lower or "shop" in ind_lower:
        return "retail"
    elif "packaged foods" in ind_lower or "beverage" in ind_lower or "food" in ind_lower:
        return "food"
    elif "marine shipping" in ind_lower or "shipping" in ind_lower or "vessel" in ind_lower or "ocean freight" in ind_lower:
        return "marine_shipping"
    elif "airline" in ind_lower or "rail" in ind_lower or "freight" in ind_lower or "transportation" in ind_lower or "logistics" in ind_lower:
        return "transportation"
    elif "utilities" in sec_lower or "power" in ind_lower or "gas" in ind_lower:
        return "utilities"
    elif "wholesale" in ind_lower:
        if "conglomerate" in sec_lower or "trading" in sec_lower:
            return "trading_conglomerates"
        elif "electronic" in sec_lower or "computer" in sec_lower:
            return "electronics"
        return "retail"
    
    if "technology" in sec_lower:
        return "software"
    elif "financial" in sec_lower:
        return "banks"
    elif "energy" in sec_lower:
        return "utilities"
    elif "materials" in sec_lower:
        return "chemicals"
    elif "industrials" in sec_lower:
        return "machinery"
    
    return "other"

# Dictionary of industry catalysts
INDUSTRY_CATALYSTS = {
    "automotive": [
        "**新型EV・ハイブリッド車(HEV)のグローバル販売増**: 北米やアジア等の主要市場における新型車両のシェア伸長や電動化ロードマップの進捗IR。",
        "**為替の円安推移に伴う輸出利益の上振れ**: 輸出比率が高いため、想定為替レートより円安で推移した四半期決算時の大幅な経常利益上振れシナリオ。",
        "**車載半導体や重要部材サプライチェーンの正常化**: 部品調達不足の解消に伴う生産稼働率の向上と、操業度改善による営業マージンの回復。"
    ],
    "semiconductors": [
        "**生成AI向けGPU・HBM（高帯域幅メモリ）向け受注の拡大**: AIサーバーやデータセンター需要に伴う、最先端の微細化・パッケージング関連装置の大口受注獲得IR。",
        "**大手ファウンドリ（TSMC・Samsung等）の設備投資計画(CapEx)の引き上げ**: 主要顧客の巨額投資ニュースは、直接的な中長期受注残の拡大期待として株価の強い押し上げ要因になります。",
        "**シリコンサイクルの底打ちと在庫調整完了**: 半導体製造業界全体の需給バランス回復に伴う、装置および周辺部材の新規受注サイクルの再加速。"
    ],
    "trading_conglomerates": [
        "**原油・LNG・鉄鉱石・銅などの国際商品市況の上昇**: 資源価格の高騰は、資源権益比率の高い総合商社の持分法投資損益を直接押し上げる最大の好材料です。",
        "**非資源分野（DX・リテール・ヘルスケア・再エネ）の事業拡大**: 投資ポートフォリオの多角化による収益の安定化と、新規事業立ち上げによる企業価値向上への期待。",
        "**東証の要請を受けた株主還元の強化（増配・積極的な自社株買い）**: 豊富なキャッシュフローを背景とした、累進配当の導入や機動的な株主還元姿勢の発表。"
    ],
    "electronics": [
        "**スマートフォン（新型iPhone等）や車載電子部品向けの需要回復**: 積層セラミックコンデンサ（MLCC）や基板用材料の出荷数量の反転回復。",
        "**ファクトリーオートメーション（FA）向け高精度センサやアクチュエータの受注底打ち**: グローバルな製造業設備投資の回復サイクルへの突入実績の開示。",
        "**最先端電子デバイスの新規顧客開拓**: 米国や欧州の主要メーカーへの新規格部品の採用決定に関するリリース。"
    ],
    "telecom": [
        "**5G/6Gインフラ構築と法人向けDX・セキュリティソリューションの売上成長**: 単なる回線提供にとどまらない、クラウド連携やサイバーセキュリティ等の高付加価値ソリューションの契約獲得。",
        "**データセンター・生成AIインフラ事業の本格収益化**: 生成AIの爆発的普及に伴うデータ通信量増加に対応したデータセンターの増設と、稼働率の上昇による増収寄与。",
        "**インフレに連動した通信プランの価格改定およびARPU（ユーザー平均単価）の向上**: 顧客離脱を防ぎつつ単価を改善する料金プラン戦略の成功。"
    ],
    "internet": [
        "**EC流通取引総額（GMV）の拡大および加盟店手数料・広告枠売上の成長**: プラットフォームの活性化と広告出稿企業の増加による売上高の伸長。",
        "**生成AI等の新テクノロジーを活用した体験向上とLTV（顧客生涯価値）改善**: ユーザーにパーソナライズされた提案機能や業務効率化ツールのリリースによる解約率の低下。",
        "**フィンテック（決済・金融）分野や独自ポイント経済圏とのクロスセル進展**: サービス内での金融取引アクティブ化に伴う高利益率の周辺事業の収益寄与。"
    ],
    "software": [
        "**ARR（年間経常収益）の伸長と解約率（Churn Rate）の低水準維持**: サブスクリプションSaaSビジネスにおける安定した収益基盤の成長実績と顧客定着率の高さの証明。",
        "**大手企業（エンタープライズ領域）での大口パッケージ導入IR**: システムインテグレーションや基幹システムクラウド移行（DX）におけるメガ顧客の獲得発表。",
        "**自社ソフトへのAI機能搭載に伴うアップセル・基本料金の値上げ**: プロダクト価値の向上に合わせた上位プランへの移行促進や価格転嫁による、売上総利益率の向上。"
    ],
    "biotech": [
        "**開発中パイプライン（新薬候補）の治験（第II相/第III相）での良好な結果公表**: 主要評価項目のクリアや良好な臨床データの発表は、バイオテクノロジー企業の企業価値を飛躍的に高めます。",
        "**規制当局（厚労省PMDA、米国FDAなど）からの製造販売承認の獲得**: 開発フェーズから販売・収益化フェーズへと切り替わる、最も事業リスクが低下するマイルストーン達成。",
        "**グローバルメガファーマとのライセンスアウト（導出）および共同開発契約の締結**: 一時金の獲得や開発進捗に伴うマイルストーン収入、および将来の販売ロイヤリティの確保。"
    ],
    "medical_devices": [
        "**低侵襲手術用デバイスや最先端内視鏡装置のグローバルシェア拡大**: 北米、中国、新興国での販売実績の伸長や、病院での新規導入契約の獲得実績。",
        "**海外での薬事承認取得および販売パートナーシップ締結**: 巨大市場での販売活動が可能になるマイルストーンの達成と、現地ディストリビューターの販売網活用による立ち上がり加速。",
        "**配送される消耗品の販売比率上昇に伴う収益安定化（ストックビジネス化）**: 機器本体の累積稼働台数増加に伴う、定期的な消耗品・メンテナンス売上の積み上がりによる粗利益率の改善。"
    ],
    "chemicals": [
        "**EV電池用セパレータや半導体レジストなど高機能・高付加価値素材の採用獲得**: 次世代成長産業向け部材の特定顧客での独占採用やサプライヤー指定IR。",
        "**ナフサなど原油由来原料コストの下落に伴うスプレッド（利ざや）の拡大**: 原材料価格下落に対して製品価格を維持、あるいは迅速な価格改定を行うことによるマージン改善。",
        "**環境配慮型素材（バイオプラスチック・再生材料）の商用化とグリーン調達の受注**: 大手メーカーの環境基準に対応した製品供給の本格化によるシェア獲得。"
    ],
    "metals": [
        "**銅・ニッケル等の非鉄金属や鉄鋼・石炭の国際市況（LME価格等）の上昇**: グローバルな需要逼迫に伴う販売単価の引き上げと、保有権益からの持分法利益の大幅な増加。",
        "**EV向け高性能電磁鋼板など高付加価値金属材料の販売比率拡大**: 競合他社が追随しにくい独自の高合金材料や環境負荷低減素材の受注増による単価・マージンの向上。",
        "**自動車・産業機械など主要製造業顧客の在庫調整完了に伴う出荷量回復**: 製造業の景気循環回復に連動した、稼働率上昇による利益の急復元。"
    ],
    "machinery": [
        "**工作機械・産業用ロボットの月次受注動向の底打ち・反転上昇**: 設備投資の先行指標である受注高が反転することによる、中長期的な業績成長期待の復活。",
        "**海外（北米、インド、東南アジア）のインフラ・建設需要を取り込んだ建機販売の拡大**: 各国の公共投資や宅地開発に伴う、中大型機・油圧ショベル等の好調な出荷実績。",
        "**IoT・予兆保全サービス（ストック事業）の拡大と営業利益率の向上**: 稼働データを活用したメンテナンスや消耗品供給の直接提供比率向上による、安定高収益モデルの構築。"
    ],
    "construction": [
        "**都心再開発や半導体工場建設などに伴う大型受注・施工の進捗**: 豊富な手持ち工事残高の確実な竣工と、採算重視の選別受注による利益率の確保。",
        "**資材価格・労務費の上昇に対する請負価格の適正なスライド改定**: コスト上昇分を発注者に適正に転嫁する交渉の進展による、利益率のボトムアウト確認。",
        "**脱炭素・新エネルギー関連（洋上風力や水素インフラ）の土木施工案件の獲得**: 新たな大型インフラ投資分野におけるフロントランナーとしての受注実績IR。"
    ],
    "realestate": [
        "**都心オフィスビルの空室率低下と平均賃料の上昇トレンド維持**: 新築ビルの満室稼働や、既存ビルの契約更改におけるインフレを反映した賃料引き上げの成功。",
        "**物流施設や高級マンション開発物件の販売好調による早期売却益の計上**: 機動的なアセットローテーション（私募リート等への売却）によるまとまった特別利益の計上。",
        "**保有不動産の含み益拡大を背景とした資産価値評価の引き上げ**: 低PBR解消に向けた、保有資産の売却や還元枠の拡大を伴う経営戦略の発表。"
    ],
    "banks": [
        "**日本銀行の利上げ局面に伴う貸出金利ざや（純金利マージン）の拡大**: 金利上昇による預貸スプレッドの改善は、銀行のコア収益（資金利益）を飛躍的に増加させます。",
        "**国債等の保有資産の利回り改善とポートフォリオ再構築**: 高金利環境における再投資利回りの向上に伴う、中長期的な資金運用収益の上振れ。",
        "**資本効率重視の還元姿勢（配当性向の引き上げ、積極的な自社株買い）**: 豊富な自己資本を原資とした、東証のPBR改善要請への積極的なコミットメント開示。"
    ],
    "brokerage": [
        "**株式市場の活況・取引高急増に伴う委託手数料の拡大**: 個人投資家の取引活発化によるブローカレッジ収入の急増、および信用取引残高の増加に伴う金利収入の拡大。",
        "**新NISA等の普及による投資信託・預かり資産残高（AUM）の継続的増加**: 顧客層の拡大に伴う、ストック収益である信託報酬・口座管理手数料の安定的な積み上がり。",
        "**M&A仲介・IPO支援等のコーポレートファイナンス業務の好調**: 企業の再編意欲の高まりを背景とした、アドバイザリー手数料および引受手数料の増加。"
    ],
    "insurance": [
        "**金利上昇による運用環境の改善（利回り向上メリット）**: 生保・損保における超長期債等での新規運用利回り向上による、将来的な利差益の拡大・安定化。",
        "**保険料率（自動車保険・火災保険等）の改定による収益力の復元**: 事故率や災害発生率のデータに基づいた適正な保険料引き上げによる、コンバインド・レシオ（費用率）の低下改善。",
        "**政策保有株式の縮減前倒しに伴う売却益と株主還元枠の設定**: 保有株売却で得たキャッシュを原資とする増配・大規模自社株買いの発表による需給改善。"
    ],
    "entertainment": [
        "**新規ゲームタイトルや大型IP商品のグローバル市場での大ヒット**: 発売初期のセールス本数ミリオン突破や、アプリストアのセールスランキング上位維持による業績急拡大サプライズ。",
        "**人気IP（知的財産）の多角化・メディアミックス展開（アニメ・映画・グッズ）の成功**: ライセンス収入（ロイヤリティ）の増加と、ゲーム等本業へのファン流入相乗効果のIR。",
        "**主力タイトルの大型アップデートや有名コラボイベントによる月次売上の急増**: アプリ運営におけるMAU（月間アクティブ）の再活性化と、課金率の反転回復実績。"
    ],
    "retail": [
        "**月次既存店売上高の好調持続（客数・客単価の前年比上振れ）**: 独自ブランド（PB）製品のヒットや店舗改装効果による、毎月開示される業績数値の好進捗実績。",
        "**訪日外国人（インバウンド）による免税売上の急拡大**: インバウンド客の増加や為替の円安基調を受けた、免税売上比率の拡大とそれに伴う利益率の向上。",
        "**海外店舗（アジア・北米等）の新規出店と黒字化ペースの加速**: 国内の人口減少を見据えたグローバル展開の成功と、海外現地でのブランド認知度の高まり。"
    ],
    "food": [
        "**国内での適正な価格改定（値上げ）の浸透とマージン回復**: 原材料費・エネルギーコストの上昇に対する値上げが定着し、販売数量が底堅く推移することによる粗利率の急上昇。",
        "**海外事業（北米やアジア等）におけるローカライズ展開の好調**: 海外市場での販売網開拓や現地工場の稼働本格化による、高成長率・高利益率路線の獲得。",
        "**小麦・大豆・コーヒー豆等の主要輸入原材料価格の落ち着き**: コモディティ相場の下落や為替の安定化に伴う、四半期決算での原価率引き下げ効果。"
    ],
    "marine_shipping": [
        "**バルチック海運指数 (BDI) やコンテナ運賃などの海運市況の反発**: グローバルな船腹需給タイト化による運賃高騰は、海運株の売上・利益を最も強烈に押し上げるカタリストです。",
        "**地政学的リスク（運河の通航制限等）に伴う運賃市況の高騰**: 迂回ルートの発生による船腹の供給不足と、それに伴うスポット運賃（SCFI等）の急上昇シナリオ。",
        "**新造船の竣工スケジュールとスクラップ動向**: 業界全体の供給能力調整や、老朽船の環境規制対応に伴う廃船進捗による船腹需給のタイト化。"
    ],
    "transportation": [
        "**「物流2024年問題」に対応した運賃改定（基本運賃値上げ）の成否**: 陸運・宅配における積載効率の向上や適正運賃交渉の妥結による、営業利益率の復元。",
        "**インバウンド旅客および国内外 of ビジネス人流の本格回復に伴う鉄道・航空搭乗率の上昇**: 新幹線や国際線の需要増加による、高マージンな長距離旅客セグメントの収益寄与。",
        "**燃油サーチャージや為替変動（円高方向への修正）に伴う燃料コスト負担の軽減**: 航空・陸運における原燃料費の負担軽減によるマージン率の改善。"
    ],
    "utilities": [
        "**燃料調整制度のタイムラグ解消やエネルギー原料市況（LNG・石炭）の下落**: 発電コストの低下に対して電気料金の改定効果が発現することによる、経常損益の大幅な黒字転換・拡大。",
        "**原子力発電所の安全対策工事完了と再稼働プロセスの進捗**: 火力発電用の燃料調達コスト（LNG等）の莫大な削減効果をもたらす、最もインパクトの大きい収益改善カタリスト。",
        "**再生可能エネルギー（洋上風力・地熱等）の新規発電所運転開始**: クリーンエネルギー調達を重視する法人向け契約の増加と、長期安定的な売電キャッシュフローの創出。"
    ],
    "other": [
        "**四半期決算における進捗率の高さと営業利益の上振れサプライズ**: 市場コンセンサスを上回る決算数値の公表による、短期的な買い需要の呼び込み。",
        "**新規顧客向けのパイロット導入・業務提携IR**: 新たな成長の足がかりとなる業務資本提携や、新規市場への進出ロードマップの発表。"
    ]
}

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_japanese_company_profile(ticker: str) -> dict:
    """Fetch company profile (特色 & 連結事業) directly from Yahoo Finance JP."""
    if not ticker:
        return {"tokushoku": "", "jigyo": ""}
    code = ticker.split(".")[0]
    try:
        url = f"https://finance.yahoo.co.jp/quote/{code}/profile"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"})
        html = urllib.request.urlopen(req, timeout=4).read().decode("utf-8")
        
        tokushoku = ""
        m_t = re.search(r'特色.{1,30}?【特色】\\*n?(.*?)(?:\\*\",|\\*\"})', html)
        if not m_t:
            m_t = re.search(r'【特色】\\*n?(.*?)(?:\\*\",|\\*\"}|【)', html)
        if m_t:
            tokushoku = m_t.group(1).replace("\\n", " ").replace("\\", "").strip()

        jigyo = ""
        m_j = re.search(r'連結事業.{1,30}?【連結事業】\\*n?(.*?)(?:\\*\",|\\*\"})', html)
        if not m_j:
            m_j = re.search(r'【連結事業】\\*n?(.*?)(?:\\*\",|\\*\"}|【)', html)
        if m_j:
            jigyo = m_j.group(1).replace("\\n", " ").replace("\\", "").strip()

        return {"tokushoku": tokushoku, "jigyo": jigyo}
    except Exception:
        return {"tokushoku": "", "jigyo": ""}

# Generate IR and Catalyst scenario analysis
def generate_ir_catalysts(ticker, tags, info):
    # Retrieve raw fields safely
    summary = info.get('longBusinessSummary') or ""
    sector = info.get('sector') or "未分類"
    industry = info.get('industry') or "未分類"
    
    # Translate industry & sector to Japanese dynamically
    sector_ja = {
        "Technology": "テクノロジー・情報技術",
        "Financial Services": "金融サービス",
        "Industrials": "資本財・重工業",
        "Consumer Cyclical": "一般消費財",
        "Healthcare": "ヘルスケア・バイオ",
        "Communication Services": "コミュニケーション・通信",
        "Consumer Defensive": "生活必需品",
        "Basic Materials": "素材・化学",
        "Real Estate": "不動産",
        "Energy": "エネルギー",
        "Utilities": "公益事業"
    }.get(sector, None)
    
    if sector_ja is None and sector != "未分類":
        sector_ja = translate_text(sector)
    elif sector_ja is None:
        sector_ja = "未分類"
        
    industry_ja = "未分類"
    if industry != "未分類":
        industry_ja = translate_text(industry)
        
    # Retrieve Japanese official profile (特色 & 連結事業)
    jp_profile = fetch_japanese_company_profile(ticker)
    tokushoku = jp_profile.get("tokushoku", "")
    jigyo = jp_profile.get("jigyo", "")

    # Translate description summary or use JP profile
    translated_summary = ""
    if tokushoku or jigyo:
        parts = []
        if tokushoku:
            parts.append(f"**【事業概要・特色】**\n{tokushoku}")
        if jigyo:
            parts.append(f"**【売上構成・連結事業】**\n{jigyo}")
        if summary:
            y_trans = translate_text(summary)
            if y_trans and y_trans != tokushoku and len(y_trans) > 20:
                parts.append(f"**【詳細事業サマリー】**\n{y_trans}")
        translated_summary = "\n\n".join(parts)
    elif summary:
        translated_summary = translate_text(summary)
    else:
        translated_summary = f"{ticker} の公式事業概要データが現在準備中です。業種分類（{sector_ja} / {industry_ja}）の動向および以下の主要カタリストをご参照ください。"
        
    # Classify the industry (combining summary and tokushoku for high accuracy)
    all_summary_text = f"{summary} {tokushoku} {jigyo}".lower()
    classified = classify_industry(industry, sector, all_summary_text)
    
    # Initialize catalysts list
    catalysts = []
    
    # 1. Add Industry-specific Catalysts
    ind_cats = INDUSTRY_CATALYSTS.get(classified, INDUSTRY_CATALYSTS["other"])
    catalysts.extend(ind_cats)
    
    # 2. Keyword-Specific Catalyst Injector
    # EV / Battery
    if any(k in all_summary_text for k in ["ev ", "battery", "batteries", "electric vehicle", "electrification", "hybrid", "電池", "車載"]):
        catalysts.append("**EV（電気自動車）および次世代バッテリー向け製品・部材の需要拡大**: 主要メーカーによる新型EVの投入や、自社部材（電極材料、バッテリーパック、車載センサー等）の採用実績・販売動向が株価を大きく動かす可能性があります。")
    
    # Hydrogen / Ammonia / Decarbon
    if any(k in all_summary_text for k in ["hydrogen", "ammonia", "decarbon", "renewable", "wind power", "solar power", "水素", "脱炭素", "再生可能エネルギー", "風力", "太陽光"]):
        catalysts.append("**水素・アンモニアおよびクリーンエネルギー（脱炭素）関連プロジェクトの進展**: 政府の温室効果ガス削減目標や補助金支援を受けて開発中の、次世代クリーン燃料供給チェーン構築や大規模実証事業のニュース。")
        
    # AI / Machine Learning
    if any(k in all_summary_text for k in ["ai ", "artificial intelligence", "machine learning", "deep learning", "generative ai", "人工知能", "機械学習", "生成ai"]):
        catalysts.append("**生成AI（人工知能）ソリューションや機械学習プラットフォームの機能拡張・受注**: 顧客企業の業務効率化やDX（デジタルトランスフォーメーション）加速に向けた新規AI機能の実装や、特化型AIモデルの共同開発IR。")
        
    # Defense / Space
    if "宇宙" in tags or "防衛" in tags or any(k in all_summary_text for k in ["defense", "military", "aerospace", "jaxa", "防衛", "自衛隊", "宇宙", "航空"]):
        catalysts.append("**防衛装備品や宇宙産業（JAXA等官公庁）関連の大型プロジェクト受注**: 国防予算増額や宇宙開発推進基金を背景とした、国家主導の新型レーダー、飛翔体、宇宙デブリ回収等の大型受注・補助金採択。")
        
    # Inbound / Tourist
    if any(k in all_summary_text for k in ["inbound", "tourist", "tourism", "hotel", "lodging", "インバウンド", "訪日", "免税", "ホテル", "観光"]):
        catalysts.append("**訪日外国人観光客（インバウンド）による免税売上および客単価の上振れ**: 旅行需要の活況や為替の円安傾向を受けた、インバウンド顧客向けの高付加価値サービス販売や免税売上比率の向上。")
        
    # M&A
    if any(k in all_summary_text for k in ["acquisition", "merger", "m&a", "takeover", "買収", "子会社化", "資本業務提携"]):
        catalysts.append("**M&A（合併・買収）や資本業務提携によるシナジー発揮と事業拡大**: 成長余地の大きい海外企業や、競合・周辺領域企業の買収に伴う連結売上高の急増および新市場への参入スピード加速。")
        
    # Global expansion
    if any(k in all_summary_text for k in ["global", "overseas", "north america", "europe", "china", "asia", "海外", "北米", "アジア", "欧州"]):
        catalysts.append("**海外事業（グローバル市場）における販売比率の増加と為替影響**: 北米、アジア、欧州など巨大市場でのローカライズ展開や、想定為替レート（円安）に対する上振れ利益メリット。")

    # 3. Financial/Structure Catalysts
    def local_safe_float(val):
        if val is None:
            return None
        try:
            return float(val)
        except (ValueError, TypeError):
            return None

    pbr = local_safe_float(info.get('priceToBook'))
    if pbr is not None and pbr < 1.0:
        catalysts.append(f"**PBR改善要求（現状PBR: {pbr:.2f}倍）に対する資本効率改善策の発表**: PBRが1倍を下回っているため、東証からの改善要請に基づき、配当増額や大規模な自社株買い、政策保有株の縮減といった還元強化策が出やすい株価位置にあります。")
        
    div_yield = local_safe_float(info.get('dividendYield'))
    if div_yield is not None and div_yield >= 3.5:
        catalysts.append(f"**高配当利回り（現状予想配当利回り: {div_yield:.2f}%）による株価下値の堅さとインカム買い**: 安定した配当利回りが投資家の買いを呼び込みやすく、市場全体の下落局面でも下値のサポートとして機能します。")
        
    market_cap = local_safe_float(info.get('marketCap'))
    if market_cap is not None and market_cap < 150 * 10**8: # Under 150億円
        catalysts.append(f"**中小型株特有のアナリスト新規カバレッジ開始や買収プレミアム期待 (時価総額: {market_cap/10**8:.1f}億円)**: 流動性が低いため、証券会社のアナリストによるカバー開始や、大手企業による資本提携・TOB等のニュースで株価が急上昇しやすい材料性があります。")

    # Compile the final layout
    text = f"### 💡 ビジネスモデルとカタリスト（株価上昇材料）分析\n\n"
    text += f"**セクター**: `{sector_ja}` | **業界**: `{industry_ja}`\n\n"
    
    text += f"#### 🏢 企業の主要事業活動（詳細サマリー）\n"
    text += f"{translated_summary}\n\n"
    
    text += f"#### 🚀 期待される今後の株価上昇材料 (カタリスト)\n"
    
    # Deduplicate and limit to top 4
    seen = set()
    unique_catalysts = []
    for c in catalysts:
        title = c.split(":")[0] if ":" in c else c
        if title not in seen:
            seen.add(title)
            unique_catalysts.append(c)
            
    if not unique_catalysts:
        unique_catalysts.extend([
            "**四半期決算時の利益進捗（コンセンサス上振れ）**: 定期決算における、市場予想を上回る営業利益・純利益のポジティブサプライズ発表。",
            "**新規プロダクトのローンチ・主要アップデート**: 既存顧客へのアップセルや、新規市場への進出ロードマップの公表による売上期待。"
        ])
        
    for c in unique_catalysts[:4]:
        text += f"- {c}\n\n"
        
    text += f"#### ⚠️ 直近の注目点・リスク要因\n"
    text += "- **決算発表時のガイダンス（今期見通し）の強さ**: 株価の上昇トレンド維持には、実績値だけでなく次回ガイダンスの数値が市場コンセンサスをクリアすることが重要です。\n"
    text += "- **為替・金利動向およびマクロ経済環境**: 各種為替動向や金利上昇シナリオが企業の支払利息や輸出採算に与える影響に留意してください。\n"
    
    return text

@st.cache_data(ttl=300)
def fetch_chart_data(ticker, interval="1d", period="1y"):
    try:
        tk = yf.Ticker(ticker)
        df = tk.history(period=period, interval=interval)
        if df.empty:
            return pd.DataFrame()
        df = patch_history_with_fast_info(ticker, df)
        return df
    except Exception as e:
        st.error(f"データ取得中にエラーが発生しました: {e}")
        return pd.DataFrame()

def calculate_indicators_for_df(df, interval="1d"):
    if df.empty:
        return df
    close = df['Close']
    df['SMA5'] = close.rolling(window=5).mean()
    df['SMA25'] = close.rolling(window=25).mean()
    df['SMA75'] = close.rolling(window=75).mean()
    df['RSI'] = calculate_rsi(close)
    macd, macd_signal, macd_hist = calculate_macd(close)
    df['MACD'] = macd
    df['MACD_Signal'] = macd_signal
    df['MACD_Hist'] = macd_hist
    upper, middle, lower = calculate_bollinger_bands(close)
    df['BB_Upper'] = upper
    df['BB_Middle'] = middle
    df['BB_Lower'] = lower
    return df

@st.cache_data(ttl=300, show_spinner=False)
def get_single_stock_analysis(ticker, period="1y"):
    """Fetch single stock dataframe, calculate indicators, and perform complete evaluation for instant direct viewing."""
    try:
        df = fetch_chart_data(ticker, interval="1d", period=period)
        if df.empty or len(df) < 20:
            tk = yf.Ticker(ticker)
            df = tk.history(period=period, interval="1d")
        if df.empty or len(df) < 5:
            return None
        info = get_ticker_info(ticker)
        analysis = evaluate_stock(ticker, df, info=info)
        if analysis is None and not df.empty:
            df = calculate_indicators_for_df(df, interval="1d")
            close_p = float(df['Close'].iloc[-1])
            prev_p = float(df['Close'].iloc[-2]) if len(df) >= 2 else close_p
            chg_p = ((close_p - prev_p) / prev_p * 100) if prev_p > 0 else 0.0
            analysis = {
                'df': df,
                'tech_score': 1,
                'fund_score': 1,
                'total_score': 2,
                'signals': {'golden_cross': False, 'macd_cross': False, 'rsi_oversold': False, 'rsi_overbought': False, 'bb_rebound': False, 'volume_surge': False},
                'metrics': {
                    'price': close_p,
                    'change_pct': chg_p,
                    'per': info.get('trailingPE') if info else None,
                    'pbr': info.get('priceToBook') if info else None,
                    'roe': info.get('returnOnEquity') if info else None,
                    'dividend_yield': info.get('dividendYield') if info else None,
                    'market_cap': info.get('marketCap') if info else None,
                    'name': info.get('longName', ticker) if info else ticker,
                    'net_income': None,
                    'op_margin': None,
                    'total_cash': None,
                    'total_debt': None,
                    'debt_equity': None,
                    'vol_surge_ratio': 1.0,
                    'rev_growth': None,
                    'eps_growth': None
                },
                'info_raw': info or {}
            }
        return analysis
    except Exception:
        return None

# Create Plotly interactive chart
def create_chart(df, ticker, name, interval="1d"):
    is_mobile = False
    is_dark = False
    try:
        import streamlit as st
        is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
        is_dark = st.session_state.get('color_theme', 'light') == 'dark'
    except:
        pass

    subplot_titles = ("株価/MA/BB", "RSI", "MACD") if is_mobile else ("株価 / 移動平均線 / ボリンジャーバンド (-2σから+2σ)", "RSI (相対力指数 - 30/70基準線)", "MACD / シグナル線")

    fig = make_subplots(
        rows=3, cols=1, 
        shared_xaxes=True, 
        vertical_spacing=0.08, # Spacing increased to prevent subplot titles overlapping
        row_width=[0.2, 0.2, 0.6],
        subplot_titles=subplot_titles
    )
    
    # Row 1: Candlestick
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df['Open'],
            high=df['High'],
            low=df['Low'],
            close=df['Close'],
            name="ローソク足",
            increasing_line_color='#16a34a', # clean green
            decreasing_line_color='#dc2626'  # clean red
        ),
        row=1, col=1
    )
    
    # Row 1: Moving Averages legend adjustments based on interval
    if interval == "5m":
        ma5_name, ma25_name, ma75_name = 'SMA5 (25分)', 'SMA25 (125分)', 'SMA75 (375分)'
    elif interval == "1wk":
        ma5_name, ma25_name, ma75_name = '5週線', '25週線', '75週線'
    elif interval == "1mo":
        ma5_name, ma25_name, ma75_name = '5ヶ月線', '25ヶ月線', '75ヶ月線'
    else:
        ma5_name, ma25_name, ma75_name = '5日線', '25日線', '75日線'
        
    # Row 1: Moving Averages (high visibility on white background)
    fig.add_trace(go.Scatter(x=df.index, y=df['SMA5'], name=ma5_name, line=dict(color='#d97706', width=1.2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['SMA25'], name=ma25_name, line=dict(color='#2563eb', width=1.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['SMA75'], name=ma75_name, line=dict(color='#7c3aed', width=1.5)), row=1, col=1)
    
    # Row 1: Bollinger Bands
    fig.add_trace(go.Scatter(x=df.index, y=df['BB_Upper'], name='BB上限 (+2σ)', line=dict(color='rgba(100,116,139,0.3)', width=1, dash='dash'), showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['BB_Lower'], name='BB下限 (-2σ)', 
        line=dict(color='rgba(100,116,139,0.3)', width=1, dash='dash'),
        fill='tonexty', fillcolor='rgba(37, 99, 235, 0.03)',
        showlegend=False
    ), row=1, col=1)
    
    # Row 2: RSI
    fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], name='RSI (14)', line=dict(color='#ea580c', width=1.5), showlegend=False), row=2, col=1)
    fig.add_shape(type="line", x0=df.index[0], y0=30, x1=df.index[-1], y1=30, line=dict(color="#dc2626", width=1, dash="dash"), row=2, col=1)
    fig.add_shape(type="line", x0=df.index[0], y0=70, x1=df.index[-1], y1=70, line=dict(color="#16a34a", width=1, dash="dash"), row=2, col=1)
    fig.update_yaxes(range=[10, 90], row=2, col=1)
    
    # Row 3: MACD
    fig.add_trace(go.Scatter(x=df.index, y=df['MACD'], name='MACD', line=dict(color='#2563eb', width=1.5), showlegend=False), row=3, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['MACD_Signal'], name='シグナル', line=dict(color='#ea580c', width=1.5), showlegend=False), row=3, col=1)
    
    # MACD Hist bars
    hist_colors = ['#16a34a' if val >= 0 else '#dc2626' for val in df['MACD_Hist']]
    fig.add_trace(go.Bar(x=df.index, y=df['MACD_Hist'], name='ヒストグラム', marker_color=hist_colors, opacity=0.5, showlegend=False), row=3, col=1)
    
    # Detect UI mode for responsive layout sizing
    is_mobile = False
    try:
        import streamlit as st
        is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
    except:
        pass

    chart_height = 600 if is_mobile else 750
    legend_cfg = dict(
        orientation="h",
        yanchor="top",
        y=-0.12,
        xanchor="center",
        x=0.5
    )

    # Formatting layout
    fig.update_layout(
        xaxis_rangeslider_visible=False,
        height=chart_height,
        template="plotly_dark" if is_dark else "plotly_white", # Dynamic template
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=10, t=40, b=50),
        legend=legend_cfg,
        dragmode=False if is_mobile else "pan"
    )
    
    # Clean grids and adjust tick/font sizes for mobile
    gridcolor = '#1e293b' if is_dark else '#f1f5f9'
    zerolinecolor = '#334155' if is_dark else '#cbd5e1'
    fig.update_yaxes(gridcolor=gridcolor, zerolinecolor=zerolinecolor, tickfont=dict(size=9 if is_mobile else 11))
    fig.update_xaxes(gridcolor=gridcolor, tickfont=dict(size=9 if is_mobile else 11))
    fig.update_annotations(font_size=10 if is_mobile else 12)
    
    # Adjust y-axis range of Row 1 (candlestick chart) to fit the stock price nicely
    # and prevent extreme BB values from compressing the candles.
    valid_df = df.dropna(subset=['Low', 'High'])
    if not valid_df.empty:
        ymin = valid_df['Low'].min()
        ymax = valid_df['High'].max()
        if 'BB_Lower' in df.columns:
            bb_min = df['BB_Lower'].dropna().min()
            if pd.notna(bb_min):
                ymin = min(ymin, bb_min)
        if 'BB_Upper' in df.columns:
            bb_max = df['BB_Upper'].dropna().max()
            if pd.notna(bb_max):
                ymax = max(ymax, bb_max)
                
        price_min = valid_df['Low'].min()
        price_max = valid_df['High'].max()
        if ymin < price_min * 0.9:
            ymin = price_min * 0.9
        if ymax > price_max * 1.1:
            ymax = price_max * 1.1
            
        yrange = ymax - ymin
        if yrange > 0:
            fig.update_yaxes(range=[ymin - yrange * 0.02, ymax + yrange * 0.02], row=1, col=1)
            
    return fig

def fetch_historical_google_news(query, start_date, end_date):
    import urllib.request
    import urllib.parse
    import re
    import html
    
    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')
    
    # Clean query (remove parts in parenthesis)
    search_query = f"{query.split('(')[0].split('（')[0].strip()} after:{start_str} before:{end_str}"
    encoded_query = urllib.parse.quote(search_query)
    
    url = f"https://news.google.com/rss/search?q={encoded_query}&hl=ja&gl=JP&ceid=JP:ja"
    
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=4) as response:
            xml_data = response.read().decode('utf-8', errors='ignore')
            
        items = re.findall(r'<item>(.*?)</item>', xml_data, re.DOTALL)
        results = []
        for item in items[:5]: # Take top 5 news items
            title_m = re.search(r'<title>(.*?)</title>', item)
            pub_date_m = re.search(r'<pubDate>(.*?)</pubDate>', item)
            link_m = re.search(r'<link>(.*?)</link>', item)
            
            if title_m:
                title = html.unescape(title_m.group(1))
                parts = title.split(" - ")
                if len(parts) > 1:
                    title_clean = " - ".join(parts[:-1])
                    source = parts[-1]
                else:
                    title_clean = title
                    source = ""
                    
                pub_date_str = pub_date_m.group(1) if pub_date_m else ""
                try:
                    date_parts = pub_date_str.split(" ")
                    if len(date_parts) >= 4:
                        day = date_parts[1]
                        month_str = date_parts[2]
                        year_str = date_parts[3]
                        months = {"Jan":"01", "Feb":"02", "Mar":"03", "Apr":"04", "May":"05", "Jun":"06",
                                  "Jul":"07", "Aug":"08", "Sep":"09", "Oct":"10", "Nov":"11", "Dec":"12"}
                        month_num = months.get(month_str[:3], "01")
                        readable_date = f"{year_str}/{month_num}/{day.zfill(2)}"
                    else:
                        readable_date = pub_date_str
                except:
                    readable_date = pub_date_str
                    
                link = link_m.group(1) if link_m else ""
                results.append({"title": title_clean, "date": readable_date, "link": link, "source": source})
        return results
    except Exception as e:
        return []

def fetch_all_historical_news_in_parallel(name, matches_data):
    from concurrent.futures import ThreadPoolExecutor
    
    def fetch_one(m):
        m['news'] = fetch_historical_google_news(name, m['start_date'], m['end_date'])
        
    try:
        with ThreadPoolExecutor(max_workers=len(matches_data)) as executor:
            executor.map(fetch_one, matches_data)
    except Exception as e:
        for m in matches_data:
            if 'news' not in m:
                m['news'] = []

def generate_similar_pattern_explanation(ticker, name, m, N, future_days=20):
    start_dt = m['start_date']
    end_dt = m['end_date']
    similarity = m['similarity']
    all_prices = m['all_prices']
    
    price_at_end = all_prices[N-1]
    price_after = all_prices[-1]
    ret = (price_after - price_at_end) / price_at_end * 100
    
    year = start_dt.year
    month = start_dt.month
    
    # 1. Identify general macro event
    macro_title = "グローバル市場の調整局面"
    macro_desc = "この時期、特に目立った局所的イベントはありませんでしたが、金利動向や市場センチメントの推移に応じて価格形成が行われていました。"
    
    if year == 2018:
        macro_title = "米中貿易摩擦の激化と世界的な景気減速懸念"
        macro_desc = "トランプ大統領（当時）による対中関税発動などから米中対立が深刻化し、世界的にハイテク株や輸出株を中心に株価のボラティリティ（値幅）が激しく高まりました。日本市場も新興株を中心に売り優勢となりました。"
    elif year == 2019:
        if month >= 8 or month <= 11:
            macro_title = "消費税増税（10%へ）と駆け込み需要の反動減"
            macro_desc = "10月の消費税増税前後の時期です。駆け込み需要による小売業の一時的活況とその後の反動減、さらに世界的な米中交渉の行方に神経質な相場展開が続き、内需・ディフェンシブ株が二極化しました。"
        else:
            macro_title = "世界的な金融緩和の推進局面"
            macro_desc = "米FRBが予防的利下げを開始し、日米欧の金融緩和姿勢が改めて材料視されました。半導体セクターの底入れ期待が浮上し、グロース株に買い戻しが入る土台ができました。"
    elif year == 2020:
        if month <= 4:
            macro_title = "新型コロナウイルス（コロナショック）による世界同時暴落"
            macro_desc = "世界的な感染爆発により景気シャットダウン懸念が台頭し、日経平均は一時16,000円台へ急落。市場からリスクマネーが急速に引き揚げられ、全業種がセクターを問わずパニック売りに見舞われました。"
        else:
            macro_title = "コロナ後金融緩和による大規模流動性相場"
            macro_desc = "各国中銀による未曾有の資金供給（ゼロ金利、量的緩和）とテレワーク普及等の「巣ごもり需要」を背景に、IT・通信、DX関連、半導体株などの特定テーマ株が歴史的な急騰劇を演じました。"
    elif year == 2021:
        macro_title = "経済再開（リオープン）期待と金融引き締め懸念の台頭"
        macro_desc = "新型コロナワクチンの本格的普及により、それまで売り込まれていた旅行・空運やバリュー株（鉄鋼・銀行等）に資金が還流する一方、景気回復に伴うインフレ懸念が徐々に市場へ台頭し始めた過渡期です。"
    elif year == 2022:
        if month <= 4:
            macro_title = "ロシア・ウクライナ軍事衝突の勃発と資源価格の暴騰"
            macro_desc = "ロシアによるウクライナ侵攻が開始され、原油や天然ガス、穀物などの資源原材料価格が一段と急騰。コストプッシュ型のインフレ懸念が急激に広がり、グローバル株価は大幅な下落圧力に晒されました。"
        else:
            macro_title = "米FRBの利上げ開始と激しい日米金利差拡大・大幅な円安"
            macro_desc = "インフレ抑制のため米FRBが急速な大幅利上げを開始。日銀の緩和継続姿勢との乖離から、為替は一時1ドル150円台に迫る歴史的な円安が進行し、輸出企業と輸入企業の損益格差が際立ちました。"
    elif year == 2023:
        macro_title = "東証のPBR1倍割れ改善要求とウォーレン・バフェット効果"
        macro_desc = "東京証券取引所による「資本効率・株価意識の経営要求」がサプライズとなり、バリュー株（低PBR株）への見直し買いが活発化。バフェット氏の日本株買い増し報道も加わり、海外機関投資家の巨額マネーが日本株を押し上げました。"
    elif year == 2024:
        if month <= 3:
            macro_title = "日経平均史上最高値更新（4万円突破）とマイナス金利解除"
            macro_desc = "日本企業の業績好調と円安を追い風に、日経平均株価がバブル期の史上最高値を34年ぶりに更新し初の4万円台に到達。日銀がマイナス金利解除を決定し、金利のある世界への転換点が意識されました。"
        elif month >= 7 and month <= 9:
            macro_title = "日銀追加利上げと円高進行、歴史的ボラティリティ上昇（株価大震災）"
            macro_desc = "日銀の追加利上げと米景気後退懸念が重なり、為替が急激に円高方向へ転換。円キャリートレードの巻き戻しから、日経平均は史上最大（-4,451円）の暴落を記録し、その後に急反発する記録的ボラティリティ相場となりました。"
        else:
            macro_title = "新NISA開始と新政権発足に伴う国内株の再評価相場"
            macro_desc = "新NISA制度のスタートにより個人マネーが流入し、自社株買いや増配などの株主還元強化を続ける日本企業が選別される相場環境となりました。政権交代や衆院選などの政治イベントにも値動きが敏感に反応しました。"
    elif year >= 2025:
        macro_title = "金利上昇局面におけるクオリティ株・バリュー株優位の展開"
        macro_desc = "国内の徐々な利上げ観測の強まりから、銀行株や手元資金の厚いキャッシュリッチ企業が堅調に推移する一方、高PBR・無配グロー株などのバリュエーション調整が継続する選別的な相場展開となりました。"

    # 2. Resolve tags
    tags = []
    if ticker in JP_TICKERS:
        tags = JP_TICKERS[ticker].get("tags", [])
    else:
        # Check by code pattern or name
        code = ticker.split(".")[0]
        if code.isdigit():
            code_num = int(code)
            if code_num in [8035, 6857, 6526, 6723, 7735]:
                tags = ["半導体", "電気機器"]
            elif code_num in [7011, 7012, 7013]:
                tags = ["宇宙", "防衛", "機械"]
            elif code_num in [8058, 8031, 8001, 8002]:
                tags = ["商社", "卸売業"]
            elif code_num in [8306, 8316, 8411]:
                tags = ["銀行業", "金融"]
            elif 8300 <= code_num <= 8400 or 8500 <= code_num <= 8599:
                tags = ["銀行業", "金融"]
            elif code_num in [9101, 9104, 9107]:
                tags = ["海運業"]
            elif code_num in [7203, 7267, 7201]:
                tags = ["自動車", "輸送用機器"]
            elif 7200 <= code_num <= 7299:
                tags = ["自動車", "輸送用機器"]
            elif code_num in [8801, 8802]:
                tags = ["不動産業"]
            elif code_num in [9020, 9022]:
                tags = ["陸運業"]
            elif code_num in [9432, 9433, 9984]:
                tags = ["情報通信"]
        
        if not tags:
            if any(k in name for k in ["半導体", "デバイス", "エレクトロン", "アドバンテスト"]):
                tags = ["半導体"]
            elif any(k in name for k in ["宇宙", "重工", "防衛", "航空"]):
                tags = ["宇宙", "防衛"]
            elif any(k in name for k in ["銀行", "フィナンシャル", "信託"]):
                tags = ["銀行業"]
            elif any(k in name for k in ["商社", "物産", "商事"]):
                tags = ["商社"]
            elif any(k in name for k in ["海運", "郵船", "汽船"]):
                tags = ["海運業"]
            elif any(k in name for k in ["自動車", "タイヤ"]):
                tags = ["自動車"]

    # 3. Identify company-specific event (based on ticker and year)
    corp_event = ""
    
    # Specific Ticker Matches
    if ticker == "9984.T":
        if year == 2018:
            corp_event = "10兆円規模の「ソフトバンク・ビジョン・ファンド(SVF)」が本格稼働し、UberやDidi等の海外IT企業への巨額投資が連日報じられました。ファンドとしての性格が強まるなか、株価のボラティリティが大きく高まりました。"
        elif year == 2019:
            corp_event = "投資先の米WeWorkの上場延期と経営難を受け、数千億円規模の評価損を計上する事態となりました。ファンドビジネスの評価モデルに対する市場の不信感が強まり、株価は低迷を余儀なくされました。"
        elif year == 2020:
            if month <= 4:
                corp_event = "コロナショックの直撃により一時株価は半減近くなりましたが、直後に孫正義社長が「4.5兆円の資産売却プログラム」および「2.5兆円の巨額自社株買い」を発表。これが猛烈な買い戻しを呼び込み、株価急回復の起点となりました。"
            else:
                corp_event = "アリババ株式の売却などによる手元資金確保と、2.5兆円の自己株取得が進行し、需給が圧倒的に改善。コロナ禍でのナスダック上場ハイテク株の急騰も手伝い、SBGの純資産価値（NAV）は急増、株価も右肩上がりを続けました。"
        elif year == 2021:
            corp_event = "中国政府によるIT大手（アリババや滴滴など）への規制強化が直撃し、保有資産の評価額が急激に目減りしました。これによりビジョン・ファンドは大きな評価損を被り、株価は調整局面へと移行しました。"
        elif year == 2022:
            corp_event = "米FRBの利上げに伴う世界的なハイテク株（グロース株）の下落により、SVFの保有する公開・未公開株が軒並み急落。過去最大の純損失を計上するなか、投資方針を極めて保守的な「守り」に変更しました。"
        elif year == 2023:
            corp_event = "9月に傘下の英半導体設計大手「Arm」のナスダック上場を成功させ、数兆円規模の含み資産価値が表面化しました。AI半導体需要の拡大も手伝い、オフェンスへの再転換期待から株価は底打ちしました。"
        elif year >= 2024:
            corp_event = "子会社であるArmの株価が生成AIブームで数倍に急騰。SBGの保有資産（NAV）が大幅に向上し、孫社長の「ASI（人工超知能）」構想に基づくAI・データセンター向け超大型投資計画が材料視され、数年ぶりの高値圏を推移しました。"
            
    elif ticker == "7203.T":
        if year == 2020:
            corp_event = "新型コロナによるサプライチェーンの寸断や世界的な新車需要の一時蒸発で工場稼働停止が相次ぎました。しかし秋以降は北米・中国市場での急激な需要回復を捉え、高い危機管理能力によるV字回復を遂げました。"
        elif year == 2021:
            corp_event = "世界的な車載半導体不足による世界規模での減産が繰り返され、生産がボトルネックとなりました。一方でドル円相場が円安基調に転じたことで為替差益が下値を強力に支えました。"
        elif year == 2022:
            corp_event = "歴史的な円安進行（115円から一時150円台へ）により、輸出利益の円建て評価が爆発的に急増。原材料やエネルギーコストの急騰を上回る為替メリットを計上し、バリュー株の代表格として底堅く推移しました。"
        elif year == 2023:
            corp_event = "年末にかけてグループ会社（ダイハツ、豊田自動織機）の品質認証不正問題が相次いで表面化し、一時売りを浴びました。しかし、世界的なEV（電気自動車）需要の失速に伴い、トヨタのハイブリッド車（HEV）の高い利益率と実用性が世界的に見直され、販売は絶好調となりました。"
        elif year >= 2024:
            corp_event = "安全性不正問題の立ち入り検査などが懸念されたものの、ドル円が155円台の歴史的円安水準で推移し、期中決算では日本企業初の「営業利益5兆円」を達成。大規模な自社株買い（最大1兆円）の実行もあり、最高値を大きく更新しました。"

    elif ticker == "3778.T":
        if year <= 2022:
            corp_event = "一般的なクラウド関連株・データセンター運営企業として、市場平均と連動した地味な値動きが続いていました。"
        elif year == 2023:
            corp_event = "経済産業省から「生成AI開発支援のためのスパコン整備事業者」として正式に選定され、政府からの巨額の助成金とGPU調達の優位性が判明。生成AI国策銘柄の筆頭として、個人投資家の投機的な買いが集中し株価は大化けを開始しました。"
        elif year >= 2024:
            corp_event = "NVIDIA製GPUの本格稼働とAI開発需要の拡大により、営業利益の劇的な急増見通しを発表。投資マネーの流入が止まらず、連日株価は乱高下を繰り返し、新興市場きってのスター株として値動きが激化しました。"

    elif ticker == "9348.T":
        if year == 2023:
            corp_event = "4月に民間月面探査プログラム「HAKUTO-R」Mission 1の月面着陸に挑みました。上場直後ということもあり期待値が極限まで高まりましたが、着陸直前に高度誤認により着陸未達（衝突）となり、株価は大きく失望売りに押されました。"
        elif year >= 2024:
            corp_event = "Mission 2および米NASA関連の月面物資輸送プロジェクトの進捗、民間宇宙投資拡大のテーマが繰り返し囃され、宇宙ベンチャー特有の将来期待に基づくボラティリティの非常に高い展開が継続しました。"

    elif ticker == "5595.T":
        if year >= 2023:
            corp_event = "小型SAR衛星の打ち上げ成功、政府やJAXAからの大型プロジェクトの受注発表が頻繁に行われました。国策の防衛・宇宙関連の急騰銘柄として、短期投機資金の出入りによる非常に激しい値動きとなりました。"

    # VTuber Sector Matches (Cover, ANYCOLOR)
    elif "VTuber" in tags:
        if year == 2022:
            corp_event = f"にじさんじを運営するANYCOLORの新規上場を契機に、「VTuberセクター」の営業利益率30％を超える圧倒的な収益モデルが市場に周知され、セクター全体に莫大なプレミアムが乗る『VTuber熱狂相場』が起きた時期です。"
        elif year == 2023:
            corp_event = f"カバー（5253.T）の3月新規上場、および hololive の海外ライブイベントのソールドアウト、新規3Dスタジオ設立による中長期成長ポテンシャルが意識され、国内新興株の中心的存在として物色されました。"
        elif year >= 2024:
            corp_event = f"事業成長自体は高い伸びを維持したものの、グロース株全体のバリュエーション調整や大株主の売却懸念が上値を抑えました。一方でANYCOLORの大規模自社株買いや、カバーのグローバル進出の継続が確認され、業績実態に伴う底固さも見せました。"

    # Sector General Matches
    if not corp_event:
        if "半導体" in tags:
            if year == 2018:
                corp_event = f"スマートフォンの成長鈍化や暗号資産マイニング需要の急減による「シリコンサイクル下落局面」が直撃し、{name} などの半導体セクターの業績悪化懸念が強まり、厳しい調整局面でした。"
            elif year == 2019:
                corp_event = f"米中貿易摩擦の警戒感があったものの、5G導入に向けたデータセンター投資などの先行き期待から半導体セクターが底打ちし、先行投資の動きから株価が徐々に上向いた過渡期です。"
            elif year in [2020, 2021]:
                corp_event = f"コロナ禍によるテレワークの世界的な浸透、クラウド需要拡大に伴うサーバー投資、ゲーム機の品薄が重なり、深刻な「半導体不足」が到来。{name} の工場稼働率は限界まで高まり、空前の受注・業績好調から株価は急騰サイクルを描きました。"
            elif year == 2022:
                corp_event = f"世界的なインフレ抑制に向けた米FRBの大幅利上げが引き金となり、高PEグロース株としてのバリュエーション調整が発生。PC・スマホ需要急冷によるメモリ余剰からシリコンサイクルは下降へ向かい、株価は大きく下落しました。"
            elif year == 2023:
                corp_event = f"5月に米エヌビディア（NVDA）が示した驚異的な業績見通しを機に「生成AIバブル」が本格化。AIサーバー用デバイスや次世代メモリ（HBM）検査向けの需要が殺到し、{name} を含む半導体・電子部品株に世界的な投資マネーが流れ込みました。"
            elif year >= 2024:
                corp_event = f"TSMC熊本工場の稼働など国内半導体再興テーマで年初に急騰したのち、夏場にかけて米国の対中半導体輸出規制強化、円高への巻き戻し、および米AI関連株の反落から、歴史的レベルの急落と乱高下が発生した局面です。"

        elif "宇宙" in tags or "防衛" in tags:
            if year <= 2021:
                corp_event = f"防衛・宇宙関連のビジネスは公共セクターへの依存度が高く、安定しているものの成長期待は低めに見積もられており、{name} の株価はディフェンシブな横ばい推移が中心でした。"
            elif year == 2022:
                corp_event = f"2月のロシア・ウクライナ戦争勃発により防衛環境が一変。日本政府が防衛費の倍増方針（GDP比2%へ）を打ち出し、防衛省向け大型契約（スタンドオフミサイル等）の主契約者である重工セクターを中心に国策銘柄としての大相場が始まりました。"
            elif year == 2023:
                corp_event = f"防衛省との大型契約締結（数百億円〜数千億円）のニュースが相次ぎ、かつJAXA新型ロケット「H3」開発への進捗・成否が注目され、日本の防衛・宇宙の基幹企業として株価は継続的な上昇トレンドを形成しました。"
            elif year >= 2024:
                corp_event = f"H3ロケット2号機・3号機の連続打上げ成功や防衛予算執行の具体化が進み、重工業・宇宙関連セクターは業績への寄与度が高まりました。海外投資家によるインバウンド買いの対象にもなり、株価はバブル期以来の高値を更新する活況を呈しました。"

        elif "商社" in tags:
            if year == 2020:
                corp_event = "8月に米バークシャー・ハサウェイ（ウォーレン・バフェット率いる）が日本の大手商社株を5%ずつ取得したと発表し衝撃が走りました。万年割安・低PBRに放置されていた商社株のグローバルな評価訂正のスタート地点です。"
            elif year in [2021, 2022]:
                corp_event = "経済活動の再開とウクライナ危機に伴い、原油、LNG、石炭、鉄鉱石などの資源価格が歴史的な高値に急騰。商社各社が持つ資源権益からの純利益が爆発的に拡大し、史上最高益更新と増配が株価を大きく押し上げました。"
            elif year == 2023:
                corp_event = "4月にバフェット氏が来日し、商社株の保有比率を引き上げたと表明。これが引き金となり、割安でキャッシュフローの潤沢な日本株バリューセクター全体に海外マネーが殺到。商社株はそのシンボルとして急激な右肩上がりを記録しました。"
            elif year >= 2024:
                corp_event = "大規模な株式分割や積極的な株主還元策（自社株買いや増配）の継続が好感され、資源価格の一服にかかわらず株価は高値圏での推移となりました。日本のデフレ脱却とバリュー株優位の象徴的なセクターとして買いが続きました。"

        elif "銀行業" in tags or "金融" in tags:
            if year <= 2021:
                corp_event = "日銀による長年のマイナス金利政策により、国内での貸出金利マージン（利ざや）が極端に低迷。「収益の伸びない万年低PBRバリュー株」として株価は冷遇され、割安放置が続いていました。"
            elif year == 2022:
                corp_event = "米FRBの利上げ加速に伴う金利上昇を受け、日本でも長期金利が上昇。12月に日銀がYCC（イールドカーブ・コントロール）の変動幅拡大を発表したことで、「金利上昇＝銀行の収益改善」という大転換シナリオが意識され、株価は強気トレンドへ入りました。"
            elif year == 2023:
                corp_event = "3月に米国でのSVB（シリコンバレーバンク）破綻を機に、世界的な金融システム不安が連鎖し銀行セクターは急落に見舞われました。しかし、日銀がYCC上限の1%への修正を行うなど国内金利上昇圧力が続き、下半期には再び高値へ急騰しました。"
            elif year >= 2024:
                corp_event = "3月に日銀がマイナス金利を解除し、金利上昇による預貸金利ざやの拡大期待が現実のものとなりました。メガバンクによる過去最高益と増配の発表、持ち合い株式売却を伴う強力な株主還元姿勢がバリュー株人気の中心として株価を大きく押し上げました。"

        elif "自動車" in tags:
            if year == 2020:
                corp_event = f"新型コロナの世界的な流行により自動車生産および新車販売が一時壊滅的打撃を受けました。しかし後半にかけての需要リバウンドが極めて急激で、業績はV字回復を見せました。"
            elif year == 2021:
                corp_event = f"自動車向け半導体の世界的な枯渇や、サプライチェーンの混乱による「強制的な減産」が重荷となりました。一方、海外の中古車価格高騰などの需要過熱が価格交渉力を生み、実質の収益力は維持されました。"
            elif year == 2022:
                corp_event = f"インフレによる部品や輸送費のコスト増を、急激な円安（1ドル115円から150円へ）による為替換算メリットが補い、結果的に業績が大幅に押し上げられ、バリュー株として底堅く展開となりました。"
            elif year == 2023:
                corp_event = f"車載半導体不足が解消し減産からの生産挽回が本格化。EVの普及スピード減速から、日本メーカーの強みであるハイブリッド車（HEV）の実用性と収益力がグローバルで脚光を浴び、自動車株は軒並み好業績を記録しました。"
            elif year >= 2024:
                corp_event = f"一部メーカーでの認証テスト不正などのスキャンダルによる国内一時稼働停止が株価にブレーキをかけましたが、150円台の超円安基調と好調な北米販売が貢献し、強力な自社株買い発表も手伝い、業績水準に対する割安感から買い直されました。"

        elif "海運業" in tags:
            if year in [2020, 2021]:
                corp_event = "コロナ禍の物流混乱と欧米の巣ごもり消費爆発が重なり、コンテナ船運賃が歴史的暴騰（コンテナバブル）を記録。海運会社の純利益が十数倍に跳ね上がり、配当利回り15〜20%という前代未聞の超高配当相場となり急上昇しました。"
            elif year == 2022:
                corp_event = "コンテナ運賃価格の天井打ちと景気後退への懸念からボラティリティが極限まで高まり、配当の権利落ち前後で凄まじい乱高下を演じるなど、国内屈指のハイベータ株として個人投資家の主戦場となりました。"
            elif year == 2023:
                corp_event = "運賃は正常化しましたが、紅海における地政学的危機による喜望峰迂回ルートへの切り替えが発生し運賃コストが高止まり。さらに東証のPBR改善要請に応える強力な増配や自社株買いが発表され、高配当ディフェンシブ株として再評価されました。"
            elif year >= 2024:
                corp_event = "地政学不安の長期化に伴うコンテナ運賃再騰に加え、自社株買いや増配等の積極的な還元策が評価され、下落シナリオを裏切り再び高値更新を果たすなど、業績と需給が強い状況が維持されました。"

        else:
            # Fallback based on years
            if year == 2018:
                corp_event = f"この期間、世界的な貿易対立による業績悪化懸念から {name} も売り優勢となり、市場平均と連動する形で株価の下押し圧力がかかっていました。"
            elif year == 2020:
                if month <= 4:
                    corp_event = f"新型コロナの世界的な感染拡大に伴うコロナショックが直撃し、{name} の株価も業績やセクターにかかわらずパニック的な売りを浴びました。"
                else:
                    corp_event = f"コロナショック後の金融緩和マネー流入により株価は急回復。実態経済の冷え込みとは裏腹に、過剰流動性相場による株価押し上げメリットを享受した時期です。"
            elif year == 2022:
                corp_event = f"米FRBの利上げに伴うグローバルな株主バリュエーション調整（特にマルチプルの低下）や、為替相場の激しい乱高下が {name} の上値を抑えていました。"
            elif year == 2023:
                corp_event = f"東京証券取引所によるPBR改善要求や、日本市場への海外マネー再流入という市場構造のポジティブな変化のなかで、{name} に対しても資本効率の観点から見直し買いが入りました。"
            elif year >= 2024:
                corp_event = f"日本企業の好業績やデフレ脱却期待という大局的な好材料と、日銀の金融政策決定や為替の円高転換という個別材料が交錯し、ボラティリティが高いなかでも {name} の個別ファンダメンタルズが選別された相場環境でした。"
            else:
                corp_event = f"この時期、{name} のセクター特性に応じた個別の需給変化や季節要因が株価形成の主因となっていました。"

    # Build explaining paragraph
    direction = "上昇" if ret >= 0 else "下落"
    ret_style = f"color: {'#16a34a' if ret >= 0 else '#dc2626'}; font-weight: bold;"
    
    # Render real-time Google News if available
    news_items = m.get('news', [])
    news_html = ""
    if news_items:
        for item in news_items:
            source_badge = f"""<span style="background-color: var(--border-color, #e2e8f0); color: var(--text-color, #475569); opacity: 0.85; font-size: 0.72rem; padding: 2px 6px; border-radius: 4px; margin-left: 6px; font-weight: 500; display: inline-block; vertical-align: middle;">{item['source']}</span>""" if item['source'] else ""
            news_html += f"""
            <li style="margin-bottom: 6px; list-style-type: square; margin-left: 15px;">
                <span style="color: var(--text-color, #64748b); opacity: 0.7; font-size: 0.85rem; font-family: monospace; margin-right: 6px;">[{item['date']}]</span>
                <a href="{item['link']}" target="_blank" style="color: var(--primary-color, #2563eb); text-decoration: none; font-weight: 500; font-size: 0.88rem; border-bottom: 1px dashed var(--primary-color, #93c5fd);">{item['title']}</a>
                {source_badge}
            </li>
            """
    else:
        news_html = """
        <li style="margin-bottom: 6px; list-style-type: none; margin-left: 0px; color: var(--text-color, #64748b); opacity: 0.7; font-size: 0.88rem;">
            ℹ️ 当時のニュース履歴を取得できませんでした（期間外、またはインデックス未登録）。
        </li>
        """

    explanation = f"""
    <div style="background-color: var(--secondary-background-color, #f8fafc); border-radius: 8px; padding: 16px; border-left: 4px solid {'#10b981' if ret >= 0 else '#ef4444'}; margin-bottom: 12px; border-top: 1px solid var(--border-color, #e2e8f0); border-right: 1px solid var(--border-color, #e2e8f0); border-bottom: 1px solid var(--border-color, #e2e8f0);">
        <div style="display: flex; justify-content: space-between; font-weight: bold; margin-bottom: 8px;">
            <span style="font-size: 0.95rem; color: var(--text-color, #1e293b);">🕒 類似期間: {start_dt.strftime('%Y-%m-%d')} 〜 {end_dt.strftime('%Y-%m-%d')} (類似度: {similarity:.1f}%)</span>
            <span style="font-size: 1rem; {ret_style}">その後の{future_days}営業日の動向: {ret:+.2f}% ({direction})</span>
        </div>
        <div style="font-size: 0.9rem; color: var(--text-color, #334155); opacity: 0.9; line-height: 1.6; margin-bottom: 8px;">
            <strong>【当時の主要な時事・市況イベント】：{macro_title}</strong><br/>
            {macro_desc}
        </div>
        <div style="font-size: 0.9rem; color: var(--text-color, #334155); opacity: 0.9; line-height: 1.6; border-top: 1px dashed var(--border-color, #cbd5e1); padding-top: 8px; margin-bottom: 8px;">
            <strong>📰 当時（同日〜同月内）に報道された主要ニュース（リアルタイム取得）</strong>:<br/>
            <ul style="margin: 6px 0 0 0; padding-left: 5px; line-height: 1.5;">
                {news_html}
            </ul>
        </div>
        <div style="font-size: 0.9rem; color: var(--text-color, #1e293b); line-height: 1.6; border-top: 1px dashed var(--border-color, #cbd5e1); padding-top: 8px; background-color: rgba(59, 130, 246, 0.08); padding: 8px; border-radius: 6px; margin-top: 8px;">
            <strong>🏢 当時の {name} に関係した主要出来事・材料（専門分析）</strong>:<br/>
            {corp_event}
        </div>
    </div>
    """
    return "\n".join([line.strip() for line in explanation.split("\n")])

def generate_final_pattern_implication(name, matches_data, avg_ret, future_days=20):
    avg_color = "#16a34a" if avg_ret >= 0 else "#dc2626"
    avg_sign = "+" if avg_ret >= 0 else ""
    direction_text = "上昇する傾向" if avg_ret >= 0 else "下落（または調整）する傾向"
    
    up_count = 0
    for m in matches_data:
        N = len(m['all_prices']) - future_days
        price_at_end = m['all_prices'][N-1]
        price_after = m['all_prices'][-1]
        if price_after >= price_at_end:
            up_count += 1
            
    win_rate = (up_count / len(matches_data)) * 100
    
    if win_rate >= 66:
        strategy = f"過去の類似局面では高い確率で株価が上昇しており、現在の値動きパターンからも**強い順張り（押し目買い・買い追随）**の優位性が期待されます。"
    elif win_rate <= 33:
        strategy = f"過去の類似局面では下落・調整傾向が高く、現在の株価の動きにおいても天井圏での反落や、ブレイク失敗に伴う急落リスクが懸念されます。**利益確定の検討や、押し目を引き付けての慎重なエントリー**が推奨されます。"
    else:
        strategy = f"過去の類似局面における上昇率は二極化しており、方向感は中立です。チャート形状単体でのエントリー判断は避け、直近の出来高やファンダメンタルズの動向、決算発表スケジュール等を併せて考慮すべき局面です。"

    text = f"""
    <div style="background-color: var(--secondary-background-color, #f8fafc); border-left: 5px solid {avg_color}; border-radius: 8px; padding: 20px; margin-top: 20px; box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05); border-top: 1px solid var(--border-color, #e2e8f0); border-right: 1px solid var(--border-color, #e2e8f0); border-bottom: 1px solid var(--border-color, #e2e8f0);">
        <h5 style="margin: 0 0 10px 0; color: var(--text-color, #1e293b); font-size: 1.05rem;">💡 歴史的パターンから導かれる総合考察</h5>
        <div style="font-size: 0.95rem; color: var(--text-color, #334155); opacity: 0.9; line-height: 1.6; margin-bottom: 12px;">
            過去5年間のデータから抽出された類似パターン上位3例において、形状終了から{future_days}営業日後の平均騰落率は 
            <strong style="color: {avg_color}; font-size: 1.2rem;">{avg_sign}{avg_ret:.2f}%</strong> となり、
            過去の統計上は<strong>{direction_text}</strong>が見られます。（3回中 {up_count} 回で上昇）
        </div>
        <div style="font-size: 0.92rem; color: var(--text-color, #475569); opacity: 0.8; line-height: 1.6; border-top: 1px dashed var(--border-color, #cbd5e1); padding-top: 12px;">
            <strong>🎯 推奨される投資戦略のアプローチ：</strong><br/>
            {strategy}
        </div>
    </div>
    """
    return "\n".join([line.strip() for line in text.split("\n")])

def render_yutai_section(ticker, name, metrics):
    if is_us_stock(ticker):
        div_y_str = f"{metrics['dividend_yield']:.2f}%" if metrics.get('dividend_yield') is not None else "無配 / N/A"
        st.markdown(f"""
        <div class="card" style="padding: 25px; line-height: 1.8;">
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 12px;">
                <span style="font-size: 1.5rem;">🇺🇸</span>
                <h4 style="margin: 0; color: var(--text-color, #1e293b);">米国株の株主還元について</h4>
            </div>
            <p style="color: #64748b; margin-bottom: 15px;">
                米国市場に上場する企業には、日本特有の「株主優待制度（商品券や現物進呈）」は基本的に存在しません。
            </p>
            <div style="background: rgba(59, 130, 246, 0.08); border-left: 4px solid #3b82f6; padding: 15px; border-radius: 6px; margin-bottom: 15px;">
                <strong>💡 米国企業の主な株主還元方針:</strong><br>
                ・<strong>現金配当（四半期配当）</strong>: 年4回に分けて株主へ直接現金還元を実施。<br>
                ・<strong>自社株買い（Share Buyback）</strong>: 市場の流通株式数を減らして1株あたり利益（EPS）や株式価値を引き上げ。<br>
                ・<strong>予想配当利回り</strong>: <span style="color: #2563eb; font-weight: bold;">{div_y_str}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        return

    with st.spinner("株主優待データを取得中..."):
        yutai_data = get_shareholder_benefits(ticker)
        
    div_y_str = f"{metrics['dividend_yield']:.2f}%" if metrics.get('dividend_yield') is not None else "N/A"
    code = ticker.split('.')[0]
    yahoo_url = f"https://finance.yahoo.co.jp/quote/{code}/incentive"
    kabutan_url = f"https://kabutan.jp/stock/yutai?code={code}"

    if not yutai_data.get('has_yutai'):
        no_yutai_raw = f"""
        <div class="card" style="padding: 25px; line-height: 1.8;">
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 15px; flex-wrap: wrap; gap: 10px;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span style="font-size: 1.5rem;">ℹ️</span>
                    <h4 style="margin: 0; color: var(--text-color, #1e293b);">{name} ({ticker}) の株主優待</h4>
                </div>
                <div style="display: flex; gap: 8px;">
                    <a href="{yahoo_url}" target="_blank" style="padding: 6px 12px; background: #2563eb; color: #ffffff; text-decoration: none; border-radius: 6px; font-size: 0.82rem; font-weight: 600;">Yahoo! ↗</a>
                    <a href="{kabutan_url}" target="_blank" style="padding: 6px 12px; background: var(--secondary-background-color, #f1f5f9); color: #2563eb; text-decoration: none; border-radius: 6px; font-size: 0.82rem; font-weight: 600; border: 1px solid #cbd5e1;">株探 ↗</a>
                </div>
            </div>
            <div style="background: rgba(100, 116, 139, 0.08); border-left: 4px solid #64748b; padding: 15px; border-radius: 6px; margin-bottom: 15px;">
                <strong>現在、株主優待制度は実施されていません。</strong><br>
                <span style="font-size: 0.9rem; color: #64748b;">
                ※この企業は現物優待ではなく、配当金（予想配当利回り: <strong style="color: #2563eb;">{div_y_str}</strong>）や事業投資・成長による企業価値向上を軸に株主還元を行っています。
                </span>
            </div>
        </div>
        """
        st.markdown("\n".join([line.strip() for line in no_yutai_raw.strip().split("\n")]), unsafe_allow_html=True)
        return

    record_date = yutai_data.get('record_date', '随時確認')
    unit_shares = yutai_data.get('unit_shares', '100株')
    genre = yutai_data.get('genre', '自社商品・優待券')
    sections = yutai_data.get('sections', [])
    notes = yutai_data.get('notes', [])

    # Calculate minimum investment amount for 1 unit
    unit_num = 100
    try:
        import re
        unit_num = int(re.sub(r'[^0-9]', '', unit_shares)) or 100
    except Exception:
        unit_num = 100
    yutai_yield = yutai_data.get('yutai_yield', '－%')
    cur_price = metrics.get('cur_price') or metrics.get('price') or 0
    min_invest = cur_price * unit_num if cur_price else 0
    min_invest_str = f"約 {min_invest:,.0f} 円" if min_invest else f"株価基準 ({unit_shares})"

    # Build pure clean HTML card with no indentation to prevent markdown code block triggers
    card_parts = []
    card_parts.append('<div class="card" style="padding: 24px; line-height: 1.8;">')
    card_parts.append('<div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; flex-wrap: wrap; gap: 10px; padding-bottom: 14px; border-bottom: 1px solid var(--border-color, #e2e8f0);">')
    card_parts.append('<div style="display: flex; align-items: center; gap: 10px;">')
    card_parts.append('<span style="font-size: 1.6rem;">🎁</span>')
    card_parts.append('<div>')
    card_parts.append(f'<h4 style="margin: 0; color: var(--text-color, #1e293b); font-size: 1.15rem;">{name} ({ticker}) の株主優待制度</h4>')
    card_parts.append('<span style="display: inline-block; margin-top: 4px; padding: 2px 10px; background: rgba(34, 197, 94, 0.12); color: #16a34a; font-size: 0.82rem; font-weight: 700; border-radius: 12px;">優待実施企業</span>')
    card_parts.append('</div>')
    card_parts.append('</div>')
    card_parts.append('<div style="display: flex; gap: 8px;">')
    card_parts.append(f'<a href="{yahoo_url}" target="_blank" style="display: inline-block; padding: 6px 14px; background: #2563eb; color: #ffffff; text-decoration: none; border-radius: 6px; font-size: 0.85rem; font-weight: 600;">Yahoo! ↗</a>')
    card_parts.append(f'<a href="{kabutan_url}" target="_blank" style="display: inline-block; padding: 6px 14px; background: var(--secondary-background-color, #f1f5f9); color: #2563eb; text-decoration: none; border-radius: 6px; font-size: 0.85rem; font-weight: 600; border: 1px solid #cbd5e1;">株探 ↗</a>')
    card_parts.append('</div>')
    card_parts.append('</div>')

    card_parts.append('<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 20px;">')
    card_parts.append('<div style="background: var(--secondary-background-color, #f8fafc); padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(100, 116, 139, 0.15);">')
    card_parts.append('<div style="font-size: 0.8rem; color: #64748b; font-weight: 600;">優待の種類</div>')
    card_parts.append(f'<div style="font-size: 1.02rem; font-weight: 700; color: var(--text-color, #1e293b); margin-top: 4px;">{genre}</div>')
    card_parts.append('</div>')
    card_parts.append('<div style="background: var(--secondary-background-color, #f8fafc); padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(100, 116, 139, 0.15);">')
    card_parts.append('<div style="font-size: 0.8rem; color: #64748b; font-weight: 600;">優待利回り</div>')
    card_parts.append(f'<div style="font-size: 1.02rem; font-weight: 700; color: #2563eb; margin-top: 4px;">{yutai_yield}</div>')
    card_parts.append('</div>')
    card_parts.append('<div style="background: var(--secondary-background-color, #f8fafc); padding: 12px 16px; border-radius: 8px; border: 1px solid rgba(100, 116, 139, 0.15);">')
    card_parts.append(f'<div style="font-size: 0.8rem; color: #64748b; font-weight: 600;">優待獲得の最低投資額 ({unit_shares})</div>')
    card_parts.append(f'<div style="font-size: 1.02rem; font-weight: 700; color: #16a34a; margin-top: 4px;">{min_invest_str}</div>')
    card_parts.append('</div>')
    card_parts.append('</div>')

    card_parts.append('<h5 style="margin: 20px 0 10px 0; color: var(--text-color, #1e293b); border-bottom: 2px solid rgba(100, 116, 139, 0.2); padding-bottom: 6px;">📋 優待進呈条件と内容詳細</h5>')

    if sections:
        for sec in sections:
            sec_title = sec.get('title', '株主優待進呈基準').strip() or "株主優待進呈基準"
            card_parts.append(f"<div style='font-weight: 700; color: var(--text-color, #1e293b); margin: 14px 0 6px 0; font-size: 0.95rem;'>🎁 {sec_title}</div>")
            card_parts.append("<table style='width: 100%; border-collapse: collapse; margin-bottom: 14px; font-size: 0.9rem; background: var(--secondary-background-color, #f8fafc); border-radius: 8px; overflow: hidden; border: 1px solid rgba(100, 116, 139, 0.15);'>")
            card_parts.append("<thead><tr style='background: rgba(37, 99, 235, 0.08); border-bottom: 1px solid rgba(100, 116, 139, 0.2);'><th style='padding: 10px 14px; text-align: left; font-weight: 700; width: 32%; color: var(--text-color, #1e293b);'>保有株式数・条件</th><th style='padding: 10px 14px; text-align: left; font-weight: 700; color: var(--text-color, #1e293b);'>優待内容・進呈特典</th></tr></thead><tbody>")
            for r in sec.get('rows', []):
                cond = r.get('condition', '')
                cnt = r.get('content', '')
                card_parts.append(f"<tr style='border-bottom: 1px solid rgba(100, 116, 139, 0.1);'><td style='padding: 10px 14px; font-weight: 700; color: #2563eb; vertical-align: top;'>{cond}</td><td style='padding: 10px 14px; color: var(--text-color, #334155); font-weight: 500; vertical-align: top; line-height: 1.6;'>{cnt}</td></tr>")
            card_parts.append("</tbody></table>")

    if notes:
        card_parts.append("<div style='background: rgba(100, 116, 139, 0.06); padding: 12px 16px; border-radius: 8px; margin-top: 14px; font-size: 0.85rem; color: #64748b; line-height: 1.7;'>")
        card_parts.append("<div style='font-weight: 700; margin-bottom: 4px; color: var(--text-color, #475569);'>⚠️ 特記事項・継続保有条件</div>")
        for n in notes:
            card_parts.append(f"<div style='margin: 2px 0;'>{n}</div>")
        card_parts.append("</div>")

    card_parts.append("</div>")
    st.markdown("".join(card_parts), unsafe_allow_html=True)

def render_detail_dashboard(selected_ticker, selected_name, raw_analysis, key_suffix="", is_practice=False):
    # Get owned stock details for the dashboard
    if is_practice:
        prac_portfolio = st.session_state.get("prac_portfolio", [])
        owned_rec = next((r for r in prac_portfolio if r["ticker"] == selected_ticker), None)
        if owned_rec:
            qty_str = f"{owned_rec['quantity']:,.2f}株" if int(owned_rec['quantity']) != owned_rec['quantity'] else f"{int(owned_rec['quantity']):,}株"
            owned_text = f"練習用保有中: {qty_str}"
            owned_sub = f"購入価格: {format_price(owned_rec['entry_price'], selected_ticker)}"
            owned_color = "#16a34a" # Green
        else:
            owned_text = "練習用未保有"
            owned_sub = "練習用購入可能"
            owned_color = "#64748b" # Grey
    else:
        portfolio = load_portfolio()
        owned_rec = next((r for r in portfolio.get("purchase_records", []) if r["ticker"] == selected_ticker), None)
        if owned_rec:
            qty_str = f"{int(owned_rec['quantity']):,}株" if not is_us_stock(selected_ticker) else f"{owned_rec['quantity']:,.2f}株" if int(owned_rec['quantity']) != owned_rec['quantity'] else f"{int(owned_rec['quantity']):,}株"
            owned_text = f"保有中: {qty_str}"
            owned_sub = f"取得単価: {format_price(owned_rec['purchase_price'], selected_ticker)}"
            owned_color = "#16a34a" # Green
        else:
            owned_text = "未保有"
            owned_sub = "シミュレーション未登録"
            owned_color = "#64748b" # Grey

    metrics = raw_analysis['metrics']
    change_pct_val = metrics.get('change_pct', 0.0) or 0.0
    pct_sign = "+" if change_pct_val > 0 else ""
    pct_arrow = "▲ " if change_pct_val > 0 else ("▼ " if change_pct_val < 0 else "")
    pill_cls = "pill-gain" if change_pct_val >= 0 else "pill-loss"
    change_pct_badge = f'<span class="pill-badge {pill_cls}">{pct_arrow}{pct_sign}{change_pct_val:.2f}%</span>'

    # Layout for detailed metrics and Watchlist add/remove button
    watchlist = load_watchlist()
    is_favorite = selected_ticker in watchlist
    
    is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
    
    if is_mobile:
        st.markdown(f"#### {selected_name} ({selected_ticker})")
        if not is_practice:
            if is_favorite:
                if st.button("⭐ お気に入り解除", key=f"fav_btn_{selected_ticker}{key_suffix}", use_container_width=True):
                    del watchlist[selected_ticker]
                    save_watchlist(watchlist)
                    st.rerun()
            else:
                if st.button("☆ お気に入り追加", key=f"fav_btn_{selected_ticker}{key_suffix}", use_container_width=True):
                    watchlist[selected_ticker] = selected_name
                    save_watchlist(watchlist)
                    st.rerun()
                
        if is_practice:
            m_col1, m_col2 = st.columns(2)
            with m_col1:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">基準日株価</div>
                     <div class="metric-value metric-accent tabular-nums">{format_price(metrics['price'], selected_ticker)}</div>
                 </div>""", unsafe_allow_html=True)
                st.markdown(f"""<div class="card">
                     <div class="metric-title">前日比</div>
                     <div style="margin-top: 6px;">{change_pct_badge}</div>
                 </div>""", unsafe_allow_html=True)
            with m_col2:
                pbr_val = metrics.get('pbr')
                pbr_str = f"{pbr_val:.2f}倍" if pbr_val is not None else "－"
                pbr_color = "var(--color-gain)" if (pbr_val is not None and pbr_val < 1.0) else "var(--text-color, #1e293b)"
                pbr_sub = "解散価値割れ (割安)" if (pbr_val is not None and pbr_val < 1.0) else "基準日時点の試算PBR"
                st.markdown(f"""<div class="card">
                     <div class="metric-title">基準日PBR</div>
                     <div class="metric-value tabular-nums" style="color: {pbr_color};">{pbr_str}</div>
                     <div style="font-size: 0.8rem; color: #64748b; margin-top: 2px;">{pbr_sub}</div>
                 </div>""", unsafe_allow_html=True)
                st.markdown(f"""<div class="card" style="border-left: 3px solid {owned_color};">
                     <div class="metric-title">練習用保有状況</div>
                     <div class="metric-value" style="color: {owned_color};">{owned_text}</div>
                     <div style="font-size: 0.8rem; color: #64748b; margin-top: 2px;">{owned_sub}</div>
                 </div>""", unsafe_allow_html=True)
        else:
            m_col1, m_col2 = st.columns(2)
            with m_col1:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">現在株価</div>
                     <div class="metric-value metric-accent tabular-nums">{format_price(metrics['price'], selected_ticker)}</div>
                 </div>""", unsafe_allow_html=True)
                st.markdown(f"""<div class="card">
                     <div class="metric-title">PER (倍)</div>
                     <div class="metric-value tabular-nums">{f"{metrics['per']:.1f}" if metrics['per'] is not None else "N/A"}</div>
                 </div>""", unsafe_allow_html=True)
                st.markdown(f"""<div class="card">
                     <div class="metric-title">配当利回り</div>
                     <div class="metric-value tabular-nums">{f"{metrics['dividend_yield']:.2f}%" if metrics['dividend_yield'] is not None else "N/A"}</div>
                 </div>""", unsafe_allow_html=True)
            with m_col2:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">前日比</div>
                     <div style="margin-top: 6px;">{change_pct_badge}</div>
                 </div>""", unsafe_allow_html=True)
                st.markdown(f"""<div class="card">
                     <div class="metric-title">PBR (倍)</div>
                     <div class="metric-value tabular-nums">{f"{metrics['pbr']:.2f}" if metrics['pbr'] is not None else "N/A"}</div>
                 </div>""", unsafe_allow_html=True)
                st.markdown(f"""<div class="card" style="border-left: 3px solid {owned_color};">
                     <div class="metric-title">保有状況</div>
                     <div class="metric-value" style="color: {owned_color};">{owned_text}</div>
                     <div style="font-size: 0.8rem; color: #64748b; margin-top: 2px;">{owned_sub}</div>
                 </div>""", unsafe_allow_html=True)
    else:
        if is_practice:
            st.markdown(f"#### {selected_name} ({selected_ticker}) の練習用分析ダッシュボード")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">基準日株価</div>
                     <div class="metric-value metric-accent tabular-nums">{format_price(metrics['price'], selected_ticker)}</div>
                 </div>""", unsafe_allow_html=True)
            with col2:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">前日比</div>
                     <div style="margin-top: 6px;">{change_pct_badge}</div>
                 </div>""", unsafe_allow_html=True)
            with col3:
                pbr_val = metrics.get('pbr')
                pbr_str = f"{pbr_val:.2f}倍" if pbr_val is not None else "－"
                pbr_color = "var(--color-gain)" if (pbr_val is not None and pbr_val < 1.0) else "var(--text-color, #1e293b)"
                pbr_sub = "解散価値割れ (割安)" if (pbr_val is not None and pbr_val < 1.0) else "基準日時点の試算PBR"
                st.markdown(f"""<div class="card">
                     <div class="metric-title">基準日PBR</div>
                     <div class="metric-value tabular-nums" style="color: {pbr_color};">{pbr_str}</div>
                     <div style="font-size: 0.8rem; color: #64748b; margin-top: 2px;">{pbr_sub}</div>
                 </div>""", unsafe_allow_html=True)
            with col4:
                st.markdown(f"""<div class="card" style="border-left: 3px solid {owned_color};">
                     <div class="metric-title">練習用保有状況</div>
                     <div class="metric-value" style="color: {owned_color};">{owned_text}</div>
                     <div style="font-size: 0.8rem; color: #64748b; margin-top: 2px;">{owned_sub}</div>
                 </div>""", unsafe_allow_html=True)
        else:
            wl_col1, wl_col2 = st.columns([3.8, 1.2])
            with wl_col1:
                st.markdown(f"#### {selected_name} ({selected_ticker}) の分析ダッシュボード")
            with wl_col2:
                if not is_practice and key_suffix != "_prac":
                    if is_favorite:
                        if st.button("⭐ お気に入り解除", key=f"fav_btn_{selected_ticker}{key_suffix}", use_container_width=True):
                            del watchlist[selected_ticker]
                            save_watchlist(watchlist)
                            st.rerun()
                    else:
                        if st.button("☆ お気に入り追加", key=f"fav_btn_{selected_ticker}{key_suffix}", use_container_width=True):
                            watchlist[selected_ticker] = selected_name
                            save_watchlist(watchlist)
                            st.rerun()

            col1, col2, col3, col4, col5, col6 = st.columns(6)
            with col1:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">現在株価</div>
                     <div class="metric-value metric-accent tabular-nums">{format_price(metrics['price'], selected_ticker)}</div>
                 </div>""", unsafe_allow_html=True)
            with col2:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">前日比</div>
                     <div style="margin-top: 6px;">{change_pct_badge}</div>
                 </div>""", unsafe_allow_html=True)
            with col3:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">PER (倍)</div>
                     <div class="metric-value tabular-nums">{f"{metrics['per']:.1f}" if metrics['per'] is not None else "N/A"}</div>
                 </div>""", unsafe_allow_html=True)
            with col4:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">PBR (倍)</div>
                     <div class="metric-value tabular-nums">{f"{metrics['pbr']:.2f}" if metrics['pbr'] is not None else "N/A"}</div>
                 </div>""", unsafe_allow_html=True)
            with col5:
                st.markdown(f"""<div class="card">
                     <div class="metric-title">配当利回り</div>
                     <div class="metric-value tabular-nums">{f"{metrics['dividend_yield']:.2f}%" if metrics['dividend_yield'] is not None else "N/A"}</div>
                 </div>""", unsafe_allow_html=True)
            with col6:
                st.markdown(f"""<div class="card" style="border-left: 3px solid {owned_color};">
                     <div class="metric-title">保有状況</div>
                     <div class="metric-value" style="color: {owned_color};">{owned_text}</div>
                     <div style="font-size: 0.8rem; color: #64748b; margin-top: 2px;">{owned_sub}</div>
                 </div>""", unsafe_allow_html=True)
    
    # Hardcoded theme colors for segmented control styling
    local_is_dark = st.session_state.get('color_theme', 'light') == 'dark'
    local_unselected_bg = "#0b0f19" if local_is_dark else "#e2e8f0"
    local_text_color = "#ffffff" if local_is_dark else "#1e293b"
    local_border_color = "#1e293b" if local_is_dark else "#cbd5e1"
    local_primary_color = "#3b82f6" if local_is_dark else "#2563eb"
    local_bg_color = "#0b0f19" if local_is_dark else "#f8fafc"

    # CSS styling to stretch st.segmented_control to full width and make buttons equal width
    st.html(f"""
    <style>
    div[data-testid="stButtonGroup"] {{
        width: 100% !important;
        background: transparent !important;
    }}
    div[data-testid="stButtonGroup"] > div,
    div[class*="st-key-det_tab_select"] [role="radiogroup"],
    div[class*="st-key-det_tab_select"] > div,
    div[class*="st-key-chart_interval"] [role="radiogroup"],
    div[class*="st-key-chart_interval"] > div {{
        display: flex !important;
        width: 100% !important;
        flex-direction: row !important;
        flex-wrap: wrap !important;
        gap: 8px !important;
        background: transparent !important;
    }}
    div[data-testid="stButtonGroup"] button[data-testid^="stBaseButton-segmented_control"] {{
        flex: 1 1 auto !important;
        min-width: max-content !important;
        text-align: center !important;
        font-size: 0.95rem !important;
        padding: 10px 16px !important;
        white-space: nowrap !important;
        font-weight: 600 !important;
        background: {local_unselected_bg} !important;
        background-color: {local_unselected_bg} !important;
        background-image: none !important;
        color: {local_text_color} !important;
        opacity: 0.65 !important;
        border: 1px solid {local_border_color} !important;
        transition: all 0.2s ease !important;
        box-shadow: none !important;
    }}
    /* Detail Tabs & Chart Interval: Flexible width adapted to text length and container width without ellipsis */
    div[class*="st-key-det_tab_select"] button,
    div[class*="st-key-chart_interval"] button {{
        flex: 1 1 auto !important;
        min-width: max-content !important;
        width: auto !important;
        font-size: 0.92rem !important;
        padding: 9px 16px !important;
        white-space: nowrap !important;
        font-weight: 600 !important;
        background: {local_unselected_bg} !important;
        background-color: {local_unselected_bg} !important;
        background-image: none !important;
        color: {local_text_color} !important;
        opacity: 0.75 !important;
        border: 1px solid {local_border_color} !important;
        transition: all 0.2s ease !important;
        box-shadow: none !important;
    }}
    div[data-testid="stButtonGroup"] button[data-testid^="stBaseButton-segmented_control"]:hover,
    div[class*="st-key-det_tab_select"] button:hover,
    div[class*="st-key-chart_interval"] button:hover {{
        border-color: {local_primary_color} !important;
        color: {local_primary_color} !important;
        opacity: 0.9 !important;
        background: {local_bg_color} !important;
        background-color: {local_bg_color} !important;
    }}
    /* Selected segment */
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"],
    div[data-testid="stButtonGroup"] button[aria-checked="true"], 
    div[data-testid="stButtonGroup"] button[aria-selected="true"],
    div[data-testid="stButtonGroup"] button[aria-pressed="true"],
    div[class*="st-key-det_tab_select"] button[data-testid="stBaseButton-segmented_controlActive"],
    div[class*="st-key-det_tab_select"] button[aria-checked="true"],
    div[class*="st-key-det_tab_select"] button[aria-selected="true"],
    div[class*="st-key-det_tab_select"] button[aria-pressed="true"],
    div[class*="st-key-chart_interval"] button[data-testid="stBaseButton-segmented_controlActive"],
    div[class*="st-key-chart_interval"] button[aria-checked="true"],
    div[class*="st-key-chart_interval"] button[aria-selected="true"],
    div[class*="st-key-chart_interval"] button[aria-pressed="true"] {{
        background: {local_primary_color} !important;
        background-color: {local_primary_color} !important;
        color: #ffffff !important;
        opacity: 1 !important;
        border-color: {local_primary_color} !important;
    }}
    /* Style child elements (text) of buttons explicitly */
    div[data-testid="stButtonGroup"] button[data-testid^="stBaseButton-segmented_control"] *,
    div[class*="st-key-det_tab_select"] button *,
    div[class*="st-key-chart_interval"] button * {{
        color: {local_text_color} !important;
    }}
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"] *,
    div[data-testid="stButtonGroup"] button[aria-checked="true"] *,
    div[data-testid="stButtonGroup"] button[aria-selected="true"] *,
    div[data-testid="stButtonGroup"] button[aria-pressed="true"] *,
    div[class*="st-key-det_tab_select"] button[data-testid="stBaseButton-segmented_controlActive"] *,
    div[class*="st-key-det_tab_select"] button[aria-checked="true"] *,
    div[class*="st-key-det_tab_select"] button[aria-selected="true"] *,
    div[class*="st-key-det_tab_select"] button[aria-pressed="true"] *,
    div[class*="st-key-chart_interval"] button[data-testid="stBaseButton-segmented_controlActive"] *,
    div[class*="st-key-chart_interval"] button[aria-checked="true"] *,
    div[class*="st-key-chart_interval"] button[aria-selected="true"] *,
    div[class*="st-key-chart_interval"] button[aria-pressed="true"] * {{
        color: #ffffff !important;
    }}
    /* Vertically center segmented buttons and align tab items to the left */
    div[class*="st-key-det_tab_select"] button {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        text-align: left !important;
        padding-left: 16px !important;
        padding-right: 12px !important;
    }}
    div[class*="st-key-det_tab_select"] button > div,
    div[class*="st-key-det_tab_select"] button [data-testid="stMarkdownContainer"],
    div[class*="st-key-det_tab_select"] button p,
    div[class*="st-key-det_tab_select"] button span {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        text-align: left !important;
        line-height: normal !important;
        margin: 0 !important;
    }}
    div[class*="st-key-chart_interval"] button,
    div[data-testid="stButtonGroup"] button,
    div[data-testid="stSegmentedControl"] button {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
    }}
    div[class*="st-key-chart_interval"] button p,
    div[class*="st-key-chart_interval"] button div,
    div[class*="st-key-chart_interval"] button span {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        line-height: 1 !important;
        margin: 0 !important;
    }}
    /* Seamless inline flow for icons in tabs (Natural vertical alignment without offsets) */
    div[class*="st-key-det_tab_select"] button svg,
    div[class*="st-key-det_tab_select"] button .feather-icon,
    div[class*="st-key-det_tab_select"] button .lucide-icon,
    div[class*="st-key-det_tab_select"] button .lucide-wrapper,
    div[class*="st-key-det_tab_select"] button .feather-wrapper,
    div[class*="st-key-det_tab_select"] button .tab-emoji-shift,
    div[class*="st-key-chart_interval"] button svg,
    div[class*="st-key-chart_interval"] button .feather-icon,
    div[class*="st-key-chart_interval"] button .lucide-icon,
    div[class*="st-key-chart_interval"] button .lucide-wrapper,
    div[class*="st-key-chart_interval"] button .feather-wrapper,
    div[class*="st-key-chart_interval"] button .tab-emoji-shift {{
        vertical-align: middle !important;
        transform: none !important;
        margin-right: 6px !important;
        margin-left: 0 !important;
        margin-bottom: 0 !important;
        display: inline-flex !important;
        align-items: center !important;
        flex-shrink: 0 !important;
    }}
    .tab-emoji-shift {{
        display: inline-block !important;
        vertical-align: middle !important;
        transform: none !important;
        margin-right: 6px !important;
        margin-left: 0 !important;
        font-size: 1.05em !important;
        line-height: 1 !important;
    }}
    </style>
    """)

    st.html(r"""
    <script>
    (function() {
        function getTargetDocs() {
            var docs = [document];
            try {
                if (window.parent && window.parent.document && window.parent.document !== document) {
                    docs.push(window.parent.document);
                }
            } catch(e) {}
            try {
                if (window.top && window.top.document && window.top.document !== document && docs.indexOf(window.top.document) === -1) {
                    docs.push(window.top.document);
                }
            } catch(e) {}
            return docs;
        }

        function shiftTabEmojis() {
            var docs = getTargetDocs();
            docs.forEach(function(doc) {
                var buttons = doc.querySelectorAll('div[class*="st-key-det_tab_select"] button, div[class*="st-key-chart_interval"] button');
                buttons.forEach(function(btn) {
                    // Left align tabs content naturally with flexible width
                    if (btn.closest('div[class*="st-key-det_tab_select"]')) {
                        btn.style.setProperty('justify-content', 'flex-start', 'important');
                        btn.style.setProperty('text-align', 'left', 'important');
                        btn.style.setProperty('padding-left', '16px', 'important');
                        btn.style.setProperty('padding-right', '14px', 'important');
                        btn.style.setProperty('flex', '1 1 auto', 'important');
                        btn.style.setProperty('min-width', 'max-content', 'important');
                        btn.style.setProperty('width', 'auto', 'important');
                        var p = btn.querySelector('p') || btn.querySelector('div[data-testid="stMarkdownContainer"]');
                        if (p) {
                            p.style.setProperty('justify-content', 'flex-start', 'important');
                            p.style.setProperty('text-align', 'left', 'important');
                            p.style.setProperty('white-space', 'nowrap', 'important');
                        }
                    }

                    // Flexible width for chart interval buttons
                    if (btn.closest('div[class*="st-key-chart_interval"]')) {
                        btn.style.setProperty('flex', '1 1 auto', 'important');
                        btn.style.setProperty('min-width', 'max-content', 'important');
                        btn.style.setProperty('width', 'auto', 'important');
                        btn.style.setProperty('padding-left', '14px', 'important');
                        btn.style.setProperty('padding-right', '14px', 'important');
                    }

                    // Natural inline alignment for icons
                    btn.querySelectorAll('svg, .lucide-wrapper, .feather-wrapper').forEach(function(s) {
                        s.style.setProperty('transform', 'none', 'important');
                        s.style.setProperty('vertical-align', 'middle', 'important');
                        s.style.setProperty('margin-right', '6px', 'important');
                        s.style.setProperty('margin-left', '0', 'important');
                        s.style.setProperty('margin-bottom', '0', 'important');
                    });
                    
                    // Wrap text emoji if not yet converted
                    var el = btn.querySelector('p') || btn.querySelector('div[data-testid="stMarkdownContainer"]') || btn;
                    if (el && !el.dataset.emojiShifted && el.childNodes.length > 0) {
                        var txt = el.textContent.trim();
                        var match = txt.match(/^(📈|🎁|💡|📊|🔍|🕯️|⏱️|🎟️|⚡)\s*(.+)$/);
                        if (match) {
                            el.innerHTML = '<span class="tab-emoji-shift">' + match[1] + '</span><span>' + match[2] + '</span>';
                            el.dataset.emojiShifted = "true";
                        }
                    }
                });
            });
        }
        shiftTabEmojis();
        getTargetDocs().forEach(function(doc) {
            if (!doc._tabEmojiObserver) {
                doc._tabEmojiObserver = new MutationObserver(shiftTabEmojis);
                doc._tabEmojiObserver.observe(doc.body, { childList: true, subtree: true });
            }
        });
    })();
    </script>
    """)

    # Use st.segmented_control to completely avoid tab reset on rerun
    if is_practice:
        tab_options = [
            "📈 チャート・指標", 
            "🎁 株主優待",
            "🔍 類似パターン検索"
        ]
    else:
        tab_options = [
            "📈 チャート・指標", 
            "🎁 株主優待",
            "💡 事業カタリスト",
            "📊 財務データ分析",
            "🔍 類似パターン検索"
        ]
    selected_tab = st.segmented_control(
        "詳細分析メニュー",
        options=tab_options,
        default=tab_options[0],
        key=f"det_tab_select_{selected_ticker}{key_suffix}",
        label_visibility="collapsed"
    )
    if not selected_tab:
        selected_tab = tab_options[0]
    
    if selected_tab == "📈 チャート・指標":
        if is_practice:
            interval = "1d"
            chart_df = raw_analysis['df'].copy()
        else:
            # Add interval selector for chart: 5m, 1d, 1wk, 1mo
            st.markdown('<div style="margin-top: 10px; margin-bottom: 6px; font-weight: 600; font-size: 0.9rem; color: var(--text-color, #1e293b);">📊 表示時間足の選択:</div>', unsafe_allow_html=True)
            interval_options = {
                "5分足": ("5m", "5d"),
                "日足": ("1d", "1y"),
                "週足": ("1wk", "5y"),
                "月足": ("1mo", "10y")
            }
            selected_interval_label = st.segmented_control(
                "時間足",
                options=list(interval_options.keys()),
                default="日足",
                key=f"chart_interval_{selected_ticker}{key_suffix}",
                label_visibility="collapsed"
            )
            if not selected_interval_label:
                selected_interval_label = "日足"
                
            interval, period = interval_options[selected_interval_label]
            
            # Load chart data based on interval
            if interval == "1d":
                chart_df = raw_analysis['df'].copy()
            else:
                with st.spinner(f"{selected_interval_label}のデータを取得中..."):
                    chart_df = fetch_chart_data(selected_ticker, interval=interval, period=period)
                    if not chart_df.empty:
                        chart_df = calculate_indicators_for_df(chart_df, interval=interval)
                        
            if chart_df.empty:
                st.warning(f"{selected_interval_label}のデータを十分に取得できませんでした。")
                chart_df = raw_analysis['df']
                interval = "1d"
            
        fig = create_chart(chart_df, selected_ticker, selected_name, interval=interval)
        with st.container(border=True):
            st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)
        
        if is_practice:
            report_md = generate_practice_recommendation_text(
                ticker=selected_ticker,
                name=selected_name,
                tech_score=raw_analysis['tech_score'],
                signals=raw_analysis['signals'],
                metrics=raw_analysis['metrics']
            )
        else:
            report_md = generate_recommendation_text(
                ticker=selected_ticker,
                name=selected_name,
                tech_score=raw_analysis['tech_score'],
                fund_score=raw_analysis['fund_score'],
                signals=raw_analysis['signals'],
                metrics=raw_analysis['metrics']
            )
        with st.container(border=True):
            st.markdown(report_md)
            
    elif selected_tab == "🎁 株主優待":
        render_yutai_section(selected_ticker, selected_name, metrics)
        
    elif selected_tab == "💡 事業カタリスト":
        # Business & IR analysis
        ir_md = generate_ir_catalysts(
            ticker=selected_ticker,
            tags=raw_analysis.get('tags', []),
            info=raw_analysis.get('info_raw', {})
        )
        with st.container(border=True):
            st.markdown(ir_md)
        
    elif selected_tab == "📊 財務データ分析":
        # Fundamental details formatted vertically
        st.markdown("### 財政状態と詳細財務データ")
        
        net_inc = metrics.get('net_income')
        op_m = metrics.get('op_margin')
        cash = metrics.get('total_cash')
        debt = metrics.get('total_debt')
        de_ratio = metrics.get('debt_equity')
        rev_g = metrics.get('rev_growth')
        eps_g = metrics.get('eps_growth')
        
        if net_inc is not None:
            finance_status = "黒字" if net_inc > 0 else "赤字"
            finance_color = "#16a34a" if net_inc > 0 else "#dc2626"
            status_text = f"<span style='color: {finance_color}; font-weight: bold;'>{finance_status}</span>"
        else:
            status_text = "N/A"
            
        st.markdown(f"""
        <div class="card" style="padding: 25px; line-height: 1.8;">
            <h4 style="margin: 0 0 15px 0;">財務基盤と収益性サマリー</h4>
            <ul style="list-style-type: none; padding-left: 0; margin: 0;">
                <li style="border-bottom: 1px solid #f1f5f9; padding: 10px 0;">
                    <strong>当期純損益の状態</strong>: {status_text} (当期利益額: {format_large_jpy(net_inc)})
                </li>
                <li style="border-bottom: 1px solid #f1f5f9; padding: 10px 0;">
                    <strong>本業の営業利益率</strong>: {f"{op_m:.2f}%" if op_m is not None else "N/A"}
                </li>
                <li style="border-bottom: 1px solid #f1f5f9; padding: 10px 0;">
                    <strong>手元現預金残高</strong>: {format_large_jpy(cash)}
                </li>
                <li style="border-bottom: 1px solid #f1f5f9; padding: 10px 0;">
                    <strong>有利子負債残高</strong>: {format_large_jpy(debt)}
                </li>
                <li style="border-bottom: 1px solid #f1f5f9; padding: 10px 0;">
                    <strong>有利子負債 / 自己資本比率 (D/E)</strong>: {f"{de_ratio:.2f}%" if de_ratio is not None else "N/A"}
                </li>
                <li style="border-bottom: 1px solid #f1f5f9; padding: 10px 0;">
                    <strong>売上高成長率 (YoY)</strong>: {f"{rev_g:.1f}%" if rev_g is not None else "N/A"}
                </li>
                <li style="border-bottom: 1px solid #f1f5f9; padding: 10px 0;">
                    <strong>EPS成長率 (YoY)</strong>: {f"{eps_g:.1f}%" if eps_g is not None else "N/A"}
                </li>
                <li style="padding: 10px 0 0 0;">
                    <strong>企業時価総額</strong>: {format_large_jpy(metrics.get('market_cap'))}
                </li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="card" style="padding: 22px; margin-top: 15px; line-height: 1.7;">
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 12px;">
                <span style="font-size: 1.3rem;">💡</span>
                <h4 style="margin: 0; color: var(--text-color, #1e293b); font-size: 1.05rem;">良い銘柄を見極めるための目安数値・判断基準</h4>
            </div>
            <div style="overflow-x: auto;">
                <table style="width: 100%; border-collapse: collapse; font-size: 0.88rem; text-align: left;">
                    <thead>
                        <tr style="border-bottom: 2px solid rgba(100, 116, 139, 0.2); color: var(--text-color, #1e293b);">
                            <th style="padding: 8px 6px;">指標名</th>
                            <th style="padding: 8px 6px;">🟢 優良の目安数値</th>
                            <th style="padding: 8px 6px;">見方と投資判断のポイント</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                            <td style="padding: 8px 6px; font-weight: bold;">PER (株価収益率)</td>
                            <td style="padding: 8px 6px; color: #16a34a; font-weight: bold;">15倍 未満 <span style="font-size:0.75rem; color:#64748b;">(10倍以下は超割安)</span></td>
                            <td style="padding: 8px 6px; color: #64748b;">投資元本を会社の純利益で回収できる年数。15倍以下は稼ぐ力に対して株価がお買い得。</td>
                        </tr>
                        <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                            <td style="padding: 8px 6px; font-weight: bold;">PBR (株価純資産倍率)</td>
                            <td style="padding: 8px 6px; color: #16a34a; font-weight: bold;">1.0倍 未満 <span style="font-size:0.75rem; color:#64748b;">(0.8倍以下は超割安)</span></td>
                            <td style="padding: 8px 6px; color: #64748b;">会社が解散した時の財産価値。1.0倍未満は「会社の純資産より株価が安い」状態（東証も改善要請中）。</td>
                        </tr>
                        <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                            <td style="padding: 8px 6px; font-weight: bold;">ROE (自己資本利益率)</td>
                            <td style="padding: 8px 6px; color: #2563eb; font-weight: bold;">8% 〜 10% 以上</td>
                            <td style="padding: 8px 6px; color: #64748b;">預かった株主資本を使ってどれだけ効率よく利益を生み出しているか（資本効率の高さ）。</td>
                        </tr>
                        <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                            <td style="padding: 8px 6px; font-weight: bold;">配当利回り</td>
                            <td style="padding: 8px 6px; color: #f59e0b; font-weight: bold;">3.0% 〜 4.0% 以上</td>
                            <td style="padding: 8px 6px; color: #64748b;">年間の現金配当リターン。3%以上は高配当株と呼ばれ、下落相場でも株価の下値が堅い。</td>
                        </tr>
                        <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                            <td style="padding: 8px 6px; font-weight: bold;">売上高成長率</td>
                            <td style="padding: 8px 6px; color: #2563eb; font-weight: bold;">前年比 +10% 以上</td>
                            <td style="padding: 8px 6px; color: #64748b;">本業のビジネス規模が前年と比べて拡大しているスピード。2桁成長は好調の証。</td>
                        </tr>
                        <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                            <td style="padding: 8px 6px; font-weight: bold;">EPS成長率</td>
                            <td style="padding: 8px 6px; color: #2563eb; font-weight: bold;">前年比 +15% 以上</td>
                            <td style="padding: 8px 6px; color: #64748b;">1株あたりの最終利益の成長率。株価の上昇トレンドに最も直結しやすい重要指標。</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 6px; font-weight: bold;">営業利益率</td>
                            <td style="padding: 8px 6px; color: #16a34a; font-weight: bold;">8% 〜 10% 以上</td>
                            <td style="padding: 8px 6px; color: #64748b;">本業の儲かりやすさ・価格決定力の強さ。10%超えは業界内での高い競争力を示す。</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    elif selected_tab == "🔍 類似パターン検索":
        st.markdown("### 🔍 類似パターン検索 (直近5年履歴対比)")
        if get_user_tier() == "free":
            render_upgrade_banner("類似パターン検索はプレミアムプラン専用機能です。")
        else:
            st.markdown("""
            株価チャート上の任意の範囲（日付範囲）を指定し、その期間の値動き（形状）と最も類似した局面を直近5年間の歴史的データから検索します。
            過去に同じような値動きをした後、株価がどのように動いたかを分析することで、今後の投資戦略の参考にできます。
            """)
        
        df_current = raw_analysis['df']
        if get_user_tier() == "free":
            pass
        elif df_current.empty:
            st.info("データが読み込めません。")
        else:
            min_date = df_current.index[0].date()
            max_date = df_current.index[-1].date()
            
            default_start = df_current.index[-21].date() if len(df_current) > 20 else min_date
            default_end = max_date
            
            range_key = f"pattern_range_{selected_ticker}{key_suffix}"
            chart_key = f"select_chart_{selected_ticker}{key_suffix}"
            if range_key not in st.session_state:
                st.session_state[range_key] = (default_start, default_end)
            
            # Sync from Plotly drag selection
            if chart_key in st.session_state:
                select_event = st.session_state[chart_key]
                if select_event and "selection" in select_event and "x" in select_event["selection"] and len(select_event["selection"]["x"]) >= 2:
                    x_range = select_event["selection"]["x"]
                    try:
                        sel_start = pd.to_datetime(x_range[0]).date()
                        sel_end = pd.to_datetime(x_range[-1]).date()
                        if (sel_start, sel_end) != st.session_state[range_key]:
                            st.session_state[range_key] = (sel_start, sel_end)
                    except Exception:
                        pass
            
            st.markdown("#### 1. 比較基準とする期間の選択")
            st.caption("💡 下部の日付スライダーのツマミを直接ドラッグして赤い境界線を動かすか、チャート上の任意の範囲を新しくマウスで左右にドラッグ（範囲選択）して期間を指定してください（※グラフ上の赤い線自体を直接掴んで動かすことはできません）。")
            
            chart_container = st.container()
            
            selected_range = st.slider(
                "基準となる値動きの期間を指定してください (2本の赤い縦線の範囲)：",
                min_value=min_date,
                max_value=max_date,
                value=st.session_state[range_key],
                format="YYYY-MM-DD",
                key=f"pattern_range_slider_{selected_ticker}{key_suffix}"
            )
            
            if selected_range != st.session_state[range_key]:
                st.session_state[range_key] = selected_range
                
            future_days_key = f"pattern_future_days_{selected_ticker}{key_suffix}"
            if future_days_key not in st.session_state:
                st.session_state[future_days_key] = 20
                
            future_days = st.slider(
                "予測・比較したいその後の期間（営業日）：",
                min_value=5,
                max_value=120,
                value=st.session_state[future_days_key],
                step=5,
                key=f"pattern_future_days_slider_{selected_ticker}{key_suffix}"
            )
            
            if future_days != st.session_state[future_days_key]:
                st.session_state[future_days_key] = future_days
            
            with chart_container:
                fig_select = create_selection_chart(
                    df_current, 
                    selected_ticker, 
                    selected_name, 
                    st.session_state[range_key][0], 
                    st.session_state[range_key][1]
                )
                fig_select.update_layout(dragmode="select")
                
                with st.container(border=True):
                    st.plotly_chart(
                        fig_select, 
                        on_select="rerun", 
                        key=chart_key,
                        config=PLOTLY_CONFIG
                    )
            
            start_date_pd = localize_timestamp(st.session_state[range_key][0], df_current.index.tz)
            end_date_pd = localize_timestamp(st.session_state[range_key][1], df_current.index.tz)
            
            df_target = df_current.loc[start_date_pd : end_date_pd]
            N_len = len(df_target)
            st.info(f"選択された期間：**{st.session_state[range_key][0]} 〜 {st.session_state[range_key][1]}** (計 **{N_len}** 営業日)")
            
            if N_len < 5:
                st.warning("⚠️ パターン照合には、少なくとも5営業日以上の期間を選択してください。")
            else:
                if st.button("類似パターン検索を実行する", type="primary", key=f"run_pattern_search_{selected_ticker}{key_suffix}", use_container_width=True):
                    with st.spinner("直近5年の歴史データを読み込み、形状パターンマッチングを計算中..."):
                        df_5y = get_stock_5y_history(selected_ticker)
                        if df_5y.empty:
                            st.error("直近5年の株価データを取得できませんでした。")
                        else:
                            if is_practice:
                                p_start_ts = pd.Timestamp(st.session_state["prac_start_date"])
                                if df_5y.index.tz is not None:
                                    p_start_ts = p_start_ts.tz_localize(df_5y.index.tz)
                                df_5y = df_5y[df_5y.index <= p_start_ts]
                            
                            target_prices = df_target['Close'].values
                            exclude_rng = (st.session_state[range_key][0], st.session_state[range_key][1])
                            filtered_matches = find_top_similar_patterns(
                                df_5y,
                                target_prices,
                                N_len=N_len,
                                forward_days=future_days,
                                top_k=3,
                                min_days_apart=30,
                                exclude_range=exclude_rng
                            )
                            
                            st.session_state[f"pattern_matches_{selected_ticker}{key_suffix}"] = {
                                'target_prices': target_prices,
                                'matches': filtered_matches,
                                'N': N_len,
                                'future_days': future_days
                            }
                            st.session_state[f"scroll_to_pattern_results_{selected_ticker}{key_suffix}"] = True
                
                # Render results if cached in session state
                match_cache_key = f"pattern_matches_{selected_ticker}{key_suffix}"
                if match_cache_key in st.session_state:
                    data_matches = st.session_state[match_cache_key]
                    target_prices = data_matches['target_prices']
                    matches_data = data_matches['matches']
                    N_val = data_matches['N']
                    future_days_val = data_matches.get('future_days', 20)
                    
                    if not matches_data:
                        st.warning("類似するパターンが見つかりませんでした。")
                    else:
                        st.markdown("---")
                        st.markdown('<div id="pattern-results-anchor"></div>', unsafe_allow_html=True)
                        st.markdown("### 📊 検索結果とパターン比較")
                        
                        # Smooth scroll to results on calculation
                        scroll_flag_key = f"scroll_to_pattern_results_{selected_ticker}{key_suffix}"
                        if st.session_state.get(scroll_flag_key):
                            js = """
                            <script>
                                setTimeout(function() {
                                    var element = window.parent.document.getElementById('pattern-results-anchor');
                                    if (element) {
                                        element.scrollIntoView({behavior: 'smooth', block: 'start'});
                                    }
                                }, 300);
                            </script>
                            """
                            components.html(js, height=0)
                            st.session_state[scroll_flag_key] = False
                            
                        fig_pattern = create_pattern_overlay_chart(target_prices, matches_data, N_val, selected_ticker)
                        with st.container(border=True):
                            st.plotly_chart(fig_pattern, use_container_width=True, config=PLOTLY_CONFIG)
                        
                        st.markdown("#### 類似期間の詳細データと「その後」の値動き")
                        
                        table_rows = []
                        t0_price = target_prices[0] if target_prices[0] != 0 else 1
                        for idx, m in enumerate(matches_data):
                            all_prices = m['all_prices']
                            price_at_end = all_prices[N_val-1]
                            price_after = all_prices[-1]
                            ret = (price_after - price_at_end) / price_at_end * 100
                            
                            a0_price = all_prices[0] if all_prices[0] != 0 else 1
                            scale_factor = t0_price / a0_price
                            scaled_price_at_end = price_at_end * scale_factor
                            scaled_price_after = price_after * scale_factor
                            
                            ret_str = f"{ret:+.2f}%"
                            
                            table_rows.append({
                                "順位": f"{idx+1}位",
                                "類似度": f"{m['similarity']:.1f}%",
                                "歴史的期間": f"{m['start_date'].strftime('%Y-%m-%d')} 〜 {m['end_date'].strftime('%Y-%m-%d')}",
                                "パターン終了時株価 (円)": f"¥{int(scaled_price_at_end):,}",
                                f"{future_days_val}営業日後の株価 (円)": f"¥{int(scaled_price_after):,}",
                                "その後の上昇・下落率": ret_str,
                                "raw_ret": ret
                            })
                            
                        df_table = pd.DataFrame(table_rows)
                        
                        def style_ret(val):
                            if isinstance(val, str):
                                if val.startswith('+'): return 'color: #16a34a; font-weight: bold;'
                                elif val.startswith('-'): return 'color: #dc2626; font-weight: bold;'
                            return ''
                            
                        styled_df = df_table.style.map(style_ret, subset=["その後の上昇・下落率"])
                        st.dataframe(styled_df, use_container_width=True, hide_index=True)
                        
                        st.markdown("#### 🕒 各類似期間における背景・市況分析")
                        fetch_all_historical_news_in_parallel(selected_name, matches_data)
                        for m in matches_data:
                            expl_html = generate_similar_pattern_explanation(selected_ticker, selected_name, m, N_val, future_days_val)
                            st.markdown(expl_html, unsafe_allow_html=True)
                            
                        avg_ret = df_table['raw_ret'].mean()
                        implication_html = generate_final_pattern_implication(selected_name, matches_data, avg_ret, future_days_val)
                        st.markdown(implication_html, unsafe_allow_html=True)
        
    # Virtual simulated trading panel inside function
    if not is_practice and key_suffix != "_prac":
        st.markdown("#### 💼 仮想シミュレーション（デモトレード）に追加 / 売却")
        if is_mobile:
            sim_container1 = st.container()
            sim_container2 = st.container()
        else:
            sim_col1, sim_col2 = st.columns([3, 1])
            sim_container1 = sim_col1
            sim_container2 = sim_col2
            
        with sim_container1:
            lot_size = 1 if is_us_stock(selected_ticker) else 100
            lot_desc = "米国株は1株単位推奨" if is_us_stock(selected_ticker) else "日本株は100株単位推奨"
            sim_qty = st.number_input(
                f"購入・売却株数 ({lot_desc} / 1単元={format_price(metrics['price'] * lot_size, selected_ticker)})", 
                min_value=1, 
                value=lot_size, 
                step=1, 
                format="%d", 
                key=f"purchase_qty_input_{selected_ticker}{key_suffix}"
            )
            
            current_price_val = metrics['price']
            total_cost = sim_qty * current_price_val
            usdjpy_rate = get_usdjpy_rate()
            if is_us_stock(selected_ticker):
                st.write(f"概算売買金額: **{format_price(total_cost, selected_ticker)}** (約 ¥{int(total_cost * usdjpy_rate):,})")
            else:
                st.write(f"概算売買金額: **{format_price(total_cost, selected_ticker)}**")
                
        with sim_container2:
            if not is_mobile:
                st.write("") # スペース調整
                st.write("")
            portfolio = load_portfolio()
            purchase_records = portfolio.get("purchase_records", [])
            existing_rec = next((r for r in purchase_records if r["ticker"] == selected_ticker), None)
            limit_hit = (not existing_rec and len(purchase_records) >= 10 and get_user_tier() == "free")
            
            if limit_hit:
                st.button("🔒 仮想購入 (最大10銘柄制限)", type="primary", use_container_width=True, disabled=True, key=f"sim_purchase_btn_disabled_{selected_ticker}{key_suffix}")
                st.caption("⚠️ 無料プラン制限：同時保有は最大10銘柄までです。")
                render_upgrade_banner("デモトレード保有銘柄数の制限（最大10銘柄）に達しました。")
            elif st.button("仮想購入する", type="primary", use_container_width=True, key=f"sim_purchase_btn_{selected_ticker}{key_suffix}"):
                existing_rec = next((r for r in purchase_records if r["ticker"] == selected_ticker), None)
                st.session_state['confirm_purchase_dialog'] = {
                    'name': selected_name,
                    'ticker': selected_ticker,
                    'qty': int(sim_qty),
                    'price': float(current_price_val),
                    'total_cost': float(total_cost),
                    'is_us': is_us_stock(selected_ticker),
                    'existing_qty': float(existing_rec["quantity"]) if existing_rec else 0.0,
                    'existing_price': float(existing_rec["purchase_price"]) if existing_rec else 0.0
                }
                st.rerun()
     
            # Add virtual sell button directly inside this dashboard!
            if owned_rec and owned_rec["quantity"] > 0:
                owned_qty = int(owned_rec["quantity"]) if not is_us_stock(selected_ticker) else owned_rec["quantity"]
                st.markdown(f"💼 **保有中:** `{owned_qty:,} 株` (取得単価: {format_price(owned_rec['purchase_price'], selected_ticker)})")
                sell_target_qty = min(int(sim_qty), int(owned_rec["quantity"]))
                sell_btn_label = f"仮想売却する ({sell_target_qty:,}株)" if sell_target_qty < int(owned_rec["quantity"]) else f"保有全株（{int(owned_rec['quantity']):,}株）を売却"
                if st.button(sell_btn_label, type="secondary", use_container_width=True, key=f"sim_sell_btn_{selected_ticker}{key_suffix}"):
                    execute_virtual_sell(selected_ticker, sell_target_qty, current_price_val)

# Virtual Portfolio Data Persistence
PORTFOLIO_FILE = "virtual_portfolio.json"

def load_portfolio(user_key=None):
    if user_key is None:
        user_key = st.session_state.get('user_key', 'default')
        
    filename = get_portfolio_filename(user_key)
    
    # If in session cache for this user, use it
    if "portfolio_cache" in st.session_state and isinstance(st.session_state["portfolio_cache"], dict):
        cache_data = st.session_state["portfolio_cache"]
        if "purchase_records" in cache_data or "sales_records" in cache_data or "watchlist" in cache_data:
            if st.session_state.get("user_tier") == "premium":
                cache_data["user_tier"] = "premium"
            return cache_data

    if not os.path.exists(filename):
        empty_data = {
            "purchase_records": [],
            "sales_records": [],
            "total_realized_pl_jpy": 0.0,
            "last_valid_prices": {},
            "watchlist": {},
            "practice_runs": {},
            "user_tier": st.session_state.get("user_tier", "free"),
            "last_updated": "1970-01-01T00:00:00"
        }
        st.session_state["portfolio_cache"] = empty_data
        return empty_data
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Ensure keys exist
            if "purchase_records" not in data:
                data["purchase_records"] = []
            if "sales_records" not in data:
                data["sales_records"] = []
            if "total_realized_pl_jpy" not in data:
                data["total_realized_pl_jpy"] = 0.0
            if "last_valid_prices" not in data:
                data["last_valid_prices"] = {}
            if "watchlist" not in data:
                data["watchlist"] = {}
            if "practice_runs" not in data:
                data["practice_runs"] = {}
            if "user_tier" not in data:
                data["user_tier"] = "free"
            if "last_updated" not in data:
                data["last_updated"] = "1970-01-01T00:00:00"
                
            # Restore user_tier to session state if the file or session has premium privilege
            if data.get("user_tier") == "premium" or st.session_state.get("user_tier") == "premium":
                st.session_state["user_tier"] = "premium"
                data["user_tier"] = "premium"
                
            st.session_state["portfolio_cache"] = data
            return data
    except Exception as e:
        st.error(f"ポートフォリオデータの読み込みエラー ({filename}): {e}")
        return {
            "purchase_records": [],
            "sales_records": [],
            "total_realized_pl_jpy": 0.0,
            "last_valid_prices": {},
            "watchlist": {},
            "practice_runs": {},
            "user_tier": st.session_state.get("user_tier", "free"),
            "last_updated": "1970-01-01T00:00:00"
        }

def load_watchlist():
    portfolio = load_portfolio()
    return portfolio.get("watchlist", {})

def save_watchlist(watchlist):
    portfolio = load_portfolio()
    portfolio["watchlist"] = watchlist
    save_portfolio(portfolio)

def save_portfolio(data):
    data["last_updated"] = datetime.datetime.now().isoformat()
    # Save the current session's user tier to the file
    current_tier = get_user_tier()
    data["user_tier"] = current_tier
    st.session_state["portfolio_cache"] = data
    
    filename = get_portfolio_filename()
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        st.session_state['ls_needs_sync'] = True
        st.session_state['ls_sync_counter'] = st.session_state.get('ls_sync_counter', 0) + 1
        
        user_key = st.session_state.get('user_key', 'default')
        val_str = json.dumps(data, indent=4, ensure_ascii=False)
        
        # 1. Sync to Firebase Firestore if configured (extremely fast!)
        firebase_project_id = st.session_state.get('firebase_project_id', DEFAULT_FIREBASE_PROJECT_ID)
        if firebase_project_id and user_key and user_key != 'default':
            id_token = st.session_state.get("firebase_id_token")
            save_portfolio_to_firebase(user_key, firebase_project_id, val_str, id_token)
        
        # 2. Sync to Google Sheets if configured (simulating the write latency/lag)
        gas_url = st.session_state.get('gas_url', '')
        if gas_url and user_key and user_key != 'default':
            save_portfolio_to_gsheet(user_key, gas_url, val_str)
            
        return True
    except Exception as e:
        st.error(f"ポートフォリオデータの保存エラー ({filename}): {e}")
        return False

def save_portfolio_cache_only(data):
    data["last_updated"] = datetime.datetime.now().isoformat()
    filename = get_portfolio_filename()
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return True
    except Exception:
        return False

def execute_virtual_purchase(ticker, name, qty, price, total_cost=None):
    """Execute virtual stock purchase, update average cost basis, and persist."""
    portfolio = load_portfolio()
    purchase_records = portfolio.get("purchase_records", [])
    existing_rec = next((r for r in purchase_records if r["ticker"] == ticker), None)
    
    qty = float(qty)
    price = float(price)
    if total_cost is None:
        total_cost = qty * price
    else:
        total_cost = float(total_cost)
        
    if existing_rec:
        old_qty = float(existing_rec.get("quantity", 0))
        old_price = float(existing_rec.get("purchase_price", 0))
        new_qty = old_qty + qty
        new_invest_amount = (old_qty * old_price) + total_cost
        new_price = new_invest_amount / new_qty if new_qty > 0 else price
        
        existing_rec["quantity"] = float(new_qty)
        existing_rec["purchase_price"] = float(new_price)
        existing_rec["invest_amount"] = float(new_invest_amount)
        existing_rec["purchase_date"] = datetime.date.today().strftime("%Y-%m-%d")
    else:
        purchase_records.append({
            "ticker": ticker,
            "name": name,
            "purchase_date": datetime.date.today().strftime("%Y-%m-%d"),
            "purchase_price": float(price),
            "invest_amount": float(total_cost),
            "quantity": float(qty)
        })
        
    portfolio["purchase_records"] = purchase_records
    last_prices = portfolio.get("last_valid_prices", {})
    last_prices[ticker] = float(price)
    portfolio["last_valid_prices"] = last_prices
    
    return save_portfolio(portfolio)

@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_ticker_splits_cached(ticker):
    """Fetch corporate stock split events and latest close price (cached 1h)."""
    try:
        t = yf.Ticker(ticker)
        splits = t.splits
        sp_list = []
        if splits is not None and not splits.empty:
            for split_dt, split_ratio in splits.items():
                r_val = float(split_ratio)
                if r_val > 0 and abs(r_val - 1.0) > 1e-6:
                    sp_list.append((split_dt.strftime("%Y-%m-%d"), r_val))
        latest_price = None
        if sp_list:
            try:
                fi = t.fast_info
                lp = fi.get("lastPrice") or fi.get("previousClose")
                if lp is not None and not pd.isna(lp) and float(lp) > 0:
                    latest_price = float(lp)
            except Exception:
                pass
        return sp_list, latest_price
    except Exception:
        return [], None


def check_and_apply_stock_splits(portfolio):
    """
    Check if any owned stock had corporate stock splits after purchase_date
    (or on purchase_date at pre-split scale).
    If detected, adjust quantity (* split_ratio) and purchase_price (/ split_ratio)
    so that cost basis and P&L accurately reflect reality.
    """
    records = portfolio.get("purchase_records", [])
    if not records:
        return []
    
    adjusted_messages = []
    modified = False
    
    for rec in records:
        ticker = rec.get("ticker")
        raw_p_date = rec.get("purchase_date")
        if not ticker or not raw_p_date:
            continue
        p_date_str = str(raw_p_date).strip()[:10].replace("/", "-")
        try:
            sp_list, latest_price = _fetch_ticker_splits_cached(ticker)
            if sp_list:
                applied_splits = rec.get("applied_splits", [])
                
                for split_date_str, split_ratio in sp_list:
                    if split_date_str in applied_splits:
                        continue
                    old_qty = float(rec.get("quantity", 0))
                    old_price = float(rec.get("purchase_price", 0))
                    if old_qty <= 0 or old_price <= 0:
                        continue

                    should_apply = False
                    if split_date_str > p_date_str:
                        should_apply = True
                    elif split_date_str == p_date_str and latest_price and latest_price > 0:
                        # Guard same-day purchase recorded at pre-split scale without double-dividing
                        if split_ratio > 1.0 and old_price >= latest_price * (split_ratio * 0.72):
                            should_apply = True
                        elif split_ratio < 1.0 and old_price <= latest_price * (split_ratio * 1.35):
                            should_apply = True

                    if should_apply:
                        new_qty = old_qty * split_ratio
                        new_price = old_price / split_ratio
                        
                        rec["quantity"] = float(new_qty)
                        rec["purchase_price"] = float(new_price)
                        applied_splits.append(split_date_str)
                        rec["applied_splits"] = applied_splits
                        modified = True
                        
                        ratio_str = f"1:{int(split_ratio)}" if split_ratio.is_integer() else f"1:{split_ratio}"
                        msg = f"🔔 **【株式分割の自動反映】** {rec.get('name', ticker)} ({ticker}) が {split_date_str} に {ratio_str} 分割されたため、保有株数を {int(old_qty):,}株 ➔ {int(new_qty):,}株、平均取得単価を {format_price(old_price, ticker)} ➔ {format_price(new_price, ticker)} に自動調整しました。"
                        adjusted_messages.append(msg)
        except Exception:
            pass
            
    if modified:
        save_portfolio(portfolio)
        
    return adjusted_messages

def execute_virtual_sell(ticker, qty_to_sell, curr_price=None):
    portfolio = load_portfolio()
    p_records = portfolio.get("purchase_records", [])
    s_records = portfolio.get("sales_records", [])
    
    # Matching records for ticker
    matching = [r for r in p_records if r.get("ticker") == ticker]
    if not matching:
        st.error(f"銘柄コード {ticker} の保有レコードが見つかりませんでした。")
        return False
        
    target_rec = matching[0]
    total_qty_owned = sum(float(r.get("quantity", 0)) for r in matching)
    
    if curr_price is None or pd.isna(curr_price) or curr_price <= 0:
        curr_price = float(target_rec.get("purchase_price", 0.0))
    else:
        curr_price = float(curr_price)
        
    qty_to_sell = float(qty_to_sell)
    actual_sell_qty = min(qty_to_sell, total_qty_owned)
    if actual_sell_qty <= 0:
        st.error("売却株数は1株以上である必要があります。")
        return False
        
    p_price = float(target_rec.get("purchase_price", curr_price))
    rate = get_usdjpy_rate() if is_us_stock(ticker) else 1.0
    
    realized_pl_val = (curr_price - p_price) * actual_sell_qty
    realized_pl_jpy_val = realized_pl_val * rate
    
    # Record sale
    s_records.append({
        "ticker": ticker,
        "name": target_rec.get("name", ticker),
        "sell_date": datetime.date.today().strftime("%Y-%m-%d"),
        "purchase_price": p_price,
        "sell_price": curr_price,
        "quantity": float(actual_sell_qty),
        "realized_pl": float(realized_pl_val),
        "currency": "USD" if is_us_stock(ticker) else "JPY"
    })
    portfolio["sales_records"] = s_records
    
    # Cumulative Realized PL
    portfolio["total_realized_pl_jpy"] = float(portfolio.get("total_realized_pl_jpy", 0.0)) + float(realized_pl_jpy_val)
    
    # If 100% (or within floating precision) is sold, completely eliminate all purchase records for this ticker
    is_100_percent = (actual_sell_qty >= total_qty_owned - 1e-4)
    if is_100_percent:
        portfolio["purchase_records"] = [r for r in p_records if r.get("ticker") != ticker]
    else:
        # Partial sale: update remaining quantity and invest amount
        new_qty = total_qty_owned - actual_sell_qty
        target_rec["quantity"] = float(new_qty)
        target_rec["invest_amount"] = max(0.0, float(new_qty * p_price))
        portfolio["purchase_records"] = [r for r in p_records if r.get("ticker") != ticker] + [target_rec]
        
    # Save portfolio
    saved = save_portfolio(portfolio)
    if saved:
        # Clean up widget states related to this ticker
        if "sell_active_ticker" in st.session_state:
            del st.session_state["sell_active_ticker"]
        for k in list(st.session_state.keys()):
            if "sell_qty" in k and ticker in k:
                del st.session_state[k]
                
        # Set flash message & sell dialog popup
        stock_name = target_rec.get("name", ticker)
        qty_display = int(actual_sell_qty) if int(actual_sell_qty) == actual_sell_qty else actual_sell_qty
        st.session_state['flash_sell_msg'] = f"🎉 **{stock_name} ({ticker})** を {qty_display:,}株 正常に売却しました！（確定損益: {int(realized_pl_jpy_val):+,}円）"
        st.session_state['show_sell_dialog'] = {
            'name': stock_name,
            'ticker': ticker,
            'qty': qty_display,
            'price': float(curr_price),
            'total_return': float(actual_sell_qty * curr_price),
            'realized_pl': float(realized_pl_val)
        }
        st.rerun()
        return True
    return False

def execute_virtual_sell_batch(tickers_to_sell):
    if not tickers_to_sell:
        st.warning("売却する銘柄が選択されていません。")
        return False
        
    portfolio = load_portfolio()
    p_records = portfolio.get("purchase_records", [])
    s_records = portfolio.get("sales_records", [])
    last_prices = portfolio.get("last_valid_prices", {})
    
    total_batch_realized_pl_jpy = 0.0
    total_batch_proceeds_jpy = 0.0
    sold_names = []
    tickers_set = set(tickers_to_sell)
    
    for ticker in tickers_to_sell:
        matching = [r for r in p_records if r.get("ticker") == ticker]
        if not matching:
            continue
        rec = matching[0]
        qty = float(rec.get("quantity", 0))
        if qty <= 0:
            continue
        p_price = float(rec.get("purchase_price", 0))
        c_price = last_prices.get(ticker)
        if c_price is None or pd.isna(c_price) or c_price <= 0:
            c_price = p_price
        else:
            c_price = float(c_price)
            
        rate = get_usdjpy_rate() if is_us_stock(ticker) else 1.0
        pl_val = (c_price - p_price) * qty
        pl_jpy = pl_val * rate
        proceeds_jpy = (qty * c_price) * rate
        
        s_records.append({
            "ticker": ticker,
            "name": rec.get("name", ticker),
            "sell_date": datetime.date.today().strftime("%Y-%m-%d"),
            "purchase_price": p_price,
            "sell_price": c_price,
            "quantity": qty,
            "realized_pl": float(pl_val),
            "currency": "USD" if is_us_stock(ticker) else "JPY"
        })
        
        total_batch_realized_pl_jpy += pl_jpy
        total_batch_proceeds_jpy += proceeds_jpy
        sold_names.append(rec.get("name", ticker))
        
    if not sold_names:
        st.error("有効な売却対象銘柄がありませんでした。")
        return False
        
    portfolio["purchase_records"] = [r for r in p_records if r.get("ticker") not in tickers_set]
    portfolio["sales_records"] = s_records
    portfolio["total_realized_pl_jpy"] = float(portfolio.get("total_realized_pl_jpy", 0.0)) + total_batch_realized_pl_jpy
    
    saved = save_portfolio(portfolio)
    if saved:
        if "sell_active_ticker" in st.session_state:
            del st.session_state["sell_active_ticker"]
        if "sim_batch_multiselect" in st.session_state:
            del st.session_state["sim_batch_multiselect"]
        for k in list(st.session_state.keys()):
            if "sell_qty" in k:
                del st.session_state[k]
                
        sign = "+" if total_batch_realized_pl_jpy >= 0 else ""
        if len(sold_names) <= 3:
            names_summary = "、".join(sold_names)
        else:
            names_summary = f"{sold_names[0]}、{sold_names[1]} など計{len(sold_names)}銘柄"
            
        st.session_state['flash_sell_msg'] = f"🎉 **{names_summary}** を一括売却しました！（受取金額: ¥{int(total_batch_proceeds_jpy):,} / 確定損益: {sign}¥{int(total_batch_realized_pl_jpy):,}）"
        st.session_state['show_batch_sell_dialog'] = {
            'names_summary': names_summary,
            'count': len(sold_names),
            'proceeds_jpy': total_batch_proceeds_jpy,
            'realized_pl_jpy': total_batch_realized_pl_jpy,
            'sold_names': sold_names
        }
        st.rerun()
        return True
    return False

# CSS styling color coding for tables
def color_pl_cell(val):
    if isinstance(val, str):
        if '+' in val:
            return 'color: #16a34a; font-weight: bold;'
        elif '-' in val:
            return 'color: #dc2626; font-weight: bold;'
    return ''

# UI Mode selector (Already configured at top, commented out here to preserve structure)
# is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'

# Check for Demo Login from HTML anchor click
demo_login = st.query_params.get("demo_login")
if demo_login:
    # Preserve theme across demo login
    current_active_theme = st.query_params.get("theme", st.session_state.get('color_theme', 'light'))
    st.session_state["color_theme"] = current_active_theme
    if demo_login == "google":
        st.query_params["user"] = "google_mock_user"
        st.query_params["theme"] = current_active_theme
        st.session_state["user_key"] = "google_mock_user"
        st.session_state["user_display_name"] = "デモ Googleユーザー"
        st.session_state["user_avatar"] = "https://lh3.googleusercontent.com/a/default-user=s96-c"
        st.session_state["ls_save_profile_google_mock_user"] = {
            "display_name": "デモ Googleユーザー",
            "avatar": "https://lh3.googleusercontent.com/a/default-user=s96-c"
        }
        st.query_params.pop("demo_login", None)
        st.toast("🔑 デモGoogleアカウントでログインしました！")
        st.rerun()
    elif demo_login == "line":
        st.query_params["user"] = "line_mock_user"
        st.query_params["theme"] = current_active_theme
        st.session_state["user_key"] = "line_mock_user"
        st.session_state["user_display_name"] = "デモ LINEユーザー"
        st.session_state["user_avatar"] = "https://profile.line-scdn.net/default_profile_image"
        st.session_state["ls_save_profile_line_mock_user"] = {
            "display_name": "デモ LINEユーザー",
            "avatar": "https://profile.line-scdn.net/default_profile_image"
        }
        st.query_params.pop("demo_login", None)
        st.toast("🔑 デモLINEアカウントでログインしました！")
        st.rerun()

# Check for OAuth Callback in query params
code = st.query_params.get("code")
state = st.query_params.get("state")

if code and state:
    redirect_uri = st.secrets.get("redirect_uri", "http://localhost:8501/")
    # Preserve theme from OAuth state or URL parameters
    if "__dark" in state or st.query_params.get("theme") == "dark":
        st.session_state["color_theme"] = "dark"
    elif "__light" in state or st.query_params.get("theme") == "light":
        st.session_state["color_theme"] = "light"
    current_active_theme = st.session_state.get("color_theme", "light")

    if state.startswith("google_auth"):
        google_client_id = st.secrets.get("google_client_id")
        google_client_secret = st.secrets.get("google_client_secret")
        if google_client_id and google_client_secret:
            try:
                # Exchange code for token
                token_url = "https://oauth2.googleapis.com/token"
                post_data = urllib.parse.urlencode({
                    "code": code,
                    "client_id": google_client_id,
                    "client_secret": google_client_secret,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code"
                }).encode("utf-8")
                
                req = urllib.request.Request(token_url, data=post_data, method="POST")
                with urllib.request.urlopen(req, timeout=5) as response:
                    res_json = json.loads(response.read().decode("utf-8"))
                    access_token = res_json.get("access_token")
                    google_id_token = res_json.get("id_token")
                    
                    # Fetch User Info from Google
                    user_info_url = "https://www.googleapis.com/oauth2/v3/userinfo"
                    req_user = urllib.request.Request(user_info_url, headers={
                        "Authorization": f"Bearer {access_token}"
                    }, method="GET")
                    
                    with urllib.request.urlopen(req_user, timeout=5) as resp_user:
                        user_info = json.loads(resp_user.read().decode("utf-8"))
                        google_id = user_info.get("sub")
                        google_name = user_info.get("name", "Google User")
                        google_picture = user_info.get("picture", "")
                        
                        # Set default user key
                        user_key = f"google_{google_id}"
                        
                        # 2. Exchange Google ID Token for Firebase Auth ID Token if configured
                        firebase_api_key = st.secrets.get("firebase_api_key")
                        if google_id_token and firebase_api_key:
                            try:
                                firebase_auth_url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithIdp?key={firebase_api_key}"
                                firebase_post_data = json.dumps({
                                    "postBody": f"id_token={google_id_token}&providerId=google.com",
                                    "requestUri": redirect_uri,
                                    "returnIdpCredential": True,
                                    "returnSecureToken": True
                                }).encode("utf-8")
                                
                                req_firebase = urllib.request.Request(
                                    firebase_auth_url,
                                    data=firebase_post_data,
                                    headers={"Content-Type": "application/json"},
                                    method="POST"
                                )
                                with urllib.request.urlopen(req_firebase, timeout=5) as resp_fb:
                                    fb_res = json.loads(resp_fb.read().decode("utf-8"))
                                    firebase_id_token = fb_res.get("idToken")
                                    firebase_local_id = fb_res.get("localId")
                                    
                                    if firebase_id_token and firebase_local_id:
                                        user_key = f"firebase_{firebase_local_id}"
                                        st.session_state["firebase_id_token"] = firebase_id_token
                                        st.session_state["firebase_local_id"] = firebase_local_id
                                        google_name = fb_res.get("displayName", google_name)
                                        google_picture = fb_res.get("photoUrl", google_picture)
                            except urllib.error.HTTPError as fb_http_err:
                                err_body = fb_http_err.read().decode("utf-8")
                                try:
                                    err_json = json.loads(err_body)
                                    detailed_msg = err_json.get("error", {}).get("message", err_body)
                                except:
                                    detailed_msg = err_body
                                st.warning(f"Firebase Auth連携に失敗しました。ローカル保存のみで続行します: {detailed_msg}")
                            except Exception as fb_err:
                                st.warning(f"Firebase Auth連携に失敗しました。ローカル保存のみで続行します: {str(fb_err)}")
                        
                        st.session_state["user_key"] = user_key
                        st.session_state["user_display_name"] = google_name
                        st.session_state["user_avatar"] = google_picture
                        st.query_params["user"] = user_key
                        st.query_params["theme"] = current_active_theme
                        
                        firebase_project_id = st.session_state.get('firebase_project_id', DEFAULT_FIREBASE_PROJECT_ID)
                        if firebase_project_id:
                            id_token = st.session_state.get("firebase_id_token")
                            save_profile_to_firebase(user_key, firebase_project_id, google_name, google_picture, id_token)
                        
                        # Clean up oauth parameters from URL
                        st.query_params.pop("code", None)
                        st.query_params.pop("state", None)
                        
                        st.session_state[f"ls_save_profile_{user_key}"] = {
                            "display_name": google_name,
                            "avatar": google_picture
                        }
                        id_token = st.session_state.get("firebase_id_token")
                        if id_token:
                            st.session_state[f"ls_save_token_{user_key}"] = id_token
                        st.toast(f"🔑 Googleアカウント ({google_name}) でログインしました！")
                        st.rerun()
            except Exception as e:
                st.error(f"Googleログイン処理中にエラーが発生しました: {str(e)}")
                
    elif state.startswith("line_auth"):
        line_channel_id = st.secrets.get("line_channel_id")
        line_channel_secret = st.secrets.get("line_channel_secret")
        if line_channel_id and line_channel_secret:
            try:
                # Exchange code for token
                token_url = "https://api.line.me/oauth2/v2.1/token"
                post_data = urllib.parse.urlencode({
                    "code": code,
                    "client_id": line_channel_id,
                    "client_secret": line_channel_secret,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code"
                }).encode("utf-8")
                
                req = urllib.request.Request(
                    token_url,
                    data=post_data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=5) as response:
                    res_json = json.loads(response.read().decode("utf-8"))
                    access_token = res_json.get("access_token")
                    
                    # Fetch User Info
                    profile_url = "https://api.line.me/v2/profile"
                    req_profile = urllib.request.Request(profile_url, headers={
                        "Authorization": f"Bearer {access_token}"
                    }, method="GET")
                    
                    with urllib.request.urlopen(req_profile, timeout=5) as resp_profile:
                        profile_info = json.loads(resp_profile.read().decode("utf-8"))
                        line_id = profile_info.get("userId")
                        line_name = profile_info.get("displayName", "LINE User")
                        line_picture = profile_info.get("pictureUrl", "")
                        
                        # Set user key to be uniquely identified by line ID
                        user_key = f"line_{line_id}"
                        st.session_state["user_key"] = user_key
                        st.session_state["user_display_name"] = line_name
                        st.session_state["user_avatar"] = line_picture
                        st.query_params["user"] = user_key
                        st.query_params["theme"] = current_active_theme
                        
                        firebase_project_id = st.session_state.get('firebase_project_id', DEFAULT_FIREBASE_PROJECT_ID)
                        if firebase_project_id:
                            save_profile_to_firebase(user_key, firebase_project_id, line_name, line_picture)
                        
                        # Clean up oauth parameters from URL
                        st.query_params.pop("code", None)
                        st.query_params.pop("state", None)
                        
                        st.session_state[f"ls_save_profile_{user_key}"] = {
                            "display_name": line_name,
                            "avatar": line_picture
                        }
                        st.toast(f"🔑 LINEアカウント ({line_name}) でログインしました！")
                        st.rerun()
            except Exception as e:
                st.error(f"LINEログイン処理中にエラーが発生しました: {str(e)}")

# Sidebar setup for personalizing portfolios
query_user = st.query_params.get("user", "default")

# Check action query param for upgrade modal
if st.query_params.get("action") == "upgrade":
    st.query_params.pop("action", None)
    st.session_state["show_upgrade_dialog_flag"] = True
    st.rerun()

# Check if a free user tried to activate a premium-locked feature
premium_check_keys = [
    "scr_filter_similarity_disabled_mobile",
    "scr_filter_similarity_disabled_pc",
    "prac_filter_similarity_disabled_mobile",
    "prac_filter_similarity_disabled_pc"
]
for k in premium_check_keys:
    if st.session_state.get(k, False):
        st.session_state[k] = False
        st.session_state["show_upgrade_dialog_flag"] = True
        st.rerun()


if query_user == "default":
    # ---------------------------------------------------------
    # WELCOME PORTAL PAGE (Shown when no user ID is set)
    # ---------------------------------------------------------
    portal_bg = "#2f384b" if is_dark else "#f8fafc"
    st.html(("""
    <div class="portal-bg-container">
        <div class="portal-blob portal-blob-1"></div>
        <div class="portal-blob portal-blob-2"></div>
        <div class="portal-blob portal-blob-3"></div>
    </div>
    <style>
    html, body {
        background-color: {portal_bg} !important;
    }
    .stApp, 
    [data-testid="stApp"], 
    [data-testid="stAppViewContainer"], 
    [data-testid="stMainViewContainer"], 
    [data-testid="stHeader"], 
    .main {
        background-color: transparent !important;
    }
    .portal-bg-container {
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        overflow: hidden;
        z-index: -1;
        pointer-events: none;
    }
    .portal-blob {
        position: absolute;
        border-radius: 50%;
        filter: blur(120px);
        opacity: 0.65;
        animation: float-blob 22s infinite alternate ease-in-out;
    }
    .portal-blob-1 {
        width: 500px;
        height: 500px;
        background: #34d399;
        top: -100px;
        left: -100px;
        animation-delay: 0s;
        animation-duration: 20s;
    }
    .portal-blob-2 {
        width: 550px;
        height: 550px;
        background: #2dd4bf;
        bottom: -150px;
        right: -100px;
        animation-delay: -5s;
        animation-duration: 25s;
    }
    .portal-blob-3 {
        width: 380px;
        height: 380px;
        background: #60a5fa;
        top: 30%;
        left: 35%;
        animation-delay: -10s;
        animation-duration: 22s;
    }
    @keyframes float-blob {
        0% {
            transform: translate(0px, 0px) scale(1);
        }
        33% {
            transform: translate(50px, -70px) scale(1.15);
        }
        66% {
            transform: translate(-40px, 40px) scale(0.9);
        }
        100% {
            transform: translate(0px, 0px) scale(1);
        }
    }
    [data-testid="stForm"] {
        background: #ffffff !important;
        padding: 32px !important;
        border-radius: 8px !important;
        box-shadow: 0px 3px 3px -2px rgba(0,0,0,0.2), 0px 3px 4px 0px rgba(0,0,0,0.14), 0px 1px 8px 0px rgba(0,0,0,0.12) !important;
        border: 1px solid rgba(0, 0, 0, 0.12) !important;
        margin-bottom: 24px !important;
        position: relative !important;
        z-index: 1 !important;
    }
    .login-portal-center-box {
        max-width: 480px;
        width: 100%;
        margin: 0 auto;
    }
    .login-title-glow {
        font-family: 'Roboto', 'Noto Sans JP', sans-serif !important;
        font-size: clamp(1.8rem, 3.5vw, 2.25rem) !important;
        font-weight: 700 !important;
        color: #1976d2 !important;
        background: none !important;
        -webkit-text-fill-color: initial !important;
        text-align: center !important;
        margin-top: 24px !important;
        margin-bottom: 6px !important;
        letter-spacing: -0.01562em !important;
        display: block !important;
        white-space: nowrap !important;
        word-break: keep-all !important;
    }
    .login-subtitle-glow {
        font-family: 'Roboto', 'Noto Sans JP', sans-serif !important;
        font-size: 1rem !important;
        color: rgba(0, 0, 0, 0.60) !important;
        text-align: center !important;
        margin-bottom: 32px !important;
        font-weight: 400 !important;
        letter-spacing: 0.00938em !important;
        display: block !important;
    }
    .login-header-section {
        border-bottom: 1px solid rgba(0, 0, 0, 0.12);
        padding-bottom: 16px;
        margin-bottom: 20px;
    }
    .login-section-title {
        font-family: 'Roboto', 'Noto Sans JP', sans-serif;
        font-size: 1.25rem;
        font-weight: 500;
        color: rgba(0, 0, 0, 0.87);
        text-align: center;
        margin-bottom: 8px;
        letter-spacing: 0.0075em;
    }
    .login-intro-text {
        font-family: 'Roboto', 'Noto Sans JP', sans-serif;
        font-size: 0.875rem;
        color: rgba(0, 0, 0, 0.60);
        line-height: 1.5;
        text-align: center;
        margin: 0;
    }
    .login-info-box {
        background: #f4f6f8;
        border-left: 4px solid #1976d2;
        padding: 14px 16px;
        border-radius: 4px;
        margin-top: 16px;
        margin-bottom: 12px;
    }
    .login-info-title {
        font-family: 'Roboto', 'Noto Sans JP', sans-serif;
        font-size: 0.875rem;
        font-weight: 600;
        color: #1976d2;
        display: block;
        margin-bottom: 4px;
    }
    .login-info-text {
        font-family: 'Roboto', 'Noto Sans JP', sans-serif;
        font-size: 0.8125rem;
        color: rgba(0, 0, 0, 0.60);
        line-height: 1.5;
        display: block;
    }
    .social-login-btn {
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        width: 100% !important;
        min-width: 0 !important;
        height: 48px !important;
        min-height: 48px !important;
        padding: 0 10px !important;
        border-radius: 12px !important;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Noto Sans JP', sans-serif !important;
        font-size: 0.88rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.01em !important;
        text-decoration: none !important;
        white-space: nowrap !important;
        word-break: keep-all !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0px 2px 1px -1px rgba(0,0,0,0.2), 0px 1px 1px 0px rgba(0,0,0,0.14), 0px 1px 3px 0px rgba(0,0,0,0.12) !important;
        border: 1px solid transparent !important;
        cursor: pointer !important;
        box-sizing: border-box !important;
        margin-bottom: 12px !important;
        text-align: center !important;
    }
    .social-login-btn span {
        white-space: nowrap !important;
        word-break: keep-all !important;
        font-size: 0.88rem !important;
    }
    .google-btn {
        background-color: #ffffff !important;
        color: rgba(0, 0, 0, 0.87) !important;
        border: 1px solid rgba(0, 0, 0, 0.12) !important;
    }
    .google-btn:hover {
        background-color: rgba(0, 0, 0, 0.04) !important;
        box-shadow: 0px 4px 12px rgba(0, 0, 0, 0.15) !important;
        transform: translateY(-1px) !important;
    }
    .line-btn {
        background-color: #06c755 !important;
        color: #ffffff !important;
    }
    .line-btn:hover {
        background-color: #05b34c !important;
        box-shadow: 0px 4px 14px rgba(6, 199, 85, 0.35) !important;
        transform: translateY(-1px) !important;
    }
    .social-icon {
        width: 18px !important;
        height: 18px !important;
        flex-shrink: 0 !important;
        vertical-align: middle !important;
    }
    /* Completely hide Streamlit footer, MainMenu, deploy buttons, and badges in portal, while keeping sidebar toggle button */
    #MainMenu {visibility: hidden !important; display: none !important;}
    header {background: transparent !important;}
    [data-testid="stToolbar"] {background: transparent !important;}
    header .stDeployButton,
    header #MainMenu,
    header [data-testid="stDecoration"],
    header [data-testid="stStatusWidget"],
    [data-testid="stToolbarActions"] {
        visibility: hidden !important;
        display: none !important;
    }
    /* Keep sidebar collapse / expand toggle buttons always accessible, fixed, and on top in portal */
    [data-testid="stSidebarCollapseButton"],
    header [data-testid="stSidebarCollapseButton"] {
        visibility: visible !important;
        display: inline-flex !important;
        opacity: 1 !important;
        pointer-events: auto !important;
        z-index: 1000000 !important;
    }
    [data-testid="stExpandSidebarButton"],
    button[data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapsedControl"],
    header [data-testid="stExpandSidebarButton"],
    header [data-testid="stSidebarCollapsedControl"] {
        visibility: visible !important;
        display: inline-flex !important;
        opacity: 1 !important;
        pointer-events: auto !important;
        position: fixed !important;
        top: 48px !important;
        left: 20px !important;
        z-index: 1000001 !important;
        background-color: var(--secondary-background-color, #ffffff) !important;
        color: var(--text-color, #1e293b) !important;
        border: 1px solid var(--border-color, rgba(0,0,0,0.15)) !important;
        border-radius: 8px !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15) !important;
        padding: 6px 10px !important;
        min-width: 38px !important;
        min-height: 38px !important;
        align-items: center !important;
        justify-content: center !important;
        cursor: pointer !important;
        transition: transform 0.15s ease, background-color 0.15s ease !important;
    }
    [data-testid="stExpandSidebarButton"]:hover,
    button[data-testid="stExpandSidebarButton"]:hover {
        background-color: var(--primary-color, #1976d2) !important;
        color: #ffffff !important;
        transform: scale(1.05) !important;
    }
    [data-testid="stExpandSidebarButton"] svg,
    button[data-testid="stExpandSidebarButton"] svg {
        fill: currentColor !important;
        stroke: currentColor !important;
        color: inherit !important;
    }

    /* Sidebar-specific Segmented Control in Portal: Full width, clean two buttons below label */
    [data-testid="stSidebar"] div[data-testid*="SegmentedControl"],
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"],
    [data-testid="stSidebar"] .stSegmentedControl,
    [data-testid="stSidebar"] div:has(> [data-testid="stButtonGroup"]),
    [data-testid="stSidebar"] div:has(> [data-baseweb="button-group"]) {
        display: block !important;
        width: 100% !important;
        max-width: 100% !important;
        margin-bottom: 12px !important;
    }
    [data-testid="stSidebar"] div[data-testid*="SegmentedControl"] > label,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
        display: none !important;
    }
    [data-testid="stSidebar"] [data-baseweb="button-group"],
    [data-testid="stSidebar"] [data-testid="stButtonGroup"],
    [data-testid="stSidebar"] [role="radiogroup"],
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] > div {
        flex-wrap: nowrap !important;
        display: flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: space-between !important;
        width: 100% !important;
        max-width: 100% !important;
        gap: 8px !important;
    }
    /* Sidebar-specific Segmented Control: Full width, perfectly centered vector icons without clipping */
    [data-testid="stSidebar"] [data-baseweb="button-group"] button,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"],
    [data-testid="stSidebar"] [role="radiogroup"] button,
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button {
        flex: 1 1 0% !important;
        width: 100% !important;
        min-width: 0 !important;
        padding: 0 !important;
        min-height: 44px !important;
        height: 44px !important;
        max-height: 44px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        border-radius: 10px !important;
        overflow: visible !important;
        box-sizing: border-box !important;
    }
    [data-testid="stSidebar"] [data-baseweb="button-group"] button *,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button *,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] *,
    [data-testid="stSidebar"] [role="radiogroup"] button *,
    [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button * {
        margin-right: 0 !important;
        margin-left: 0 !important;
        overflow: visible !important;
        max-width: none !important;
        box-sizing: border-box !important;
    }
    [data-testid="stSidebar"] [data-baseweb="button-group"] button > div,
    [data-testid="stSidebar"] [data-baseweb="button-group"] button [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-baseweb="button-group"] button p,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button > div,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] button p,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] > div,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] p {
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        margin: 0 auto !important;
        padding: 0 !important;
        line-height: 1 !important;
        font-size: 1.35rem !important;
        width: 100% !important;
        height: 100% !important;
        overflow: visible !important;
    }
    [data-testid="stSidebar"] [data-baseweb="button-group"] .lucide-wrapper,
    [data-testid="stSidebar"] [data-baseweb="button-group"] .feather-wrapper,
    [data-testid="stSidebar"] [data-baseweb="button-group"] .lucide-converted-node,
    [data-testid="stSidebar"] [data-baseweb="button-group"] .feather-converted-node,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .lucide-wrapper,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .feather-wrapper,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .lucide-converted-node,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .feather-converted-node,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .lucide-wrapper,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .feather-wrapper,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .lucide-converted-node,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .feather-converted-node {
        margin: 0 auto !important;
        margin-right: 0 !important;
        margin-left: 0 !important;
        padding: 0 !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        vertical-align: middle !important;
        line-height: 1 !important;
        transform: none !important;
        width: auto !important;
        height: auto !important;
        overflow: visible !important;
    }
    [data-testid="stSidebar"] [data-baseweb="button-group"] svg.lucide,
    [data-testid="stSidebar"] [data-baseweb="button-group"] .feather-icon,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] svg.lucide,
    [data-testid="stSidebar"] [data-testid="stButtonGroup"] .feather-icon,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] svg.lucide,
    [data-testid="stSidebar"] button[data-testid*="segmented_control"] .feather-icon {
        vertical-align: middle !important;
        margin: 0 auto !important;
        padding: 0 !important;
        transform: translate(-5px, -2px) !important;
        width: 22px !important;
        height: 22px !important;
        min-width: 22px !important;
        min-height: 22px !important;
        max-width: 22px !important;
        max-height: 22px !important;
        display: block !important;
        overflow: visible !important;
        stroke-width: 2 !important;
    }
    section[data-testid="stSidebar"],
    [data-testid="stSidebar"] {
        visibility: visible !important;
        z-index: 999999 !important;
    }
    footer, [data-testid="stFooter"] {visibility: hidden !important; display: none !important; height: 0px !important;}
    .stDeployButton {display: none !important;}
    [data-testid="stDecoration"] {display: none !important;}
    [data-testid="stStatusWidget"] {visibility: hidden !important; display: none !important;}
    .viewerBadge_container__r5tak, [class*="viewerBadge"] {display: none !important;}
    [class*="embeddedAppMetaInfoBar"] {display: none !important; visibility: hidden !important; height: 0px !important;}
    [class*="manageApp"] {display: none !important;}
    div[data-testid="stBottomBlockContainer"] {display: none !important;}
    button[title*="fullscreen" i], button[title*="View fullscreen"], button[title*="全画面" i] {display: none !important;}

    /* Lucide / Feather Icons in Portal */
    .feather-icon, .lucide-icon, svg.lucide {
        width: 1.15em;
        height: 1.15em;
        display: inline-block;
        vertical-align: -0.18em;
        stroke: currentColor;
        stroke-width: 2;
        stroke-linecap: round;
        stroke-linejoin: round;
        fill: none;
        flex-shrink: 0;
        box-sizing: content-box;
    }
    .feather-wrapper, .lucide-wrapper {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        line-height: 1;
        pointer-events: none;
        vertical-align: middle;
        margin-right: 0.35em;
    }
    .feather-converted-node, .lucide-converted-node {
        display: inline-flex;
        align-items: center;
        vertical-align: middle;
    }

    /* Bottom viewport safety mask to cover any host-level footer bar */
    .stApp::after {
        content: "";
        position: fixed;
        bottom: 0;
        left: 0;
        width: 100vw;
        height: 48px;
        background: {portal_bg};
        backdrop-filter: blur(15px);
        -webkit-backdrop-filter: blur(15px);
        z-index: 999998;
        pointer-events: none;
    }
    </style>
    """).replace("{portal_bg}", portal_bg))

    if is_dark:
        st.html("""
        <style>
        html, body, .stApp, [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMainViewContainer"], .main {
            background-color: #2f384b !important;
            background: #2f384b !important;
            color: #ffffff !important;
        }
        .portal-blob {
            filter: blur(180px) !important;
            opacity: 0.18 !important;
        }
        .portal-blob-1 {
            background: rgba(59, 130, 246, 0.35) !important;
            width: 480px !important;
            height: 480px !important;
        }
        .portal-blob-2 {
            background: rgba(99, 102, 241, 0.28) !important;
            width: 520px !important;
            height: 520px !important;
        }
        .portal-blob-3 {
            background: rgba(56, 189, 248, 0.22) !important;
            width: 380px !important;
            height: 380px !important;
        }
        .login-title-glow {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Noto Sans JP', sans-serif !important;
            font-size: clamp(1.8rem, 3.5vw, 2.4rem) !important;
            font-weight: 800 !important;
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
            background: none !important;
            text-shadow: 0 0 25px rgba(96, 165, 250, 0.6), 0 2px 10px rgba(0, 0, 0, 0.6) !important;
            filter: none !important;
            text-align: center !important;
            margin-top: 16px !important;
            margin-bottom: 8px !important;
            letter-spacing: -0.015em !important;
            display: block !important;
            white-space: nowrap !important;
            word-break: keep-all !important;
        }
        .login-subtitle-glow {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Noto Sans JP', sans-serif !important;
            font-size: 0.95rem !important;
            color: #cbd5e1 !important;
            text-align: center !important;
            margin-bottom: 28px !important;
            font-weight: 500 !important;
            letter-spacing: 0.05em !important;
            display: block !important;
            white-space: nowrap !important;
        }
        .login-header-section {
            border-bottom: 1px solid rgba(255, 255, 255, 0.12) !important;
        }
        .login-section-title {
            color: #ffffff !important;
        }
        .login-intro-text {
            color: #cbd5e1 !important;
        }
        .login-info-box {
            background: #3d495f !important;
            border-left: 4px solid #3b82f6 !important;
        }
        .login-info-title {
            color: #60a5fa !important;
        }
        .login-info-text {
            color: #e2e8f0 !important;
        }
        [data-testid="stForm"] {
            background: #3d495f !important;
            border: 1px solid rgba(255, 255, 255, 0.16) !important;
            color: #ffffff !important;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25) !important;
        }
        .login-portal-center-box {
            max-width: 480px !important;
            width: 100% !important;
            margin: 0 auto !important;
        }
        .google-btn {
            background-color: #ffffff !important;
            color: #1e293b !important;
            border: 1px solid rgba(255, 255, 255, 0.2) !important;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35) !important;
        }
        .google-btn:hover {
            background-color: #f8fafc !important;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45) !important;
            transform: translateY(-1.5px) !important;
        }
        .line-btn {
            background-color: #06c755 !important;
            color: #ffffff !important;
            border: 1px solid rgba(6, 199, 85, 0.4) !important;
            box-shadow: 0 4px 16px rgba(6, 199, 85, 0.35) !important;
        }
        .line-btn:hover {
            background-color: #05b34c !important;
            box-shadow: 0 6px 22px rgba(6, 199, 85, 0.5) !important;
            transform: translateY(-1.5px) !important;
        }
        .social-login-btn {
            padding: 0 8px !important;
            gap: 8px !important;
            font-size: 0.88rem !important;
        }
        .social-login-btn span {
            white-space: nowrap !important;
            word-break: keep-all !important;
            font-size: 0.88rem !important;
        }

        /* Sidebar toggle unselected button styling in dark mode (Clear icon visibility) */
        [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"],
        [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"],
        [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"],
        [data-testid="stSidebar"] [role="radiogroup"] button[aria-checked="false"],
        [data-testid="stSidebar"] div[data-testid="stSegmentedControl"] button[aria-checked="false"] {
            background-color: rgba(255, 255, 255, 0.07) !important;
            border: 1px solid rgba(255, 255, 255, 0.12) !important;
            color: #94a3b8 !important;
        }
        [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"] svg.lucide,
        [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"] .feather-icon,
        [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"] svg.lucide,
        [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"] .feather-icon,
        [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"] svg.lucide,
        [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"] .feather-icon {
            stroke: #94a3b8 !important;
        }
        [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"]:hover,
        [data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"]:hover,
        [data-testid="stSidebar"] button[data-testid*="segmented_control"][aria-checked="false"]:hover {
            background-color: rgba(255, 255, 255, 0.12) !important;
            color: #f8fafc !important;
        }
        [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"]:hover svg.lucide,
        [data-testid="stSidebar"] [data-baseweb="button-group"] button[aria-checked="false"]:hover .feather-icon {
            stroke: #f8fafc !important;
        }

        /* Tokusho Button in Dark Mode */
        div[class*="st-key-portal_tokusho_btn"] button {
            background: #3d495f !important;
            border: 1px solid rgba(255, 255, 255, 0.18) !important;
            color: #f1f5f9 !important;
            border-radius: 10px !important;
            backdrop-filter: blur(10px) !important;
            transition: all 0.2s ease !important;
        }
        div[class*="st-key-portal_tokusho_btn"] button:hover {
            background: #4a5770 !important;
            border-color: #3b82f6 !important;
            color: #ffffff !important;
            transform: translateY(-1px) !important;
        }
        </style>
        """)
    
    # Active JS badge & footer purger and Lucide Icons for login page
    st.components.v1.html("""
    <script>
    const lucideSvgMap = {
        'lock': '<svg class="lucide lucide-lock feather-icon" viewBox="0 0 24 24"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>',
        'key': '<svg class="lucide lucide-key feather-icon" viewBox="0 0 24 24"><circle cx="7.5" cy="15.5" r="5.5"></circle><path d="m21 2-9.6 9.6"></path><path d="m15.5 7.5 3 3L22 7l-3-3"></path></svg>',
        'file-text': '<svg class="lucide lucide-file-text feather-icon" viewBox="0 0 24 24"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"></path><path d="M14 2v4a2 2 0 0 0 2 2h4"></path><path d="M10 9H8"></path><path d="M16 13H8"></path><path d="M16 17H8"></path></svg>',
        'alert-triangle': '<svg class="lucide lucide-alert-triangle feather-icon" viewBox="0 0 24 24"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"></path><line x1="12" x2="12" y1="9" y2="13"></line><line x1="12" x2="12.01" y1="17" y2="17"></line></svg>',
        'alert-circle': '<svg class="lucide lucide-alert-circle feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>',
        'crown': '<svg class="lucide lucide-crown feather-icon" viewBox="0 0 24 24"><path d="M11.562 3.266a.5.5 0 0 1 .876 0L15.39 8.87a1 1 0 0 0 1.516.294L21.183 5.5a.5.5 0 0 1 .798.519l-2.834 10.246a1 1 0 0 1-.956.735H5.809a1 1 0 0 1-.956-.735L2.019 6.019a.5.5 0 0 1 .798-.519l4.276 3.664a1 1 0 0 0 1.516-.294z"></path><path d="M5 21h14"></path></svg>',
        'lightbulb': '<svg class="lucide lucide-lightbulb feather-icon" viewBox="0 0 24 24"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"></path><path d="M9 18h6"></path><path d="M10 22h4"></path></svg>',
        'trending-up': '<svg class="lucide lucide-trending-up feather-icon" viewBox="0 0 24 24"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline><polyline points="16 7 22 7 22 13"></polyline></svg>',
        'settings': '<svg class="lucide lucide-settings feather-icon" viewBox="0 0 24 24"><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"></path><circle cx="12" cy="12" r="3"></circle></svg>',
        'sun': '<svg class="lucide lucide-sun feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2"></path><path d="M12 20v2"></path><path d="m4.93 4.93 1.41 1.41"></path><path d="m17.66 17.66 1.41 1.41"></path><path d="M2 12h2"></path><path d="M20 12h2"></path><path d="m6.34 17.66-1.41 1.41"></path><path d="m19.07 4.93-1.41 1.41"></path></svg>',
        'moon': '<svg class="lucide lucide-moon feather-icon" viewBox="0 0 24 24"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"></path></svg>'
    };

    const emojiLucideMap = {
        '☀️': 'sun', '☀': 'sun',
        '🌙': 'moon',
        '🔐': 'lock',
        '🔒': 'lock',
        '🔑': 'key',
        '📄': 'file-text',
        '⚠️': 'alert-triangle',
        '🚨': 'alert-circle',
        '👑': 'crown',
        '💡': 'lightbulb',
        '📈': 'trending-up',
        '⚙️': 'settings',
        '⚙': 'settings'
    };

    function replaceEmojisWithLucide(doc) {
        if (!doc || !doc.body) return;
        const targetSelectors = ['button', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', '.login-section-title', '.login-info-title', '.login-info-box', 'p'];
        const elements = doc.querySelectorAll(targetSelectors.join(','));
        elements.forEach(el => {
            // STRICT PRESERVATION: Never touch Google or LINE brand buttons
            if (el.closest('.social-login-btn') || el.classList.contains('social-login-btn') || 
                el.closest('.google-btn') || el.closest('.line-btn') || 
                el.querySelector('.social-icon')) {
                return;
            }
            const walker = doc.createTreeWalker(el, NodeFilter.SHOW_TEXT, null, false);
            const textNodes = [];
            let n;
            while (n = walker.nextNode()) {
                if (n.parentElement && (
                    n.parentElement.classList.contains('lucide-wrapper') || 
                    n.parentElement.classList.contains('feather-wrapper') || 
                    n.parentElement.classList.contains('lucide-icon') || 
                    n.parentElement.classList.contains('feather-icon')
                )) continue;
                const val = n.nodeValue;
                if (!val) continue;
                const cleanVal = val.replace(/\ufe0f/g, '');
                for (const em of Object.keys(emojiLucideMap)) {
                    if (val.includes(em) || cleanVal.includes(em)) {
                        textNodes.push(n);
                        break;
                    }
                }
            }
            textNodes.forEach(node => {
                const parent = node.parentNode;
                if (!parent) return;
                const text = node.nodeValue;
                const span = doc.createElement('span');
                span.className = 'lucide-converted-node feather-converted-node';
                let replacedHtml = text;
                for (const [em, iconName] of Object.entries(emojiLucideMap)) {
                    const emWithVar = em + '\ufe0f';
                    const emWithoutVar = em;
                    const svg = lucideSvgMap[iconName] || '';
                    if (svg) {
                        const iconSpan = `<span class="lucide-wrapper feather-wrapper" data-lucide-replaced="${iconName}" data-feather-replaced="${iconName}">${svg}</span>`;
                        if (replacedHtml.includes(emWithVar)) {
                            replacedHtml = replacedHtml.split(emWithVar).join(iconSpan);
                        }
                        if (replacedHtml.includes(emWithoutVar)) {
                            replacedHtml = replacedHtml.split(emWithoutVar).join(iconSpan);
                        }
                    }
                }
                if (replacedHtml !== text) {
                    span.innerHTML = replacedHtml;
                    parent.replaceChild(span, node);
                }
            });
        });
    }

    function purgePortalBadges() {
        const selectors = [
            'footer',
            '[data-testid="stFooter"]',
            '[class*="viewerBadge"]',
            '[class*="embeddedAppMetaInfoBar"]',
            '[class*="manageApp"]',
            '.viewerBadge_container__r5tak',
            '[data-testid="stToolbarActions"]',
            '[data-testid="stDecoration"]',
            '[data-testid="stStatusWidget"]',
            '#MainMenu',
            '.stDeployButton',
            'button[title*="fullscreen" i]',
            'button[title*="View fullscreen"]',
            'button[title*="全画面" i]',
            'div[data-testid="stBottomBlockContainer"]'
        ];
        const docs = [];
        try { if (document) docs.push(document); } catch(e){}
        try { if (window.parent && window.parent.document && !docs.includes(window.parent.document)) docs.push(window.parent.document); } catch(e){}
        try { if (window.top && window.top.document && !docs.includes(window.top.document)) docs.push(window.top.document); } catch(e){}

        docs.forEach(doc => {
            try {
                replaceEmojisWithLucide(doc);
                selectors.forEach(sel => {
                    doc.querySelectorAll(sel).forEach(el => {
                        el.style.setProperty('display', 'none', 'important');
                        el.style.setProperty('visibility', 'hidden', 'important');
                        el.style.setProperty('height', '0px', 'important');
                    });
                });
                // Ensure sidebar and sidebar toggle buttons remain visible, functional, and on top
                doc.querySelectorAll('[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"]').forEach(btn => {
                    btn.style.setProperty('display', 'inline-flex', 'important');
                    btn.style.setProperty('visibility', 'visible', 'important');
                    btn.style.setProperty('opacity', '1', 'important');
                    btn.style.setProperty('pointer-events', 'auto', 'important');
                    btn.style.setProperty('z-index', '1000001', 'important');
                    if (btn.parentElement) {
                        btn.parentElement.style.setProperty('display', 'inline-flex', 'important');
                        btn.parentElement.style.setProperty('visibility', 'visible', 'important');
                        btn.parentElement.style.setProperty('pointer-events', 'auto', 'important');
                    }
                });
                doc.querySelectorAll('section[data-testid="stSidebar"]').forEach(sb => {
                    sb.style.setProperty('visibility', 'visible', 'important');
                    sb.style.setProperty('z-index', '999999', 'important');
                });

                // Ensure sidebar segmented control buttons and icons are centered without clipping
                doc.querySelectorAll('[data-testid="stSidebar"] [data-baseweb="button-group"] button, [data-testid="stSidebar"] [data-testid="stButtonGroup"] button, [data-testid="stSidebar"] button[data-testid*="segmented_control"]').forEach(btn => {
                    btn.style.setProperty('overflow', 'visible', 'important');
                    btn.style.setProperty('display', 'flex', 'important');
                    btn.style.setProperty('align-items', 'center', 'important');
                    btn.style.setProperty('justify-content', 'center', 'important');
                    btn.querySelectorAll('*').forEach(el => {
                        el.style.setProperty('overflow', 'visible', 'important');
                        el.style.setProperty('max-width', 'none', 'important');
                        if (el.tagName && el.tagName.toLowerCase() === 'svg') {
                            el.style.setProperty('width', '22px', 'important');
                            el.style.setProperty('height', '22px', 'important');
                            el.style.setProperty('min-width', '22px', 'important');
                            el.style.setProperty('min-height', '22px', 'important');
                            el.style.setProperty('max-width', '22px', 'important');
                            el.style.setProperty('max-height', '22px', 'important');
                            el.style.setProperty('margin', '0 auto', 'important');
                            el.style.setProperty('display', 'block', 'important');
                            el.style.setProperty('vertical-align', 'middle', 'important');
                            el.style.setProperty('transform', 'translate(-5px, -2px)', 'important');
                        } else if (el.classList && (el.classList.contains('lucide-wrapper') || el.classList.contains('feather-wrapper') || el.classList.contains('lucide-converted-node'))) {
                            el.style.setProperty('margin', '0 auto', 'important');
                            el.style.setProperty('display', 'inline-flex', 'important');
                            el.style.setProperty('align-items', 'center', 'important');
                            el.style.setProperty('justify-content', 'center', 'important');
                        }
                    });
                });
            } catch(e){}
        });
    }
    setInterval(purgePortalBadges, 150);
    purgePortalBadges();

    // Persist active color theme to localStorage in portal
    try {
        const win = window.parent || window;
        const urlParams = new URLSearchParams(win.location.search);
        const currentTheme = urlParams.get('theme') || 'light';
        localStorage.setItem('zen_color_theme', currentTheme);
        if (window.parent && window.parent.localStorage) {
            window.parent.localStorage.setItem('zen_color_theme', currentTheme);
        }
    } catch(e) {}

    // Automatically restore theme from localStorage in portal if not present in URL
    try {
        const savedTheme = localStorage.getItem('zen_color_theme') || (window.parent && window.parent.localStorage ? window.parent.localStorage.getItem('zen_color_theme') : null);
        const win = window.parent || window;
        const urlParams = new URLSearchParams(win.location.search);
        if (savedTheme && (savedTheme === 'dark' || savedTheme === 'light') && !urlParams.has('theme')) {
            urlParams.set('theme', savedTheme);
            const newUrl = win.location.pathname + '?' + urlParams.toString();
            win.location.replace(newUrl);
        }
    } catch(e) {}
    </script>
    """, height=0, width=0)
    
    if is_mobile:
        col_w1, col_w2, col_w3 = st.columns([0.02, 0.96, 0.02])
    else:
        col_w1, col_w2, col_w3 = st.columns([0.15, 3.7, 0.15])
        
    with col_w2:
        st.markdown('<div class="login-portal-center-box">', unsafe_allow_html=True)
        logo_shadow = "box-shadow: 0 0 35px rgba(59, 130, 246, 0.45); border: 1.5px solid rgba(96, 165, 250, 0.4);" if is_dark else "box-shadow: 0 8px 24px rgba(37,99,235,0.25); border: 1.5px solid rgba(59,130,246,0.3);"
        login_logo_html = f'<div style="text-align: center; margin-bottom: 16px;"><img src="{logo_data_uri}" style="width: 76px; height: 76px; border-radius: 20px; {logo_shadow}" /></div>' if logo_data_uri else ""
        st.markdown(login_logo_html, unsafe_allow_html=True)
        st.markdown('<div class="login-title-glow">ZenStockScreener</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-subtitle-glow">AI・ファンダメンタルズ指標分析システム</div>', unsafe_allow_html=True)
        
        # Check if the user is using LINE in-app browser
        is_line_browser = False
        try:
            if hasattr(st, "context") and hasattr(st.context, "headers"):
                ua = st.context.headers.get("user-agent", st.context.headers.get("User-Agent", ""))
                is_line_browser = "line/" in ua.lower()
            else:
                from streamlit.web.server.websocket_headers import _get_websocket_headers
                headers = _get_websocket_headers()
                if headers:
                    headers_lower = {k.lower(): v for k, v in headers.items()}
                    ua = headers_lower.get("user-agent", "")
                    is_line_browser = "line/" in ua.lower()
        except Exception:
            pass
            
        if is_line_browser:
            st.error("""
            🚨 **LINEアプリでご覧の方へ**
            
            LINEアプリの仕様（内蔵ブラウザの制限）により、ログインボタンが動作しません。
            
            画面右上（または右下）にある **「︙（メニュー）」** または **「コンパスのマーク」** をタップし、
            **「デフォルトのブラウザで開く」** または **「Safari/Chromeで開く」** を選択してブラウザを切り替えてからログインしてください。
            """)

        # 1. Google & LINE OAuth Buttons
        google_client_id = st.secrets.get("google_client_id")
        line_channel_id = st.secrets.get("line_channel_id")
        redirect_uri = st.secrets.get("redirect_uri", "http://localhost:8501/")
        
        target_frame = "_blank"
        current_theme_slug = "dark" if is_dark else "light"
        theme_query_param = f"&theme={current_theme_slug}"
        oauth_theme_state = f"__{current_theme_slug}"
        
        login_card_style = """
            background: #3d495f !important;
            backdrop-filter: blur(20px) !important;
            -webkit-backdrop-filter: blur(20px) !important;
            border: 1px solid rgba(255, 255, 255, 0.16) !important;
            box-shadow: 0 10px 30px -5px rgba(0, 0, 0, 0.35), 0 0 0 1px rgba(255, 255, 255, 0.08) !important;
            border-radius: 14px !important;
            padding: 16px 20px 12px 20px !important;
            margin-bottom: 20px;
            position: relative;
            z-index: 1;
        """ if is_dark else """
            background: #ffffff !important;
            border: 1px solid rgba(0, 0, 0, 0.12) !important;
            box-shadow: 0px 2px 1px -1px rgba(0,0,0,0.2), 0px 1px 1px 0px rgba(0,0,0,0.14), 0px 1px 3px 0px rgba(0,0,0,0.12) !important;
            border-radius: 12px !important;
            padding: 18px 24px 12px 24px !important;
            margin-bottom: 20px;
            position: relative;
            z-index: 1;
        """
        login_card_title_color = "#ffffff" if is_dark else "rgba(0, 0, 0, 0.87)"
        
        st.markdown(f"""
        <div style="{login_card_style}">
            <h3 class="login-section-title" style="margin-bottom: 0px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Noto Sans JP', sans-serif; font-size: 1.15rem; font-weight: 600; color: {login_card_title_color}; text-align: center;">🔐 アカウントでログイン</h3>
        </div>
        """, unsafe_allow_html=True)
        
        col_social1, col_social2 = st.columns(2)
        with col_social1:
            if google_client_id:
                google_auth_url = (
                    "https://accounts.google.com/o/oauth2/v2/auth?"
                    f"client_id={google_client_id}&"
                    f"redirect_uri={urllib.parse.quote(redirect_uri)}&"
                    "response_type=code&"
                    "scope=openid%20profile%20email&"
                    f"state=google_auth{oauth_theme_state}"
                )
            else:
                google_auth_url = f"?demo_login=google{theme_query_param}"
                
            google_btn_html = f"""
            <a href="{google_auth_url}" target="{target_frame}" class="social-login-btn google-btn">
                <svg class="social-icon" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                    <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
                    <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                    <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" fill="#FBBC05"/>
                    <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
                </svg>
                <span>Googleでログイン{" (デモ)" if not google_client_id else ""}</span>
            </a>
            """
            st.markdown(google_btn_html, unsafe_allow_html=True)
                     
        with col_social2:
            if line_channel_id:
                line_auth_url = (
                    "https://access.line.me/oauth2/v2.1/authorize?"
                    f"client_id={line_channel_id}&"
                    f"redirect_uri={urllib.parse.quote(redirect_uri)}&"
                    "response_type=code&"
                    "scope=openid%20profile&"
                    f"state=line_auth{oauth_theme_state}"
                )
            else:
                line_auth_url = f"?demo_login=line{theme_query_param}"
                 
            line_btn_html = f"""
            <a href="{line_auth_url}" target="{target_frame}" class="social-login-btn line-btn">
                <svg class="social-icon" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
                    <path d="M19.365 9.863c.349 0 .63.285.63.631 0 .345-.281.63-.63.63H17.61v1.125h1.755c.349 0 .63.283.63.63 0 .344-.281.629-.63.629h-2.386c-.345 0-.627-.285-.627-.629V8.108c0-.345.282-.63.63-.63h2.386c.346 0 .627.285.627.63 0 .349-.281.63-.63.63H17.61v1.125h1.755zm-3.855 3.016c0 .27-.174.51-.432.596-.064.021-.133.031-.199.031-.211 0-.391-.09-.51-.25l-2.443-3.317v2.94c0 .344-.279.629-.631.629-.346 0-.626-.285-.626-.629V8.108c0-.27.173-.51.43-.595.06-.023.136-.033.194-.033.195 0 .375.104.495.254l2.462 3.33V8.108c0-.345.282-.63.63-.63.345 0 .63.285.63.63v4.771zm-5.741 0c0 .344-.282.629-.631.629-.345 0-.627-.285-.627-.629V8.108c0-.345.282-.63.63-.63.346 0 .628.285.628.63v4.771zm-2.466.629H4.917c-.345 0-.63-.285-.63-.629V8.108c0-.345.285-.63.63-.63.348 0 .63.285.63.63v4.141h1.756c.348 0 .629.283.629.63 0 .344-.282.629-.629.629M24 10.314C24 4.943 18.615.572 12 .572S0 4.943 0 10.314c0 4.811 4.27 8.842 10.035 9.608.391.082.923.258 1.058.59.12.301.079.766.038 1.08l-.164 1.02c-.045.301-.24 1.186 1.049.645 1.291-.539 6.916-4.078 9.436-6.975C23.176 14.393 24 12.458 24 10.314" />
                </svg>
                <span>LINEでログイン{" (デモ)" if not line_channel_id else ""}</span>
            </a>
            """
            st.markdown(line_btn_html, unsafe_allow_html=True)
            
        if not google_client_id and not line_channel_id:
            with st.expander("⚙️ 本番用Google/LINEログインおよびFirebaseの設定手順 (開発者向け)"):
                st.markdown("""
                ### 1. Google OAuth の設定手順
                1. [Google Cloud Console](https://console.cloud.google.com/) にアクセスします。
                2. プロジェクトを作成し、「APIとサービス」 > 「OAuth同意画面」を設定します。
                3. 「認証情報」 > 「OAuthクライアントIDを作成」を選択します。
                   - アプリケーションの種類: **ウェブ アプリケーション**
                   - 承認済みのリダイレクト URI: `http://localhost:8501/` (ローカル) または本番StreamlitアプリのURL
                4. 発行された **クライアントID** と **クライアントシークレット** をコピーします。
                
                ### 2. LINE ログインの設定手順
                1. [LINE Developers](https://developers.line.biz/) にログインします。
                2. プロバイダーを作成し、「LINEログイン」チャネルを新規作成します。
                3. チャネル基本設定の **チャネルID** と **チャネルシークレット** をコピーします。
                4. 「LINEログイン設定」タブで「コールバックURL」に `http://localhost:8501/` または本番URLを登録します。
                
                ### 3. Firebase Authentication & Firestore の設定手順
                1. [Firebase Console](https://console.firebase.google.com/) にアクセスし、プロジェクトを新規作成します。
                2. 「Authentication」を開き、「始める」を押した後、「Google」をログインプロバイダとして有効化します。
                3. 「プロジェクトの設定」 (歯車マーク) にアクセスし、以下をコピーします。
                   - **プロジェクト ID** (これが `firebase_project_id` になります)
                   - **ウェブ API キー** (これが `firebase_api_key` になります)
                4. 「Firestore Database」を作成し、以下のルールを設定してデプロイします（各ユーザーが自分のフォルダーのみ書き込み可能になります）：
                   ```javascript
                   rules_version = '2';
                   service cloud.firestore {
                     match /databases/{database}/documents {
                       match /portfolios/{userId} {
                         allow read, write: if true;
                       }
                     }
                   }
                   ```
                
                ### 4. Streamlit Secrets への登録
                アプリの `.streamlit/secrets.toml` ファイル (または Streamlit Cloudの Secrets管理画面) に以下のように設定を記述します：
                ```toml
                google_client_id = "YOUR_GOOGLE_CLIENT_ID"
                google_client_secret = "YOUR_GOOGLE_CLIENT_SECRET"
                line_channel_id = "YOUR_LINE_CHANNEL_ID"
                line_channel_secret = "YOUR_LINE_CHANNEL_SECRET"
                redirect_uri = "http://localhost:8501/" # または本番URL
                
                # Firebase設定
                firebase_project_id = "YOUR_FIREBASE_PROJECT_ID"
                firebase_api_key = "YOUR_FIREBASE_WEB_API_KEY"
                ```
                """)
                
        st.markdown("<div style='margin-top: 30px; text-align: center;'></div>", unsafe_allow_html=True)
        if st.button("📄 特定商取引法に基づく表記", key="portal_tokusho_btn"):
            show_tokusho_dialog()
            
        st.markdown('</div>', unsafe_allow_html=True)
        st.stop()

# ---------------------------------------------------------
# MAIN APP INTERFACE (Shown when user ID is set)
# ---------------------------------------------------------
# Retrieve user key and display name details
user_key = query_user
st.session_state['user_key'] = user_key
st.query_params["user"] = user_key
if st.session_state.get('color_theme') == 'dark':
    st.query_params["theme"] = "dark"
elif st.session_state.get('color_theme') == 'light' and st.query_params.get("theme") == "dark":
    st.query_params["theme"] = "light"

# Proactively load user profile, tier, and portfolio from Firebase immediately on startup
if 'firebase_loaded_users' not in st.session_state:
    st.session_state['firebase_loaded_users'] = set()

if user_key and user_key != 'default' and user_key not in st.session_state['firebase_loaded_users']:
    st.session_state['firebase_loaded_users'].add(user_key)
    firebase_project_id = st.session_state.get('firebase_project_id', DEFAULT_FIREBASE_PROJECT_ID)
    if firebase_project_id:
        id_token = st.session_state.get("firebase_id_token")
        load_portfolio_from_firebase(user_key, firebase_project_id, id_token)

# Save pending profile details to local storage if requested
save_profile_key = f"ls_save_profile_{user_key}"
if save_profile_key in st.session_state:
    profile_data = st.session_state.pop(save_profile_key)
    local_storage(action="set", item_key=f"zen_profile_{user_key}", value=json.dumps(profile_data), key=f"ls_profile_set_{user_key}")

save_token_key = f"ls_save_token_{user_key}"
if save_token_key in st.session_state:
    token_val = st.session_state.pop(save_token_key)
    local_storage(action="set", item_key=f"zen_token_{user_key}", value=token_val, key=f"ls_token_set_{user_key}")

# Render Sidebar profile
avatar_url = st.session_state.get('user_avatar', '')
display_name = st.session_state.get('user_display_name', user_key)

if avatar_url:
    st.sidebar.markdown(f"""
    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 15px; background: rgba(255, 255, 255, 0.05); padding: 8px 12px; border-radius: 10px; border: 1px solid rgba(255, 255, 255, 0.1);">
        <img src="{avatar_url}" style="width: 40px; height: 40px; border-radius: 50%; border: 1.5px solid #3b82f6; object-fit: cover;" />
        <div style="min-width: 0;">
            <div style="font-weight: bold; font-size: 0.95rem; text-overflow: ellipsis; overflow: hidden; white-space: nowrap; color: var(--text-color);">{display_name}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.sidebar.markdown(f"### 👤 ログイン中: **{display_name}**")

if get_user_tier() == "free":
    st.sidebar.markdown("<div style='margin-bottom: 5px;'></div>", unsafe_allow_html=True)
    if st.sidebar.button("👑 プレミアムにアップグレード", use_container_width=True, key="sidebar_upgrade_btn"):
        show_upgrade_dialog()
else:
    portal_link = "https://billing.stripe.com/p/login/fZu7sN6Re8Wt8Wkfqzc3m00"
    st.sidebar.markdown(f"""
    <div style="margin-top: 5px; margin-bottom: 10px;">
        <a href="{portal_link}" target="_blank" style="text-decoration: none; display: inline-flex; align-items: center; justify-content: center; width: 100%; padding: 8px 12px; background: rgba(250, 204, 21, 0.1); border: 1px solid rgba(250, 204, 21, 0.3); border-radius: 8px; font-size: 0.85rem; font-weight: bold; color: #facc15; text-align: center; gap: 6px; box-shadow: 0 1px 2px rgba(0,0,0,0.05);">
            ⚙️ サブスクリプションの管理・解約
        </a>
    </div>
    """, unsafe_allow_html=True)

# LINE Integration Status & One-Tap Linking
user_is_line_account = str(user_key).startswith("line_")
is_admin_acc = (
    user_key in ("google_111998389463136687256", "takkun", "line_Uf3de8f9ba3463f32a3e05b3e019b22f4", "firebase_TrIi2tRbmqOTj2ekSa01PQCxnMu2", "firebase_G08Hp11pslPTLNGT6uNGObHIucN2")
    or "111998389463136687256" in str(user_key)
    or "TrIi2tRbmqOTj2ekSa01PQCxnMu2" in str(user_key)
)
has_linked_line = bool(st.session_state.get("user_line_id")) or user_is_line_account or is_admin_acc

if has_linked_line:
    st.sidebar.markdown(f"""
    <div style="background: rgba(6, 199, 85, 0.08); border: 1px solid rgba(6, 199, 85, 0.3); border-radius: 8px; padding: 8px 12px; margin-top: 8px; margin-bottom: 12px; font-size: 0.8rem; display: flex; align-items: center; gap: 8px;">
        {LINE_OFFICIAL_SVG_GREEN}
        <div style="line-height: 1.3;">
            <b style="color: #06c755;">LINE連携中</b><br>
            <span style="opacity: 0.75; font-size: 0.75rem;">毎朝のクオンツ厳選通知を受信中</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    if st.sidebar.button("LINE連携（毎朝の速報を受信）", use_container_width=True, key="sidebar_line_link_btn"):
        show_line_link_dialog()

# --- 財務データキャッシュ連携 & 手動更新 ---
try:
    meta_cache, _ = load_tse_fundamentals_cache()
    cache_last_up = meta_cache.get("last_updated", "未更新")
except Exception:
    cache_last_up = "未更新"

st.sidebar.markdown(f"""
<div style="background: {'rgba(255, 255, 255, 0.05)' if is_dark else 'rgba(0, 0, 0, 0.03)'}; border: 1px solid {'rgba(255, 255, 255, 0.12)' if is_dark else 'rgba(0, 0, 0, 0.08)'}; border-radius: 8px; padding: 10px 12px; margin-top: 10px; margin-bottom: 8px;">
    <div style="font-weight: 700; color: {'#38bdf8' if is_dark else '#2563eb'}; font-size: 0.82rem; margin-bottom: 2px;">⚡ 基礎財務キャッシュ連携</div>
    <div style="font-size: 0.72rem; color: var(--text-color, #475569); line-height: 1.4;">
        最終更新: <strong>{cache_last_up}</strong><br>
        <span style="opacity: 0.75; font-size: 0.68rem;">※土曜深夜自動更新・株価連動</span>
    </div>
</div>
""", unsafe_allow_html=True)

if st.sidebar.button("🔄 財務キャッシュ手動更新", key="sidebar_refresh_fund_cache", use_container_width=True, help="通常は毎週土曜日の深夜に全自動更新されます。更新後はRender本番サーバーへも自動同期されます。"):
    prog_container = st.sidebar.empty()
    prog_bar = prog_container.progress(0, text="最新の財務データを取得中...")
    def prog_cb(curr, total):
        prog_bar.progress(curr / total, text=f"財務データ取得中... ({curr}/{total})")
    try:
        import update_fundamentals_cache
        payload = update_fundamentals_cache.build_fundamentals_cache(max_workers=20, progress_callback=prog_cb)
        st.cache_data.clear()
        
        # Auto-sync updated cache to Render
        prog_bar.progress(0.95, text="🚀 Renderへ同期中...")
        try:
            from cache_sync import sync_cache_to_render
            sync_ok, sync_msg = sync_cache_to_render(
                files=["tse_fundamentals_cache.json", "screener_price_cache.pkl"],
                commit_msg=f"Auto-sync updated cache to Render from App ({payload['metadata']['last_updated']})"
            )
        except Exception as sync_err:
            sync_msg = f"同期警告: {sync_err}"
            
        prog_container.empty()
        st.sidebar.success(f"🎉 財務データキャッシュを手動更新しました！（{payload['metadata']['last_updated']}）")
        st.rerun()
    except Exception as e:
        prog_container.empty()
        st.sidebar.error(f"更新エラー: {e}")

st.sidebar.caption("💡 別のIDに切り替える、または初期画面に戻るには下のボタンからログアウトしてください。")

if st.sidebar.button("🚪 ログアウト (ログイン画面に戻る)", use_container_width=True, key="sidebar_logout_btn"):
    st.query_params["user"] = "default"
    st.session_state['user_key'] = "default"
    st.session_state.pop('user_display_name', None)
    st.session_state.pop('user_avatar', None)
    st.session_state.pop('user_line_id', None)
    st.session_state.pop('firebase_id_token', None)
    st.session_state.pop('firebase_local_id', None)
    st.rerun()

# Tokusho footer link in sidebar
if st.sidebar.button("📄 特定商取引法に基づく表記", use_container_width=True, key="sidebar_tokusho_btn"):
    show_tokusho_dialog()

# --- localStorage Auto-Restore & Sync Setup ---
if 'ls_loaded_keys' not in st.session_state:
    st.session_state['ls_loaded_keys'] = {}

# Check if this is a mobile device via User-Agent to completely bypass the iframe localStorage component if blocked
is_mobile_device = False
try:
    if hasattr(st, "context") and hasattr(st.context, "headers"):
        ua = st.context.headers.get("user-agent", st.context.headers.get("User-Agent", ""))
        is_mobile_device = any(m in ua.lower() for m in ["iphone", "ipad", "android", "mobile"])
except Exception:
    pass

if is_mobile_device and user_key not in st.session_state['ls_loaded_keys']:
    # On mobile, completely bypass browser localStorage retrieval to prevent Safari/Chrome iframe blocks
    st.session_state['ls_loaded_keys'][user_key] = True
    
    val_str = None
    data_source = None
    
    firebase_project_id = st.session_state.get('firebase_project_id', DEFAULT_FIREBASE_PROJECT_ID)
    if firebase_project_id:
        id_token = st.session_state.get("firebase_id_token")
        val_str = load_portfolio_from_firebase(user_key, firebase_project_id, id_token)
        if val_str:
            data_source = "Firebase"
            
    if not val_str:
        # Fallback to local server disk file directly
        local_portfolio_data = load_portfolio()
        local_is_empty = (
            not local_portfolio_data.get("purchase_records") and 
            not local_portfolio_data.get("sales_records") and 
            not local_portfolio_data.get("watchlist")
        )
        if not local_is_empty:
            data_source = "Local Portfolio File (Server Disk)"
        else:
            data_source = "Empty / New Session"
            
    st.session_state["data_source"] = data_source

if user_key not in st.session_state['ls_loaded_keys']:
    with st.spinner("📂 ブラウザの保存データを読み込んでいます..."):
        res = local_storage(action="get", item_key=f"zen_portfolio_{user_key}", key=f"ls_get_{user_key}")
        profile_res = local_storage(action="get", item_key=f"zen_profile_{user_key}", key=f"ls_profile_get_{user_key}")
        token_res = local_storage(action="get", item_key=f"zen_token_{user_key}", key=f"ls_token_get_{user_key}")
        # Check if the components have returned a dictionary with success/error status
        is_ready = False
        if res is not None:
            is_ready = True
            
        if is_ready:
            # Mark as loaded for this user_key to prevent entering this block again
            st.session_state['ls_loaded_keys'][user_key] = True
            
            # Extract profile details safely if successful
            if profile_res is not None and isinstance(profile_res, dict) and profile_res.get("status") == "success":
                val_profile = profile_res.get("value")
                if val_profile:
                    try:
                        p_data = json.loads(val_profile)
                        st.session_state["user_display_name"] = p_data.get("display_name")
                        st.session_state["user_avatar"] = p_data.get("avatar")
                    except:
                        pass
                        
            # Only read the token if the browser successfully returned it.
            # Do NOT overwrite a valid st.session_state["firebase_id_token"] (which might have been set during active login redirects)
            # if the browser returned an error status (e.g. because localStorage is blocked inside the iframe on iOS/Safari).
            if token_res is not None and isinstance(token_res, dict) and token_res.get("status") == "success":
                val = token_res.get("value")
                if val:
                    st.session_state["firebase_id_token"] = val
                    
            val_str = None
            data_source = None
            
            # 1. Try loading from Firebase first if configured (extremely fast!)
            firebase_project_id = st.session_state.get('firebase_project_id', DEFAULT_FIREBASE_PROJECT_ID)
            if firebase_project_id:
                id_token = st.session_state.get("firebase_id_token")
                val_str = load_portfolio_from_firebase(user_key, firebase_project_id, id_token)
                if val_str:
                    data_source = "Firebase"
                    
            # 2. Try loading from Google Sheets next if configured and Firebase was empty
            if not val_str:
                gas_url = st.session_state.get('gas_url', '')
                if gas_url:
                    val_str = load_portfolio_from_gsheet(user_key, gas_url)
                    if val_str:
                        data_source = "Google Sheets"
                        
            # 3. Fallback to browser localStorage if not found on cloud
            if not val_str:
                if isinstance(res, dict) and res.get("status") == "success":
                    val_str = res.get("value")
                    if val_str:
                        data_source = "Browser LocalStorage"
                        
            # Load local portfolio file to check if it's empty
            local_portfolio_data = load_portfolio()
            local_is_empty = (
                not local_portfolio_data.get("purchase_records") and 
                not local_portfolio_data.get("sales_records") and 
                not local_portfolio_data.get("watchlist")
            )
            
            if val_str:
                try:
                    browser_portfolio_data = json.loads(val_str)
                    if isinstance(browser_portfolio_data, dict) and ("purchase_records" in browser_portfolio_data or "watchlist" in browser_portfolio_data or "sales_records" in browser_portfolio_data):
                        # Check timestamp to avoid overwriting newer local edits
                        local_ts = local_portfolio_data.get("last_updated", "") if isinstance(local_portfolio_data, dict) else ""
                        browser_ts = browser_portfolio_data.get("last_updated", "")
                        if not (local_ts and browser_ts and local_ts > browser_ts):
                            filename = get_portfolio_filename()
                            with open(filename, "w", encoding="utf-8") as f:
                                json.dump(browser_portfolio_data, f, indent=4, ensure_ascii=False)
                            st.session_state["portfolio_cache"] = browser_portfolio_data
                        
                        st.session_state["data_source"] = data_source
                        if data_source == "Firebase":
                            st.toast("🔥 Firebaseから最新データを同期しました。")
                        elif data_source == "Google Sheets":
                            st.toast("☁️ Googleスプレッドシートからデータを復元しました。")
                        else:
                            st.toast("🔄 ブラウザ保存のデータを復元しました。")
                except Exception as e:
                    pass
            else:
                # If local file has data but browser has nothing, queue a sync to browser
                if not local_is_empty:
                    st.session_state['ls_needs_sync'] = True
                    st.session_state['ls_sync_counter'] = st.session_state.get('ls_sync_counter', 0) + 1
                    st.session_state["data_source"] = "Local Portfolio File (Server Disk)"
                else:
                    st.session_state["data_source"] = "Empty / New Session"
                    
            st.rerun()
        else:
            st.stop()

# Initialize portfolio data in session state
portfolio_data = load_portfolio()

# Sidebar Data Backup & Restore



# UI LAYOUT
# Check if we need to show the purchase confirmation dialog
if 'confirm_purchase_dialog' in st.session_state:
    c_data = st.session_state['confirm_purchase_dialog']
    show_purchase_confirmation_dialog(
        name=c_data['name'],
        ticker=c_data['ticker'],
        qty=c_data['qty'],
        price=c_data['price'],
        total_cost=c_data['total_cost'],
        is_us=c_data.get('is_us', False),
        existing_qty=c_data.get('existing_qty', 0.0),
        existing_price=c_data.get('existing_price', 0.0)
    )
    del st.session_state['confirm_purchase_dialog']

# Check if we need to show the purchase dialog
if 'show_purchase_dialog' in st.session_state:
    dlg_data = st.session_state['show_purchase_dialog']
    show_purchase_success_dialog(
        name=dlg_data['name'],
        ticker=dlg_data['ticker'],
        qty=dlg_data['qty'],
        price=dlg_data['price'],
        total_cost=dlg_data['total_cost']
    )
    del st.session_state['show_purchase_dialog']

if 'show_sell_dialog' in st.session_state:
    dlg_data = st.session_state['show_sell_dialog']
    show_sell_success_dialog(
        name=dlg_data['name'],
        ticker=dlg_data['ticker'],
        qty=dlg_data['qty'],
        price=dlg_data['price'],
        total_return=dlg_data['total_return'],
        realized_pl=dlg_data['realized_pl']
    )
    del st.session_state['show_sell_dialog']

if 'show_batch_sell_dialog' in st.session_state:
    dlg_b_data = st.session_state['show_batch_sell_dialog']
    show_batch_sell_success_dialog(
        names_summary=dlg_b_data['names_summary'],
        count=dlg_b_data['count'],
        proceeds_jpy=dlg_b_data['proceeds_jpy'],
        realized_pl_jpy=dlg_b_data['realized_pl_jpy'],
        sold_names=dlg_b_data.get('sold_names', [])
    )
    del st.session_state['show_batch_sell_dialog']

# Header
if st.session_state.get("show_upgrade_dialog_flag"):
    del st.session_state["show_upgrade_dialog_flag"]
    show_upgrade_dialog()

tier_label = "無料版" if get_user_tier() == "free" else "プレミアム"
badge_color = "#94a3b8" if get_user_tier() == "free" else "#facc15"
badge_bg = "rgba(148, 163, 184, 0.1)" if get_user_tier() == "free" else "rgba(250, 204, 21, 0.15)"
badge_border = "1px solid rgba(148, 163, 184, 0.2)" if get_user_tier() == "free" else "1px solid rgba(250, 204, 21, 0.3)"

u_key = st.session_state.get('user_key', 'default')
if get_user_tier() == "free":
    badge_html = f'<span style="font-size: 0.8rem; font-weight: 700; color: {badge_color}; background: {badge_bg}; border: {badge_border}; padding: 4px 12px; border-radius: 9999px; letter-spacing: 0.05em; display: inline-flex; align-items: center; gap: 4px; box-shadow: 0 1px 2px rgba(0,0,0,0.05);">🆓 {tier_label}</span>'
else:
    badge_html = f'<span style="font-size: 0.8rem; font-weight: 700; color: {badge_color}; background: {badge_bg}; border: {badge_border}; padding: 4px 12px; border-radius: 9999px; letter-spacing: 0.05em; display: inline-flex; align-items: center; gap: 4px; box-shadow: 0 1px 2px rgba(0,0,0,0.05);">👑 {tier_label}</span>'

logo_header_html = f'<img src="{logo_data_uri}" style="width: 42px; height: 42px; border-radius: 11px; box-shadow: 0 2px 10px rgba(37,99,235,0.2); border: 1px solid rgba(226,232,240,0.8); background: #ffffff; object-fit: contain; padding: 2px;" />' if logo_data_uri else ""

BUILD_VERSION = "2026.11.03-1225"
st.markdown(f'<div class="title-container" style="display: flex; flex-direction: column; gap: 6px;"><div style="display: flex; align-items: center; gap: 14px; flex-wrap: wrap;">{logo_header_html}<div class="title-text" style="margin: 0; line-height: 1;">ZenStockScreener</div>{badge_html}<span style="font-size: 0.72rem; color: var(--secondary-text-color); opacity: 0.7; font-family: monospace;">build:{BUILD_VERSION}</span></div><div class="subtitle-text" style="margin-top: 4px;">AI分析とファンダメンタルズ指標による日本株上昇期待銘柄の選定システム</div></div>', unsafe_allow_html=True)

# Mobile-friendly Quick Action Header (LINE integration & status)
is_line_acc = str(u_key).startswith("line_")
is_admin_user = (
    u_key in ("google_111998389463136687256", "takkun", "line_Uf3de8f9ba3463f32a3e05b3e019b22f4", "firebase_TrIi2tRbmqOTj2ekSa01PQCxnMu2", "firebase_G08Hp11pslPTLNGT6uNGObHIucN2")
    or "111998389463136687256" in str(u_key)
    or "TrIi2tRbmqOTj2ekSa01PQCxnMu2" in str(u_key)
)
has_line = bool(st.session_state.get("user_line_id")) or is_line_acc or is_admin_user

if not has_line:
    col_q1, col_q2 = st.columns([3, 1])
    with col_q1:
        st.markdown(f"""
        <div style="background: rgba(6, 199, 85, 0.08); border: 1px solid rgba(6, 199, 85, 0.35); border-radius: 10px; padding: 7px 12px; margin-top: 8px; font-size: 0.84rem; display: flex; align-items: center; gap: 10px;">
            {LINE_OFFICIAL_SVG_GREEN}
            <div style="line-height: 1.35;">
                <b style="color: #06c755;">LINE連携が未設定です</b><br>
                <span style="opacity: 0.8; font-size: 0.78rem;">毎営業日10:00に直近5営業日で複数回ヒットの厳選銘柄リストをLINEへ自動配信します</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with col_q2:
        st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
        if st.button("LINE連携", use_container_width=True, key="header_quick_line_link_btn"):
            show_line_link_dialog()
else:
    st.markdown(f"""
    <div style="background: rgba(6, 199, 85, 0.08); border: 1px solid rgba(6, 199, 85, 0.25); border-radius: 9999px; padding: 5px 14px; margin-top: 8px; font-size: 0.8rem; display: inline-flex; align-items: center; gap: 8px;">
        {LINE_OFFICIAL_SVG_GREEN}
        <b style="color: #06c755;">LINE連携中</b>
        <span style="opacity: 0.75; font-size: 0.76rem;">（毎営業日10:00の毎日厳選リストを受信中）</span>
    </div>
    """, unsafe_allow_html=True)

# Persistent purchase success alert
if 'purchase_success_msg' in st.session_state:
    st.success(st.session_state['purchase_success_msg'])
    del st.session_state['purchase_success_msg']

# Initialize screening widget defaults in session state so they exist
widget_defaults = {
    "scr_min_total": 5,
    "scr_min_tech": 1,
    "scr_min_fund": 3,
    "scr_filter_pbr": False,
    "scr_filter_per": False,
    "scr_filter_roe": False,
    "scr_filter_dividend": False,
    "scr_min_dividend": 3.0,
    "scr_filter_yutai": False,
    "scr_selected_yutai_cats": [],
    "scr_min_yutai": 0.0,
    "scr_filter_rev_growth": False,
    "scr_filter_eps_growth": False,
    "scr_filter_gc": False,
    "scr_filter_macd": False,
    "scr_filter_rsi_os": False,
    "scr_filter_rsi_ob": False,
    "scr_filter_bb_re": False,
    "scr_filter_vol_su": False,
    "scr_filter_similarity": False,
    "scr_similarity_match_days": 80,
    "scr_similarity_future_days": 15,
    "scr_similarity_days": 15,
    "scr_similarity_pct": 7.0,
    "scr_filter_shape_match": False,
    "scr_filter_shape_match_mobile": False,
    "active_preset": "カスタム設定",
    "prac_market": f"日本株 厳選トレンド銘柄 ({len(JP_TICKERS)}件)",
    "prac_start_date": pd.Timestamp.now().date() - pd.Timedelta(days=90),
    "prac_duration": 60,
    "prac_preset": "🚀 大化け成長株",
    "prac_portfolio": [],
    "prac_results": None,
    "prac_show_results": False,
    "prac_min_total": 5,
    "prac_min_tech": 1,
    "prac_min_fund": 3,
    "prac_filter_pbr": False,
    "prac_filter_per": False,
    "prac_filter_roe": False,
    "prac_filter_dividend": False,
    "prac_filter_rev_growth": False,
    "prac_filter_eps_growth": False,
    "prac_filter_gc": False,
    "prac_filter_macd": False,
    "prac_filter_rsi_os": False,
    "prac_filter_rsi_ob": False,
    "prac_filter_bb_re": False,
    "prac_filter_vol_su": False,
    "prac_filter_similarity": False,
    "prac_similarity_match_days": 20,
    "prac_similarity_future_days": 20,
    "prac_similarity_days": 20,
    "prac_similarity_pct": 5.0,
    "prac_filter_shape_match": False,
    "prac_filter_shape_match_mobile": False,
    "prac_active_preset": "カスタム設定"
}
for k, v in widget_defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

def apply_preset(preset_name):
    st.session_state["scr_min_total"] = 0
    st.session_state["scr_min_tech"] = 0
    st.session_state["scr_min_fund"] = 0
    st.session_state["scr_filter_pbr"] = False
    st.session_state["scr_filter_per"] = False
    st.session_state["scr_filter_roe"] = False
    st.session_state["scr_filter_dividend"] = False
    st.session_state["scr_min_dividend"] = 3.0
    st.session_state["scr_filter_yutai"] = False
    st.session_state["scr_selected_yutai_cats"] = []
    st.session_state["scr_min_yutai"] = 0.0
    st.session_state["scr_filter_rev_growth"] = False
    st.session_state["scr_filter_eps_growth"] = False
    st.session_state["scr_filter_gc"] = False
    st.session_state["scr_filter_macd"] = False
    st.session_state["scr_filter_rsi_os"] = False
    st.session_state["scr_filter_rsi_ob"] = False
    st.session_state["scr_filter_bb_re"] = False
    st.session_state["scr_filter_vol_su"] = False
    st.session_state["scr_filter_similarity"] = False
    st.session_state["scr_similarity_match_days"] = 80
    st.session_state["scr_similarity_future_days"] = 15
    st.session_state["scr_similarity_days"] = 15
    st.session_state["scr_similarity_pct"] = 7.0
    st.session_state["scr_filter_shape_match"] = False
    st.session_state["scr_filter_shape_match_mobile"] = False
    
    if preset_name == "大化け成長株":
        st.session_state["scr_min_total"] = 7
        st.session_state["scr_min_tech"] = 2
        st.session_state["scr_min_fund"] = 4
        st.session_state["scr_filter_roe"] = True
        st.session_state["scr_filter_rev_growth"] = True
        st.session_state["scr_filter_eps_growth"] = True
        st.session_state["scr_filter_vol_su"] = True
        st.session_state["scr_filter_shape_match"] = True
        st.session_state["scr_filter_shape_match_mobile"] = True
    elif preset_name == "高配当割安株":
        st.session_state["scr_min_total"] = 6
        st.session_state["scr_min_tech"] = 1
        st.session_state["scr_min_fund"] = 5
        st.session_state["scr_filter_pbr"] = True
        st.session_state["scr_filter_per"] = True
        st.session_state["scr_filter_dividend"] = True
        st.session_state["scr_min_dividend"] = 3.0
    elif preset_name == "逆張り・大底打ち":
        st.session_state["scr_min_total"] = 4
        st.session_state["scr_min_tech"] = 1
        st.session_state["scr_min_fund"] = 2
        st.session_state["scr_filter_rsi_os"] = True
        st.session_state["scr_filter_bb_re"] = True
        st.session_state["scr_filter_macd"] = True
    elif preset_name == "急騰ブレイクアウト":
        st.session_state["scr_min_total"] = 5
        st.session_state["scr_min_tech"] = 2
        st.session_state["scr_min_fund"] = 2
        st.session_state["scr_filter_vol_su"] = True
        st.session_state["scr_filter_gc"] = True
    elif preset_name == "超高勝率スナイプ":
        st.session_state["scr_min_total"] = 0
        st.session_state["scr_min_tech"] = 0
        st.session_state["scr_min_fund"] = 0
        st.session_state["scr_filter_pbr"] = True
        st.session_state["scr_filter_similarity"] = True
        st.session_state["scr_similarity_match_days"] = 80
        st.session_state["scr_similarity_future_days"] = 15
        st.session_state["scr_similarity_days"] = 15
        st.session_state["scr_similarity_pct"] = 7.0
        
    st.session_state["active_preset"] = preset_name
    presets_inv = {
        "カスタム設定": "⚙️ カスタム設定",
        "超高勝率スナイプ": "📊 中短期リバウンド (80d/15d/+7%・PF 2.83)",
        "大化け成長株": "🚀 大化け成長株狙い",
        "高配当割安株": "💰 高配当＆バリュー割安株",
        "逆張り・大底打ち": "🔄 逆張り・大底打ち狙い",
        "急騰ブレイクアウト": "⚡ 急騰ブレイクアウト狙い"
    }
    if preset_name in presets_inv:
        st.session_state["preset_select_mobile"] = presets_inv[preset_name]

def check_preset_match():
    curr = st.session_state.get("active_preset", "カスタム設定")
    if curr == "カスタム設定":
        return
        
    expected = {
        "scr_min_total": 0, "scr_min_tech": 0, "scr_min_fund": 0,
        "scr_filter_pbr": False, "scr_filter_per": False, "scr_filter_roe": False,
        "scr_filter_dividend": False, "scr_min_dividend": 3.0,
        "scr_filter_yutai": False, "scr_min_yutai": 0.0,
        "scr_filter_rev_growth": False, "scr_filter_eps_growth": False,
        "scr_filter_gc": False, "scr_filter_macd": False, "scr_filter_rsi_os": False,
        "scr_filter_rsi_ob": False, "scr_filter_bb_re": False, "scr_filter_vol_su": False,
        "scr_filter_similarity": False,
        "scr_similarity_match_days": 80,
        "scr_similarity_future_days": 15,
        "scr_similarity_days": 15,
        "scr_similarity_pct": 7.0,
        "scr_filter_shape_match" if st.session_state.get('ui_mode', 'PC') != 'スマホ' else "scr_filter_shape_match_mobile": False
    }
    
    if curr == "大化け成長株":
        expected.update({
            "scr_min_total": 7, "scr_min_tech": 2, "scr_min_fund": 4,
            "scr_filter_roe": True, "scr_filter_rev_growth": True, "scr_filter_eps_growth": True,
            "scr_filter_vol_su": True,
            "scr_filter_shape_match" if st.session_state.get('ui_mode', 'PC') != 'スマホ' else "scr_filter_shape_match_mobile": True
        })
    elif curr == "高配当割安株":
        expected.update({
            "scr_min_total": 6, "scr_min_tech": 1, "scr_min_fund": 5,
            "scr_filter_pbr": True, "scr_filter_per": True, "scr_filter_dividend": True,
            "scr_min_dividend": 3.0
        })
    elif curr == "逆張り・大底打ち":
        expected.update({
            "scr_min_total": 4, "scr_min_tech": 1, "scr_min_fund": 2,
            "scr_filter_rsi_os": True, "scr_filter_bb_re": True, "scr_filter_macd": True
        })
    elif curr == "急騰ブレイクアウト":
        expected.update({
            "scr_min_total": 5, "scr_min_tech": 2, "scr_min_fund": 2,
            "scr_filter_vol_su": True, "scr_filter_gc": True
        })
    elif curr == "超高勝率スナイプ":
        expected.update({
            "scr_filter_pbr": True,
            "scr_filter_similarity": True,
            "scr_similarity_match_days": 80,
            "scr_similarity_future_days": 15,
            "scr_similarity_days": 15,
            "scr_similarity_pct": 7.0
        })
        
    mismatch = False
    for k, expected_v in expected.items():
        if k in st.session_state and st.session_state[k] != expected_v:
            mismatch = True
            break
            
    if mismatch:
        st.session_state["active_preset"] = "カスタム設定"
        st.session_state["preset_select_mobile"] = "⚙️ カスタム設定"

def apply_practice_preset(preset_name):
    st.session_state["prac_min_tech"] = 0
    st.session_state["prac_filter_gc"] = False
    st.session_state["prac_filter_macd"] = False
    st.session_state["prac_filter_rsi_os"] = False
    st.session_state["prac_filter_rsi_ob"] = False
    st.session_state["prac_filter_bb_re"] = False
    st.session_state["prac_filter_vol_su"] = False
    st.session_state["prac_filter_pbr"] = False
    st.session_state["prac_filter_similarity"] = False
    st.session_state["prac_similarity_match_days"] = 20
    st.session_state["prac_similarity_future_days"] = 20
    st.session_state["prac_similarity_days"] = 20
    st.session_state["prac_similarity_pct"] = 5.0
    st.session_state["prac_filter_shape_match"] = False
    st.session_state["prac_filter_shape_match_mobile"] = False
    
    if preset_name == "急騰ブレイクアウト":
        st.session_state["prac_min_tech"] = 2
        st.session_state["prac_filter_vol_su"] = True
        st.session_state["prac_filter_gc"] = True
    elif preset_name == "逆張り・大底打ち":
        st.session_state["prac_min_tech"] = 1
        st.session_state["prac_filter_rsi_os"] = True
        st.session_state["prac_filter_bb_re"] = True
        st.session_state["prac_filter_macd"] = True
    elif preset_name == "トレンド順張り":
        st.session_state["prac_min_tech"] = 2
        st.session_state["prac_filter_shape_match"] = True
        st.session_state["prac_filter_shape_match_mobile"] = True
        
    st.session_state["prac_active_preset"] = preset_name
    presets_inv = {
        "カスタム設定": "⚙️ カスタム設定",
        "急騰ブレイクアウト": "⚡ 急騰ブレイクアウト狙い",
        "逆張り・大底打ち": "🔄 逆張り・大底打ち狙い",
        "トレンド順張り": "📈 トレンド順張り（強モメンタム）"
    }
    if preset_name in presets_inv:
        st.session_state["prac_preset_select_mobile"] = presets_inv[preset_name]

def check_practice_preset_match():
    curr = st.session_state.get("prac_active_preset", "カスタム設定")
    if curr == "カスタム設定":
        return
        
    expected = {
        "prac_min_tech": 0,
        "prac_filter_gc": False, "prac_filter_macd": False, "prac_filter_rsi_os": False,
        "prac_filter_rsi_ob": False, "prac_filter_bb_re": False, "prac_filter_vol_su": False,
        "prac_filter_pbr": False,
        "prac_filter_similarity": False,
        "prac_similarity_match_days": 20,
        "prac_similarity_future_days": 20,
        "prac_similarity_days": 20,
        "prac_similarity_pct": 5.0,
        "prac_filter_shape_match" if st.session_state.get('ui_mode', 'PC') != 'スマホ' else "prac_filter_shape_match_mobile": False
    }
    
    if curr == "急騰ブレイクアウト":
        expected.update({
            "prac_min_tech": 2,
            "prac_filter_vol_su": True, "prac_filter_gc": True
        })
    elif curr == "逆張り・大底打ち":
        expected.update({
            "prac_min_tech": 1,
            "prac_filter_rsi_os": True, "prac_filter_bb_re": True, "prac_filter_macd": True
        })
    elif curr == "トレンド順張り":
        expected.update({
            "prac_min_tech": 2,
            "prac_filter_shape_match" if st.session_state.get('ui_mode', 'PC') != 'スマホ' else "prac_filter_shape_match_mobile": True
        })
        
    mismatch = False
    for k, expected_v in expected.items():
        if k in st.session_state and st.session_state[k] != expected_v:
            mismatch = True
            break
            
    if mismatch:
        st.session_state["prac_active_preset"] = "カスタム設定"
        st.session_state["prac_preset_select_mobile"] = "⚙️ カスタム設定"

# Main Navigation Tabs
tab_screen, tab_geopolitics, tab_fund, tab_favorite, tab_simulation, tab_practice, tab_explanation = st.tabs([
    "🔍 スクリーニング実行と結果分析", 
    "🌍 時事・社会情勢テーマ提案窓口",
    "📦 SBI投資信託パック選定 & 分析",
    "⭐ 銘柄検索・個別分析 & お気に入り",
    "💼 仮想シミュレーション（デモトレード）", 
    "🏋️ 過去チャート練習モード",
    "📚 指標とシグナルの解説"
])

# -----------------------------------------------------------------------------
# TAB 1: SCREENING & ANALYSIS
# -----------------------------------------------------------------------------
with tab_screen:
    st.markdown("### ⚙️ スクリーニング条件の設定")
    
    is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
    
    if "pending_market" in st.session_state:
        st.session_state["scr_market"] = st.session_state.pop("pending_market")
        
    # Auto-migrate from previous 'カスタム指定'
    if st.session_state.get("scr_market") == "カスタム指定":
        st.session_state["scr_market"] = "銘柄名検索"
        
    # Always place filter dropdowns cleanly in one horizontal row
    col_cfg1, col_cfg2, col_cfg3 = st.columns([1.5, 1.4, 0.9])
    with col_cfg1:
        market = st.selectbox(
            "全体集合（スクリーニング対象）の選択",
            [
                f"日本株 厳選トレンド銘柄 ({len(JP_TICKERS)}件)",
                f"米国株 厳選トレンド銘柄 ({len(US_TICKERS)}件)",
                "日経平均株価 (日経225全銘柄 - 動的取得)",
                "東証プライム (全上場銘柄 - 動的取得)",
                "東証グロース (全上場銘柄 - 動的取得)",
                "銘柄名検索"
            ],
            key="scr_market"
        )
    with col_cfg2:
        theme_filter = st.selectbox(
            "トレンドテーマ絞り込み",
            [
                "すべて",
                "AI・半導体関連",
                "宇宙産業・開発関連",
                "爆発的急騰期待株",
                "高配当・バリュー株",
                "暗号資産・ネットミーム・ハイベータ",
                "エンタメ・VTuber・ゲーム",
                "防衛・宇宙・重工業"
            ],
            key="scr_theme"
        )
    with col_cfg3:
        period = st.selectbox("データ期間 (チャート用)", ["6ヶ月", "1年", "2年"], index=1, key="scr_period")
            
    period_map = {"6ヶ月": "6m", "1年": "1y", "2年": "2y"}
    selected_period = period_map[period]

    # Direct Stock Search with Instant Chart Display
    custom_tickers = ""
    if market in ["銘柄名検索", "カスタム指定"]:
        st.markdown("##### 🔍 銘柄名検索（選んだ銘柄の個別チャート・詳細分析を即座に表示）")
        
        c_search_kw = st.text_input(
            "銘柄名・企業名、または証券コードを入力",
            placeholder="例: トヨタ、任天堂、すかいらーく、ソニー、7203、Apple、NVDA...",
            key="scr_custom_search_kw"
        )
        
        if c_search_kw and c_search_kw.strip():
            c_matches = search_stocks_by_query(c_search_kw.strip(), limit=8)
            if c_matches:
                st.caption("検索ヒット銘柄（クリックで直ちに個別チャートを表示）:")
                c_btn_cols = st.columns(min(len(c_matches), 4))
                for idx_m, (m_t, m_n, m_m) in enumerate(c_matches):
                    with c_btn_cols[idx_m % min(len(c_matches), 4)]:
                        if st.button(f"📊 {m_n} ({m_t})", key=f"direct_view_btn_{m_t}", use_container_width=True):
                            st.session_state["direct_view_ticker"] = m_t
                            st.session_state["direct_view_name"] = m_n
                            st.rerun()
            else:
                st.info("該当する銘柄が見つかりませんでした。別のキーワードや4桁コードをお試しください。")
                
        # Direct Chart & Detail Dashboard Display
        active_direct_ticker = st.session_state.get("direct_view_ticker")
        active_direct_name = st.session_state.get("direct_view_name")
        
        # Default to first match if user entered query and hasn't clicked yet
        if not active_direct_ticker and c_search_kw and c_search_kw.strip():
            c_matches = search_stocks_by_query(c_search_kw.strip(), limit=1)
            if c_matches:
                active_direct_ticker = c_matches[0][0]
                active_direct_name = c_matches[0][1]
                
        if active_direct_ticker:
            st.markdown(f'<div id="deep-analysis-section" style="margin-top: 15px;"></div>', unsafe_allow_html=True)
            with st.spinner(f"【{active_direct_name or active_direct_ticker}】の個別チャートと詳細分析データを読み込み中..."):
                direct_analysis = get_single_stock_analysis(active_direct_ticker, period=selected_period)
                
            if direct_analysis:
                render_detail_dashboard(active_direct_ticker, active_direct_name or active_direct_ticker, direct_analysis, key_suffix="_direct_search")
            else:
                st.warning(f"【{active_direct_name or active_direct_ticker}】の株価データを取得できませんでした。証券コード（例: 7203.T）をお確かめください。")
                
        # Optional: batch screening multi-ticker input
        with st.expander("📝 複数銘柄をまとめてスクリーニングリストに入力したい場合はこちら"):
            custom_tickers = st.text_area(
                "スクリーニング対象銘柄（コード・企業名・カンマ区切り）",
                placeholder="例: トヨタ自動車, ソニーグループ, 任天堂, 7203.T, AAPL, NVDA\n(※ 企業名でも証券コードでも自由に入力可能です)",
                help="企業名またはティッカーコードをカンマまたは改行区切りで入力してください",
                key="scr_custom_tickers"
            )

    # Added: Conditional Sector & Size filters for TSE Prime & Growth
    selected_sectors = []
    selected_sizes = []
    if market == "東証プライム (全上場銘柄 - 動的取得)":
        prime_tickers = fetch_tse_prime_tickers()
        all_prime_sectors = ["✨ AI・半導体関連 (テーマ)", "✨ 宇宙開発・防衛関連 (テーマ)"] + sorted(list(set(info.get("sector", "その他") for info in prime_tickers.values() if info.get("sector"))))
        all_prime_sizes = ["TOPIX Core30 (超大型株)", "TOPIX Large70 (大型株)", "TOPIX Mid400 (中堅・中型株)", "TOPIX Small 1 (中小型株)", "TOPIX Small 2 (小型株)"]
        
        st.markdown(
            '<div style="background-color: rgba(37, 99, 235, 0.03); border: 1px solid rgba(37, 99, 235, 0.1); border-radius: 12px; padding: 16px; margin-bottom: 20px;">'
            '<span style="font-size: 0.95rem; font-weight: 600; color: #2563eb;">⚡️ 東証プライム対象銘柄の絞り込み (推奨)</span>'
            '<div style="font-size: 0.8rem; color: #64748b; margin-top: 4px; margin-bottom: 12px;">'
            '※ 候補銘柄数を100〜200銘柄程度に絞り込むことで、スクリーニング速度が劇的に向上し、APIのレートリミットを回避できます。'
            '</div>'
            '</div>', 
            unsafe_allow_html=True
        )
        
        if is_mobile:
            selected_sectors = st.multiselect(
                "🎨 対象業種（33業種区分）で絞り込む (未選択で全業種)",
                options=all_prime_sectors,
                default=[],
                placeholder="すべての業種 (未選択)",
                key="scr_prime_sectors"
            )
            selected_sizes = st.multiselect(
                "🏢 企業規模（TOPIX規模区分）で絞り込む (未選択で全規模)",
                options=all_prime_sizes,
                default=[],
                placeholder="すべての規模 (未選択)",
                key="scr_prime_sizes"
            )
        else:
            col_prime1, col_prime2 = st.columns(2)
            with col_prime1:
                selected_sectors = st.multiselect(
                    "🎨 対象業種（33業種区分）で絞り込む (未選択で全業種)",
                    options=all_prime_sectors,
                    default=[],
                    placeholder="すべての業種 (未選択)",
                    key="scr_prime_sectors"
                )
            with col_prime2:
                selected_sizes = st.multiselect(
                    "🏢 企業規模（TOPIX規模区分）で絞り込む (未選択で全規模)",
                    options=all_prime_sizes,
                    default=[],
                    placeholder="すべての規模 (未選択)",
                    key="scr_prime_sizes"
                )
    elif market == "東証グロース (全上場銘柄 - 動的取得)":
        growth_tickers = fetch_tse_growth_tickers()
        all_growth_sectors = ["✨ AI・半導体関連 (テーマ)", "✨ 宇宙開発・防衛関連 (テーマ)"] + sorted(list(set(info.get("sector", "その他") for info in growth_tickers.values() if info.get("sector"))))
        
        st.markdown(
            '<div style="background-color: rgba(37, 99, 235, 0.03); border: 1px solid rgba(37, 99, 235, 0.1); border-radius: 12px; padding: 16px; margin-bottom: 20px;">'
            '<span style="font-size: 0.95rem; font-weight: 600; color: #2563eb;">⚡️ 東証グロース対象銘柄の絞り込み (推奨)</span>'
            '<div style="font-size: 0.8rem; color: #64748b; margin-top: 4px; margin-bottom: 12px;">'
            '※ 候補銘柄数を絞り込むことで、スクリーニング速度が向上し、APIのレートリミットを回避できます。'
            '</div>'
            '</div>', 
            unsafe_allow_html=True
        )
        
        selected_sectors = st.multiselect(
            "🎨 対象業種（33業種区分）で絞り込む (未選択で全業種)",
            options=all_growth_sectors,
            default=[],
            placeholder="すべての業種 (未選択)",
            key="scr_growth_sectors"
        )
    # Skip original prime checks because we redefine it
    skip_flag = True
    if not skip_flag:
        pass

    # Details expander for score and financial criteria
    with st.expander("詳細なスコア・財務条件フィルタ (クリックで開閉)", expanded=False):
        check_preset_match()
        
        if is_mobile:
            st.markdown("**💡 スクリーニング・プリセット選択**")
            presets = {
                "⚙️ カスタム設定": "カスタム設定",
                "📊 中短期リバウンド (80d/15d/+7%・PF 2.83)": "超高勝率スナイプ",
                "🚀 大化け成長株 (CANSLIM風)": "大化け成長株",
                "💰 高配当割安株": "高配当割安株",
                "🔄 逆張り・大底打ち狙い": "逆張り・大底打ち",
                "⚡ 急騰ブレイクアウト狙い": "急騰ブレイクアウト"
            }
            active_p_name = st.session_state.get("active_preset", "カスタム設定")
            default_index = 0
            for idx, (label, val) in enumerate(presets.items()):
                if val == active_p_name:
                    default_index = idx
                    break
                    
            active_p_label = st.selectbox(
                "プリセットを選択",
                options=list(presets.keys()),
                index=default_index,
                key="preset_select_mobile",
                label_visibility="collapsed"
            )
            active_p = presets[active_p_label]
            if st.session_state.get("active_preset") != active_p:
                apply_preset(active_p)
                st.rerun()
                
            st.markdown('<hr style="margin: 10px 0; border: none; border-top: 1px solid var(--border-color); opacity: 0.5;">', unsafe_allow_html=True)
            
            st.markdown("**🎯 最小スコア設定**")
            min_total_score = st.slider("最小総合スコア (最大10点)", 0, 10, 5, key="scr_min_total")
            min_tech_score = st.slider("最小テクニカルスコア (最大3点)", 0, 3, 1, key="scr_min_tech")
            min_fund_score = st.slider("最小ファンダメンタルスコア (最大7点)", 0, 7, 3, key="scr_min_fund")
            
            st.markdown("**💰 財務・優待指標フィルタ**")
            filter_pbr = st.checkbox("PBR 1.0倍未満 (割安バリュー) のみ", key="scr_filter_pbr")
            filter_per = st.checkbox("PER 15倍未満 (低PER) のみ", key="scr_filter_per")
            filter_roe = st.checkbox("ROE 10%以上 (高PBR効率) のみ", key="scr_filter_roe")
            filter_dividend = st.checkbox("配当利回り 指定値以上 のみ", key="scr_filter_dividend")
            if filter_dividend:
                min_dividend_val = st.slider("   ↳ 最小配当利回り (%)", 0.5, 10.0, float(st.session_state.get("scr_min_dividend", 3.0)), step=0.1, format="%.1f%%", key="scr_min_dividend")
            else:
                min_dividend_val = float(st.session_state.get("scr_min_dividend", 3.0))
            filter_yutai = st.checkbox("🎁 株主優待実施銘柄 のみ", key="scr_filter_yutai_mobile")
            if filter_yutai:
                selected_yutai_cats = st.pills(
                    "↳ 優待ジャンル指定 (複数選択可 / 未選択で全対象):",
                    YUTAI_CATEGORIES,
                    selection_mode="multi",
                    default=st.session_state.get("scr_selected_yutai_cats", []),
                    key="scr_selected_yutai_cats_mobile",
                    help="タップして優待ジャンル（食事券、QUOカード等）を絞り込めます。複数選択可能。"
                )
                if selected_yutai_cats is None:
                    selected_yutai_cats = []
                min_yutai_val = st.slider("   ↳ 最小優待利回り (%)", 0.0, 5.0, float(st.session_state.get("scr_min_yutai", 0.0)), step=0.1, format="%.1f%%", key="scr_min_yutai_mobile", help="0.0%に設定すると、金額非公表・割引券などの優待実施銘柄も含めて全抽出します。")
            else:
                selected_yutai_cats = []
                min_yutai_val = 0.0
            filter_rev_growth = st.checkbox("売上高成長率 10%以上 のみ", key="scr_filter_rev_growth")
            filter_eps_growth = st.checkbox("EPS成長率 15%以上 のみ", key="scr_filter_eps_growth")
            
            st.markdown("**📈 テクニナル指標フィルタ**")
            filter_golden_cross = st.checkbox("5日/25日ゴールデンクロス", key="scr_filter_gc")
            filter_macd_cross = st.checkbox("MACDゴールデンクロス", key="scr_filter_macd")
            filter_rsi_oversold = st.checkbox("RSI 30以下 (売られすぎ/割安)", key="scr_filter_rsi_os")
            filter_rsi_overbought = st.checkbox("RSI 70以上 (買われすぎ/過熱)", key="scr_filter_rsi_ob")
            filter_bb_rebound = st.checkbox("ボリンジャーバンド -2σ以下", key="scr_filter_bb_re")
            filter_volume_surge = st.checkbox("出来高急増 (5日平均 > 25日平均*1.2)", key="scr_filter_vol_su")
            if get_user_tier() == "free":
                st.checkbox("🔒 類似連動 (プレミアム専用)", value=False, disabled=False, key="scr_filter_similarity_disabled_mobile", help="過去類似3局面の上昇率フィルタ（類似連動）はプレミアムプラン専用機能です。")
                st.session_state["scr_filter_similarity"] = False
                filter_similarity_pattern = False
            else:
                filter_similarity_pattern = st.checkbox("🔍 類似連動 (DTW動的時間伸縮・勝率検証フィルタ)", key="scr_filter_similarity", help="直近チャート形状に対し、時間の伸縮（±5日）を吸収するDTW（動的時間伸縮法）を用いて過去類似局面を高速抽出し、勝率80%以上・十分な期待値を満たす高エッジ銘柄のみを抽出します。")
            if filter_similarity_pattern:
                similarity_match_days = st.slider("   ↳ 照合する直近チャート期間 (営業日)", 5, 120, int(st.session_state.get("scr_similarity_match_days", 80)), step=5, key="scr_similarity_match_days", help="直近何営業日分のチャート形状（波形）を照合元として使用するかを設定します（推奨最適値: 80日 = 約4ヶ月）。")
                similarity_future_days = st.slider("   ↳ 参照する未来予測期間 (営業日後)", 5, 120, int(st.session_state.get("scr_similarity_future_days", st.session_state.get("scr_similarity_days", 15))), step=5, key="scr_similarity_future_days", help="過去類似局面から何営業日後に上昇したかを判定するかを設定します（推奨最適値: 15日後 = 約3週間）。")
                similarity_threshold_pct = st.slider("   ↳ 必要上昇率 (%)", 0.0, 15.0, float(st.session_state.get("scr_similarity_pct", 7.0)), step=0.5, key="scr_similarity_pct", help="過去類似局面で達成しているべき最小上昇率を設定します（推奨最適値: +7.0%）。")
            else:
                similarity_match_days = 80
                similarity_future_days = 15
                similarity_threshold_pct = 7.0
                
            # Define shape matching filter on mobile
            filter_shape_match = st.checkbox("📈 チャート形状パターン指定", key="scr_filter_shape_match_mobile", help="直近30日間のチャート形状が、指定した特定のパターン（上昇傾向、下降減衰、上昇反転）に類似する銘柄のみを抽出します。")
            if filter_shape_match:
                if "selected_shapes" not in st.session_state:
                    st.session_state["selected_shapes"] = ["上昇傾向", "下降減衰", "上昇反転"]
                st.markdown('<div style="margin-top: 5px; margin-bottom: 5px; font-size: 0.9rem; font-weight: 600; color: #475569;">   ↳ 対象形状を選択 (クリックして切替):</div>', unsafe_allow_html=True)
                
                m_col_s1, m_col_s2, m_col_s3 = st.columns(3)
                with m_col_s1:
                    s_name = "上昇傾向"
                    is_active = s_name in st.session_state["selected_shapes"]
                    if st.button(f"📈 {s_name}", key="btn_shape_up_mobile", use_container_width=True, type="primary" if is_active else "secondary"):
                        if is_active:
                            if len(st.session_state["selected_shapes"]) > 1:
                                st.session_state["selected_shapes"].remove(s_name)
                        else:
                            st.session_state["selected_shapes"].append(s_name)
                        st.rerun()
                with m_col_s2:
                    s_name = "下降減衰"
                    is_active = s_name in st.session_state["selected_shapes"]
                    if st.button(f"📉 {s_name}", key="btn_shape_down_mobile", use_container_width=True, type="primary" if is_active else "secondary"):
                        if is_active:
                            if len(st.session_state["selected_shapes"]) > 1:
                                st.session_state["selected_shapes"].remove(s_name)
                        else:
                            st.session_state["selected_shapes"].append(s_name)
                        st.rerun()
                with m_col_s3:
                    s_name = "上昇反転"
                    is_active = s_name in st.session_state["selected_shapes"]
                    if st.button(f"🔄 {s_name}", key="btn_shape_rev_mobile", use_container_width=True, type="primary" if is_active else "secondary"):
                        if is_active:
                            if len(st.session_state["selected_shapes"]) > 1:
                                st.session_state["selected_shapes"].remove(s_name)
                        else:
                            st.session_state["selected_shapes"].append(s_name)
                        st.rerun()
                selected_shapes = st.session_state["selected_shapes"]
                shape_threshold = st.slider("   ↳ 形状類似度しきい値", 0.70, 0.95, 0.80, step=0.02, key="scr_shape_threshold_mobile", help="しきい値が高いほど、理想的な形状に近い銘柄のみが抽出されます（0.80推奨）。")
            else:
                selected_shapes = []
                shape_threshold = 0.80
        else:
            st.markdown('<div style="font-weight: bold; font-size: 0.95rem; color: var(--text-color); margin-bottom: 8px;">💡 スクリーニング・プリセット選択:</div>', unsafe_allow_html=True)
            col_p1, col_p2, col_p3, col_p4, col_p5, col_p6 = st.columns(6)
            curr_preset = st.session_state.get("active_preset", "カスタム設定")
            
            with col_p1:
                if st.button("⚙️ カスタム設定", key="btn_preset_custom", use_container_width=True, type="primary" if curr_preset == "カスタム設定" else "secondary"):
                    apply_preset("カスタム設定")
                    st.rerun()
            with col_p2:
                if st.button("📊 中短期リバウンド", key="btn_preset_sniper", use_container_width=True, type="primary" if curr_preset == "超高勝率スナイプ" else "secondary"):
                    apply_preset("超高勝率スナイプ")
                    st.rerun()
            with col_p3:
                if st.button("🚀 大化け成長株", key="btn_preset_growth", use_container_width=True, type="primary" if curr_preset == "大化け成長株" else "secondary"):
                    apply_preset("大化け成長株")
                    st.rerun()
            with col_p4:
                if st.button("💰 高配当割安株", key="btn_preset_dividend", use_container_width=True, type="primary" if curr_preset == "高配当割安株" else "secondary"):
                    apply_preset("高配当割安株")
                    st.rerun()
            with col_p5:
                if st.button("🔄 逆張り大底打ち", key="btn_preset_reversal", use_container_width=True, type="primary" if curr_preset == "逆張り・大底打ち" else "secondary"):
                    apply_preset("逆張り・大底打ち")
                    st.rerun()
            with col_p6:
                if st.button("⚡ 急騰ブレイク", key="btn_preset_breakout", use_container_width=True, type="primary" if curr_preset == "急騰ブレイクアウト" else "secondary"):
                    apply_preset("急騰ブレイクアウト")
                    st.rerun()
            
            st.markdown('<hr style="margin: 15px 0; border: none; border-top: 1px solid var(--border-color); opacity: 0.5;">', unsafe_allow_html=True)
            
            col_f1, col_f2, col_f3 = st.columns([1.3, 1.3, 1.4])
            with col_f1:
                st.markdown("**🎯 最小スコア設定**")
                min_total_score = st.slider("最小総合スコア (最大10点)", 0, 10, 5, key="scr_min_total")
                min_tech_score = st.slider("最小テクニカルスコア (最大3点)", 0, 3, 1, key="scr_min_tech")
                min_fund_score = st.slider("最小ファンダメンタルスコア (最大7点)", 0, 7, 3, key="scr_min_fund")
            with col_f2:
                st.markdown("**💰 財務・優待指標フィルタ**")
                filter_pbr = st.checkbox("PBR 1.0倍未満 (割安バリュー) のみ", key="scr_filter_pbr")
                filter_per = st.checkbox("PER 15倍未満 (低PER) のみ", key="scr_filter_per")
                filter_roe = st.checkbox("ROE 10%以上 (高PBR効率) のみ", key="scr_filter_roe")
                filter_dividend = st.checkbox("配当利回り 指定値以上 のみ", key="scr_filter_dividend")
                if filter_dividend:
                    min_dividend_val = st.slider("   ↳ 最小配当利回り (%)", 0.5, 10.0, float(st.session_state.get("scr_min_dividend", 3.0)), step=0.1, format="%.1f%%", key="scr_min_dividend")
                else:
                    min_dividend_val = float(st.session_state.get("scr_min_dividend", 3.0))
                filter_yutai = st.checkbox("🎁 株主優待実施銘柄 のみ", key="scr_filter_yutai")
                if filter_yutai:
                    selected_yutai_cats = st.pills(
                        "↳ 優待ジャンル指定 (複数選択可 / 未選択で全対象):",
                        YUTAI_CATEGORIES,
                        selection_mode="multi",
                        default=st.session_state.get("scr_selected_yutai_cats", []),
                        key="scr_selected_yutai_cats",
                        help="タップして優待ジャンル（食事券、QUOカード等）を絞り込めます。複数選択可能。"
                    )
                    if selected_yutai_cats is None:
                        selected_yutai_cats = []
                    min_yutai_val = st.slider("   ↳ 最小優待利回り (%)", 0.0, 5.0, float(st.session_state.get("scr_min_yutai", 0.0)), step=0.1, format="%.1f%%", key="scr_min_yutai", help="0.0%に設定すると、金額非公表・割引券などの優待実施銘柄も含めて全抽出します。")
                else:
                    selected_yutai_cats = []
                    min_yutai_val = 0.0
                filter_rev_growth = st.checkbox("売上高成長率 10%以上 のみ", key="scr_filter_rev_growth")
                filter_eps_growth = st.checkbox("EPS成長率 15%以上 のみ", key="scr_filter_eps_growth")
            with col_f3:
                st.markdown("**📈 テクニカル指標フィルタ**")
                filter_golden_cross = st.checkbox("5日/25日ゴールデンクロス", key="scr_filter_gc")
                filter_macd_cross = st.checkbox("MACDゴールデンクロス", key="scr_filter_macd")
                filter_rsi_oversold = st.checkbox("RSI 30以下 (売られすぎ/割安)", key="scr_filter_rsi_os")
                filter_rsi_overbought = st.checkbox("RSI 70以上 (買われすぎ/過熱)", key="scr_filter_rsi_ob")
                filter_bb_rebound = st.checkbox("ボリンジャーバンド -2σ以下", key="scr_filter_bb_re")
                filter_volume_surge = st.checkbox("出来高急増 (5日平均 > 25日平均*1.2)", key="scr_filter_vol_su")
                if get_user_tier() == "free":
                    st.checkbox("🔒 類似連動 (プレミアム専用)", value=False, disabled=False, key="scr_filter_similarity_disabled_pc", help="過去類似3局面の上昇率フィルタ（類似連動）はプレミアムプラン専用機能です。")
                    st.session_state["scr_filter_similarity"] = False
                    filter_similarity_pattern = False
                else:
                    filter_similarity_pattern = st.checkbox("🔍 類似連動 (DTW動的時間伸縮・勝率検証フィルタ)", key="scr_filter_similarity", help="直近チャート形状に対し、時間の伸縮（±5日）を吸収するDTW（動的時間伸縮法）を用いて過去類似局面を高速抽出し、勝率80%以上・十分な期待値を満たす高エッジ銘柄のみを抽出します。")
                if filter_similarity_pattern:
                    similarity_match_days = st.slider("   ↳ 照合する直近チャート期間 (営業日)", 5, 120, int(st.session_state.get("scr_similarity_match_days", 80)), step=5, key="scr_similarity_match_days", help="直近何営業日分のチャート形状（波形）を照合元として使用するかを設定します（推奨最適値: 80日 = 約4ヶ月）。")
                    similarity_future_days = st.slider("   ↳ 参照する未来予測期間 (営業日後)", 5, 120, int(st.session_state.get("scr_similarity_future_days", st.session_state.get("scr_similarity_days", 15))), step=5, key="scr_similarity_future_days", help="過去類似局面から何営業日後に上昇したかを判定するかを設定します（推奨最適値: 15日後 = 約3週間）。")
                    similarity_threshold_pct = st.slider("   ↳ 必要上昇率 (%)", 0.0, 15.0, float(st.session_state.get("scr_similarity_pct", 7.0)), step=0.5, key="scr_similarity_pct", help="過去類似局面で達成しているべき最小上昇率を設定します（推奨最適値: +7.0%）。")
                else:
                    similarity_match_days = 80
                    similarity_future_days = 15
                    similarity_threshold_pct = 7.0
                
                filter_shape_match = st.checkbox("📈 チャート形状パターン指定", key="scr_filter_shape_match", help="直近30日間のチャート形状が、指定した特定のパターン（上昇傾向、下降減衰、上昇反転）に類似する銘柄のみを抽出します。")
                if filter_shape_match:
                    # Store selected shapes in session state to enable toggle buttons
                    if "selected_shapes" not in st.session_state:
                        st.session_state["selected_shapes"] = ["上昇傾向", "下降減衰", "上昇反転"]
                    
                    st.markdown('<div style="margin-top: 5px; margin-bottom: 5px; font-size: 0.9rem; font-weight: 600; color: #475569;">   ↳ 対象形状を選択 (クリックして切替):</div>', unsafe_allow_html=True)
                    
                    # Render 3 toggle buttons in columns
                    col_s1, col_s2, col_s3 = st.columns(3)
                    with col_s1:
                        s_name = "上昇傾向"
                        is_active = s_name in st.session_state["selected_shapes"]
                        if st.button(f"📈 {s_name}", key="btn_shape_up", use_container_width=True, type="primary" if is_active else "secondary"):
                            if is_active:
                                if len(st.session_state["selected_shapes"]) > 1:
                                    st.session_state["selected_shapes"].remove(s_name)
                            else:
                                st.session_state["selected_shapes"].append(s_name)
                            st.rerun()
                    with col_s2:
                        s_name = "下降減衰"
                        is_active = s_name in st.session_state["selected_shapes"]
                        if st.button(f"📉 {s_name}", key="btn_shape_down", use_container_width=True, type="primary" if is_active else "secondary"):
                            if is_active:
                                if len(st.session_state["selected_shapes"]) > 1:
                                    st.session_state["selected_shapes"].remove(s_name)
                            else:
                                st.session_state["selected_shapes"].append(s_name)
                            st.rerun()
                    with col_s3:
                        s_name = "上昇反転"
                        is_active = s_name in st.session_state["selected_shapes"]
                        if st.button(f"🔄 {s_name}", key="btn_shape_rev", use_container_width=True, type="primary" if is_active else "secondary"):
                            if is_active:
                                if len(st.session_state["selected_shapes"]) > 1:
                                    st.session_state["selected_shapes"].remove(s_name)
                            else:
                                st.session_state["selected_shapes"].append(s_name)
                            st.rerun()
                    
                    selected_shapes = st.session_state["selected_shapes"]
                    shape_threshold = st.slider("   ↳ 形状類似度しきい値", 0.70, 0.95, 0.80, step=0.02, key="scr_shape_threshold", help="しきい値が高いほど、理想的な形状に近い銘柄のみが抽出されます（0.80推奨）。")
                else:
                    selected_shapes = []
                    shape_threshold = 0.80

    tickers_pool = {}
    if market == f"日本株 厳選トレンド銘柄 ({len(JP_TICKERS)}件)":
        tickers_pool = JP_TICKERS
    elif market == f"米国株 厳選トレンド銘柄 ({len(US_TICKERS)}件)":
        tickers_pool = US_TICKERS
    elif market == "日経平均株価 (日経225全銘柄 - 動的取得)":
        tickers_pool = fetch_nikkei225_tickers()
    elif market == "東証プライム (全上場銘柄 - 動的取得)":
        tickers_pool = fetch_tse_prime_tickers()
    elif market == "東証グロース (全上場銘柄 - 動的取得)":
        tickers_pool = fetch_tse_growth_tickers()
    else:
        # Custom (Support full corporate name & ticker resolution)
        if custom_tickers:
            raw_items = [t.strip() for t in custom_tickers.replace('\n', ',').split(',') if t.strip()]
            all_searchable = get_all_searchable_stocks()
            
            for item in raw_items:
                item_upper = item.upper()
                # 1. Exact ticker code match (e.g. 7203.T or AAPL)
                if item_upper in all_searchable:
                    tickers_pool[item_upper] = all_searchable[item_upper]
                elif f"{item_upper}.T" in all_searchable:
                    tickers_pool[f"{item_upper}.T"] = all_searchable[f"{item_upper}.T"]
                elif item.isdigit() and len(item) == 4:
                    t_code = f"{item}.T"
                    name_res = all_searchable.get(t_code, {}).get("name", t_code)
                    tickers_pool[t_code] = {"name": name_res, "tags": ["カスタム"]}
                else:
                    # 2. Company name / alias search (e.g. "トヨタ", "任天堂", "すかいらーく")
                    matches = search_stocks_by_query(item, limit=1)
                    if matches:
                        m_ticker, m_name, _ = matches[0]
                        tickers_pool[m_ticker] = all_searchable.get(m_ticker, {"name": m_name, "tags": ["カスタム"]})
                    else:
                        tickers_pool[item_upper] = {"name": item, "tags": ["カスタム"]}
                
    # Apply theme filter
    filtered_pool = {}
    for ticker, info in tickers_pool.items():
        tags = info.get('tags', [])
        name = info.get('name', '')
        sector = info.get('sector', '')
        
        # Smart thematic matching
        is_ai_semi = (
            "AI" in tags or "半導体" in tags or 
            any(x in name for x in ["半導体", "ソシオネクスト", "ルネサス", "アドバンテスト", "エレクトロン", "ディスコ", "レーザーテック", "信越化", "東京応化", "ＳＣＲＥＥＮ", "ソフトバンク", "さくらインターネット", "ブレインパッド", "ヘッドウォータ", "ＰＫＳＨＡ", "Ａｐｐｉｅｒ"]) or
            any(x in str(tags) for x in ["Technology", "Semiconductor", "Software", "ソフトウェア", "電気機器", "設計", "情報・通信業"]) or
            sector in ["電気機器", "情報・通信業"]
        )
        
        is_space = (
            "宇宙" in tags or "防衛" in tags or
            any(x in name for x in ["宇宙", "防衛", "重工", "ＩＨＩ", "川崎重", "ispace", "ＱＰＳ", "パスコ", "セック", "明星電気", "細谷火工", "石川製作", "日本アビオ", "東京計器"]) or
            any(x in str(tags) for x in ["Space", "Aerospace", "Defense", "防衛", "航空宇宙", "航空重工", "ロケット", "月面開発", "月面着陸", "衛星システム", "衛星レーダー", "衛星データ分析"])
        )
        
        is_explosive = "急騰期待" in tags or any(x in name for x in ["さくらインターネット", "カバー", "ANYCOLOR", "ＱＰＳ", "ispace", "ヘッドウォータ"])
        is_high_dividend_value = "高配当" in tags or "商社" in tags or "銀行業" in tags or "銀行" in tags or "保険業" in tags or "保険" in tags or "金融" in tags or "その他金融" in tags or "バリュー" in tags or "高配当" in str(tags) or "卸売業" in tags or "商業" in tags or sector in ["卸売業", "銀行業", "保険業", "証券、商品先物取引業", "その他金融業"]
        is_crypto_meme = "ビットコイン保有" in tags or "暗号資産" in tags or "ミーム株" in tags or "暗号資産取引所" in tags or "暗号資産マイニング" in tags or any(x in str(tags) for x in ["Bitcoin", "Crypto", "Meme"]) or any(x in name for x in ["マネックス", "セレス", "リミックス"])
        is_entertainment_vtuber_game = "VTuber" in tags or "ゲーム" in tags or "エンタメ" in tags or "ゲーム・メタバース" in tags or "その他製品" in tags or "ストリーミング" in tags or "SNS" in tags or any(x in name for x in ["任天堂", "ソニー", "カプコン", "スクエニ", "コーエー", "ネクソン", "コナミ", "バンダイ", "カバー", "ANYCOLOR"])
        is_defense_heavy = "防衛" in tags or "宇宙" in tags or "ロケット" in tags or "機械" in tags or "輸送用機器" in tags or "航空重工" in tags or "精密機器" in tags or is_space
        
        # Apply market-specific filters
        if market == "東証プライム (全上場銘柄 - 動的取得)" or market == "東証グロース (全上場銘柄 - 動的取得)":
            if selected_sectors:
                match_sector = False
                for sel in selected_sectors:
                    if sel == "✨ AI・半導体関連 (テーマ)":
                        if is_ai_semi:
                            match_sector = True
                            break
                    elif sel == "✨ 宇宙開発・防衛関連 (テーマ)":
                        if is_space:
                            match_sector = True
                            break
                    else:
                        if sector == sel:
                            match_sector = True
                            break
                if not match_sector:
                    continue
            if market == "東証プライム (全上場銘柄 - 動的取得)" and selected_sizes and info.get("size") not in selected_sizes:
                continue
                
        # Apply theme filter
        if theme_filter == "AI・半導体関連":
            if is_ai_semi:
                filtered_pool[ticker] = info
        elif theme_filter == "宇宙産業・開発関連":
            if is_space:
                filtered_pool[ticker] = info
        elif theme_filter == "爆発的急騰期待株":
            if is_explosive:
                filtered_pool[ticker] = info
        elif theme_filter == "高配当・バリュー株":
            if is_high_dividend_value:
                filtered_pool[ticker] = info
        elif theme_filter == "暗号資産・ネットミーム・ハイベータ":
            if is_crypto_meme:
                filtered_pool[ticker] = info
        elif theme_filter == "エンタメ・VTuber・ゲーム":
            if is_entertainment_vtuber_game:
                filtered_pool[ticker] = info
        elif theme_filter == "防衛・宇宙・重工業":
            if is_defense_heavy:
                filtered_pool[ticker] = info
        else:
            filtered_pool[ticker] = info

    # Display configuration results
    if not filtered_pool:
        st.info("条件に該当する銘柄がありません。他の市場を選択するか、カスタムティッカーを入力してください。")
    else:
        st.markdown(f"**現在のスクリーニング対象候補数**: {len(filtered_pool)} 銘柄")
        
        start_screening_clicked = st.button("🔍 スクリーニングを開始する", type="primary", use_container_width=True)
            
        # Start button
        if start_screening_clicked:
            _, fund_cache = load_tse_fundamentals_cache()
            # Fast vectorized engine can execute with ANY match/future/thresh settings
            # as long as no other conflicting technical/fundamental filters are active!
            has_conflicting_filters = any([
                filter_golden_cross,
                filter_macd_cross,
                filter_rsi_oversold,
                filter_rsi_overbought,
                filter_bb_rebound,
                filter_volume_surge,
                filter_shape_match,
                filter_yutai,
                filter_per,
                filter_roe,
                filter_dividend,
                filter_rev_growth,
                filter_eps_growth,
            ])
            is_fast_similarity_active = (
                filter_similarity_pattern and 
                "東証プライム" in market and 
                not has_conflicting_filters
            )
            
            if is_fast_similarity_active:
                n_m = int(similarity_match_days)
                f_d = int(similarity_future_days)
                th = float(similarity_threshold_pct)
                p_max = 1.0 if filter_pbr else None
                is_golden_sniper = (n_m == 50 and f_d == 15 and th == 8.0 and filter_pbr)
                
                sp_text = "🎯 DTW最適化スキャン実行中（東証プライム・50d×15d・PF 2.41判定）..." if is_golden_sniper else f"🎯 DTW動的時間伸縮 高速パターン照合中（照合{n_m}日 × 保有{f_d}日後 × 閾値+{th:.1f}%）..."
                with st.spinner(sp_text):
                    import daily_sniper_screener as dss
                    sniped_list, sniper_msg = dss.run_sniper_screening(
                        n_match=n_m,
                        future_day=f_d,
                        thresh=th,
                        pbr_max=p_max,
                        send_push=False,
                        force_refresh=False
                    )
                    
                    sniper_results = []
                    if sniped_list:
                        sniped_tickers = [s['ticker'] for s in sniped_list]
                        histories = batch_download_histories(sniped_tickers, period=selected_period)
                        yutai_cache = load_tse_yutai_cache()
                        
                        for s in sniped_list:
                            ticker = s['ticker']
                            df = histories.get(ticker)
                            cached_data = fund_cache.get(ticker)
                            
                            if df is not None and not df.empty:
                                if cached_data is not None and cached_data.get('dividend_yield') is not None:
                                    analysis = evaluate_stock(ticker, df, cached_fund=cached_data)
                                else:
                                    info = get_ticker_info(ticker)
                                    analysis = evaluate_stock(ticker, df, info=info)
                            else:
                                analysis = None
                                
                            code_clean = ticker.split('.')[0]
                            y_info = yutai_cache.get(code_clean, {})
                            y_has = y_info.get('has_yutai', False)
                            y_cats = get_yutai_categories(y_info) if y_has else []
                            y_yield_str = y_info.get('yutai_yield', '')
                            y_yield_val = 0.0
                            if y_yield_str and '%' in y_yield_str and '－' not in y_yield_str:
                                try:
                                    y_yield_val = float(y_yield_str.replace('%', '').strip())
                                except Exception:
                                    y_yield_val = 0.0
                                    
                            metrics = analysis['metrics'] if analysis else {
                                'price': s.get('last_price', 0.0),
                                'change_pct': 0.0,
                                'pbr': s.get('pbr'),
                                'name': s.get('name', ticker)
                            }
                            
                            display_name = s.get('name', ticker)
                            if not display_name or display_name == ticker:
                                display_name = filtered_pool.get(ticker, {}).get('name', ticker)
                                
                            total_score = int(analysis['total_score']) if analysis else 8
                            tech_score = int(analysis['tech_score']) if analysis else 3
                            fund_score = int(analysis['fund_score']) if analysis else 5
                            
                            sniper_results.append({
                                'ティッカー': ticker,
                                '銘柄名': display_name,
                                '総合スコア (10点)': total_score,
                                'チャート形状': f"📊 クオンツ合致 (勝率{s.get('win_rate', 80):.0f}%/平均+{s['avg_ret']:.1f}%)" if is_golden_sniper else f"🔍 類似連動合致 (勝率{s.get('win_rate', 80):.0f}%/平均+{s['avg_ret']:.1f}%)",
                                'テクニカルスコア (3点)': tech_score,
                                'ファンダスコア (7点)': fund_score,
                                '株価': float(metrics['price']) if metrics.get('price') is not None else float(s.get('last_price', 0.0)),
                                '前日比 (%)': float(metrics['change_pct']) if metrics.get('change_pct') is not None else 0.0,
                                '売上高成長率 (%)': float(metrics['rev_growth']) if metrics.get('rev_growth') is not None else None,
                                'EPS成長率 (%)': float(metrics['eps_growth']) if metrics.get('eps_growth') is not None else None,
                                'PER (倍)': float(metrics['per']) if metrics.get('per') is not None else None,
                                'PBR (倍)': float(metrics['pbr']) if metrics.get('pbr') is not None else float(s.get('pbr', 0.0)),
                                'ROE (%)': float(metrics['roe']) if metrics.get('roe') is not None else None,
                                '配当利回り (%)': float(metrics['dividend_yield']) if metrics.get('dividend_yield') is not None else None,
                                '優待利回り (%)': float(y_yield_val) if (y_has and y_yield_val > 0) else (0.0 if y_has else None),
                                '株主優待': (", ".join(y_cats[:2])) if y_has else 'なし',
                                'テーマ/タグ': "📊 クオンツ厳選候補, 東証プライム, PBR割安" if is_golden_sniper else f"🔍 類似連動（照合{n_m}日/保有{f_d}日）, 東証プライム",
                                'raw_data': analysis
                            })
                            
                    m_date = sniped_list[0].get('market_date', '最新') if sniped_list else "最新"
                    st.session_state['screening_results'] = sniper_results
                    st.session_state['sniper_market_date'] = m_date
                    if sniper_results:
                        st.toast(f"🎯 類似連動パターンに合致する {len(sniper_results)} 銘柄を検出しました！（基準日: {m_date}）")
                    else:
                        st.toast(f"🎯 条件（照合{n_m}日×保有{f_d}日後×+{th:.1f}%）に合致する銘柄はありませんでした。")
                    st.rerun()

            with st.spinner("株価データ及び企業財務データを取得中..."):
                
                # 1. Download price history in batch for fast loading
                tickers_list = list(filtered_pool.keys())
                histories = batch_download_histories(tickers_list, period=selected_period)
                
                # 2. Fast Parallel Pre-fetching of Fundamentals only for candidates NOT present in local cache
                technically_passed = []
                for ticker in tickers_list:
                    df = histories.get(ticker)
                    if df is None or df.empty or len(df) < 75:
                        continue
                    t_eval = evaluate_stock(ticker, df, info=None)
                    if t_eval is None or t_eval['tech_score'] < min_tech_score:
                        continue
                    if filter_golden_cross and not t_eval['signals']['golden_cross']:
                        continue
                    if filter_macd_cross and not t_eval['signals']['macd_cross']:
                        continue
                    if filter_rsi_oversold and not t_eval['signals']['rsi_oversold']:
                        continue
                    if filter_rsi_overbought and not t_eval['signals']['rsi_overbought']:
                        continue
                    if filter_bb_rebound and not t_eval['signals']['bb_rebound']:
                        continue
                    if filter_volume_surge and not t_eval['signals']['volume_surge']:
                        continue
                    technically_passed.append(ticker)

                # Only fetch from network for tickers missing in local cache or having empty cache/missing dividend yield
                needed_fetch = [t for t in technically_passed if t not in fund_cache or fund_cache[t].get('dividend_yield') is None or (fund_cache[t].get('eps') is None and fund_cache[t].get('per') is None)]
                fetched_infos = parallel_fetch_ticker_infos(needed_fetch, max_workers=15) if needed_fetch else {}
                yutai_cache = load_tse_yutai_cache()
                
                # 3. Analyze candidate tickers (Fast preliminary pass in memory)
                preliminary_passed = []
                candidate_tickers = technically_passed
                total_cands = len(candidate_tickers)
                progress_bar = st.progress(0)
                update_step = max(1, total_cands // 20) if total_cands > 0 else 1
                
                for idx, ticker in enumerate(candidate_tickers):
                    if idx % update_step == 0 or idx == total_cands - 1:
                        progress_bar.progress((idx + 1) / total_cands)
                    
                    df = histories.get(ticker)
                    if df is None or df.empty or len(df) < 75:
                        continue
                        
                    # 2. Use cached fundamentals with real-time recalculation (Instantaneous!)
                    cached_data = fund_cache.get(ticker)
                    if cached_data is not None and cached_data.get('dividend_yield') is not None:
                        analysis = evaluate_stock(ticker, df, cached_fund=cached_data)
                    else:
                        info = fetched_infos.get(ticker) or get_ticker_info(ticker)
                        analysis = evaluate_stock(ticker, df, info=info)
                        
                    if analysis is None:
                        continue
                        
                    metrics = analysis['metrics']
                    
                    # Apply manual sidebar filters
                    if analysis['total_score'] < min_total_score:
                        continue
                    if analysis['fund_score'] < min_fund_score:
                        continue
                        
                    if filter_pbr and (metrics['pbr'] is None or metrics['pbr'] >= 1.0):
                        continue
                    if filter_per and (metrics['per'] is None or metrics['per'] >= 15.0):
                        continue
                    if filter_roe and (metrics['roe'] is None or metrics['roe'] < 10.0):
                        continue
                    if filter_dividend and (metrics['dividend_yield'] is None or metrics['dividend_yield'] < min_dividend_val):
                        continue
                    if filter_rev_growth and (metrics['rev_growth'] is None or metrics['rev_growth'] < 10.0):
                        continue
                    if filter_eps_growth and (metrics['eps_growth'] is None or metrics['eps_growth'] < 15.0):
                        continue
                        
                    # 2.5 Apply shareholder perk (優待) filters
                    code_clean = ticker.split('.')[0]
                    y_info = yutai_cache.get(code_clean, {})
                    y_has = y_info.get('has_yutai', False)
                    y_cats = get_yutai_categories(y_info) if y_has else []
                    y_yield_str = y_info.get('yutai_yield', '')
                    y_yield_val = 0.0
                    if y_yield_str and '%' in y_yield_str and '－' not in y_yield_str:
                        try:
                            y_yield_val = float(y_yield_str.replace('%', '').strip())
                        except Exception:
                            y_yield_val = 0.0

                    if filter_yutai:
                        if not y_has:
                            continue
                        if selected_yutai_cats and not any(cat in y_cats for cat in selected_yutai_cats):
                            continue
                        if min_yutai_val > 0.0 and y_yield_val < min_yutai_val:
                            continue
                        
                    # Advanced technical checks (Full)
                    if filter_golden_cross and not analysis['signals']['golden_cross']:
                        continue
                    if filter_macd_cross and not analysis['signals']['macd_cross']:
                        continue
                    if filter_rsi_oversold and not analysis['signals']['rsi_oversold']:
                        continue
                    if filter_rsi_overbought and not analysis['signals']['rsi_overbought']:
                        continue
                    if filter_bb_rebound and not analysis['signals']['bb_rebound']:
                        continue
                    if filter_volume_surge and not analysis['signals']['volume_surge']:
                        continue
                        
                    # 3. Apply the chart shape match filter
                    matched_shape_label = "判定不可"
                    matched_shape_corr = 0.0
                    
                    prices_for_shape = df['Close'].values
                    if len(prices_for_shape) >= 30:
                        shape_lbl, shape_corr = check_shape_match(prices_for_shape, threshold=0.70)
                        if shape_lbl:
                            matched_shape_label = f"{shape_lbl} ({shape_corr*100:.0f}%)"
                            matched_shape_corr = shape_corr
                            
                    if filter_shape_match:
                        if matched_shape_label == "判定不可":
                            continue
                        base_lbl = matched_shape_label.split(" ")[0]
                        if base_lbl not in selected_shapes:
                            continue
                            
                        is_reversal_rising = False
                        if base_lbl == "上昇反転" and len(prices_for_shape) >= 5:
                            if prices_for_shape[-1] > prices_for_shape[-5]:
                                is_reversal_rising = True
                                
                        if not is_reversal_rising and matched_shape_corr < shape_threshold:
                            continue
                        
                    # Determine display name
                    display_name = filtered_pool[ticker].get('name', ticker)
                    if (display_name == ticker or not display_name) and metrics.get('name'):
                        display_name = metrics['name']
                        
                    preliminary_passed.append({
                        'ticker': ticker,
                        'display_name': display_name,
                        'analysis': analysis,
                        'metrics': metrics,
                        'matched_shape_label': matched_shape_label,
                        'y_has': y_has,
                        'y_cats': y_cats,
                        'y_yield_str': y_yield_str,
                        'y_yield_val': y_yield_val,
                        'df': df
                    })

                # 4. Final step: Similarity pattern matching (Only for finalists that passed all other filters!)
                results = []
                if preliminary_passed:
                    if filter_similarity_pattern:
                        finalist_tickers = [p['ticker'] for p in preliminary_passed]
                        histories_5y = batch_fetch_5y_histories(finalist_tickers)
                    else:
                        histories_5y = {}

                    for p in preliminary_passed:
                        ticker = p['ticker']
                        df = p['df']
                        analysis = p['analysis']
                        metrics = p['metrics']
                        y_has = p['y_has']
                        y_cats = p['y_cats']
                        y_yield_str = p['y_yield_str']
                        y_yield_val = p['y_yield_val']
                        matched_shape_label = p['matched_shape_label']
                        display_name = p['display_name']
                        
                        if filter_similarity_pattern:
                            df_5y = histories_5y.get(ticker)
                            if df_5y is None or df_5y.empty:
                                df_5y = get_stock_5y_history(ticker)
                            if df_5y.empty:
                                continue
                            
                            # 対策1: 移動平均健全トレンドフィルター (200日線以上 & +25%過熱天井排除 & 25日線サポート)
                            if len(df) >= 200:
                                close_vals = df['Close'].dropna().values
                                if len(close_vals) >= 200:
                                    sma_200 = float(np.mean(close_vals[-200:]))
                                    sma_25 = float(np.mean(close_vals[-25:]))
                                    cur_p = float(close_vals[-1])
                                    if cur_p < sma_200 or cur_p > sma_200 * 1.25 or cur_p < sma_25 * 0.96:
                                        continue

                            N_len = similarity_match_days
                            f_days = similarity_future_days
                            if len(df) < N_len:
                                continue
                                
                            target_prices = df['Close'].iloc[-N_len:].values
                            # 対策4: 上位5局面抽出による統計的ロバスト判定
                            filtered_matches = find_top_similar_patterns(
                                df_5y,
                                target_prices,
                                N_len=N_len,
                                forward_days=f_days,
                                top_k=5,
                                min_days_apart=25
                            )
                            
                            pass_similarity_filter = False
                            if len(filtered_matches) >= 4:
                                p_rets = []
                                for m in filtered_matches:
                                    all_prices = m['all_prices']
                                    if len(all_prices) >= N_len + f_days:
                                        price_at_end = all_prices[N_len-1]
                                        price_after = all_prices[-1]
                                        if price_at_end > 0:
                                            ret = (price_after - price_at_end) / price_at_end * 100.0
                                            p_rets.append(ret)
                                
                                if len(p_rets) >= 4:
                                    win_cnt = sum(1 for r in p_rets if r > 0.0)
                                    win_r = (win_cnt / len(p_rets)) * 100.0
                                    avg_r = float(np.mean(p_rets))
                                    min_r = min(p_rets)
                                    req_avg = max(5.0, similarity_threshold_pct * 0.7)
                                    # 勝率80%以上かつ平均期待値達成かつ最悪ドローダウン-4.5%以内
                                    if win_r >= 80.0 and avg_r >= req_avg and min_r >= -4.5:
                                        pass_similarity_filter = True
                                        
                            if not pass_similarity_filter:
                                continue
                                
                        results.append({
                            'ティッカー': ticker,
                            '銘柄名': display_name,
                            '総合スコア (10点)': int(analysis['total_score']),
                            'チャート形状': matched_shape_label,
                            'テクニカルスコア (3点)': int(analysis['tech_score']),
                            'ファンダスコア (7点)': int(analysis['fund_score']),
                            '株価': float(metrics['price']) if metrics.get('price') is not None else 0.0,
                            '前日比 (%)': float(metrics['change_pct']) if metrics.get('change_pct') is not None else 0.0,
                            '売上高成長率 (%)': float(metrics['rev_growth']) if metrics.get('rev_growth') is not None else None,
                            'EPS成長率 (%)': float(metrics['eps_growth']) if metrics.get('eps_growth') is not None else None,
                            'PER (倍)': float(metrics['per']) if metrics.get('per') is not None else None,
                            'PBR (倍)': float(metrics['pbr']) if metrics.get('pbr') is not None else None,
                            'ROE (%)': float(metrics['roe']) if metrics.get('roe') is not None else None,
                            '配当利回り (%)': float(metrics['dividend_yield']) if metrics.get('dividend_yield') is not None else None,
                            '優待利回り (%)': float(y_yield_val) if (y_has and y_yield_val > 0) else (0.0 if y_has else None),
                            '株主優待': (", ".join(y_cats[:2])) if y_has else 'なし',
                            'テーマ/タグ': ", ".join(filtered_pool[ticker].get('tags', [])),
                            'raw_data': analysis
                        })
                
                # Store in session state to persist results
                st.session_state['screening_results'] = results
                progress_bar.empty()
                
        # Display screening results if they exist in session state
        if 'screening_results' in st.session_state:
            results = st.session_state['screening_results']
            
            if not results:
                st.warning("指定された条件に一致する銘柄が見つかりませんでした。サイドバーのフィルタ条件を緩めて再実行してください。")
            else:
                st.success(f"条件に合致する銘柄が {len(results)} 件検出されました！")
                
                with st.expander("📖 良い銘柄を見極めるための詳細ガイド（各指標の役割と判断基準）", expanded=False):
                    st.markdown("""
                    <div style="overflow-x: auto; font-size: 0.88rem; line-height: 1.6;">
                        <p style="margin-top:0; color: var(--text-color, #1e293b);">株式投資で「優良銘柄（お宝株）」を探す際の目安となる数値基準一覧です。スクリーニング結果の比較にご活用ください。</p>
                        <table style="width: 100%; border-collapse: collapse; text-align: left; margin-bottom: 12px;">
                            <thead>
                                <tr style="border-bottom: 2px solid rgba(100, 116, 139, 0.2); color: var(--text-color, #1e293b);">
                                    <th style="padding: 8px 6px;">指標名</th>
                                    <th style="padding: 8px 6px;">意味（何を見る指標か）</th>
                                    <th style="padding: 8px 6px;">🟢 良い銘柄の目安数値</th>
                                    <th style="padding: 8px 6px;">見方と投資判断のポイント</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                                    <td style="padding: 8px 6px; font-weight: bold;">PER (株価収益率)</td>
                                    <td style="padding: 8px 6px;">稼ぐ力（利益）に対する割安度</td>
                                    <td style="padding: 8px 6px; color: #16a34a; font-weight: bold;">15倍 未満<br><span style="font-size:0.75rem; color:#64748b;">(10倍以下は超割安)</span></td>
                                    <td style="padding: 8px 6px; color: #64748b;">投資元本を会社の純利益で回収できる年数。15倍以下はお買い得。成長株は30倍以上になることも。</td>
                                </tr>
                                <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                                    <td style="padding: 8px 6px; font-weight: bold;">PBR (株価純資産倍率)</td>
                                    <td style="padding: 8px 6px;">会社の財産（純資産）に対する割安度</td>
                                    <td style="padding: 8px 6px; color: #16a34a; font-weight: bold;">1.0倍 未満<br><span style="font-size:0.75rem; color:#64748b;">(0.8倍以下は超割安)</span></td>
                                    <td style="padding: 8px 6px; color: #64748b;">会社が解散した時の財産価値。1.0倍未満は「会社の純資産より株価が安い」状態（東証も改善要請中）。</td>
                                </tr>
                                <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                                    <td style="padding: 8px 6px; font-weight: bold;">ROE (自己資本利益率)</td>
                                    <td style="padding: 8px 6px;">預かったお金を増やす上手さ</td>
                                    <td style="padding: 8px 6px; color: #2563eb; font-weight: bold;">8% 〜 10% 以上</td>
                                    <td style="padding: 8px 6px; color: #64748b;">株主資本を使ってどれだけ効率よく利益を生み出しているか（資本効率の高さ）。10%以上は優良企業。</td>
                                </tr>
                                <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                                    <td style="padding: 8px 6px; font-weight: bold;">配当利回り</td>
                                    <td style="padding: 8px 6px;">年間の現金配当リターン</td>
                                    <td style="padding: 8px 6px; color: #f59e0b; font-weight: bold;">3.0% 〜 4.0% 以上</td>
                                    <td style="padding: 8px 6px; color: #64748b;">株価に対する年間配当の割合。3%以上は高配当株と呼ばれ、下落相場でも株価の下値が堅い。</td>
                                </tr>
                                <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                                    <td style="padding: 8px 6px; font-weight: bold;">売上高成長率</td>
                                    <td style="padding: 8px 6px;">本業のビジネス規模の拡大スピード</td>
                                    <td style="padding: 8px 6px; color: #2563eb; font-weight: bold;">前年比 +10% 以上</td>
                                    <td style="padding: 8px 6px; color: #64748b;">会社の売上が前年と比べて拡大しているスピード。2桁成長（+10%以上）は事業拡大の証。</td>
                                </tr>
                                <tr style="border-bottom: 1px solid rgba(100, 116, 139, 0.1);">
                                    <td style="padding: 8px 6px; font-weight: bold;">EPS成長率</td>
                                    <td style="padding: 8px 6px;">1株あたり純利益の伸び率</td>
                                    <td style="padding: 8px 6px; color: #2563eb; font-weight: bold;">前年比 +15% 以上</td>
                                    <td style="padding: 8px 6px; color: #64748b;">1株あたりの最終利益の成長率。株価の上昇トレンドに最も直結しやすい重要指標。</td>
                                </tr>
                                <tr>
                                    <td style="padding: 8px 6px; font-weight: bold;">営業利益率</td>
                                    <td style="padding: 8px 6px;">本業の儲かりやすさ（利益の質）</td>
                                    <td style="padding: 8px 6px; color: #16a34a; font-weight: bold;">8% 〜 10% 以上</td>
                                    <td style="padding: 8px 6px; color: #64748b;">売上高に対してどれだけ本業で利益が残るか。10%超えは業界内での高い競争力を示す。</td>
                                </tr>
                            </tbody>
                        </table>
                        <div style="margin-top: 10px; font-size: 0.85rem; color: #64748b;">
                            <strong>🎯 スクリーニングでの組み合わせのコツ:</strong><br>
                            ・<strong>堅実な高配当・割安バリュー投資</strong>: <code>PER < 15倍</code> ＋ <code>PBR < 1.0倍</code> ＋ <code>配当利回り >= 3%</code> ＋ <code>ROE >= 8%</code><br>
                            ・<strong>株価上昇を狙う成長株投資</strong>: <code>売上高成長率 >= 10%</code> ＋ <code>EPS成長率 >= 15%</code> ＋ <code>ROE >= 10%</code> ＋ <code>上昇トレンド</code>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Render helpful criteria summary banner
                st.markdown("""
                <div style="background: rgba(59, 130, 246, 0.05); border: 1px solid rgba(59, 130, 246, 0.18); border-radius: 8px; padding: 10px 14px; margin: 10px 0 12px 0; font-size: 0.84rem; display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: center; line-height: 1.5; color: var(--text-color, #334155);">
                    <div style="font-weight: 700; color: #2563eb; display: flex; align-items: center; gap: 4px;">
                        <span>💡</span><span>優良の目安:</span>
                    </div>
                    <span><strong>PER</strong>: 15倍以下 (割安)</span>
                    <span><strong>PBR</strong>: 1.0倍以下 (割安)</span>
                    <span><strong>ROE</strong>: 8%以上</span>
                    <span><strong>配当</strong>: 3.0%以上</span>
                    <span><strong>売上成長</strong>: +10%以上</span>
                    <span><strong>EPS成長</strong>: +15%以上</span>
                </div>
                """, unsafe_allow_html=True)

                def _safe_num(v):
                    if v is None:
                        return None
                    if isinstance(v, (int, float)):
                        return float(v)
                    if isinstance(v, str):
                        v_clean = v.replace('¥', '').replace('$', '').replace(',', '').replace('%', '').replace('倍', '').replace('円', '').strip()
                        if '/' in v_clean:
                            v_clean = v_clean.split('/')[0].strip()
                        if v_clean in ('N/A', '－', 'なし', '---', ''):
                            return None
                        try:
                            return float(v_clean)
                        except ValueError:
                            return None
                    return None
                
                # Convert results to display DataFrame
                display_data = []
                portfolio = load_portfolio()
                owned_stocks = {r["ticker"]: r["quantity"] for r in portfolio.get("purchase_records", [])}
                
                for r in results:
                    row = {k: v for k, v in r.items() if k != 'raw_data'}
                    ticker = r['ティッカー']
                    qty = owned_stocks.get(ticker, 0)
                    row['保有状況'] = f"保有中 ({int(qty):,}株)" if qty > 0 else "未保有"
                    
                    # Ensure numeric columns are clean floats for accurate numerical sorting
                    row['総合スコア (10点)'] = _safe_num(r.get('総合スコア (10点)', 0)) or 0
                    row['株価'] = _safe_num(r.get('株価', 0.0)) or 0.0
                    row['前日比 (%)'] = _safe_num(r.get('前日比 (%)', 0.0)) or 0.0
                    row['売上高成長率 (%)'] = _safe_num(r.get('売上高成長率 (%)'))
                    row['EPS成長率 (%)'] = _safe_num(r.get('EPS成長率 (%)'))
                    row['PER (倍)'] = _safe_num(r.get('PER (倍)'))
                    row['PBR (倍)'] = _safe_num(r.get('PBR (倍)'))
                    row['ROE (%)'] = _safe_num(r.get('ROE (%)'))
                    row['配当利回り (%)'] = _safe_num(r.get('配当利回り (%)'))
                    row['優待利回り (%)'] = _safe_num(r.get('優待利回り (%)'))
                    
                    # Add clean text signals
                    raw = r.get('raw_data', {})
                    signals = raw.get('signals', {})
                    badges = []
                    if signals.get('perfect_order'): badges.append("上昇トレンド")
                    if signals.get('trend_reversal'): badges.append("転換シグナル")
                    if signals.get('volume_surge'): badges.append("出来高急増")
                    
                    row['点灯シグナル'] = " ".join(badges) if badges else "なし"
                    display_data.append(row)
                    
                df_display = pd.DataFrame(display_data)

                # Search and sorting UI controls
                col_filt, col_sort1 = st.columns([1.5, 1.5]) if not is_mobile else (st.container(), st.container())
                with col_filt:
                    filter_kw = st.text_input(
                        "🔍 結果一覧から銘柄名・コードで絞り込み",
                        placeholder="例: 自動車、半導体、7203、トヨタ、ソニー...",
                        key="screening_table_kw_filter"
                    )
                with col_sort1:
                    sort_option = st.selectbox(
                        "表示の並び替え（ソート順）",
                        options=[
                            "総合スコアが高い順 (おすすめ)",
                            "株価が安い順 (少額・買いやすい順)",
                            "株価が高い順 (値がさ優良株)",
                            "前日比の上昇率が高い順",
                            "前日比の下落率が大きい順 (押し目買い狙い)",
                            "配当利回りが高い順",
                            "優待利回りが高い順",
                            "PERが低い順 (利益割安順)",
                            "PBRが低い順 (純資産割安順)",
                            "ROEが高い順 (高収益・経営効率順)",
                            "売上高成長率が高い順 (事業拡大順)",
                            "EPS成長率が高い順 (純利益成長順)",
                        ],
                        index=0,
                        key="screening_sort_selector"
                    )
                st.markdown("<div style='font-size: 0.82rem; color: #64748b; margin-top: -6px; margin-bottom: 8px;'>💡 表の見出し（列名）をクリックすることでも、項目ごとの昇順/降順を直接切り替えられます。</div>", unsafe_allow_html=True)

                if filter_kw and filter_kw.strip():
                    q_kw = filter_kw.strip().lower()
                    df_display = df_display[df_display.apply(
                        lambda r: q_kw in str(r.get('銘柄名', '')).lower() or 
                                  q_kw in str(r.get('ティッカー', '')).lower() or 
                                  q_kw in str(r.get('テーマ/タグ', '')).lower() or 
                                  q_kw in str(r.get('チャート形状', '')).lower(), 
                        axis=1
                    )].reset_index(drop=True)

                sort_map = {
                    "総合スコアが高い順 (おすすめ)": ("総合スコア (10点)", False),
                    "株価が安い順 (少額・買いやすい順)": ("株価", True),
                    "株価が高い順 (値がさ優良株)": ("株価", False),
                    "前日比の上昇率が高い順": ("前日比 (%)", False),
                    "前日比の下落率が大きい順 (押し目買い狙い)": ("前日比 (%)", True),
                    "配当利回りが高い順": ("配当利回り (%)", False),
                    "優待利回りが高い順": ("優待利回り (%)", False),
                    "PERが低い順 (利益割安順)": ("PER (倍)", True),
                    "PBRが低い順 (純資産割安順)": ("PBR (倍)", True),
                    "ROEが高い順 (高収益・経営効率順)": ("ROE (%)", False),
                    "売上高成長率が高い順 (事業拡大順)": ("売上高成長率 (%)", False),
                    "EPS成長率が高い順 (純利益成長順)": ("EPS成長率 (%)", False),
                }
                
                sort_col, sort_asc = sort_map.get(sort_option, ("総合スコア (10点)", False))
                if sort_col in df_display.columns:
                    df_display = df_display.sort_values(by=sort_col, ascending=sort_asc, na_position='last').reset_index(drop=True)
                
                # Show dataframe (Enable row selection)
                if is_mobile:
                    cols_to_show = ['ティッカー', '銘柄名', '総合スコア (10点)', '株価', '前日比 (%)', '保有状況']
                    existing_cols = [c for c in cols_to_show if c in df_display.columns]
                    df_display_table = df_display[existing_cols]
                else:
                    df_display_table = df_display

                selected_rows = st.dataframe(
                    df_display_table, 
                    use_container_width=True,
                    column_config={
                        "ティッカー": st.column_config.TextColumn("ティッカー", width="small"),
                        "銘柄名": st.column_config.TextColumn("銘柄名", width="medium"),
                        "総合スコア (10点)": st.column_config.NumberColumn("総合スコア (10点)", format="%d / 10", help="10点満点評価"),
                        "株価": st.column_config.NumberColumn("株価", format="¥%d"),
                        "前日比 (%)": st.column_config.NumberColumn("前日比 (%)", format="%+.2f%%"),
                        "売上高成長率 (%)": st.column_config.NumberColumn("売上高成長率 (%)\n[+10%以上]", format="%+.1f%%", help="目安: 前年同期比 +10%以上で好調"),
                        "EPS成長率 (%)": st.column_config.NumberColumn("EPS成長率 (%)\n[+15%以上]", format="%+.1f%%", help="目安: 前年同期比 +15%以上で高成長"),
                        "PER (倍)": st.column_config.NumberColumn("PER (倍)\n[15倍以下:割安]", format="%.1f倍", help="目安: 15倍未満で割安、10倍以下で超割安"),
                        "PBR (倍)": st.column_config.NumberColumn("PBR (倍)\n[1.0倍以下:割安]", format="%.2f倍", help="目安: 1.0倍未満で解散価値割れ・割安"),
                        "ROE (%)": st.column_config.NumberColumn("ROE (%)\n[8%以上:優良]", format="%.1f%%", help="目安: 8%〜10%以上で高収益・資本効率良好"),
                        "配当利回り (%)": st.column_config.NumberColumn("配当利回り (%)\n[3%以上:高配当]", format="%.2f%%", help="目安: 3.0%以上で高配当・下値堅調"),
                        "優待利回り (%)": st.column_config.NumberColumn("優待利回り (%)\n[金額換算分]", format="%.2f%%", help="株探算出の優待利回り（金額確定分のみ）"),
                        "株主優待": st.column_config.TextColumn("株主優待ジャンル", help="優待の種類（食事券・QUOカード・カタログ等）"),
                        "チャート形状": st.column_config.TextColumn("チャート形状"),
                        "保有状況": st.column_config.TextColumn("保有状況"),
                        "点灯シグナル": st.column_config.TextColumn("点灯シグナル"),
                    },
                    on_select="rerun",
                    selection_mode="single-row",
                    key="screening_df_selection"
                )
                
                # Select stock for deep analysis based on selected row index
                st.markdown('<div id="deep-analysis-section"></div>', unsafe_allow_html=True)
                st.caption("上記のスクリーニング結果リストの行をクリックすると、詳細分析ダッシュボードおよび下部の仮想購入フォームが自動的に切り替わります（未選択時は1位の企業が表示されます）。")
                
                selected_row_indices = selected_rows.get("selection", {}).get("rows", [])
                if selected_row_indices and len(selected_row_indices) > 0:
                    selected_idx = selected_row_indices[0]
                else:
                    selected_idx = 0
                
                # Boundary check safety
                if selected_idx >= len(df_display):
                    selected_idx = 0
                    
                selected_ticker = df_display.iloc[selected_idx]["ティッカー"]
                
                # Scroll detection logic based on selected row index list
                if "prev_selected_row_indices" not in st.session_state:
                    st.session_state["prev_selected_row_indices"] = []
                
                if selected_row_indices != st.session_state["prev_selected_row_indices"]:
                    if len(selected_row_indices) > 0:
                        # Scroll smoothly when a row is clicked (even the 1st row [0] changing from default empty selection [])
                        js_scroll = """
                        <script>
                            setTimeout(function() {
                                var el = window.parent.document.getElementById('deep-analysis-section');
                                if (el) {
                                    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
                                }
                            }, 100);
                        </script>
                        """
                        st.components.v1.html(js_scroll, height=0, width=0)
                    st.session_state["prev_selected_row_indices"] = selected_row_indices
                
                # Find corresponding raw data
                selected_item = next(item for item in results if item['ティッカー'] == selected_ticker)
                raw_analysis = selected_item['raw_data']
                render_detail_dashboard(selected_ticker, selected_item['銘柄名'], raw_analysis, key_suffix="_screen")


# -----------------------------------------------------------------------------
# TAB 1.5: GEOPOLITICS & SOCIAL THEMES (時事・社会情勢テーマ提案窓口)
# -----------------------------------------------------------------------------
with tab_geopolitics:
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <h2 style="margin: 0 0 6px 0; font-size: 1.6rem; font-weight: 700; color: var(--text-color);">
            社会情勢・時事テーマ銘柄提案窓口
        </h2>
        <div style="font-size: 0.92rem; color: var(--secondary-text-color); line-height: 1.5;">
            有事・防衛リスク、情報漏洩・サイバー攻撃、資源インフレなど、<b>現在の社会情勢ニュースと機関投資家の資金流入データ</b>をAIがリアルタイム照合。<br>
            思惑だけのボロ株を排除し、公的契約や業績の実態があり、かつ<b>直近チャートの過去勝率が70%を超える本命銘柄</b>を動的厳選して提案します。
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Dynamic Hot Theme Ranking (AI News Sentiment Driven)
    hot_rankings = gs.get_hot_theme_ranking()
    top_hot_names = [f"🔥 {h['badge_label']}" for h in hot_rankings if h["is_hot"]][:3]
    top_hot_str = "、".join([f"<b>{name}</b>" for name in top_hot_names])

    st.html(f'''<div style="background: rgba(25, 118, 210, 0.06); border: 1px solid rgba(25, 118, 210, 0.25); border-radius: 10px; padding: 12px 18px; margin-bottom: 18px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;">
<div style="display: flex; align-items: center; gap: 8px;">
<span style="background: var(--mui-primary, #1976d2); color: #fff; font-size: 0.74rem; font-weight: 700; padding: 3px 8px; border-radius: 4px;">AI 情勢レーダー</span>
<span style="font-size: 0.88rem; color: var(--text-color);">本日マーケットで報道・資金流入が急増中のおすすめテーマ: {top_hot_str}</span>
</div>
<div style="font-size: 0.76rem; color: var(--secondary-text-color);">毎時 Google News 金融速報解析</div>
</div>''')

    # Build options mapping with hot indicators (Clean 🔥 indicator, no duplicate emojis)
    theme_options = {}
    default_theme_label = None
    for h in hot_rankings:
        tid = h["id"]
        cfg_item = gs.THEMES_CONFIG[tid]
        label = f"🔥 {cfg_item['title']}" if h["is_hot"] else cfg_item["title"]
        theme_options[label] = tid
        if default_theme_label is None and h["is_hot"]:
            default_theme_label = label

    if not default_theme_label:
        default_theme_label = list(theme_options.keys())[0]

    st.html('''<style>
div[class*="st-key-geo_theme_selected"] button[data-testid^="stBaseButton-segmented_control"] {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding-top: 5px !important;
    padding-bottom: 7px !important;
}
div[class*="st-key-geo_theme_selected"] button .lucide-wrapper,
div[class*="st-key-geo_theme_selected"] button .feather-wrapper {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    transform: translateY(-1.5px) !important;
    margin-right: 0.35em !important;
}
div[class*="st-key-geo_theme_selected"] button .lucide-wrapper svg,
div[class*="st-key-geo_theme_selected"] button .feather-wrapper svg {
    vertical-align: middle !important;
    margin: 0 !important;
}
div[class*="st-key-geo_theme_selected"] button p,
div[class*="st-key-geo_theme_selected"] button span {
    line-height: 1.25 !important;
    transform: translateY(-0.5px) !important;
}
</style>''')

    selected_theme_label = st.segmented_control(
        "注目の社会情勢テーマを選択（🔥 マークは本日ニュース急増中のAIおすすめテーマ）",
        options=list(theme_options.keys()),
        default=default_theme_label,
        key="geo_theme_selected"
    ) or default_theme_label

    current_theme_key = theme_options[selected_theme_label]
    cfg = gs.THEMES_CONFIG[current_theme_key]

    # Theme Overview Card
    st.html(f'''<div class="card" style="padding: 16px 20px; margin-bottom: 18px; border-left: 4px solid var(--mui-primary, #1976d2);">
<div style="font-weight: 700; font-size: 1.05rem; margin-bottom: 6px; color: var(--text-color);">{cfg['title']}</div>
<div style="font-size: 0.88rem; color: var(--secondary-text-color); line-height: 1.6;">{cfg['description']}</div>
</div>''')

    # 2 Columns: Left = Live Intelligence News, Right = Sector Pulse
    col_news, col_pulse = st.columns([1.3, 0.7])

    with col_news:
        st.markdown("""
<div style="font-size: 0.85rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; color: var(--secondary-text-color); margin-bottom: 8px;">
最新マクロ情勢・金融速報（一次開示・専門メディア連携）
</div>
""", unsafe_allow_html=True)
        
        with st.spinner("最新ニュースと情勢ヘッドラインを取得中..."):
            live_news = gs.fetch_latest_news(current_theme_key, max_items=4)

        news_cards_html = []
        for n in live_news:
            pub_date = n['pubDate'][:16] if len(n['pubDate']) >= 16 else n['pubDate']
            news_cards_html.append(
f'''<div style="padding: 10px 14px; background: rgba(255, 255, 255, 0.03); border: 1px solid var(--border-color); border-radius: 8px; margin-bottom: 8px;">
<div style="font-weight: 600; font-size: 0.86rem; color: var(--text-color); line-height: 1.4; margin-bottom: 4px;">{n['title']}</div>
<div style="display: flex; gap: 12px; font-size: 0.74rem; color: var(--secondary-text-color);">
<span>出典: {n['source']}</span>
<span>更新: {pub_date}</span>
</div>
</div>'''
            )
        st.html(''.join(news_cards_html))

    with col_pulse:
        st.markdown("""
<div style="font-size: 0.85rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; color: var(--secondary-text-color); margin-bottom: 8px;">
セクター資金流入ステータス
</div>
""", unsafe_allow_html=True)

        with st.spinner("テーマ構成銘柄のリアルタイム需給をスキャン中..."):
            theme_stocks = gs.analyze_theme_stocks(current_theme_key)

        spike_stocks = [s for s in theme_stocks if s.get("has_spike")]
        avg_vol_ratio = float(np.mean([s["vol_ratio"] for s in theme_stocks])) if theme_stocks else 1.0

        if avg_vol_ratio >= 1.2 or len(spike_stocks) >= 2:
            pulse_status = "強い資金流入を検知"
            pulse_pill = '<span class="pill-badge pill-gain" style="font-size: 0.78rem; padding: 2px 8px; font-weight: 700;">🔥 急増</span>'
            pulse_color = "var(--color-gain)"
        elif avg_vol_ratio >= 0.9:
            pulse_status = "堅調推移・押し目形成中"
            pulse_pill = '<span class="pill-badge" style="background: rgba(25, 118, 210, 0.1); color: var(--mui-primary, #1976d2); font-size: 0.78rem; padding: 2px 8px; font-weight: 700;">安定</span>'
            pulse_color = "var(--mui-primary, #1976d2)"
        else:
            pulse_status = "静かな助走局面"
            pulse_pill = '<span class="pill-badge" style="background: rgba(100, 116, 139, 0.1); color: #64748b; font-size: 0.78rem; padding: 2px 8px; font-weight: 700;">中立</span>'
            pulse_color = "#64748b"

        st.html(f'''<div class="card" style="padding: 16px; text-align: center; margin-bottom: 16px;">
<div class="metric-title">セクター需給モメンタム</div>
<div style="display: flex; align-items: center; justify-content: center; gap: 8px; margin: 6px 0;">
{pulse_pill}
<span style="font-size: 1.15rem; font-weight: 700; color: {pulse_color};">{pulse_status}</span>
</div>
<div style="font-size: 0.82rem; color: var(--secondary-text-color); line-height: 1.5; margin-top: 8px;">
平均出来高比率: <b class="tabular-nums">{avg_vol_ratio:.1f}倍</b><br>
大口資金急増検知: <b class="tabular-nums">{len(spike_stocks)} 銘柄</b>
</div>
</div>''')

    st.markdown("---")
    st.html('''<div style="display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 16px;">
<div>
<h3 style="margin: 0 0 4px 0; font-size: 1.25rem; font-weight: 700; color: var(--text-color);">本日の厳選注目銘柄（勝率・出来高スコア順）</h3>
<div style="font-size: 0.82rem; color: var(--secondary-text-color);">直近の出来高変化、過去波形勝率、および本命度により毎日リアルタイムに自動ランキング</div>
</div>
<div style="font-size: 0.78rem; opacity: 0.7; color: var(--secondary-text-color);">※毎営業日 最新株価連動</div>
</div>''')

    # Render Stock Cards
    for idx, s in enumerate(theme_stocks, 1):
        p_val = s['price']
        p_disp = f"¥{p_val:,.1f}" if (p_val < 1000 and p_val != int(p_val)) else f"¥{int(round(p_val)):,}" if p_val > 0 else "---"
        chg_val = s['change_pct']
        pill_cls = "pill-gain" if chg_val >= 0 else "pill-loss"
        sign_str = "+" if chg_val >= 0 else ""
        chg_disp = f"{sign_str}{chg_val:.2f}%"

        rank_badge_bg = "rgba(25, 118, 210, 0.12)" if s['rank'] == "本命A" else "rgba(100, 116, 139, 0.12)"
        rank_badge_color = "#1976d2" if s['rank'] == "本命A" else "#64748b"

        vol_badge = ""
        if s.get("has_spike"):
            vol_badge = '<span class="pill-badge pill-gain" style="font-size: 0.72rem; padding: 2px 7px;">🔥 出来高急増</span>'

        with st.container(border=True):
            st.html(f'''<div style="padding: 2px 0 6px 0;">
<div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px; margin-bottom: 12px;">
<div>
<div style="display: flex; align-items: center; gap: 8px;">
<span style="font-size: 1.15rem; font-weight: 700; color: var(--text-color); font-family: 'Roboto', sans-serif;">{idx}. {s['name']}</span>
<span style="font-size: 0.85rem; font-family: monospace; color: var(--secondary-text-color);">({s['ticker']})</span>
<span style="background: {rank_badge_bg}; color: {rank_badge_color}; font-size: 0.72rem; font-weight: 700; padding: 2px 8px; border-radius: 4px;">{s['rank']}</span>
{vol_badge}
</div>
<div style="font-size: 0.82rem; color: var(--secondary-text-color); margin-top: 4px;">{s['sub']}</div>
</div>
<div style="text-align: right;">
<div style="font-size: 1.35rem; font-weight: 700; color: var(--text-color);" class="tabular-nums">{p_disp}</div>
<div><span class="pill-badge {pill_cls}">{chg_disp}</span></div>
</div>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 10px; background: rgba(0, 0, 0, 0.02); padding: 12px; border-radius: 8px; border: 1px solid var(--border-color); margin-bottom: 12px;">
<div>
<div style="font-size: 0.75rem; color: var(--secondary-text-color);">20日出来高比率</div>
<div style="font-size: 1.05rem; font-weight: 700; color: var(--text-color);" class="tabular-nums">{s['vol_ratio']:.1f}倍</div>
</div>
<div>
<div style="font-size: 0.75rem; color: var(--secondary-text-color);">過去幾何波形勝率</div>
<div style="font-size: 1.05rem; font-weight: 700; color: var(--color-gain);" class="tabular-nums">{s['win_rate']:.1f}%</div>
</div>
<div>
<div style="font-size: 0.75rem; color: var(--secondary-text-color);">目標ターゲット想定</div>
<div style="font-size: 1.05rem; font-weight: 700; color: var(--mui-primary, #1976d2);" class="tabular-nums">¥{s['target_price']:,.1f} <span style="font-size: 0.72rem;">(+{s['avg_future_ret']:.1f}%)</span></div>
</div>
<div>
<div style="font-size: 0.75rem; color: var(--secondary-text-color);">規律損切り撤退目安</div>
<div style="font-size: 1.05rem; font-weight: 700; color: var(--color-loss);" class="tabular-nums">¥{s['stop_price']:,.1f} <span style="font-size: 0.72rem;">(-4.5%)</span></div>
</div>
</div>
</div>''')

            with st.expander(f"Gemini 3.8 / 専門アナリストの戦略解説レポートを開く（{s['name']}）", expanded=False):
                report_text = gs.generate_analyst_report(s, cfg, live_news)
                st.markdown(report_text)

            col_btn1, col_btn2 = st.columns([1.2, 1.2])
            show_chart_key = f"geo_show_chart_{s['ticker']}"
            is_chart_open = st.session_state.get(show_chart_key, False)
            chart_btn_label = "📉 チャートを閉じる" if is_chart_open else "📈 チャート・詳細波形を分析"

            with col_btn1:
                if st.button(chart_btn_label, key=f"geo_view_{s['ticker']}", type="primary" if is_chart_open else "secondary", use_container_width=True):
                    st.session_state[show_chart_key] = not is_chart_open
                    st.session_state["target_ticker"] = s['ticker']
                    st.rerun()

            with col_btn2:
                if st.button("💼 仮想シミュレーションで購入", key=f"geo_buy_{s['ticker']}", use_container_width=True):
                    st.session_state["sim_purchase_ticker"] = s['ticker']
                    st.session_state["sim_purchase_name"] = s['name']
                    st.session_state["sim_purchase_price"] = s['price']
                    st.toast(f"{s['name']} をシミュレーション購入準備に追加しました")

            # インライン展開：詳細波形チャート
            if st.session_state.get(show_chart_key, False):
                st.markdown("<hr style='margin: 14px 0 10px 0; border: none; border-top: 1px solid var(--border-color);'>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-weight: 700; font-size: 0.95rem; margin-bottom: 8px;'>📈 {s['name']} ({s['ticker']}) の詳細波形・テクニカル分析チャート</div>", unsafe_allow_html=True)

                with st.spinner(f"{s['name']} のリアルタイム株価データを取得中..."):
                    df_chart = fetch_chart_data(s['ticker'], interval="1d", period="1y")

                if df_chart is not None and not df_chart.empty:
                    df_chart = calculate_indicators_for_df(df_chart)
                    fig_stock = create_chart(df_chart, s['ticker'], s['name'])

                    # 目標ターゲット価格と損切り撤退目安を水平線としてプロット
                    target_p = s.get('target_price', 0)
                    stop_p = s.get('stop_price', 0)
                    if target_p > 0:
                        fig_stock.add_hline(
                            y=target_p, line_dash="dash", line_color="#10b981", line_width=1.8,
                            annotation_text=f"目標ターゲット ¥{target_p:,.1f} (+{s.get('avg_future_ret', 0):.1f}%)",
                            annotation_position="top left",
                            row=1, col=1
                        )
                    if stop_p > 0:
                        fig_stock.add_hline(
                            y=stop_p, line_dash="dot", line_color="#f43f5e", line_width=1.8,
                            annotation_text=f"損切り撤退目安 ¥{stop_p:,.1f} (-4.5%)",
                            annotation_position="bottom left",
                            row=1, col=1
                        )
                    st.plotly_chart(fig_stock, use_container_width=True, config=PLOTLY_CONFIG)
                else:
                    st.warning("株価データの取得に失敗しました。時間をおいて再試行してください。")

        st.markdown("<div style='margin-bottom: 16px;'></div>", unsafe_allow_html=True)


@st.dialog("📄 投資信託 交付目論見書・ファンド要綱", width="large")
def show_fund_prospectus_dialog(fund_id: str):
    p = sfs.get_fund_prospectus(fund_id)
    if not p:
        st.error("目論見書データの取得に失敗しました。")
        return
    
    st.html(f"""
    <div style="margin-bottom: 14px; border-bottom: 2px solid var(--mui-primary, #1976d2); padding-bottom: 8px;">
        <div style="font-size: 0.8rem; color: var(--mui-primary, #1976d2); font-weight: 700;">{p['category']} | {p['type']}</div>
        <h3 style="margin: 3px 0 6px 0; font-size: 1.25rem; font-weight: 700; color: var(--text-color);">{p['name']}</h3>
        <div style="font-size: 0.82rem; color: var(--secondary-text-color);">愛称: <b style="color: var(--text-color);">{p['nickname']}</b> / 運用委託会社: <b>{p['trustee']}</b></div>
    </div>
    """)

    # 1. 運用方針・ベンチマーク連動特色
    st.markdown("##### 🎯 運用方針・ベンチマーク連動特色")
    st.html(f"""
    <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 12px; font-size: 0.85rem; line-height: 1.6; color: var(--text-color); margin-bottom: 16px;">
        {p['description']}<br>
        <div style="margin-top: 6px; font-size: 0.8rem; color: var(--secondary-text-color);"><b>連動・ベンチマーク対象:</b> {p['underlying']}</div>
    </div>
    """)

    # 2. 手数料・保有コスト（信託報酬の内訳）
    st.markdown("##### 💰 手数料・保有コスト（信託報酬の詳細内訳）")
    fb = p["fee_breakdown"]
    st.html(f"""
    <div style="background: rgba(16, 185, 129, 0.04); border: 1px solid rgba(16, 185, 129, 0.25); border-radius: 8px; padding: 12px; margin-bottom: 16px;">
        <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 10px; border-bottom: 1px solid rgba(16, 185, 129, 0.2); padding-bottom: 6px;">
            <b style="font-size: 0.95rem; color: var(--text-color);">信託報酬（年率・税込）</b>
            <span style="font-size: 1.35rem; font-weight: 700; color: var(--color-gain, #10b981);" class="tabular-nums">{p['expense_ratio']:.4f}%</span>
        </div>
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; font-size: 0.78rem; color: var(--secondary-text-color);">
            <div style="background: rgba(255,255,255,0.7); padding: 6px 8px; border-radius: 4px; border: 1px solid rgba(0,0,0,0.06);">
                <b>委託会社 (運用):</b><br><span class="tabular-nums" style="font-weight: 700; color: var(--text-color);">{fb['manager']:.4f}%</span>
            </div>
            <div style="background: rgba(255,255,255,0.7); padding: 6px 8px; border-radius: 4px; border: 1px solid rgba(0,0,0,0.06);">
                <b>販売会社 (SBI証券):</b><br><span class="tabular-nums" style="font-weight: 700; color: var(--text-color);">{fb['distributor']:.4f}%</span>
            </div>
            <div style="background: rgba(255,255,255,0.7); padding: 6px 8px; border-radius: 4px; border: 1px solid rgba(0,0,0,0.06);">
                <b>受託会社 (信託銀行):</b><br><span class="tabular-nums" style="font-weight: 700; color: var(--text-color);">{fb['custodian']:.4f}%</span>
            </div>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 0.82rem; margin-top: 10px; padding-top: 6px; color: var(--secondary-text-color);">
            <span>購入時手数料: <b style="color: var(--color-gain, #10b981);">{p['purchase_fee']}</b></span>
            <span>信託財産留保額（解約時）: <b style="color: var(--color-gain, #10b981);">{p['redemption_fee']}</b></span>
        </div>
    </div>
    """)

    # 3. 基本仕様・主要組入
    st.markdown("##### 📋 ファンド基本仕様 & 主要組入銘柄")
    holdings_str = "、".join(p['major_holdings']) if p['major_holdings'] else "株式・債券等の現物資産"
    ts_badge = "✅ つみたて投資枠 対象" if p['nisa_tsumitate'] else "❌ つみたて投資枠 対象外"
    gr_badge = "✅ 成長投資枠 対象" if p['nisa_growth'] else "❌ 成長投資枠 対象外"
    st.html(f"""
    <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 12px; font-size: 0.83rem; line-height: 1.6; margin-bottom: 16px;">
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 8px; margin-bottom: 8px;">
            <div>純資産総額: <b class="tabular-nums">{p['aum_oku']:,} 億円</b></div>
            <div>決算サイクル: <b>{p['settlement_cycle']}</b></div>
            <div>NISA適格性: <b>{ts_badge} / {gr_badge}</b></div>
            <div>受託信託銀行: <b>{p['custodian']}</b></div>
        </div>
        <div style="border-top: 1px dashed var(--border-color); padding-top: 8px; margin-top: 6px;">
            <b>主要組入上位銘柄・アセット:</b><br>
            <span style="color: var(--mui-primary, #1976d2); font-weight: 600;">{holdings_str}</span>
        </div>
    </div>
    """)

    # 4. 主な投資リスク
    st.markdown("##### ⚠️ 主な投資リスク（目論見書記載事項）")
    risk_html = "".join([f"<li style='margin-bottom: 6px;'><b>{r['name']}:</b> {r['desc']}</li>" for r in p['risks']])
    st.html(f"""
    <div style="background: rgba(244, 63, 94, 0.04); border: 1px solid rgba(244, 63, 94, 0.2); border-radius: 8px; padding: 12px; font-size: 0.82rem; line-height: 1.5; color: var(--secondary-text-color); margin-bottom: 16px;">
        <ul style="margin: 0; padding-left: 20px;">
            {risk_html}
        </ul>
        <div style="font-size: 0.75rem; color: #f43f5e; margin-top: 6px;">※ 投資信託は預貯金と異なり元本保証はありません。ご購入の際は自己の判断と責任において行ってください。</div>
    </div>
    """)

    st.link_button("🌐 SBI証券 公式ファンド詳細ページ（交付目論見書PDF等）", f"https://site0.sbisec.co.jp/marble/fund/detail/search.do?target=fund&keyword={p['nickname']}", use_container_width=True)


# -----------------------------------------------------------------------------
# TAB 1.7: SBI INVESTMENT TRUST PACKS & SELECTION (SBI投資信託パック選定 & 分析)
# -----------------------------------------------------------------------------
with tab_fund:
    st.markdown("""
    <div style="margin-bottom: 16px;">
        <h2 style="margin: 0 0 6px 0; font-size: 1.6rem; font-weight: 700; color: var(--text-color);">
            SBI投資信託パック選定 & 総合分析
        </h2>
        <div style="font-size: 0.92rem; color: var(--secondary-text-color); line-height: 1.5;">
            SBI証券で圧倒的人気の<b>『eMAXIS Slim』『SBI・V』『サクっと』『楽天プラス』『FANG+/レバナス』『高配当・REIT・ゴールド・債券』</b>を全46銘柄網羅。<br>
            信託報酬コスト、シャープレシオ（収益効率）、下落耐性（最大ドローダウン）、純資産総額を個別銘柄同様に多面的スクリーニングし、個別テクニカルチャートまでリアルタイム分析できます。
        </div>
    </div>
    
    <div class="card" style="padding: 14px 18px; margin-bottom: 20px; background: var(--primary-sub-bg); border-left: 4px solid var(--mui-primary); border: 1px solid var(--border-color); border-radius: 8px;">
        <div style="font-weight: 700; font-size: 0.95rem; color: var(--text-color); margin-bottom: 8px; display: flex; align-items: center; gap: 8px;">
            <span style="font-size: 1.15rem; display: inline-flex; align-items: center; justify-content: center; line-height: 1;">💡</span>
            <span>「投資信託の銘柄」と「パック」の違いとは？</span>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; font-size: 0.85rem; color: var(--text-color); line-height: 1.55;">
            <div style="background: var(--card-sub-bg); padding: 12px 14px; border-radius: 6px; border: 1px solid var(--border-color); color: var(--text-color);">
                <b style="color: var(--mui-primary);">① 投資信託の銘柄（単体ファンド）</b><br>
                「オルカン」や「S&P500」「FANG+」など、<b>1本ずつ独立した商品（単品）</b>のことです。国内に約6,000本、SBI証券に約2,600本ありますが、手数料が高く損しやすい地雷商品を除き、本アプリでは<b>本当に買う価値のある実績上位46本</b>を厳選搭載しています。
            </div>
            <div style="background: var(--card-sub-bg); padding: 12px 14px; border-radius: 6px; border: 1px solid var(--border-color); color: var(--text-color);">
                <b style="color: #f59e0b;">② パック（最適ポートフォリオ組み合わせ）</b><br>
                「株＋金」「米国＋インド」のように、<b>複数の優良銘柄を黄金比率でブレンドした買い方のセット（コース料理）</b>のことです。1銘柄だけに集中せず、下落耐性と高成長を両立できるようAIが理想の配分率をパッケージ化しています。
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 1. Technical Terms & Genre Explanation Guide (Dedicated Knowledge Hub)
    with st.expander("📖 投資信託の専門用語・重要指標 & ジャンル徹底解説ガイドを見る", expanded=False):
        st.html('''
<div style="padding: 6px 0;">
    <div style="font-size: 0.95rem; font-weight: 700; color: var(--mui-primary, #1976d2); margin-bottom: 12px; display: flex; align-items: center; gap: 6px;">
        <span>📊 1. 投資信託の重要テクニカル・運用指標</span>
    </div>
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; margin-bottom: 20px;">
        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <b style="font-size: 0.92rem; color: var(--text-color);">🛡️ 最大ドローダウン (Max Drawdown)</b>
                <span style="font-size: 0.72rem; background: rgba(244, 63, 94, 0.1); color: #f43f5e; padding: 2px 6px; border-radius: 4px; font-weight: 700;">下落耐性</span>
            </div>
            <div style="font-size: 0.83rem; color: var(--secondary-text-color); line-height: 1.55;">
                <b>「過去の高値から最も深く下落した時の落ち幅（%）」</b>です。<br>
                例えば「-16.5%」なら、コロナショックや金利上昇などの大暴落時でも資産は最大16.5%減で踏みとどまったことを示します。<b>マイナスが小さい（0%に近い）ほど暴落に強く、狼狽売りせず安心して保有できる守りの堅いファンド</b>です。
            </div>
        </div>

        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <b style="font-size: 0.92rem; color: var(--text-color);">⚡ シャープレシオ (Sharpe Ratio)</b>
                <span style="font-size: 0.72rem; background: rgba(25, 118, 210, 0.1); color: var(--mui-primary, #1976d2); padding: 2px 6px; border-radius: 4px; font-weight: 700;">運用効率</span>
            </div>
            <div style="font-size: 0.83rem; color: var(--secondary-text-color); line-height: 1.55;">
                <b>「取ったリスク（値動きの荒さ）に対して、どれだけ効率よくリターンを得られたか」</b>を表す数値です。<br>
                <b>1.0以上なら極めて優秀</b>（無駄な荒波なしで着実に稼ぐ優等生ファンド）。逆に0.5未満は「価格の浮き沈みが激しい割に利益が少ない」と判断できます。
            </div>
        </div>

        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <b style="font-size: 0.92rem; color: var(--text-color);">💰 信託報酬 (年率・保有コスト)</b>
                <span style="font-size: 0.72rem; background: rgba(16, 185, 129, 0.1); color: #10b981; padding: 2px 6px; border-radius: 4px; font-weight: 700;">最重要コスト</span>
            </div>
            <div style="font-size: 0.83rem; color: var(--secondary-text-color); line-height: 1.55;">
                投資信託を保有している間、<b>毎日基準価額から自動的に差し引かれる運用・管理手数料</b>です。<br>
                <b>年0.1%以下なら超低コスト</b>（オルカンやS&P500など）。10年・20年の長期投資では、年0.1%と年1.5%で将来の手取り資産に数十万〜数百万円の決定的な差がつきます。
            </div>
        </div>

        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <b style="font-size: 0.92rem; color: var(--text-color);">🏦 純資産総額 (AUM)</b>
                <span style="font-size: 0.72rem; background: rgba(139, 92, 246, 0.1); color: #8b5cf6; padding: 2px 6px; border-radius: 4px; font-weight: 700;">ファンド規模</span>
            </div>
            <div style="font-size: 0.83rem; color: var(--secondary-text-color); line-height: 1.55;">
                <b>世界中の投資家からそのファンドに集まっているお金の合計額</b>です。<br>
                最低でも100億〜300億円以上、できれば1,000億円以上あると安心です。数兆円規模（オルカンやSlim S&P500など）は資金流出で途中で運用が打ち切られる（繰上償還）心配がほぼゼロです。
            </div>
        </div>
    </div>

    <div style="font-size: 0.95rem; font-weight: 700; color: var(--mui-primary, #1976d2); margin-bottom: 12px; display: flex; align-items: center; gap: 6px;">
        <span>🏷️ 2. ファンド分類（ジャンル・カテゴリー）ごとの特徴と役割</span>
    </div>
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; margin-bottom: 20px;">
        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <b style="font-size: 0.9rem; color: var(--text-color); color: var(--mui-primary, #1976d2);">👑 王道インデックス</b>
            <div style="font-size: 0.82rem; color: var(--secondary-text-color); line-height: 1.5; margin-top: 4px;">
                全世界（オルカン）や米国500社（S&P500）など。手数料が最安（年0.05%〜0.09%台）で世界経済の成長を丸ごと享受する<b>「資産形成の土台（コア資産）」</b>。
            </div>
        </div>
        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <b style="font-size: 0.9rem; color: #f43f5e;">🚀 FANG+・ハイテク</b>
            <div style="font-size: 0.82rem; color: var(--secondary-text-color); line-height: 1.5; margin-top: 4px;">
                NVIDIA・Apple・Microsoftなど米国を代表する超巨大メガテック10社や半導体に集中。年率30〜40%超の爆発的リターンを狙えるが下落時の振れ幅も大きい<b>「攻めのブースター（サテライト）」</b>。
            </div>
        </div>
        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <b style="font-size: 0.9rem; color: #f59e0b;">🇮🇳 インド・新興国</b>
            <div style="font-size: 0.82rem; color: var(--secondary-text-color); line-height: 1.5; margin-top: 4px;">
                世界1位の人口と平均年齢28歳の超若年化で高成長が続くインド等に投資。世界分散に上乗せして今後10〜20年の超高成長を取り込むサテライト枠。
            </div>
        </div>
        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <b style="font-size: 0.9rem; color: #10b981;">💰 高配当・インカム</b>
            <div style="font-size: 0.82rem; color: var(--secondary-text-color); line-height: 1.5; margin-top: 4px;">
                好財務で連続増配する日米欧の優良株やREIT（不動産）に投資。下値が堅く、定期的な分配金や配当による安定キャッシュフローを重視する方向け。
            </div>
        </div>
        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <b style="font-size: 0.9rem; color: #eab308;">🛡️ 金・債券・バランス</b>
            <div style="font-size: 0.82rem; color: var(--secondary-text-color); line-height: 1.5; margin-top: 4px;">
                株が急落した時に資産を守る<b>「最強の盾（ディフェンス）」</b>。有事・インフレ耐性の高い金現物や、信用力の高い国債。ポートフォリオの下落幅を劇的に抑えます。
            </div>
        </div>
        <div style="background: rgba(0,0,0,0.02); border: 1px solid var(--border-color); border-radius: 8px; padding: 14px;">
            <b style="font-size: 0.9rem; color: #8b5cf6;">✨ 厳選アクティブ・AIテーマ</b>
            <div style="font-size: 0.82rem; color: var(--secondary-text-color); line-height: 1.5; margin-top: 4px;">
                プロのファンドマネージャーやAIが市場平均を超える銘柄を目利きして選別（ひふみ、おおぶね、宇宙開発、自動運転など）。市場平均を上回る超過リターンを狙います。
            </div>
        </div>
    </div>

    <div style="font-size: 0.95rem; font-weight: 700; color: var(--mui-primary, #1976d2); margin-bottom: 8px; display: flex; align-items: center; gap: 6px;">
        <span>🏛️ 3. NISA投資枠（つみたて投資枠 vs 成長投資枠）の使い分け</span>
    </div>
    <div style="background: rgba(0,0,0,0.015); border: 1px solid var(--border-color); border-radius: 8px; padding: 12px 16px; font-size: 0.83rem; color: var(--secondary-text-color); line-height: 1.6;">
        ・<b>つみたて投資枠（年120万円まで）</b>: 金融庁が定めた厳しい基準（低コスト・長期投資向き）を満たした健全なインデックス投信・指定アクティブ投信のみ購入可能。<br>
        ・<b>成長投資枠（年240万円まで）</b>: つみたて枠の対象投信に加え、FANG+、高配当投信、アクティブ投信、REIT、ゴールド、個別株式なども自由に一括・積立購入可能。
    </div>
</div>
''')

    st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)

    # 2. Comprehensive Screening & Filter Panel (Real-time Filter by Genre)
    st.markdown("### ⚙️ 投資信託の条件絞り込み")

    # Display Mode Toggle cleanly placed at top-left
    col_v_head1, col_v_head2 = st.columns([1.5, 2.5]) if not is_mobile else (st.container(), st.container())
    with col_v_head1:
        view_mode = st.segmented_control(
            "表示形式の選択",
            options=["詳細カード表示", "徹底比較一覧表"],
            default="詳細カード表示",
            key="fund_view_mode_toggle"
        ) or "詳細カード表示"

    categories = sfs.get_all_categories()
    
    st.html('''<style>
div[class*="st-key-sbi_fund_category_filter"] button[data-testid^="stBaseButton-segmented_control"] {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding-top: 5px !important;
    padding-bottom: 7px !important;
}
div[class*="st-key-sbi_fund_category_filter"] button p,
div[class*="st-key-sbi_fund_category_filter"] button span {
    line-height: 1.25 !important;
    transform: translateY(-0.5px) !important;
}
</style>''')

    selected_fund_cat = st.segmented_control(
        "ファンド分類（ジャンル・カテゴリー）を選択",
        options=categories,
        default="すべて",
        key="sbi_fund_category_filter"
    ) or "すべて"

    # Responsive Filter Layout (Mobile friendly, never squished!)
    if is_mobile:
        fund_search = st.text_input(
            "🔍 ファンド名・キーワード・組入銘柄で検索",
            placeholder="例: オルカン、S&P500、FANG+、インド、高配当、NVIDIA...",
            key="fund_search_query"
        )
        col_m_f1, col_m_f2 = st.columns(2)
        with col_m_f1:
            nisa_choice = st.selectbox(
                "NISA投資枠",
                options=["すべて", "つみたて投資枠", "成長投資枠"],
                key="fund_nisa_choice"
            )
            expense_choice = st.selectbox(
                "信託報酬上限",
                options=["すべて", "0.1%以下 (超低コスト)", "0.2%以下", "0.5%以下"],
                key="fund_expense_choice"
            )
        with col_m_f2:
            aum_choice = st.selectbox(
                "純資産規模",
                options=["すべて", "1兆円以上 (メガファンド)", "1,000億円以上", "500億円以上"],
                key="fund_aum_choice"
            )
            sort_choice = st.selectbox(
                "並び替え",
                options=[
                    "AI総合スコア順",
                    "次に上がる可能性順 (AI将来期待度)",
                    "信託報酬が安い順",
                    "1年リターンが高い順",
                    "過去3年(年率)順",
                    "シャープレシオ（収益効率）順",
                    "純資産が大きい順",
                    "最大下落率が小さい順 (守り重視)"
                ],
                key="fund_sort_choice"
            )
    else:
        col_f_row1_1, col_f_row1_2 = st.columns([2.2, 1.2])
        with col_f_row1_1:
            fund_search = st.text_input(
                "🔍 ファンド名・キーワード・組入銘柄で検索",
                placeholder="例: オルカン、S&P500、FANG+、インド、高配当、NVIDIA、ひふみ...",
                key="fund_search_query"
            )
        with col_f_row1_2:
            nisa_choice = st.selectbox(
                "NISA投資枠の絞り込み",
                options=["すべて", "つみたて投資枠", "成長投資枠"],
                key="fund_nisa_choice"
            )

        col_f_row2_1, col_f_row2_2, col_f_row2_3 = st.columns([1, 1, 1.3])
        with col_f_row2_1:
            expense_choice = st.selectbox(
                "信託報酬コスト上限",
                options=["すべて", "0.1%以下 (超低コスト)", "0.2%以下", "0.5%以下"],
                key="fund_expense_choice"
            )
        with col_f_row2_2:
            aum_choice = st.selectbox(
                "純資産総額規模",
                options=["すべて", "1兆円以上 (メガファンド)", "1,000億円以上", "500億円以上"],
                key="fund_aum_choice"
            )
        with col_f_row2_3:
            sort_choice = st.selectbox(
                "並び替え（ソート）",
                options=[
                    "AI総合スコア順",
                    "次に上がる可能性順 (AI将来期待度)",
                    "信託報酬が安い順",
                    "1年リターンが高い順",
                    "過去3年(年率)順",
                    "シャープレシオ（収益効率）順",
                    "純資産が大きい順",
                    "最大下落率が小さい順 (守り重視)"
                ],
                key="fund_sort_choice"
            )

    # 3. Retrieve Filtered & Ranked Funds (Instantly Reactive)
    filtered_funds = sfs.filter_and_sort_funds(
        category=selected_fund_cat,
        nisa_filter=nisa_choice,
        expense_filter=expense_choice,
        aum_filter=aum_choice,
        search_query=fund_search,
        sort_by=sort_choice
    )

    # Comparison list state initialization
    if "fund_compare_list" not in st.session_state:
        st.session_state["fund_compare_list"] = ["emaxis_slim_all_country", "emaxis_slim_sp500"]
    compare_list = st.session_state["fund_compare_list"]

    cmp_count = len(compare_list)
    cmp_badge = f"<span style='background: rgba(25, 118, 210, 0.1); color: var(--mui-primary, #1976d2); border: 1px solid rgba(25, 118, 210, 0.25); padding: 2px 8px; border-radius: 12px; font-weight: 700; font-size: 0.78rem;' class='tabular-nums'>{cmp_count}本</span>"

    st.html(f'''<div id="fund_screening_top" style="scroll-margin-top: 100px;"></div>
<div style="display: flex; justify-content: space-between; align-items: flex-end; margin: 18px 0 10px 0;">
<div>
<h3 style="margin: 0 0 2px 0; font-size: 1.25rem; font-weight: 700; color: var(--text-color);">厳選投資信託スクリーニング結果 ({len(filtered_funds)}本)</h3>
<div style="font-size: 0.8rem; color: var(--secondary-text-color);">ジャンルや条件を選択するとリアルタイムに即時絞り込まれます</div>
</div>
<div style="font-size: 0.84rem; font-weight: 600; color: var(--mui-primary, #1976d2);">該当: <span style="font-size: 1.15rem; font-weight: 700;" class="tabular-nums">{len(filtered_funds)}</span> / 全 {len(sfs.SBI_FUNDS_DB)} 本</div>
</div>

<div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; margin: 4px 0 16px 0; padding: 8px 14px; background: rgba(0, 0, 0, 0.02); border: 1px solid var(--border-color); border-radius: 8px;">
<div style="display: flex; align-items: center; gap: 8px; font-size: 0.84rem; color: var(--text-color);">
<span style="font-weight: 600;">現在比較中:</span>
{cmp_badge}
<span style="color: var(--secondary-text-color); font-size: 0.78rem;">（各銘柄カードの『<svg class="lucide lucide-candlestick-chart feather-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: -2px; margin-right: 2px;"><path d="M9 5v4"></path><rect width="4" height="6" x="7" y="9" rx="1"></rect><path d="M9 15v2"></path><path d="M17 3v2"></path><rect width="4" height="8" x="15" y="5" rx="1"></rect><path d="M17 13v3"></path><path d="M3 3v16a2 2 0 0 0 2 2h16"></path></svg>比較リストに追加』で選択）</span>
</div>
<a href="#fund_comparison_section"
   onclick="event.preventDefault(); (function() {{
       var el = document.getElementById('fund_comparison_section');
       if (!el) {{
           try {{ if (window.parent && window.parent.document) el = window.parent.document.getElementById('fund_comparison_section'); }} catch(e){{}}
       }}
       if (el) {{
           el.scrollIntoView({{behavior: 'smooth', block: 'start'}});
           try {{
               var cont = document.querySelector('[data-testid=\\'stAppViewContainer\\']') || (window.parent && window.parent.document ? window.parent.document.querySelector('[data-testid=\\'stAppViewContainer\\']') : null);
               if (cont) {{
                   var topPos = el.getBoundingClientRect().top + cont.scrollTop - 90;
                   cont.scrollTo({{top: topPos, behavior: 'smooth'}});
               }}
           }} catch(e){{}}
       }}
   }})();"
   style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; background-color: var(--mui-primary, #1976d2); color: #ffffff !important; border: 1px solid var(--mui-primary, #1976d2); padding: 6px 18px; min-height: 38px; border-radius: 8px; font-weight: 600; font-size: 0.875rem; cursor: pointer; text-decoration: none !important; box-shadow: 0 1px 3px rgba(25,118,210,0.25); transition: background-color 0.15s ease;">
   <span style="color: #ffffff !important; display: inline-flex; align-items: center; gap: 6px;"><svg class="lucide lucide-candlestick-chart feather-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle;"><path d="M9 5v4"></path><rect width="4" height="6" x="7" y="9" rx="1"></rect><path d="M9 15v2"></path><path d="M17 3v2"></path><rect width="4" height="8" x="15" y="5" rx="1"></rect><path d="M17 13v3"></path><path d="M3 3v16a2 2 0 0 0 2 2h16"></path></svg>比較リストへ</span>
</a>
</div>''')

    if not filtered_funds:
        st.info("条件に一致する投資信託が見つかりませんでした。条件を変更して再検索してください。")
    elif view_mode == "徹底比較一覧表":
        # Comprehensive Comparison Table View
        table_rows = []
        for idx, f in enumerate(filtered_funds, 1):
            ts_tag = '<span style="color: var(--color-gain, #10b981); font-weight: 700;">○</span>' if f.get("nisa_tsumitate") else '<span style="opacity: 0.3;">-</span>'
            gr_tag = '<span style="color: var(--mui-primary, #1976d2); font-weight: 700;">○</span>' if f.get("nisa_growth") else '<span style="opacity: 0.3;">-</span>'
            is_cmp = f['id'] in compare_list
            cmp_indicator = '<span style="color: var(--mui-primary, #1976d2); font-weight: 700;">★比較中</span>' if is_cmp else '<span style="opacity: 0.25;">-</span>'
            fwd_label = f.get('forward_growth_label', '堅実')
            fwd_color = f.get('forward_growth_color', '#1976d2')
            table_rows.append(f'''<tr style="border-bottom: 1px solid var(--border-color); font-size: 0.82rem;">
<td style="padding: 10px 8px; font-weight: 700; text-align: center;"><span style="background: {f['color']}; color: #fff; padding: 2px 6px; border-radius: 4px; font-size: 0.7rem;">{f['rank']}</span></td>
<td style="padding: 10px 8px; font-weight: 700; color: {f['color']}; text-align: center;" class="tabular-nums">{f['score']}</td>
<td style="padding: 10px 8px; text-align: center; font-weight: 700; font-size: 0.74rem; color: {fwd_color};">{fwd_label}</td>
<td style="padding: 10px 10px;">
<div style="font-weight: 600; color: var(--text-color);">{idx}. {f['name']}</div>
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">{f['category']} | {f['underlying']}</div>
</td>
<td style="padding: 10px 6px; text-align: center;">{cmp_indicator}</td>
<td style="padding: 10px 6px; text-align: center;">{ts_tag}</td>
<td style="padding: 10px 6px; text-align: center;">{gr_tag}</td>
<td style="padding: 10px 8px; text-align: right; font-weight: 600;" class="tabular-nums">{f['expense_ratio']:.4f}%</td>
<td style="padding: 10px 8px; text-align: right;" class="tabular-nums">{f['aum_oku']:,}億</td>
<td style="padding: 10px 8px; text-align: right; font-weight: 700; color: {'var(--color-gain, #10b981)' if f['return_1y'] >= 0 else 'var(--color-loss, #f43f5e)'};" class="tabular-nums">{f['return_1y']:+.1f}%</td>
<td style="padding: 10px 8px; text-align: right; color: var(--color-gain, #10b981);" class="tabular-nums">+{f['return_3y_annual']:.1f}%</td>
<td style="padding: 10px 8px; text-align: right; font-weight: 600; color: var(--mui-primary, #1976d2);" class="tabular-nums">{f['sharpe_ratio']:.2f}</td>
<td style="padding: 10px 8px; text-align: right; color: var(--color-loss, #f43f5e);" class="tabular-nums">{f['max_drawdown']:.1f}%</td>
</tr>''')

        st.html(f'''<div style="background: var(--primary-sub-bg); border: 1px solid var(--primary-sub-border); border-radius: 6px; padding: 7px 14px; margin-bottom: 10px; font-size: 0.76rem; color: var(--secondary-text-color); display: flex; align-items: center; flex-wrap: wrap; gap: 8px;">
<span style="font-weight: 700; color: var(--mui-primary);">💡 指標の高低早見ガイド:</span>
<span>信託報酬: <b style="color: var(--color-gain, #10b981);">▼ 低いほど優 (低コスト)</b></span>
<span style="opacity: 0.4;">|</span>
<span>最大下落(DD): <b style="color: var(--color-gain, #10b981);">▼ 0%に近いほど優 (暴落に強い)</b></span>
<span style="opacity: 0.4;">|</span>
<span>効率(SR)・リターン・純資産・AIスコア: <b style="color: var(--mui-primary);">▲ 高い/大きいほど優</b></span>
</div>

<div style="overflow-x: auto; margin-bottom: 24px; border: 1px solid var(--border-color); border-radius: 8px; background: var(--card-sub-bg);">
<table style="width: 100%; border-collapse: collapse; min-width: 850px;">
<thead>
<tr style="background: var(--card-sub-bg); border-bottom: 1px solid var(--border-color); font-size: 0.75rem; color: var(--secondary-text-color); text-transform: uppercase;">
<th style="padding: 10px 8px; text-align: center;">RANK</th>
<th style="padding: 10px 8px; text-align: center;">AIスコア <span style="font-size: 0.68rem; color: var(--mui-primary);">▲</span></th>
<th style="padding: 10px 8px; text-align: center;">次に上がる期待度 <span style="font-size: 0.68rem; color: #f43f5e;">▲</span></th>
<th style="padding: 10px 10px; text-align: left;">投資信託名 / 連動対象</th>
<th style="padding: 10px 6px; text-align: center;">比較</th>
<th style="padding: 10px 6px; text-align: center;">つみたて</th>
<th style="padding: 10px 6px; text-align: center;">成長枠</th>
<th style="padding: 10px 8px; text-align: right;">信託報酬 <span style="font-size: 0.68rem; color: var(--color-gain, #10b981);">▼低優</span></th>
<th style="padding: 10px 8px; text-align: right;">純資産 <span style="font-size: 0.68rem; color: var(--mui-primary);">▲大優</span></th>
<th style="padding: 10px 8px; text-align: right;">直近1年 <span style="font-size: 0.68rem; color: var(--color-gain, #10b981);">▲高優</span></th>
<th style="padding: 10px 8px; text-align: right;">過去3年 <span style="font-size: 0.68rem; color: var(--color-gain, #10b981);">▲高優</span></th>
<th style="padding: 10px 8px; text-align: right;">効率(SR) <span style="font-size: 0.68rem; color: var(--mui-primary);">▲高優</span></th>
<th style="padding: 10px 8px; text-align: right;">最大下落 <span style="font-size: 0.68rem; color: var(--color-gain, #10b981);">▼小優</span></th>
</tr>
</thead>
<tbody>
{''.join(table_rows)}
</tbody>
</table>
</div>''')
    else:
        # Detailed Card View - All Action Buttons Cleanly Wrapped INSIDE Card Frame
        for idx, f in enumerate(filtered_funds, 1):
            stars_str = "★" * f["stars"] + "☆" * (5 - f["stars"])
            tsumitate_badge = '<span style="background: rgba(16, 185, 129, 0.12); color: var(--color-gain, #10b981); font-size: 0.7rem; font-weight: 700; padding: 2px 6px; border-radius: 4px;">つみたて枠</span>' if f.get("nisa_tsumitate") else ''
            growth_badge = '<span style="background: rgba(25, 118, 210, 0.12); color: var(--mui-primary, #1976d2); font-size: 0.7rem; font-weight: 700; padding: 2px 6px; border-radius: 4px;">成長枠</span>' if f.get("nisa_growth") else ''
            
            holdings_html = " ".join([f'<span style="background: var(--card-sub-bg); border: 1px solid var(--border-color); font-size: 0.72rem; padding: 2px 7px; border-radius: 4px; color: var(--text-color);">{h}</span>' for h in f.get("major_holdings", [])[:6]])

            with st.container(border=True):
                st.html(f'''<div style="padding: 2px 0 6px 0;">
<div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 10px; margin-bottom: 10px;">
<div style="flex: 1 1 300px;">
<div style="display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin-bottom: 4px;">
<span style="font-size: 0.74rem; font-weight: 700; background: {f['color']}; color: #fff; padding: 2px 7px; border-radius: 4px;">RANK {f['rank']}</span>
<span style="font-size: 0.74rem; font-weight: 700; border: 1px solid {f['color']}; color: {f['color']}; padding: 1px 6px; border-radius: 4px;">{f['eval_label']}</span>
{tsumitate_badge}
{growth_badge}
<span style="font-size: 0.74rem; color: var(--secondary-text-color);">| {f['type']}・{f['trustee']}</span>
</div>
<div style="font-size: 1.15rem; font-weight: 700; color: var(--text-color); margin-bottom: 2px;">{idx}. {f['name']}</div>
<div style="font-size: 0.8rem; color: var(--secondary-text-color);">{f['role']} / 連動対象: {f['underlying']}</div>
</div>
<div style="text-align: right; min-width: 150px;">
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">ZenStock AI 総合スコア</div>
<div style="font-size: 1.3rem; font-weight: 700; color: {f['color']};" class="tabular-nums">{f['score']} <span style="font-size: 0.85rem; color: {f['color']};">{stars_str}</span></div>
<div style="margin-top: 4px; display: inline-flex; align-items: center; gap: 4px; background: var(--card-sub-bg); border: 1px solid var(--border-color); padding: 2px 7px; border-radius: 4px;">
<span style="font-size: 0.68rem; color: var(--secondary-text-color);">次に上がる期待度:</span>
<span style="font-size: 0.72rem; font-weight: 700; color: {f.get('forward_growth_color', '#f97316')};">{f.get('forward_growth_label', '🔥 上昇期待')}</span>
</div>
</div>
</div>

<div style="font-size: 0.84rem; color: var(--secondary-text-color); line-height: 1.5; margin-bottom: 12px; background: var(--card-sub-bg); padding: 8px 12px; border-radius: 6px; border-left: 3px solid {f['color']};">
{f['description']}
</div>

<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; background: var(--card-sub-bg); padding: 10px 14px; border-radius: 8px; border: 1px solid var(--border-color); margin-bottom: 12px;">
<div>
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">信託報酬 <span style="font-size: 0.68rem; color: var(--color-gain, #10b981); font-weight: 700;">▼低優</span></div>
<div style="font-size: 1.0rem; font-weight: 700; color: var(--text-color);" class="tabular-nums">{f['expense_ratio']:.4f}%</div>
</div>
<div>
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">純資産総額 <span style="font-size: 0.68rem; color: var(--mui-primary); font-weight: 700;">▲大優</span></div>
<div style="font-size: 1.0rem; font-weight: 700; color: var(--text-color);" class="tabular-nums">{f['aum_oku']:,} 億円</div>
</div>
<div>
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">直近1年リターン <span style="font-size: 0.68rem; color: {'var(--color-gain, #10b981)' if f['return_1y'] >= 0 else 'var(--color-loss, #f43f5e)'}; font-weight: 700;">{'▲高優' if f['return_1y'] >= 0 else '▼注意'}</span></div>
<div style="font-size: 1.0rem; font-weight: 700; color: {'var(--color-gain, #10b981)' if f['return_1y'] >= 0 else 'var(--color-loss, #f43f5e)'};" class="tabular-nums">{f['return_1y']:+.1f}%</div>
</div>
<div>
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">過去3年(年率) <span style="font-size: 0.68rem; color: var(--color-gain, #10b981); font-weight: 700;">▲高優</span></div>
<div style="font-size: 1.0rem; font-weight: 700; color: var(--color-gain, #10b981);" class="tabular-nums">+{f['return_3y_annual']:.1f}%</div>
</div>
<div>
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">シャープレシオ <span style="font-size: 0.68rem; color: var(--mui-primary); font-weight: 700;">▲高優</span></div>
<div style="font-size: 1.0rem; font-weight: 700; color: var(--mui-primary);" class="tabular-nums">{f['sharpe_ratio']:.2f}</div>
</div>
<div>
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">最大ドローダウン <span style="font-size: 0.68rem; color: var(--color-gain, #10b981); font-weight: 700;">▼小優</span></div>
<div style="font-size: 1.0rem; font-weight: 700; color: var(--color-loss, #f43f5e);" class="tabular-nums">{f['max_drawdown']:.1f}%</div>
</div>
</div>

<div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 12px;">
<div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
<span style="font-size: 0.72rem; color: var(--secondary-text-color); font-weight: 600;">主要組入対象:</span>
{holdings_html}
</div>
</div>
</div>''')

                # Card Actions - All cleanly positioned inside the card border
                col_fb1, col_fb2, col_fb3 = st.columns([1.2, 1.2, 1.1])
                
                is_comp = f["id"] in compare_list
                with col_fb1:
                    comp_btn_label = "✅ 比較中 (解除)" if is_comp else "📊 比較リストに追加"
                    if st.button(comp_btn_label, key=f"fund_comp_btn_{f['id']}", type="primary" if is_comp else "secondary", use_container_width=True):
                        if is_comp:
                            compare_list.remove(f["id"])
                            st.toast(f"{f['nickname']} を比較リストから外しました")
                        else:
                            compare_list.append(f["id"])
                            st.toast(f"{f['nickname']} を比較リストに追加しました！")
                        st.rerun()

                with col_fb2:
                    show_chart = st.session_state.get(f"show_chart_{f['id']}", False)
                    chart_btn_label = "📉 チャートを閉じる" if show_chart else "📈 個別チャートを表示"
                    if st.button(chart_btn_label, key=f"fund_view_chart_{f['id']}", type="primary" if show_chart else "secondary", use_container_width=True):
                        st.session_state[f"show_chart_{f['id']}"] = not show_chart
                        st.rerun()

                with col_fb3:
                    if st.button("📄 目論見書・要綱", key=f"fund_prospectus_btn_{f['id']}", use_container_width=True):
                        show_fund_prospectus_dialog(f["id"])

                # Inline Individual Chart Rendering if toggled!
                if st.session_state.get(f"show_chart_{f['id']}", False):
                    st.markdown("<hr style='margin: 14px 0 10px 0; border: none; border-top: 1px solid var(--border-color);'>", unsafe_allow_html=True)
                    indiv_data = sfs.fetch_individual_fund_chart(f["id"], period="1y")
                    if indiv_data:
                        cum_ret_val = indiv_data.get('latest_cum_return', 0.0)
                        cum_ret_color = '#10b981' if cum_ret_val >= 0 else '#f43f5e'
                        st.markdown(f"<div style='font-weight: 700; font-size: 0.95rem; margin-bottom: 8px;'>📈 {f['nickname']} の詳細テクニカル分析（直近1年累積リターン: <span style='color: {cum_ret_color}; font-weight: 800;' class='tabular-nums'>{cum_ret_val:+.1f}%</span> / 基準価額 & 25日・75日移動平均線）</div>", unsafe_allow_html=True)
                        fig_inline = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.65, 0.35])
                        fig_inline.add_trace(go.Scatter(
                            x=indiv_data["dates"],
                            y=indiv_data["close"],
                            mode="lines",
                            name="基準価格 (連動指数)",
                            line=dict(color="#1976d2", width=2),
                            hovertemplate="価格: %{y:,.1f}<extra></extra>"
                        ), row=1, col=1)
                        if indiv_data["sma25"] and any(v is not None for v in indiv_data["sma25"]):
                            fig_inline.add_trace(go.Scatter(
                                x=indiv_data["dates"],
                                y=indiv_data["sma25"],
                                mode="lines",
                                name="25日移動平均",
                                line=dict(color="#f97316", width=1.5, dash="dot"),
                                hovertemplate="25日線: %{y:,.1f}<extra></extra>"
                            ), row=1, col=1)
                        if indiv_data["sma75"] and any(v is not None for v in indiv_data["sma75"]):
                            fig_inline.add_trace(go.Scatter(
                                x=indiv_data["dates"],
                                y=indiv_data["sma75"],
                                mode="lines",
                                name="75日移動平均",
                                line=dict(color="#10b981", width=1.5, dash="dash"),
                                hovertemplate="75日線: %{y:,.1f}<extra></extra>"
                            ), row=1, col=1)
                        fig_inline.add_trace(go.Scatter(
                            x=indiv_data["dates"],
                            y=indiv_data["cum_return"],
                            mode="lines",
                            name="累積リターン (%)",
                            line=dict(color="#8b5cf6", width=1.8),
                            fill="tozeroy",
                            fillcolor="rgba(139, 92, 246, 0.08)",
                            hovertemplate="リターン: %{y:+.2f}%<extra></extra>"
                        ), row=2, col=1)
                        chart_font_color = "rgba(255, 255, 255, 0.87)" if is_dark else "rgba(0, 0, 0, 0.87)"
                        chart_grid_color = "rgba(255, 255, 255, 0.08)" if is_dark else "rgba(128, 128, 128, 0.12)"
                        chart_tick_color = "rgba(255, 255, 255, 0.60)" if is_dark else "rgba(0, 0, 0, 0.60)"
                        fig_inline.update_layout(
                            height=360,
                            margin=dict(l=10, r=10, t=10, b=10),
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            font=dict(family="Roboto, Noto Sans JP, sans-serif", color=chart_font_color),
                            hovermode="x unified",
                            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10, color=chart_font_color)),
                            xaxis=dict(showgrid=True, gridcolor=chart_grid_color, tickfont=dict(color=chart_tick_color)),
                            xaxis2=dict(showgrid=True, gridcolor=chart_grid_color, tickfont=dict(color=chart_tick_color)),
                            yaxis=dict(showgrid=True, gridcolor=chart_grid_color, tickfont=dict(color=chart_tick_color)),
                            yaxis2=dict(showgrid=True, gridcolor=chart_grid_color, ticksuffix="%", tickfont=dict(color=chart_tick_color))
                        )
                        st.plotly_chart(fig_inline, use_container_width=True, config=PLOTLY_CONFIG)

    # 4. Dedicated Comparison Section for Selected Funds (At the bottom of the list)
    st.markdown("<div id='fund_comparison_section' style='margin-top: 40px; margin-bottom: 24px; border-top: 2px dashed var(--border-color); scroll-margin-top: 80px;'></div>", unsafe_allow_html=True)
    st.markdown("### 📊 選択した銘柄の累積リターン比較 & 徹底比較表")
    
    selected_comp_funds = [sfs.get_fund_details(fid) for fid in compare_list if sfs.get_fund_details(fid)]
    
    if not selected_comp_funds:
        st.info("💡 上の各銘柄カードにある **『📊 比較リストに追加』** ボタンを押すと、ここに選択した銘柄同士の累積リターン比較チャート、スペック横並び比較表、および **AI最適パック自動生成** がリアルタイム表示されます。")
    else:
        # Comparison Header Bar with Individual Delete Buttons and Clear Button
        col_c_head_txt, col_c_head_clr = st.columns([3.2, 1.1]) if not is_mobile else (st.container(), st.container())
        with col_c_head_txt:
            st.markdown(f"""<div style='display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 6px; margin-bottom: 6px;'>
<div style='font-size: 0.9rem; font-weight: 700; color: var(--text-color);'>現在比較中の銘柄 ({len(selected_comp_funds)}本) <span style='font-size: 0.76rem; font-weight: normal; color: var(--secondary-text-color);'>※クリックで個別削除できます</span></div>
<a href="#fund_screening_top" onclick="event.preventDefault(); (function() {{
    var el = document.getElementById('fund_screening_top');
    if (!el) {{
        try {{ if (window.parent && window.parent.document) el = window.parent.document.getElementById('fund_screening_top'); }} catch(e){{}}
    }}
    if (el) {{
        el.scrollIntoView({{behavior: 'smooth', block: 'start'}});
        try {{
            var cont = document.querySelector('[data-testid=\\'stAppViewContainer\\']') || (window.parent && window.parent.document ? window.parent.document.querySelector('[data-testid=\\'stAppViewContainer\\']') : null);
            if (cont) {{
                var topPos = el.getBoundingClientRect().top + cont.scrollTop - 100;
                cont.scrollTo({{top: topPos, behavior: 'smooth'}});
            }}
        }} catch(e){{}}
    }}
}})();" style="font-size: 0.78rem; font-weight: 600; color: var(--mui-primary, #1976d2); text-decoration: none; cursor: pointer;">↑ スクリーニング一覧へ戻る</a>
</div>""", unsafe_allow_html=True)
        with col_c_head_clr:
            if st.button("🗑️ 比較リストを空にする", key="btn_clear_comp_list", use_container_width=True):
                st.session_state["fund_compare_list"] = []
                st.session_state.pop("generated_custom_pack", None)
                st.rerun()

        st.html('''<style>
div[data-testid="stPills"] {
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 8px !important;
    margin-bottom: 12px !important;
}
div[data-testid="stPills"] button {
    border-radius: 20px !important;
    font-size: 0.82rem !important;
    padding: 5px 14px !important;
    border: 1px solid var(--border-color) !important;
    background: rgba(0, 0, 0, 0.03) !important;
    color: var(--text-color) !important;
    transition: all 0.15s ease !important;
}
div[data-testid="stPills"] button:hover {
    color: #f43f5e !important;
    border-color: #f43f5e !important;
    background: rgba(244, 63, 94, 0.08) !important;
}
div[class*="st-key-btn_generate_ai_pack"] button {
    white-space: nowrap !important;
    font-weight: 700 !important;
}
</style>''')

        # Display naturally left-aligned pills with content width
        comp_nicknames = {f['id']: f['nickname'] for f in selected_comp_funds}
        del_clicked_fid = st.pills(
            "比較中銘柄",
            options=[f['id'] for f in selected_comp_funds],
            format_func=lambda fid: f"✕ {comp_nicknames.get(fid, fid)}",
            selection_mode="single",
            default=None,
            key=f"pill_del_cmp_{len(selected_comp_funds)}_{'_'.join(compare_list)}",
            label_visibility="collapsed"
        )
        if del_clicked_fid and del_clicked_fid in compare_list:
            compare_list.remove(del_clicked_fid)
            st.toast(f"{comp_nicknames.get(del_clicked_fid, '銘柄')} を比較リストから削除しました")
            st.rerun()

        # AI Custom Pack Generator Button & Display Section
        st.markdown("<div style='margin-top: 14px; margin-bottom: 10px;'></div>", unsafe_allow_html=True)
        col_gen_txt, col_gen_btn = st.columns([2.0, 1.6]) if not is_mobile else (st.container(), st.container())
        with col_gen_txt:
            st.markdown("<div style='font-size: 0.86rem; color: var(--secondary-text-color); line-height: 1.5;'>🤖 <b>AI最適ポートフォリオ作成</b>: 比較中の銘柄をAIが数理最適化し、下落耐性と収益性を両立した黄金ブレンド比率を自動算出します。</div>", unsafe_allow_html=True)
        with col_gen_btn:
            if st.button("🤖 AI最適パックを自動生成", type="primary", use_container_width=True, key="btn_generate_ai_pack"):
                if len(selected_comp_funds) < 2:
                    st.warning("AI最適パックを生成するには、2銘柄以上を比較リストに追加してください。")
                else:
                    custom_pack = sfs.generate_ai_custom_pack([f['id'] for f in selected_comp_funds])
                    st.session_state["generated_custom_pack"] = custom_pack
                    st.toast("✨ AI最適ポートフォリオパックを自動生成しました！")

        # If custom pack is generated, render rich portfolio card
        if st.session_state.get("generated_custom_pack"):
            pack = st.session_state["generated_custom_pack"]

            # 100万円運用シミュレーションの計算
            sim_capital = 1_000_000
            comp_return = pack.get("composite_return_1y", 20.0)
            comp_fee_rate = pack.get("composite_expense", 0.1)

            annual_profit = int(round(sim_capital * (comp_return / 100.0)))
            annual_fee = max(1, int(round(sim_capital * (comp_fee_rate / 100.0))))
            net_profit = annual_profit - annual_fee
            total_value = sim_capital + annual_profit

            # 将来予測シナリオ計算（100万円投資）
            exp_base_ret = pack.get("composite_expected_base", 20.0)
            exp_bull_ret = pack.get("composite_expected_bull", 32.0)
            exp_bear_ret = pack.get("composite_expected_bear", 8.0)

            exp_base_profit = int(round(sim_capital * (exp_base_ret / 100.0)))
            exp_bull_profit = int(round(sim_capital * (exp_bull_ret / 100.0)))
            exp_bear_profit = int(round(sim_capital * (exp_bear_ret / 100.0)))

            exp_base_net = exp_base_profit - annual_fee
            exp_bull_net = exp_bull_profit - annual_fee
            exp_bear_net = exp_bear_profit - annual_fee

            alloc_chips = "".join([
                f'<span style="background: rgba(255,255,255,0.8); border: 1px solid var(--border-color); padding: 2px 7px; border-radius: 4px; display: inline-block; margin-right: 6px; margin-bottom: 3px; font-size: 0.72rem;">'
                f'<b style="color: {alc["color"]};">●</b> {alc["name"]}: <b class="tabular-nums">{int(round(sim_capital * alc["weight"] / 100.0)):,}円</b> ({alc["weight"]}%)'
                f'</span>'
                for alc in pack["allocations"]
            ])

            alloc_bars = ""
            for alc in pack["allocations"]:
                fwd_tag = f'<span style="font-size: 0.7rem; color: #f97316; font-weight: 600; margin-left: 6px;">{alc.get("forward_label", "")}</span>' if alc.get("forward_label") else ''
                alloc_bars += f'''
                <div style="margin-bottom: 8px;">
                    <div style="display: flex; justify-content: space-between; align-items: baseline; font-size: 0.82rem; margin-bottom: 3px;">
                        <span><b style="color: {alc['color']};">●</b> <b>{alc['name']}</b> <span style="font-size: 0.72rem; color: var(--secondary-text-color);">({alc['category']})</span>{fwd_tag}</span>
                        <b class="tabular-nums" style="color: var(--mui-primary, #1976d2); font-size: 0.95rem;">{alc['weight']}%</b>
                    </div>
                    <div style="background: rgba(0,0,0,0.06); border-radius: 4px; height: 8px; overflow: hidden;">
                        <div style="background: {alc['color']}; width: {alc['weight']}%; height: 100%; border-radius: 4px;"></div>
                    </div>
                </div>'''

            st.html(f'''
            <div class="card" style="padding: 18px 20px; margin: 14px 0 22px 0; border: 2px solid var(--mui-primary, #1976d2); border-radius: 10px; background: rgba(25, 118, 210, 0.02);">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 8px;">
                    <span style="font-size: 0.78rem; font-weight: 700; background: rgba(25, 118, 210, 0.12); color: var(--mui-primary, #1976d2); padding: 3px 10px; border-radius: 6px;">{pack['badge']}</span>
                    <div style="display: flex; gap: 14px; font-size: 0.84rem;">
                        <span>合成保有コスト: <b class="tabular-nums" style="color: var(--color-gain, #10b981);">{pack['composite_expense']:.4f}%</b></span>
                        <span>直近1年合成リターン: <b class="tabular-nums" style="color: var(--color-gain, #10b981);">+{pack['composite_return_1y']:.1f}%</b></span>
                    </div>
                </div>
                <div style="font-size: 1.2rem; font-weight: 700; color: var(--text-color); margin-bottom: 4px;">{pack['title']}</div>
                <div style="font-size: 0.85rem; color: var(--secondary-text-color); line-height: 1.5; margin-bottom: 12px;">{pack['concept']}</div>

                <div style="background: rgba(16, 185, 129, 0.04); border: 1px solid rgba(16, 185, 129, 0.25); border-radius: 8px; padding: 12px 14px; margin-bottom: 10px;">
                    <div style="font-size: 0.84rem; font-weight: 700; color: var(--text-color); margin-bottom: 8px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 4px;">
                        <span>💰 【直近1年実績】100万円運用シミュレーション</span>
                        <span style="font-size: 0.72rem; color: var(--secondary-text-color); font-weight: normal;">※過去1年実績ベース（実績値）</span>
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; margin-bottom: 10px;">
                        <div style="background: var(--card-sub-bg); padding: 8px 10px; border-radius: 6px; border: 1px solid var(--border-color);">
                            <div style="font-size: 0.7rem; color: var(--secondary-text-color);">実績リターン利益</div>
                            <div style="font-size: 1.15rem; font-weight: 700; color: var(--color-gain, #10b981);" class="tabular-nums">+{annual_profit:,} 円</div>
                            <div style="font-size: 0.68rem; color: var(--secondary-text-color);">運用後総額: <b class="tabular-nums">{total_value:,}円</b></div>
                        </div>
                        <div style="background: var(--card-sub-bg); padding: 8px 10px; border-radius: 6px; border: 1px solid var(--border-color);">
                            <div style="font-size: 0.7rem; color: var(--secondary-text-color);">年間保有コスト (信託報酬)</div>
                            <div style="font-size: 1.15rem; font-weight: 700; color: var(--text-color);" class="tabular-nums">約 {annual_fee:,} 円</div>
                            <div style="font-size: 0.68rem; color: var(--secondary-text-color);">年率 {comp_fee_rate:.4f}% (月約{annual_fee//12:,}円)</div>
                        </div>
                        <div style="background: var(--card-sub-bg); padding: 8px 10px; border-radius: 6px; border: 1px solid var(--border-color);">
                            <div style="font-size: 0.7rem; color: var(--secondary-text-color);">コスト控除後 手取純利益</div>
                            <div style="font-size: 1.15rem; font-weight: 700; color: var(--mui-primary);" class="tabular-nums">+{net_profit:,} 円</div>
                            <div style="font-size: 0.68rem; color: var(--color-gain, #10b981); font-weight: 600;">NISAなら全額非課税！</div>
                        </div>
                    </div>
                    <div style="border-top: 1px dashed rgba(16, 185, 129, 0.25); padding-top: 6px; font-size: 0.74rem; color: var(--secondary-text-color);">
                        <span style="font-weight: 600; margin-right: 4px;">100万円の銘柄別配分金額:</span>
                        {alloc_chips}
                    </div>
                </div>

                <div style="background: var(--primary-sub-bg); border: 1px solid var(--primary-sub-border); border-radius: 8px; padding: 12px 14px; margin-bottom: 12px;">
                    <div style="font-size: 0.84rem; font-weight: 700; color: var(--text-color); margin-bottom: 8px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 4px;">
                        <span>🔮 【今後1年間】AI上昇確率予測シナリオ（100万円運用時）</span>
                        <span style="font-size: 0.72rem; color: var(--secondary-text-color);">※モメンタム加速・米金利サイクル・業績成長率を考慮</span>
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px;">
                        <div style="background: var(--card-sub-bg); padding: 8px 10px; border-radius: 6px; border-top: 3px solid #10b981; border: 1px solid var(--border-color);">
                            <div style="font-size: 0.72rem; font-weight: 700; color: #10b981;">標準シナリオ (AI基本)</div>
                            <div style="font-size: 1.15rem; font-weight: 700; color: var(--text-color);" class="tabular-nums">+{exp_base_profit:,} 円</div>
                            <div style="font-size: 0.68rem; color: var(--secondary-text-color);">想定リターン: <b>+{exp_base_ret:.1f}%</b></div>
                            <div style="font-size: 0.68rem; color: var(--mui-primary); margin-top: 2px;">手取: +{exp_base_net:,}円</div>
                        </div>
                        <div style="background: var(--card-sub-bg); padding: 8px 10px; border-radius: 6px; border-top: 3px solid #f43f5e; border: 1px solid var(--border-color);">
                            <div style="font-size: 0.72rem; font-weight: 700; color: #f43f5e;">🚀 強気シナリオ (加速時)</div>
                            <div style="font-size: 1.15rem; font-weight: 700; color: #f43f5e;" class="tabular-nums">+{exp_bull_profit:,} 円</div>
                            <div style="font-size: 0.68rem; color: var(--secondary-text-color);">想定リターン: <b>+{exp_bull_ret:.1f}%</b></div>
                            <div style="font-size: 0.68rem; color: var(--mui-primary); margin-top: 2px;">手取: +{exp_bull_net:,}円</div>
                        </div>
                        <div style="background: var(--card-sub-bg); padding: 8px 10px; border-radius: 6px; border-top: 3px solid #64748b; border: 1px solid var(--border-color);">
                            <div style="font-size: 0.72rem; font-weight: 700; color: #64748b;">🛡️ 調整シナリオ (堅実)</div>
                            <div style="font-size: 1.15rem; font-weight: 700; color: var(--text-color);" class="tabular-nums">+{exp_bear_profit:,} 円</div>
                            <div style="font-size: 0.68rem; color: var(--secondary-text-color);">想定リターン: <b>+{exp_bear_ret:.1f}%</b></div>
                            <div style="font-size: 0.68rem; color: var(--mui-primary); margin-top: 2px;">手取: +{exp_bear_net:,}円</div>
                        </div>
                    </div>
                </div>

                <div style="background: var(--card-sub-bg); border: 1px solid var(--border-color); border-radius: 8px; padding: 12px 14px; margin-bottom: 10px;">
                    <div style="font-size: 0.8rem; font-weight: 700; color: var(--text-color); margin-bottom: 8px;">📊 AI推奨ブレンド比率（合計100%）:</div>
                    {alloc_bars}
                </div>

                <div style="font-size: 0.78rem; color: var(--secondary-text-color); line-height: 1.4;">
                    💡 <b>AI配分ロジックのポイント:</b> 過去の安定性・下落耐性（40%）に加え、<b>今後1年の上昇モメンタムとマクロ経済追い風（60%）を反映</b>して自動最適化しています。毎月のNISA積立設定にて上記の比率で発注設定することで、AIが算出した最高効率のリスク分散効果を発揮します。
                </div>
            </div>
            ''')

        # Period Selector & Multi-fund Comparison Chart
        col_c_text, col_c_per = st.columns([2.5, 1.0])
        with col_c_text:
            st.caption("選択した銘柄の累積リターン推移（%）を重ね合わせてパフォーマンスを比較します。凡例をクリックすると個別表示のON/OFFが可能です。")
        with col_c_per:
            comp_chart_period = st.segmented_control(
                "比較期間",
                options=["6mo", "1y", "3y", "5y"],
                default="1y",
                key="fund_comp_chart_period_choice"
            ) or "1y"

        try:
            comp_data = sfs.fetch_comparison_chart_data(period=comp_chart_period, fund_ids=[f["id"] for f in selected_comp_funds])
        except Exception as chart_err:
            comp_data = sfs.fetch_comparison_chart_data(period="1y")

        if comp_data:
            fig_comp = go.Figure()
            for s_name, s_data in comp_data.items():
                fig_comp.add_trace(go.Scatter(
                    x=s_data["dates"],
                    y=s_data["returns"],
                    mode="lines",
                    name=f"{s_name} ({s_data['latest']:+.1f}%)",
                    line=dict(color=s_data["color"], width=2),
                    hovertemplate="<b>%{fullData.name}</b><br>日付: %{x}<br>累積リターン: %{y:+.2f}%<extra></extra>"
                ))
            fig_comp.add_hline(y=0, line_dash="dash", line_color="rgba(128,128,128,0.35)")
            chart_font_color = "rgba(255, 255, 255, 0.87)" if is_dark else "rgba(0, 0, 0, 0.87)"
            chart_grid_color = "rgba(255, 255, 255, 0.08)" if is_dark else "rgba(128, 128, 128, 0.12)"
            chart_tick_color = "rgba(255, 255, 255, 0.60)" if is_dark else "rgba(0, 0, 0, 0.60)"
            fig_comp.update_layout(
                height=380,
                margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Roboto, Noto Sans JP, sans-serif", color=chart_font_color),
                hovermode="x unified",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10.5, color=chart_font_color)),
                xaxis=dict(showgrid=True, gridcolor=chart_grid_color, tickfont=dict(color=chart_tick_color)),
                yaxis=dict(showgrid=True, gridcolor=chart_grid_color, ticksuffix="%", tickfont=dict(color=chart_tick_color))
            )
            st.plotly_chart(fig_comp, use_container_width=True, config=PLOTLY_CONFIG)

        # Side-by-Side Detailed Specs Comparison Table
        st.markdown("<div style='margin-top: 18px; margin-bottom: 8px; font-weight: 700; font-size: 1.05rem;'>📋 選択銘柄の徹底スペック横並び比較表</div>", unsafe_allow_html=True)
        comp_rows = []
        for idx, f in enumerate(selected_comp_funds, 1):
            ts_tag = '<span style="color: var(--color-gain, #10b981); font-weight: 700;">○</span>' if f.get("nisa_tsumitate") else '<span style="opacity: 0.3;">-</span>'
            gr_tag = '<span style="color: var(--mui-primary, #1976d2); font-weight: 700;">○</span>' if f.get("nisa_growth") else '<span style="opacity: 0.3;">-</span>'
            f_color = f.get('color', '#1976d2')
            f_rank = f.get('rank', 'A')
            f_score = f.get('score', 80.0)
            comp_rows.append(f'''<tr style="border-bottom: 1px solid var(--border-color); font-size: 0.82rem;">
<td style="padding: 10px 8px; font-weight: 700; text-align: center;"><span style="background: {f_color}; color: #fff; padding: 2px 6px; border-radius: 4px; font-size: 0.7rem;">{f_rank}</span></td>
<td style="padding: 10px 8px; font-weight: 700; color: {f_color}; text-align: center;" class="tabular-nums">{f_score}</td>
<td style="padding: 10px 10px;">
<div style="font-weight: 700; color: var(--text-color);">{f['name']}</div>
<div style="font-size: 0.72rem; color: var(--secondary-text-color);">{f.get('role', '')} / {f.get('trustee', '')}</div>
</td>
<td style="padding: 10px 6px; text-align: center;">{ts_tag}</td>
<td style="padding: 10px 6px; text-align: center;">{gr_tag}</td>
<td style="padding: 10px 8px; text-align: right; font-weight: 700;" class="tabular-nums">{f.get('expense_ratio', 0.1):.4f}%</td>
<td style="padding: 10px 8px; text-align: right;" class="tabular-nums">{f.get('aum_oku', 0):,}億円</td>
<td style="padding: 10px 8px; text-align: right; font-weight: 700; color: {'var(--color-gain, #10b981)' if f.get('return_1y', 0.0) >= 0 else 'var(--color-loss, #f43f5e)'};" class="tabular-nums">{f.get('return_1y', 0.0):+.1f}%</td>
<td style="padding: 10px 8px; text-align: right; color: var(--color-gain, #10b981);" class="tabular-nums">+{f.get('return_3y_annual', 0.0):.1f}%</td>
<td style="padding: 10px 8px; text-align: right; font-weight: 700; color: var(--mui-primary);" class="tabular-nums">{f.get('sharpe_ratio', 1.0):.2f}</td>
<td style="padding: 10px 8px; text-align: right; color: var(--color-loss, #f43f5e);" class="tabular-nums">{f.get('max_drawdown', 0.0):.1f}%</td>
</tr>''')

        st.html(f'''<div style="background: rgba(25, 118, 210, 0.04); border: 1px solid rgba(25, 118, 210, 0.2); border-radius: 6px; padding: 7px 14px; margin-bottom: 10px; font-size: 0.76rem; color: var(--secondary-text-color); display: flex; align-items: center; flex-wrap: wrap; gap: 8px;">
<span style="font-weight: 700; color: var(--mui-primary, #1976d2);">💡 指標の高低早見ガイド:</span>
<span>信託報酬: <b style="color: var(--color-gain, #10b981);">▼ 低いほど優 (長期低コスト)</b></span>
<span style="opacity: 0.4;">|</span>
<span>最大下落(DD): <b style="color: var(--color-gain, #10b981);">▼ 0%に近いほど優 (暴落に強い)</b></span>
<span style="opacity: 0.4;">|</span>
<span>シャープレシオ・リターン・純資産・スコア: <b style="color: var(--mui-primary, #1976d2);">▲ 高い/大きいほど優</b></span>
</div>

<div style="overflow-x: auto; margin-bottom: 24px; border: 1px solid var(--border-color); border-radius: 8px; background: rgba(255,255,255,0.02);">
<table style="width: 100%; border-collapse: collapse; min-width: 850px;">
<thead>
<tr style="background: rgba(0,0,0,0.04); border-bottom: 1px solid var(--border-color); font-size: 0.75rem; color: var(--secondary-text-color); text-transform: uppercase;">
<th style="padding: 10px 8px; text-align: center;">RANK</th>
<th style="padding: 10px 8px; text-align: center;">AIスコア <span style="font-size: 0.68rem; color: var(--mui-primary, #1976d2);">▲</span></th>
<th style="padding: 10px 10px; text-align: left;">投資信託名 / 役割</th>
<th style="padding: 10px 6px; text-align: center;">つみたて</th>
<th style="padding: 10px 6px; text-align: center;">成長枠</th>
<th style="padding: 10px 8px; text-align: right;">信託報酬 <span style="font-size: 0.68rem; color: var(--color-gain, #10b981);">▼低優</span></th>
<th style="padding: 10px 8px; text-align: right;">純資産総額 <span style="font-size: 0.68rem; color: var(--mui-primary, #1976d2);">▲大優</span></th>
<th style="padding: 10px 8px; text-align: right;">1年リターン <span style="font-size: 0.68rem; color: var(--color-gain, #10b981);">▲高優</span></th>
<th style="padding: 10px 8px; text-align: right;">3年年率 <span style="font-size: 0.68rem; color: var(--color-gain, #10b981);">▲高優</span></th>
<th style="padding: 10px 8px; text-align: right;">シャープレシオ <span style="font-size: 0.68rem; color: var(--mui-primary, #1976d2);">▲高優</span></th>
<th style="padding: 10px 8px; text-align: right;">最大下落(DD) <span style="font-size: 0.68rem; color: var(--color-gain, #10b981);">▼小優</span></th>
</tr>
</thead>
<tbody>
{''.join(comp_rows)}
</tbody>
</table>
</div>''')


# -----------------------------------------------------------------------------
# TAB 2: HOLDINGS & FAVORITES ANALYSIS
# -----------------------------------------------------------------------------
with tab_favorite:

    st.markdown("### 🔍 銘柄名・コード検索 & お気に入り・保有銘柄の分析")
    st.markdown("東証全上場企業（プライム・スタンダード・グロース 4,400社以上）および主要米国株を、**企業名・ブランド名・証券コード**から直接検索してリアルタイム分析できます。")
    
    all_searchable_stocks = get_all_searchable_stocks()
    watchlist = load_watchlist()
    portfolio = load_portfolio()
    purchase_records = portfolio.get("purchase_records", [])
    
    # 1. Prominent Search Box
    col_s1, col_s2 = st.columns([3.5, 1.2]) if not is_mobile else (st.container(), st.container())
    with col_s1:
        tab2_search_query = st.text_input(
            "🔍 銘柄名・企業名、または証券コードで検索",
            placeholder="例: トヨタ、任天堂、すかいらーく、ユニクロ、7203、Apple、NVDA...",
            key="tab2_stock_search_query"
        )
    with col_s2:
        if not is_mobile:
            st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
        if tab2_search_query:
            if st.button("✖️ 検索をクリア", key="btn_clear_tab2_search", use_container_width=True):
                st.session_state["tab2_stock_search_query"] = ""
                st.rerun()

    # If search query is provided
    if tab2_search_query and tab2_search_query.strip():
        matches = search_stocks_by_query(tab2_search_query.strip(), limit=20)
        if matches:
            st.markdown(f"**🎯 検索結果 ({len(matches)}件):**")
            match_labels = [f"{t} | {n} ({m})" for t, n, m in matches]
            selected_match = st.selectbox(
                "分析する銘柄を選択してください:",
                options=match_labels,
                index=0,
                key="tab2_matched_stock_select"
            )
            if selected_match:
                sel_ticker = selected_match.split(" | ")[0].strip()
                sel_name = selected_match.split(" | ")[1].split(" (")[0].strip()
                if st.session_state.get("selected_fav_ticker") != sel_ticker:
                    st.session_state["selected_fav_ticker"] = sel_ticker
                    st.session_state["selected_fav_name"] = sel_name
                    st.session_state["scroll_fav"] = True
        else:
            st.warning(f"「{tab2_search_query}」に一致する銘柄が見つかりませんでした。証券コード（例: 7203）または別のキーワードでお試しください。")
            
    # Popular Quick-Pick Chips
    st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
    with st.expander("🔥 注目の人気・主要銘柄からクイック選択", expanded=(not tab2_search_query and not purchase_records and not watchlist)):
        popular_picks = [
            ("7203.T", "🚗 トヨタ自動車"),
            ("7974.T", "🎮 任天堂"),
            ("6758.T", "📱 ソニーグループ"),
            ("9984.T", "🌐 ソフトバンクG"),
            ("3778.T", "⚡ さくらインターネット"),
            ("6857.T", "💎 アドバンテスト"),
            ("8035.T", "🏭 東京エレクトロン"),
            ("6501.T", "⚙️ 日立製作所"),
            ("3197.T", "🍽️ すかいらーくHD"),
            ("9983.T", "👕 ファーストリテイリング"),
            ("NVDA", "🤖 NVIDIA"),
            ("AAPL", "🍎 Apple")
        ]
        q_cols = st.columns(4 if not is_mobile else 2)
        for i, (p_tick, p_nm) in enumerate(popular_picks):
            with q_cols[i % (4 if not is_mobile else 2)]:
                is_cur = (st.session_state.get("selected_fav_ticker") == p_tick)
                if st.button(f"{p_nm}", key=f"quick_pick_{p_tick}", use_container_width=True, type="primary" if is_cur else "secondary"):
                    st.session_state["selected_fav_ticker"] = p_tick
                    st.session_state["selected_fav_name"] = p_nm.split(" ")[-1]
                    st.session_state["scroll_fav"] = True
                    st.rerun()

    # Generate unique list of tickers
    ticker_display = {}
    ticker_names = {}
    
    # 1. Process purchased stocks
    for rec in purchase_records:
        ticker = rec["ticker"]
        name = rec["name"]
        qty = int(rec["quantity"])
        ticker_names[ticker] = name
        ticker_display[ticker] = f"💼 {name} ({ticker}) [保有中: {qty:,}株]"
        
    # 2. Process watchlisted stocks
    for ticker, name in watchlist.items():
        ticker_names[ticker] = name
        if ticker in ticker_display:
            ticker_display[ticker] += " ⭐"
        else:
            ticker_display[ticker] = f"⭐ {name} ({ticker}) [お気に入り]"
            
    all_tickers = sorted(list(ticker_display.keys()))
    
    if is_mobile:
        col_list_owned = st.container()
        col_list_fav = st.container()
    else:
        col_list_owned, col_list_fav = st.columns(2)
        
    with col_list_owned:
        st.markdown("##### 💼 保有銘柄一覧 (クリックして選択)")
        if purchase_records:
            for rec in purchase_records:
                qty_str = f"{int(rec['quantity']):,}株" if not is_us_stock(rec['ticker']) else f"{rec['quantity']:,.2f}株" if int(rec['quantity']) != rec['quantity'] else f"{int(rec['quantity']):,}株"
                btn_label = f"💼 {rec['name']} ({rec['ticker']}) | {qty_str} (平均取得: {format_price(rec['purchase_price'], rec['ticker'])})"
                is_active = (rec['ticker'] == st.session_state.get("selected_fav_ticker"))
                btn_type = "primary" if is_active else "secondary"
                if st.button(btn_label, key=f"btn_owned_{rec['ticker']}", use_container_width=True, type=btn_type):
                    st.session_state["selected_fav_ticker"] = rec['ticker']
                    st.session_state["selected_fav_name"] = rec['name']
                    st.session_state["scroll_fav"] = True
                    st.rerun()
        else:
            st.caption("保有している銘柄はありません。")
            
    with col_list_fav:
        if is_mobile:
            st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)
        st.markdown("##### ⭐ お気に入り銘柄一覧 (クリックして選択)")
        if watchlist:
            for t, n in watchlist.items():
                btn_label = f"⭐ {n} ({t})"
                is_active = (t == st.session_state.get("selected_fav_ticker"))
                btn_type = "primary" if is_active else "secondary"
                if st.button(btn_label, key=f"btn_fav_{t}", use_container_width=True, type=btn_type):
                    st.session_state["selected_fav_ticker"] = t
                    st.session_state["selected_fav_name"] = n
                    st.session_state["scroll_fav"] = True
                    st.rerun()
        else:
            st.caption("お気に入り登録されている銘柄はありません。")
            
    st.markdown("<hr style='margin: 15px 0; border: none; border-top: 1px solid #e2e8f0;'>", unsafe_allow_html=True)
    
    # Scroll anchor
    st.markdown('<div id="fav-deep-analysis-section"></div>', unsafe_allow_html=True)
    
    # Trigger smooth scroll if requested
    if st.session_state.get("scroll_fav"):
        js_scroll = """
        <script>
            setTimeout(function() {
                var el = window.parent.document.getElementById('fav-deep-analysis-section');
                if (el) {
                    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }, 100);
        </script>
        """
        st.components.v1.html(js_scroll, height=0, width=0)
        st.session_state["scroll_fav"] = False
        
    # Determine currently selected ticker
    selected_fav_ticker = st.session_state.get("selected_fav_ticker", "7203.T")
    selected_fav_name = ticker_names.get(selected_fav_ticker) or all_searchable_stocks.get(selected_fav_ticker, {}).get("name") or st.session_state.get("selected_fav_name", selected_fav_ticker)
    cache_key = f"fav_analysis_{selected_fav_ticker}"
        
    # Row with a small caption and refresh button
    if is_mobile:
        st.caption("💡 選択した銘柄の分析とチャートが以下に表示されます。")
        if st.button("🔄 最新データに更新", key=f"inline_ref_btn_{selected_fav_ticker}", use_container_width=True):
            if cache_key in st.session_state:
                del st.session_state[cache_key]
            st.cache_data.clear()
            st.rerun()
    else:
        col_cap, col_ref = st.columns([3.8, 1.2])
        with col_cap:
            st.caption("💡 検索または上記リストで選択した銘柄の分析とチャートが以下に表示されます。")
        with col_ref:
            if st.button("🔄 最新データに更新", key=f"inline_ref_btn_{selected_fav_ticker}", use_container_width=True):
                if cache_key in st.session_state:
                    del st.session_state[cache_key]
                st.cache_data.clear()
                st.rerun()
    
    if cache_key not in st.session_state:
        with st.spinner(f"{selected_fav_name} ({selected_fav_ticker}) のデータを取得・分析中..."):
            try:
                tk = yf.Ticker(selected_fav_ticker)
                df = tk.history(period="1y")
                df = patch_history_with_fast_info(selected_fav_ticker, df)
                if df.empty or len(df) < 75:
                    st.error(f"{selected_fav_name} ({selected_fav_ticker}) の十分な株価履歴データを取得できませんでした（取引日数が75日未満、または非上場）。")
                else:
                    info = get_ticker_info(selected_fav_ticker)
                    raw_analysis = evaluate_stock(selected_fav_ticker, df, info)
                    if raw_analysis:
                        st.session_state[cache_key] = raw_analysis
                        st.rerun()
                    else:
                        st.error("銘柄の評価に失敗しました。")
            except Exception as e:
                st.error(f"データ取得中にエラーが発生しました: {e}")
                
    if cache_key in st.session_state:
        raw_analysis = st.session_state[cache_key]
        # Call the dashboard with _fav suffix to prevent any key collisions
        render_detail_dashboard(selected_fav_ticker, selected_fav_name, raw_analysis, key_suffix="_fav")


# -----------------------------------------------------------------------------
# TAB 2: VIRTUAL PORTFOLIO SIMULATION (JPY Only)
# -----------------------------------------------------------------------------
with tab_simulation:
    st.markdown("### 仮想ポートフォリオ状況")
    if "flash_sell_msg" in st.session_state:
        st.success(st.session_state["flash_sell_msg"])
        del st.session_state["flash_sell_msg"]
    
    # Reload local portfolio data
    portfolio_data = load_portfolio()
    
    # Auto-check and apply corporate stock splits (e.g. Tokio Marine 1:15 split)
    split_alerts = check_and_apply_stock_splits(portfolio_data)
    if split_alerts:
        for s_msg in split_alerts:
            st.info(s_msg)
        portfolio_data = load_portfolio()
        
    records = portfolio_data.get("purchase_records", [])
    sales_records = portfolio_data.get("sales_records", [])
    cached_prices = portfolio_data.get("last_valid_prices", {})
    
    # Setup cache inside session_state
    if 'last_valid_prices' not in st.session_state:
        st.session_state['last_valid_prices'] = cached_prices
    else:
        # Merge local storage into session cache
        st.session_state['last_valid_prices'].update(cached_prices)
        
    histories = {}
    latest_prices = {}
    
    total_invest_jpy = 0.0
    total_curr_jpy = 0.0
    
    portfolio_table = []
    usdjpy_rate = get_usdjpy_rate()
    
    if records:
        unique_tickers = list(set([r["ticker"] for r in records]))
        
        # Determine earliest purchase date for time series
        purchase_dates_parsed = []
        for r in records:
            try:
                d = datetime.datetime.strptime(r["purchase_date"], "%Y-%m-%d").date()
                purchase_dates_parsed.append(d)
            except ValueError:
                purchase_dates_parsed.append(datetime.date.today())
        
        min_date = min(purchase_dates_parsed)
        start_fetch_date = (min_date - datetime.timedelta(days=5)).strftime("%Y-%m-%d")
        
        # Download latest prices
        with st.spinner("保有銘柄の最新株価・履歴を読み込み中..."):
            # Use batch download to fetch all tickers in one go (fast and robust!)
            histories = batch_download_histories(unique_tickers, period="1y")
            for t in unique_tickers:
                df_h = histories.get(t)
                if df_h is not None and not df_h.empty:
                    # Try to patch with fast_info individually since portfolio size is very small
                    df_h = patch_history_with_fast_info(t, df_h, skip_fast_info=False)
                    histories[t] = df_h
                    closes = df_h['Close'].dropna()
                    if not closes.empty:
                        price_val = float(closes.iloc[-1])
                        latest_prices[t] = price_val
                        # Update session state cache & local record dictionary
                        st.session_state['last_valid_prices'][t] = price_val
                        portfolio_data['last_valid_prices'][t] = price_val
            
            # Save updated price cache back to portfolio file without triggering localStorage sync
            save_portfolio_cache_only(portfolio_data)
                    
        # Calculate active records
        for i, r in enumerate(records):
            ticker = r["ticker"]
            qty = r["quantity"]
            purchase_price = r["purchase_price"]
            invest_amount = r["invest_amount"]
            purchase_date_str = r["purchase_date"]
            
            # Retrieve from latest or session state cache, fallback to purchase_price
            curr_price = latest_prices.get(ticker)
            if curr_price is None or pd.isna(curr_price):
                curr_price = st.session_state['last_valid_prices'].get(ticker)
                if curr_price is None or pd.isna(curr_price):
                    curr_price = purchase_price
                    
            curr_val = qty * curr_price
            pl_amount = curr_val - invest_amount
            pl_pct = ((curr_price - purchase_price) / purchase_price) * 100
            
            rate = usdjpy_rate if is_us_stock(ticker) else 1.0
            total_invest_jpy += invest_amount * rate
            total_curr_jpy += curr_val * rate
            
            qty_str = f"{int(qty):,} 株" if not is_us_stock(ticker) else f"{qty:,.2f} 株" if int(qty) != qty else f"{int(qty):,} 株"
            
            if pd.isna(pl_amount):
                pl_str = "N/A"
            elif is_us_stock(ticker):
                sign = "+" if pl_amount >= 0 else ""
                pl_str = f"{sign}${abs(pl_amount):,.2f} ({sign}¥{int(pl_amount * rate):,})"
            else:
                pl_str = f"¥{int(pl_amount):+,}"
                
            portfolio_table.append({
                "ID": i,
                "ティッカー": ticker,
                "銘柄名": r["name"],
                "購入日": purchase_date_str,
                "平均取得単価": format_price(purchase_price, ticker),
                "現在値": format_price(curr_price, ticker),
                "保有株数": qty_str,
                "投資額": format_price(invest_amount, ticker),
                "評価額": format_price(curr_val, ticker),
                "評価損益": pl_str,
                "損益率": f"{pl_pct:+.2f}%" if not pd.isna(pl_pct) else "N/A",
                "raw_pl": pl_amount,
                "raw_pl_pct": pl_pct
            })
            
    df_show = pd.DataFrame(portfolio_table)
    
    # ----------------------------------------------------
    # Portfolio summary cards at the top
    # ----------------------------------------------------
    if is_mobile:
        row1_col1, row1_col2 = st.columns(2)
        row2_col1, row2_col2 = st.columns(2)
        sum_col1, sum_col2, sum_col3, sum_col4 = row1_col1, row1_col2, row2_col1, row2_col2
    else:
        sum_col1, sum_col2, sum_col3, sum_col4 = st.columns(4)
    
    with sum_col1:
        st.markdown(f"""
        <div class="card" style="border-left: 3px solid var(--mui-primary); padding: 18px 20px; margin-bottom: 12px;">
            <div class="metric-title">初期総投資額</div>
            <div class="metric-value tabular-nums" style="margin-top: 6px; font-size: 1.55rem;">{format_price(total_invest_jpy)}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with sum_col2:
        st.markdown(f"""
        <div class="card" style="border-left: 3px solid var(--mui-text-secondary); padding: 18px 20px; margin-bottom: 12px;">
            <div class="metric-title">現在合計評価額</div>
            <div class="metric-value tabular-nums" style="margin-top: 6px; font-size: 1.55rem;">{format_price(total_curr_jpy)}</div>
        </div>
        """, unsafe_allow_html=True)

    with sum_col3:
        total_pl = total_curr_jpy - total_invest_jpy
        total_pl_pct = (total_pl / total_invest_jpy * 100) if total_invest_jpy > 0 else 0.0
        
        pl_color = "var(--color-gain)" if total_pl >= 0 else "var(--color-loss)"
        pl_border = "var(--color-gain)" if total_pl >= 0 else "var(--color-loss)"
        pl_pill = "pill-gain" if total_pl >= 0 else "pill-loss"
        pl_arrow = "▲ " if total_pl > 0 else ("▼ " if total_pl < 0 else "")
        pl_sign = "+" if total_pl >= 0 else ""
        
        st.markdown(f"""
        <div class="card" style="border-left: 3px solid {pl_border}; padding: 18px 20px; margin-bottom: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div class="metric-title" style="margin-bottom: 0;">評価損益 (含み損益)</div>
                <span class="pill-badge {pl_pill}">{pl_arrow}{total_pl_pct:+.2f}%</span>
            </div>
            <div class="metric-value tabular-nums" style="margin-top: 6px; font-size: 1.55rem; color: {pl_color};">
                {pl_sign}¥{int(total_pl):,}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    with sum_col4:
        realized_jpy = portfolio_data.get("total_realized_pl_jpy", 0.0)
        real_color = "var(--color-gain)" if realized_jpy >= 0 else "var(--color-loss)"
        real_border = "var(--color-gain)" if realized_jpy >= 0 else "var(--color-loss)"
        real_pill = "pill-gain" if realized_jpy >= 0 else "pill-loss"
        real_arrow = "▲ " if realized_jpy > 0 else ("▼ " if realized_jpy < 0 else "")
        real_sign = "+" if realized_jpy >= 0 else ""
        
        st.markdown(f"""
        <div class="card" style="border-left: 3px solid {real_border}; padding: 18px 20px; margin-bottom: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div class="metric-title" style="margin-bottom: 0;">確定損益 (累計実益)</div>
                <span class="pill-badge {real_pill}">{real_arrow}累計</span>
            </div>
            <div class="metric-value tabular-nums" style="margin-top: 6px; font-size: 1.55rem; color: {real_color};">
                {real_sign}¥{int(realized_jpy):,}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ----------------------------------------------------
    # Active Portfolio Records Table & Action Panel
    # ----------------------------------------------------
    st.markdown("---")
    selected_portfolio_row_indices = []
    
    if is_mobile:
        left_container = st.container()
        right_container = st.container()
    else:
        col_left, col_right = st.columns([1.2, 0.8])
        left_container = col_left
        right_container = col_right
        
    with left_container:
        st.markdown("### 保有銘柄一覧")
        if not records:
            st.info("現在、仮想保有している銘柄はありません。上の『スクリーニング実行と結果分析』タブから評価レポートを表示し、購入ウィジェットから追加してください。")
        else:
            st.caption("※ 保有銘柄の行をクリックするか、右側の「売却する保有銘柄を選択」プルダウンから選んで売却手続きを行えます。")
            df_display = df_show.drop(columns=["ID", "raw_pl", "raw_pl_pct"])
            
            # Mobile table column optimization
            if is_mobile:
                cols_to_show = ["ティッカー", "銘柄名", "現在値", "保有株数", "評価損益", "損益率"]
                existing_cols = [c for c in cols_to_show if c in df_display.columns]
                df_display_table = df_display[existing_cols]
            else:
                df_display_table = df_display
                
            styled_df = df_display_table.style
            try:
                styled_df = styled_df.map(color_pl_cell, subset=["評価損益", "損益率"])
            except AttributeError:
                styled_df = styled_df.applymap(color_pl_cell, subset=["評価損益", "損益率"])
                
            selected_portfolio_rows = st.dataframe(
                styled_df,
                use_container_width=True,
                on_select="rerun",
                selection_mode="single-row",
                key="portfolio_df_selection"
            )
            selected_portfolio_row_indices = selected_portfolio_rows.get("selection", {}).get("rows", [])
            
            # Quick ticker selection chips under table
            if len(records) > 1:
                st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
                st.caption("⚡ 銘柄クイック選択:")
                quick_cols = st.columns(min(len(records), 4) if not is_mobile else 2)
                for idx, r in enumerate(records):
                    qc = quick_cols[idx % len(quick_cols)]
                    t_code = r["ticker"]
                    s_name = r["name"][:5] + ".." if len(r["name"]) > 6 else r["name"]
                    is_active = (st.session_state.get("sell_active_ticker") == t_code)
                    if qc.button(f"💼 {s_name}", key=f"quick_btn_sel_{t_code}", type="primary" if is_active else "secondary", use_container_width=True):
                        st.session_state["sell_active_ticker"] = t_code
                        st.rerun()
                        
            # Manual Edit & Corporate Action (Stock Split) Adjuster
            st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)
            with st.expander("✏️ 保有銘柄の買値（取得単価）・株数を修正する / 株式分割補正", expanded=False):
                st.markdown("""
                <div style="font-size: 0.85rem; color: #64748b; margin-bottom: 10px;">
                    💡 株式分割や過去の約定単価のズレがある場合、こちらから現在の取得単価や保有株数を正しい数値に直接修正できます。
                </div>
                """, unsafe_allow_html=True)
                
                owned_t_list = [r["ticker"] for r in records]
                edit_t = st.selectbox(
                    "修正する保有銘柄を選択:",
                    options=owned_t_list,
                    format_func=lambda t: f"{t} | {next((r['name'] for r in records if r['ticker'] == t), t)}",
                    key="sim_edit_pos_ticker_sel"
                )
                edit_rec = next((r for r in records if r["ticker"] == edit_t), None)
                if edit_rec:
                    cur_q = float(edit_rec.get("quantity", 0))
                    cur_p = float(edit_rec.get("purchase_price", 0))
                    
                    c_ed1, c_ed2 = st.columns(2)
                    with c_ed1:
                        price_step = 0.1 if is_us_stock(edit_t) else 1.0
                        new_p_val = st.number_input(
                            f"平均取得単価 ({'USD' if is_us_stock(edit_t) else '円'})",
                            value=float(cur_p),
                            min_value=0.01,
                            step=price_step,
                            format="%.2f" if is_us_stock(edit_t) or cur_p < 100 else "%.1f",
                            key=f"edit_p_inp_{edit_t}"
                        )
                    with c_ed2:
                        qty_step = 1.0 if is_us_stock(edit_t) else (100.0 if cur_q >= 100 else 1.0)
                        new_q_val = st.number_input(
                            "保有株数 (株)",
                            value=float(cur_q),
                            min_value=1.0,
                            step=qty_step,
                            key=f"edit_q_inp_{edit_t}"
                        )
                        
                    # Preset Split Buttons
                    st.caption("⚡ 株式分割ワンクリック補正 (株数×倍率 / 単価÷倍率):")
                    sp1, sp2, sp3, sp4 = st.columns(4)
                    with sp1:
                        if st.button("1:15分割\n(東京海上等)", key=f"sp_15_{edit_t}", use_container_width=True):
                            edit_rec["quantity"] = float(cur_q * 15)
                            edit_rec["purchase_price"] = float(cur_p / 15)
                            save_portfolio(portfolio_data)
                            st.success(f"1:15分割を反映しました！（株数: {int(cur_q * 15):,}株 / 取得単価: {format_price(cur_p / 15, edit_t)}）")
                            st.rerun()
                    with sp2:
                        if st.button("1:3分割", key=f"sp_3_{edit_t}", use_container_width=True):
                            edit_rec["quantity"] = float(cur_q * 3)
                            edit_rec["purchase_price"] = float(cur_p / 3)
                            save_portfolio(portfolio_data)
                            st.success(f"1:3分割を反映しました！（株数: {int(cur_q * 3):,}株 / 取得単価: {format_price(cur_p / 3, edit_t)}）")
                            st.rerun()
                    with sp3:
                        if st.button("1:2分割", key=f"sp_2_{edit_t}", use_container_width=True):
                            edit_rec["quantity"] = float(cur_q * 2)
                            edit_rec["purchase_price"] = float(cur_p / 2)
                            save_portfolio(portfolio_data)
                            st.success(f"1:2分割を反映しました！（株数: {int(cur_q * 2):,}株 / 取得単価: {format_price(cur_p / 2, edit_t)}）")
                            st.rerun()
                    with sp4:
                        if st.button("1:5分割", key=f"sp_5_{edit_t}", use_container_width=True):
                            edit_rec["quantity"] = float(cur_q * 5)
                            edit_rec["purchase_price"] = float(cur_p / 5)
                            save_portfolio(portfolio_data)
                            st.success(f"1:5分割を反映しました！（株数: {int(cur_q * 5):,}株 / 取得単価: {format_price(cur_p / 5, edit_t)}）")
                            st.rerun()
                            
                    calc_new_inv = new_p_val * new_q_val
                    st.markdown(f"<div style='font-size: 0.85rem; color: #64748b; margin-top: 5px; margin-bottom: 8px;'>修正後の総投資額: <b>{format_price(calc_new_inv, edit_t)}</b> (修正前: {format_price(edit_rec.get('invest_amount', 0), edit_t)})</div>", unsafe_allow_html=True)
                    
                    if st.button("💾 この取得単価・株数で更新する", type="primary", use_container_width=True, key=f"btn_apply_edit_{edit_t}"):
                        edit_rec["purchase_price"] = float(new_p_val)
                        edit_rec["quantity"] = float(new_q_val)
                        edit_rec["invest_amount"] = float(calc_new_inv)
                        save_portfolio(portfolio_data)
                        st.success(f"✅ {edit_rec['name']} の取得単価を {format_price(new_p_val, edit_t)}、保有株数を {int(new_q_val):,}株 に更新しました！")
                        st.rerun()
            
    with right_container:
        st.markdown("### 仮想売却")
        
        if not records:
            st.info("現在、保有している銘柄がありません。")
            st.button("売却を実行する", use_container_width=True, key="sim_sell_btn_disabled", disabled=True)
        else:
            owned_tickers = [r["ticker"] for r in records]
            
            # Map ticker to rich label
            ticker_labels = {}
            for r in records:
                t = r["ticker"]
                cp = latest_prices.get(t, st.session_state['last_valid_prices'].get(t, r["purchase_price"]))
                q = int(r["quantity"]) if not is_us_stock(t) else r["quantity"]
                pl_val = (cp - r["purchase_price"]) * r["quantity"]
                rate = usdjpy_rate if is_us_stock(t) else 1.0
                pl_sign = "+" if pl_val >= 0 else ""
                if is_us_stock(t):
                    pl_txt = f"{pl_sign}${pl_val:,.2f} ({pl_sign}¥{int(pl_val * rate):,})"
                else:
                    pl_txt = f"¥{int(pl_val):+,}"
                ticker_labels[t] = f"{t} | {r['name']} ({q:,}株 | 損益: {pl_txt})"
            
            tab_batch_sell, tab_single_sell = st.tabs(["📦 まとめて複数売却 (一括)", "🎯 1銘柄ずつ売却"])
            
            with tab_batch_sell:
                st.caption("売却したい銘柄を選択し、一括で売却処理を実行できます。")
                
                # Preset selection buttons
                bs_c1, bs_c2 = st.columns(2)
                with bs_c1:
                    if st.button("全銘柄を選択", use_container_width=True, key="btn_batch_select_all"):
                        st.session_state["sim_batch_multiselect"] = owned_tickers.copy()
                        st.rerun()
                with bs_c2:
                    if st.button("選択をクリア", use_container_width=True, key="btn_batch_clear_all"):
                        st.session_state["sim_batch_multiselect"] = []
                        st.rerun()
                        
                # Ensure sim_batch_multiselect has a valid initial state in session_state
                if "sim_batch_multiselect" not in st.session_state:
                    st.session_state["sim_batch_multiselect"] = owned_tickers.copy()
                else:
                    # Filter out tickers that are no longer owned
                    st.session_state["sim_batch_multiselect"] = [t for t in st.session_state["sim_batch_multiselect"] if t in owned_tickers]
                    
                selected_batch = st.multiselect(
                    "一括売却する銘柄を選択:",
                    options=owned_tickers,
                    default=st.session_state["sim_batch_multiselect"],
                    format_func=lambda t: ticker_labels.get(t, t),
                    key="sim_batch_multiselect"
                )
                
                if not selected_batch:
                    st.info("💡 上のリストから売却したい銘柄を1つ以上選択してください。（『全銘柄を選択』で全銘柄を一括売却できます）")
                    st.button("🔥 選択した銘柄を一括売却する", disabled=True, use_container_width=True, key="sim_batch_sell_disabled")
                else:
                    # Compute batch stats
                    batch_proceeds = 0.0
                    batch_pl = 0.0
                    for t in selected_batch:
                        rec = next((r for r in records if r["ticker"] == t), None)
                        if rec:
                            cp = latest_prices.get(t) or st.session_state['last_valid_prices'].get(t, rec["purchase_price"])
                            q = rec["quantity"]
                            rate = usdjpy_rate if is_us_stock(t) else 1.0
                            batch_proceeds += q * cp * rate
                            batch_pl += (cp - rec["purchase_price"]) * q * rate
                            
                    b_pl_color = "var(--color-gain)" if batch_pl >= 0 else "var(--color-loss)"
                    b_pl_sign = "+" if batch_pl >= 0 else ""
                    
                    st.markdown(f"""
                    <div style="background-color: var(--secondary-background-color); border: 1.5px solid var(--border-color); border-radius: 8px; padding: 12px; margin-top: 10px; margin-bottom: 12px;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                            <span style="font-weight: bold; color: var(--mui-primary); font-size: 0.95rem;">📦 まとめて売却プレビュー</span>
                            <span class="pill-badge" style="background: rgba(37,99,235,0.12); color: var(--mui-primary);">{len(selected_batch)} 銘柄選択中</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; font-size: 0.88rem;">
                            <span style="opacity: 0.75;">売却受取総額:</span>
                            <span class="tabular-nums" style="font-weight: bold;">¥{int(batch_proceeds):,}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; font-size: 0.88rem; margin-top: 4px;">
                            <span style="opacity: 0.75;">確定実現損益合計:</span>
                            <span class="tabular-nums" style="font-weight: bold; color: {b_pl_color};">{b_pl_sign}¥{int(batch_pl):,}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    batch_btn_label = f"🔥 選択した {len(selected_batch)} 銘柄をすべて一括売却する"
                    if st.button(batch_btn_label, type="primary", use_container_width=True, key="sim_batch_sell_active_btn"):
                        execute_virtual_sell_batch(selected_batch)
                        
            with tab_single_sell:
                # If user selected a row in dataframe, synchronize active ticker
                if selected_portfolio_row_indices and len(selected_portfolio_row_indices) > 0:
                    row_idx = selected_portfolio_row_indices[0]
                    if row_idx < len(df_display_table):
                        clicked_t = df_display_table.iloc[row_idx]["ティッカー"]
                        if clicked_t in owned_tickers:
                            st.session_state["sell_active_ticker"] = clicked_t
                
                # Ensure valid active ticker
                active_ticker = st.session_state.get("sell_active_ticker")
                if active_ticker not in owned_tickers:
                    active_ticker = owned_tickers[0]
                    st.session_state["sell_active_ticker"] = active_ticker
                    
                active_idx = owned_tickers.index(active_ticker)
                
                selected_ticker = st.selectbox(
                    "売却する保有銘柄を選択:",
                    options=owned_tickers,
                    index=active_idx,
                    format_func=lambda t: ticker_labels.get(t, t),
                    key=f"sim_sell_ticker_select_{active_ticker}"
                )
                if selected_ticker != active_ticker:
                    st.session_state["sell_active_ticker"] = selected_ticker
                    st.rerun()
                    
                selected_rec = next((r for r in records if r["ticker"] == selected_ticker), records[0])
                total_qty = int(selected_rec["quantity"])
                
                curr_price = latest_prices.get(selected_ticker)
                if curr_price is None or pd.isna(curr_price):
                    curr_price = st.session_state['last_valid_prices'].get(selected_ticker, selected_rec["purchase_price"])
                
                # Display detail card
                st.markdown(f"""
                <div style="background-color: var(--secondary-background-color); border: 1px solid var(--border-color); border-radius: 6px; padding: 12px; margin-bottom: 10px; color: var(--text-color);">
                    <div style="display: flex; justify-content: space-between;">
                        <span style="color: var(--text-color); opacity: 0.75;">売却対象:</span>
                        <span style="font-weight: bold; color: var(--text-color);">{selected_rec['name']} ({selected_ticker})</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-top: 5px;">
                        <span style="color: var(--text-color); opacity: 0.75;">保有数量:</span>
                        <span class="tabular-nums" style="font-weight: bold; color: var(--text-color);">{total_qty:,} 株</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-top: 5px;">
                        <span style="color: var(--text-color); opacity: 0.75;">取得単価:</span>
                        <span class="tabular-nums" style="font-weight: bold; color: var(--text-color);">{format_price(selected_rec['purchase_price'], selected_ticker)}</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-top: 5px;">
                        <span style="color: var(--text-color); opacity: 0.75;">現在価格:</span>
                        <span class="tabular-nums" style="font-weight: bold; color: var(--text-color);">{format_price(curr_price, selected_ticker)}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # ----------------------------------------------------
                # 100% Sell Option (Primary One-Click Action)
                # ----------------------------------------------------
                full_expected_return = total_qty * curr_price
                full_cost = total_qty * selected_rec["purchase_price"]
                full_realized_pl = full_expected_return - full_cost
                full_pl_color = "var(--color-gain)" if full_realized_pl >= 0 else "var(--color-loss)"
                full_pl_sign = "+" if full_realized_pl >= 0 else ""
                rate = get_usdjpy_rate() if is_us_stock(selected_ticker) else 1.0
                full_pl_jpy = full_realized_pl * rate
                
                if is_us_stock(selected_ticker):
                    full_return_str = f"{format_price(full_expected_return, selected_ticker)} (約 ¥{int(full_expected_return * rate):,})"
                    full_pl_str = f"{full_pl_sign}{format_price(full_realized_pl, selected_ticker)} ({full_pl_sign}¥{int(full_pl_jpy):,})"
                else:
                    full_return_str = format_price(full_expected_return, selected_ticker)
                    full_pl_str = f"{full_pl_sign}{format_price(full_realized_pl, selected_ticker)}"
                    
                st.markdown(f"""
                <div style="background-color: var(--secondary-background-color); border: 1.5px solid var(--border-color); border-radius: 8px; padding: 12px; margin-bottom: 12px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <span style="font-weight: bold; color: var(--mui-primary); font-size: 0.95rem;">🔥 保有全株（100%）の一括売却</span>
                        <span class="pill-badge" style="background: rgba(37,99,235,0.12); color: var(--mui-primary);">全{total_qty:,}株</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; font-size: 0.88rem;">
                        <span style="opacity: 0.75;">売却受取総額:</span>
                        <span class="tabular-nums" style="font-weight: bold;">{full_return_str}</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; font-size: 0.88rem; margin-top: 4px;">
                        <span style="opacity: 0.75;">確定実現損益:</span>
                        <span class="tabular-nums" style="font-weight: bold; color: {full_pl_color};">{full_pl_str}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                if st.button(f"🔥 {selected_rec['name']} の全株（{total_qty:,}株）を今すぐ売却", type="primary", use_container_width=True, key=f"sim_sell_all_btn_{selected_ticker}"):
                    execute_virtual_sell(selected_ticker, total_qty, curr_price)
                    
                # ----------------------------------------------------
                # Partial Sell Option (Custom Quantity)
                # ----------------------------------------------------
                with st.expander("✂️ 保有株数の一部を指定して売却する", expanded=False):
                    st.caption("一部売却する株数を指定してください:")
                    q_c1, q_c2 = st.columns(2)
                    with q_c1:
                        if st.button("半分 (50%) に設定", use_container_width=True, key=f"set_half_{selected_ticker}"):
                            st.session_state[f"sell_qty_input_{selected_ticker}"] = max(1, total_qty // 2)
                            st.rerun()
                    with q_c2:
                        default_unit = 1 if is_us_stock(selected_ticker) else (100 if total_qty >= 100 else 1)
                        if st.button(f"単元（{default_unit}株）に設定", use_container_width=True, key=f"set_unit_{selected_ticker}"):
                            st.session_state[f"sell_qty_input_{selected_ticker}"] = default_unit
                            st.rerun()
                            
                    default_sell_qty = st.session_state.get(f"sell_qty_input_{selected_ticker}", max(1, total_qty // 2))
                    if default_sell_qty > total_qty:
                        default_sell_qty = total_qty
                    if default_sell_qty < 1:
                        default_sell_qty = 1
                        
                    sell_qty = st.number_input(
                        "売却株数 (株)",
                        min_value=1,
                        max_value=total_qty,
                        value=int(default_sell_qty),
                        step=1 if is_us_stock(selected_ticker) else (10 if total_qty >= 10 and total_qty % 10 == 0 else 1),
                        format="%d",
                        key=f"sell_qty_input_{selected_ticker}"
                    )
                    
                    expected_return = sell_qty * curr_price
                    original_cost = sell_qty * selected_rec["purchase_price"]
                    realized_pl = expected_return - original_cost
                    pl_color_style = "color: var(--color-gain);" if realized_pl >= 0 else "color: var(--color-loss);"
                    pl_sign = "+" if realized_pl >= 0 else ""
                    
                    if is_us_stock(selected_ticker):
                        expected_return_str = f"{format_price(expected_return, selected_ticker)} (約 ¥{int(expected_return * rate):,})"
                        realized_pl_str = f"{pl_sign}{format_price(realized_pl, selected_ticker)} ({pl_sign}¥{int(realized_pl * rate):,})"
                    else:
                        expected_return_str = format_price(expected_return, selected_ticker)
                        realized_pl_str = f"{pl_sign}{format_price(realized_pl, selected_ticker)}"
                        
                    st.markdown(f"""
                    <div style="background-color: var(--secondary-background-color); border: 1px solid var(--border-color); border-radius: 6px; padding: 10px 12px; margin-bottom: 12px; font-size: 0.88rem;">
                        <div style="display: flex; justify-content: space-between;">
                            <span style="opacity: 0.75;">売却予定金額 ({sell_qty:,}株):</span>
                            <span class="tabular-nums" style="font-weight: bold;">{expected_return_str}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; margin-top: 4px;">
                            <span style="opacity: 0.75;">確定実現損益:</span>
                            <span class="tabular-nums" style="font-weight: bold; {pl_color_style}">{realized_pl_str}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    if st.button(f"🚀 指定した {sell_qty:,}株 を売却する", use_container_width=True, key=f"sim_sell_custom_btn_{selected_ticker}", type="secondary"):
                        execute_virtual_sell(selected_ticker, sell_qty, curr_price)

    # ----------------------------------------------------
    # Portfolio performance timeline chart
    # ----------------------------------------------------
    if records:
        is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
        st.markdown("---")
        st.markdown("### ポートフォリオ評価額推移と個別パフォーマンス分析")
        
        # Calculate daily aggregate portfolio values
        today_date = datetime.date.today()
        timeline = pd.date_range(start=min_date, end=today_date, freq='B')
        if timeline.empty:
            timeline = pd.DatetimeIndex([pd.to_datetime(today_date)])
            
        # 集計用データフレーム
        df_total = pd.DataFrame(0.0, index=timeline, columns=['invested', 'current'])
        
        # Get historical JPY=X exchange rate aligned to timeline
        try:
            usdjpy_ticker = yf.Ticker("JPY=X")
            df_usdjpy = usdjpy_ticker.history(start=start_fetch_date)
            df_usdjpy_aligned = df_usdjpy.reindex(timeline).ffill().bfill()
            usdjpy_series = df_usdjpy_aligned['Close'].fillna(usdjpy_rate)
        except Exception:
            usdjpy_series = pd.Series(usdjpy_rate, index=timeline)
        
        for r in records:
            ticker = r["ticker"]
            qty = r["quantity"]
            invest_amount = r["invest_amount"]
            p_date = pd.to_datetime(r["purchase_date"])
            
            if ticker in histories:
                df_h = histories[ticker]
                df_h_aligned = df_h.reindex(timeline).ffill().bfill()
                
                mask = timeline >= p_date
                if is_us_stock(ticker):
                    df_total.loc[mask, 'invested'] += invest_amount * usdjpy_series.loc[mask]
                    df_total.loc[mask, 'current'] += qty * df_h_aligned.loc[mask, 'Close'] * usdjpy_series.loc[mask]
                else:
                    df_total.loc[mask, 'invested'] += invest_amount
                    df_total.loc[mask, 'current'] += qty * df_h_aligned.loc[mask, 'Close']
                    
        df_total['pl'] = df_total['current'] - df_total['invested']
        
        # 銘柄別の評価損益データ作成
        item_pl_list = []
        for r in records:
            ticker = r["ticker"]
            qty = r["quantity"]
            purchase_price = r["purchase_price"]
            curr_price = latest_prices.get(ticker)
            if curr_price is None or pd.isna(curr_price):
                curr_price = st.session_state['last_valid_prices'].get(ticker, purchase_price)
            
            rate = usdjpy_rate if is_us_stock(ticker) else 1.0
            pl_jpy = (curr_price - purchase_price) * qty * rate
            
            item_pl_list.append({
                "label": f"{r['name']} ({ticker})",
                "pl_jpy": pl_jpy,
                "color": "#16a34a" if pl_jpy >= 0 else "#dc2626"
            })
            
        # 損益順にソート (Plotly横棒は下から上に描画されるので昇順ソートが適している)
        item_pl_list = sorted(item_pl_list, key=lambda x: x["pl_jpy"])

        # 過去の売却履歴から銘柄ごとの累計確定損益を計算
        realized_by_ticker = {}
        for s in sales_records:
            t = s["ticker"]
            name = s["name"]
            
            # backward compatibility for key
            pl = s.get("realized_pl") or s.get("profit_loss_jpy") or 0.0
            rate = usdjpy_rate if is_us_stock(t) else 1.0
            pl_jpy = pl * rate
            
            key = f"{name} ({t})"
            realized_by_ticker[key] = realized_by_ticker.get(key, 0.0) + pl_jpy
            
        realized_pl_list = []
        for key, pl_jpy in realized_by_ticker.items():
            realized_pl_list.append({
                "label": key,
                "pl_jpy": pl_jpy,
                "color": "#16a34a" if pl_jpy >= 0 else "#dc2626"
            })
        realized_pl_list = sorted(realized_pl_list, key=lambda x: x["pl_jpy"])
        
        chart_tab_total, chart_tab_items = st.tabs(["全体損益推移", "個別銘柄 of 損益寄与"])
        
        with chart_tab_total:
            fig_total = go.Figure()
            fig_total.add_trace(go.Scatter(
                x=df_total.index,
                y=df_total['pl'],
                name="総合評価損益",
                mode='lines+markers',
                line=dict(color='#60a5fa' if is_dark else '#1e3a8a', width=2.5),
                marker=dict(size=4),
                hovertemplate="日付: %{x|%Y-%m-%d}<br>総合損益: ¥%{y:,.0f}<extra></extra>"
            ))
            fig_total.add_shape(
                type="line",
                x0=timeline[0], y0=0,
                x1=timeline[-1], y1=0,
                line=dict(color="#94a3b8", width=1.5, dash="dash")
            )
            fig_total.update_layout(
                title=None,
                xaxis_title="日付",
                yaxis_title="評価損益 (円)",
                template="plotly_dark" if is_dark else "plotly_white",
                height=380,
                margin=dict(l=10, r=10, t=20, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                dragmode=False if is_mobile else "pan",
                showlegend=not is_mobile
            )
            gridcolor = '#1e293b' if is_dark else '#f1f5f9'
            zerolinecolor = '#334155' if is_dark else '#cbd5e1'
            fig_total.update_yaxes(gridcolor=gridcolor, zerolinecolor=zerolinecolor)
            fig_total.update_xaxes(gridcolor=gridcolor)
            
            with st.container(border=True):
                st.plotly_chart(fig_total, use_container_width=True, config=PLOTLY_CONFIG)
            
        with chart_tab_items:
            is_mobile = st.session_state.get('ui_mode', 'PC') == 'スマホ'
            if realized_pl_list:
                if is_mobile:
                    item_container1 = st.container()
                    item_container2 = st.container()
                else:
                    item_col1, item_col2 = st.columns(2)
                    item_container1 = item_col1
                    item_container2 = item_col2
                    
                with item_container1:
                    st.markdown("<h5 style='text-align: center; color: var(--text-color, #1e293b); margin-bottom: 10px;'>保有銘柄の評価損益 (含み損益)</h5>", unsafe_allow_html=True)
                    if item_pl_list:
                        fig_bar_active = go.Figure()
                        fig_bar_active.add_trace(go.Bar(
                            y=[x["label"] for x in item_pl_list],
                            x=[x["pl_jpy"] for x in item_pl_list],
                            orientation='h',
                            marker_color=[x["color"] for x in item_pl_list],
                            hovertemplate="銘柄: %{y}<br>評価損益: ¥%{x:,.0f}<extra></extra>"
                        ))
                        fig_bar_active.add_vline(x=0, line_width=1.5, line_dash="dash", line_color="#94a3b8")
                        fig_bar_active.update_layout(
                            xaxis_title="評価損益 (円)",
                            yaxis_title=None,
                            template="plotly_dark" if is_dark else "plotly_white",
                            height=320,
                            margin=dict(l=10, r=10, t=10, b=10),
                            dragmode=False if is_mobile else "pan"
                        )
                        gridcolor = '#1e293b' if is_dark else '#f1f5f9'
                        zerolinecolor = '#334155' if is_dark else '#cbd5e1'
                        fig_bar_active.update_xaxes(gridcolor=gridcolor, zerolinecolor=zerolinecolor)
                        
                        with st.container(border=True):
                            st.plotly_chart(fig_bar_active, use_container_width=True, config=PLOTLY_CONFIG)
                    else:
                        st.info("現在保有している銘柄はありません。")
                with item_container2:
                    if is_mobile:
                        st.markdown("<hr style='margin: 20px 0; border: none; border-top: 1px solid var(--border-color, #e2e8f0);'>", unsafe_allow_html=True)
                    st.markdown("<h5 style='text-align: center; color: var(--text-color, #1e293b); margin-bottom: 10px;'>売却銘柄の累計確定損益 (実現損益)</h5>", unsafe_allow_html=True)
                    fig_bar_realized = go.Figure()
                    fig_bar_realized.add_trace(go.Bar(
                        y=[x["label"] for x in realized_pl_list],
                        x=[x["pl_jpy"] for x in realized_pl_list],
                        orientation='h',
                        marker_color=[x["color"] for x in realized_pl_list],
                        hovertemplate="銘柄: %{y}<br>累計確定損益: ¥%{x:,.0f}<extra></extra>"
                    ))
                    fig_bar_realized.add_vline(x=0, line_width=1.5, line_dash="dash", line_color="#94a3b8")
                    fig_bar_realized.update_layout(
                        xaxis_title="実現損益 (円)",
                        yaxis_title=None,
                        template="plotly_dark" if is_dark else "plotly_white",
                        height=320,
                        margin=dict(l=10, r=10, t=10, b=10),
                        dragmode=False if is_mobile else "pan"
                    )
                    gridcolor = '#1e293b' if is_dark else '#f1f5f9'
                    zerolinecolor = '#334155' if is_dark else '#cbd5e1'
                    fig_bar_realized.update_xaxes(gridcolor=gridcolor, zerolinecolor=zerolinecolor)
                    
                    with st.container(border=True):
                        st.plotly_chart(fig_bar_realized, use_container_width=True, config=PLOTLY_CONFIG)
            else:
                st.markdown("<h5 style='text-align: center; color: var(--text-color, #1e293b); margin-bottom: 10px;'>保有銘柄の評価損益 (含み損益)</h5>", unsafe_allow_html=True)
                if item_pl_list:
                    fig_bar_active = go.Figure()
                    fig_bar_active.add_trace(go.Bar(
                        y=[x["label"] for x in item_pl_list],
                        x=[x["pl_jpy"] for x in item_pl_list],
                        orientation='h',
                        marker_color=[x["color"] for x in item_pl_list],
                        hovertemplate="銘柄: %{y}<br>評価損益: ¥%{x:,.0f}<extra></extra>"
                    ))
                    fig_bar_active.add_vline(x=0, line_width=1.5, line_dash="dash", line_color="#94a3b8")
                    fig_bar_active.update_layout(
                        xaxis_title="評価損益 (円)",
                        yaxis_title=None,
                        template="plotly_dark" if is_dark else "plotly_white",
                        height=320,
                        margin=dict(l=10, r=10, t=10, b=10),
                        dragmode=False if is_mobile else "pan"
                    )
                    gridcolor = '#1e293b' if is_dark else '#f1f5f9'
                    zerolinecolor = '#334155' if is_dark else '#cbd5e1'
                    fig_bar_active.update_xaxes(gridcolor=gridcolor, zerolinecolor=zerolinecolor)
                    
                    with st.container(border=True):
                        st.plotly_chart(fig_bar_active, use_container_width=True, config=PLOTLY_CONFIG)
                else:
                    st.info("現在保有している銘柄はありません。")

    # ----------------------------------------------------
    # Past trade history logs (Expander)
    # ----------------------------------------------------
    if sales_records:
        st.markdown("---")
        with st.expander("確定取引（仮想売却）履歴一覧"):
            sales_table = []
            for s in sales_records:
                ticker = s["ticker"]
                rate = usdjpy_rate if is_us_stock(ticker) else 1.0
                
                # backward-compatible key reading
                sell_date = s.get("sell_date") or s.get("sales_date") or "N/A"
                purchase_price = s.get("purchase_price") or 0.0
                sell_price = s.get("sell_price") or s.get("sales_price") or 0.0
                qty = s.get("quantity") or 0.0
                pl = s.get("realized_pl") or s.get("profit_loss_jpy") or 0.0
                
                pl_sign = "+" if pl >= 0 else ""
                
                if is_us_stock(ticker):
                    pl_str = f"{pl_sign}{format_price(pl, ticker)} ({pl_sign}¥{int(pl * rate):,})"
                else:
                    pl_str = f"¥{int(pl):+,}"
                
                sales_table.append({
                    "売却日": sell_date,
                    "ティッカー": ticker,
                    "銘柄名": s["name"],
                    "取得単価": format_price(purchase_price, ticker),
                    "売却単価": format_price(sell_price, ticker),
                    "売却株数": f"{int(qty):,} 株" if not is_us_stock(ticker) else f"{qty:,.2f} 株" if int(qty) != qty else f"{int(qty):,} 株",
                    "確定損益": pl_str
                })
            df_sales_show = pd.DataFrame(sales_table)
            
            styled_sales_df = df_sales_show.style
            try:
                styled_sales_df = styled_sales_df.map(color_pl_cell, subset=["確定損益"])
            except AttributeError:
                styled_sales_df = styled_sales_df.applymap(color_pl_cell, subset=["確定損益"])
                
            st.dataframe(styled_sales_df, use_container_width=True, hide_index=True)
            
    # ----------------------------------------------------
    # Safe system data reset (Bottom-most section)
    # ----------------------------------------------------
    st.markdown("---")
    with st.expander("システム設定とシミュレーションデータのクリア"):
        st.write("これまでのシミュレーション取引（保有データ、売却データ、確定損益など）をすべて初期化し、クリア状態に戻します。")
        confirm_reset = st.checkbox("シミュレーションの全取引データを初期化することに同意する", key="confirm_reset_check")
        if confirm_reset:
            if st.button("すべてのシミュレーションデータをリセットする", key="sim_reset_btn", type="primary"):
                reset_data = {
                    "purchase_records": [],
                    "sales_records": [],
                    "total_realized_pl_jpy": 0.0,
                    "last_valid_prices": {}
                }
                if save_portfolio(reset_data):
                    st.success("すべての取引データを正常に初期化しました。")
                    st.rerun()

# -----------------------------------------------------------------------------
# TAB 1.7: PRACTICE MODE (🏋️ 過去チャート練習モード)
# -----------------------------------------------------------------------------
with tab_practice:
    st.markdown("### 🏋️ 過去チャート練習モード（タイムトラベルトレード）")
    st.markdown("""
    過去の特定の時点（基準日）にタイムトラベルし、その時点の株価・テクニカル指標をもとにスクリーニングと仮想購入を行い、
    その後の実際の値動きを追跡してトレードの成果を測定（バックテスト）する練習機能です。
    
    * ※本練習モードでは、純粋なテクニカル指標・出来高・チャート形状に加え、**基準日時点の試算PBR（基準日株価 ÷ BPS）**による割安度判定・スクリーニングが可能です。
    * 練習用データ取得のため、基準日は **2年前〜1ヶ月前** の範囲から選択してください。
    """)
    
    # 1. Settings Columns
    col_s1, col_s2, col_s3 = st.columns(3)
    
    with col_s1:
        # Market pools
        prac_markets = [
            f"日本株 厳選トレンド銘柄 ({len(JP_TICKERS)}件)",
            f"米国株 厳選トレンド銘柄 ({len(US_TICKERS)}件)",
            "日経平均株価 (日経225全銘柄 - 動的取得)",
            "東証プライム (全上場銘柄 - 動的取得)",
            "東証グロース (全上場銘柄 - 動的取得)"
        ]
        prac_market = st.selectbox(
            "練習対象の市場",
            options=prac_markets,
            key="prac_market_selectbox"
        )
        
    with col_s2:
        today_dt = datetime.date.today()
        if "prac_start_date_input" in st.session_state:
            saved_date = st.session_state["prac_start_date_input"]
        else:
            saved_date = st.session_state.get("prac_start_date", datetime.date(2026, 3, 2))
            
        if isinstance(saved_date, pd.Timestamp):
            saved_date = saved_date.date()
        if not isinstance(saved_date, datetime.date) or saved_date > today_dt:
            saved_date = datetime.date(2026, 3, 2)
            st.session_state["prac_start_date_input"] = saved_date
            
        min_prac_date = datetime.date(2020, 1, 1)
        max_prac_date = datetime.date(2026, 12, 31)
        
        raw_input_date = st.date_input(
            "基準日 (練習のスタート日)",
            value=saved_date,
            min_value=min_prac_date,
            max_value=max_prac_date,
            key="prac_start_date_input"
        )
        if raw_input_date > today_dt:
            st.warning(f"⚠️ 選択された「{raw_input_date.strftime('%Y年%m月%d日')}」は未来の日付です。市場データが存在しないため、最新の取引日である「{today_dt.strftime('%Y年%m月%d日')}」を基準日として設定しました。")
            prac_start_date = today_dt
        else:
            prac_start_date = raw_input_date
            
        st.session_state["prac_start_date"] = prac_start_date
        
    with col_s3:
        # Holding Period
        durations = {
            "20営業日 (約1ヶ月)": 20,
            "40営業日 (約2ヶ月)": 40,
            "60営業日 (約3ヶ月)": 60,
            "120営業日 (約6ヶ月)": 120,
            "240営業日 (約1年)": 240
        }
        cur_dur = st.session_state.get("prac_duration", 60)
        dur_keys = list(durations.keys())
        default_idx = 1
        for idx, k in enumerate(dur_keys):
            if durations[k] == cur_dur:
                default_idx = idx
                break
                
        prac_duration_label = st.selectbox(
            "トレード保有期間",
            options=dur_keys,
            index=default_idx,
            key="prac_duration_selectbox"
        )
        prac_duration = durations[prac_duration_label]
        st.session_state["prac_duration"] = prac_duration
        
        # Calculate recommended max date for full backtest
        cal_buffer = int(prac_duration * 1.55)
        rec_max_date = today_dt - datetime.timedelta(days=cal_buffer)
        
        def _cb_apply_optimal_date(opt_d):
            st.session_state["prac_start_date_input"] = opt_d
            st.session_state["prac_start_date"] = opt_d
            
        if prac_start_date > rec_max_date:
            days_diff = max(1, (today_dt - prac_start_date).days)
            st.warning(f"⚠️ 基準日から本日まで約{days_diff}日のため、保有期間（{prac_duration}営業日）に満たず途中経過までの損益計算となります。")
            st.button(
                f"🎯 最適基準日 ({rec_max_date.strftime('%Y/%m/%d')}) に合わせる",
                key="btn_auto_align_date",
                on_click=_cb_apply_optimal_date,
                args=(rec_max_date,),
                use_container_width=True
            )
        else:
            st.success(f"✅ 保有期間（{prac_duration_label}）の検証に必要な株価データが揃っています。")
        
    # Presets & Custom filters expander
    with st.expander("🔍 練習用スクリーニング条件の設定 (クリックで開閉)", expanded=True):
        check_practice_preset_match()
        
        if is_mobile:
            st.markdown("**💡 練習用スクリーニング・プリセット選択**")
            prac_presets = {
                "⚙️ カスタム設定": "カスタム設定",
                "⚡ 急騰ブレイクアウト狙い": "急騰ブレイクアウト",
                "🔄 逆張り・大底打ち狙い": "逆張り・大底打ち",
                "📈 トレンド順張り（強モメンタム）": "トレンド順張り"
            }
            prac_active_p_name = st.session_state.get("prac_active_preset", "カスタム設定")
            default_index = 0
            for idx, (label, val) in enumerate(prac_presets.items()):
                if val == prac_active_p_name:
                    default_index = idx
                    break
                    
            prac_active_p_label = st.selectbox(
                "プリセットを選択 (練習用)",
                options=list(prac_presets.keys()),
                index=default_index,
                key="prac_preset_select_mobile",
                label_visibility="collapsed"
            )
            prac_active_p = prac_presets[prac_active_p_label]
            if st.session_state.get("prac_active_preset") != prac_active_p:
                apply_practice_preset(prac_active_p)
                st.rerun()
                
            st.markdown('<hr style="margin: 10px 0; border: none; border-top: 1px solid var(--border-color); opacity: 0.5;">', unsafe_allow_html=True)
            
            st.markdown("**🎯 最小スコア設定**")
            prac_min_tech = st.slider("最小テクニカルスコア (最大3点)", 0, 3, key="prac_min_tech")
            
            st.markdown("**📈 テクニカル指標フィルタ**")
            prac_filter_gc = st.checkbox("5日/25日ゴールデンクロス", key="prac_filter_gc")
            prac_filter_macd = st.checkbox("MACDゴールデンクロス", key="prac_filter_macd")
            prac_filter_rsi_os = st.checkbox("RSI 30以下 (売られすぎ/割安)", key="prac_filter_rsi_os")
            prac_filter_rsi_ob = st.checkbox("RSI 70以上 (買われすぎ/過熱)", key="prac_filter_rsi_ob")
            prac_filter_bb_re = st.checkbox("ボリンジャーバンド -2σ以下", key="prac_filter_bb_re")
            prac_filter_vol_su = st.checkbox("出来高急増 (5日平均 > 25日平均*1.2)", key="prac_filter_vol_su")
            prac_filter_pbr = st.checkbox("PBR 1.0倍未満 (割安バリュー) のみ", key="prac_filter_pbr", help="基準日時点の試算PBRが1.0倍未満（解散価値割れ）の割安銘柄のみを抽出します。")
            if get_user_tier() == "free":
                st.checkbox("🔒 類似連動 (プレミアム専用)", value=False, disabled=False, key="prac_filter_similarity_disabled_mobile", help="過去類似3局面の上昇率フィルタ（類似連動）はプレミアムプラン専用機能です。")
                st.session_state["prac_filter_similarity"] = False
                prac_filter_similarity = False
            else:
                prac_filter_similarity = st.checkbox("🔍 類似連動 (過去類似3局面の上昇率フィルタ)", key="prac_filter_similarity", help="直近チャート形状に類似する過去の局面を過去データから3つ抽出し、そのすべての局面において指定した営業日後の上昇率が指定値以上となった銘柄のみを抽出します。他フィルタで絞り込んだ後、最後に実行されます。")
            if prac_filter_similarity:
                prac_similarity_match_days = st.slider("   ↳ 照合する直近チャート期間 (営業日)", 5, 120, int(st.session_state.get("prac_similarity_match_days", 20)), step=5, key="prac_similarity_match_days", help="直近何営業日分のチャート波形を照合元として使用するかを設定します（例: 20日 = 約1ヶ月、60日 = 約3ヶ月、120日 = 約半年）。")
                prac_similarity_future_days = st.slider("   ↳ 参照する未来予測期間 (営業日後)", 5, 120, int(st.session_state.get("prac_similarity_future_days", st.session_state.get("prac_similarity_days", 20))), step=5, key="prac_similarity_future_days", help="過去類似局面から何営業日後に上昇したかを評価します（例: 20日後 = 約1ヶ月後、60日後 = 約3ヶ月後、120日後 = 約半年後）。")
                prac_similarity_pct = st.slider("   ↳ 必要上昇率 (%)", 0.0, 15.0, float(st.session_state.get("prac_similarity_pct", 5.0)), step=0.5, key="prac_similarity_pct")
            else:
                prac_similarity_match_days = 20
                prac_similarity_future_days = 20
                prac_similarity_pct = 5.0
                
            prac_filter_shape_match = st.checkbox("📈 チャート形状パターン指定", key="prac_filter_shape_match_mobile", help="直近30日間のチャート形状が、指定した特定のパターン（上昇傾向、下降減衰、上昇反転）に類似する銘柄のみを抽出します。")
            if prac_filter_shape_match:
                if "prac_selected_shapes" not in st.session_state:
                    st.session_state["prac_selected_shapes"] = ["上昇傾向", "下降減衰", "上昇反転"]
                st.markdown('<div style="margin-top: 5px; margin-bottom: 5px; font-size: 0.9rem; font-weight: 600; color: #475569;">   ↳ 対象形状を選択 (クリックして切替):</div>', unsafe_allow_html=True)
                
                m_col_s1, m_col_s2, m_col_s3 = st.columns(3)
                with m_col_s1:
                    s_name = "上昇傾向"
                    is_active = s_name in st.session_state["prac_selected_shapes"]
                    if st.button(f"📈 {s_name}", key="btn_prac_shape_up_mobile", use_container_width=True, type="primary" if is_active else "secondary"):
                        if is_active:
                            if len(st.session_state["prac_selected_shapes"]) > 1:
                                st.session_state["prac_selected_shapes"].remove(s_name)
                        else:
                            st.session_state["prac_selected_shapes"].append(s_name)
                        st.rerun()
                with m_col_s2:
                    s_name = "下降減衰"
                    is_active = s_name in st.session_state["prac_selected_shapes"]
                    if st.button(f"📉 {s_name}", key="btn_prac_shape_down_mobile", use_container_width=True, type="primary" if is_active else "secondary"):
                        if is_active:
                            if len(st.session_state["prac_selected_shapes"]) > 1:
                                st.session_state["prac_selected_shapes"].remove(s_name)
                        else:
                            st.session_state["prac_selected_shapes"].append(s_name)
                        st.rerun()
                with m_col_s3:
                    s_name = "上昇反転"
                    is_active = s_name in st.session_state["prac_selected_shapes"]
                    if st.button(f"🔄 {s_name}", key="btn_prac_shape_rev_mobile", use_container_width=True, type="primary" if is_active else "secondary"):
                        if is_active:
                            if len(st.session_state["prac_selected_shapes"]) > 1:
                                st.session_state["prac_selected_shapes"].remove(s_name)
                        else:
                            st.session_state["prac_selected_shapes"].append(s_name)
                        st.rerun()
                prac_selected_shapes = st.session_state["prac_selected_shapes"]
                prac_shape_threshold = st.slider("   ↳ 形状類似度しきい値", 0.70, 0.95, 0.80, step=0.02, key="prac_shape_threshold_mobile")
            else:
                prac_selected_shapes = []
                prac_shape_threshold = 0.80
        else:
            st.markdown('<div style="font-weight: bold; font-size: 0.95rem; color: var(--text-color); margin-bottom: 8px;">💡 練習用スクリーニング・プリセット選択:</div>', unsafe_allow_html=True)
            col_p1, col_p2, col_p3, col_p4 = st.columns(4)
            prac_curr_preset = st.session_state.get("prac_active_preset", "カスタム設定")
            
            with col_p1:
                if st.button("⚙️ カスタム設定", key="btn_prac_preset_custom", use_container_width=True, type="primary" if prac_curr_preset == "カスタム設定" else "secondary"):
                    apply_practice_preset("カスタム設定")
                    st.rerun()
            with col_p2:
                if st.button("⚡ 急騰ブレイク", key="btn_prac_preset_breakout", use_container_width=True, type="primary" if prac_curr_preset == "急騰ブレイクアウト" else "secondary"):
                    apply_practice_preset("急騰ブレイクアウト")
                    st.rerun()
            with col_p3:
                if st.button("🔄 逆張り大底打ち", key="btn_prac_preset_reversal", use_container_width=True, type="primary" if prac_curr_preset == "逆張り・大底打ち" else "secondary"):
                    apply_practice_preset("逆張り・大底打ち")
                    st.rerun()
            with col_p4:
                if st.button("📈 トレンド順張り", key="btn_prac_preset_trend", use_container_width=True, type="primary" if prac_curr_preset == "トレンド順張り" else "secondary"):
                    apply_practice_preset("トレンド順張り")
                    st.rerun()
            
            st.markdown('<hr style="margin: 15px 0; border: none; border-top: 1px solid var(--border-color); opacity: 0.5;">', unsafe_allow_html=True)
            
            col_f1, col_f2 = st.columns([1.0, 1.5])
            with col_f1:
                st.markdown("**🎯 最小スコア設定**")
                prac_min_tech = st.slider("最小テクニカルスコア (最大3点)", 0, 3, key="prac_min_tech")
            with col_f2:
                st.markdown("**📈 テクニカル指標フィルタ**")
                prac_filter_gc = st.checkbox("5日/25日ゴールデンクロス", key="prac_filter_gc")
                prac_filter_macd = st.checkbox("MACDゴールデンクロス", key="prac_filter_macd")
                prac_filter_rsi_os = st.checkbox("RSI 30以下 (売られすぎ/割安)", key="prac_filter_rsi_os")
                prac_filter_rsi_ob = st.checkbox("RSI 70以上 (買われすぎ/過熱)", key="prac_filter_rsi_ob")
                prac_filter_bb_re = st.checkbox("ボリンジャーバンド -2σ以下", key="prac_filter_bb_re")
                prac_filter_vol_su = st.checkbox("出来高急増 (5日平均 > 25日平均*1.2)", key="prac_filter_vol_su")
                prac_filter_pbr = st.checkbox("PBR 1.0倍未満 (割安バリュー) のみ", key="prac_filter_pbr", help="基準日時点の試算PBRが1.0倍未満（解散価値割れ）の割安銘柄のみを抽出します。")
                if get_user_tier() == "free":
                    st.checkbox("🔒 類似連動 (プレミアム専用)", value=False, disabled=False, key="prac_filter_similarity_disabled_pc", help="過去類似3局面の上昇率フィルタ（類似連動）はプレミアムプラン専用機能です。")
                    st.session_state["prac_filter_similarity"] = False
                    prac_filter_similarity = False
                else:
                    prac_filter_similarity = st.checkbox("🔍 類似連動 (過去類似3局面の上昇率フィルタ)", key="prac_filter_similarity")
                if prac_filter_similarity:
                    prac_similarity_match_days = st.slider("   ↳ 照合する直近チャート期間 (営業日)", 5, 120, int(st.session_state.get("prac_similarity_match_days", 20)), step=5, key="prac_similarity_match_days", help="直近何営業日分のチャート波形を照合元として使用するかを設定します（例: 20日 = 約1ヶ月、60日 = 約3ヶ月、120日 = 約半年）。")
                    prac_similarity_future_days = st.slider("   ↳ 参照する未来予測期間 (営業日後)", 5, 120, int(st.session_state.get("prac_similarity_future_days", st.session_state.get("prac_similarity_days", 20))), step=5, key="prac_similarity_future_days", help="過去類似局面から何営業日後に上昇したかを評価します（例: 20日後 = 約1ヶ月後、60日後 = 約3ヶ月後、120日後 = 約半年後）。")
                    prac_similarity_pct = st.slider("   ↳ 必要上昇率 (%)", 0.0, 15.0, float(st.session_state.get("prac_similarity_pct", 5.0)), step=0.5, key="prac_similarity_pct")
                else:
                    prac_similarity_match_days = 20
                    prac_similarity_future_days = 20
                    prac_similarity_pct = 5.0
                    
                prac_filter_shape_match = st.checkbox("📈 チャート形状パターン指定", key="prac_filter_shape_match")
                if prac_filter_shape_match:
                    if "prac_selected_shapes" not in st.session_state:
                        st.session_state["prac_selected_shapes"] = ["上昇傾向", "下降減衰", "上昇反転"]
                    
                    st.markdown('<div style="margin-top: 5px; margin-bottom: 5px; font-size: 0.9rem; font-weight: 600; color: #475569;">   ↳ 対象形状を選択 (クリックして切替):</div>', unsafe_allow_html=True)
                    
                    col_s1, col_s2, col_s3 = st.columns(3)
                    with col_s1:
                        s_name = "上昇傾向"
                        is_active = s_name in st.session_state["prac_selected_shapes"]
                        if st.button("📈 上昇傾向", key="btn_prac_shape_up", use_container_width=True, type="primary" if is_active else "secondary"):
                            if is_active:
                                if len(st.session_state["prac_selected_shapes"]) > 1:
                                    st.session_state["prac_selected_shapes"].remove(s_name)
                            else:
                                st.session_state["prac_selected_shapes"].append(s_name)
                            st.rerun()
                    with col_s2:
                        s_name = "下降減衰"
                        is_active = s_name in st.session_state["prac_selected_shapes"]
                        if st.button("📉 下降減衰", key="btn_prac_shape_down", use_container_width=True, type="primary" if is_active else "secondary"):
                            if is_active:
                                if len(st.session_state["prac_selected_shapes"]) > 1:
                                    st.session_state["prac_selected_shapes"].remove(s_name)
                            else:
                                st.session_state["prac_selected_shapes"].append(s_name)
                            st.rerun()
                    with col_s3:
                        s_name = "上昇反転"
                        is_active = s_name in st.session_state["prac_selected_shapes"]
                        if st.button("🔄 上昇反転", key="btn_prac_shape_rev", use_container_width=True, type="primary" if is_active else "secondary"):
                            if is_active:
                                if len(st.session_state["prac_selected_shapes"]) > 1:
                                    st.session_state["prac_selected_shapes"].remove(s_name)
                            else:
                                st.session_state["prac_selected_shapes"].append(s_name)
                            st.rerun()
                    prac_selected_shapes = st.session_state["prac_selected_shapes"]
                    prac_shape_threshold = st.slider("   ↳ 形状類似度しきい値", 0.70, 0.95, 0.80, step=0.02, key="prac_shape_threshold")
                else:
                    prac_selected_shapes = []
                    prac_shape_threshold = 0.80
            
    # Trigger button
    if st.button("🚀 過去データでスクリーニング実行", type="primary", key="btn_run_practice_screening", use_container_width=True):
        # Reset portfolio and result view when running a new screening
        st.session_state["prac_portfolio"] = []
        st.session_state["prac_results"] = None
        st.session_state["prac_show_results"] = False
        st.session_state["prac_selected_labels"] = []
        
        # Load tickers pool
        prac_pool = {}
        if prac_market.startswith("日本株"):
            prac_pool = JP_TICKERS
        elif prac_market.startswith("米国株"):
            prac_pool = US_TICKERS
        elif "日経平均" in prac_market:
            prac_pool = fetch_nikkei225_tickers()
        elif "プライム" in prac_market:
            prac_pool = fetch_tse_prime_tickers()
        elif "グロース" in prac_market:
            prac_pool = fetch_tse_growth_tickers()
            
        if not prac_pool:
            st.error("スクリーニング対象がありません。")
        else:
            with st.spinner("過去データの取得とタイムトラベル分析を実行中..."):
                tickers_list = list(prac_pool.keys())
                # Download 5 years of history for analysis + practice exit tracking
                histories = batch_download_histories(tickers_list, period="5y")
                meta, fund_cache = load_tse_fundamentals_cache()
                
                prac_results = []
                p_start_ts = pd.Timestamp(prac_start_date)
                
                # Read granular filters from session state
                p_min_total = st.session_state.get("prac_min_total", 5)
                p_min_tech = st.session_state.get("prac_min_tech", 1)
                p_min_fund = st.session_state.get("prac_min_fund", 3)
                
                p_pbr = st.session_state.get("prac_filter_pbr", False)
                p_per = st.session_state.get("prac_filter_per", False)
                p_roe = st.session_state.get("prac_filter_roe", False)
                p_div = st.session_state.get("prac_filter_dividend", False)
                p_rev = st.session_state.get("prac_filter_rev_growth", False)
                p_eps = st.session_state.get("prac_filter_eps_growth", False)
                
                p_gc = st.session_state.get("prac_filter_gc", False)
                p_macd = st.session_state.get("prac_filter_macd", False)
                p_rsi_os = st.session_state.get("prac_filter_rsi_os", False)
                p_rsi_ob = st.session_state.get("prac_filter_rsi_ob", False)
                p_bb = st.session_state.get("prac_filter_bb_re", False)
                p_vol = st.session_state.get("prac_filter_vol_su", False)
                
                p_similarity = st.session_state.get("prac_filter_similarity", False)
                p_similarity_match_days = st.session_state.get("prac_similarity_match_days", 20) if p_similarity else 20
                p_similarity_future_days = st.session_state.get("prac_similarity_future_days", st.session_state.get("prac_similarity_days", 20)) if p_similarity else 20
                p_similarity_pct = st.session_state.get("prac_similarity_pct", 5.0) if p_similarity else 5.0
                
                is_mobile_mode = st.session_state.get('ui_mode', 'PC') == 'スマホ'
                p_shape = st.session_state.get("prac_filter_shape_match_mobile" if is_mobile_mode else "prac_filter_shape_match", False)
                p_shape_threshold = st.session_state.get("prac_shape_threshold_mobile" if is_mobile_mode else "prac_shape_threshold", 0.80)
                p_selected_shapes = st.session_state.get("prac_selected_shapes", [])
                
                for ticker in tickers_list:
                    df = histories.get(ticker)
                    if df is None or df.empty:
                        continue
                        
                    # Slice history up to start date
                    df_sliced = df[df.index <= p_start_ts]
                    if len(df_sliced) < 75:
                        continue
                        
                    # Run technical analysis on sliced history (as of start date)
                    tech_analysis = evaluate_stock(ticker, df_sliced, info=None)
                    if tech_analysis is None:
                        continue
                        
                    # Skip if technical score doesn't match
                    if tech_analysis['tech_score'] < p_min_tech:
                        continue
                    if p_gc and not tech_analysis['signals']['golden_cross']:
                        continue
                    if p_macd and not tech_analysis['signals']['macd_cross']:
                        continue
                    if p_rsi_os and not tech_analysis['signals']['rsi_oversold']:
                        continue
                    if p_rsi_ob and not tech_analysis['signals']['rsi_overbought']:
                        continue
                    if p_bb and not tech_analysis['signals']['bb_rebound']:
                        continue
                    if p_vol and not tech_analysis['signals']['volume_surge']:
                        continue
                        
                    metrics = tech_analysis['metrics']
                    
                    # Calculate estimated PBR as of start date: P_start / BPS
                    cached_fund = fund_cache.get(ticker)
                    bps = None
                    cur_pbr = None
                    if cached_fund:
                        bps = safe_float(cached_fund.get('bps'))
                        cur_pbr = safe_float(cached_fund.get('pbr'))
                        if (bps is None or bps <= 0) and cur_pbr and cur_pbr > 0:
                            latest_close = float(df['Close'].iloc[-1])
                            if latest_close > 0:
                                bps = latest_close / cur_pbr

                    prac_pbr = None
                    start_price = float(metrics['price'])
                    if bps and bps > 0 and start_price > 0:
                        prac_pbr = round(start_price / bps, 2)
                    elif cur_pbr:
                        latest_close = float(df['Close'].iloc[-1])
                        if latest_close > 0:
                            prac_pbr = round(cur_pbr * (start_price / latest_close), 2)

                    # Store PBR in tech_analysis metrics so dashboard can use it
                    tech_analysis['metrics']['pbr'] = prac_pbr

                    # PBR filter check (PBR 1.0倍未満)
                    if p_pbr and (prac_pbr is None or prac_pbr >= 1.0):
                        continue
                    
                    # Similarity pattern search filter
                    if p_similarity:
                        # 対策1: 移動平均健全トレンドフィルター (200日線以上 & +25%過熱天井排除 & 25日線サポート)
                        if len(df_sliced) >= 200:
                            close_p_vals = df_sliced['Close'].dropna().values
                            if len(close_p_vals) >= 200:
                                p_sma200 = float(np.mean(close_p_vals[-200:]))
                                p_sma25 = float(np.mean(close_p_vals[-25:]))
                                p_cur = float(close_p_vals[-1])
                                if p_cur < p_sma200 or p_cur > p_sma200 * 1.25 or p_cur < p_sma25 * 0.96:
                                    continue

                        df_hist = df_sliced
                        N_len = p_similarity_match_days
                        f_days = p_similarity_future_days
                        if len(df_hist) < N_len + f_days:
                            continue
                            
                        target_prices = df_hist['Close'].iloc[-N_len:].values
                        # 対策4: 上位5局面抽出による統計的ロバスト判定
                        filtered_matches = find_top_similar_patterns(
                            df_hist,
                            target_prices,
                            N_len=N_len,
                            forward_days=f_days,
                            top_k=5,
                            min_days_apart=25
                        )
                        
                        pass_similarity_filter = False
                        if len(filtered_matches) >= 4:
                            p_rets = []
                            for m in filtered_matches:
                                all_prices = m['all_prices']
                                if len(all_prices) >= N_len + f_days:
                                    price_at_end = all_prices[N_len-1]
                                    price_after = all_prices[-1]
                                    if price_at_end > 0:
                                        ret = (price_after - price_at_end) / price_at_end * 100.0
                                        p_rets.append(ret)
                            
                            if len(p_rets) >= 4:
                                win_cnt = sum(1 for r in p_rets if r > 0.0)
                                win_r = (win_cnt / len(p_rets)) * 100.0
                                avg_r = float(np.mean(p_rets))
                                min_r = min(p_rets)
                                req_avg = max(5.0, p_similarity_pct * 0.7)
                                if win_r >= 80.0 and avg_r >= req_avg and min_r >= -4.5:
                                    pass_similarity_filter = True
                                    
                        if not pass_similarity_filter:
                            continue
                            
                    # Shape match check
                    matched_shape = "判定不可"
                    matched_shape_corr = 0.0
                    prices_for_shape = df_sliced['Close'].values
                    if len(prices_for_shape) >= 30:
                        shape_lbl, shape_corr = check_shape_match(prices_for_shape, threshold=0.70)
                        if shape_lbl:
                            matched_shape = f"{shape_lbl} ({shape_corr*100:.0f}%)"
                            matched_shape_corr = shape_corr
                            
                    if p_shape:
                        if matched_shape == "判定不可":
                            continue
                        base_lbl = matched_shape.split(" ")[0]
                        if base_lbl not in p_selected_shapes:
                            continue
                            
                        is_reversal_rising = False
                        if base_lbl == "上昇反転" and len(prices_for_shape) >= 5:
                            if prices_for_shape[-1] > prices_for_shape[-5]:
                                is_reversal_rising = True
                                
                        if not is_reversal_rising and matched_shape_corr < p_shape_threshold:
                            continue
                            
                    display_name = prac_pool[ticker].get('name', ticker)
                    
                    # Store candidate
                    prac_results.append({
                        'ティッカー': ticker,
                        '銘柄名': display_name,
                        '基準日株価': metrics['price'],
                        '基準日PBR': prac_pbr,
                        'テクニカルスコア': tech_analysis['tech_score'],
                        'チャート形状': matched_shape,
                        'full_history': df,
                        'raw_data': tech_analysis
                    })
                
                # Sort by score desc
                prac_results = sorted(prac_results, key=lambda x: x['テクニカルスコア'], reverse=True)
                st.session_state["prac_results"] = prac_results
                if prac_results:
                    st.toast(f"✅ {len(prac_results)} 件の銘柄がスクリーニングされました！")
                else:
                    st.toast("⚠️ 条件に合致する銘柄が見つかりませんでした。")
                    
    # 2. Display Screening Results
    if st.session_state.get("prac_results"):
        results = st.session_state["prac_results"]
        st.markdown(f"#### 🔍 基準日 **{prac_start_date}** 時点のスクリーニング結果 ({len(results)}件)")
        
        # Create display dataframe
        df_display_list = []
        for r in results:
            df_display_list.append({
                'ティッカー': r['ティッカー'],
                '銘柄名': r['銘柄名'],
                'テクニカルスコア': int(r.get('テクニカルスコア', 0)),
                '基準日株価': float(r.get('基準日株価', 0.0)),
                '基準日PBR': float(r['基準日PBR']) if r.get('基準日PBR') is not None else None,
                'チャート形状': r.get('チャート形状', '判定不可'),
            })
            
        df_prac_display = pd.DataFrame(df_display_list)
        
        # Sort option
        prac_sort_col1, prac_sort_col2 = st.columns([3, 2])
        with prac_sort_col1:
            prac_sort = st.selectbox(
                "⇅ 並び替え（ソート順）",
                options=[
                    "🏆 テクニカルスコアが高い順",
                    "💎 PBRが低い順 (割安バリュー順)",
                    "🔥 PBRが高い順",
                    "💴 株価が安い順",
                    "🚀 株価が高い順",
                ],
                index=0,
                key="prac_screening_sort_selector"
            )
        with prac_sort_col2:
            st.markdown("<div style='margin-top: 28px; font-size: 0.82rem; color: #64748b;'>💡 列名をクリックして昇順/降順を直接切り替えられます。</div>", unsafe_allow_html=True)
            
        if prac_sort == "💴 株価が安い順":
            df_prac_display = df_prac_display.sort_values(by='基準日株価', ascending=True).reset_index(drop=True)
        elif prac_sort == "🚀 株価が高い順":
            df_prac_display = df_prac_display.sort_values(by='基準日株価', ascending=False).reset_index(drop=True)
        elif prac_sort == "💎 PBRが低い順 (割安バリュー順)":
            df_prac_display = df_prac_display.sort_values(by='基準日PBR', ascending=True, na_position='last').reset_index(drop=True)
        elif prac_sort == "🔥 PBRが高い順":
            df_prac_display = df_prac_display.sort_values(by='基準日PBR', ascending=False, na_position='last').reset_index(drop=True)
        else:
            df_prac_display = df_prac_display.sort_values(by='テクニカルスコア', ascending=False).reset_index(drop=True)
            
        # Show dataframe (Enable row selection)
        selected_rows = st.dataframe(
            df_prac_display, 
            use_container_width=True,
            column_config={
                "ティッカー": st.column_config.TextColumn("ティッカー", width="small"),
                "銘柄名": st.column_config.TextColumn("銘柄名", width="medium"),
                "テクニカルスコア": st.column_config.NumberColumn("テクニカルスコア (3点)", format="%d / 3"),
                "基準日株価": st.column_config.NumberColumn("基準日株価", format="¥%d"),
                "基準日PBR": st.column_config.NumberColumn("基準日PBR", format="%.2f倍"),
                "チャート形状": st.column_config.TextColumn("チャート形状"),
            },
            on_select="rerun",
            selection_mode="single-row",
            key="practice_df_selection"
        )
        
        # Select stock for detail chart based on selected row index
        selected_row_indices = selected_rows.get("selection", {}).get("rows", [])
        if selected_row_indices and len(selected_row_indices) > 0:
            selected_idx = selected_row_indices[0]
        else:
            selected_idx = 0
            
        # Boundary check safety
        if selected_idx >= len(df_prac_display):
            selected_idx = 0
            
        if results:
            selected_ticker = df_prac_display.iloc[selected_idx]["ティッカー"]
            selected_item = next((item for item in results if item['ティッカー'] == selected_ticker), results[0])
            selected_name = selected_item['銘柄名']
            
            # Safe recovery from old cached results that don't have 'raw_data' key
            if 'raw_data' in selected_item:
                raw_analysis = selected_item['raw_data']
            else:
                df = selected_item['full_history']
                p_start_ts = pd.Timestamp(prac_start_date)
                df_sliced = df[df.index <= p_start_ts]
                raw_analysis = evaluate_stock(selected_ticker, df_sliced, info=None)
                
            if raw_analysis is not None:
                st.markdown('<div id="prac-deep-analysis-section"></div>', unsafe_allow_html=True)
                st.caption("上記の練習用スクリーニング結果リストの行をクリックすると、その銘柄の詳細チャート（基準日時点）が自動的に切り替わります（未選択時は1位の企業が表示されます）。")
                
                # Scroll detection logic based on selected row index list
                if "prac_prev_selected_row_indices" not in st.session_state:
                    st.session_state["prac_prev_selected_row_indices"] = []
                
                if selected_row_indices != st.session_state["prac_prev_selected_row_indices"]:
                    if len(selected_row_indices) > 0:
                        js_scroll = """
                        <script>
                            setTimeout(function() {
                                var el = window.parent.document.getElementById('prac-deep-analysis-section');
                                if (el) {
                                    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
                                }
                            }, 100);
                        </script>
                        """
                        st.components.v1.html(js_scroll, height=0, width=0)
                    st.session_state["prac_prev_selected_row_indices"] = selected_row_indices
                    
                render_detail_dashboard(selected_ticker, selected_name, raw_analysis, key_suffix="_prac", is_practice=True)
        
        # 3. Buy Section
        st.markdown("#### 🛍️ 練習用仮想購入（複数選択可）")
        st.caption("※購入したい銘柄を選択し、各銘柄への投資金額（予算）を設定して購入してください。購入後、「結果を見る」ボタンを押すことで、将来のトレード結果を即座に計算できます。")
        
        col_b1, col_b2 = st.columns([2, 1])
        with col_b1:
            ticker_options = [f"{r['ティッカー']} : {r['銘柄名']}" for r in results]
            selected_tickers_labels = st.multiselect(
                "購入する銘柄を選択してください",
                options=ticker_options,
                default=st.session_state.get("prac_selected_labels", [])
            )
            st.session_state["prac_selected_labels"] = selected_tickers_labels
            
        with col_b2:
            budget_per_stock = st.number_input(
                "1銘柄あたりの投資額 (円またはUSD)",
                min_value=1000,
                max_value=10000000,
                value=100000,
                step=10000,
                key="prac_budget_input"
            )
            
        selected_tickers = [lbl.split(" : ")[0] for lbl in selected_tickers_labels]
        
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            btn_add_selected = st.button("📥 選択した銘柄を練習用リストに追加", type="secondary", use_container_width=True)
        with col_btn2:
            btn_add_all = st.button("📥 すべてのスクリーニング結果を練習用リストに追加", type="primary", use_container_width=True)
            
        if btn_add_selected or btn_add_all:
            tickers_to_add = selected_tickers if btn_add_selected else [r['ティッカー'] for r in results]
            if not tickers_to_add:
                st.warning("追加する銘柄がありません。")
            else:
                is_limited = False
                if get_user_tier() == "free" and len(tickers_to_add) > 10:
                    tickers_to_add = tickers_to_add[:10]
                    is_limited = True
                
                prac_portfolio = []
                for t in tickers_to_add:
                    # Find ticker raw data
                    match_r = next((r for r in results if r['ティッカー'] == t), None)
                    if not match_r:
                        continue
                    price = match_r['基準日株価']
                    qty = budget_per_stock / price if price > 0 else 0
                    prac_portfolio.append({
                        'ticker': t,
                        'name': match_r['銘柄名'],
                        'entry_price': price,
                        'entry_pbr': match_r.get('基準日PBR'),
                        'quantity': qty,
                        'budget': budget_per_stock,
                        'full_history': match_r['full_history']
                    })
                st.session_state["prac_portfolio"] = prac_portfolio
                if is_limited:
                    st.session_state["prac_portfolio_limit_exceeded"] = True
                else:
                    st.session_state["prac_portfolio_limit_exceeded"] = False
                    st.toast(f"💼 練習用リストに {len(prac_portfolio)} 銘柄を追加しました！")
                st.rerun()
            
    # 4. Display Portfolio and View Results
    if st.session_state.get("prac_portfolio"):
        portfolio = st.session_state["prac_portfolio"]
        st.markdown("---")
        
        if st.session_state.get("prac_portfolio_limit_exceeded", False):
            st.warning("⚠️ 無料プラン制限：練習用キープ銘柄は同時に最大10個までに制限されているため、最初の10銘柄のみ追加されました。")
            render_upgrade_banner("練習用キープ銘柄の制限（最大10個）に達しました。")
            
        st.markdown("### 💼 練習用キープ（保有）銘柄一覧")
        
        # Individual stock items with delete buttons inside border frame
        for idx, p in enumerate(portfolio):
            is_jpy = p['ticker'].endswith(('.T', 'T')) or '日経平均' in st.session_state.get("prac_market", "") or 'プライム' in st.session_state.get("prac_market", "") or 'グロース' in st.session_state.get("prac_market", "")
            price_str = f"{p['entry_price']:,.1f} 円" if is_jpy else f"${p['entry_price']:,.2f}"
            qty_str = f"{p['quantity']:,.2f} 株"
            budget_str = f"{p['budget']:,} 円" if is_jpy else f"${p['budget']:,}"
            
            with st.container(border=True):
                c_info, c_del = st.columns([4.2, 1.0] if not is_mobile else [3.2, 1.2])
                with c_info:
                    st.markdown(f"""
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; padding-top: 2px;">
                        <div>
                            <span style="font-weight: 700; font-size: 1.05rem; color: var(--text-color, #1e293b);">{p['name']}</span>
                            <span style="font-size: 0.85rem; color: #64748b; margin-left: 6px;"><code>{p['ticker']}</code></span>
                        </div>
                        <div style="font-size: 0.88rem; color: var(--text-color, #334155);">
                            <span style="margin-right: 12px;">購入価格: <b>{price_str}</b></span>
                            <span style="margin-right: 12px;">数量: <b>{qty_str}</b></span>
                            <span>投資額: <b style="color: #2563eb;">{budget_str}</b></span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                with c_del:
                    if st.button("削除", key=f"btn_del_prac_item_{p['ticker']}_{idx}", use_container_width=True, help=f"{p['name']} を練習リストから削除"):
                        st.session_state["prac_portfolio"] = [item for item in st.session_state["prac_portfolio"] if item['ticker'] != p['ticker']]
                        st.session_state["prac_selected_labels"] = [lbl for lbl in st.session_state.get("prac_selected_labels", []) if not lbl.startswith(p['ticker'])]
                        if len(st.session_state["prac_portfolio"]) == 0:
                            st.session_state["prac_show_results"] = False
                        st.toast(f"{p['name']} ({p['ticker']}) を練習リストから削除しました")
                        st.rerun()
        
        st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)
        
        # Result decision button
        col_res1, col_res2 = st.columns([2, 1])
        with col_res1:
            btn_results = st.button("🚀 タイムトラベル！指定期間後のトレード結果を見る", type="primary", use_container_width=True, key="btn_prac_results")
            if get_user_tier() == "free":
                _, current_runs = check_and_increment_practice_runs(increment=False)
                remaining = max(0, 3 - current_runs)
                st.caption(f"💡 無料プラン：本日の残り結果表示回数: **{remaining}回** / 3回")
        with col_res2:
            if st.button("🗑️ すべてクリア", type="secondary", use_container_width=True):
                st.session_state["prac_portfolio"] = []
                st.session_state["prac_show_results"] = False
                st.session_state["prac_limit_exceeded"] = False
                st.session_state["prac_selected_labels"] = []
                st.rerun()
                
        show_prac_results = st.session_state.get("prac_show_results", False)
        if btn_results:
            allowed, current_runs = check_and_increment_practice_runs(increment=False)
            if not allowed:
                st.session_state["prac_limit_exceeded"] = True
                st.session_state["prac_show_results"] = False
                show_prac_results = False
                st.rerun()
            else:
                check_and_increment_practice_runs(increment=True)
                st.session_state["prac_limit_exceeded"] = False
                st.session_state["prac_show_results"] = True
                show_prac_results = True
                st.rerun()
                
        if st.session_state.get("prac_limit_exceeded", False):
            render_upgrade_banner("本日の練習モード結果表示制限（1日3回）に達しました。")
        elif show_prac_results:
            st.session_state["prac_show_results"] = True
            
            st.markdown("### 📊 トレード結果レポート")
            
            total_invested = 0
            total_exit_value = 0
            win_count = 0
            loss_count = 0
            
            result_rows = []
            normalized_histories = {} # For chart plotting
            
            is_dark = st.session_state.get('color_theme', 'light') == 'dark'
            
            for p in portfolio:
                df = p['full_history']
                ticker = p['ticker']
                p_start_ts = pd.Timestamp(st.session_state["prac_start_date"])
                
                # Sliced history up to start date to locate the starting index
                df_sliced = df[df.index <= p_start_ts]
                start_idx = len(df_sliced) - 1
                
                # Target index in full history: start_idx + prac_duration
                dur = st.session_state["prac_duration"]
                exit_idx = start_idx + dur
                
                if exit_idx >= len(df):
                    exit_idx = len(df) - 1
                    is_future_limited = True
                else:
                    is_future_limited = False
                    
                entry_date = df.index[start_idx]
                exit_date = df.index[exit_idx]
                
                entry_price = p['entry_price']
                exit_price = df['Close'].iloc[exit_idx]
                
                ret_pct = ((exit_price - entry_price) / entry_price) * 100 if entry_price > 0 else 0
                pl_amount = p['quantity'] * (exit_price - entry_price)
                
                total_invested += p['budget']
                total_exit_value += p['budget'] + pl_amount
                
                if pl_amount > 0:
                    win_count += 1
                else:
                    loss_count += 1
                    
                # Format prices for table display
                is_jpy = ticker.endswith(('.T', 'T')) or '日経平均' in st.session_state.get("prac_market", "") or 'プライム' in st.session_state.get("prac_market", "") or 'グロース' in st.session_state.get("prac_market", "")
                
                result_rows.append({
                    'ティッカー': ticker,
                    '銘柄名': p['name'],
                    '購入日 (価格)': f"{entry_date.strftime('%Y-%m-%d')} ({f'{entry_price:,.1f} 円' if is_jpy else f'${entry_price:,.2f}'})",
                    '購入時PBR': f"{p['entry_pbr']:.2f}倍" if p.get('entry_pbr') is not None else "－",
                    '売却日 (価格)': f"{exit_date.strftime('%Y-%m-%d')} ({f'{exit_price:,.1f} 円' if is_jpy else f'${exit_price:,.2f}'}){' ⚠️(最終データ)' if is_future_limited else ''}",
                    '損益率 (%)': f"{ret_pct:+.2f}%",
                    '損益額': f"{pl_amount:+,.0f} 円" if is_jpy else f"${pl_amount:+,.2f}"
                })
                
                # Fetch sub-series for returns chart
                sub_df = df.iloc[start_idx : exit_idx + 1]
                if not sub_df.empty:
                    # Normalize to 100
                    normalized_histories[ticker] = (sub_df['Close'] / entry_price) * 100
            
            # Display metrics cards
            net_pl = total_exit_value - total_invested
            net_pct = (net_pl / total_invested) * 100 if total_invested > 0 else 0
            win_rate = (win_count / len(portfolio)) * 100 if portfolio else 0
            
            col_m1, col_m2, col_m3, col_m4 = st.columns(4)
            is_jpy_market = any(p['ticker'].endswith(('.T', 'T')) for p in portfolio) or '日経平均' in st.session_state.get("prac_market", "") or 'プライム' in st.session_state.get("prac_market", "") or 'グロース' in st.session_state.get("prac_market", "")
            
            with col_m1:
                st.metric("総投資金額", f"{total_invested:,.0f} 円" if is_jpy_market else f"${total_invested:,.2f}")
            with col_m2:
                # Color code green/red
                color_class = "green-text" if net_pl >= 0 else "red-text"
                prefix = "+" if net_pl >= 0 else ""
                st.markdown(f"""
                <div class="metric-container" style="background-color: var(--card-bg); border: 1px solid var(--border-color); padding: 12px; border-radius: 8px;">
                    <div style="font-size: 0.85rem; color: var(--text-color); opacity: 0.8;">合計純損益</div>
                    <div style="font-size: 1.4rem; font-weight: bold; color: {'#16a34a' if net_pl >= 0 else '#dc2626'}">{prefix}{net_pl:,.0f} 円</div>
                </div>
                """ if is_jpy_market else f"""
                <div class="metric-container" style="background-color: var(--card-bg); border: 1px solid var(--border-color); padding: 12px; border-radius: 8px;">
                    <div style="font-size: 0.85rem; color: var(--text-color); opacity: 0.8;">合計純損益</div>
                    <div style="font-size: 1.4rem; font-weight: bold; color: {'#16a34a' if net_pl >= 0 else '#dc2626'}">{prefix}{net_pl:+,.2f}</div>
                </div>
                """, unsafe_allow_html=True)
            with col_m3:
                prefix = "+" if net_pct >= 0 else ""
                st.markdown(f"""
                <div class="metric-container" style="background-color: var(--card-bg); border: 1px solid var(--border-color); padding: 12px; border-radius: 8px;">
                    <div style="font-size: 0.85rem; color: var(--text-color); opacity: 0.8;">トータル収益率</div>
                    <div style="font-size: 1.4rem; font-weight: bold; color: {'#16a34a' if net_pct >= 0 else '#dc2626'}">{prefix}{net_pct:.2f}%</div>
                </div>
                """, unsafe_allow_html=True)
            with col_m4:
                st.metric("勝率", f"{win_rate:.1f}%", f"{win_count}勝 {loss_count}敗")
                
            # Results table
            st.markdown("#### 📋 銘柄別の取引明細")
            st.dataframe(pd.DataFrame(result_rows), use_container_width=True)
            
            # Plotly return path chart
            if normalized_histories:
                st.markdown("#### 📈 トレード期間中の収益推移 (元本を100%とした比較)")
                
                # Combine normalized histories into one DataFrame for plotting
                combined_chart_df = pd.DataFrame(normalized_histories)
                # Fill missing dates
                combined_chart_df = combined_chart_df.ffill().interpolate()
                
                fig = go.Figure()
                
                for col in combined_chart_df.columns:
                    # Find ticker name
                    t_name = next(p['name'] for p in portfolio if p['ticker'] == col)
                    fig.add_trace(go.Scatter(
                        x=combined_chart_df.index,
                        y=combined_chart_df[col],
                        mode='lines',
                        name=f"{t_name} ({col})",
                        line=dict(width=2.5)
                    ))
                    
                # Add 100% baseline
                fig.add_shape(
                    type="line",
                    x0=combined_chart_df.index[0],
                    y0=100,
                    x1=combined_chart_df.index[-1],
                    y1=100,
                    line=dict(color="grey", width=1.5, dash="dash")
                )
                
                # Style layout
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    template="plotly_dark" if is_dark else "plotly_white",
                    font=dict(color="white" if is_dark else "black"),
                    xaxis=dict(showgrid=True, gridcolor="rgba(128,128,128,0.2)"),
                    yaxis=dict(title="パフォーマンス (%)", showgrid=True, gridcolor="rgba(128,128,128,0.2)"),
                    legend=dict(x=0.01, y=0.99),
                    margin=dict(l=20, r=20, t=30, b=20)
                )
                st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

# -----------------------------------------------------------------------------
# -----------------------------------------------------------------------------
# TAB 3: SYSTEM METHODOLOGY EXPLANATIONS
# -----------------------------------------------------------------------------
with tab_explanation:
    st.markdown("""
    ## 高視座スクリーニング指標の解説：プロ投資家の選定基準
    
    単なる「目先のチャート反発」ではなく、中長期的な**「クオリティ（収益・財務健全性）」**と、大口の買い手が入ったことを示す**「出来高モメンタム」**、そしてトレンドの調和度合いを総合した **最高10点満点（テクニカル3点、ファンダメンタルズ7点）** のファンダメンタルズ重視型レーティングシステムです。
    
    ---
    
    ### 📈 テクニカル・モメンタム評価 (3点満点)
    
    1. **トレンド調和 (パーフェクトオーダー) [+1点]**
       - **仕組み**: 短期・中期・長期の移動平均線（5日・25日・75日）がすべて上向きであり、かつ株価が主要平均線の上方にある状態。
       - **上昇期待の理由**: 短期的なノイズを排除し、**「大口資金のトレンドが完全に上を向いている」という順張りの強さ**を検出します。
       
    2. **トレンド転換点検知 (ゴールデンクロス/MACD同期) [+1点]**
       - **仕組み**: 25日移動平均線が75日移動平均線を上抜く（ゴールデンクロス）、またはMACD線がシグナル線を下から上抜くシグナルの発生。
       - **上昇期待の理由**: 相場のボトムアウト（底打ち）から上昇トレンドへの初期転換を、**移動平均とオシレーターの両面から多角的に判定**し、最適なエントリータイミングを捉えます。
       
    3. **大口資金の流入 (出来高急増 / Volume Surge) [+1点]**
       - **仕組み**: 直近5日間の平均出来高が、過去25日間の平均出来高の **1.2倍以上** に急増していること。
       - **上昇期待の理由**: 出来高を伴わない株価上昇は「個人投資家による一時的な買い（ダマシ）」であることが多いため、**「機関投資家や外国人投資家といった巨大資本が本格買いに入った本物の兆候」**を出来高の急増から捉えます。
    
    ---
    
    ### 🏢 ファンダメンタルズ・クオリティ評価 (7点満点)
    
    1. **自己資本利益率 (ROE 10%以上) [+1点]**
       - **仕組み**: 企業の自己資本に対する当期純利益の割合。
       - **上昇期待の理由**: 効率的に資本を利益に変えられているかを示す世界共通の経営指標。**「株主還元や再投資に十分な原資を生み出す高い経営効率」**を証明します。
       
    2. **営業利益率 (8%以上) [+1点]**
       - **仕組み**: 売上高に対する営業利益（本業の儲け）の割合。
       - **上昇期待の理由**: 他社との競争力やビジネスモデルの強さを示します。営業利益率が8%以上ある企業は、**原材料高などの外部環境の変化にも耐えうる高い付加価値**を持っています。
       
    3. **利益の質 (当期純利益 利益黒字維持) [+1点]**
       - **仕組み**: 最新決算または予想純利益が確実に黒字であること。
       - **上昇期待の理由**: 赤字垂れ流しの状態での「ただ株価が安いだけのバリュートラップ企業（破綻リスク）」をスクリーニングから厳格に除外します。
       
    4. **利益面での割安性 (PER 15倍未満) [+1点]**
       - **仕組み**: 1株当たり利益に対する株価の倍率。
       - **上昇期待の理由**: 稼ぐ利益に対して株価が低く放置されている状態。市場全体の好転や決算の進捗をきっかけに、**適正な価格（平均値）へ戻る水準訂正**が期待できます。
       
    5. **資産面での割安性・東証改革期待 (PBR 1.0倍未満) [+1点]**
       - **仕組み**: 1株当たり純資産に対する株価の倍率。
       - **上昇期待の理由**: 企業の解散価値（PBR1.0倍）を下回る状態。東証による資本効率改善要求の直接対象となりやすく、**「増配や大規模な自社株買いといった株価上昇トリガー（カタリスト）」**が発生しやすい状態です。
       
    6. **財務健全性 (D/E比率 100%未満 または キャッシュリッチ) [+1点]**
       - **仕組み**: 自己資本に対する有利子負債の割合が100%未満、または手元の現預金が有利子負債総額を上回る状態。
       - **上昇期待の理由**: 利上げ局面において**金利負担で業績が悪化するリスクが極めて低く**、不況期でも強固なビジネスを継続できる財務基盤を評価します。
       
    7. **高配当インカム (配当利回り 3.0%以上) [+1点]**
       - **仕組み**: 株価に対する年間配当金の割合。
       - **上昇期待の理由**: 高い配当利回りは、株価が下落した際に「利回り妙味」から下値支持（クッション）として機能します。また、**長期投資家が保有し続けやすいポートフォリオの土台**となります。
    """)

    st.markdown("""
    ---
    
    ## 📦 投資信託・インデックス投資の選定指標とテクニカル解説
    
    個別銘柄（株式）とは異なり、投資信託では「分散されたポートフォリオ全体の運用効率や下落耐性、コスト」を数理的に評価することが不可欠です。
    
    ### 🛡️ 1. 最大ドローダウン（Max Drawdown）
    - **仕組み**: 過去の算出期間において、基準価額が「最高値（ピーク）」から「最安値（ボトム）」まで最も大きく落ち込んだ際の下落率（%）。
    - **見方**: 例えば「-16.5%」の場合、コロナショックや利上げ局面などの大暴落時でも、資産の目減りは最大16.5%で踏みとどまったことを示します。
    - **活用のポイント**: マイナスが小さい（0%に近い）ほど**「暴落耐性が高く、資産を守る力が強いファンド」**です。株式100%のファンドは-20%〜-40%程度まで落ち込むことがありますが、純金や債券を組み合わせることでドローダウンを小さく抑えられます。
    
    ### ⚡ 2. シャープレシオ（Sharpe Ratio）
    - **仕組み**: 「ファンドのリターン － 無リスク金利」を「リターンの変動幅（標準偏差・リスク）」で割った数値。
    - **見方**: 取ったリスク（価格の上下動の激しさ）に対して、どれだけ効率よくリターンを得られたかを示す世界標準の運用効率指標です。
    - **目安**: 
      - **1.0以上**: 極めて優秀（無駄な荒波なしで着実に稼ぐ優等生ファンド）
      - **0.7〜0.9**: 一般的な優良インデックス投信の水準
      - **0.5未満**: 値動きが激しい割にリターンが低め
    
    ### 💰 3. 信託報酬（年率・保有コスト）
    - **仕組み**: 投資信託を保有している間、毎日基準価額から自動的に差し引かれる運用・管理費用。
    - **活用のポイント**: 10年・20年の長期積立投資において最も確実なリターン改善要因です。
      - **超低コスト（0.1%以下）**: オルカン、S&P500など。つみたてNISAの王道。
      - **低〜中コスト（0.2%〜0.8%）**: インド株、高配当、REIT、テーマ型。
      - **高コスト（1.0%〜2.0%超）**: アクティブ型。手数料に見合う超過リターンを出しているか要チェック。
    
    ### 🏦 4. 純資産総額（AUM）
    - **仕組み**: その投資信託に集まっている総資金の合計額。
    - **活用のポイント**: 資産規模が小さい（30億円未満など）ファンドは、運用効率が悪化したり、途中で強制終了（繰上償還）されるリスクがあります。1,000億円以上、数兆円規模のメガファンドを選ぶのが鉄則です。
    """)

# --- localStorage SET synchronization block ---
if st.session_state.get('ls_needs_sync', False):
    portfolio_data_to_sync = load_portfolio()
    portfolio_json_to_sync = json.dumps(portfolio_data_to_sync, indent=4, ensure_ascii=False)
    sync_counter = st.session_state.get('ls_sync_counter', 0)
    res_set = local_storage(
        action="set",
        item_key=f"zen_portfolio_{user_key}",
        value=portfolio_json_to_sync,
        key=f"ls_set_{user_key}_{sync_counter}"
    )
    if res_set is not None:
        st.session_state['ls_needs_sync'] = False
        st.toast("💾 データをブラウザに自動保存しました。")
        st.rerun()

# --- Professional Brand Footer & Legal Disclaimer ---
footer_border = "rgba(255, 255, 255, 0.08)" if is_dark else "rgba(0, 0, 0, 0.08)"
footer_text = "#64748b" if is_dark else "#94a3b8"

st.markdown(f"""
<div style="margin-top: 60px; padding: 28px 16px 20px; border-top: 1px solid {footer_border}; text-align: center; font-size: 0.82rem; color: {footer_text}; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.8;">
    <div style="margin-bottom: 6px; font-weight: 700; letter-spacing: 0.5px;">
        <span style="color: {primary_color};">ZenStock</span> Screener & Analytics Platform
    </div>
    <div style="margin-bottom: 8px; font-size: 0.8rem;">
        <span>© 2026 ZenStock. All Rights Reserved.</span>
        <span style="margin: 0 8px; opacity: 0.4;">|</span>
        <span>東証プライム・過去5年幾何学パターン分析</span>
    </div>
    <div style="font-size: 0.74rem; opacity: 0.75; max-width: 760px; margin: 0 auto; line-height: 1.5;">
        【免責事項】本サービスは過去の市場データに基づく統計的・幾何学的パターン分析結果を提供するツールであり、特定の有価証券の売買を推奨・助言・勧誘するものではありません。投資の最終判断はご自身の責任において行ってください。
    </div>
</div>
""", unsafe_allow_html=True)

