@echo off
REM Double-click launcher for the English DE2-115 Iris SVM PC <-> UART Tkinter GUI
setlocal
set "APP=%~dp0pc_demo\iris_fpga_gui.py"

REM Prefer pyw or pythonw so the GUI opens cleanly without a console window
where pyw >nul 2>&1
if %errorlevel%==0 (
    start "" pyw "%APP%"
    exit /b 0
)

where pythonw >nul 2>&1
if %errorlevel%==0 (
    start "" pythonw "%APP%"
    exit /b 0
)

REM Fallback to py or python if windowless launcher is unavailable
where py >nul 2>&1
if %errorlevel%==0 (
    start "" py "%APP%"
    exit /b 0
)

where python >nul 2>&1
if %errorlevel%==0 (
    start "" python "%APP%"
    exit /b 0
)

REM Notify user with a Windows popup if Python 3 is not installed
mshta "javascript:alert('Python 3 was not found on this PC. Please install Python 3 from python.org and double-click this file again.');close();"
exit /b 1
