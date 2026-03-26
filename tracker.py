# -*- coding: utf-8 -*-
"""
Polymarket 概率追踪器核心模块
每小时抓取、记录、对比历史数据
"""
import csv
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import hmac
import hashlib
import base64

import requests

from config import (
    ALERT_THRESHOLD,
    FEISHU_SIGNING_KEY,
    FEISHU_WEBHOOK_URL,
    HISTORY_DIR,
    TRACKED_EVENTS,
)
from polymarket_api import fetch_track_info

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 飞书告警
# ---------------------------------------------------------------------------

def _generate_sign(timestamp: str, secret: str) -> str:
    string_to_sign = f"{timestamp}\n{secret}"
    return base64.b64encode(
        hmac.new(string_to_sign.encode('utf-8'), b'', hashlib.sha256).digest()
    ).decode('utf-8')


def _sign_payload(payload: dict) -> dict:
    ts = str(int(time.time()))
    sign = _generate_sign(ts, FEISHU_SIGNING_KEY)
    payload['timestamp'] = ts
    payload['sign'] = sign
    return payload


def send_feishu_alert(event_name: str, old_prob: float, new_prob: float,
                       volume: float, extra: str = "") -> bool:
    """概率大幅变化时推送飞书"""
    change = new_prob - old_prob
    direction = "📈 暴涨" if change > 0 else "📉 暴跌"
    emoji_alert = "🚨" if abs(change) >= 10 else "⚠️"

    msg = {
        "msg_type": "text",
        "content": {
            "text": (
                f"{emoji_alert} Polymarket 概率告警\n"
                f"事件: {event_name}\n"
                f"{direction}: {old_prob:.1f}% → {new_prob:.1f}%\n"
                f"变化: {change:+.1f}%\n"
                f"Volume: ${volume:,.0f}\n"
                + (f"备注: {extra}" if extra else "")
            )
        }
    }

    try:
        payload = _sign_payload(msg)
        r = requests.post(
            FEISHU_WEBHOOK_URL,
            json=payload,
            timeout=10,
            proxies={'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
        )
        result = r.json()
        ok = result.get('code') == 0 or result.get('StatusCode') == 0
        if ok:
            logger.info(f"飞书告警发送成功: {event_name} {old_prob:.1f}%→{new_prob:.1f}%")
        else:
            logger.error(f"飞书告警失败: {result}")
        return ok
    except Exception as e:
        logger.error(f"飞书告警异常: {e}")
        return False


# ---------------------------------------------------------------------------
# CSV 读写
# ---------------------------------------------------------------------------

def _slug_to_filename(slug: str) -> str:
    """slug 转成安全的文件名"""
    return slug.replace(' ', '_').replace('/', '_')[:80]


def _ensure_history_dir() -> Path:
    p = Path(HISTORY_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _get_csv_path(event_id: str, date: str) -> Path:
    """按日期分文件的 CSV 路径"""
    return _ensure_history_dir() / f"{date}_{event_id}.csv"


CSV_COLUMNS = ['timestamp', 'event_id', 'event_name', 'yes_prob', 'volume']


def read_last_record(event_id: str) -> Optional[Dict[str, Any]]:
    """读取某事件最近一条记录"""
    today = datetime.now().strftime('%Y-%m-%d')
    yesterday = (datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                 .timestamp() - 86400)
    dates = [today, datetime.fromtimestamp(yesterday).strftime('%Y-%m-%d')]

    for date in dates:
        p = _get_csv_path(event_id, date)
        if not p.exists():
            continue
        try:
            with p.open(newline='', encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            if rows:
                return rows[-1]  # 最后一行是最新的
        except Exception as e:
            logger.warning(f"读取历史记录失败 {p}: {e}")
    return None


def write_record(event_id: str, event_name: str, yes_prob: float, volume: float) -> None:
    """追加一条记录到当天的 CSV"""
    now = datetime.now()
    date_str = now.strftime('%Y-%m-%d')
    timestamp_str = now.strftime('%Y-%m-%d %H:%M:%S')

    p = _get_csv_path(event_id, date_str)
    file_exists = p.exists()

    with p.open('a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            'timestamp': timestamp_str,
            'event_id': event_id,
            'event_name': event_name,
            'yes_prob': f'{yes_prob:.2f}',
            'volume': f'{volume:.0f}',
        })

    logger.info(f"写入记录: {event_name} Yes={yes_prob:.2f}% Vol=${volume:,.0f}")


# ---------------------------------------------------------------------------
# 核心追踪逻辑
# ---------------------------------------------------------------------------

def track_all() -> List[Dict[str, Any]]:
    """
    抓取所有追踪事件，写入记录，检测告警
    返回本次追踪结果列表
    """
    results = []

    for cfg in TRACKED_EVENTS:
        event_id = cfg['id']
        event_name = cfg['name']

        info = fetch_track_info(cfg)
        if info is None:
            logger.warning(f"跳过（获取失败）: {event_name}")
            results.append({
                'event_id': event_id,
                'event_name': event_name,
                'success': False,
                'error': 'market not found',
            })
            continue

        yes_prob = info['yes_prob']
        volume = info['volume']

        if yes_prob is None:
            logger.warning(f"跳过（无概率）: {event_name}")
            results.append({
                'event_id': event_id,
                'event_name': event_name,
                'success': False,
                'error': 'no probability',
            })
            continue

        # 写入记录
        write_record(event_id, event_name, yes_prob, volume)

        # 读取上一条做对比
        last = read_last_record(event_id)
        alerted = False
        if last:
            try:
                old_prob = float(last['yes_prob'])
                change = yes_prob - old_prob
                if abs(change) >= ALERT_THRESHOLD:
                    logger.info(f"触发告警: {event_name} {old_prob:.2f}→{yes_prob:.2f} (变化{change:+.2f})")
                    send_feishu_alert(event_name, old_prob, yes_prob, volume,
                                      extra=f"单次变化 {change:+.2f}%")
                    alerted = True
            except Exception as e:
                logger.warning(f"对比历史失败: {e}")

        results.append({
            'event_id': event_id,
            'event_name': event_name,
            'success': True,
            'yes_prob': yes_prob,
            'volume': volume,
            'alerted': alerted,
            'slug': info.get('slug', ''),
            'end_date': info.get('end_date', ''),
        })

    return results


def print_summary(results: List[Dict[str, Any]]) -> None:
    print(f"\n{'='*60}")
    print(f" Polymarket 追踪报告  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")
    for r in results:
        if r['success']:
            flag = " 🚨 告警" if r.get('alerted') else ""
            print(f"  {r['event_name']}: {r['yes_prob']:.2f}%  Vol=${r['volume']:,.0f}{flag}")
        else:
            print(f"  {r['event_name']}: [失败] {r.get('error', '')}")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(message)s',
    )
    results = track_all()
    print_summary(results)
