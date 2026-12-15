# One-time setup, must run as Administrator.
# Registers two on-demand tasks (no triggers, nothing at boot):
#   BDA_YARN_NodeManager       - starts the YARN NodeManager with admin rights
#   BDA_YARN_NodeManager_Stop  - stops it
# Remove after the assignment:
#   Unregister-ScheduledTask BDA_YARN_NodeManager -Confirm:$false; Unregister-ScheduledTask BDA_YARN_NodeManager_Stop -Confirm:$false
$user = "$env:USERDOMAIN\$env:USERNAME"
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Days 3)

$start = New-ScheduledTaskAction -Execute "cmd.exe" -Argument '/c "D:\PROJECTS\BDA_CCP\scripts\yarn_nodemanager_admin.cmd"'
Register-ScheduledTask -TaskName "BDA_YARN_NodeManager" -Action $start -Principal $principal -Settings $settings -Force | Out-Null

$stop = New-ScheduledTaskAction -Execute "powershell.exe" -Argument '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "D:\PROJECTS\BDA_CCP\scripts\yarn_nodemanager_stop_admin.ps1"'
Register-ScheduledTask -TaskName "BDA_YARN_NodeManager_Stop" -Action $stop -Principal $principal -Settings $settings -Force | Out-Null

Get-ScheduledTask -TaskName "BDA_YARN_NodeManager*" | Select-Object TaskName, State | Out-File "D:\PROJECTS\BDA_CCP\logs\register_task_result.txt"
