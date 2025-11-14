# Monitor processing progress
param(
    [string]$ProcessingId = "b343c2e3"
)

Write-Host "`n" -NoNewline
Write-Host "="*70 -ForegroundColor Cyan
Write-Host "  Monitoring Course Processing: $ProcessingId" -ForegroundColor Cyan
Write-Host "="*70 -ForegroundColor Cyan
Write-Host ""

$lastStatus = ""
$startTime = Get-Date

while ($true) {
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8000/api/processing-status/$ProcessingId" -Method Get -TimeoutSec 30
        
        $status = $response.status
        $progress = $response.progress
        $message = $response.message
        $elapsed = [math]::Round(((Get-Date) - $startTime).TotalSeconds, 1)
        
        # Clear line and print status
        Write-Host "`r" -NoNewline
        $statusColor = switch ($status) {
            "completed" { "Green" }
            "failed" { "Red" }
            "processing" { "Yellow" }
            default { "White" }
        }
        
        Write-Host "Status: " -NoNewline
        Write-Host ("{0,-12}" -f $status.ToUpper()) -ForegroundColor $statusColor -NoNewline
        Write-Host " | Progress: " -NoNewline
        Write-Host ("{0,3}%" -f $progress) -ForegroundColor Cyan -NoNewline
        Write-Host " | Elapsed: " -NoNewline
        Write-Host ("{0}s" -f $elapsed) -ForegroundColor Magenta -NoNewline
        Write-Host " | " -NoNewline
        Write-Host ($message.Substring(0, [Math]::Min(40, $message.Length))) -NoNewline
        
        if ($status -eq "completed") {
            Write-Host ""
            Write-Host ""
            Write-Host "="*70 -ForegroundColor Green
            Write-Host "  ✅ COURSE OVERVIEW GRAPH COMPLETED!" -ForegroundColor Green
            Write-Host "="*70 -ForegroundColor Green
            Write-Host ""
            Write-Host "View your graph:" -ForegroundColor Yellow
            Write-Host "  • Neo4j Browser: http://localhost:7474" -ForegroundColor Cyan
            Write-Host "  • React UI: http://localhost:5174" -ForegroundColor Cyan
            Write-Host ""
            Write-Host "Query your course data (Neo4j Browser):" -ForegroundColor Yellow
            Write-Host "  MATCH (n:EEE_F111:Overview) RETURN n LIMIT 50" -ForegroundColor White
            Write-Host ""
            break
        }
        
        if ($status -eq "failed") {
            Write-Host ""
            Write-Host ""
            Write-Host "="*70 -ForegroundColor Red
            Write-Host "  ❌ PROCESSING FAILED" -ForegroundColor Red
            Write-Host "="*70 -ForegroundColor Red
            Write-Host ""
            Write-Host "Error: $message" -ForegroundColor Red
            Write-Host ""
            break
        }
        
        Start-Sleep -Seconds 2
        
    } catch {
        Write-Host ""
        Write-Host "Error checking status: $_" -ForegroundColor Red
        Start-Sleep -Seconds 5
    }
}
