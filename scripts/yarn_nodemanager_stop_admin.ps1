# Stops the YARN NodeManager. Run with admin rights by stop_demo.cmd.
Get-CimInstance Win32_Process -Filter "Name='java.exe'" |
  Where-Object { $_.CommandLine -match 'nodemanager' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
