# -*- coding: utf-8 -*-
# _diag_r181.py —— 产品侧直接验：v+t → 杆、k+x → 弹簧（绕开面板 UI，直接调产品 API）
# 目的：区分「探针因面板坐标过期而红」与「拼接功能真的坏了」
import os, sys
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1200, "height": 860})
    pg.on("pageerror", lambda e: print("   [PAGEERROR]", str(e)[:200]))
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(600)
    pg.evaluate("()=>{window.__G=GRAV;GRAV=0;}")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)

    # 面板坐标诊断
    pos = pg.evaluate("""()=>{var out={};var els=[...document.querySelectorAll('#panel .char')];
      els.forEach(function(e){var r=e.getBoundingClientRect();
        out[e.textContent]=[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)];});
      var pa=document.querySelector('#panel');
      var pr=pa?pa.getBoundingClientRect():null;
      return {chars:out, panel:pr?[Math.round(pr.x),Math.round(pr.y),Math.round(pr.width),Math.round(pr.height)]:null,
        win:[innerWidth,innerHeight]};}""")
    print("面板 rect:", pos["panel"], " 视口:", pos["win"])
    print("各字符 rect（x,y,w,h）:")
    for k, v in sorted(pos["chars"].items(), key=lambda kv: kv[1][0]):
        oob = " ★视口外" if (v[1] < 0 or v[1] > pos["win"][1] or v[0] < 0 or v[0] > pos["win"][0]) else ""
        print("   %-3s %s%s" % (k, v, oob))

    # 产品 API 路径：直接造自由字符 + 走拼接入口
    r = pg.evaluate("""()=>{
      clearAll();
      // 找产品里「把一个字符丢到另一个上」的入口
      var fns=Object.keys(window).filter(function(k){
        return /merge|combine|dropOn|tryMerge|letterMerge/i.test(k) && typeof window[k]==='function';});
      return {fns:fns, hasSpawn:typeof spawnLetter, hasFreeL:typeof freeL};}""")
    print("疑似拼接入口:", r["fns"], " spawnLetter=%s" % r["hasSpawn"])
    br.close()
print("DONE")
