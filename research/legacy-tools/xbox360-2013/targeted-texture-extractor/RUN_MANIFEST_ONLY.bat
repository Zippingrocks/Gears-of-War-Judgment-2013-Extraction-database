@echo off
setlocal EnableExtensions
set "ROOT=D:\New folder\Gears of War Franchise Ripping\Gears of War - Judgment (USA, Europe) (En,Fr,Es,Nl,No,Da,Fi,Zh,Ko,Pl,Ru,Cs)\GearGame\CookedXbox360"
py -3 "%~dp0gowj_targeted_asset_dump.py" --root "%ROOT%" --manifest-only
pause
