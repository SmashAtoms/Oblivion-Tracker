param(
    [Parameter(Mandatory = $true)][string]$BaseUrl,
    [int]$Seconds = 300,
    [string]$Output = "$env:TEMP\oblivion-atlas-rc1-telemetry.csv"
)

$rows = [System.Collections.Generic.List[object]]::new()
$until = (Get-Date).AddSeconds($Seconds)
while ((Get-Date) -lt $until) {
    $started = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $snapshot = Invoke-RestMethod -Uri "$BaseUrl/api/v1/oate/position" -TimeoutSec 5
        $started.Stop()
        $rows.Add([pscustomobject]@{
            timestamp = (Get-Date).ToUniversalTime().ToString("o")
            status = $snapshot.connection_status
            worldspace = $snapshot.worldspace
            snapshot_age = $snapshot.snapshot_age
            x = $snapshot.x
            y = $snapshot.y
            z = $snapshot.z
            heading = $snapshot.heading
            latency_ms = [math]::Round($started.Elapsed.TotalMilliseconds, 2)
            error = ""
        })
    } catch {
        $started.Stop()
        $rows.Add([pscustomobject]@{
            timestamp = (Get-Date).ToUniversalTime().ToString("o")
            status = "error"
            worldspace = ""
            snapshot_age = ""
            x = ""
            y = ""
            z = ""
            heading = ""
            latency_ms = [math]::Round($started.Elapsed.TotalMilliseconds, 2)
            error = $_.Exception.Message
        })
    }
    Start-Sleep -Milliseconds 500
}
$rows | Export-Csv -LiteralPath $Output -NoTypeInformation
$valid = @($rows | Where-Object { $_.status -ne "error" })
[pscustomobject]@{
    output = $Output
    samples = $rows.Count
    errors = $rows.Count - $valid.Count
    median_latency_ms = if ($valid.Count) { ($valid.latency_ms | Sort-Object)[[math]::Floor(($valid.Count - 1) / 2)] } else { $null }
    max_snapshot_age = if ($valid.Count) { ($valid.snapshot_age | Measure-Object -Maximum).Maximum } else { $null }
} | ConvertTo-Json -Compress
