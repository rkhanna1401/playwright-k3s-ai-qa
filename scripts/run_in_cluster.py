"""Run the test suite inside the k3d cluster as an Indexed Job, then copy the results out (ADR 0004).

    uv run python scripts/run_in_cluster.py                        # build, import, run, collect
    uv run python scripts/run_in_cluster.py --shards 3 --browser chromium --browser firefox
    uv run python scripts/run_in_cluster.py --no-build -- -m e2e -k checkout

Steps: build the runner image, import it into the cluster (no registry needed), set this run's values on the
Helm release, start the Job with `helm test`, then copy every shard's results from the node container into
artifacts/cluster/<run id>/. The exit code is the Job's result.
"""

# The commands below are fixed tools called with argument lists (never a shell), so the subprocess
# warnings do not apply. The XML parsed is this run's own junit output.
# ruff: noqa: S603, S607, S314

import argparse
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHART = ROOT / "deploy" / "helm" / "qa-stack"
NODE_RESULTS = "/var/lib/qa-results"  # testRunner.results.hostPath in values.yaml


def run(*cmd: str, check: bool = True) -> int:
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=ROOT, check=check).returncode


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--cluster", default="qa", help="k3d cluster name")
    p.add_argument("--namespace", default="qa")
    p.add_argument("--release", default="qa")
    p.add_argument("--image", default="qa-runner:dev")
    p.add_argument("--shards", type=int, default=2)
    p.add_argument("--browser", action="append", choices=["chromium", "firefox", "webkit"])
    p.add_argument("--run-id", default=datetime.now(UTC).strftime("%Y%m%d-%H%M%S"))
    p.add_argument("--no-build", action="store_true", help="reuse the image already in the cluster")
    p.add_argument("--timeout", default="30m")
    p.add_argument("--ai-secret", default="", help="Secret with AI_* settings for failure triage (ADR 0008)")
    p.add_argument("pytest_args", nargs="*", help="after --, passed to pytest in every shard")
    return p.parse_args()


def summarise(run_dir: Path) -> None:
    """Print shard counts; inside GitHub Actions also write them, and the failed tests, to the job summary."""
    keys = ("tests", "failures", "errors", "skipped")
    totals = dict.fromkeys(keys, 0)
    rows, failed = [], []
    for junit in sorted(run_dir.glob("shard-*/junit.xml")):
        suite = ET.parse(junit).getroot()
        suite = suite if suite.tag == "testsuite" else suite.find("testsuite")
        counts = {k: int(suite.get(k, 0)) for k in keys}
        rows.append((junit.parent.name, counts))
        for k, v in counts.items():
            totals[k] += v
        for case in suite.iter("testcase"):
            problem = case.find("failure") if case.find("failure") is not None else case.find("error")
            if problem is not None:
                message = ((problem.get("message") or "").splitlines() or [""])[0][:150]
                # Set by the triage plugin (ADR 0008): the AI verdict, as JSON.
                props = {p.get("name"): p.get("value") for p in case.iter("property")}
                verdict = props.get("ai_triage")
                failed.append((f"{case.get('classname')}::{case.get('name')}", message, verdict))
    for name, counts in [*rows, ("total", totals)]:
        print(f"  {name + ':':9}" + ", ".join(f"{v} {k}" for k, v in counts.items()))
    triaged = [(name, json.loads(verdict)) for name, _, verdict in failed if verdict]
    for name, t in triaged:
        print(f"  AI triage {name}: {t['category']}: {t['summary']}")

    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if not summary:
        return
    lines = [
        f"### Tests in cluster: run `{run_dir.name}`",
        "",
        "| Shard | " + " | ".join(keys) + " |",
        "|---" * (len(keys) + 1) + "|",
    ]
    lines += [f"| {n} | " + " | ".join(str(c[k]) for k in keys) + " |" for n, c in rows]
    lines.append("| **total** | " + " | ".join(f"**{totals[k]}**" for k in keys) + " |")
    lines += ["", "`skipped` includes expected failures (xfail)."]
    if failed:
        lines += ["", "#### Failed", ""] + [f"- `{name}`: {msg}" for name, msg, _ in failed]
    if triaged:
        lines += ["", "#### AI triage", "", "_Advice from the configured model; it never changes a result._"]
        for name, t in triaged:
            evidence = "".join(f"\n  - {fact}" for fact in t["evidence"])
            lines += ["", f"- `{name}`: **{t['category']}**: {t['summary']}{evidence}",
                      f"  - **Suggested action:** {t['suggested_action']}"]  # fmt: skip
    with open(summary, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def collect(args: argparse.Namespace) -> Path:
    out = ROOT / "artifacts" / "cluster"
    out.mkdir(parents=True, exist_ok=True)
    # In k3d the node is a container, so a node folder is read with `docker cp`.
    node = f"k3d-{args.cluster}-server-0"
    run("docker", "cp", f"{node}:{NODE_RESULTS}/{args.run_id}", str(out))
    return out / args.run_id


def main() -> int:
    args = parse_args()
    repo, _, tag = args.image.rpartition(":")
    if not args.no_build:
        run("docker", "build", "-f", "docker/Dockerfile", "-t", args.image, ".")
        run("k3d", "image", "import", args.image, "-c", args.cluster)

    # Only the test-runner values change, so Juice Shop is not restarted by this upgrade.
    run(
        "helm", "upgrade", "--install", args.release, str(CHART), "-n", args.namespace,
        "--create-namespace", "--wait",
        "--set", f"testRunner.image.repository={repo}",
        "--set", f"testRunner.image.tag={tag}",
        "--set", f"testRunner.shards={args.shards}",
        "--set", f"testRunner.runId={args.run_id}",
        "--set-json", f"testRunner.browsers={json.dumps(args.browser or ['chromium'])}",
        "--set-json", f"testRunner.pytestArgs={json.dumps(args.pytest_args)}",
        "--set", f"testRunner.aiSecret={args.ai_secret}",
    )  # fmt: skip
    result = run("helm", "test", args.release, "-n", args.namespace, "--timeout", args.timeout, check=False)

    job = f"{args.release}-tests"
    selector = f"batch.kubernetes.io/job-name={job}"
    run("kubectl", "-n", args.namespace, "get", "pods", "-l", selector, check=False)
    # The last lines of each shard: pytest's short summary of failures and the final counts.
    run(
        "kubectl", "-n", args.namespace, "logs", "-l", selector,
        "--prefix", "--tail=15", "--max-log-requests=20", check=False,
    )  # fmt: skip

    run_dir = collect(args)
    print(f"\nResults: {run_dir.relative_to(ROOT)}")
    summarise(run_dir)
    return result


if __name__ == "__main__":
    sys.exit(main())
