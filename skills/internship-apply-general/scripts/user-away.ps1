# Prints AWAY, PRESENT or LOCKED for the screen route in reference/bot-checks.md.
# AWAY    = no keyboard/mouse input for at least -IdleMinutes and the desktop is unlocked.
# PRESENT = recent input: the user may be at the computer, so don't take over the screen.
# LOCKED  = the sign-in screen is up: agent-desktop can't drive a locked desktop.
param([int]$IdleMinutes = 10)

Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class UserIdle {
    [StructLayout(LayoutKind.Sequential)]
    struct LASTINPUTINFO { public uint cbSize; public uint dwTime; }
    [DllImport("user32.dll")] static extern bool GetLastInputInfo(ref LASTINPUTINFO plii);
    public static double Seconds() {
        LASTINPUTINFO i = new LASTINPUTINFO();
        i.cbSize = (uint)Marshal.SizeOf(i);
        GetLastInputInfo(ref i);
        return ((uint)Environment.TickCount - i.dwTime) / 1000.0;
    }
}
'@

$idle = [UserIdle]::Seconds()
if (Get-Process -Name LogonUI -ErrorAction SilentlyContinue) { $state = 'LOCKED' }
elseif ($idle -ge $IdleMinutes * 60) { $state = 'AWAY' }
else { $state = 'PRESENT' }
"$state idle_seconds=$([math]::Round($idle))"
