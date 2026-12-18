@echo off
cd /d "%~dp0"

where py >nul 2>nul
if not errorlevel 1 (
    py main.py
) else (
    where python >nul 2>nul
    if not errorlevel 1 (
        python main.py
    ) else (
        echo لم يتم العثور على Python 3. نزّل وثبّت Python 3 من https://www.python.org/downloads/ ثم شغّل هذا الملف مرة أخرى.
        pause
        exit /b 1
    )
)

pause
