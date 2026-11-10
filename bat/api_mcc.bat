@echo off
setlocal enabledelayedexpansion

REM === Config ===
set APP_NAME=API_MCC
set PY_EXE=python
set ENTRY=C:\sapb1-py\API-MCC\servermcc.py
set LOG_DIR=C:\sapb1-py\API-MCC\logs
set MAX_RETRIES=20
set BACKOFF_BASE=2

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

set RETRY=0
:RESTART

REM === Generar archivo de log diario ===
set TODAY=%date:~6,4%-%date:~3,2%-%date:~0,2%
set CONSOLE_LOG=%LOG_DIR%\console_%APP_NAME%_%TODAY%.log

echo [%date% %time%] Starting %APP_NAME%... >> "%CONSOLE_LOG%" 2>&1
"%PY_EXE%" "%ENTRY%" >> "%CONSOLE_LOG%" 2>&1

set EXITCODE=%ERRORLEVEL%
echo [%date% %time%] %APP_NAME% exited with code %EXITCODE% >> "%CONSOLE_LOG%" 2>&1

if %EXITCODE% EQU 0 (
    echo [%date% %time%] Normal exit. Stopping restart loop. >> "%CONSOLE_LOG%" 2>&1
    goto :END
)

set /a RETRY+=1
if %RETRY% GTR %MAX_RETRIES% (
    echo [%date% %time%] Max retries reached. Giving up. >> "%CONSOLE_LOG%" 2>&1
    goto :END
)

set /a SLEEP=(%BACKOFF_BASE% * %RETRY%)
echo [%date% %time%] Restarting in %SLEEP% seconds (attempt %RETRY%/%MAX_RETRIES%)... >> "%CONSOLE_LOG%" 2>&1

timeout /t %SLEEP% /nobreak >nul
goto :RESTART

:END
echo [%date% %time%] %APP_NAME% stopped. >> "%CONSOLE_LOG%" 2>&1
endlocal
