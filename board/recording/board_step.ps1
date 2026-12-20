param([string]$Title, [string]$Done, [string]$Step, [string]$Arch)
$host.UI.RawUI.WindowTitle = $Title
try { $raw = $host.UI.RawUI; $raw.BufferSize = New-Object Management.Automation.Host.Size(170, 3000); $raw.WindowSize = New-Object Management.Automation.Host.Size(170, 52) } catch {}
Set-Location "C:\Users\P1\Documents\Personal\Coursework\2026.1\VHDL\iris_svm"
Start-Sleep -Seconds 2
Write-Host ("==== {0}   {1} ====" -f $Title, (Get-Date -Format "yyyy-MM-dd HH:mm:ss")) -ForegroundColor Cyan
$D = "measurements\board_20261219"
if ($Step -eq "program") {
    $sof = "quartus\sof\iris_$Arch.sof"
    Write-Host "> certutil -hashfile $sof SHA256" -ForegroundColor Yellow
    certutil -hashfile $sof SHA256 | Select-Object -Index 1
    $pgm = "C:\altera_lite\25.1std\qprogrammer\bin64\quartus_pgm.exe"
    Write-Host "> quartus_pgm -c `"USB-Blaster [USB-0]`" -m JTAG -o `"p;$sof@1`"" -ForegroundColor Yellow
    & $pgm -c "USB-Blaster [USB-0]" -m JTAG -o "p;$sof@1" 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath "$D\program\program_$Arch.log" | Where-Object { $_ -match "Version|checksum|JTAG ID|Configuration succeeded|successful|Error" }
} elseif ($Step -eq "link") {
    Write-Host "> python board\board_link_metrics.py --port COM8 --arch $Arch --out analysis\link_$Arch.json" -ForegroundColor Yellow
    python -B board\board_link_metrics.py --port COM8 --arch $Arch --out "analysis\link_$Arch.json" 2>&1 | ForEach-Object { "$_" }
} else {
    Write-Host "> python board\board_measure.py --port COM8 --arch $Arch --out $D\$Arch" -ForegroundColor Yellow
    python -B board\board_measure.py --port COM8 --arch $Arch --out "$D\$Arch" 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath "$D\$Arch\console.txt"
}
Write-Host ("==== done {0} ====" -f (Get-Date -Format "HH:mm:ss")) -ForegroundColor Cyan
Start-Sleep -Seconds 4
New-Item -ItemType File -Force $Done | Out-Null
Start-Sleep -Seconds 6
