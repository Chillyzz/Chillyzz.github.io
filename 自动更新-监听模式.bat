@echo off
chcp 65001 >nul
title 紫易摄影工作室 - 自动监听模式
rem ============================================================
rem  紫易摄影工作室 · 自动监听模式
rem
rem  双击后窗口保持打开：往 assets/images/<分类>/<日期>/ 丢照片，
rem  脚本会自动重新生成页面，不用再手动运行。
rem  关闭窗口或按 Ctrl+C 即停止。
rem ============================================================
cd /d "%~dp0"

echo.
echo ============================================================
echo   自动监听模式：目录一有变化就重新生成
echo ============================================================
echo.
echo   可以直接往这些文件夹里放照片：
echo.
echo     assets\images\易与爱情\  婚礼 / 订婚 / 领证 / 求婚
echo     assets\images\易与日常\  毕业照 / 亲子 / 汉服 / 街拍 / 景色 /
echo                              旅拍 / 小宝宝 / 新中式 / 生日宴
echo     assets\images\易与胶片\  作品文件夹直接放在这里
echo     assets\images\易与活动\  作品文件夹直接放在这里
echo     assets\images\易与视频\  直接放 .mp4 文件
echo.
echo   每个分类下再建一个"作品"文件夹，名字建议用拍摄日期（可以带地点）：
echo     2026-12-25-上海崇明     或     2026-12-25
echo   例如 assets\images\易与爱情\婚礼\2026-12-25-上海崇明\
echo   再把这次拍摄的照片放进去（1.jpg、2.jpg ...）。
echo   名字不带日期的（如 汉服精修）也可以，会排在带日期的作品之后。
echo.
echo   放好就会自动生成。关闭本窗口即停止。
echo ============================================================
echo.

set "PY="
for /f "delims=" %%i in ('where python 2^>nul') do if not defined PY set "PY=%%i"
if not defined PY for /f "delims=" %%i in ('where py 2^>nul') do if not defined PY set "PY=%%i"

if not defined PY (
  echo [!] 没有找到 Python。
  echo     安装：https://www.python.org/downloads/ （勾选 Add Python to PATH）
  echo.
  pause
  exit /b 1
)

"%PY%" build.py --watch

echo.
echo 监听已停止。
pause
