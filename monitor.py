# -*- coding: utf-8 -*-
"""
Polymarket 概率追踪 - 主循环模块
支持两种运行模式：
  1. 定时循环模式（python monitor.py --daemon）
  2. Crontab 触发模式（python monitor.py --once）
"""
import argparse
import logging
import time
from datetime import datetime

from tracker import print_summary, track_all

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s',
)
logger = logging.getLogger(__name__)


def run_once():
    results = track_all()
    print_summary(results)
    return results


def run_daemon(interval_seconds: int = 3600):
    """
    守护进程模式：每隔 interval_seconds 运行一次
    首次立即执行，然后按间隔循环
    """
    logger.info(f"启动 Polymarket 追踪守护进程，间隔 {interval_seconds}s")
    next_run = time.time()
    while True:
        now = time.time()
        if now >= next_run:
            logger.info(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始追踪...")
            try:
                results = track_all()
                print_summary(results)
            except Exception as e:
                logger.error(f"追踪异常: {e}")
            next_run = time.time() + interval_seconds
        else:
            sleep_time = next_run - now
            logger.debug(f"下次运行: {int(sleep_time)}s 后")
        time.sleep(10)  # 每10秒检查一次


def main():
    parser = argparse.ArgumentParser(description='Polymarket 概率追踪器')
    parser.add_argument('--daemon', action='store_true',
                        help='守护进程模式（每小时运行一次）')
    parser.add_argument('--interval', type=int, default=3600,
                        help='守护进程运行间隔（秒，默认3600）')
    parser.add_argument('--once', action='store_true',
                        help='单次运行（默认）')
    args = parser.parse_args()

    if args.daemon:
        run_daemon(args.interval)
    else:
        # 默认单次运行
        run_once()


if __name__ == '__main__':
    main()
