@echo off
chcp 65001 >nul
title 紫易摄影工作室 - 重新生成站点
rem ============================================================
rem  紫易摄影工作室 · 一键生成站点
rem
rem  把照片放进 assets/images/<分类>/<作品>/ 之后，双击本文件即可。
rem
rem  它只做两件事：
rem    1) 处理新照片        add_watermark.py
rem        · 加防盗水印
rem        · 长边缩到 2000px（顺带把体积压下来）
rem        · 原图自动备份到 ..\ziyi-studio-加水印前-<时间>\
rem        · 已经处理过的照片会自动跳过，绝不会加第二层水印
rem    2) 生成全部页面      build.py
rem ============================================================
cd /d "%~dp0"

echo.
echo ============================================================
echo   紫易摄影工作室 - 重新生成站点
echo ============================================================
echo.

set "PY="
for /f "delims=" %%i in ('where python 2^>nul') do if not defined PY set "PY=%%i"
if not defined PY for /f "delims=" %%i in ('where py 2^>nul') do if not defined PY set "PY=%%i"

if not defined PY (
  echo [!] 没有找到 Python。
  echo.
  echo     本脚本需要 Python 3 才能运行（用于扫描目录、生成网页）。
  echo     安装：打开 https://www.python.org/downloads/ 下载，
  echo     安装时务必勾选 "Add Python to PATH"。
  echo.
  pause
  exit /b 1
)

echo 使用的 Python: %PY%
echo.

echo [1/2] 处理新照片（加水印 + 缩放；已处理过的自动跳过）...
echo ------------------------------------------------------------
"%PY%" add_watermark.py
if errorlevel 1 (
  echo.
  echo     [!] 这一步出错了，但会继续往下执行。
  echo         常见原因是没装 Pillow，运行下面这行安装：
  echo             "%PY%" -m pip install Pillow
)
echo.

echo [2/2] 生成页面...
echo ------------------------------------------------------------
"%PY%" build.py
if errorlevel 1 (
  echo.
  echo [!] 生成失败，请看上面的提示。
  echo     常见原因：分类文件夹名写错，或作品文件夹里没有照片。
  echo     可以先运行这条命令查看扫描结果：
  echo         "%PY%" build.py --list
  echo.
  pause
  exit /b 1
)

echo.
echo 生成完成，正在打开首页...
if exist index.html start "" "index.html"
echo.
echo 如果浏览器没有自动打开，手动双击 index.html 即可。
echo.
echo 提醒：本地改动要生效到线上，还需要推送一次（git push）。
pause
