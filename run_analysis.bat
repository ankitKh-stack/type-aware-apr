@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set EXP=20261126T212103Z

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: .venv not found. Run setup.bat first.
    exit /b 1
)
if not exist "results\experiments\%EXP%\plan.json" (
    echo ERROR: the report's experiment results are missing: results\experiments\%EXP%
    exit /b 1
)
if not exist "results\analysis" mkdir "results\analysis"

echo [1/2] Statistical analysis of the report's experiment %EXP% (no API calls).
".venv\Scripts\python.exe" -m src.analyze --results results --experiment %EXP% ^
    --key experiments\stage6\review_key.csv --labels experiments\stage6\consensus.csv ^
    --reviewers experiments\stage6\labels_Ankit_Kharel.csv experiments\stage6\labels_pravesh_bhandari.csv ^
    > results\analysis\stage7-results.md
if errorlevel 1 (
    echo FAILED - see the messages above.
    exit /b 1
)
echo       Written: results\analysis\stage7-results.md

echo [2/2] Summary of the most recent experiment (for example the demo run).
".venv\Scripts\python.exe" -m src.summarize latest --bugs-n 10 %*
if errorlevel 1 (
    echo FAILED - see the messages above.
    exit /b 1
)
echo DONE. Report tables and tests: results\analysis\stage7-results.md
