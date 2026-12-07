@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if errorlevel 1 exit /b %errorlevel%
set "FCROOT=C:\Users\dgium\Documents\__Apps\_temp builds\FreeCAD-Plus"
set "TEMP=%FCROOT%\temp"
set "TMP=%FCROOT%\temp"
set "PATH=%FCROOT%\dependencies\LibPack-1.1.0-v3.1.1.3-Release\bin;%FCROOT%\dependencies\LibPack-1.1.0-v3.1.1.3-Release\lib;%PATH%"
"%FCROOT%\tools\cmake-3.31.6-windows-x86_64\bin\cmake.exe" --build "%FCROOT%\build" --target Part --parallel 4
exit /b %errorlevel%
