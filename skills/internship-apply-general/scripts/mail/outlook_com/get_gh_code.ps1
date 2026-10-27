# Read the newest Greenhouse application security code from classic Outlook (COM). Reads ONLY that email.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mail\outlook_com\get_gh_code.ps1 [-Exclude code1,code2] [-MaxAgeMinutes 15]
# Classic Outlook must be running (it syncs only while open).
param([string[]]$Exclude = @(), [int]$MaxAgeMinutes = 15)
$ErrorActionPreference = 'Stop'
$Exclude = @($Exclude | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$ol = New-Object -ComObject Outlook.Application
try { $ol.Session.SendAndReceive($false) } catch {}
$items = $ol.GetNamespace('MAPI').GetDefaultFolder(6).Items   # Inbox
$items.Sort('[ReceivedTime]', $true)
$cutoff = (Get-Date).AddMinutes(-$MaxAgeMinutes)
$m = $items.GetFirst(); $i = 0
while ($m -ne $null -and $i -lt 60 -and $m.ReceivedTime -ge $cutoff) {
    $i++
    if ($m.Subject -like 'Security code for your application*' -and $m.Body -match 'application:\s*([A-Za-z0-9]{8})') {
        $code = $Matches[1]
        if ($Exclude -notcontains $code) {
            [pscustomobject]@{ Code = $code; Subject = $m.Subject; Received = $m.ReceivedTime } | ConvertTo-Json -Compress
            exit 0
        }
    }
    $m = $items.GetNext()
}
Write-Output 'NOT_FOUND'
exit 1
