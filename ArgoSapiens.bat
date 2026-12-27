@echo off
REM ============================================================
REM  ArgoSapiens - Iniciador rapido
REM ============================================================
REM  Doble click para iniciar ArgoSapiens sin terminal.
REM  Activa el entorno qwen_video, verifica Ollama,
REM  y lanza el servidor.
REM ============================================================

title ArgoSapiens
color 0B

cd /d "%~dp0"

echo.
echo  ============================================================
echo               A R G O   S A P I E N S
echo          Iniciando software de analisis...
echo  ============================================================
echo.

REM --- Paso 1: Buscar Anaconda ---
set "ANACONDA_PATH="

if exist "%USERPROFILE%\anaconda3\Scripts\activate.bat" (
    set "ANACONDA_PATH=%USERPROFILE%\anaconda3"
    goto found_conda
)

if exist "%USERPROFILE%\miniconda3\Scripts\activate.bat" (
    set "ANACONDA_PATH=%USERPROFILE%\miniconda3"
    goto found_conda
)

if exist "%PROGRAMDATA%\anaconda3\Scripts\activate.bat" (
    set "ANACONDA_PATH=%PROGRAMDATA%\anaconda3"
    goto found_conda
)

if exist "%PROGRAMDATA%\miniconda3\Scripts\activate.bat" (
    set "ANACONDA_PATH=%PROGRAMDATA%\miniconda3"
    goto found_conda
)

if exist "C:\anaconda3\Scripts\activate.bat" (
    set "ANACONDA_PATH=C:\anaconda3"
    goto found_conda
)

echo  [ERROR] No se encontro Anaconda instalado.
echo.
echo  ArgoSapiens necesita Anaconda o Miniconda.
echo  Descargalo de: https://www.anaconda.com/download
echo.
pause
exit /b 1

:found_conda
echo  [1/4] Anaconda encontrado en:
echo        %ANACONDA_PATH%
echo.

REM --- Paso 2: Activar qwen_video ---
call "%ANACONDA_PATH%\Scripts\activate.bat" "%ANACONDA_PATH%"
if errorlevel 1 (
    echo  [ERROR] No se pudo inicializar Anaconda.
    pause
    exit /b 1
)

call conda activate qwen_video 2>nul
if errorlevel 1 (
    echo  [ERROR] El entorno 'qwen_video' no existe.
    echo.
    echo  Pide al responsable tecnico que lo cree:
    echo      conda create -n qwen_video python=3.11
    echo      conda activate qwen_video
    echo      pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

echo  [2/4] Entorno 'qwen_video' activado.
echo.

REM --- Paso 3: Verificar Ollama ---
echo  [3/4] Verificando Ollama...

curl -s -o nul http://localhost:11434/api/version --max-time 3 >nul 2>&1
if not errorlevel 1 (
    echo        Ollama ya esta corriendo.
    goto ollama_done
)

echo        Ollama no esta activo. Intentando iniciar...

where ollama >nul 2>&1
if errorlevel 1 (
    echo.
    echo  [AVISO] Ollama no esta instalado.
    echo  El software se abrira pero no podra hacer analisis.
    echo  Instala Ollama desde: https://ollama.com/download
    echo.
    timeout /t 3 >nul
    goto ollama_done
)

start "" /min ollama serve

set /a ATTEMPTS=0
:wait_ollama
timeout /t 1 /nobreak >nul
curl -s -o nul http://localhost:11434/api/version --max-time 1 >nul 2>&1
if not errorlevel 1 goto ollama_ready
set /a ATTEMPTS+=1
if %ATTEMPTS% LSS 8 goto wait_ollama
echo        Ollama no respondio a tiempo. Continuando...
goto ollama_done

:ollama_ready
echo        Ollama iniciado correctamente.

:ollama_done
echo.

REM --- Paso 4: Iniciar servidor ---
echo  [4/4] Iniciando servidor de ArgoSapiens...
echo.
echo  ============================================================
echo   El navegador se abrira automaticamente.
echo.
echo   Para CERRAR ArgoSapiens:
echo      1. Cierra el navegador
echo      2. Presiona Ctrl+C en esta ventana
echo      3. O simplemente cierra esta ventana
echo  ============================================================
echo.

python server.py

if errorlevel 1 (
    echo.
    echo  [ERROR] El servidor termino con error.
    echo  Toma captura de pantalla y compartela con el equipo tecnico.
    echo.
    pause
)
