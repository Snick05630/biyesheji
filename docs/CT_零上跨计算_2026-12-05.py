# -*- coding: utf-8 -*-
"""
CT 零上跨法计算脚本（V2-H05-T16 首例，2026-12-05）

用途：读 STAR-CCM+ 导出的测点监视器 CSV（体积平均 VF 时程），
按阈值盒法换算水位、零上跨法统计透射波高，算 CT = 透射波高 / 设计波高。
配合 staging 里的《V2-H05-T16_结果处理单_2026-12-04.md》第 4 节使用。
CR 不用这个脚本算，走老师 MATLAB（Goda-Suzuki 两点法），见处理单第 3 节。

用法（Mia 自己电脑，Python 3，无需装额外库）：
    python CT_零上跨计算_2026-12-05.py V2-H05-T16_No4.csv
    python CT_零上跨计算_2026-12-05.py V2-H05-T16_No4.csv --t0 18 --t1 28
    python CT_零上跨计算_2026-12-05.py V2-H05-T16_No4.csv --eta
    python CT_零上跨计算_2026-12-05.py --selftest

默认假设（与处理单一致，都可在命令行改）：
  - CSV 第 1 列时间(s)，第 2 列监视器值；表头/单位行自动跳过。
  - 监视器值默认是体积分数 VF（阈值盒 Y 0.4~0.6 m）：水位 eta = 0.4 + 0.2*VF。
    若峰峰值 < 0.06，自动判为已是水位 eta（m），不再换算；可用 --vf / --eta 强制。
  - 稳定窗口默认 18~28 s（处理单 §3 的建议窗口）；窗口内先减均值再做零上跨。
  - 设计波高默认 0.0308 m（V2-H05-T16，h=0.5 m、T=1.6 s）。

输出说明：
  - 透射波高主值取零上跨平均波高 Hmean（与 v1.0 表内“透射波高均值”口径一致，
    例 0.5 m 两列 T=1.8 s 表内透射波高均值 2.4643 cm 即此口径）。
  - 同时给出 H1/3、H1/10、Hmax 供对照；若 Hmean 与 H1/3 差得很大，先看时程图
    是否稳定，不要只取一个数。
  - 自检：窗口前后两半平均波高差 >15% 或平均周期与 T=1.6 s 差 >10% 会报警，
    说明窗口可能取早了（波还没稳），往后挪窗口，不要改别的数。
"""

import argparse
import csv
import math
import sys


def read_series(path):
    """读 CSV，返回 (times, values)。跳过表头/单位行等非数字行。"""
    times, values = [], []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if len(row) < 2:
                continue
            try:
                t = float(row[0])
                v = float(row[1])
            except (TypeError, ValueError):
                continue
            if math.isnan(t) or math.isnan(v):
                continue
            times.append(t)
            values.append(v)
    if len(times) < 10:
        raise ValueError("CSV 里可用的数字行少于 10 行，请检查文件是不是监视器导出的 CSV")
    return times, values


def to_eta(values, mode):
    """VF -> 水位 eta；eta 模式原样返回。返回 (eta_list, used_mode)。"""
    peak_to_peak = max(values) - min(values)
    if mode == "auto":
        # VF 换算后的水位波动幅值约等于波高(厘米级)；VF 本身的峰峰值约为波高/0.2。
        # 峰峰值 < 0.06 m 更像已是水位，直接当 eta 用。
        mode = "eta" if peak_to_peak < 0.06 else "vf"
    if mode == "vf":
        return [0.4 + 0.2 * v for v in values], "vf"
    return list(values), "eta"


def zero_upcrossing_heights(t, eta):
    """零上跨法：返回每波波高列表与平均周期。eta 应已减去窗口均值。"""
    heights = []
    periods = []
    crossings = []
    for i in range(1, len(t)):
        if eta[i - 1] < 0.0 <= eta[i]:
            # 线性插值求过零时刻
            frac = -eta[i - 1] / (eta[i] - eta[i - 1]) if eta[i] != eta[i - 1] else 0.0
            crossings.append(t[i - 1] + frac * (t[i] - t[i - 1]))
    for j in range(1, len(crossings)):
        t0, t1 = crossings[j - 1], crossings[j]
        seg = [e for tt, e in zip(t, eta) if t0 <= tt < t1]
        if len(seg) < 3:
            continue
        heights.append(max(seg) - min(seg))
        periods.append(t1 - t0)
    return heights, periods


def mean_top(values, frac):
    """前 frac 比例大波的平均值，如 H1/3 取 frac=1/3。"""
    if not values:
        return float("nan")
    s = sorted(values, reverse=True)
    k = max(1, int(round(len(s) * frac)))
    return sum(s[:k]) / k


def analyse(path, t0, t1, h_design, period, mode):
    times, values = read_series(path)
    eta_all, used_mode = to_eta(values, mode)
    # 取窗口
    idx = [i for i, tt in enumerate(times) if t0 <= tt <= t1]
    if len(idx) < 50:
        raise ValueError("窗口内数据点少于 50 个，请检查 --t0/--t1 是否在数据时间范围内")
    tw = [times[i] for i in idx]
    ew = [eta_all[i] for i in idx]
    mean_level = sum(ew) / len(ew)
    fluct = [e - mean_level for e in ew]
    heights, periods = zero_upcrossing_heights(tw, fluct)
    if len(heights) < 3:
        raise ValueError("窗口内零上跨波数少于 3 个，窗口可能太短或信号还没起振")
    h_mean = sum(heights) / len(heights)
    h13 = mean_top(heights, 1 / 3)
    h110 = mean_top(heights, 1 / 10)
    h_max = max(heights)
    t_mean = sum(periods) / len(periods) if periods else float("nan")
    # 稳定性自检：窗口前后两半平均波高对比
    half = len(heights) // 2
    first = sum(heights[:half]) / half if half else h_mean
    second = sum(heights[half:]) / (len(heights) - half) if len(heights) - half else h_mean
    drift = abs(second - first) / h_mean if h_mean else 0.0
    return {
        "file": path, "mode": used_mode, "n_points": len(idx),
        "t_window": (tw[0], tw[-1]), "mean_level": mean_level,
        "vf_range": (min(values), max(values)) if used_mode == "vf" else None,
        "n_waves": len(heights), "h_mean": h_mean, "h13": h13,
        "h110": h110, "h_max": h_max, "t_mean": t_mean,
        "ct_mean": h_mean / h_design, "ct_13": h13 / h_design,
        "drift": drift, "period_err": abs(t_mean - period) / period if period else 0.0,
        "period": period, "h_design": h_design,
    }


def selftest():
    """合成正弦波自检：H=0.0214 m、T=1.6 s、dt=0.02 s、30 s，VF 形式写出再算回。"""
    import os
    import tempfile
    h_true, t_true = 0.0214, 1.6
    rows = []
    tt = 0.0
    while tt <= 30.0 + 1e-9:
        eta = 0.5 + (h_true / 2) * math.sin(2 * math.pi * tt / t_true)
        vf = (eta - 0.4) / 0.2
        rows.append((round(tt, 2), round(vf, 6)))
        tt += 0.02
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
        f.write("Time,Volume Average of Volume Fraction of Water\n")
        f.write("s,-\n")
        for a, b in rows:
            f.write("%s,%s\n" % (a, b))
        tmp = f.name
    try:
        r = analyse(tmp, 18, 28, 0.0308, 1.6, "auto")
    finally:
        os.unlink(tmp)
    ok_h = abs(r["h_mean"] - h_true) / h_true < 0.02
    ok_ct = abs(r["ct_mean"] - 0.6950) / 0.6950 < 0.02
    ok_t = abs(r["t_mean"] - t_true) / t_true < 0.02
    print("自检：Hmean=%.5f m（真值 %.4f） CT=%.4f（真值 0.6950） 平均周期=%.3f s 波数=%d"
          % (r["h_mean"], h_true, r["ct_mean"], r["t_mean"], r["n_waves"]))
    print("自检通过" if (ok_h and ok_ct and ok_t) else "自检未通过，请勿使用")
    return 0 if (ok_h and ok_ct and ok_t) else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="CT 零上跨法计算（V2-H05-T16）")
    p.add_argument("csv", nargs="?", help="STAR-CCM+ 导出的测点监视器 CSV")
    p.add_argument("--t0", type=float, default=18.0, help="稳定窗口起点(s)，默认 18")
    p.add_argument("--t1", type=float, default=28.0, help="稳定窗口终点(s)，默认 28")
    p.add_argument("--h-design", type=float, default=0.0308, help="设计波高(m)，默认 0.0308")
    p.add_argument("--period", type=float, default=1.6, help="周期(s)，默认 1.6")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--vf", dest="mode", action="store_const", const="vf",
                      help="强制按 VF 换算 eta=0.4+0.2*VF")
    mode.add_argument("--eta", dest="mode", action="store_const", const="eta",
                      help="强制按水位(m)直接算")
    p.add_argument("--selftest", action="store_true", help="合成波自检")
    p.set_defaults(mode="auto")
    args = p.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.csv:
        p.error("请给出 CSV 文件，或用 --selftest 自检")
    r = analyse(args.csv, args.t0, args.t1, args.h_design, args.period, args.mode)
    print("文件：%s（按 %s 计）" % (r["file"], "VF 换算" if r["mode"] == "vf" else "水位"))
    print("窗口：%.2f~%.2f s，共 %d 点；窗口平均水位 %.4f m" % (
        r["t_window"][0], r["t_window"][1], r["n_points"], r["mean_level"]))
    if r["vf_range"]:
        print("窗口内 VF：最小 %.4f，最大 %.4f" % r["vf_range"])
    print("零上跨波数：%d，平均周期 %.3f s（设计 T=%.2f s）" % (
        r["n_waves"], r["t_mean"], r["period"]))
    print("透射波高：平均波 Hmean=%.5f m，H1/3=%.5f m，H1/10=%.5f m，Hmax=%.5f m" % (
        r["h_mean"], r["h13"], r["h110"], r["h_max"]))
    print("CT（设计波高 %.4f m）：CT_mean=%.4f，CT_1/3=%.4f" % (
        r["h_design"], r["ct_mean"], r["ct_13"]))
    print("目标对照：CT 目标 0.6950，目标透射波高约 0.0214 m；"
          "CT_mean 相对误差 %.1f%%" % (abs(r["ct_mean"] - 0.6950) / 0.6950 * 100))
    if r["drift"] > 0.15:
        print("提醒：窗口前后两半平均波高差 %.0f%%，波可能还没稳，窗口往后挪再算。" % (r["drift"] * 100))
    if r["period_err"] > 0.10:
        print("提醒：平均周期与设计周期差 %.0f%%，请先核对时程图/窗口。" % (r["period_err"] * 100))
    if r["n_waves"] < 5:
        print("提醒：窗口内波数少于 5 个，结果不太稳，窗口放宽一点再算。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
