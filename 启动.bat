@echo off
setlocal DisableDelayedExpansion
rem v1.0.2: runtime and pip only; run.py owns dependency/browser checks.
cd /d "%~dp0"
chcp 65001 >nul 2>nul
title 中国医疗器械法规库
echo.
echo  ==========================================================
echo    中国医疗器械法规库 .
echo    首次运行会联网准备环境，耗时取决于网络 .
echo    准备失败会停止，不继续抓取 .
echo  ==========================================================
echo.
set "PYEXE="
set "PYARG="
if not exist "%~dp0runtime\python.exe" goto :try_py
"%~dp0runtime\python.exe" -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul
if errorlevel 1 goto :try_py
set "PYEXE=%~dp0runtime\python.exe"
goto :check_pip
:try_py
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul
if errorlevel 1 goto :try_python
set "PYEXE=py"
set "PYARG=-3"
goto :check_pip
:try_python
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul
if errorlevel 1 goto :portable
set "PYEXE=python"
goto :check_pip
:check_pip
"%PYEXE%" %PYARG% -m pip --version >nul 2>nul
if not errorlevel 1 goto :run
rem Do not install pip into an existing system Python.
:portable
set "PYARG="
set "PYEXE=%~dp0runtime\python.exe"
set "RUNTIME_DIR=%~dp0runtime"
if exist "%PYEXE%" "%PYEXE%" -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul
if exist "%PYEXE%" if not errorlevel 1 goto :portable_pip
rem Keep a broken/older runtime intact, use a new local fallback directory.
set "RUNTIME_DIR=%~dp0runtime-v102"
set "PYEXE=%~dp0runtime-v102\python.exe"
if exist "%PYEXE%" "%PYEXE%" -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul
if exist "%PYEXE%" if not errorlevel 1 goto :portable_pip
if not exist "%RUNTIME_DIR%" mkdir "%RUNTIME_DIR%"
if errorlevel 1 goto :fail
set "PYZIP=%RUNTIME_DIR%\python-download.zip"
curl -L --fail --max-time 300 -o "%PYZIP%" "https://registry.npmmirror.com/-/binary/python/3.11.9/python-3.11.9-embed-amd64.zip"
if not errorlevel 1 goto :extract
curl -L --fail --max-time 300 -o "%PYZIP%" "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip"
if errorlevel 1 goto :fail
:extract
powershell -NoProfile -Command "Expand-Archive -LiteralPath $env:PYZIP -DestinationPath $env:RUNTIME_DIR -Force"
if errorlevel 1 goto :fail
del "%PYZIP%" >nul 2>nul
powershell -NoProfile -Command "$p=Join-Path $env:RUNTIME_DIR 'python311._pth'; $s=[IO.File]::ReadAllText($p).Replace('#import site','import site'); [IO.File]::WriteAllText($p,$s,[Text.Encoding]::ASCII)"
if errorlevel 1 goto :fail
:portable_pip
"%PYEXE%" -m pip --version >nul 2>nul
if not errorlevel 1 goto :run
curl -L --fail --max-time 300 -o "%RUNTIME_DIR%\get-pip.py" "https://bootstrap.pypa.io/get-pip.py"
if errorlevel 1 goto :fail
"%PYEXE%" "%RUNTIME_DIR%\get-pip.py" --no-warn-script-location
if errorlevel 1 goto :fail
"%PYEXE%" -m pip --version >nul 2>nul
if errorlevel 1 goto :fail
:run
echo  [环境] 使用解释器：%PYEXE% %PYARG% .
echo  [提示] 缺失依赖将安装到该 Python 环境，可能是系统 Python。 .
echo  [提示] 浏览器使用默认缓存或已有自定义缓存，不修改系统或代理配置。 .
echo  [运行] 由 run.py 统一自检、补缺及执行；--dry 只检查环境。 .
set "DRY_RUN="
for %%A in (%*) do if "%%~A"=="--dry" set "DRY_RUN=1"
"%PYEXE%" %PYARG% "%~dp0run.py" %*
if errorlevel 1 goto :fail
if defined DRY_RUN goto :dry_done
echo.
echo  完成。正在打开页面... .
set "LATEST="
for /f "delims=" %%F in ('dir /b /a-d /o-d "%~dp0中国医械法规库_*.html" 2^>nul') do if not defined LATEST set "LATEST=%%F"
if defined LATEST goto :open_latest
if not exist "%~dp0中国医械法规库.html" goto :no_page
echo  页面文件：%~dp0中国医械法规库.html .
start "" "%~dp0中国医械法规库.html"
goto :done
:open_latest
echo  页面文件：%~dp0%LATEST% .
start "" "%~dp0%LATEST%"
goto :done
:no_page
echo  未找到生成的页面，请将上方输出交给维护人。 .
goto :fail
:dry_done
echo.
echo  环境检查完成。未抓取站点，也不打开页面。 .
:done
timeout /t 3 >nul 2>nul
if errorlevel 1 powershell -NoProfile -Command "Start-Sleep -Seconds 3"
exit /b 0
:fail
echo.
echo  安装、检查或更新失败，已停止。 .
echo  先前成功的依赖安装可能已写入所选 Python 环境，不会自动回滚。 .
echo  请检查网络和磁盘空间，把上方错误交给 AI 助手或维护人。 .
if not defined NO_PAUSE pause
exit /b 1
