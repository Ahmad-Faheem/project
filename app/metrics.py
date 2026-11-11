"""
Prometheus metrics.

Prometheus "scrapes" (pulls) the /metrics endpoint every few seconds and stores
the numbers as time series. Grafana then charts them. These counters let us SEE
the system: how many redirects, cache hit ratio, how many rate-limit blocks.

Metric types used here:
  - Counter: only goes up (total events). Rate is computed in Prometheus.
"""
from prometheus_client import Counter

REDIRECTS = Counter("tracelink_redirects_total", "Total redirects served")
CACHE_HITS = Counter("tracelink_cache_hits_total", "Redirect cache hits")
CACHE_MISSES = Counter("tracelink_cache_misses_total", "Redirect cache misses")
LINKS_CREATED = Counter("tracelink_links_created_total", "Short links created")
RATE_LIMITED = Counter("tracelink_rate_limited_total", "Requests rejected by rate limiter")
