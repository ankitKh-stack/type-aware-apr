@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set PYTHONUTF8=1
set FAILED=0

echo ============================================================
echo  type-aware-apr: full reproducibility workflow (run_all.bat)
echo ============================================================

echo.
echo [0/4] Checking the environment
if not exist ".venv\Scripts\python.exe" (
    echo   FAIL: .venv not found. Run setup.bat first.
    exit /b 1
)
if not exist ".env" (
    echo   FAIL: .env not found. Run setup.bat, then paste your DeepSeek API key into .env.
    exit /b 1
)
findstr /r /c:"^DEEPSEEK_API_KEY=..*" .env >nul
if errorlevel 1 (
    echo   FAIL: DEEPSEEK_API_KEY in .env is empty. Paste your key after DEEPSEEK_API_KEY=
    exit /b 1
)
docker info >nul 2>nul
if errorlevel 1 (
    echo   FAIL: Docker is not running. Start Docker Desktop and try again.
    exit /b 1
)
docker image inspect pyter >nul 2>nul
if errorlevel 1 (
    echo   FAIL: the pyter Docker image is missing. See REPRODUCIBILITY.md, step 2.
    exit /b 1
)
echo   OK: .venv, .env with a key, Docker running, pyter image present.

echo.
echo [1/4] Unit tests (no Docker, no API)
".venv\Scripts\python.exe" -m unittest discover -s tests
if errorlevel 1 (set S1=FAILED& set FAILED=1) else (set S1=OK)

echo.
echo [2/4] End-to-end sample (run.bat: requests-3179, condition C1, 3 trials)
call run.bat
if errorlevel 1 (set S2=FAILED& set FAILED=1) else (set S2=OK)

echo.
echo [3/4] Demo experiment (run_experiment_demo.bat: requests-3179, C0-C4, 1 trial)
call run_experiment_demo.bat
if errorlevel 1 (set S3=FAILED& set FAILED=1) else (set S3=OK)

echo.
echo [4/4] Analysis (run_analysis.bat: reproduces the report's tables and tests)
call run_analysis.bat
if errorlevel 1 (set S4=FAILED& set FAILED=1) else (set S4=OK)

echo.
echo ============================================================
echo  Summary
echo ============================================================
echo  [1] Unit tests ............ !S1!
echo  [2] End-to-end sample ..... !S2!   output: results\^<run id^>\  (run.log, trial_k\call_n\), results\^<run id^>.jsonl
echo  [3] Demo experiment ....... !S3!   output: results\experiments\^<experiment id^>\ (plan.json, progress.jsonl, summary.json)
echo  [4] Analysis .............. !S4!   output: results\analysis\stage7-results.md
echo  Example trace of one run: examples\  (see REPRODUCIBILITY.md)
echo  The full 150-run experiment is not part of run_all: use run_experiment.bat.
if "%FAILED%"=="1" (
    echo  RESULT: at least one stage FAILED - see the messages above.
    exit /b 1
)
echo  RESULT: all stages succeeded.
exit /b 0
