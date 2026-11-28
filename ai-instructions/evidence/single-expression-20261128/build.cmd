@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if errorlevel 1 exit /b %errorlevel%
set "ROOT=C:\Users\dgium\Documents\__Apps\_temp builds\FreeCAD-Plus"
set "PATH=%ROOT%\dependencies\LibPack-1.1.0-v3.1.1.3-Release\bin;%ROOT%\tools\ninja;%PATH%"
"%ROOT%\tools\cmake-3.31.6-windows-x86_64\bin\cmake.exe" --build "%ROOT%\build" --target FreeCADGui FreeCADPlusScripts Stylesheets_data --parallel 6
exit /b %errorlevel%
