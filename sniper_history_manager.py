"""
Sniper History Manager
Persists daily sniper scan hits to Firebase Firestore (and local JSON fallback),
backfills any missing trading days using historical daily prices,
and aggregates stocks that hit on 2 or more distinct trading days
over a recent window (daily rolling 5 trading days or previous Mon-Fri week).
"""

import os
import json
import math
import datetime
from typing import List, Dict, Optional, Tuple
import requests

import sniper_position_manager as spm
import daily_sniper_screener as dss

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "daily_sniper_history.json")

FIREBASE_PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID", "zenstock-screener")
FIREBASE_API_KEY = os.environ.get("FIREBASE_API_KEY", "AIzaSyDyq0O937Xeyc7dhNQqh8HL01KkjZuCwUI")
FIRESTORE_HISTORY_DOC = "line_sniper_history"
MAX_HISTORY_DAYS = 45
MIN_MARKET_CAP_JPY = 30_000_000_000  # 300億円 (ADR-0001)

_MCAP_CACHE_KEY = (None, None)
_MCAP_CACHE_MAP: Dict[str, Optional[float]] = {}


def _finite_float(val) -> Optional[float]:
    num = dss.safe_float(val)
    if num is None or not math.isfinite(num):
        return None
    return float(num)


def _load_market_cap_map() -> Dict[str, Optional[float]]:
    """Load latest ticker -> market_cap (JPY) mapping from tse_fundamentals_cache.json (path+mtime cached)."""
    global _MCAP_CACHE_KEY, _MCAP_CACHE_MAP
    cache_path = getattr(dss, "CACHE_FILE", os.path.join(BASE_DIR, "tse_fundamentals_cache.json"))
    if not os.path.exists(cache_path):
        _MCAP_CACHE_KEY = (cache_path, None)
        _MCAP_CACHE_MAP = {}
        return {}
    try:
        mtime = os.path.getmtime(cache_path)
        key = (cache_path, mtime)
        if key == _MCAP_CACHE_KEY:
            return _MCAP_CACHE_MAP
        with open(cache_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        raw_data = payload.get("data", {}) if isinstance(payload, dict) else {}
        mapping: Dict[str, Optional[float]] = {}
        for tk, fc in raw_data.items():
            if isinstance(fc, dict):
                mapping[tk] = _finite_float(fc.get("market_cap"))
        _MCAP_CACHE_KEY = key
        _MCAP_CACHE_MAP = mapping
        return _MCAP_CACHE_MAP
    except Exception as e:
        print(f"⚠️ [MARKET CAP LOAD ERROR] {e}")
        return {}


def _is_main_strategy_hit(hit: Dict) -> bool:
    """Return True if a raw daily hit belongs to the Main Strategy (中短期リバウンド 80d/15d)."""
    skey = (hit.get("strategy_key") or "").strip().lower()
    if skey == "main":
        return True
    if skey == "short":
        return False
    sname = hit.get("strategy_name") or ""
    if "中短期" in sname or "80d" in sname:
        return True
    hdays = _finite_float(hit.get("hold_days"))
    return bool(hdays is not None and hdays >= 15)


def get_jst_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))


def _firestore_doc_url() -> str:
    url = (
        f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}"
        f"/databases/(default)/documents/portfolios/{FIRESTORE_HISTORY_DOC}"
    )
    if FIREBASE_API_KEY:
        url += f"?key={FIREBASE_API_KEY}"
    return url


def fetch_history_from_firestore() -> Dict[str, Dict]:
    """Fetch persisted daily sniper hit history from Firestore."""
    try:
        res = requests.get(_firestore_doc_url(), timeout=8)
        if res.status_code == 200:
            doc = res.json()
            raw_json = doc.get("fields", {}).get("history_json", {}).get("stringValue", "")
            if raw_json:
                data = json.loads(raw_json)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        print(f"⚠️ [HISTORY FIRESTORE FETCH ERROR] {e}")
    return {}


def save_history_to_firestore(history: Dict[str, Dict]) -> bool:
    """Persist daily sniper hit history to Firestore."""
    body = {
        "fields": {
            "history_json": {
                "stringValue": json.dumps(history, ensure_ascii=False)
            }
        }
    }
    try:
        res = requests.patch(_firestore_doc_url(), json=body, timeout=8)
        if res.status_code in (200, 201):
            print(f"☁️ [HISTORY FIRESTORE] Synced {len(history)} trading days of sniper history.")
            return True
        print(f"⚠️ [HISTORY FIRESTORE SAVE WARNING] {res.status_code}: {res.text[:120]}")
    except Exception as e:
        print(f"⚠️ [HISTORY FIRESTORE SAVE ERROR] {e}")
    return False


def _prune_history(history: Dict[str, Dict], max_days: int = MAX_HISTORY_DAYS) -> Dict[str, Dict]:
    if len(history) <= max_days:
        return history
    sorted_keys = sorted(history.keys())[-max_days:]
    return {k: history[k] for k in sorted_keys}


def load_daily_history(force_refresh_firestore: bool = True) -> Dict[str, Dict]:
    """Load daily hit history merging local disk cache and Firestore."""
    local_hist = {}
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    local_hist = loaded
        except Exception:
            local_hist = {}

    if not force_refresh_firestore:
        return local_hist

    fs_hist = fetch_history_from_firestore()
    if fs_hist:
        merged = dict(local_hist)
        merged.update(fs_hist)
        # Keep any local days not yet in Firestore, preferring live_10am over backfill if conflict
        for k, v in local_hist.items():
            if k in fs_hist and v.get("source") == "live_10am" and fs_hist[k].get("source") != "live_10am":
                merged[k] = v
        merged = _prune_history(merged)
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(merged, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        return merged

    return _prune_history(local_hist)


def save_daily_history(history: Dict[str, Dict], sync_firestore: bool = True) -> bool:
    """Save history locally and optionally sync to Firestore."""
    pruned = _prune_history(history)
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(pruned, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"⚠️ [HISTORY LOCAL SAVE ERROR] {e}")

    if sync_firestore:
        return save_history_to_firestore(pruned)
    return True


def _serialize_hit(s: Dict) -> Dict:
    return {
        "ticker": s.get("ticker"),
        "name": s.get("name"),
        "sector": s.get("sector", ""),
        "last_price": float(s["last_price"]) if s.get("last_price") is not None else None,
        "pbr": round(float(s["pbr"]), 2) if s.get("pbr") is not None else None,
        "strategy_key": s.get("strategy_key", "main"),
        "strategy_name": s.get("strategy_name", "中短期リバウンド"),
        "hold_days": int(s.get("hold_days", 15)),
        "win_rate": round(float(s.get("win_rate", 0.0)), 1),
        "win_count": int(s.get("win_count", 0)),
        "sample_count": int(s.get("sample_count", 0)),
        "avg_ret": round(float(s.get("avg_ret", 0.0)), 2),
        "min_ret": round(float(s.get("min_ret", 0.0)), 2),
    }


def record_daily_hits(
    date_str: str,
    sniped_stocks: List[Dict],
    source: str = "live_10am",
    sync_firestore: bool = True
) -> Dict[str, Dict]:
    """Record a single trading day's scan results into persistent history."""
    history = load_daily_history(force_refresh_firestore=sync_firestore)
    history[date_str] = {
        "date": date_str,
        "source": source,
        "recorded_at": get_jst_now().strftime("%Y-%m-%d %H:%M:%S"),
        "hits": [_serialize_hit(s) for s in sniped_stocks],
    }
    save_daily_history(history, sync_firestore=sync_firestore)
    print(f"📝 [DAILY HISTORY] Recorded {len(sniped_stocks)} strategy hits for {date_str} (source={source}).")
    return history


def get_recent_trading_days(ref_date: Optional[datetime.date] = None, n_days: int = 5) -> List[str]:
    """
    Return up to n_days TSE trading day strings ending on ref_date (inclusive if open),
    sorted chronologically ascending.
    """
    if ref_date is None:
        ref_date = get_jst_now().date()

    days: List[str] = []
    cur = ref_date
    for _ in range(max(n_days * 4, 30)):
        if spm.is_trading_day(cur):
            days.append(cur.strftime("%Y-%m-%d"))
            if len(days) >= n_days:
                break
        cur -= datetime.timedelta(days=1)

    return list(reversed(days))


def get_previous_week_trading_days(ref_date: Optional[datetime.date] = None) -> Tuple[List[str], datetime.date, datetime.date]:
    """
    Return (trading_day_strs, prev_monday, prev_friday) for the Monday-Friday week
    immediately preceding ref_date's week.
    For example, if ref_date is Monday 2026-12-28 (or Sunday 2026-12-27), Wait:
    - For Monday 2026-12-28: current week's Monday is 2026-12-28, so previous week is 2026-12-21 .. 2026-12-25.
    - If called on any weekday Tue-Fri, previous week's Mon-Fri is still current_week_monday - 7d .. - 3d.
    """
    if ref_date is None:
        ref_date = get_jst_now().date()

    current_monday = ref_date - datetime.timedelta(days=ref_date.weekday())
    prev_monday = current_monday - datetime.timedelta(days=7)
    prev_friday = prev_monday + datetime.timedelta(days=4)

    trading_days = []
    for offset in range(5):
        d = prev_monday + datetime.timedelta(days=offset)
        if spm.is_trading_day(d):
            trading_days.append(d.strftime("%Y-%m-%d"))

    return trading_days, prev_monday, prev_friday


def backfill_missing_days(missing_dates: List[str], sync_firestore: bool = True) -> Dict[str, Dict]:
    """
    Run the exact Dual Sniper scanner as of each missing trading date and persist results.
    """
    history = load_daily_history(force_refresh_firestore=sync_firestore)
    still_missing = [d for d in missing_dates if d not in history]
    if not still_missing:
        return history

    print(f"🔄 [BACKFILL] Backfilling {len(still_missing)} missing trading days: {still_missing}")
    tickers, fund_cache, jp_names = dss.load_tickers_and_fundamentals()
    # Fetch slightly wider PBR buffer (1.35) so stocks that rose slightly above 1.0 later are still evaluable historically
    stock_data, stock_info = dss.get_or_fetch_stock_data(
        tickers, fund_cache, jp_names, pbr_max=1.35, force_refresh=False
    )

    targets = dict(stock_info)
    for d_str in still_missing:
        short_hits = dss.scan_target_patterns(
            targets, stock_data,
            n_match=50, future_day=5, thresh=8.0,
            strategy_key="short", strategy_name="高回転モメンタム (50d/5d/+8%)",
            use_dtw=True, dtw_window=5, end_date_str=d_str, pbr_max=1.0
        )
        main_hits = dss.scan_target_patterns(
            targets, stock_data,
            n_match=80, future_day=15, thresh=7.0,
            strategy_key="main", strategy_name="中短期リバウンド (80d/15d/+7%)",
            use_dtw=True, dtw_window=5, end_date_str=d_str, pbr_max=1.0
        )
        combined = short_hits + main_hits
        history[d_str] = {
            "date": d_str,
            "source": "backfill",
            "recorded_at": get_jst_now().strftime("%Y-%m-%d %H:%M:%S"),
            "hits": [_serialize_hit(s) for s in combined],
        }
        print(f"  ✅ [BACKFILL] {d_str}: {len(combined)} strategy hits")

    save_daily_history(history, sync_firestore=sync_firestore)
    return history


def _aggregate_multi_hit_stocks(
    trading_days: List[str],
    min_distinct_days: int = 2,
    auto_backfill: bool = True,
    sync_firestore: bool = True,
    require_main: bool = True,
    min_market_cap: Optional[float] = MIN_MARKET_CAP_JPY,
    market_cap_map: Optional[Dict[str, Optional[float]]] = None,
) -> List[Dict]:
    """Shared aggregator for Qualified Signals across an arbitrary list of trading days."""
    history = load_daily_history(force_refresh_firestore=sync_firestore)

    if auto_backfill and trading_days:
        missing = [d for d in trading_days if d not in history]
        if missing:
            history = backfill_missing_days(missing, sync_firestore=sync_firestore)

    mcap_lookup = market_cap_map if market_cap_map is not None else _load_market_cap_map()

    latest_day = trading_days[-1] if trading_days else ""
    by_ticker: Dict[str, Dict] = {}
    for d_str in trading_days:
        day_rec = history.get(d_str, {})
        day_hits = day_rec.get("hits", [])
        seen_today = {}
        for h in day_hits:
            t = h.get("ticker")
            if not t:
                continue
            seen_today.setdefault(t, []).append(h)

        for t, h_list in seen_today.items():
            primary = next((x for x in h_list if _is_main_strategy_hit(x)), h_list[0])
            day_has_main = any(_is_main_strategy_hit(x) for x in h_list)
            if t not in by_ticker:
                by_ticker[t] = {
                    "ticker": t,
                    "name": primary.get("name", t),
                    "sector": primary.get("sector", ""),
                    "last_price": primary.get("last_price"),
                    "pbr": primary.get("pbr"),
                    "hit_dates": [d_str],
                    "strategies": [x.get("strategy_name", "") for x in h_list],
                    "has_main_strategy": day_has_main,
                    "hold_days": max(int(x.get("hold_days", 15)) for x in h_list),
                    "win_rate": primary.get("win_rate", 0.0),
                    "win_count": primary.get("win_count", 0),
                    "sample_count": primary.get("sample_count", 0),
                    "avg_ret": primary.get("avg_ret", 0.0),
                }
            else:
                rec = by_ticker[t]
                rec["hit_dates"].append(d_str)
                if day_has_main:
                    rec["has_main_strategy"] = True
                if primary.get("last_price") is not None:
                    rec["last_price"] = primary["last_price"]
                if primary.get("pbr") is not None:
                    rec["pbr"] = primary["pbr"]
                rec["win_rate"] = primary.get("win_rate", rec["win_rate"])
                rec["win_count"] = primary.get("win_count", rec["win_count"])
                rec["sample_count"] = primary.get("sample_count", rec["sample_count"])
                rec["avg_ret"] = primary.get("avg_ret", rec["avg_ret"])
                rec["hold_days"] = max(rec["hold_days"], max(int(x.get("hold_days", 15)) for x in h_list))
                for x in h_list:
                    sname = x.get("strategy_name", "")
                    if sname and sname not in rec["strategies"]:
                        rec["strategies"].append(sname)

    cached_live_info = getattr(dss, "_CACHED_STOCK_INFO", {}) or {}
    multi_hits = []
    for rec in by_ticker.values():
        distinct_days = sorted(set(rec["hit_dates"]))
        if len(distinct_days) < min_distinct_days:
            continue
        if require_main and not rec.get("has_main_strategy", False):
            continue
        tk = rec["ticker"]
        raw_mcap = mcap_lookup.get(tk)
        if raw_mcap is None:
            alt_tk = tk[:-2] if tk.endswith(".T") else f"{tk}.T"
            raw_mcap = mcap_lookup.get(alt_tk)
        mcap = _finite_float(raw_mcap)
        if min_market_cap is not None and (mcap is None or mcap < float(min_market_cap)):
            continue
        rec["market_cap"] = mcap
        rec["hit_dates"] = distinct_days
        rec["hit_days_count"] = len(distinct_days)
        rec["is_hit_today"] = bool(latest_day and latest_day in distinct_days)
        rec["is_new_today"] = bool(rec["is_hit_today"] and len(distinct_days) == min_distinct_days)
        rec["is_upgraded_today"] = bool(rec["is_hit_today"] and len(distinct_days) > min_distinct_days)
        # Refresh displayed price & PBR from latest split-adjusted screener cache if available
        live_inf = cached_live_info.get(rec["ticker"])
        if live_inf:
            lp = _finite_float(live_inf.get("last_price"))
            if lp is not None:
                rec["last_price"] = lp
            lpbr = _finite_float(live_inf.get("pbr"))
            if lpbr is not None:
                rec["pbr"] = round(lpbr, 2)
        multi_hits.append(rec)

    def _pbr_sort_val(item: Dict) -> float:
        p = _finite_float(item.get("pbr"))
        return p if p is not None else float("inf")

    multi_hits.sort(
        key=lambda x: (
            -x["hit_days_count"],
            -int(x.get("is_hit_today", False)),
            _pbr_sort_val(x),
            x.get("ticker", ""),
        )
    )
    return multi_hits


def get_rolling_multi_hit_stocks(
    ref_date: Optional[datetime.date] = None,
    window_days: int = 5,
    min_distinct_days: int = 2,
    auto_backfill: bool = True,
    sync_firestore: bool = True,
    require_main: bool = True,
    min_market_cap: Optional[float] = MIN_MARKET_CAP_JPY,
    market_cap_map: Optional[Dict[str, Optional[float]]] = None,
) -> Dict:
    """
    Aggregate Qualified Signals that hit on >= min_distinct_days distinct trading days
    within the rolling window_days TSE trading days ending on ref_date (inclusive if open).
    """
    trading_days = get_recent_trading_days(ref_date=ref_date, n_days=window_days)
    multi_hits = _aggregate_multi_hit_stocks(
        trading_days=trading_days,
        min_distinct_days=min_distinct_days,
        auto_backfill=auto_backfill,
        sync_firestore=sync_firestore,
        require_main=require_main,
        min_market_cap=min_market_cap,
        market_cap_map=market_cap_map,
    )
    if trading_days:
        window_label = f"{trading_days[0][5:].replace('-', '/')}〜{trading_days[-1][5:].replace('-', '/')}"
        latest_day = trading_days[-1]
    else:
        window_label = "直近5営業日"
        latest_day = ""
    return {
        "window_label": window_label,
        "week_label": window_label,
        "window_days": window_days,
        "latest_day": latest_day,
        "trading_days": trading_days,
        "trading_days_count": len(trading_days),
        "stocks": multi_hits,
    }


def get_weekly_multi_hit_stocks(
    ref_date: Optional[datetime.date] = None,
    min_distinct_days: int = 2,
    auto_backfill: bool = True,
    sync_firestore: bool = True,
    require_main: bool = True,
    min_market_cap: Optional[float] = MIN_MARKET_CAP_JPY,
    market_cap_map: Optional[Dict[str, Optional[float]]] = None,
) -> Dict:
    """
    Aggregate Qualified Signals that hit on >= min_distinct_days distinct trading days
    during the previous Monday-Friday week.
    """
    trading_days, prev_mon, prev_fri = get_previous_week_trading_days(ref_date)
    multi_hits = _aggregate_multi_hit_stocks(
        trading_days=trading_days,
        min_distinct_days=min_distinct_days,
        auto_backfill=auto_backfill,
        sync_firestore=sync_firestore,
        require_main=require_main,
        min_market_cap=min_market_cap,
        market_cap_map=market_cap_map,
    )
    week_label = f"{prev_mon.strftime('%m/%d')}〜{prev_fri.strftime('%m/%d')}"
    return {
        "week_label": week_label,
        "prev_monday": prev_mon.strftime("%Y-%m-%d"),
        "prev_friday": prev_fri.strftime("%Y-%m-%d"),
        "trading_days": trading_days,
        "trading_days_count": len(trading_days),
        "stocks": multi_hits,
    }


def _format_price(price) -> str:
    if price is None:
        return "---"
    return f"{price:,.1f}円" if (price < 1000 and price != int(price)) else f"{int(round(price)):,}円"


def build_weekly_premium_msg(weekly_result: Dict, user_name: str = "会員") -> str:
    """Compose Monday 10:00 weekly multi-hit LINE message for premium subscribers."""
    stocks = weekly_result.get("stocks", [])
    week_label = weekly_result.get("week_label", "先週")
    trading_days_count = weekly_result.get("trading_days_count", 0)

    msg = f"【ZenStock 週間クオンツ厳選リスト】\n{user_name} 様\n\n"
    msg += f"集計期間: {week_label}（{trading_days_count}営業日）\n"
    msg += "条件: 先週の異なる2営業日以上でシグナル継続検知\n"
    msg += "（東証プライム / PBR 1.0倍未満 / DTW動的時間伸縮判定）\n"
    msg += "─────────────────\n"

    if not stocks:
        msg += f"先週（{week_label}）において、異なる2営業日以上でヒットした銘柄は0件でした。\n\n"
        msg += "※ 単発シグナルのダマシを除外する規律に基づき、今週は新規エントリーを見送り（キャッシュ待機推奨）とします。\n"
        msg += "─────────────────\n"
    else:
        msg += f"先週の複数回ヒット厳選銘柄: 計 {len(stocks)}銘柄\n"
        msg += "─────────────────\n"
        for s in stocks:
            ticker_str = s["ticker"] if ".T" in s["ticker"] else f"{s['ticker']}.T"
            pbr_disp = f"{s['pbr']:.2f}倍" if s.get("pbr") is not None else "---"
            price_str = _format_price(s.get("last_price"))
            sector_str = s.get("sector") or "プライム"
            hit_dates_disp = ", ".join(d[5:].replace("-", "/") for d in s.get("hit_dates", []))
            strat_disp = " / ".join(s.get("strategies", []))
            hit_days_cnt = int(s.get("hit_days_count", 2))
            rank_tag = f"【特選 / 週{hit_days_cnt}日ヒット】" if hit_days_cnt >= 3 else f"【継続 / 週{hit_days_cnt}日ヒット】"

            msg += f"{rank_tag}\n"
            msg += f"【銘柄】{s['name']}（{ticker_str}）\n"
            msg += f"【業種】{sector_str}（PBR {pbr_disp}）\n"
            msg += f"【直近株価】{price_str}\n"
            msg += f"【検知日】{hit_dates_disp}\n"
            msg += f"【該当戦略】{strat_disp}\n"
            msg += f"【過去検証】類似{s['sample_count']}局面中{s['win_count']}回上昇（勝率{s['win_rate']:.0f}% / 平均+{s['avg_ret']:.1f}%）\n"
            msg += "─────────────────\n"

        msg += "\n[推奨売買ルール（全銘柄共通）]\n"
        msg += "・買い: 月曜の日中〜大引け\n"
        msg += "・利確目安: +6.0% 指値（長期化時は +4%→+1% 段階撤退も有効）\n"
        msg += "・損切り目安: 終値 -20.0%（翌朝成行・パニック耐性重視）\n"
        msg += "・3年検証: 勝率85.4% / PF 2.16 / 平均保有 約35日\n"
        msg += "・資金枠を絞る場合は【特選】（3日以上ヒット）を優先\n"

    msg += "\nWebアプリ（チャート・過去検証）:\n"
    msg += "https://zenstock-screener.web.app/"
    return msg.strip()


def build_weekly_free_msg(weekly_result: Dict, user_name: str = "会員") -> str:
    """Compose Monday 10:00 weekly multi-hit LINE message for free subscribers (ticker masked)."""
    stocks = weekly_result.get("stocks", [])
    week_label = weekly_result.get("week_label", "先週")
    trading_days_count = weekly_result.get("trading_days_count", 0)

    msg = f"【ZenStock 週間クオンツ速報（無料版）】\n{user_name} 様\n\n"
    msg += f"集計期間: {week_label}（{trading_days_count}営業日）\n"
    msg += "条件: 先週の異なる2営業日以上で継続検知\n"
    msg += "─────────────────\n"

    if not stocks:
        msg += f"先週（{week_label}）において、異なる2営業日以上でヒットした銘柄は0件でした。\n\n"
        msg += "※ 今週は新規エントリー見送り推奨となります。\n"
        msg += "─────────────────\n"
        return msg.strip()

    msg += f"先週、複数営業日で継続ヒットした厳選銘柄を 計{len(stocks)}件 抽出しました。\n"
    msg += "─────────────────\n"
    for idx, s in enumerate(stocks, 1):
        pbr_disp = f"{s['pbr']:.2f}倍" if s.get("pbr") is not None else "---"
        sector_str = s.get("sector") or "東証プライム"
        price = s.get("last_price")
        p_bracket = (
            f"{int(price // 500 * 500):,}円〜{int((price // 500 + 1) * 500):,}円台"
            if price else "プライム価格帯"
        )
        hit_days_cnt = int(s.get("hit_days_count", 2))
        tier_tag = f"特選・週{hit_days_cnt}日ヒット" if hit_days_cnt >= 3 else f"週{hit_days_cnt}日ヒット"
        msg += f"【銘柄候補 #{idx}】[プレミアム限定 / {tier_tag}]\n"
        msg += f"【業種】{sector_str}\n"
        msg += f"【株価帯】{p_bracket}（PBR {pbr_disp}）\n"
        msg += f"【過去検証】平均上昇 +{s['avg_ret']:.1f}% / 勝率 {s['win_rate']:.0f}%\n"
        msg += "─────────────────\n"

    msg += "※ 銘柄名・銘柄コード・ヒット日付はプレミアム会員限定公開です。\n\n"
    msg += "プレミアムプランのご案内:\n"
    msg += "https://zenstock-screener.web.app/?source=line"
    return msg.strip()


def build_daily_rolling_premium_msg(rolling_result: Dict, user_name: str = "会員") -> str:
    """Compose daily 10:00 AM rolling 5-trading-day multi-hit LINE message for premium subscribers."""
    stocks = rolling_result.get("stocks", [])
    window_label = rolling_result.get("window_label", "直近5営業日")
    trading_days_count = rolling_result.get("trading_days_count", 0)

    msg = f"【ZenStock 毎日クオンツ厳選リスト】\n{user_name} 様\n\n"
    msg += f"集計期間: {window_label}（直近{trading_days_count}営業日 / 本日10:00分含む）\n"
    msg += "条件: 直近5営業日で異なる2営業日以上ヒット（中短期リバウンド必須）\n"
    msg += "（東証プライム / PBR 1.0倍未満 / 時価総額300億円以上 / DTW判定）\n"
    msg += "─────────────────\n"

    if not stocks:
        msg += f"直近5営業日（{window_label}）において、異なる2営業日以上でヒットした銘柄は0件でした。\n\n"
        msg += "※ 単発シグナルのダマシを除外する規律に基づき、本日は新規エントリーを見送り（キャッシュ待機推奨）とします。\n"
        msg += "─────────────────\n"
    else:
        msg += f"直近5営業日の複数回ヒット厳選銘柄: 計 {len(stocks)}銘柄\n"
        msg += "─────────────────\n"
        for s in stocks:
            ticker_str = s["ticker"] if ".T" in s["ticker"] else f"{s['ticker']}.T"
            pbr_disp = f"{s['pbr']:.2f}倍" if s.get("pbr") is not None else "---"
            price_str = _format_price(s.get("last_price"))
            sector_str = s.get("sector") or "プライム"
            hit_dates_disp = ", ".join(d[5:].replace("-", "/") for d in s.get("hit_dates", []))
            strat_disp = " / ".join(s.get("strategies", []))
            hit_days_cnt = int(s.get("hit_days_count", 2))
            is_new = bool(s.get("is_new_today"))
            is_hit_today = bool(s.get("is_hit_today"))

            if hit_days_cnt >= 3 and is_hit_today:
                rank_tag = f"【🔥 特選・本日追撃 / 5日間{hit_days_cnt}日ヒット】"
            elif hit_days_cnt >= 3:
                rank_tag = f"【特選・継続 / 5日間{hit_days_cnt}日ヒット】"
            elif is_new:
                rank_tag = f"【🆕 本日条件達成 / 5日間{hit_days_cnt}日ヒット】"
            else:
                rank_tag = f"【継続 / 5日間{hit_days_cnt}日ヒット】"

            msg += f"{rank_tag}\n"
            msg += f"【銘柄】{s['name']}（{ticker_str}）\n"
            msg += f"【業種】{sector_str}（PBR {pbr_disp}）\n"
            msg += f"【直近株価】{price_str}\n"
            msg += f"【検知日】{hit_dates_disp}\n"
            msg += f"【該当戦略】{strat_disp}\n"
            msg += f"【過去検証】類似{s['sample_count']}局面中{s['win_count']}回上昇（勝率{s['win_rate']:.0f}% / 平均+{s['avg_ret']:.1f}%）\n"
            msg += "─────────────────\n"

        msg += "\n[推奨売買ルール（全銘柄共通）]\n"
        msg += "・買い: 通知当日（10:00以降〜大引け）〜翌朝寄り\n"
        msg += "・利確目安: +6.0% 指値（保有中の同一銘柄は重複買いしない）\n"
        msg += "・損切り目安: 終値 -25.0% が2営業日連続で確定 → 翌朝成行（パニック底回避）\n"
        msg += "・資金配分目安: 1銘柄＝投資資金の5%（最大20枠分散・少額は単元未満株活用推奨）\n"
        msg += "・3年検証: 勝率約92.2% / PF 約3.7 / 平均保有 約45日\n"
        msg += "・資金枠を絞る場合は【🔥 特選】（3日以上ヒット）を優先\n"

    msg += "\nWebアプリ（チャート・過去検証）:\n"
    msg += "https://zenstock-screener.web.app/"
    return msg.strip()


def build_daily_rolling_free_msg(rolling_result: Dict, user_name: str = "会員") -> str:
    """Compose daily 10:00 AM rolling 5-trading-day multi-hit LINE message for free subscribers."""
    stocks = rolling_result.get("stocks", [])
    window_label = rolling_result.get("window_label", "直近5営業日")
    trading_days_count = rolling_result.get("trading_days_count", 0)

    msg = f"【ZenStock 毎日クオンツ速報（無料版）】\n{user_name} 様\n\n"
    msg += f"集計期間: {window_label}（直近{trading_days_count}営業日 / 本日10:00分含む）\n"
    msg += "条件: 直近5営業日で異なる2営業日以上継続検知（PBR 1.0倍未満 / 中短期リバウンド必須 / 時価総額300億円以上）\n"
    msg += "─────────────────\n"

    if not stocks:
        msg += f"直近5営業日（{window_label}）において、異なる2営業日以上でヒットした銘柄は0件でした。\n\n"
        msg += "※ 本日は新規エントリー見送り推奨となります。\n"
        msg += "─────────────────\n"
        return msg.strip()

    msg += f"直近5営業日で複数回ヒットした厳選銘柄を 計{len(stocks)}件 抽出しました。\n"
    msg += "─────────────────\n"
    for idx, s in enumerate(stocks, 1):
        pbr_disp = f"{s['pbr']:.2f}倍" if s.get("pbr") is not None else "---"
        sector_str = s.get("sector") or "東証プライム"
        price = s.get("last_price")
        p_bracket = (
            f"{int(price // 500 * 500):,}円〜{int((price // 500 + 1) * 500):,}円台"
            if price else "プライム価格帯"
        )
        hit_days_cnt = int(s.get("hit_days_count", 2))
        is_new = bool(s.get("is_new_today"))
        if hit_days_cnt >= 3:
            tier_tag = f"特選・5日間{hit_days_cnt}日ヒット"
        elif is_new:
            tier_tag = f"🆕本日達成・5日間{hit_days_cnt}日ヒット"
        else:
            tier_tag = f"継続・5日間{hit_days_cnt}日ヒット"
        msg += f"【銘柄候補 #{idx}】[プレミアム限定 / {tier_tag}]\n"
        msg += f"【業種】{sector_str}\n"
        msg += f"【株価帯】{p_bracket}（PBR {pbr_disp}）\n"
        msg += f"【過去検証】平均上昇 +{s['avg_ret']:.1f}% / 勝率 {s['win_rate']:.0f}%\n"
        msg += "─────────────────\n"

    msg += "※ 銘柄名・銘柄コード・ヒット日付はプレミアム会員限定公開です。\n\n"
    msg += "プレミアムプランのご案内:\n"
    msg += "https://zenstock-screener.web.app/?source=line"
    return msg.strip()
