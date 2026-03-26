# Polymarket Tracker

Polymarket 事件概率追踪器，监控地缘政治、金融市场等重大事件预测市场的概率变化。

## 功能

- 每小时自动抓取 Polymarket 指定事件的概率和成交量
- 记录历史数据到 CSV 文件
- 概率大幅变化时发送飞书通知
- 支持任意事件的灵活配置

## 配置

编辑 `config.py` 中的 `TRACKED_EVENTS` 列表添加新事件：

```python
TRACKED_EVENTS = [
    {
        "id": "iran_regime_fall",
        "name": "伊朗政权垮台 2026底",
        "slug": "will-the-iranian-regime-fall-by-the-end-of-2026",
        "keywords": ["iranian regime fall"],
    },
]
```

## 运行

```bash
pip install -r requirements.txt
python tracker.py
```

## 自动运行

设置 cron 定时任务（每小时运行）：

```bash
0 * * * * cd /path/to/polymarket_trader && python3 tracker.py >> logs/tracker_$(date +\%Y\%m\%d).log 2>&1
```
