#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
一条命令跑完全套：自检 → 装缺的依赖 → 抓取 → 生成页面

    python run.py               # 正常更新（首次全量，之后增量）
    python run.py --full        # 强制全量重抓
    python run.py --dry         # 只做环境自检，不抓
    python run.py --no-install  # 缺依赖只报告，不自动装

给 AI 助手看的最短路径就是：跑这个，看输出。
"""
import argparse
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "scripts")
DATA = os.path.join(HERE, "data", "cn_regs.jsonl")
# 页面文件名带数据版本（中国医疗器械法规全集_V2026-11-19.html），跑完按最新时间挑
def latest_html():
    cands = glob.glob(os.path.join(HERE, "中国医械法规库_*.html"))
    if not cands:
        cands = glob.glob(os.path.join(HERE, "中国医械法规库.html"))
    return max(cands, key=os.path.getmtime) if cands else os.path.join(HERE, "(未生成)")
PY = sys.executable


def log(m):
    print(m, flush=True)


def step(title):
    print("\n" + "=" * 58)
    print(" " + title)
    print("=" * 58, flush=True)


def call(args, allow_fail=False, cwd=None):
    """跑子脚本，实时把输出透出去"""
    r = subprocess.run([PY] + args, cwd=cwd or HERE)
    if r.returncode != 0 and not allow_fail:
        return False
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser(description="中国医械法规库 · 一键更新")
    ap.add_argument("--full", action="store_true", help="强制全量重抓（耗时取决于官网与网络）")
    ap.add_argument("--dry", action="store_true", help="只自检，不抓取")
    ap.add_argument("--no-install", action="store_true", help="缺依赖只报告，不自动装")
    a = ap.parse_args()

    # ---------- 1. 自检 ----------
    step("第 1 步 / 4：检查环境")
    # v1.0.2: 所有入口共用同一真实启动检查；失败绝不进入抓取。
    check_args = [os.path.join(SCRIPTS, "check_env.py")]
    if not a.no_install:
        check_args.append("--install")
    if not call(check_args):
        log("\n环境未就绪，已停止，未开始抓取。请把上面的错误交给 AI 助手或维护人。")
        return 2

    if a.dry:
        log("\n(--dry 只自检) 环境没问题，去掉 --dry 就会开始抓取。")
        return 0

    # ---------- 2. 抓取 ----------
    step("第 2 步 / 4：抓取官方最新法规")
    log("本分发不带历史底数据；首次全量耗时取决于官网与网络，可能超过25分钟。")
    log("保留自己的正常历史数据后再运行走增量；已有有效记录始终保留。")
    log("实际模式以抓取脚本的决策输出为准；--full 始终强制全量。")

    fetch_args = [os.path.join(SCRIPTS, "update.py"), "--data", DATA]
    if a.full:
        fetch_args.append("--full")
    if not call(fetch_args):
        log("\n抓取程序运行失败，已停止。请检查上面的程序或环境错误。")
        return 2

    # ---------- 3. 监管动态 ----------
    step("第 3 步 / 4：抓监管动态（飞检、行政处罚、监督抽检、停产整改）")
    notice_py = os.path.join(HERE, "notice_watch.py")
    if not os.path.exists(notice_py):
        log("包内缺少 notice_watch.py，已停止，请重新取得完整程序。")
        return 2
    if not call([notice_py, "watch", "--days", "365"]):
        log("监管动态程序运行失败，已停止。请检查上面的程序或环境错误。")
        return 2

    # ---------- 4. 生成页面 ----------
    step("第 4 步 / 4：生成页面")
    if not call([os.path.join(SCRIPTS, "build.py"), "--data", DATA]):
        log("\n生成页面失败。")
        return 2

    print("\n" + "=" * 58)
    log("全部完成")
    log(f"  页面：{latest_html()}")
    log(f"  数据：{DATA}")
    log("  双击页面就能看，断网也能用。")
    print("=" * 58)
    return 0


if __name__ == "__main__":
    sys.exit(main())
