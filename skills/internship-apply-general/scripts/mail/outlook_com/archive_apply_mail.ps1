# Move application confirmation emails out of the Inbox in classic Outlook (COM) after a run.
# Touches ONLY: Greenhouse security-code emails, "Thank you for applying" confirmations, LinkedIn / Handshake
# "application sent" notices received within -Hours. Always run with -DryRun first and check the list.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mail\outlook_com\archive_apply_mail.ps1 [-Hours 6] [-Folder Archive] [-DryRun]
param([int]$Hours = 6, [string]$Folder = 'Archive', [switch]$DryRun)
$ErrorActionPreference = 'Stop'
$ns = (New-Object -ComObject Outlook.Application).GetNamespace('MAPI')
$inbox = $ns.GetDefaultFolder(6)
$archive = $null
foreach ($f in $inbox.Parent.Folders) { if ($f.Name -eq $Folder) { $archive = $f; break } }
if (-not $archive) { Write-Output "FOLDER_NOT_FOUND: $Folder (existing folders below; pass -Folder <name>)"; foreach ($f in $inbox.Parent.Folders) { Write-Output (' - ' + $f.Name) }; exit 1 }
$cutoff = (Get-Date).AddHours(-$Hours)
$patterns = @('Security code for your application*', 'Thank you for applying*', 'Thanks for applying*', '*your application was sent to*', '*application was submitted*', 'Application sent to*', 'Thank you for your interest*', '*application has been received*')
$targets = @()
$items = $inbox.Items
$items.Sort('[ReceivedTime]', $true)
$m = $items.GetFirst()   # GetFirst/GetNext: foreach over a sorted COM collection can return nothing
while ($m -ne $null -and $m.ReceivedTime -ge $cutoff) {
    foreach ($p in $patterns) { if ($m.Subject -like $p) { $targets += $m; break } }
    $m = $items.GetNext()
}
"{0} matching email(s) -> {1}" -f $targets.Count, $archive.Name
foreach ($t in $targets) {
    '{0:yyyy-MM-dd HH:mm} | {1} | {2}' -f $t.ReceivedTime, $t.SenderName, $t.Subject
    if (-not $DryRun) { [void]$t.Move($archive) }
}
if ($DryRun) { 'DRY RUN: nothing moved' } else { 'MOVED' }
