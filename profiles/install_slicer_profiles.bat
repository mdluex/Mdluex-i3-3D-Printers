@echo off
rem Mdluex i3 - install the "Mdluex" printer brand into Orca-based slicers
rem (Orca Slicer, Bambu Studio, Anycubic Slicer Next, Elegoo Slicer, ...).
rem It lists the slicers found on this PC and asks which ones to use.
rem   install_slicer_profiles.bat            install
rem   install_slicer_profiles.bat -Uninstall remove the Mdluex printer again
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\Install-MdluexProfiles.ps1" %*
