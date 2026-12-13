@echo off
chcp 65001 >nul
title 紫易摄影工作室 - 重新生成站点
rem ============================================================
rem  紫易摄影工作室 · 一键生成站点
rem
rem  把照片放进 assets/images/<分类>/<日期>/ 之后，
rem  双击本文件即可重新生成全部页面并打开预览。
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
echo 正在生成...
echo.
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
pause
