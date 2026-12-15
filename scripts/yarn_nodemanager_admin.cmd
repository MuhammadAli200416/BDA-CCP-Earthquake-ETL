@echo off
rem Starts the YARN NodeManager. Run by the scheduled task "BDA_YARN_NodeManager" (admin rights).
set "JAVA_HOME=C:\Java\jdk"
set "HADOOP_HOME=C:\hadoop-3.3.6"
set "PATH=C:\Java\jdk\bin;C:\hadoop-3.3.6\bin;%PATH%"
if not exist "D:\PROJECTS\BDA_CCP\logs" mkdir "D:\PROJECTS\BDA_CCP\logs"
call C:\hadoop-3.3.6\bin\yarn.cmd nodemanager > "D:\PROJECTS\BDA_CCP\logs\nodemanager.log" 2>&1
