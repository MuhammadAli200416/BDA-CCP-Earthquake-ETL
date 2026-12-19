@echo off
rem Stops the Hadoop demo: YARN NodeManager (admin prompt), ResourceManager, DataNode and NameNode.
rem Spark sessions and other Java programs are not touched.
title BDA CCP - stopping Hadoop
echo Stopping YARN NodeManager...
powershell -NoProfile -Command "Start-Process powershell.exe -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','D:\PROJECTS\BDA_CCP\scripts\yarn_nodemanager_stop_admin.ps1' -Verb RunAs -WindowStyle Hidden -Wait"
echo Stopping YARN ResourceManager and HDFS...
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | Where-Object { $_.CommandLine -match 'resourcemanager.ResourceManager|datanode.DataNode|namenode.NameNode' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host ('  stopped process ' + $_.ProcessId) }"
timeout /t 5 /nobreak >nul
netstat -ano | findstr /R /C:":9870 .*LISTENING" /C:":8088 .*LISTENING" /C:":8042 .*LISTENING" >nul && (echo Something is still running, wait a few seconds and run this again.) || (echo All Hadoop services are stopped.)
pause
