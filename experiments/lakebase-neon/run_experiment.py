"""Measure how Neon's image_creation_threshold changes GetPage reconstruction work.

For each threshold, create a fresh tenant, load pgbench data, run a skewed
(Zipfian) update workload, let compaction settle, restart the compute to empty
its caches, and then run read-only workloads. Pageserver metrics are scraped
before and after each read phase and diffed.

Run after `neon_local start`:  NEON_DIR=/path/to/neon python3 run_experiment.py
"""
from __future__ import annotations

import csv
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEON = Path(os.environ.get("NEON_DIR", HERE / "neon")).resolve()  # a built neondatabase/neon checkout
NEON_LOCAL = NEON / "target/release/neon_local"
PGBIN = NEON / "pg_install/v17/bin"
METRICS_URL = "http://127.0.0.1:9898/metrics"

THRESHOLDS = [int(x) for x in os.environ.get("THRESHOLDS", "1,3,10,1000").split(",")]  # 3 is the default; 1000 effectively disables new images
SCALE = int(os.environ.get("SCALE", 10))         # pgbench scale: 1,000,000 accounts
UPDATES = int(os.environ.get("UPDATES", 200_000))  # transactions in the write phase
READS = int(os.environ.get("READS", 20_000))       # transactions in each read phase
OUT = HERE / os.environ.get("OUT", "results.csv")
TENANT_CONFIG = {
    "checkpoint_distance": 8 * 1024 * 1024,  # flush small L0 delta layers often
    "checkpoint_timeout": "30s",             # flush the last in-memory layer soon after writes stop
    "compaction_period": "5s",
    "gc_period": "0s",                       # keep all history, so storage reflects every layer
    "image_layer_creation_check_threshold": 1,
}

WRITE_SQL = """\\set aid random_zipfian(1, 100000 * :scale, 1.1)
UPDATE pgbench_accounts SET abalance = abalance + 1 WHERE aid = :aid;
"""
READ_SQL = {
    "uniform": """\\set aid random(1, 100000 * :scale)
SELECT abalance FROM pgbench_accounts WHERE aid = :aid;
""",
    "zipf": """\\set aid random_zipfian(1, 100000 * :scale, 1.1)
SELECT abalance FROM pgbench_accounts WHERE aid = :aid;
""",
}


def sh(*args: str, **kw) -> str:
    result = subprocess.run(args, cwd=NEON, capture_output=True, text=True, **kw)
    if result.returncode != 0:
        sys.exit(f"command failed: {' '.join(args)}\n{result.stdout}\n{result.stderr}")
    return result.stdout


def neon_local(*args: str) -> str:
    return sh(str(NEON_LOCAL), *args)


def scrape() -> dict[str, list[tuple[dict, float]]]:
    text = urllib.request.urlopen(METRICS_URL, timeout=10).read().decode()
    metrics: dict[str, list[tuple[dict, float]]] = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        m = re.match(r'([a-zA-Z_:][\w:]*)(?:\{(.*)\})? (\S+)$', line)
        if not m:
            continue
        name, labels, value = m.groups()
        label_map = dict(re.findall(r'(\w+)="([^"]*)"', labels or ""))
        metrics.setdefault(name, []).append((label_map, float(value)))
    return metrics


def histogram(metrics, name: str, **match) -> dict[float, float]:
    """Cumulative bucket counts {le: count} for samples matching the labels."""
    buckets: dict[float, float] = {}
    for labels, value in metrics.get(f"{name}_bucket", []):
        if all(labels.get(k) == v for k, v in match.items()):
            le = float("inf") if labels["le"] == "+Inf" else float(labels["le"])
            buckets[le] = buckets.get(le, 0) + value
    return buckets


def diff(after: dict[float, float], before: dict[float, float]) -> dict[float, float]:
    return {le: after[le] - before.get(le, 0) for le in after}


def quantile(buckets: dict[float, float], q: float) -> float | None:
    """Upper bound of the bucket that contains quantile q."""
    total = buckets.get(float("inf"), 0)
    if total == 0:
        return None
    for le in sorted(buckets):
        if buckets[le] >= q * total:
            return le
    return None


def summary(buckets: dict[float, float], sum_value: float) -> dict:
    total = buckets.get(float("inf"), 0)
    return {
        "count": int(total),
        "mean": round(sum_value / total, 3) if total else None,
        "p50": quantile(buckets, 0.50),
        "p90": quantile(buckets, 0.90),
        "p99": quantile(buckets, 0.99),
    }


def gauge(metrics, name: str, **match) -> float:
    return sum(v for labels, v in metrics.get(name, []) if all(labels.get(k) == val for k, val in match.items()))


def pgbench(port: int, *args: str) -> str:
    return sh(str(PGBIN / "pgbench"), "-h", "127.0.0.1", "-p", str(port), "-U", "cloud_admin", *args, "postgres")


def wait_for_compaction(tenant: str, quiet: int = 120, limit: int = 1200) -> None:
    """Wait until background flush/compaction stops changing the tenant's layers.

    Leftover L0 layers below compaction_threshold are expected and kept, as in production.
    """
    start, last, stable_since = time.time(), None, time.time()
    while time.time() - start < limit:
        layers = {(l["level"], l["kind"]): v for l, v in scrape().get("pageserver_layer_count", [])
                  if l.get("tenant_id") == tenant}
        if layers != last:
            last, stable_since = layers, time.time()
        if time.time() - stable_since >= quiet:
            return
        time.sleep(5)
    print(f"  warning: layers kept changing for {limit}s", flush=True)


def run(threshold: int, index: int) -> list[dict]:
    tenant, timeline = secrets.token_hex(16), secrets.token_hex(16)
    endpoint, port = f"t{threshold}", 55500 + index * 2
    config = {**TENANT_CONFIG, "image_creation_threshold": threshold}
    flags = [x for k, v in config.items() for x in ("-c", f"{k}:{v}")]
    neon_local("tenant", "create", "--tenant-id", tenant, "--timeline-id", timeline, "--pg-version", "17", *flags)
    neon_local("endpoint", "create", endpoint, "--tenant-id", tenant, "--pg-version", "17",
               "--pg-port", str(port), "--external-http-port", str(port + 1000), "--internal-http-port", str(port + 1001))
    neon_local("endpoint", "start", endpoint)

    work = HERE / "work"  # pgbench scripts, written on each run
    work.mkdir(exist_ok=True)
    (work / "write.sql").write_text(WRITE_SQL)
    for name, sql in READ_SQL.items():
        (work / f"read_{name}.sql").write_text(sql)

    print(f"[T={threshold}] init + {UPDATES} zipfian updates", flush=True)
    pgbench(port, "-i", "-s", str(SCALE), "-q")
    t0 = time.time()
    pgbench(port, "-n", "-f", str(work / "write.sql"), "-D", f"scale={SCALE}", "-t", str(UPDATES // 4), "-c", "4", "-j", "4")
    write_seconds = time.time() - t0
    wait_for_compaction(tenant)

    rows = []
    for name in READ_SQL:
        # Restart the compute so every page has to come from the pageserver again.
        neon_local("endpoint", "stop", endpoint)
        neon_local("endpoint", "start", endpoint)
        wait_for_compaction(tenant)  # the restart writes a little WAL; let it settle too
        before = scrape()
        images_before = int(sum(gauge(before, "pageserver_layer_count", tenant_id=tenant, level=lv, kind="image") for lv in ("l0", "l1")))
        out = pgbench(port, "-n", "-f", str(work / f"read_{name}.sql"), "-D", f"scale={SCALE}", "-t", str(READS), "-c", "1")
        after = scrape()
        tps = float(re.search(r"tps = ([\d.]+)", out).group(1))
        sums = {k: gauge(after, f"{k}_sum") - gauge(before, f"{k}_sum")
                for k in ("pageserver_deltas_per_read_global", "pageserver_layers_per_read_global")}
        deltas = summary(diff(histogram(after, "pageserver_deltas_per_read_global"),
                              histogram(before, "pageserver_deltas_per_read_global")), sums["pageserver_deltas_per_read_global"])
        layers = summary(diff(histogram(after, "pageserver_layers_per_read_global"),
                              histogram(before, "pageserver_layers_per_read_global")), sums["pageserver_layers_per_read_global"])
        size = {f"{level}_{kind}": gauge(after, "pageserver_layer_bytes", tenant_id=tenant, level=level, kind=kind)
                for level in ("l0", "l1") for kind in ("delta", "image")}
        count = {f"{level}_{kind}": gauge(after, "pageserver_layer_count", tenant_id=tenant, level=level, kind=kind)
                 for level in ("l0", "l1") for kind in ("delta", "image")}
        row = {
            "threshold": threshold, "read": name, "read_tps": tps, "write_seconds": round(write_seconds, 1),
            **{f"deltas_{k}": v for k, v in deltas.items()},
            **{f"layers_{k}": v for k, v in layers.items()},
            "image_mib": round((size["l0_image"] + size["l1_image"]) / 2**20, 1),
            "delta_mib": round((size["l0_delta"] + size["l1_delta"]) / 2**20, 1),
            "image_layers_before": images_before,
            "image_layers": int(count["l0_image"] + count["l1_image"]),
            "delta_layers": int(count["l0_delta"] + count["l1_delta"]),
        }
        print("  ", json.dumps(row), flush=True)
        rows.append(row)

    neon_local("endpoint", "stop", endpoint)
    return rows


def main() -> None:
    rows = []
    for i, threshold in enumerate(THRESHOLDS):
        rows += run(threshold, i)
    with OUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
