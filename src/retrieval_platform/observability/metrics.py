"""In-process metrics registry with Prometheus text exposition (GET /metrics).

Kept dependency-free on purpose; swap for prometheus_client or OpenTelemetry in
a multi-process deployment."""
from __future__ import annotations

import threading
from collections import defaultdict

BUCKETS_MS = (1, 2.5, 5, 10, 25, 50, 100, 250, 500, 1000, 2500)


class _Histogram:
    def __init__(self):
        self.counts = [0] * (len(BUCKETS_MS) + 1)
        self.sum = 0.0
        self.n = 0

    def observe(self, v: float) -> None:
        self.sum += v
        self.n += 1
        for i, b in enumerate(BUCKETS_MS):
            if v <= b:
                self.counts[i] += 1
                return
        self.counts[-1] += 1


class Registry:
    def __init__(self):
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        self.counters: dict[tuple, float] = defaultdict(float)
        self.hists: dict[tuple, _Histogram] = defaultdict(_Histogram)
        self.gauges: dict[tuple, float] = {}

    def inc(self, name: str, labels: tuple = (), v: float = 1.0) -> None:
        with self._lock:
            self.counters[(name, labels)] += v

    def set(self, name: str, v: float, labels: tuple = ()) -> None:
        with self._lock:
            self.gauges[(name, labels)] = v

    def observe(self, name: str, v: float, labels: tuple = ()) -> None:
        with self._lock:
            self.hists[(name, labels)].observe(v)

    def observe_request(self, method: str, total_ms: float, stages: dict[str, float], n_results: int,
                        n_candidates: int) -> None:
        self.inc("tkr_retrieval_requests_total", (("method", method),))
        if n_results == 0:
            self.inc("tkr_retrieval_empty_results_total", (("method", method),))
        self.observe("tkr_retrieval_latency_ms", total_ms, (("stage", "total"),))
        for s, v in stages.items():
            self.observe("tkr_retrieval_latency_ms", v, (("stage", s),))
        self.observe("tkr_retrieval_candidates", n_candidates)

    @staticmethod
    def _fmt(labels: tuple, extra: tuple = ()) -> str:
        items = list(labels) + list(extra)
        return "{" + ",".join(f'{k}="{v}"' for k, v in items) + "}" if items else ""

    def exposition(self) -> str:
        lines = []
        with self._lock:
            for (name, labels), v in sorted(self.counters.items()):
                lines.append(f"{name}{self._fmt(labels)} {v}")
            for (name, labels), v in sorted(self.gauges.items()):
                lines.append(f"{name}{self._fmt(labels)} {v}")
            for (name, labels), h in sorted(self.hists.items(), key=lambda kv: kv[0]):
                cum = 0
                for b, c in zip(list(BUCKETS_MS) + ["+Inf"], h.counts):
                    cum += c
                    lines.append(f"{name}_bucket{self._fmt(labels, (('le', b),))} {cum}")
                lines.append(f"{name}_sum{self._fmt(labels)} {h.sum}")
                lines.append(f"{name}_count{self._fmt(labels)} {h.n}")
        return "\n".join(lines) + "\n"


REGISTRY = Registry()
