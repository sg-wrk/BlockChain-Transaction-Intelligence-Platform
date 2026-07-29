from typing import Any, Dict, Optional

from app.config import settings


class NarrativeCache:
    def __init__(self) -> None:
        self._memory: Dict[str, Dict[str, Any]] = {}
        self._redis_client = None
        self._redis_enabled = False

        redis_url = settings.redis_url
        if not redis_url:
            return

        try:
            import redis  # type: ignore

            client = redis.from_url(redis_url, decode_responses=True)
            client.ping()
            self._redis_client = client
            self._redis_enabled = True
        except Exception:
            self._redis_client = None
            self._redis_enabled = False

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        if self._redis_enabled and self._redis_client is not None:
            raw = self._redis_client.get(key)
            if raw:
                import json

                return json.loads(raw)
            return None

        return self._memory.get(key)

    def set(self, key: str, value: Dict[str, Any], ttl_seconds: int) -> None:
        if self._redis_enabled and self._redis_client is not None:
            import json

            self._redis_client.setex(key, ttl_seconds, json.dumps(value))
            return

        self._memory[key] = value
