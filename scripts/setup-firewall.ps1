# Opens Windows Defender Firewall ports 8080 (HTTP/WS) and 2121 (FTP) for Private/Domain networks.
# Run as Administrator if prompted.

$rules = @(
    @{ Name = "LocalDrop HTTP-WS (8080)"; Port = 8080 },
    @{ Name = "LocalDrop FTP Bridge (2121)"; Port = 2121 }
)

foreach ($rule in $rules) {
    $existing = Get-NetFirewallRule -DisplayName $rule.Name -ErrorAction SilentlyContinue
    if ($null -eq $existing) {
        New-NetFirewallRule `
            -DisplayName $rule.Name `
            -Direction Inbound `
            -Protocol TCP `
            -LocalPort $rule.Port `
            -Profile Private,Domain `
            -Action Allow | Out-Null
        Write-Host "[OK] Created firewall rule: $($rule.Name)" -ForegroundColor Green
    } else {
        Write-Host "[SKIP] Rule already exists: $($rule.Name)" -ForegroundColor Yellow
    }
}
