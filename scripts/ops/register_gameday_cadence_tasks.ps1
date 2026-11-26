param(
    [switch]$Execute,
    [int]$Season = 2026,
    [int]$Week = 12
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$PlanPath = Join-Path $RepoRoot "data\ops\gameday_cadence_schedule_s${Season}_w${Week}.json"

if (-not (Test-Path $PlanPath)) {
    python (Join-Path $RepoRoot "scripts\ops\run_gameday_cadence_pipeline.py") --schedule-plan --season $Season --week $Week --write-plan
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$Plan = Get-Content -Raw -Path $PlanPath | ConvertFrom-Json
$ModeLabel = if ($Execute) { "EXECUTE" } else { "DRY-RUN (pass -Execute to register Windows Scheduled Tasks)" }
Write-Host "GSE Gameday Cadence Task Registration [$ModeLabel] :: Season $Season Week $Week"

foreach ($win in $Plan.windows) {
    $TaskName = "GSE-Cadence-S${Season}-W${Week}-$($win.window_id)"
    $TriggerUtc = [DateTime]::Parse($win.cadence_trigger_utc).ToLocalTime()
    $MatchupArgs = ($win.matchups | ForEach-Object { "$($_.away)@$($_.home)" }) -join ","
    $ScriptArgs = "scripts\ops\run_gameday_cadence_pipeline.py --season $Season --week $Week --window-id $($win.window_id)"

    Write-Host " - $TaskName | TriggerLocal=$($TriggerUtc.ToString('yyyy-MM-dd HH:mm')) | CT=$($win.cadence_trigger_ct) | Matchups=[$MatchupArgs]"
    if ($Execute) {
        $Action = New-ScheduledTaskAction -Execute "python" -Argument $ScriptArgs -WorkingDirectory $RepoRoot
        $Trigger = New-ScheduledTaskTrigger -Once -At $TriggerUtc
        $Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
        Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null
    }
}
