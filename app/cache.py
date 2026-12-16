"""Translate Redis client errors into the single failure the lookup understands."""
import redis
from redis.retry import Retry
from redis.backoff import NoBackoff

from app.inventory import CacheUnavailable

store = redis.Redis(host="cache", socket_connect_timeout=0.15, socket_timeout=0.15,
                    retry=Retry(NoBackoff(), 0))


class SharedCache:
    def get(self, key):
        try:
            return store.get(key)
        except redis.exceptions.RedisError as exc:
            raise CacheUnavailable from exc

    def put(self, key, value, ttl):
        try:
            store.setex(key, ttl, value)
        except redis.exceptions.RedisError as exc:
            raise CacheUnavailable from exc
