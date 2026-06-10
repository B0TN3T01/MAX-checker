# ================================================================
#  MAX CHECKER — config.py
#  Заполни TOKEN и DEVICE_ID перед запуском
#
#  Как получить:
#  1. Открой web.max.ru, войди в свой аккаунт
#  2. Нажми F12 -> Приложение -> Локальное хранилище -> web.max.ru
#  3. Найди __oneme_auth  -> скопируй значение "token"
#  4. Найди __oneme_device_id -> скопируй значение
# ================================================================

TOKEN     = "An_Sx6HQ9HDiBpkDfs_vX92Ux8yE1JBqvd-b4fjh41nokv00avs2MnNNhWL67gA9TMJsa9BshM1cubldA-m_SzzVlIaiGRG71z8f2WVLXNPfytNUocclaUMIUsmDEB59_IxG-TFYKd8gh-9_2yroTn1xzaFnkOeXjZNE-J5bSNNtJrdYLtMvdVxwD1Pj8Z3cke4SZoouTy_GMSpQJAGs6HLYvUCbCbTM1xGZiiPmdKMoy3kIJD-5_YXxw6CuJJ-Cl3hk_zizPKTXz33duWugVaeak9g9LOYux2_RQVQGXrzOeQkvvVbgidQaHXkQuts8jBIp9VbCKsj3gzDv9wZIU4Xy1Q8X6eWbxWluUS1fEJ9vfTQM-b910W9z-Zwk7-bAQkNEHVB4YPYekvRl1aLoWhzQwYVfk1GQkZGcwddjcgTR2RhIxkpSeGR34wCTn_m_l8oLg5ZqzBdnS6f1h9E8OqA7mFmHRlCJiAg-HiPQ6EyjMXXGBIzzx2P3-fhFmrhdAToGPqANRM9-w5oWr4RmMKLkl9xsd8LmwDeQlLZ0IDHNdam00xbGl8Uu_Xj2M7sgTk6P7dKTQU9wZbnDqSg2k_Uo3gqil9mJn6phQUeCtjGolyYTAVpyyqB9rYw6tk_ThCJfoAn_W6lHDuv2YgLDx06hesNzAb99FCjEj9wxtcHedwY0n2nr1YgxxNyViAhb8OxFm6g"   # <-- вставь сюда token из __oneme_auth
DEVICE_ID = "9774ba38-0f84-4f7a-974a-ab7111c3d481"   # <-- вставь сюда __oneme_device_id

# ── WebSocket ────────────────────────────────────────────────────
WS_URL = "wss://ws-api.oneme.ru/websocket"
HEADER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML like Gecko) "
    "Chrome/149.0.0.0 Safari/537.36"
)

# ── Таймауты (секунды) ───────────────────────────────────────────
WS_CONNECT_TIMEOUT = 15
WS_RECV_TIMEOUT    = 30

# ── Прокси ───────────────────────────────────────────────────────
# Файл со списком прокси, по одному на строку: ip:port:login:password
PROXY_FILE = "proxies.txt"

# Задержка между запросами — не снижай ниже 1.0
REQUEST_DELAY = 1.2

# ── Отладка ──────────────────────────────────────────────────────
MAX_WS_DEBUG = False
WS_DEBUG_LOG = "ws_debug.log"
