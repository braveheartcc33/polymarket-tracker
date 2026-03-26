# -*- coding: utf-8 -*-
"""
Polymarket Tracker - 配置文件
追踪的事件列表，按需增减
"""

# 飞书 Webhook（用于概率大幅变化时告警）
FEISHU_WEBHOOK_URL = "https://open.feishu.cn/open-apis/bot/v2/hook/b001cf93-2f59-4289-8240-567c276e4144"
FEISHU_SIGNING_KEY = "Bwo5lC6e8X1EnNP3eBPaDh"

# 代理
PROXY = {
    'http': 'http://127.0.0.1:7890',
    'https': 'http://127.0.0.1:7890',
}

# Polymarket API
GAMMA_API = 'https://gamma-api.polymarket.com'

# 追踪的事件列表
#   - id: 唯一标识（用于文件名）
#   - name: 中文显示名
#   - slug: Polymarket market slug（精确匹配查询）
#   - keywords: 兜底搜索关键词（slug查不到时用）
TRACKED_EVENTS = [
    {
        "id": "iran_regime_fall",
        "name": "伊朗政权垮台 2026底",
        "slug": "will-the-iranian-regime-fall-by-the-end-of-2026",
        "keywords": ["iranian regime fall"],
    },
    {
        "id": "us_invade_iran_2027",
        "name": "美国入侵伊朗 2027底",
        "slug": "will-the-us-invade-iran-before-2027",
        "keywords": ["us invade iran"],
    },
    {
        "id": "us_iran_nuclear_deal",
        "name": "美伊核协议 2027底",
        "slug": "us-iran-nuclear-deal-before-2027",
        "keywords": ["us iran nuclear deal"],
    },
    {
        "id": "iran_nuke",
        "name": "伊朗拥核 2027",
        "slug": "iran-nuke-before-2027",
        "keywords": ["iran nuke"],
    },
    {
        "id": "iran_nuclear_test",
        "name": "伊朗核试验 2027",
        "slug": "iran-nuclear-test-before-2027",
        "keywords": ["iran nuclear test"],
    },
    {
        "id": "iran_npt_withdraw",
        "name": "伊朗退出NPT 2027",
        "slug": "will-iran-withdraw-from-the-npt-before-2027",
        "keywords": ["iran npt"],
    },
]

# 告警阈值：概率单次变化超过此值时推送飞书
ALERT_THRESHOLD = 5.0  # 单位：%

# 数据存储目录
HISTORY_DIR = "history"
