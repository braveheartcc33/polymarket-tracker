# -*- coding: utf-8 -*-
"""
Polymarket API 封装
"""
import json
import logging
from typing import Any, Dict, List, Optional

import requests

from config import GAMMA_API, PROXY

logger = logging.getLogger(__name__)

session = requests.Session()
session.proxies.update(PROXY)


def fetch_json(url: str) -> Any:
    r = session.get(url, timeout=15)
    r.raise_for_status()
    return r.json()


def parse_price(prices_str: str) -> List[float]:
    """把 ['0.45','0.55'] 转成 [45.0, 55.0]（百分比）"""
    try:
        prices = json.loads(prices_str)
        return [float(p) * 100 for p in prices]
    except Exception:
        return []


def parse_outcomes(outcomes_str: str) -> List[str]:
    try:
        return json.loads(outcomes_str)
    except Exception:
        return []


def _public_search(query: str, limit: int = 20) -> List[Dict]:
    """用 public-search 接口搜索，返回匹配的市场列表"""
    url = f"{GAMMA_API}/public-search?q={requests.utils.quote(query)}&limit={limit}"
    data = fetch_json(url)
    events = data.get('events', [])

    markets = []
    for ev in events:
        for m in ev.get('markets', []):
            markets.append(m)
    return markets


def get_market_by_slug(slug: str) -> Optional[Dict]:
    """
    通过 market slug 精确获取市场。
    先用 /markets?slug= 直接查；若为空则用 public-search 兜底。
    """
    # 尝试直接查
    url = f"{GAMMA_API}/markets?slug={requests.utils.quote(slug)}"
    try:
        markets = fetch_json(url)
        if markets:
            return markets[0]
    except Exception as e:
        logger.debug(f"/markets?slug= failed for {slug}: {e}")

    # 兜底：遍历 public-search 结果匹配 slug
    # 截取 slug 前半段做搜索词（去掉末尾的随机数字后缀）
    base_query = slug.rsplit('-', 1)[0] if slug else slug
    try:
        candidates = _public_search(base_query, limit=30)
        for m in candidates:
            if m.get('slug') == slug and m.get('active') and not m.get('closed'):
                return m
    except Exception as e:
        logger.debug(f"public-search fallback failed: {e}")

    return None


def search_by_keywords(keywords: List[str]) -> Optional[Dict]:
    """
    通过关键词列表搜索，返回第一个活跃、高交易量的市场。
    """
    for kw in keywords:
        try:
            candidates = _public_search(kw, limit=20)
            for m in candidates:
                if m.get('active') and not m.get('closed') and (m.get('volumeNum', 0) or 0) > 0:
                    return m
        except Exception:
            pass
    return None


def get_market_info(market: Dict) -> Dict:
    """
    从市场 dict 中提取关键信息，返回结构化 dict
    """
    outcomes = parse_outcomes(market.get('outcomes', '[]'))
    prices = parse_price(market.get('outcomePrices', '[]'))

    # Polymarket Yes 通常是第一个 outcome
    yes_prob = prices[0] if prices else None
    no_prob = prices[1] if len(prices) > 1 else None

    volume = market.get('volumeNum', 0)
    if volume == 0:
        try:
            volume = float(market.get('volume', 0))
        except Exception:
            volume = 0

    liquidity = market.get('liquidity', 0)
    try:
        liquidity = float(liquidity)
    except Exception:
        liquidity = 0

    return {
        'slug': market.get('slug', ''),
        'question': market.get('question', ''),
        'outcomes': outcomes,
        'yes_prob': yes_prob,
        'no_prob': no_prob,
        'prices': prices,
        'volume': volume,
        'liquidity': liquidity,
        'active': market.get('active', True),
        'closed': market.get('closed', False),
        'end_date': market.get('endDate', ''),
        'raw': market,
    }


def fetch_track_info(event_config: Dict) -> Optional[Dict]:
    """
    根据 config 中的 slug 或 keywords 获取市场信息
    """
    slug = event_config.get('slug', '')
    keywords = event_config.get('keywords', [])

    market = None

    if slug:
        market = get_market_by_slug(slug)

    if not market and keywords:
        market = search_by_keywords(keywords)

    if not market:
        logger.warning(f"找不到市场: {event_config.get('name')} (slug={slug})")
        return None

    return get_market_info(market)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)

    # 测试美伊停火 slugs
    test_slugs = [
        "us-x-iran-ceasefire-by-march-31",
        "us-x-iran-ceasefire-by-april-30-194",
        "us-x-iran-ceasefire-by-june-30-752",
        "us-forces-enter-iran-by-march-31-222-191-243-517-878-439-519",
        "us-forces-enter-iran-by-april-30-899",
    ]

    for slug in test_slugs:
        m = get_market_by_slug(slug)
        if m:
            info = get_market_info(m)
            print(f"✅ {slug}: Yes={info['yes_prob']:.2f}% Vol=${info['volume']:,.0f}")
            print(f"   Q: {info['question']}")
        else:
            print(f"❌ {slug}: not found")
