#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v1.0.2: 同解释器补缺，真实离线启动验收；失败阻止业务入口。"""
import argparse
import importlib.metadata
import os
import subprocess
import sys

MIN_PY = (3, 10)
MIRROR = 'https://pypi.tuna.tsinghua.edu.cn/simple'
# 仅供缺失组件首次安装；已有可运行组件不强制升级。
DEFAULT_PACKAGES = {'scrapling': 'scrapling[fetchers]==0.5',
                    'patchright': 'patchright==1.64.3', 'playwright': 'playwright==1.64.1'}
BROWSER_CMD = [sys.executable, '-m', 'patchright', 'install', 'chromium']
PROBE = "from scrapling.fetchers import StealthySession\nwith StealthySession(headless=True) as session:\n    pass\nprint('STEALTH_OFFLINE_OK')"
LAST_ERROR = ''


def child(args, timeout=120):
    return subprocess.run([sys.executable] + args, capture_output=True,
                          text=True, encoding='utf-8', errors='replace', timeout=timeout)


def missing_components():
    missing = []
    for name, package in DEFAULT_PACKAGES.items():
        try:
            r = child(['-c', 'import ' + name])
            if r.returncode:
                missing.append(package)
        except (OSError, subprocess.TimeoutExpired):
            missing.append(package)
    # 组件的顶层可导入不等于 fetchers 的传递依赖完整。
    if not missing:
        r = child(['-c', 'from scrapling.fetchers import StealthySession'])
        if r.returncode:
            try:
                version = importlib.metadata.version('scrapling')
            except importlib.metadata.PackageNotFoundError:
                version = '0.5'
            missing.append('scrapling[fetchers]==' + version)
    return missing


def has_browser():
    """按实际 StealthySession/patchright 配置启动并关闭，不请求任何站点。

    缓存位置、当前 revision、坏文件、运行库问题均交给真实启动判断，
    不扫描目录，也不以浏览器文件存在代替可用性。子进程保证补装后不读旧 import。
    """
    global LAST_ERROR
    try:
        r = child(['-c', PROBE], timeout=90)
        LAST_ERROR = (r.stderr or r.stdout).strip()
        return r.returncode == 0 and 'STEALTH_OFFLINE_OK' in r.stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        LAST_ERROR = str(e)
        return False


def run_install(cmd, what, fallback=None):
    print('\n正在联网下载/安装：' + what, flush=True)
    try:
        r = subprocess.run(cmd, timeout=1800)
        if r.returncode and fallback:
            print('镜像未成功，改试官方源。', flush=True)
            r = subprocess.run(fallback, timeout=1800)
        if r.returncode:
            print('安装失败：请检查网络、磁盘空间或公司的下载限制；未开始抓取。')
            return False
        return True
    except (OSError, subprocess.TimeoutExpired) as e:
        print('安装未完成：' + str(e))
        return False


def ensure_environment(install=False):
    print('Python: ' + sys.version.split()[0] + ' (' + sys.executable + ')', flush=True)
    if sys.version_info < MIN_PY:
        print('需要 Python 3.10 或以上；Windows 请双击 启动.bat 自动准备独立运行时，不必改系统 Python。')
        return False
    missing = missing_components()
    if missing:
        print('缺少或无法导入的组件：' + ', '.join(missing), flush=True)
        if not install:
            return False
        if child(['-m', 'pip', '--version']).returncode:
            print('此 Python 没有 pip；Windows 请双击 启动.bat 自动回退到便携运行时，不修改系统 Python。')
            return False
        cmd = [sys.executable, '-m', 'pip', 'install'] + missing
        if not run_install(cmd + ['-i', MIRROR], 'Python 抓取组件', cmd):
            return False
        if missing_components():
            print('安装后组件复验未通过；未开始抓取。')
            return False
    if has_browser():
        print('离线启动并关闭 StealthySession：通过。', flush=True)
        return True
    print('浏览器实际启动失败（不是只检查目录）：\n' + LAST_ERROR[-4000:], flush=True)
    if not install:
        return False
    if not run_install(BROWSER_CMD, '与当前 patchright 匹配的 Chromium'):
        return False
    if not has_browser():
        print('下载后离线启动复验仍失败；未开始抓取。\n' + LAST_ERROR[-4000:])
        print('可能是浏览器损坏、系统运行库/安全软件限制或网络下载不完整。请把上面的错误交给 AI 助手或维护人。')
        return False
    print('安装后离线启动并关闭复验：通过。', flush=True)
    return True


def main():
    ap = argparse.ArgumentParser(description='中国医械法规库 · 真实环境自检（不抓站）')
    ap.add_argument('--install', action='store_true', help='联网补缺后重新实际启动验收')
    args = ap.parse_args()
    try:
        ok = ensure_environment(args.install)
    except (OSError, subprocess.TimeoutExpired) as e:
        print('环境检查未完成：' + str(e))
        ok = False
    if not ok:
        print('环境未就绪，已停止。普通用户请双击 启动.bat；AI 请运行 run.py 自动补缺。')
    return 0 if ok else 2


if __name__ == '__main__':
    sys.exit(main())
