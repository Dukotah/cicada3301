@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Cicada 3301 / LP2 - Round 53 (C29) G1 MEGA_PLUS (RTX 4060 NVRTC)
echo ========================================================================
echo   Cicada 3301 / LP2 - Round 53 Lane G1 MEGA_PLUS (FULLEST MODE)
echo   NVRTC CUDA Backend (MSVC / cl.exe NOT required!)
echo   Resumable: you can safely close and re-run this .bat anytime.
echo ========================================================================
echo.
python -u "%~dp0run_g1_gpu.py" --preset mega_plus
echo.
echo ========================================================================
if errorlevel 1 (
    echo [ERROR] Script exited with error code %errorlevel%.
) else (
    echo [DONE] Send results\g1_report.txt and results\g1_results.json!
)
echo ========================================================================
pause
