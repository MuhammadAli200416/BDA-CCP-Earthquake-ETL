@echo off
rem One-click start of the Hadoop demo (HDFS + YARN). Safe to run twice: it skips anything already running.
title BDA CCP - starting Hadoop
set "JAVA_HOME=C:\Java\jdk"
set "HADOOP_HOME=C:\hadoop-3.3.6"
set "PATH=C:\Java\jdk\bin;C:\hadoop-3.3.6\bin;C:\hadoop-3.3.6\sbin;%PATH%"

netstat -ano | findstr /R /C:":9870 .*LISTENING" >nul && (echo HDFS NameNode already running) || (
  echo Starting HDFS NameNode...
  start "HDFS NameNode" /min cmd /c hdfs namenode
  timeout /t 10 /nobreak >nul )

netstat -ano | findstr /R /C:":9864 .*LISTENING" >nul && (echo HDFS DataNode already running) || (
  echo Starting HDFS DataNode...
  start "HDFS DataNode" /min cmd /c hdfs datanode )

netstat -ano | findstr /R /C:":8088 .*LISTENING" >nul && (echo YARN ResourceManager already running) || (
  echo Starting YARN ResourceManager...
  start "YARN ResourceManager" /min cmd /c yarn resourcemanager
  timeout /t 10 /nobreak >nul )

netstat -ano | findstr /R /C:":8042 .*LISTENING" >nul && (echo YARN NodeManager already running) || (
  echo Starting YARN NodeManager - click Yes on the Windows admin prompt...
  powershell -NoProfile -Command "Start-Process cmd.exe -ArgumentList '/c','D:\PROJECTS\BDA_CCP\scripts\yarn_nodemanager_admin.cmd' -Verb RunAs -WindowStyle Minimized" )

echo Waiting for HDFS to be ready...
call hdfs dfsadmin -safemode wait
timeout /t 15 /nobreak >nul
echo.
echo Live services:
call yarn node -list 2>nul | findstr /C:"RUNNING" /C:"Total Nodes"
call hdfs dfs -ls /bda_ccp
echo.
echo Opening the web pages...
start "" http://localhost:9870
start "" http://localhost:8088
echo.
echo Hadoop is running. Leave the minimised windows open. To stop everything, double-click stop_demo.cmd.
pause
