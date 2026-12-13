<#
.SYNOPSIS
  Run the competitor benchmark unattended, resuming after any failure.

.DESCRIPTION
  Loops `python -m experiments.competitor_benchmark run` until the run reports
  COMPLETE. The runner itself starts the Ollama instances, resumes the latest
  unfinished run and skips every unit already on disk, so this script only has
  to keep calling it:

    exit 0  complete                          -> stop
    exit 2  paused (every provider refused)   -> wait 10 min, resume
    exit 3  finished with failed units        -> resume (up to 3 times)
    other   crash / killed                    -> wait 30 s, resume

  Console output goes to competitor.log in the repo root (gitignored).

.EXAMPLE
  .\scripts\start_competitor_benchmark.ps1                  # start or resume
  .\scripts\start_competitor_benchmark.ps1 -New             # force a new run
  .\scripts\start_competitor_benchmark.ps1 -Config configs/competitor_stress.json -New
  .\scripts\start_competitor_benchmark.ps1 -InstallAutoResume
  .\scripts\start_competitor_benchmark.ps1 -UninstallAutoResume

  Watch it from another terminal:
  .venv\Scripts\python -m experiments.competitor_benchmark status --watch 30
#>
param(
  [string]$Config = "configs/competitor_benchmark.json",
  [switch]$New,
  [switch]$InstallAutoResume,
  [switch]$UninstallAutoResume
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Repo ".venv\Scripts\python.exe"
$Log = Join-Path $Repo "competitor.log"
$TaskName = "CausalLine competitor benchmark auto-resume"

if ($UninstallAutoResume) {
  Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
  Write-Host "Auto-resume removed."
  return
}

if ($InstallAutoResume) {
  # Runs this script at logon of the current user, so after a power cut or a
  # reboot the run continues as soon as someone logs in. Removed again with
  # -UninstallAutoResume, and harmless once the run is complete (it exits 0).
  $action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$PSCommandPath`" -Config `"$Config`"" `
    -WorkingDirectory $Repo
  # At logon (power cut, reboot) AND every 5 minutes (anything that kills the
  # run). A second copy is never started: the task ignores a new instance while
  # one runs, and the runner itself refuses a run another live runner holds.
  $every = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
    -RepetitionInterval (New-TimeSpan -Minutes 5)
  $trigger = @((New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME), $every)
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 24) -MultipleInstances IgnoreNew
  Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger `
    -Settings $settings -Description "Resumes the CausalLine competitor benchmark at logon" -Force | Out-Null
  Write-Host "Auto-resume installed: '$TaskName' runs at logon of $env:USERNAME and every 5 minutes; it exits at once when the run is complete or already running."
  return
}

if (-not (Test-Path $Python)) { throw "No virtual environment at $Python (see RUN_ON_COLLEGE_GPU.md step 1)." }
Set-Location $Repo
$env:PYTHONUNBUFFERED = "1"
# Keep the 127.0.0.1 fix for any code path that still reads OLLAMA_HOST.
$env:OLLAMA_HOST = "http://127.0.0.1:11434"

$retriesOnFailedUnits = 0
$first = $true
while ($true) {
  $runArgs = @("-m", "experiments.competitor_benchmark", "run", "--config", $Config)
  if ($New -and $first) { $runArgs += "--new" }
  $first = $false
  "`n==== $(Get-Date -Format s) starting: python $($runArgs -join ' ')" | Tee-Object -Variable hdr | Write-Host; $hdr | Out-File -FilePath $Log -Append -Encoding utf8
  # Windows PowerShell 5.1 turns every stderr line of a native program into an
  # error record; under "Stop" the first warning Python prints would kill this
  # script and the run with it. Relax it for the call, and log as UTF-8.
  $ErrorActionPreference = "Continue"
  & $Python @runArgs 2>&1 | ForEach-Object {
    $line = "$_"; Write-Host $line
    [IO.File]::AppendAllText($Log, $line + "`r`n")
  }
  $code = $LASTEXITCODE
  $ErrorActionPreference = "Stop"
  "==== $(Get-Date -Format s) exit code $code" | Tee-Object -Variable hdr | Write-Host; $hdr | Out-File -FilePath $Log -Append -Encoding utf8
  switch ($code) {
    0 { Write-Host "COMPLETE."; return }
    4 { Write-Host "Another runner already has this run; nothing to do."; return }
    2 { Write-Host "Paused (providers refused). Retrying in 10 minutes."; Start-Sleep -Seconds 600 }
    3 {
        $retriesOnFailedUnits++
        if ($retriesOnFailedUnits -gt 3) {
          Write-Host "Units still failing after 3 retries; see logs/errors.jsonl in the run folder."
          return
        }
        Write-Host "Some units failed; resuming to retry them."
      }
    default { Write-Host "Runner stopped unexpectedly (exit $code). Resuming in 30 s."; Start-Sleep -Seconds 30 }
  }
}
