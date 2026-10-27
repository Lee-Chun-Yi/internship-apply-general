# Read-only: list recent Inbox (+ Junk) mail as JSON for the reply-watch step (interview, OA, rejection, action needed).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mail\outlook_com\recent_mail.ps1 [-Hours 96] [-Chars 600] [-Skip 'regex of senders to ignore']
# Never moves, marks or sends anything. The agent keeps only job-related items and ignores the rest.
param([int]$Hours = 96, [int]$Chars = 600, [string]$Skip = 'Canvas|newsletter|no-reply@calendar')
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ns = (New-Object -ComObject Outlook.Application).GetNamespace('MAPI')
$cut = (Get-Date).AddHours(-$Hours)
$out = @()
foreach ($folder in @($ns.GetDefaultFolder(6), $ns.GetDefaultFolder(23))) {   # Inbox, Junk
    $it = $folder.Items; $it.Sort('[ReceivedTime]', $true); $m = $it.GetFirst()
    while ($m -ne $null -and $m.ReceivedTime -ge $cut) {
        if ($m.SenderName -notmatch $Skip) {
            $b = ($m.Body -replace '\s+', ' ')
            $out += [pscustomobject]@{ folder = $folder.Name; received = $m.ReceivedTime.ToString('yyyy-MM-dd HH:mm'); sender = $m.SenderName; subject = $m.Subject; body = $b.Substring(0, [Math]::Min($Chars, $b.Length)) }
        }
        $m = $it.GetNext()
    }
}
$out | ConvertTo-Json -Depth 3
