# Run this in an ELEVATED PowerShell window (Run as Administrator).
# It temporarily allows local trust auth, resets the postgres superuser
# password to a value you choose, then restores password auth.

$pgData = "C:\Program Files\PostgreSQL\17\data"
$hbaPath = Join-Path $pgData "pg_hba.conf"
$backupPath = Join-Path $pgData "pg_hba.conf.bak"
$service = "postgresql-x64-17"

if (-not (Test-Path $backupPath)) {
    Copy-Item $hbaPath $backupPath
    Write-Output "Backed up pg_hba.conf"
}

$newPassword = Read-Host "Enter the NEW postgres superuser password you want to set" -AsSecureString
$newPasswordPlain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto([System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($newPassword))

# Switch local/127.0.0.1/::1 (non-replication) auth to trust
(Get-Content $hbaPath) -replace '^(local\s+all\s+all\s+)scram-sha-256', '$1trust' `
                        -replace '^(host\s+all\s+all\s+127\.0\.0\.1/32\s+)scram-sha-256', '$1trust' `
                        -replace '^(host\s+all\s+all\s+::1/128\s+)scram-sha-256', '$1trust' |
    Set-Content $hbaPath

Write-Output "Switched local auth to trust. Restarting PostgreSQL service..."
Restart-Service $service
Start-Sleep -Seconds 3

$psql = "C:\Program Files\PostgreSQL\17\bin\psql.exe"
& $psql -U postgres -c "ALTER USER postgres WITH PASSWORD '$newPasswordPlain';"

Write-Output "Password reset. Restoring original pg_hba.conf (password auth required again)..."
Copy-Item $backupPath $hbaPath -Force
Restart-Service $service
Start-Sleep -Seconds 3

Write-Output "Done. postgres superuser password has been reset. Auth is back to scram-sha-256."
