"""
ZenStock LINE Webhook & LIFF Server
FastAPI-based server providing:
  - GET /liff: LIFF Interactive Slider Settings
  - POST /webhook: LINE Messaging API Webhook
  - POST /api/scan: Direct scan execution
  - Background task processing for real-time sniper scanning
"""

import os
import sys
import hmac
import json
import base64
import hashlib
import re
import requests
import time
import resource
from typing import Optional
from fastapi import FastAPI, Request, Header, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

# Import screener logic
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)
import threading
import sniper_position_manager as spm
import sniper_history_manager as shm
from daily_sniper_screener import run_sniper_screening, send_line_message, warm_up_cache

app = FastAPI(title="ZenStock LINE Bot & LIFF")

# Enable CORS for LIFF iframe and external origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SERVER_START_TIME = time.time()
LAST_HEALTH_PING = 0
HEALTH_PING_COUNT = 0

def get_memory_mb():
    try:
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == "darwin":
            return round(rss / (1024 * 1024), 1)
        return round(rss / 1024, 1)
    except Exception:
        return 0.0

@app.on_event("startup")
def startup_event():
    print("🚀 Server starting: launching background cache pre-warm...")
    threading.Thread(target=warm_up_cache, daemon=True).start()
    start_morning_scheduler()

# Mount Static Files
static_dir = os.path.join(BASE_DIR, "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# LINE Configurations
LINE_CHANNEL_ACCESS_TOKEN = os.environ.get(
    "LINE_CHANNEL_ACCESS_TOKEN",
    "+0Ql7i4RQPQM6mDsg1H679hpdIDWRU9clQ3q4XoR9Mgz3es3mhsQJOJNQKHVhVHwO4OmUeQnYxw7cCkXrqzETunIi+VrDX8P19aoBnefzQVKaBSuKDp9kb8rj+QT3rdI4VX7UjaL+K+0NfKW1FWgwQdB04t89/1O/w1cDnyilFU="
)
LINE_CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "")
LINE_LIFF_ID = os.environ.get("LINE_LIFF_ID", "2011538719-L0SX8ZZU")
LINE_USER_ID = os.environ.get("LINE_USER_ID", "U808d7431c75b1a6dded4e6be45447e27")
USER_PREF_FILE = os.path.join(BASE_DIR, "user_preferences.json")

# Firebase Firestore Configuration
FIREBASE_PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID", "zenstock-screener")
FIREBASE_API_KEY = os.environ.get("FIREBASE_API_KEY", "AIzaSyDyq0O937Xeyc7dhNQqh8HL01KkjZuCwUI")
FIRESTORE_REGISTRY_DOC = "line_subscriber_registry"

# In-memory preference cache & lock
_PREFS_CACHE = {}
_PREFS_CACHE_TIME = 0.0
_PREFS_CACHE_TTL = 60.0  # 60 seconds TTL

# In-memory debug logs (last 50 events)
RECENT_LOGS = []

def add_log(message: str):
    import datetime
    timestamp = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%H:%M:%S")
    entry = f"[{timestamp}] {message}"
    print(entry, flush=True)
    RECENT_LOGS.append(entry)
    if len(RECENT_LOGS) > 50:
        RECENT_LOGS.pop(0)

def verify_signature(body_bytes: bytes, signature: str) -> bool:
    """Verify LINE Webhook signature if secret is set."""
    if not LINE_CHANNEL_SECRET:
        return True
    hash_val = hmac.new(
        LINE_CHANNEL_SECRET.encode('utf-8'),
        body_bytes,
        hashlib.sha256
    ).digest()
    expected = base64.b64encode(hash_val).decode('utf-8')
    is_valid = hmac.compare_digest(expected, signature)
    if not is_valid:
        add_log(f"⚠️ Signature verification FAILED! expected={expected[:8]}... got={signature[:8]}...")
    return is_valid

def reply_line_message(reply_token: str, message_text: str):
    """Send immediate reply to user via LINE Reply API."""
    if not reply_token or not LINE_CHANNEL_ACCESS_TOKEN:
        add_log("⚠️ reply_line_message: missing reply_token or token")
        return False
    url = "https://api.line.me/v2/bot/message/reply"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}"
    }
    payload = {
        "replyToken": reply_token,
        "messages": [
            {
                "type": "text",
                "text": message_text
            }
        ]
    }
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        if res.status_code == 200:
            add_log(f"✅ Reply sent successfully (token: {reply_token[:8]}...)")
            return True
        else:
            add_log(f"❌ Reply API error: {res.status_code} - {res.text}")
            return False
    except Exception as e:
        add_log(f"❌ Reply exception: {e}")
        return False

def get_line_user_profile(user_id: str) -> dict:
    """Fetch LINE user profile (display name, picture)."""
    if not LINE_CHANNEL_ACCESS_TOKEN or not user_id:
        return {}
    url = f"https://api.line.me/v2/bot/profile/{user_id}"
    headers = {"Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}"}
    try:
        res = requests.get(url, headers=headers, timeout=5)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        add_log(f"⚠️ Profile API error: {e}")
    return {}

def fetch_preferences_from_firestore() -> dict:
    """Fetch subscriber registry from Firestore portfolios/line_subscriber_registry."""
    url = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/portfolios/{FIRESTORE_REGISTRY_DOC}"
    if FIREBASE_API_KEY:
        url += f"?key={FIREBASE_API_KEY}"
    try:
        res = requests.get(url, timeout=6)
        if res.status_code == 200:
            doc = res.json()
            raw_json = doc.get("fields", {}).get("registry_json", {}).get("stringValue", "")
            if raw_json:
                data = json.loads(raw_json)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        add_log(f"⚠️ Firestore fetch preferences error: {e}")
    return {}

def save_preferences_to_firestore(prefs: dict):
    """Persist subscriber registry to Firestore portfolios/line_subscriber_registry."""
    url = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/portfolios/{FIRESTORE_REGISTRY_DOC}"
    if FIREBASE_API_KEY:
        url += f"?key={FIREBASE_API_KEY}"
    body = {
        "fields": {
            "registry_json": {
                "stringValue": json.dumps(prefs, ensure_ascii=False)
            }
        }
    }
    try:
        res = requests.patch(url, json=body, timeout=6)
        if res.status_code == 200:
            add_log(f"☁️ [FIRESTORE SYNC] Saved {len(prefs)} subscribers to cloud registry.")
            return True
        else:
            add_log(f"⚠️ Firestore sync warning: {res.status_code} - {res.text[:100]}")
    except Exception as e:
        add_log(f"⚠️ Firestore save preferences error: {e}")
    return False

def load_all_preferences(force_refresh_firestore=False) -> dict:
    global _PREFS_CACHE, _PREFS_CACHE_TIME
    now = time.time()
    
    # 1. Use memory cache if fresh and not forced
    if not force_refresh_firestore and _PREFS_CACHE and (now - _PREFS_CACHE_TIME) < _PREFS_CACHE_TTL:
        return _PREFS_CACHE

    prefs = {}
    
    # 2. Try loading from local file
    if os.path.exists(USER_PREF_FILE):
        try:
            with open(USER_PREF_FILE, "r", encoding="utf-8") as f:
                prefs = json.load(f)
        except Exception:
            prefs = {}

    # 3. Fetch from Firestore to restore any data lost across Render restarts
    fs_prefs = fetch_preferences_from_firestore()
    if fs_prefs:
        merged = dict(fs_prefs)
        merged.update(prefs)
        prefs = merged
    
    # 4. Guarantee Admin account exists
    if LINE_USER_ID not in prefs:
        prefs[LINE_USER_ID] = {
            "name": "村本拓海 (管理者)",
            "match_days": 50,
            "hold_days": 15,
            "thresh": 8.0,
            "pbr": 1.0,
            "active": True,
            "registered_at": "初期登録"
        }
    
    # Update local disk cache and memory cache
    try:
        with open(USER_PREF_FILE, "w", encoding="utf-8") as f:
            json.dump(prefs, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    _PREFS_CACHE = prefs
    _PREFS_CACHE_TIME = now
    return prefs

def save_all_preferences(prefs: dict):
    global _PREFS_CACHE, _PREFS_CACHE_TIME
    _PREFS_CACHE = prefs
    _PREFS_CACHE_TIME = time.time()
    
    # 1. Save to local file
    try:
        with open(USER_PREF_FILE, "w", encoding="utf-8") as f:
            json.dump(prefs, f, ensure_ascii=False, indent=2)
    except Exception as e:
        add_log(f"⚠️ save_all_preferences local error: {e}")

    # 2. Persist to Firestore cloud registry so it survives restarts/deploys
    save_preferences_to_firestore(prefs)

def save_user_preference(user_id: str, params: dict, name: str = None):
    prefs = load_all_preferences()
    if user_id not in prefs:
        prefs[user_id] = {
            "name": name or "知人ユーザー",
            "match_days": 80,
            "hold_days": 15,
            "thresh": 7.0,
            "pbr": 1.0,
            "active": True,
            "registered_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }
    prefs[user_id].update(params)
    if name and prefs[user_id].get("name") in ("知人ユーザー", None, ""):
        prefs[user_id]["name"] = name
    prefs[user_id]["active"] = True
    save_all_preferences(prefs)
    add_log(f"👤 Subscriber updated: {prefs[user_id].get('name')} ({user_id[:8]}...)")

def get_user_preference(user_id: str) -> dict:
    prefs = load_all_preferences()
    return prefs.get(user_id, {
        "match_days": 80,
        "hold_days": 15,
        "thresh": 7.0,
        "pbr": 1.0
    })

def deactivate_user(user_id: str):
    prefs = load_all_preferences()
    if user_id in prefs:
        prefs[user_id]["active"] = False
        save_all_preferences(prefs)
        add_log(f"🚫 Subscriber deactivated (blocked): {user_id[:8]}...")

def is_line_user_premium(line_user_id: str) -> bool:
    """Check if a LINE user is premium (directly, by admin, or through linked web account)."""
    if not line_user_id:
        return False
    # Admin master check
    if line_user_id in ("google_111998389463136687256", "takkun", "line_Uf3de8f9ba3463f32a3e05b3e019b22f4", "U808d7431c75b1a6dded4e6be45447e27") or "111998389463136687256" in line_user_id:
        return True
        
    prefs = load_all_preferences()
    info = prefs.get(line_user_id, {})
    if info.get("tier") == "premium":
        return True
        
    # Check linked web user
    linked_web = info.get("linked_web_user")
    if linked_web:
        if linked_web in prefs and prefs[linked_web].get("tier") == "premium":
            return True
        if linked_web in ("google_111998389463136687256", "takkun") or "111998389463136687256" in linked_web:
            return True
        # Check Firestore
        try:
            url = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/portfolios/{linked_web}"
            if FIREBASE_API_KEY:
                url += f"?key={FIREBASE_API_KEY}"
            res = requests.get(url, timeout=5)
            if res.status_code == 200:
                doc = res.json()
                t = doc.get("fields", {}).get("tier", {}).get("stringValue", "")
                if t == "premium":
                    save_user_preference(line_user_id, {"tier": "premium"})
                    return True
        except Exception:
            pass
    return False

def build_premium_sniper_msg(sniped_stocks, user_name="会員", n_match=80, future_day=15, thresh=7.0, pbr_label="PBR < 1.0"):
    short_hits = [s for s in sniped_stocks if s.get("hold_days", 15) <= 5 or s.get("strategy_key") == "short"]
    main_hits = [s for s in sniped_stocks if s.get("hold_days", 15) > 5 or s.get("strategy_key") == "main"]
    
    msg = f"【ZenStock クオンツ厳選シグナル】\n{user_name} 様\n\n"
    msg += "東証プライム / PBR 1.0倍未満 / DTW動的時間伸縮判定\n\n"
    
    # 1. 高回転モメンタム戦略
    msg += "■ 高回転モメンタム戦略（Alpha-Momentum 5D | PF 3.01）\n"
    msg += "※ 5営業日保有・資本回転重視（全165設定中PF第1位）\n"
    msg += "─────────────────\n"
    if short_hits:
        for s in short_hits:
            ticker_str = s['ticker'] if '.T' in s['ticker'] else f"{s['ticker']}.T"
            pbr_disp = f"{s['pbr']:.2f}倍" if s.get('pbr') is not None else "---"
            price = s.get('last_price')
            price_str = f"{price:,.1f}円" if (price and price < 1000 and price != int(price)) else (f"{int(round(price)):,}円" if price else "---")
            sector_str = s.get('sector') or 'プライム'
            win_c = s.get('win_count', 5)
            sample_c = s.get('sample_count', 5)
            msg += f"【銘柄】{s['name']}（{ticker_str}）\n"
            msg += f"【業種】{sector_str}（PBR {pbr_disp}）\n"
            msg += f"【株価】{price_str}\n"
            msg += f"【検証】類似{sample_c}局面中{win_c}回上昇（勝率{s['win_rate']:.0f}% / 平均+{s['avg_ret']:.1f}%）\n"
            msg += f"【推奨エグジット】\n"
            msg += f"  ・利確目安: +4.0% 〜 +6.0%（5営業日以内）\n"
            msg += f"  ・損切りライン: -4.5%（下落リスク限定）\n"
            msg += "─────────────────\n"
    else:
        msg += "本日、高回転モメンタム条件に該当する銘柄はありません。\n"
        msg += "─────────────────\n"
        
    msg += "\n"
    
    # 2. 中短期リバウンド戦略
    msg += "■ 中短期リバウンド戦略（Core-Rebound 15D | PF 2.83）\n"
    msg += "※ 15営業日保有・中期底打ち反発（安定型・勝率60.2%）\n"
    msg += "─────────────────\n"
    if main_hits:
        for s in main_hits:
            ticker_str = s['ticker'] if '.T' in s['ticker'] else f"{s['ticker']}.T"
            pbr_disp = f"{s['pbr']:.2f}倍" if s.get('pbr') is not None else "---"
            price = s.get('last_price')
            price_str = f"{price:,.1f}円" if (price and price < 1000 and price != int(price)) else (f"{int(round(price)):,}円" if price else "---")
            sector_str = s.get('sector') or 'プライム'
            win_c = s.get('win_count', 5)
            sample_c = s.get('sample_count', 5)
            msg += f"【銘柄】{s['name']}（{ticker_str}）\n"
            msg += f"【業種】{sector_str}（PBR {pbr_disp}）\n"
            msg += f"【株価】{price_str}\n"
            msg += f"【検証】類似{sample_c}局面中{win_c}回上昇（勝率{s['win_rate']:.0f}% / 平均+{s['avg_ret']:.1f}%）\n"
            msg += f"【推奨エグジット】\n"
            msg += f"  ・利確目安: +4.0% 〜 +7.0%（15営業日保有）\n"
            msg += f"  ・損切りライン: -4.5%（下落リスク限定）\n"
            msg += "─────────────────\n"
    else:
        msg += "本日、中短期リバウンド条件に該当する銘柄はありません。\n"
        msg += "─────────────────\n"
        
    msg += "\n[戦略条件]\n"
    msg += "・高回転モメンタム: 照合50日 / 保有5日 / 目標+8.0% (勝率60.0% / PF 3.01)\n"
    msg += "・中短期リバウンド: 照合80日 / 保有15日 / 目標+7.0% (勝率60.2% / PF 2.83)\n"
    msg += "・全戦略共通: -4.5% 逆指値損切り徹底\n\n"
    msg += "Webアプリ（波形照合・シミュレーション）:\n"
    msg += "https://stock-screener-app-crrzltcyekqdt7uulhgpaa.streamlit.app/"
    return msg.strip()

def build_free_sniper_msg(sniped_stocks, user_name="会員", n_match=80, future_day=15, thresh=7.0, pbr_label="PBR < 1.0"):
    short_hits = [s for s in sniped_stocks if s.get("hold_days", 15) <= 5 or s.get("strategy_key") == "short"]
    main_hits = [s for s in sniped_stocks if s.get("hold_days", 15) > 5 or s.get("strategy_key") == "main"]
    
    msg = f"【ZenStock クオンツ速報（無料版）】\n{user_name} 様\n\n"
    msg += f"本日、厳選基準を満たす銘柄を計 {len(sniped_stocks)}件 検知しました。\n"
    msg += f"・高回転モメンタム (50d/5d/+8.0% | PF 3.01): {len(short_hits)}件\n"
    msg += f"・中短期リバウンド (80d/15d/+7.0% | PF 2.83): {len(main_hits)}件\n"
    msg += "─────────────────\n"
    for i, s in enumerate(sniped_stocks, 1):
        pbr_disp = f"{s['pbr']:.2f}倍" if s.get('pbr') is not None else "---"
        sector_str = s.get('sector') or '東証プライム'
        price = s.get('last_price')
        if price:
            p_bracket = f"{int(price // 500 * 500):,}円〜{int((price // 500 + 1) * 500):,}円台"
        else:
            p_bracket = "プライム価格帯"
        strat_disp = s.get('strategy_name', '中短期リバウンド')
        msg += f"【銘柄候補 #{i}】[プレミアム限定 / {strat_disp}]\n"
        msg += f"【業種】{sector_str}\n"
        msg += f"【株価帯】{p_bracket}\n"
        msg += f"【PBR】{pbr_disp}（解散価値割れ）\n"
        msg += f"【検証】平均上昇 +{s['avg_ret']:.1f}% / 損切り -4.5%\n"
        msg += "─────────────────\n"
    msg += "※ 銘柄名・詳細波形分析はプレミアム会員限定です。\n\n"
    msg += "プレミアムプランのご案内:\n"
    msg += "https://stock-screener-app-crrzltcyekqdt7uulhgpaa.streamlit.app/?source=line"
    return msg.strip()

def record_daily_sniper_silent(today_str: str):
    """Run daily 10:00 AM JST scan silently (no LINE push) and persist hits to Firestore."""
    add_log(f"📝 [DAILY SILENT SCAN] Running background scan for {today_str} (no LINE notification)...")
    sniped_stocks, _ = run_sniper_screening(
        dual_mode=True,
        pbr_max=1.0,
        send_push=False,
        is_interactive=False
    )
    shm.record_daily_hits(today_str, sniped_stocks, source="live_10am", sync_firestore=True)
    add_log(f"✅ [DAILY SILENT SCAN] Saved {len(sniped_stocks)} hits for {today_str} to Firestore.")
    return sniped_stocks

def broadcast_daily_rolling_sniper_routine(force=False, ref_date=None):
    """Aggregate rolling 5 trading days' >=2 distinct-day hits (including today's scan, auto-backfilling missing days)
    and broadcast every TSE trading day at 10:00 AM JST to active subscribers."""
    add_log("📅 [DAILY ROLLING ROUTINE] Starting 10:00 AM rolling 5-trading-day multi-hit aggregation...")
    prefs = load_all_preferences(force_refresh_firestore=True)
    active_subscribers = {uid: u for uid, u in prefs.items() if u.get("active", True)}

    if not active_subscribers:
        add_log("⚠️ [DAILY ROLLING ROUTINE] No active subscribers found.")
        return 0, "配信対象の登録者がいません。"

    rolling_result = shm.get_rolling_multi_hit_stocks(
        ref_date=ref_date,
        window_days=5,
        min_distinct_days=2,
        auto_backfill=True,
        sync_firestore=True
    )
    stocks = rolling_result.get("stocks", [])
    add_log(
        f"🎯 [DAILY ROLLING ROUTINE] Window {rolling_result.get('window_label')} "
        f"({rolling_result.get('trading_days_count')} trading days): {len(stocks)} multi-hit stocks -> {len(active_subscribers)} subscribers"
    )

    sent_count = 0
    for uid, uinfo in active_subscribers.items():
        uname = uinfo.get("name", "会員")
        is_prem = is_line_user_premium(uid)
        if is_prem:
            p_msg = shm.build_daily_rolling_premium_msg(rolling_result, user_name=uname)
        else:
            p_msg = shm.build_daily_rolling_free_msg(rolling_result, user_name=uname)

        ok = send_line_message(p_msg, target_user_id=uid)
        if ok:
            sent_count += 1
        time.sleep(0.3)

    add_log(f"✅ [DAILY ROLLING ROUTINE] Delivered daily rolling 5-day list to {sent_count} subscribers!")
    return sent_count, f"{sent_count}名に毎朝5営業日厳選リストを配信しました。"

def broadcast_weekly_sniper_routine(force=False, ref_date=None):
    """Backward-compatible alias now routing to daily rolling 5-trading-day broadcast."""
    return broadcast_daily_rolling_sniper_routine(force=force, ref_date=ref_date)

def broadcast_morning_sniper_routine(force=False):
    """Backward-compatible wrapper routing to daily rolling 5-trading-day broadcast."""
    return broadcast_daily_rolling_sniper_routine(force=force)

def broadcast_noon_exit_routine(force=False, test_user_id=None):
    """
    Check sniper positions that reached 15 trading days (~3 weeks),
    fetch real-time market exit prices, and broadcast exit signals to subscribers at 12:00 PM JST.
    """
    add_log("🕛 [NOON EXIT ROUTINE] Checking positions due for 3-week exit signal...")
    due_items = spm.check_due_exits_and_fetch_prices()
    
    if not due_items and not force:
        add_log("ℹ️ [NOON EXIT ROUTINE] No positions due for exit today.")
        return 0, "本日手仕舞い期日の銘柄はありません。"
        
    prefs = load_all_preferences(force_refresh_firestore=True)
    active_subscribers = {uid: u for uid, u in prefs.items() if u.get("active", True)}
    
    if test_user_id:
        active_subscribers = {test_user_id: prefs.get(test_user_id, {})}
        
    if not active_subscribers:
        add_log("⚠️ [NOON EXIT ROUTINE] No active subscribers found.")
        return 0, "配信対象の登録者がいません。"

    # If force/test with no actual due items, create a sample simulation item
    is_simulated = False
    if not due_items and force:
        is_simulated = True
        due_items = [{
            "id": "7244_test",
            "ticker": "7244.T",
            "name": "市光工業",
            "sector": "自動車部品",
            "entry_date": "2026-09-15",
            "target_exit_date": "2026-10-06",
            "entry_price": 542.0,
            "current_price": 598.0,
            "diff_price": 56.0,
            "return_pct": 10.33,
            "elapsed_trading_days": 15,
            "target_trading_days": 15,
            "pbr": 0.65
        }]

    add_log(f"🎯 [NOON EXIT ROUTINE] Broadcasting {len(due_items)} due positions to {len(active_subscribers)} subscribers")
    
    sent_count = 0
    for uid, uinfo in active_subscribers.items():
        uname = uinfo.get("name", "会員")
        is_prem = is_line_user_premium(uid)
        
        if is_prem:
            msg = spm.build_noon_exit_msg_premium(due_items, user_name=uname)
        else:
            msg = spm.build_noon_exit_msg_free(due_items, user_name=uname)
            
        ok = send_line_message(msg, target_user_id=uid)
        if ok:
            sent_count += 1
        time.sleep(0.3)
        
    # Mark positions as exited unless this was just a simulation test
    if not test_user_id and due_items and not is_simulated:
        spm.mark_positions_as_exited(due_items)
        try:
            import twitter_bot
            t_res = twitter_bot.post_noon_exit_tweet(due_items)
            if t_res.get("status") == "success":
                add_log(f"🐦 [TWITTER] Posted noon exit tweet (ID: {t_res.get('tweet_id')})")
        except Exception as te:
            add_log(f"⚠️ [TWITTER] Failed to post noon exit tweet: {te}")
        
    add_log(f"✅ [NOON EXIT ROUTINE] Delivered noon exit signals to {sent_count} subscribers!")
    return sent_count, f"{sent_count}名に売却シグナル通知を配信しました。"

def run_and_push_sniper_for_user(target_user_id: str, match_days: int = 80, hold_days: int = 15, thresh: float = 7.0, pbr_max = 1.0, is_dual: bool = True):
    """Run sniper scan and send appropriate free/premium message to a specific LINE user."""
    sniped_stocks, _ = run_sniper_screening(
        n_match=match_days,
        future_day=hold_days,
        thresh=thresh,
        pbr_max=pbr_max,
        target_user_id=target_user_id,
        send_push=False,
        is_interactive=True,
        dual_mode=is_dual
    )
    is_prem = is_line_user_premium(target_user_id)
    prefs = load_all_preferences()
    uinfo = prefs.get(target_user_id, {})
    uname = uinfo.get("name", "会員")
    pbr_label = f"PBR < {pbr_max:.1f}" if pbr_max else "制限なし"

    if sniped_stocks:
        if is_prem:
            msg = build_premium_sniper_msg(sniped_stocks, user_name=uname, n_match=match_days, future_day=hold_days, thresh=thresh, pbr_label=pbr_label)
        else:
            msg = build_free_sniper_msg(sniped_stocks, user_name=uname, n_match=match_days, future_day=hold_days, thresh=thresh, pbr_label=pbr_label)
    else:
        if is_dual:
            msg = (
                f"【ZenStock クオンツ解析結果】\n{uname} 様\n─────────────────\n"
                f"本日、東証プライム全銘柄中、厳格な条件を満たす銘柄はありません。\n\n"
                f"・高回転モメンタム (50d/5d/+8.0% | PF 3.01): 0件\n"
                f"・中短期リバウンド (80d/15d/+7.0% | PF 2.83): 0件\n"
                f"・PBR条件: {pbr_label}\n"
                f"─────────────────\n"
                f"※ 投資規律に基づき、優位性のない日はエントリーを見送ります。"
            )
        else:
            msg = (
                f"【ZenStock スキャナー結果】\n{uname} 様\n─────────────────\n"
                f"設定条件:\n"
                f"・照合期間: {match_days}日\n"
                f"・保有期間: {hold_days}日\n"
                f"・上昇閾値: +{thresh:.1f}%\n"
                f"・PBR条件: {pbr_label}\n"
                f"─────────────────\n"
                f"本日、上記条件に合致する銘柄はありません。"
            )
    send_line_message(msg, target_user_id=target_user_id)

def _morning_scheduler_loop():
    last_run_date = ""
    last_warmup_date = ""
    add_log("⏰ Daily 10:00 AM TSE Trading-Day Rolling 5-Day Multi-Hit Broadcast Scheduler started.")
    import datetime
    while True:
        try:
            now_utc = datetime.datetime.now(datetime.timezone.utc)
            now_jst = now_utc + datetime.timedelta(hours=9)

            today_date = now_jst.date()
            today_str = now_jst.strftime("%Y-%m-%d")
            is_weekday = now_jst.weekday() < 5
            is_tse_open = spm.is_trading_day(today_date)

            # 1. Pre-warm & refresh cache at 09:55-09:59 JST on TSE trading days
            if is_weekday and is_tse_open and now_jst.hour == 9 and 55 <= now_jst.minute <= 59:
                if last_warmup_date != today_str:
                    last_warmup_date = today_str
                    add_log("🌅 [SCHEDULER 09:55] Refreshing market price cache...")
                    warm_up_cache(force=True)

            # 2. 10:00-10:15 JST window on TSE trading days only:
            #    - Scan and record today's hits to Firestore
            #    - Immediately broadcast rolling 5-trading-day (including today) >=2-day multi-hit list
            if is_weekday and is_tse_open and now_jst.hour == 10 and 0 <= now_jst.minute <= 15:
                if last_run_date != today_str:
                    last_run_date = today_str
                    record_daily_sniper_silent(today_str)
                    add_log("📅 [SCHEDULER DAILY 10:00] Sending rolling 5-day >=2-day multi-hit summary...")
                    broadcast_daily_rolling_sniper_routine(ref_date=today_date)

            # Note: Daily 12:00 PM noon exit broadcast & X auto-posting remain intentionally disabled.
            time.sleep(30)
        except Exception as e:
            add_log(f"❌ Scheduler loop error: {e}")
            time.sleep(60)

def start_morning_scheduler():
    t = threading.Thread(target=_morning_scheduler_loop, daemon=True, name="MorningRoutineScheduler")
    t.start()


# ================= Endpoints =================

@app.api_route("/", methods=["GET", "HEAD"])
def index(request: Request):
    global LAST_HEALTH_PING, HEALTH_PING_COUNT
    now = time.time()
    LAST_HEALTH_PING = now
    HEALTH_PING_COUNT += 1
    ua = request.headers.get("user-agent", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    add_log(f"🌐 Root visit #{HEALTH_PING_COUNT} from {ua[:20]} ({client_ip})")
    return {
        "status": "online",
        "app": "ZenStock Sniper LINE Bot & LIFF",
        "liff_url": f"https://liff.line.me/{LINE_LIFF_ID}" if LINE_LIFF_ID else "/liff"
    }

@app.api_route("/health", methods=["GET", "HEAD"])
def health(request: Request):
    global LAST_HEALTH_PING, HEALTH_PING_COUNT
    now = time.time()
    LAST_HEALTH_PING = now
    HEALTH_PING_COUNT += 1
    ua = request.headers.get("user-agent", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    add_log(f"💓 Ping #{HEALTH_PING_COUNT} from {ua[:20]} ({client_ip})")
    return {
        "status": "ok",
        "uptime_sec": int(now - SERVER_START_TIME),
        "pings": HEALTH_PING_COUNT,
        "ram_mb": get_memory_mb()
    }



@app.get("/liff", response_class=HTMLResponse)
def serve_liff():
    liff_path = os.path.join(static_dir, "liff.html")
    if os.path.exists(liff_path):
        with open(liff_path, "r", encoding="utf-8") as f:
            html = f.read()
        # Inject LIFF ID if configured
        if LINE_LIFF_ID:
            html = html.replace("DEFAULT_LIFF_ID", LINE_LIFF_ID)
        return HTMLResponse(content=html)
    return HTMLResponse(content="<h3>LIFF file not found.</h3>", status_code=404)

def clean_for_json(v):
    if hasattr(v, 'item'):
        return v.item()
    if isinstance(v, list):
        return [clean_for_json(x) for x in v]
    if isinstance(v, dict):
        return {k: clean_for_json(val) for k, val in v.items()}
    return v

@app.post("/api/scan")
def api_scan(payload: dict, background_tasks: BackgroundTasks):
    try:
        match_days = int(payload.get("match_days", 80))
        hold_days = int(payload.get("hold_days", 15))
        thresh = float(payload.get("thresh", 7.0))
        pbr_raw = payload.get("pbr", "pbr1")
        pbr_max = 1.0 if pbr_raw in ("pbr1", 1.0, 1) else None
        raw_uid = payload.get("user_id")
        user_id = raw_uid if (raw_uid and str(raw_uid).strip()) else None

        pbr_label = f"PBR < {pbr_max:.1f}" if pbr_max else "制限なし"
        
        # 1. Send immediate start notification via push only if from LINE client
        if user_id:
            start_msg = (
                f"【ZenStock】スキャンを開始しました\n"
                f"─────────────────\n"
                f"・照合期間: {match_days}日\n"
                f"・保有期間: {hold_days}日\n"
                f"・上昇閾値: +{thresh:.1f}%\n"
                f"・対象: 東証プライム / {pbr_label}\n"
                f"─────────────────\n"
                f"解析結果をお届けします。"
            )
            send_line_message(start_msg, target_user_id=user_id)

        # 2. Run scan directly (completes in ~0.1s via disk cache!)
        sniped_stocks, result_msg = run_sniper_screening(
            n_match=match_days,
            future_day=hold_days,
            thresh=thresh,
            pbr_max=pbr_max,
            target_user_id=user_id,
            send_push=bool(user_id),
            is_interactive=True
        )

        cleaned_stocks = clean_for_json(sniped_stocks)
        return {
            "status": "success",
            "hit_count": len(cleaned_stocks),
            "stocks": cleaned_stocks,
            "message": result_msg,
            "params": {"match": match_days, "hold": hold_days, "thresh": thresh, "pbr": pbr_max}
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        add_log(f"❌ api_scan error: {e}")
        return JSONResponse({
            "status": "error",
            "message": f"スキャン実行中にエラーが発生しました: {str(e)}"
        }, status_code=500)

@app.post("/api/save_pref")
def api_save_pref(payload: dict):
    match_days = int(payload.get("match_days", 60))
    hold_days = int(payload.get("hold_days", 25))
    thresh = float(payload.get("thresh", 10.0))
    pbr_raw = payload.get("pbr", "pbr1")
    pbr_max = 1.0 if pbr_raw in ("pbr1", 1.0, 1) else None
    user_id = payload.get("user_id") or LINE_USER_ID

    save_user_preference(user_id, {
        "match_days": match_days,
        "hold_days": hold_days,
        "thresh": thresh,
        "pbr": pbr_max
    })

    pbr_label = f"PBR < {pbr_max:.1f}" if pbr_max else "制限なし"
    save_msg = (
        f"【ZenStock】毎朝の通知条件を更新しました\n"
        f"─────────────────\n"
        f"・照合期間: {match_days}日\n"
        f"・保有期間: {hold_days}日\n"
        f"・上昇閾値: +{thresh:.1f}%\n"
        f"・対象: 東証プライム / {pbr_label}\n"
        f"─────────────────\n"
        f"手動スキャン時の初期条件に反映しました。（自動定期配信は毎営業日10:00の直近5営業日2日以上ヒット厳選リストになります）"
    )
    send_line_message(save_msg, target_user_id=user_id)
    return {"status": "saved"}

@app.post("/api/refresh_cache")
def api_refresh_cache(background_tasks: BackgroundTasks):
    add_log("🔄 Cache refresh requested via API (force=True)")
    background_tasks.add_task(warm_up_cache, force=True)
    return {"status": "refresh_started", "message": "Latest stock data download started in background"}

@app.get("/api/subscribers")
def api_subscribers():
    prefs = load_all_preferences(force_refresh_firestore=True)
    results = []
    for uid, info in prefs.items():
        masked_id = uid[:5] + "..." + uid[-4:] if len(uid) > 10 else uid
        results.append({
            "user_id_masked": masked_id,
            "name": info.get("name", "知人"),
            "tier": "premium" if is_line_user_premium(uid) else "free",
            "active": info.get("active", True),
            "registered_at": info.get("registered_at", "初期"),
            "params": {
                "match": info.get("match_days", 50),
                "hold": info.get("hold_days", 15),
                "thresh": info.get("thresh", 8.0),
                "pbr": info.get("pbr", 1.0)
            }
        })
    return {
        "count": len(results),
        "active_count": sum(1 for r in results if r["active"]),
        "subscribers": results
    }

@app.post("/api/trigger_morning_broadcast")
def api_trigger_morning(background_tasks: BackgroundTasks, force: bool = False):
    add_log("📢 Manual morning broadcast triggered via API")
    background_tasks.add_task(broadcast_morning_sniper_routine, force=force)
    return {"status": "broadcast_queued", "force": force}

@app.get("/api/daily_hits")
def api_daily_hits(auto_backfill: bool = False):
    """Inspect rolling 5-trading-day >=2 distinct-day hits (optionally triggering backfill)."""
    return shm.get_rolling_multi_hit_stocks(
        window_days=5,
        min_distinct_days=2,
        auto_backfill=auto_backfill,
        sync_firestore=True
    )

@app.get("/api/weekly_hits")
def api_weekly_hits(auto_backfill: bool = False):
    """Inspect previous week's >=2 distinct-day hits (optionally triggering backfill)."""
    return shm.get_weekly_multi_hit_stocks(
        min_distinct_days=2,
        auto_backfill=auto_backfill,
        sync_firestore=True
    )

@app.get("/api/sniper_positions")
def api_sniper_positions():
    """Get active sniper positions and summary status."""
    positions = spm.load_positions()
    summary = spm.get_positions_summary()
    return {
        "status": "ok",
        "positions": positions,
        "summary": summary
    }

@app.post("/api/trigger_noon_exit")
def api_trigger_noon_exit(background_tasks: BackgroundTasks, force: bool = False):
    """Manually trigger 12:00 noon exit broadcast."""
    add_log("📢 Manual noon exit broadcast triggered via API")
    background_tasks.add_task(broadcast_noon_exit_routine, force=force)
    return {"status": "broadcast_queued", "force": force}

@app.post("/api/register_subscriber")
def api_register_subscriber(payload: dict):
    user_id = payload.get("user_id")
    name = payload.get("name")
    if not user_id:
        return {"status": "error", "message": "user_id is required"}
    save_user_preference(user_id, {}, name=name)
    add_log(f"👤 Subscriber auto-registered via LIFF: {name} ({user_id[:8]}...)")
    return {"status": "registered", "user_id": user_id, "name": name}

# ================= Stripe Webhook & Firestore Sync =================
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
PROCESSED_STRIPE_EVENTS = set()

def update_user_tier_in_firebase(user_key: str, tier: str = "premium") -> bool:
    """Update user's tier field in Firebase Firestore and local preference store."""
    if not user_key or user_key in ("default", "guest", ""):
        return False
        
    # Always persist locally for instant and resilient lookup
    save_user_preference(user_key, {"tier": tier})
    clean_k = user_key.replace("firebase_", "").replace("line_", "")
    if clean_k != user_key:
        save_user_preference(clean_k, {"tier": tier})

    url = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/portfolios/{user_key}?updateMask.fieldPaths=tier"
    if FIREBASE_API_KEY:
        url += f"&key={FIREBASE_API_KEY}"
    body = {
        "fields": {
            "tier": {"stringValue": tier}
        }
    }
    headers = {"Content-Type": "application/json"}
    try:
        res = requests.patch(url, headers=headers, json=body, timeout=10)
        if res.status_code in (200, 201):
            add_log(f"✅ [FIREBASE] Successfully updated {user_key} to tier='{tier}'")
            return True
        elif res.status_code == 404:
            # Create document if not exists
            url_create = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/portfolios/{user_key}"
            if FIREBASE_API_KEY:
                url_create += f"?key={FIREBASE_API_KEY}"
            body_create = {
                "fields": {
                    "tier": {"stringValue": tier},
                    "portfolio_data": {"stringValue": "{}"},
                    "display_name": {"stringValue": user_key}
                }
            }
            res_c = requests.post(url_create, headers=headers, json=body_create, timeout=10)
            if res_c.status_code in (200, 201):
                add_log(f"✅ [FIREBASE] Created new document for {user_key} with tier='{tier}'")
                return True
        add_log(f"⚠️ [FIREBASE] HTTP {res.status_code}: {res.text[:100]} (Local preference fallback saved)")
    except Exception as e:
        add_log(f"❌ [FIREBASE EXCEPTION] {e} (Local preference fallback saved)")
    return True

@app.get("/api/user_tier")
def api_get_user_tier(user_key: str):
    """Query user's subscription tier for PC app and LIFF."""
    if not user_key or user_key in ("default", "guest", ""):
        return {"user_key": user_key, "tier": "free"}

    # Admin privilege check
    if user_key in ("google_111998389463136687256", "takkun", "line_Uf3de8f9ba3463f32a3e05b3e019b22f4", "U808d7431c75b1a6dded4e6be45447e27") or "111998389463136687256" in user_key:
        return {"user_key": user_key, "tier": "premium"}

    prefs = load_all_preferences()
    if user_key in prefs and prefs[user_key].get("tier") == "premium":
        return {"user_key": user_key, "tier": "premium"}

    clean_k = user_key.replace("firebase_", "").replace("line_", "")
    if clean_k in prefs and prefs[clean_k].get("tier") == "premium":
        return {"user_key": user_key, "tier": "premium"}

    return {"user_key": user_key, "tier": "free"}

def get_line_user_id_for_web_user(web_user_key: str) -> str:
    """Find associated LINE user ID for a web user key."""
    if not web_user_key or web_user_key in ("default", "guest", ""):
        return None
    # 1. Search in local preferences
    prefs = load_all_preferences()
    for uid, uinfo in prefs.items():
        if uinfo.get("linked_web_user") == web_user_key:
            return uid
    # 2. Query Firestore document
    try:
        url = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/portfolios/{web_user_key}"
        if FIREBASE_API_KEY:
            url += f"?key={FIREBASE_API_KEY}"
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            doc = res.json()
            line_uid = doc.get("fields", {}).get("line_user_id", {}).get("stringValue")
            if line_uid:
                return line_uid
    except Exception as e:
        add_log(f"⚠️ get_line_user_id_for_web_user error: {e}")
    return None

def link_web_user_with_line(web_user_key: str, line_user_id: str) -> dict:
    """Pair a web user (Google/Firebase) with a LINE user ID, syncing tier bidirectionally."""
    clean_web = web_user_key.strip()
    clean_line = line_user_id.strip()
    if not clean_web or not clean_line or clean_web in ("default", "guest"):
        return {"status": "error", "message": "無効なWebアカウントキーです"}

    # Ensure LINE subscriber exists in local prefs
    prefs = load_all_preferences()
    if clean_line not in prefs:
        profile = get_line_user_profile(clean_line)
        name = profile.get("displayName") or "知人"
        save_user_preference(clean_line, {}, name=name)

    # Check if web user is premium in Firestore
    web_is_prem = False
    if clean_web in ("google_111998389463136687256", "takkun") or "111998389463136687256" in clean_web:
        web_is_prem = True
    else:
        try:
            url = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/portfolios/{clean_web}"
            if FIREBASE_API_KEY:
                url += f"?key={FIREBASE_API_KEY}"
            res = requests.get(url, timeout=5)
            if res.status_code == 200:
                doc = res.json()
                t = doc.get("fields", {}).get("tier", {}).get("stringValue", "")
                if t == "premium":
                    web_is_prem = True
        except Exception as e:
            add_log(f"⚠️ link error fetching web user doc: {e}")

    line_is_prem = is_line_user_premium(clean_line)
    final_tier = "premium" if (web_is_prem or line_is_prem) else "free"

    # Save to local prefs
    save_user_preference(clean_line, {
        "linked_web_user": clean_web,
        "tier": final_tier
    })
    save_user_preference(clean_web, {"tier": final_tier})

    # Update Firestore document with line_user_id and final_tier
    url_patch = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/portfolios/{clean_web}?updateMask.fieldPaths=line_user_id&updateMask.fieldPaths=tier"
    if FIREBASE_API_KEY:
        url_patch += f"&key={FIREBASE_API_KEY}"
    body = {
        "fields": {
            "line_user_id": {"stringValue": clean_line},
            "tier": {"stringValue": final_tier}
        }
    }
    headers = {"Content-Type": "application/json"}
    try:
        requests.patch(url_patch, headers=headers, json=body, timeout=10)
        add_log(f"🔗 [ACCOUNT LINKED] Web '{clean_web}' ⇄ LINE '{clean_line[:8]}...' (tier={final_tier})")
    except Exception as e:
        add_log(f"⚠️ [LINK FIRESTORE PATCH ERROR] {e}")

    return {
        "status": "success",
        "web_user_key": clean_web,
        "line_user_id": clean_line,
        "tier": final_tier
    }

@app.post("/api/link_line")
def api_link_line(payload: dict):
    """API endpoint to link web user and line user."""
    web_user_key = payload.get("web_user_key")
    line_user_id = payload.get("line_user_id")
    if not web_user_key or not line_user_id:
        return JSONResponse({"status": "error", "message": "web_user_key and line_user_id required"}, status_code=400)
    res = link_web_user_with_line(web_user_key, line_user_id)
    return res

@app.post("/api/stripe_webhook")
async def stripe_webhook(request: Request):
    """Handle Stripe Subscription & Checkout events to automatically grant premium tier."""
    body_bytes = await request.body()
    sig_header = request.headers.get("stripe-signature")
    event = None

    if STRIPE_WEBHOOK_SECRET and sig_header:
        try:
            import stripe
            event = stripe.Webhook.construct_event(
                body_bytes, sig_header, STRIPE_WEBHOOK_SECRET
            )
        except Exception as e:
            add_log(f"❌ Stripe signature verification failed: {e}")
            raise HTTPException(status_code=400, detail="Invalid Stripe signature")
    else:
        try:
            event = json.loads(body_bytes.decode("utf-8"))
        except Exception as e:
            add_log(f"❌ Stripe invalid JSON: {e}")
            raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event_id = event.get("id")
    if event_id:
        if event_id in PROCESSED_STRIPE_EVENTS:
            add_log(f"ℹ️ [STRIPE] Event {event_id} already processed. Skipping.")
            return {"status": "already_processed"}
        PROCESSED_STRIPE_EVENTS.add(event_id)
        if len(PROCESSED_STRIPE_EVENTS) > 500:
            PROCESSED_STRIPE_EVENTS.clear()

    event_type = event.get("type", "")
    add_log(f"💳 [STRIPE EVENT] Received: {event_type}")

    # 1. Checkout completed (subscription started)
    if event_type == "checkout.session.completed":
        session = event.get("data", {}).get("object", {})
        client_ref_id = session.get("client_reference_id")
        customer_email = session.get("customer_details", {}).get("email") or session.get("customer_email")
        
        add_log(f"💳 Checkout completed: client_ref_id={client_ref_id}, email={customer_email}")
        if client_ref_id and client_ref_id not in ("default", "guest", ""):
            ok = update_user_tier_in_firebase(client_ref_id, "premium")
            if ok:
                add_log(f"🎉 User {client_ref_id} successfully upgraded to PREMIUM in Firestore!")
            
            # Find associated LINE UID (if payment was made via web or LINE)
            target_line_uid = None
            if client_ref_id.startswith("line_") or client_ref_id.startswith("U"):
                target_line_uid = client_ref_id.replace("line_", "")
            else:
                target_line_uid = get_line_user_id_for_web_user(client_ref_id)

            if target_line_uid:
                save_user_preference(target_line_uid, {"tier": "premium"})
                send_line_message(
                    "🎉 プレミアムプランへのご登録ありがとうございます！\n\n"
                    "👑 PCアプリ（過去チャート無制限検証・類似連動全解放）および\n"
                    "📱 毎営業日10:00の毎日クオンツ厳選リスト（銘柄名フル開示）がすべてアンロックされました！\n\n"
                    "毎営業日10:00に、直近5営業日で2営業日以上ヒットした厳選銘柄名を完全開示でお届けします。お楽しみに！",
                    target_user_id=target_line_uid
                )

    # 2. Subscription cancelled or payment failed
    elif event_type in ("customer.subscription.deleted", "invoice.payment_failed"):
        obj = event.get("data", {}).get("object", {})
        client_ref_id = obj.get("metadata", {}).get("client_reference_id") or obj.get("client_reference_id")
        if client_ref_id and client_ref_id not in ("default", "guest", ""):
            add_log(f"⚠️ Subscription ended/failed for {client_ref_id}. Downgrading to free...")
            update_user_tier_in_firebase(client_ref_id, "free")
            # Also downgrade linked LINE user
            target_line_uid = get_line_user_id_for_web_user(client_ref_id)
            if target_line_uid:
                save_user_preference(target_line_uid, {"tier": "free"})

    return {"status": "success"}

@app.get("/logs", response_class=HTMLResponse)
def view_logs():
    now = time.time()
    uptime_sec = int(now - SERVER_START_TIME)
    uptime_str = f"{uptime_sec // 3600}時間 {(uptime_sec % 3600) // 60}分 {uptime_sec % 60}秒"
    last_ping_str = f"{int(now - LAST_HEALTH_PING)}秒前" if LAST_HEALTH_PING > 0 else "まだ受信なし"
    mem_mb = get_memory_mb()

    logs_html = "".join(f"<div style='padding:6px 0; border-bottom:1px solid #334155;'>{log}</div>" for log in reversed(RECENT_LOGS))
    return f"""
    <!DOCTYPE html>
    <html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1.0'><title>ZenStock Logs</title></head>
    <body style='background:#0f172a; color:#f8fafc; font-family:monospace; padding:20px; font-size:13px;'>
      <h2>ZenStock Server Debug Logs</h2>
      <div style='background:#1e293b; padding:14px; border-radius:8px; margin-bottom:16px; border:1px solid #334155; line-height:1.8;'>
        <div>⏱️ <b>サーバー稼働時間:</b> {uptime_str}</div>
        <div>💓 <b>死活監視Ping受信数:</b> {HEALTH_PING_COUNT} 回 (直近: {last_ping_str})</div>
        <div>🧠 <b>メモリ(RAM)使用量:</b> {mem_mb} MB / 512 MB</div>
      </div>
      <button onclick='location.reload()' style='padding:8px 16px; background:#10b981; color:#fff; border:none; border-radius:6px; cursor:pointer; font-weight:bold; margin-bottom:16px;'>🔄 最新に更新</button>
      <div>{logs_html if RECENT_LOGS else "<div>No logs recorded yet.</div>"}</div>
    </body></html>
    """

@app.post("/webhook")
async def line_webhook(request: Request, background_tasks: BackgroundTasks, x_line_signature: Optional[str] = Header(None)):
    body_bytes = await request.body()
    body_str = body_bytes.decode('utf-8')

    add_log(f"📥 Webhook received ({len(body_bytes)} bytes)")

    # Verify signature if secret is present
    if LINE_CHANNEL_SECRET and x_line_signature:
        if not verify_signature(body_bytes, x_line_signature):
            add_log("❌ Signature mismatch! Rejecting request.")
            raise HTTPException(status_code=400, detail="Invalid signature")

    try:
        data = json.loads(body_str)
    except Exception as e:
        add_log(f"❌ JSON decode error: {e}")
        return JSONResponse({"status": "invalid json"}, status_code=400)

    events = data.get("events", [])
    add_log(f"📨 Events received: {len(events)}")
    for ev in events:
        ev_type = ev.get("type")
        reply_token = ev.get("replyToken")
        source = ev.get("source", {})
        user_id = source.get("userId")

        # Handle Friend Add (follow)
        if ev_type == "follow":
            add_log(f"🎉 New friend added: {user_id[:8] if user_id else 'unknown'}")
            user_name = "知人"
            if user_id:
                profile = get_line_user_profile(user_id)
                user_name = profile.get("displayName") or "知人"
                save_user_preference(user_id, {}, name=user_name)
            welcome_msg = (
                f"こんにちは、{user_name}さん！\n"
                f"ZenStock クオンツ厳選Botへようこそ。\n\n"
                f"毎営業日 10:00 に、直近5営業日で2営業日以上シグナルが継続した【毎日クオンツ厳選銘柄リスト】を自動配信します。\n\n"
                f"「スキャン」と送信すると、今すぐリアルタイムスクリーニングも実行できます！"
            )
            if reply_token:
                reply_line_message(reply_token, welcome_msg)
            continue

        # Handle Friend Block (unfollow)
        if ev_type == "unfollow":
            add_log(f"😢 Friend blocked (unfollow): {user_id[:8] if user_id else 'unknown'}")
            if user_id:
                deactivate_user(user_id)
            continue

        if ev_type != "message":
            add_log(f"ℹ️ Non-message event: {ev_type}")
            continue

        msg = ev.get("message", {})
        msg_type = msg.get("type", "unknown")

        # Auto register or refresh profile name for ANY message type (text, sticker, image, etc.)
        if user_id:
            prefs = load_all_preferences()
            if user_id not in prefs or prefs[user_id].get("name") in ("知人ユーザー", "知人", None, ""):
                profile = get_line_user_profile(user_id)
                display_name = profile.get("displayName") or "知人"
                save_user_preference(user_id, {}, name=display_name)
            elif not prefs[user_id].get("active", True):
                prefs[user_id]["active"] = True
                save_all_preferences(prefs)

        if msg_type != "text":
            add_log(f"ℹ️ Non-text message ({msg_type}) from {user_id[:8] if user_id else 'unknown'}")
            if reply_token:
                reply_line_message(
                    reply_token,
                    "メッセージありがとうございます！🎯\n"
                    "毎営業日 10:00 の【毎日クオンツ厳選リスト】自動配信リストに登録されました！\n\n"
                    "「スキャン」と返信すると、今すぐリアルタイムスクリーニングも試せます。"
                )
            continue

        text = msg.get("text", "").strip()
        add_log(f"💬 Message from {user_id[:8] if user_id else 'unknown'}: '{text}'")

        # Admin Command: Manual Add Friend (e.g. "手動登録 U808... 山田")
        if user_id == LINE_USER_ID and text.startswith("手動登録"):
            parts = text.split()
            if len(parts) >= 2:
                target_uid = parts[1]
                target_name = parts[2] if len(parts) >= 3 else None
                if not target_name:
                    p = get_line_user_profile(target_uid)
                    target_name = p.get("displayName", "知人")
                save_user_preference(target_uid, {}, name=target_name)
                reply_line_message(reply_token, f"✅ 知人「{target_name}」({target_uid[:8]}...) を配信リストに追加しました！")
                continue

        # Admin Command: List Subscribers
        if user_id == LINE_USER_ID and any(k in text for k in ["知人一覧", "登録者", "購読者", "メンバー", "知人リスト"]):
            prefs = load_all_preferences(force_refresh_firestore=True)
            lines = []
            for i, (uid, info) in enumerate(prefs.items(), 1):
                status_mark = "✅ 配信ON" if info.get("active", True) else "❌ 配信OFF"
                tier_mark = "👑 プレミアム" if is_line_user_premium(uid) else "🌱 無料"
                reg_date = info.get("registered_at", "")[:10]
                lines.append(f"{i}. {info.get('name', '知人')} [{tier_mark}] ({status_mark}) [{reg_date}]")
            list_msg = (
                f"👥【ZenStock 購読知人一覧】\n"
                f"合計: {len(prefs)}名 (有効: {sum(1 for u in prefs.values() if u.get('active', True))}名)\n"
                f"━━━━━━━━━━━━━━\n" +
                ("\n".join(lines) if lines else "登録者はいません") +
                f"\n━━━━━━━━━━━━━━\n"
                f"※毎営業日10:00に直近5営業日で2日以上ヒット銘柄を全員へ自動配信します。\n"
                f"「配信テスト」（または「朝通知テスト」）と送ると全員へ今すぐテスト配信できます。"
            )
            reply_line_message(reply_token, list_msg)
            continue

        # Admin Command: Test Daily Rolling Broadcast
        if user_id == LINE_USER_ID and any(k in text for k in ["毎日通知テスト", "通知テスト", "月曜通知テスト", "週間テスト", "朝通知テスト", "一斉配信テスト", "配信テスト"]):
            reply_line_message(reply_token, "📅 全員への毎朝10:00・直近5営業日厳選リスト配信テストを開始します（欠損営業日があれば自動補完します）...")
            background_tasks.add_task(broadcast_daily_rolling_sniper_routine, force=True)
            continue

        # Admin Command: Test Noon Exit Broadcast
        if user_id == LINE_USER_ID and any(k in text for k in ["売却テスト", "12時テスト", "お昼テスト", "手仕舞いテスト", "期日テスト"]):
            reply_line_message(reply_token, "🕛 12:00売却シグナル通知のテスト配信を開始します...")
            background_tasks.add_task(broadcast_noon_exit_routine, force=True, test_user_id=user_id)
            continue

        # Admin Command: Force Cache Refresh
        if user_id == LINE_USER_ID and any(k in text for k in ["キャッシュ更新", "データ更新", "最新データ更新", "株価更新"]):
            reply_line_message(reply_token, "🔄 最新の株価データを市場からダウンロードし、キャッシュを更新しています（約15秒）...")
            background_tasks.add_task(warm_up_cache, force=True)
            continue

        # Positions / Holdings Query Command (e.g. "保有", "ポジション", "売却予定", "手仕舞い", "保有銘柄")
        if any(k in text for k in ["保有", "ポジション", "売却予定", "手仕舞い", "保有状況", "保有銘柄", "残り日数"]):
            prefs = load_all_preferences()
            uinfo = prefs.get(user_id, {})
            uname = uinfo.get("name", "会員")
            holding_msg = spm.build_holding_summary_msg(user_name=uname)
            reply_line_message(reply_token, holding_msg)
            continue

        # Invite & Friend Sharing Command
        if any(k in text for k in ["招待", "友達追加", "友だち追加", "リンク", "シェア", "知人追加"]):
            invite_msg = (
                f"🔗【ZenStock 知人招待リンク】\n\n"
                f"知人や友人に以下のリンクを共有してください👇\n"
                f"https://line.me/R/ti/p/@317uxnml\n\n"
                f"💡 友だち追加するだけで自動登録され、毎営業日10:00に直近5営業日で2日以上ヒットした厳選銘柄リストが届くようになります。\n"
                f"（管理者の村本さんは「知人一覧」と送れば登録者数とメンバーを確認できます）"
            )
            reply_line_message(reply_token, invite_msg)
            continue

        # Account Link Command (e.g. "連携 google_111998389463136687256", "連携_google_xxx", "連携: xxx", "連携：xxx")
        if text.startswith("連携") or re.match(r"^連携[\s_:：=]", text):
            raw_key = re.sub(r"^連携[\s_:：=]*", "", text).strip()
            raw_key = raw_key.replace("連携_", "").replace("連携", "").strip()
            if raw_key and raw_key not in ("default", "guest"):
                res = link_web_user_with_line(raw_key, user_id)
                if res.get("status") == "error":
                    reply_line_message(reply_token, f"⚠️ LINE連携エラー: {res.get('message', 'アカウントが見つかりません')}")
                    continue
                tier_label = "👑 プレミアム会員" if res.get("tier") == "premium" else "🌱 無料会員"
                tier_desc = (
                    "Webアプリのプレミアム権限とLINEが同期されました！\n毎営業日10:00に、直近5営業日で複数回ヒットしたクオンツ厳選銘柄（銘柄名フル開示）をお届けします。"
                    if res.get("tier") == "premium" else
                    "WebアカウントとLINEが正常にペアリングされました。\nWebアプリでプレミアムに加入されると、LINE側も自動で銘柄名フル開示に昇格します！"
                )
                link_reply = (
                    f"🎉【LINE連携が完了しました！】\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"・Webアカウント: {raw_key}\n"
                    f"・ステータス: {tier_label}\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"{tier_desc}"
                )
                reply_line_message(reply_token, link_reply)
                continue
            else:
                reply_line_message(
                    reply_token,
                    "⚠️ 有効なWebアカウントIDが指定されていません。\n"
                    "ZenStock Webアプリ画面でログイン後、「LINE連携」ボタンを押して送信してください。"
                )
                continue

        # 1. Trigger Scan (e.g. "スキャン", "スナイプ", "今すぐ", "スキャン 60 25 10 1")
        if text.startswith("スキャン") or text.startswith("スナイプ") or "スキャン実行" in text:
            # Parse parameters if given
            # Format: "スキャン 60 25 10 1" or "🎯 【スナイパースキャン実行】\n照合:60日 | 保有:25日..."
            nums = re.findall(r"[-+]?\d*\.\d+|\d+", text)
            if len(nums) >= 3:
                is_dual = False
                try:
                    match_days = int(nums[0])
                    hold_days = int(nums[1])
                    thresh = float(nums[2])
                    pbr_max = 1.0
                    if len(nums) >= 4:
                        pbr_val = float(nums[3])
                        pbr_max = 1.0 if pbr_val == 1.0 or pbr_val == 1 else (None if pbr_val == 0 else pbr_val)
                    if "制限なし" in text or "全銘柄" in text:
                        pbr_max = None
                except Exception:
                    match_days = 80
                    hold_days = 15
                    thresh = 7.0
                    pbr_max = 1.0
                    is_dual = True
            else:
                match_days = 80
                hold_days = 15
                thresh = 7.0
                pbr_max = 1.0
                is_dual = True

            pbr_label = f"PBR < {pbr_max:.1f}" if pbr_max else "制限なし"

            # Send immediate reply
            if is_dual:
                reply_text = (
                    f"【ZenStock】デュアル・クオンツ分析を開始しました\n"
                    f"─────────────────\n"
                    f"・高回転モメンタム: 照合50日 / 保有5日 / +8.0% (PF 3.01)\n"
                    f"・中短期リバウンド: 照合80日 / 保有15日 / +7.0% (PF 2.83)\n"
                    f"・対象: 東証プライム / {pbr_label}\n"
                    f"─────────────────\n"
                    f"解析結果をお届けします。"
                )
            else:
                reply_text = (
                    f"【ZenStock】クオンツ分析を開始しました\n"
                    f"─────────────────\n"
                    f"・照合期間: {match_days}日\n"
                    f"・保有期間: {hold_days}日\n"
                    f"・上昇閾値: +{thresh:.1f}%\n"
                    f"・対象: 東証プライム / {pbr_label}\n"
                    f"─────────────────\n"
                    f"解析結果をお届けします。"
                )
            reply_line_message(reply_token, reply_text)

            # Background task (Sends tier-separated msg: free gets teaser, premium gets full names)
            background_tasks.add_task(
                run_and_push_sniper_for_user,
                target_user_id=user_id,
                match_days=match_days,
                hold_days=hold_days,
                thresh=thresh,
                pbr_max=pbr_max,
                is_dual=is_dual
            )

        # 2. Save preference (e.g. "保存 60 25 10 1")
        elif text.startswith("保存") or "毎朝通知条件を更新" in text:
            nums = re.findall(r"[-+]?\d*\.\d+|\d+", text)
            match_days = int(nums[0]) if len(nums) >= 1 else 60
            hold_days = int(nums[1]) if len(nums) >= 2 else 25
            thresh = float(nums[2]) if len(nums) >= 3 else 10.0
            pbr_max = 1.0
            if len(nums) >= 4:
                pbr_max = None if float(nums[3]) == 0 else 1.0
            if "制限なし" in text or "全銘柄" in text:
                pbr_max = None

            if user_id:
                save_user_preference(user_id, {
                    "match_days": match_days,
                    "hold_days": hold_days,
                    "thresh": thresh,
                    "pbr": pbr_max
                })

            pbr_label = f"PBR < {pbr_max:.1f}" if pbr_max else "制限なし"
            reply_text = (
                f"🔔 毎朝の通知条件を更新しました！\n"
                f"━━━━━━━━━━━━━━\n"
                f"・照合期間: {match_days}日\n"
                f"・保有期間: {hold_days}日\n"
                f"・上昇閾値: +{thresh:.1f}%\n"
                f"・PBR条件: {pbr_label}\n"
                f"━━━━━━━━━━━━━━\n"
                f"手動スキャン時の初期条件に反映しました。（自動定期配信は毎営業日10:00の直近5営業日2日以上ヒット厳選リストになります）"
            )
            reply_line_message(reply_token, reply_text)

        # 3. Settings / Open LIFF
        elif any(k in text for k in ["設定", "条件", "スライダー", "メニュー", "ヘルプ", "開く"]):
            liff_link = f"https://liff.line.me/{LINE_LIFF_ID}" if LINE_LIFF_ID else "https://YOUR_SERVER_URL/liff"
            reply_text = (
                f"【ZenStock クオンツ条件設定】\n\n"
                f"下のリンクからスライダーを動かして、自分好みの条件設定＆即時分析ができます👇\n\n"
                f"{liff_link}\n\n"
                f"💡 操作可能な項目:\n"
                f"・照合期間（10〜120日）\n"
                f"・保有期間（5〜120日）\n"
                f"・上昇閾値（+3.0%〜+10.0%）\n"
                f"・PBRフィルター（<1.0倍 / 制限なし）\n\n"
                f"※過去5年間のバックテスト勝率や期待利益がリアルタイムに表示されます！"
            )
            reply_line_message(reply_token, reply_text)

        # 4. Default Guidance
        else:
            liff_link = f"https://liff.line.me/{LINE_LIFF_ID}" if LINE_LIFF_ID else "https://YOUR_SERVER_URL/liff"
            reply_text = (
                f"こんにちは！ZenStock クオンツ厳選Botです。\n\n"
                f"「スキャン」と送信すると、東証プライム全社から期待値の高いクオンツ厳選銘柄を即座に解析します。\n\n"
                f"条件を自由に変更したい場合は「設定」と送るか、以下から設定画面を開いてください👇\n"
                f"{liff_link}"
            )
            reply_line_message(reply_token, reply_text)

    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    print(f"🚀 Starting ZenStock Webhook & LIFF Server on port {port}...")
    uvicorn.run("webhook_server:app", host="0.0.0.0", port=port, reload=False)
