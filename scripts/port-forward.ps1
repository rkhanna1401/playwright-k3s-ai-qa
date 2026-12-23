<#
.SYNOPSIS
  Keep Juice Shop reachable on http://localhost:3000 for local test runs (RUN_MODE=local).

.DESCRIPTION
  kubectl port-forward exits on the first stream error, which happens under parallel browser traffic.
  This loop restarts it, so a long local session survives. CI does not need it: tests run inside the
  cluster and use the Service directly. Stop with Ctrl+C.
#>
param(
    [string]$Namespace = "qa",
    [int]$LocalPort = 3000
)

while ($true) {
    Write-Host "port-forward svc/juice-shop -> localhost:$LocalPort (Ctrl+C to stop)"
    kubectl -n $Namespace port-forward svc/juice-shop "${LocalPort}:3000" | Out-Null
    Write-Host "port-forward exited; restarting in 1 s"
    Start-Sleep -Seconds 1
}
