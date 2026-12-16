# Opens LocalDrop's FTP Bridge or local shared folder in Windows File Explorer.
param(
    [int]$FtpPort = 2121
)

$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" -and $_.PrefixOrigin -ne "WellKnown"
} | Select-Object -First 1).IPAddress

if (-not $ip) { $ip = "127.0.0.1" }
$ftpUrl = "ftp://$ip`:$FtpPort"

Write-Host "Opening LocalDrop FTP Bridge in Windows Explorer: $ftpUrl" -ForegroundColor Cyan
Start-Process explorer.exe $ftpUrl
