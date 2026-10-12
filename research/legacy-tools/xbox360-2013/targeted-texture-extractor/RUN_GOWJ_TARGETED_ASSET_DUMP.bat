@echo off
setlocal EnableExtensions
chcp 65001 >nul
title GOW Judgment MP_Skyline High-Resolution Texture Dump

set "ROOT=D:\New folder\Gears of War Franchise Ripping\Gears of War - Judgment (USA, Europe) (En,Fr,Es,Nl,No,Da,Fi,Zh,Ko,Pl,Ru,Cs)\GearGame\CookedXbox360"
set "SCRIPT=%~dp0gowj_targeted_asset_dump.py"
set "REQ=%~dp0requirements.txt"

cls
echo ============================================================================
echo  GOW Judgment MP_Skyline targeted high-resolution texture extractor
echo ============================================================================
echo.
echo Source:
echo   %ROOT%
echo.
echo Output:
echo   %ROOT%\textures_dump
echo.

if not exist "%ROOT%\MP_Skyline.xxx" (
    echo ERROR: MP_Skyline.xxx was not found directly in the source folder.
    echo The Python extractor can search subfolders, but the source root itself must exist.
    echo.
    if not exist "%ROOT%\" echo ERROR: Source root does not exist.
    pause
    exit /b 2
)

if not exist "%ROOT%\Textures.tfc" (
    echo ERROR: Textures.tfc was not found directly in the source folder.
    echo Place the matching Judgment Textures.tfc there and run this BAT again.
    echo.
    pause
    exit /b 3
)

if not exist "%SCRIPT%" (
    echo ERROR: Extractor script is missing:
    echo   %SCRIPT%
    pause
    exit /b 4
)

if not exist "%~dp0GOWJ_LZX_X64.dll" (
    echo ERROR: Native Xbox LZX decoder is missing:
    echo   %~dp0GOWJ_LZX_X64.dll
    pause
    exit /b 5
)

where py >nul 2>&1
if errorlevel 1 (
    echo ERROR: The Python launcher ^(py.exe^) was not found.
    echo Install 64-bit Python 3, then run this BAT again.
    pause
    exit /b 6
)

py -3 -c "import PIL, numpy" >nul 2>&1
if errorlevel 1 (
    echo Installing required Python packages...
    py -3 -m pip install --user -r "%REQ%"
    if errorlevel 1 (
        echo ERROR: Python dependencies could not be installed.
        pause
        exit /b 7
    )
)

echo Starting complete dump. The original game files will not be modified.
echo.
py -3 "%SCRIPT%" --root "%ROOT%"
set "RC=%ERRORLEVEL%"

echo.
echo ============================================================================
if "%RC%"=="0" (
    echo  COMPLETE - all selected texture mips decoded successfully.
) else if "%RC%"=="1" (
    echo  COMPLETE WITH SOME UNRESOLVED ASSETS.
    echo  Review textures_dump\Reports\FAILED_OR_UNRESOLVED_TEXTURES.json
) else (
    echo  FAILED - exit code %RC%
    echo  Review textures_dump\Reports\RUN_LOG.txt
)
echo ============================================================================
echo.
echo Main high-resolution PNG folder:
echo   %ROOT%\textures_dump\PNG_BEST
echo.
echo Blender-ready normal maps:
echo   %ROOT%\textures_dump\PNG_BLENDER_NORMALS
echo.
echo Reports:
echo   %ROOT%\textures_dump\Reports
echo.
pause
exit /b %RC%
