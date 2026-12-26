@echo off
setlocal
echo Star Seat Link - Windows controller check
echo Read-only. No modifier commands or profile changes.
echo.
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; try { $devices = @(Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match '^USB\\VID_231D&PID_[0-9A-F]{4}\\' }); Write-Host ('VKB USB devices: ' + $devices.Count); foreach ($dev in $devices) { Write-Host ('  ' + $dev.Status + '  ' + $dev.FriendlyName + '  ' + ($dev.InstanceId.Split([char]92)[1])) } } catch { Write-Host 'USB lookup unavailable. Check Game Controllers below.' }; try { $ports = [System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners(); $open = @($ports | Where-Object { $_.Port -eq 2942 -and $_.Address.ToString() -in '127.0.0.1','0.0.0.0' }).Count -gt 0; Write-Host ('Star Citizen (optional) port 2942 listening: ' + $open) } catch { Write-Host 'Could not check listening ports.' }"
echo.
echo Star Seat Link writes modifiers over HID and does not need VKB-Link.
echo In Game Controllers select the test stick, then Properties, then Test.
echo Press and release one spare button. Note its number and controller name.
echo If this is an attached SEM, select its parent Gladiator.
start "" control.exe joy.cpl
pause
