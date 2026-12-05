# -*- coding: utf-8 -*-
"""Goda-Suzuki two-point separation, least-squares fit at f=1/T.
Validates on synthetic data first, then applies to V2/V3 No1/No2.
eta = 0.4 + 0.2*VF. Window default 18-28 s.
"""
import numpy as np, math, sys

def load_eta(path):
    d = np.loadtxt(path, delimiter=',', skiprows=1)
    t, vf = d[:,0], d[:,1]
    return t, 0.4 + 0.2*vf

def phasor(t, eta, f):
    """Least-squares fit eta ~ mean + a cos(wt) + b sin(wt); return complex C = a - i b
    such that eta ~ mean + Re{C exp(i w t)}."""
    w = 2*np.pi*f
    A = np.column_stack([np.ones_like(t), np.cos(w*t), np.sin(w*t)])
    coef, *_ = np.linalg.lstsq(A, eta, rcond=None)
    mean, a, b = coef
    return mean, a - 1j*b, coef

def goda(t1, e1, t2, e2, f, L, dl):
    k = 2*np.pi/L
    _, C1, _ = phasor(t1, e1, f)
    _, C2, _ = phasor(t2, e2, f)
    # C1 = Ai + Ar ; C2 = Ai*exp(-i k dl) + Ar*exp(+i k dl)
    # Ai = (C2 - C1*exp(+i k dl)) / (exp(-i k dl) - exp(+i k dl))
    denom = np.exp(-1j*k*dl) - np.exp(1j*k*dl)
    Ai = (C2 - C1*np.exp(1j*k*dl)) / denom
    Ar = C1 - Ai
    return abs(Ai), abs(Ar), abs(Ar)/abs(Ai) if abs(Ai)>0 else float('nan'), C1, C2

def window(path, t0, t1):
    t, e = load_eta(path)
    m = (t>=t0)&(t<=t1)
    return t[m], e[m]

def synthetic_test():
    # known Ai=0.0154 m, Ar=0.00273 m (Kr=0.1775), f=0.625 Hz, L=3.078, dl=0.7
    # eta(x,t) = Ai*cos(wt - k x) + Ar*cos(wt + k x + phi) with phi=0.7 rad
    f=1/1.6; L=3.078; k=2*np.pi/L; w=2*np.pi*f; dl=0.7
    t=np.arange(18,28,0.016)
    Ai_true, Ar_true, phi = 0.0154, 0.00273, 0.7
    e1 = 0.5 + Ai_true*np.cos(w*t) + Ar_true*np.cos(w*t+phi)
    e2 = 0.5 + Ai_true*np.cos(w*t-k*dl) + Ar_true*np.cos(w*t+k*dl+phi)
    Ai, Ar, Kr, _, _ = goda(t,e1,t,e2,f,L,dl)
    print(f"synthetic: Ai={Ai:.5f} (true {Ai_true}), Ar={Ar:.5f} (true {Ar_true}), Kr={Kr:.4f} (true 0.1775)")
    assert abs(Kr-0.1775)<0.005 and abs(Ai-Ai_true)<0.0005, "synthetic test FAILED"
    print("synthetic test PASSED")

if __name__ == '__main__':
    synthetic_test()
    base='/home/hatch/workspace/首跑数据_2026-12-05/首跑数据'
    cases = [
        ('V2 中', base+'/V2-H05-T16_results/V2-H05-T16_No1.csv', base+'/V2-H05-T16_results/V2-H05-T16_No2.csv'),
        ('V2 更细', base+'/（细对比）V2-H05-T16_results/（细对比）V2-H05-T16_No1.csv', base+'/（细对比）V2-H05-T16_results/（细对比）V2-H05-T16_No2.csv'),
        ('V3 中', base+'/V3-H05-T16_results/V3-H05-T16_No1.csv', base+'/V3-H05-T16_results/V3-H05-T16_No2.csv'),
    ]
    for label, p1, p2 in cases:
        for (t0,t1) in [(18,28),(15,25),(20,30),(12,22)]:
            t1a,e1 = window(p1,t0,t1); t2a,e2 = window(p2,t0,t1)
            Ai,Ar,Kr,_,_ = goda(t1a,e1,t2a,e2,1/1.6,3.078,0.7)
            print(f"{label} 窗口 {t0}-{t1}s: 入射波高 2Ai={2*Ai:.5f} m  反射波高 2Ar={2*Ar:.5f} m  Kr={Kr:.4f}")
        print()
