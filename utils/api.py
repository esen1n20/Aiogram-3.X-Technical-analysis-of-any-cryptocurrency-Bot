import time
import requests
from typing import Dict, Tuple, Optional

_sym2id: Dict[str, str] = {}
_id2sym: Dict[str, str] = {}
_name2id: Dict[str, str] = {}
_cache_ts: float = 0.0
_TTL_SECONDS = 60 * 60  # 1 час

def _fetch_markets_page(page: int) -> Optional[list]:
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 250,
        "page": page,
        "sparkline": False,
    }
    r = requests.get(url, params=params, timeout=20)
    if r.status_code != 200:
        return None
    return r.json()

def _fetch_full_list() -> Optional[list]:
    url = "https://api.coingecko.com/api/v3/coins/list"
    r = requests.get(url, timeout=25)
    if r.status_code != 200:
        return None
    return r.json()

def _refresh_cache(force: bool = False) -> None:
    global _sym2id, _id2sym, _name2id, _cache_ts
    if not force and (time.time() - _cache_ts) < _TTL_SECONDS and _sym2id:
        return

    sym2id: Dict[str, str] = {}
    id2sym: Dict[str, str] = {}
    name2id: Dict[str, str] = {}

    ok = 0
    for page in (1, 2):
        data = _fetch_markets_page(page)
        if not data:
            continue
        ok += 1
        for coin in data:
            sym = str(coin.get("symbol", "")).lower()
            cid = str(coin.get("id", ""))
            name = str(coin.get("name", "")).lower()
            if sym and cid:
                sym2id.setdefault(sym, cid)
                id2sym.setdefault(cid, sym.upper())
            if name and cid:
                name2id.setdefault(name, cid)

    if not sym2id or ok == 0:
        data = _fetch_full_list() or []
        for coin in data:
            sym = str(coin.get("symbol", "")).lower()
            cid = str(coin.get("id", ""))
            name = str(coin.get("name", "")).lower()
            if sym and cid:
                sym2id.setdefault(sym, cid)
                id2sym.setdefault(cid, sym.upper())
            if name and cid:
                name2id.setdefault(name, cid)

    if sym2id:
        _sym2id, _id2sym, _name2id = sym2id, id2sym, name2id
        _cache_ts = time.time()

def get_maps_cached() -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:
    _refresh_cache(False)
    return _sym2id, _id2sym, _name2id

def resolve_user_asset(text: str) -> Optional[str]:
    if not text:
        return None
    t = text.strip().lower()
    if "/" in t:
        t = t.split("/")[0]
    sym2id, _, name2id = get_maps_cached()
    if t in sym2id.values():
        return t
    if t in sym2id:
        return sym2id[t]
    if t in name2id:
        return name2id[t]
    return None

def get_crypto_price(coin_id: str) -> Optional[float]:
    if not coin_id:
        return None
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
    r = requests.get(url, timeout=20)
    if r.status_code != 200:
        return None
    data = r.json()
    try:
        return float(data[coin_id]["usd"])
    except Exception:
        return None
