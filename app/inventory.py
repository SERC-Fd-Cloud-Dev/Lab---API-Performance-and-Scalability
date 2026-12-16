"""The cache is expendable. Only disposable stock records use these keys."""
import json

TTL = 120


class CacheUnavailable(Exception):
    """A timeout or connection failure. The database remains authoritative."""


def lookup(item_id, read_stock, cache=None):
    key = f"kit13:item:{item_id}"
    path = "off"
    if cache is not None:
        try:
            data = cache.get(key)
            if data is not None:
                return json.loads(data), "hit"
            path = "miss"
        except CacheUnavailable:
            path = "fallback"
    item = read_stock(item_id)
    if item is not None and path == "miss":
        try:
            cache.put(key, json.dumps(item), TTL)
        except CacheUnavailable:
            path = "fill-error"
    return item, path
