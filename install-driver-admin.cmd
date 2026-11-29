@echo off
cd /d "%~dp0"
tools\dotnet10\dotnet.exe hid_bridge\bin\Release\net10.0-windows\HIDBridge.dll install
pause
