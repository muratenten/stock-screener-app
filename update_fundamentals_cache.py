import json
import time
import os
import re
import threading
import datetime
import concurrent.futures
import requests
from bs4 import BeautifulSoup
import yfinance as yf

CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tse_fundamentals_cache.json")
PRIME_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tse_prime_tickers.json")
GROWTH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tse_growth_tickers.json")

_THREAD_LOCAL = threading.local()
_YF_LOCK = threading.Lock()
_YF_RATE_LIMITED = False
_YF_CONSECUTIVE_429 = 0


def _get_http_session():
    sess = getattr(_THREAD_LOCAL, "session", None)
    if sess is None:
        sess = requests.Session()
        sess.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
            "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
        })
        _THREAD_LOCAL.session = sess
    return sess

def safe_float(val):
    if val is None:
        return None
    try:
        if isinstance(val, str):
            val = val.replace(',', '').replace('%', '').strip()
            if val in ('---', ''):
                return None
        return float(val)
    except Exception:
        return None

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

def fetch_japanese_stock_indicators_kabutan(code):
    try:
        url = f"https://kabutan.jp/stock/?code={code}"
        sess = _get_http_session()
        r = sess.get(url, timeout=6)
        if r.status_code != 200:
            return {}
        soup = BeautifulSoup(r.text, "html.parser")
        res = {}

        p_el = soup.find("span", class_="kabuka")
        if p_el:
            p_str = re.sub(r"[^\d\.]", "", p_el.text)
            if p_str:
                try:
                    res["price"] = float(p_str)
                except Exception:
                    pass

        box = soup.find("div", id="stockinfo_i3")
        if not box:
            return res
        ths = [th.text.strip() for th in box.find_all("th")]
        tds = [td.text.strip() for td in box.find_all("td")]

        def clean_num(s):
            if not s or s in ("－", "---"):
                return None
            s = s.replace("倍", "").replace("％", "").replace("%", "").replace(",", "").strip()
            try:
                return float(s)
            except Exception:
                return None

        for h, d in zip(ths, tds):
            if "PER" in h:
                res["per"] = clean_num(d)
            elif "PBR" in h:
                res["pbr"] = clean_num(d)
            elif "利回り" in h:
                res["dividend_yield"] = clean_num(d)
            elif "信用倍率" in h:
                res["margin_ratio"] = clean_num(d)
            elif "時価総額" in h:
                mc = 0.0
                m_tril = re.search(r"([\d,\.]+)兆", d)
                m_oku = re.search(r"([\d,\.]+)億", d)
                if m_tril:
                    mc += float(m_tril.group(1).replace(",", "")) * 1e12
                if m_oku:
                    mc += float(m_oku.group(1).replace(",", "")) * 1e8
                if mc > 0:
                    res["market_cap"] = mc
        return res
    except Exception:
        return {}

def _parse_split_factor(factor_str):
    if factor_str is None:
        return None
    if isinstance(factor_str, (int, float)):
        return float(factor_str) if float(factor_str) > 0 else None
    try:
        s = str(factor_str).strip()
        if ":" in s:
            num, den = s.split(":", 1)
            n_val, d_val = float(num), float(den)
            if n_val > 0 and d_val > 0:
                return n_val / d_val
        val = float(s)
        return val if val > 0 else None
    except Exception:
        return None


def _parse_split_date(raw_date):
    if not raw_date:
        return None
    try:
        if isinstance(raw_date, (int, float)) and raw_date > 0:
            jst = datetime.timezone(datetime.timedelta(hours=9))
            return datetime.datetime.fromtimestamp(float(raw_date), tz=jst).strftime("%Y-%m-%d")
        s = str(raw_date).strip()
        if len(s) >= 10:
            return s[:10].replace("/", "-")
    except Exception:
        return None
    return None


def compute_unapplied_split_factor(
    splits_series,
    last_split_date=None,
    cache_updated_date=None,
    cur_price=None,
    cached_price=None,
):
    """
    Compute cumulative split factor (>0) from a yfinance 'Stock Splits' Series
    for splits that occurred after the cached fundamentals snapshot,
    preventing double-division when the cache was already updated post-split.
    """
    if splits_series is None or len(splits_series) == 0:
        return 1.0, last_split_date

    factor = 1.0
    latest_seen = last_split_date
    ref_split = str(last_split_date)[:10].replace("/", "-") if last_split_date else None
    ref_updated = str(cache_updated_date)[:10].replace("/", "-") if cache_updated_date else None
    baseline_dates = [d for d in (ref_split, ref_updated) if d]
    baseline = max(baseline_dates) if baseline_dates else None

    cp = safe_float(cur_price)
    prev_cp = safe_float(cached_price)

    try:
        nonzero = splits_series[splits_series != 0]
        for dt, raw_ratio in nonzero.items():
            ratio = safe_float(raw_ratio)
            if ratio is None or ratio <= 0 or abs(ratio - 1.0) < 1e-6:
                continue
            dt_str = dt.strftime("%Y-%m-%d") if hasattr(dt, "strftime") else str(dt)[:10].replace("/", "-")
            if latest_seen is None or dt_str > str(latest_seen)[:10]:
                latest_seen = dt_str

            is_unapplied = False
            if baseline:
                if dt_str > baseline:
                    is_unapplied = True
                elif dt_str == baseline and prev_cp and cp and cp > 0:
                    # Same-day cache snapshot taken before split ex-date pricing
                    if ratio > 1.0 and (prev_cp / cp) >= ratio * 0.72:
                        is_unapplied = True
                    elif ratio < 1.0 and (prev_cp / cp) <= ratio * 1.35:
                        is_unapplied = True

            if is_unapplied:
                # Anti-double-divide check: if cached_price already matches post-split scale, skip
                if prev_cp and cp and cp > 0:
                    scale_diff = prev_cp / cp
                    if ratio > 1.0 and scale_diff < 1.35:
                        continue
                    if ratio < 1.0 and scale_diff > 0.74:
                        continue
                factor *= ratio
    except Exception:
        return 1.0, last_split_date

    return factor, latest_seen


def resolve_split_adjusted_fundamentals(cur_price, fund_entry, splits_series=None, cache_updated_date=None):
    """
    Resolve live PBR/BPS/PER/EPS/DPS/dividend_yield from cached fundamentals + current price,
    automatically adjusting for any corporate stock splits that occurred since the cache snapshot
    and guarding against stale pre-split BPS/EPS mismatches.
    """
    fc = fund_entry or {}
    bps = safe_float(fc.get("bps"))
    eps = safe_float(fc.get("eps"))
    dps = safe_float(fc.get("dps")) or safe_float(fc.get("dividendRate"))
    cached_pbr = safe_float(fc.get("pbr"))
    cached_per = safe_float(fc.get("per"))
    cached_dy = safe_float(fc.get("dividend_yield")) or safe_float(fc.get("dividendYield"))
    cached_price = safe_float(fc.get("cached_price"))
    last_split_date = fc.get("last_split_date")
    entry_updated = fc.get("updated_at") or cache_updated_date

    unapplied_split, latest_split_date = compute_unapplied_split_factor(
        splits_series,
        last_split_date=last_split_date,
        cache_updated_date=entry_updated,
        cur_price=cur_price,
        cached_price=cached_price,
    )

    if unapplied_split and abs(unapplied_split - 1.0) > 1e-6:
        if bps is not None and bps > 0:
            bps = bps / unapplied_split
        if eps is not None and eps != 0:
            eps = eps / unapplied_split
        if dps is not None and dps > 0:
            dps = dps / unapplied_split
        if cached_price is not None and cached_price > 0:
            cached_price = cached_price / unapplied_split

    cur_p = safe_float(cur_price)

    # 1. Resolve PBR & BPS with mismatch guard
    pbr = None
    if cur_p is not None and cur_p > 0:
        if bps is not None and bps > 0:
            raw_pbr = cur_p / bps
            if cached_pbr is not None and cached_pbr > 0:
                if cached_price is not None and cached_price > 0:
                    exp_pbr = cached_pbr * (cur_p / cached_price)
                    ratio = raw_pbr / exp_pbr if exp_pbr > 0 else 1.0
                    if ratio > 1.5 or ratio < 0.67:
                        pbr = exp_pbr
                        bps = cur_p / pbr if pbr > 0 else bps
                    else:
                        pbr = raw_pbr
                else:
                    ratio = raw_pbr / cached_pbr
                    if ratio > 1.8 or ratio < 0.55:
                        pbr = cached_pbr
                        bps = cur_p / pbr if pbr > 0 else bps
                    else:
                        pbr = raw_pbr
            else:
                pbr = raw_pbr
        elif cached_pbr is not None and cached_pbr > 0:
            if cached_price is not None and cached_price > 0:
                pbr = cached_pbr * (cur_p / cached_price)
            else:
                pbr = cached_pbr
            bps = cur_p / pbr if pbr > 0 else None
    else:
        pbr = cached_pbr

    # 2. Resolve PER & EPS with mismatch guard
    per = None
    if cur_p is not None and cur_p > 0:
        if eps is not None and eps > 0:
            raw_per = cur_p / eps
            if cached_per is not None and cached_per > 0:
                if cached_price is not None and cached_price > 0:
                    exp_per = cached_per * (cur_p / cached_price)
                    ratio = raw_per / exp_per if exp_per > 0 else 1.0
                    if ratio > 1.5 or ratio < 0.67:
                        per = exp_per
                        eps = cur_p / per if per > 0 else eps
                    else:
                        per = raw_per
                else:
                    ratio = raw_per / cached_per
                    if ratio > 1.8 or ratio < 0.55:
                        per = cached_per
                        eps = cur_p / per if per > 0 else eps
                    else:
                        per = raw_per
            else:
                per = raw_per
        elif cached_per is not None and cached_per > 0:
            per = cached_per * (cur_p / cached_price) if (cached_price is not None and cached_price > 0) else cached_per
            eps = cur_p / per if per > 0 else None
    else:
        per = cached_per

    # 3. Resolve dividend yield & DPS
    div_yield = None
    if dps is not None and dps > 0 and cur_p is not None and cur_p > 0:
        raw_dy = (dps / cur_p) * 100.0
        if cached_dy is not None and cached_dy > 0:
            if cached_price is not None and cached_price > 0:
                exp_dy = cached_dy * (cached_price / cur_p)
                ratio = raw_dy / exp_dy if exp_dy > 0 else 1.0
                if ratio > 1.5 or ratio < 0.67:
                    div_yield = exp_dy
                    dps = (div_yield / 100.0) * cur_p
                else:
                    div_yield = raw_dy
            else:
                ratio = raw_dy / cached_dy
                if ratio > 1.8 or ratio < 0.55:
                    div_yield = cached_dy
                    dps = (div_yield / 100.0) * cur_p
                else:
                    div_yield = raw_dy
        else:
            div_yield = raw_dy
    elif cached_dy is not None:
        if cached_price is not None and cached_price > 0 and cur_p is not None and cur_p > 0:
            div_yield = cached_dy * (cached_price / cur_p)
        else:
            div_yield = cached_dy

    return {
        "pbr": pbr,
        "bps": bps,
        "per": per,
        "eps": eps,
        "dps": dps,
        "dividend_yield": div_yield,
        "unapplied_split": unapplied_split,
        "latest_split_date": latest_split_date,
    }


def _fetch_yf_info_safe(ticker):
    """Fetch yfinance.Ticker.info with a rate-limit circuit breaker so 429 never breaks cache builds."""
    global _YF_RATE_LIMITED, _YF_CONSECUTIVE_429
    with _YF_LOCK:
        if _YF_RATE_LIMITED:
            return {}
    try:
        info = yf.Ticker(ticker).info or {}
        if info:
            with _YF_LOCK:
                _YF_CONSECUTIVE_429 = 0
        return info
    except Exception as e:
        err_name = type(e).__name__
        err_msg = str(e)
        if "RateLimit" in err_name or "429" in err_msg or "Too Many Requests" in err_msg:
            with _YF_LOCK:
                _YF_CONSECUTIVE_429 += 1
                if _YF_CONSECUTIVE_429 >= 3:
                    _YF_RATE_LIMITED = True
                    print("⚠️ [YF CIRCUIT BREAKER] Yahoo Finance rate-limited; continuing with Kabutan primary + preserved deep financials.", flush=True)
        return {}


def extract_single_fundamental(ticker, ticker_meta=None, existing_entry=None, allow_yf_info=True):
    try:
        prev = existing_entry or {}
        meta = ticker_meta or {}
        kb_ind = {}

        # 🇯🇵 Step 1: For Japanese stocks, fetch Kabutan first (post-split accurate, no Yahoo 429)
        if ticker.endswith(".T"):
            code = ticker.split(".")[0]
            kb_ind = fetch_japanese_stock_indicators_kabutan(code)

        kb_price = safe_float(kb_ind.get("price"))
        kb_pbr = safe_float(kb_ind.get("pbr"))
        kb_per = safe_float(kb_ind.get("per"))
        kb_dy = safe_float(kb_ind.get("dividend_yield"))
        kb_mcap = safe_float(kb_ind.get("market_cap"))

        # Step 2: Consult yfinance.info only if needed (missing deep financials or missing Kabutan core data)
        has_deep_fields = (
            prev.get("op_margin") is not None
            and prev.get("net_income") is not None
            and prev.get("total_cash") is not None
        )
        need_yf = allow_yf_info and (
            (not ticker.endswith(".T"))
            or (kb_price is None)
            or (kb_pbr is None)
            or (not has_deep_fields)
        )
        info = _fetch_yf_info_safe(ticker) if need_yf else {}

        cur_p = kb_price or safe_float(
            info.get("currentPrice")
            or info.get("regularMarketPrice")
            or info.get("previousClose")
        )

        # Initialize from yfinance.info when present, otherwise preserve deep non-price fields from existing cache
        yf_bps = safe_float(info.get("bookValue"))
        yf_pbr = safe_float(info.get("priceToBook"))
        if (yf_pbr is None or yf_pbr <= 0) and cur_p and cur_p > 0 and yf_bps and yf_bps > 0:
            yf_pbr = cur_p / yf_bps
        if (yf_bps is None or yf_bps <= 0) and cur_p and cur_p > 0 and yf_pbr and yf_pbr > 0:
            yf_bps = cur_p / yf_pbr

        trailing_eps = safe_float(info.get("trailingEps"))
        forward_eps = safe_float(info.get("forwardEps"))
        yf_per = safe_float(info.get("trailingPE") or info.get("forwardPE"))
        eps = trailing_eps if trailing_eps is not None else forward_eps

        bps = yf_bps
        pbr = yf_pbr
        per = yf_per
        div_y = None
        dps = None

        if info:
            dr = safe_float(info.get("dividendRate"))
            tdr = safe_float(info.get("trailingAnnualDividendRate"))
            tdy = safe_float(info.get("trailingAnnualDividendYield"))
            if cur_p is not None and cur_p > 0:
                y_dr = (dr / cur_p * 100.0) if (dr is not None and dr > 0) else None
                y_tdr = (tdr / cur_p * 100.0) if (tdr is not None and tdr > 0) else None
                tdy_pct = (tdy * 100.0) if (tdy is not None and tdy > 0) else None

                if y_dr is not None and y_tdr is not None:
                    if (y_dr > 6.0 and y_dr > y_tdr * 1.5) or (dr > tdr * 2.0 and y_dr > 5.0):
                        dps, div_y = tdr, y_tdr
                    else:
                        dps, div_y = dr, y_dr
                elif y_dr is not None:
                    dps, div_y = dr, y_dr
                elif y_tdr is not None:
                    dps, div_y = tdr, y_tdr
                elif tdy_pct is not None:
                    dps, div_y = (tdy_pct / 100.0) * cur_p, tdy_pct
                elif info.get("dividendYield") is not None:
                    raw_dy = safe_float(info.get("dividendYield"))
                    if raw_dy is not None:
                        dy_pct = raw_dy * 100.0 if raw_dy < 0.20 else raw_dy
                        div_y, dps = dy_pct, (dy_pct / 100.0) * cur_p
            elif dr is not None:
                dps = dr
            elif tdr is not None:
                dps = tdr

        # Step 3: Cross-validate PBR/BPS, PER/EPS, Dividend Yield/DPS against Kabutan primary
        if ticker.endswith(".T"):
            if kb_pbr is not None and kb_pbr > 0:
                pbr = kb_pbr
                if cur_p is not None and cur_p > 0:
                    if yf_bps is not None and yf_bps > 0:
                        yf_calc_pbr = cur_p / yf_bps
                        ratio = yf_calc_pbr / kb_pbr
                        bps = yf_bps if (0.75 <= ratio <= 1.33) else (cur_p / kb_pbr)
                    else:
                        bps = cur_p / kb_pbr
            elif yf_pbr is not None and yf_pbr > 0:
                pbr = yf_pbr
                if (bps is None or bps <= 0) and cur_p and cur_p > 0:
                    bps = cur_p / pbr

            if kb_per is not None and kb_per > 0:
                per = kb_per
                if cur_p is not None and cur_p > 0:
                    if eps is not None and eps > 0:
                        ratio = (cur_p / eps) / kb_per
                        if ratio > 1.33 or ratio < 0.75:
                            eps = cur_p / kb_per
                    else:
                        eps = cur_p / kb_per

            if kb_dy is not None and kb_dy >= 0:
                div_y = kb_dy
                if cur_p is not None and cur_p > 0:
                    if kb_dy == 0:
                        dps = 0.0
                    else:
                        kb_dps = (kb_dy / 100.0) * cur_p
                        if dps is None or dps <= 0 or (dps / kb_dps > 1.33 or dps / kb_dps < 0.75):
                            dps = kb_dps

            # Auxiliary fallback to Yahoo Finance JP ONLY if both Kabutan & yfinance lacked PBR
            if pbr is None or pbr <= 0:
                yj_ind = fetch_yahoo_japan_indicators(ticker.split(".")[0])
                if yj_ind:
                    if yj_ind.get("pbr") is not None and yj_ind["pbr"] > 0:
                        pbr = yj_ind["pbr"]
                        if (bps is None or bps <= 0):
                            bps = yj_ind.get("bps") or (cur_p / pbr if (cur_p and cur_p > 0) else None)
                    if (per is None or per <= 0) and yj_ind.get("per") is not None:
                        per = yj_ind["per"]
                        if eps is None and cur_p and per > 0:
                            eps = cur_p / per
                    if div_y is None and yj_ind.get("dividend_yield") is not None:
                        div_y = yj_ind["dividend_yield"]
                    if dps is None and yj_ind.get("dps") is not None:
                        dps = yj_ind["dps"]

        roe = safe_float(info.get("returnOnEquity"))
        if roe is not None and abs(roe) < 1.0:
            roe = roe * 100.0
        if roe is None and pbr is not None and per is not None and per > 0:
            roe = (pbr / per) * 100.0
        if roe is None:
            roe = safe_float(prev.get("roe"))

        op_margin = safe_float(info.get("operatingMargins"))
        if op_margin is not None and abs(op_margin) < 1.0:
            op_margin = op_margin * 100.0
        if op_margin is None:
            op_margin = safe_float(prev.get("op_margin"))

        net_income = safe_float(info.get("netIncome") or info.get("netIncomeToCommon"))
        if net_income is None:
            net_income = safe_float(prev.get("net_income"))

        total_cash = safe_float(info.get("totalCash"))
        if total_cash is None:
            total_cash = safe_float(prev.get("total_cash"))

        total_debt = safe_float(info.get("totalDebt"))
        if total_debt is None:
            total_debt = safe_float(prev.get("total_debt"))

        de_ratio = safe_float(info.get("debtToEquity"))
        if de_ratio is None:
            de_ratio = safe_float(prev.get("debt_to_equity"))

        rev_growth = safe_float(info.get("revenueGrowth"))
        if rev_growth is not None and abs(rev_growth) <= 10.0:
            rev_growth = rev_growth * 100.0
        if rev_growth is None:
            rev_growth = safe_float(prev.get("rev_growth"))

        eps_growth = safe_float(info.get("earningsGrowth") or info.get("earningsQuarterlyGrowth"))
        if eps_growth is not None and abs(eps_growth) <= 10.0:
            eps_growth = eps_growth * 100.0
        if eps_growth is None:
            eps_growth = safe_float(prev.get("eps_growth"))

        if pbr is None and bps is None and eps is None and per is None:
            return None

        jst = datetime.timezone(datetime.timedelta(hours=9))
        today_str = datetime.datetime.now(jst).strftime("%Y-%m-%d")

        last_split_date = _parse_split_date(info.get("lastSplitDate")) or prev.get("last_split_date")
        last_split_factor = _parse_split_factor(info.get("lastSplitFactor")) or prev.get("last_split_factor")
        market_cap = kb_mcap or safe_float(info.get("marketCap")) or safe_float(prev.get("market_cap"))

        return {
            "ticker": ticker,
            "name": meta.get("name") or prev.get("name") or info.get("longName") or info.get("shortName") or ticker,
            "eps": round(eps, 3) if eps is not None else None,
            "bps": round(bps, 3) if bps is not None else None,
            "dps": round(dps, 3) if dps is not None else None,
            "dividend_yield": round(div_y, 2) if div_y is not None else None,
            "per": round(per, 2) if per is not None else None,
            "pbr": round(pbr, 2) if pbr is not None else None,
            "roe": round(roe, 2) if roe is not None else None,
            "op_margin": round(op_margin, 2) if op_margin is not None else None,
            "net_income": net_income,
            "total_cash": total_cash,
            "total_debt": total_debt,
            "debt_to_equity": de_ratio,
            "rev_growth": round(rev_growth, 2) if rev_growth is not None else None,
            "eps_growth": round(eps_growth, 2) if eps_growth is not None else None,
            "sector": meta.get("sector") or prev.get("sector") or info.get("sector", ""),
            "industry": info.get("industry") or prev.get("industry", ""),
            "market_cap": market_cap,
            "cached_price": round(cur_p, 2) if cur_p is not None else None,
            "last_split_date": last_split_date,
            "last_split_factor": round(last_split_factor, 4) if last_split_factor is not None else None,
            "updated_at": today_str,
        }
    except Exception:
        return None


def build_fundamentals_cache(tickers_dict=None, max_workers=10, progress_callback=None, auto_sync=True, allow_yf_info=True):
    global _YF_RATE_LIMITED, _YF_CONSECUTIVE_429
    with _YF_LOCK:
        _YF_RATE_LIMITED = False
        _YF_CONSECUTIVE_429 = 0

    if tickers_dict is None:
        tickers_dict = {}
        if os.path.exists(PRIME_FILE):
            with open(PRIME_FILE, 'r', encoding='utf-8') as f:
                tickers_dict.update(json.load(f))
        if os.path.exists(GROWTH_FILE):
            with open(GROWTH_FILE, 'r', encoding='utf-8') as f:
                tickers_dict.update(json.load(f))

    total = len(tickers_dict)
    print(f"Starting fundamentals cache build for {total} tickers (workers={max_workers}, allow_yf_info={allow_yf_info})...")

    existing_data = {}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                existing_payload = json.load(f)
                existing_data = existing_payload.get('data', {})
        except Exception:
            existing_data = {}

    fresh_data = dict(existing_data)
    completed = 0
    updated_count = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_ticker = {
            executor.submit(
                extract_single_fundamental,
                ticker,
                meta,
                existing_data.get(ticker),
                allow_yf_info,
            ): ticker
            for ticker, meta in tickers_dict.items()
        }
        for future in concurrent.futures.as_completed(future_to_ticker):
            ticker = future_to_ticker[future]
            try:
                res = future.result()
                if res and (res.get('pbr') is not None or res.get('bps') is not None or res.get('eps') is not None):
                    fresh_data[ticker] = res
                    updated_count += 1
            except Exception:
                pass
            completed += 1
            if progress_callback:
                progress_callback(completed, total)
            if completed % 100 == 0 or completed == total:
                print(f"Progress: {completed}/{total} ({completed/total*100:.1f}%) | updated={updated_count}", flush=True)

    jst = datetime.timezone(datetime.timedelta(hours=9))
    now_str = datetime.datetime.now(jst).strftime("%Y-%m-%d %H:%M:%S")
    payload = {
        "metadata": {
            "last_updated": now_str,
            "total_tickers": len(fresh_data),
            "updated_count": updated_count,
            "version": "2.0"
        },
        "data": fresh_data
    }

    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Saved {len(fresh_data)} ticker snapshots ({updated_count} freshly updated) to {CACHE_FILE} at {now_str}!")

    # Auto-sync to Render only when invoked locally outside GitHub Actions
    if auto_sync and os.environ.get("GITHUB_ACTIONS") != "true":
        try:
            from cache_sync import sync_cache_to_render
            sync_cache_to_render(
                files=["tse_fundamentals_cache.json"],
                commit_msg=f"Auto-sync fundamentals cache to Render ({now_str})"
            )
        except Exception as e:
            print(f"ℹ️ Render sync skipped: {e}")

    return payload


if __name__ == "__main__":
    build_fundamentals_cache()
