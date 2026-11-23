# judge_v3_batch.ps1 - judge v3 on gold (few-shot) and on the 42k, one step after the other.
# Detached from any terminal: survives the end of the session that launched it.
#   powershell -ExecutionPolicy Bypass -File judge_v3_batch.ps1
# Every step uses --resume: if the laptop sleeps, the VPN drops or the box restarts,
# relaunch the same command and only the missing pairs are judged.
# Logs: logs/judge_v3_<step>.log. Needs VPN on and the judge up (docs/BOX_GUIDE.md 2.A).
# A step does not start, and the automatic retry does not run, unless the judge answers;
# over -RetryMaxErrorRate the batch stops and writes logs/judge_v3_batch_stopped.txt.
#   powershell -ExecutionPolicy Bypass -File judge_v3_batch.ps1 -SelfTest   # checks only
param([string]$JudgeHost = "http://192.168.33.21:8000", [int]$Workers = 24, [switch]$Include42k,
      [double]$RetryMaxErrorRate = 0.10, [switch]$SelfTest)
# The 42k steps run ONLY with -Include42k, and only AFTER the judge has been validated
# against the crowd (CLAUDE.md: validation before any mass scoring). Without the switch
# this script judges the gold only.

$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force logs | Out-Null

# The judge must answer before a step starts, and before an automatic retry.
# On 22 nov the VPN dropped mid-run: the first pass ended with 11906 errors out of
# 28798, the retry started against a dead judge and wrote errors for 11 hours.
function Test-Judge([string]$h) {
    try {
        $r = Invoke-RestMethod -Uri ($h.TrimEnd("/") + "/v1/models") -TimeoutSec 15
        return [bool]($r.data | Where-Object { $_.id -eq "judge" })
    } catch { return $false }
}

# Share of pairs that ended in a judge error in the pass just finished, read from
# the summary evaluate_outputs prints. Lines before $from belong to earlier passes.
function Get-ErrorRate([string]$log, [int]$from) {
    if (-not (Test-Path $log)) { return 0.0 }
    $err = Select-String -Path $log -Pattern "^(\d+) judge errors: rerun" |
        Where-Object { $_.LineNumber -gt $from } | Select-Object -Last 1
    if (-not $err) { return 0.0 }
    $tot = Select-String -Path $log -Pattern "^evaluating (\d+) outputs" |
        Where-Object { $_.LineNumber -gt $from } | Select-Object -Last 1
    if (-not $tot) { return 1.0 }
    $n = [int]$tot.Matches[0].Groups[1].Value
    if ($n -le 0) { return 1.0 }
    return [int]$err.Matches[0].Groups[1].Value / $n
}

function Stop-Batch([string]$why) {
    "=== batch stopped $(Get-Date -Format s): $why" | Add-Content "logs/judge_v3_batch_stopped.txt"
}

if ($SelfTest) {
    $pass = 0; $tot = 0
    function Check([string]$name, [bool]$good, [string]$detail) {
        $script:tot++
        if ($good) { $script:pass++ }
        "  {0} {1}{2}" -f $(if ($good) { "ok  " } else { "NO  " }), $name,
            $(if ($detail) { ": $detail" } else { "" })
    }
    $tmp = Join-Path $env:TEMP "judge_v3_batch_selftest.log"
    @("=== old start", "evaluating 100 outputs from x via vllm", "60 judge errors: rerun with --resume",
      "=== new start", "evaluating 200 outputs from x via vllm",
      "4 judge errors: rerun with --resume") | Set-Content $tmp
    $r_all = Get-ErrorRate $tmp 0
    $r_new = Get-ErrorRate $tmp 3
    Check "ultima passata, non la prima" ([math]::Abs($r_new - 0.02) -lt 1e-9) ("$([math]::Round($r_new * 100, 2))%")
    Check "senza finestra prende la piu' recente" ([math]::Abs($r_all - 0.02) -lt 1e-9) ("$([math]::Round($r_all * 100, 2))%")
    Check "sopra la soglia il batch si ferma" (0.6 -gt $RetryMaxErrorRate) "il 60% del 22 nov"
    Check "il rumore del giudice passa" (0.02 -le $RetryMaxErrorRate) "2% sotto la soglia"
    @("=== only start", "evaluating 50 outputs from x via vllm") | Set-Content $tmp
    Check "nessun sommario, nessuna retry" ((Get-ErrorRate $tmp 0) -eq 0.0) "pass interrotta a meta'"
    Remove-Item $tmp -ErrorAction SilentlyContinue
    Check "judge raggiungibile" (Test-Judge $JudgeHost) $JudgeHost
    "$pass/$tot controlli passati"
    exit $(if ($pass -eq $tot) { 0 } else { 1 })
}

$steps = @(
    @{ name = "gold_fewshot"; args = "--gold gold_manifest.csv --fewshot fewshot_pack/fewshot_examples.json --workers 2" },
    @{ name = "bulk_000200";  args = "--run bulk_seq_000200 --no-annotate --workers $Workers" },
    @{ name = "bulk_001200";  args = "--run bulk_seq_001200 --no-annotate --workers $Workers" }
)
if (-not $Include42k) { $steps = @($steps[0]) }
foreach ($s in $steps) {
    $log = "logs/judge_v3_$($s.name).log"
    if (-not (Test-Judge $JudgeHost)) {
        "=== $($s.name) not started $(Get-Date -Format s): no judge at $JudgeHost" | Add-Content $log
        Stop-Batch "$($s.name) needs the judge at $JudgeHost (VPN down or model not loaded)"
        break
    }
    $from = if (Test-Path $log) { @(Get-Content $log).Count } else { 0 }
    "=== $($s.name) start $(Get-Date -Format s)" | Add-Content $log
    $cmd = "python -u evaluate_outputs.py $($s.args) --backend vllm --host $JudgeHost --model judge --prompt-version v3 --resume"
    cmd /c "$cmd >> $log 2>&1"
    # one automatic retry pass for pairs that ended in "judge error", but only when
    # the errors are noise and the judge is still there: a high rate means it is gone
    $rate = Get-ErrorRate $log $from
    if ($rate -gt 0) {
        "=== $($s.name) error rate $([math]::Round($rate * 100, 2))% $(Get-Date -Format s)" | Add-Content $log
    }
    if ($rate -gt $RetryMaxErrorRate) {
        Stop-Batch ("$($s.name) ended with " + [math]::Round($rate * 100, 2) +
                    "% judge errors, over the $($RetryMaxErrorRate * 100)% retry cap: " +
                    "relaunch the same command once the judge answers")
        "=== $($s.name) end $(Get-Date -Format s)" | Add-Content $log
        break
    }
    if ($rate -gt 0) {
        if (Test-Judge $JudgeHost) {
            "=== $($s.name) retry $(Get-Date -Format s)" | Add-Content $log
            cmd /c "$cmd >> $log 2>&1"
        } else {
            "=== $($s.name) retry skipped $(Get-Date -Format s): no judge at $JudgeHost" | Add-Content $log
            Stop-Batch "$($s.name) left errors behind and the judge stopped answering"
            "=== $($s.name) end $(Get-Date -Format s)" | Add-Content $log
            break
        }
    }
    "=== $($s.name) end $(Get-Date -Format s)" | Add-Content $log
}
"=== all done $(Get-Date -Format s)" | Add-Content "logs/judge_v3_batch_done.txt"
