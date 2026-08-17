import time
import requests
from requests.adapters import HTTPAdapter

class TimeoutHTTPAdapter(HTTPAdapter):
    def __init__(self, *args, **kwargs):
        self.timeout = kwargs.pop("timeout", 1.5)  # Strict 1.5 seconds timeout
        super().__init__(*args, **kwargs)

    def send(self, request, **kwargs):
        kwargs["timeout"] = self.timeout
        return super().send(request, **kwargs)

class CircuitBreaker:
    _last_failure_time = 0
    _cooldown_period = 300  # 5 minutes cooldown before retrying yfinance queries

    @classmethod
    def is_tripped(cls):
        if cls._last_failure_time == 0:
            return False
        if time.time() - cls._last_failure_time < cls._cooldown_period:
            return True
        return False

    @classmethod
    def record_failure(cls):
        cls._last_failure_time = time.time()
        print(f"yfinance Circuit Breaker TRIPPED at {cls._last_failure_time}. Cooldown: {cls._cooldown_period}s.")

    @classmethod
    def get_session(cls):
        """
        Creates a requests session with strict HTTP timeouts configured.
        """
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        })
        adapter = TimeoutHTTPAdapter(timeout=1.5)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session
