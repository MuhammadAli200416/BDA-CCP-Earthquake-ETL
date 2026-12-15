# Stops the YARN NodeManager. Run by the scheduled task "BDA_YARN_NodeManager_Stop" (admin rights).
Get-CimInstance Win32_Process -Filter "Name='java.exe'" |
  Where-Object { $_.CommandLine -match 'nodemanager' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
