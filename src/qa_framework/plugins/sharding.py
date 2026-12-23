"""Split the collected tests across Kubernetes Indexed Job pods (ADR 0004).

pytest for Python has no ``--shard`` option, so each pod keeps only the tests whose stable hash falls in its
shard. Shard numbers come from ``--shard-index/--shard-total`` or the ``SHARD_INDEX``/``SHARD_TOTAL``
environment variables; in a Kubernetes Indexed Job, ``JOB_COMPLETION_INDEX`` is used as the index.
"""

import os
import zlib

import pytest

_EMPTY_SHARD = pytest.StashKey[bool]()


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("sharding")
    group.addoption("--shard-index", type=int, default=None, help="0-based index of this shard")
    group.addoption("--shard-total", type=int, default=None, help="total number of shards")


def _shard_args(config: pytest.Config) -> tuple[int, int] | None:
    index = config.getoption("--shard-index")
    total = config.getoption("--shard-total")
    if index is None:
        raw = os.getenv("SHARD_INDEX") or os.getenv("JOB_COMPLETION_INDEX")
        index = int(raw) if raw else None
    if total is None:
        raw = os.getenv("SHARD_TOTAL")
        total = int(raw) if raw else None
    if index is None or total is None:
        return None
    if not 0 <= index < total:
        raise pytest.UsageError(f"shard index {index} is outside 0..{total - 1}")
    return index, total


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    shard = _shard_args(config)
    if shard is None:
        return
    index, total = shard
    keep, drop = [], []
    for item in items:
        bucket = zlib.crc32(item.nodeid.encode()) % total
        (keep if bucket == index else drop).append(item)
    items[:] = keep
    if drop:
        config.hook.pytest_deselected(items=drop)
    config.stash[_EMPTY_SHARD] = not keep and bool(drop)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    # With few tests, a hash can leave a shard empty. pytest then exits 5 ("no tests collected"), which a
    # Kubernetes Job would count as a failed pod. An empty shard is a valid outcome, so report success.
    if session.config.stash.get(_EMPTY_SHARD, False) and exitstatus == pytest.ExitCode.NO_TESTS_COLLECTED:
        session.exitstatus = pytest.ExitCode.OK


def pytest_report_header(config: pytest.Config) -> str | None:
    shard = _shard_args(config)
    return f"shard: {shard[0] + 1} of {shard[1]}" if shard else None
