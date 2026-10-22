# -*- coding: utf-8 -*-
import json
REC="D:/111临时文件/rec_2026-10-01-02-58-21.json"
d=json.load(open(REC,encoding="utf-8")); fr=d["frames"]
prev=None
print("f     t      W2x      dW2     Sx      dS     e0x     gap(W2-e0)")
for n in range(225, 480):
    f=fr[n]
    b={x["i"]:x for x in f["bs"]}
    s=f["sp"][0]
    sx=s["e0"][0]+55.0
    w2=b[2]["x"]
    dsx = None if prev is None else round(sx-prev[0],3)
    dw2 = None if prev is None else round(w2-prev[1],3)
    dth = None if prev is None else round((s["th"])-prev[2],4)
    print("%-4d %7.1f %9.2f %7s %9.2f %7s %8.2f %8.2f  dth=%s"%(n,f["t"],w2,dw2,sx,dsx,s["e0"][0], w2-s["e0"][0], dth))
    prev=(sx,w2,s["th"])
