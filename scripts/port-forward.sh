#!/usr/bin/env bash
# Keep Juice Shop reachable on http://localhost:3000 for local runs; restarts kubectl port-forward when it
# exits (it does on the first stream error under parallel load). CI does not need this. Ctrl+C to stop.
set -u
namespace="${1:-qa}"
local_port="${2:-3000}"
trap 'exit 0' INT TERM
while true; do
  echo "port-forward svc/juice-shop -> localhost:${local_port}"
  kubectl -n "$namespace" port-forward svc/juice-shop "${local_port}:3000" >/dev/null 2>&1
  echo "port-forward exited; restarting in 1 s"
  sleep 1
done
