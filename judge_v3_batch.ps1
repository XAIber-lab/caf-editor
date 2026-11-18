# judge_v3_batch.ps1 - judge v3 on gold (few-shot) and on the 42k, one step after the other.
# Detached from any terminal: survives the end of the session that launched it.
#   powershell -ExecutionPolicy Bypass -File judge_v3_batch.ps1
# Every step uses --resume: if the laptop sleeps, the VPN drops or the box restarts,
# relaunch the same command and only the missing pairs are judged.
# Logs: logs/judge_v3_<step>.log. Needs VPN on and the judge up (docs/BOX_GUIDE.md 2.A).
param([string]$JudgeHost = "http://192.168.33.21:8000", [int]$Workers = 24, [switch]$Include42k)
# The 42k steps run ONLY with -Include42k, and only AFTER the judge has been validated
# against the crowd (CLAUDE.md: validation before any mass scoring). Without the switch
# this script judges the gold only.

$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force logs | Out-Null

$steps = @(
    @{ name = "gold_fewshot"; args = "--gold gold_manifest.csv --fewshot fewshot_pack/fewshot_examples.json --workers 2" },
    @{ name = "bulk_000200";  args = "--run bulk_seq_000200 --no-annotate --workers $Workers" },
    @{ name = "bulk_001200";  args = "--run bulk_seq_001200 --no-annotate --workers $Workers" }
)
if (-not $Include42k) { $steps = @($steps[0]) }
foreach ($s in $steps) {
    $log = "logs/judge_v3_$($s.name).log"
    "=== $($s.name) start $(Get-Date -Format s)" | Add-Content $log
    $cmd = "python -u evaluate_outputs.py $($s.args) --backend vllm --host $JudgeHost --model judge --prompt-version v3 --resume"
    cmd /c "$cmd >> $log 2>&1"
    # one automatic retry pass for pairs that ended in "judge error"
    if (Select-String -Path $log -Pattern "judge errors: rerun with --resume" -Quiet) {
        "=== $($s.name) retry $(Get-Date -Format s)" | Add-Content $log
        cmd /c "$cmd >> $log 2>&1"
    }
    "=== $($s.name) end $(Get-Date -Format s)" | Add-Content $log
}
"=== all done $(Get-Date -Format s)" | Add-Content "logs/judge_v3_batch_done.txt"
