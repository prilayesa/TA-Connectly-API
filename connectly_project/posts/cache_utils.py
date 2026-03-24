"""Feed list caching: version counter invalidates all feed keys on any feed-affecting write."""
import hashlib
import json

from django.core.cache import cache

FEED_CACHE_VERSION_KEY = "feed_cache_version"
FEED_CACHE_TTL = 120  # seconds


def bump_feed_cache_version():
    """Increment global feed version so all composite feed keys miss after mutations."""
    try:
        cache.incr(FEED_CACHE_VERSION_KEY)
    except ValueError:
        cache.set(FEED_CACHE_VERSION_KEY, 1, timeout=None)


def get_feed_cache_version():
    v = cache.get(FEED_CACHE_VERSION_KEY)
    if v is None:
        cache.set(FEED_CACHE_VERSION_KEY, 1, timeout=None)
        return 1
    return int(v)


def build_feed_cache_key(request):
    """Stable key: version + user scope (privacy) + normalized query string."""
    v = get_feed_cache_version()
    uid = request.user.pk if request.user.is_authenticated else "anon"
    # Stable ordering of query params
    pairs = sorted(request.query_params.items())
    raw = json.dumps(pairs, separators=(",", ":"))
    h = hashlib.sha256(raw.encode()).hexdigest()[:32]
    return f"feed:v{v}:u{uid}:q{h}"
