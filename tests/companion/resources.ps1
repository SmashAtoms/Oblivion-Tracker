param([int]$Seconds=24)
$last=@{}
$start=Get-Date
while(((Get-Date)-$start).TotalSeconds -lt $Seconds){
    $cpu=@{}
    $ram=@{}
    foreach($p in Get-Process -Name Oblivion,llama-completion -ErrorAction SilentlyContinue){
        $now=Get-Date
        if($last[$p.Id]){
            $cpu[$p.Name]=[math]::Round(100*($p.CPU-$last[$p.Id][0])/(($now-$last[$p.Id][1]).TotalSeconds*[Environment]::ProcessorCount),1)
        }
        $last[$p.Id]=@($p.CPU,$now)
        $ram[$p.Name]=[math]::Round($p.WorkingSet64/1MB)
    }
    $gpu=nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits
    [pscustomobject]@{time=(Get-Date).ToString("HH:mm:ss.fff");game=$cpu.Oblivion;llama=$cpu['llama-completion'];MiB=$ram['llama-completion'];gpu=$gpu} | ConvertTo-Json -Compress
    Start-Sleep -Milliseconds 250
}
