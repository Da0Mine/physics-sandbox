# -*- coding: utf-8 -*-
"""_shot_r101_appearance.py —— R101 的外观取证（**不是判据**，是给人眼看的图）。

为什么要有它：R101⑤⑥⑦ 里有一部分是纯外观（杆 chip 两端小圆 / 传送带 chip 上面的正方形 /
铰链 chip 与销钉 / 轻绳 chip 与下垂弧）。按 INVARIANTS §30.2 —— **外观没有诚实的机器判据、
也不许伪造判据** —— 这部分的处置只能是「1× 截图 + NEAREST 放大 + 人眼」。

产出（写到 `_shot_r101/`）：
  1_chips_1x.png        器件 chip 行，原始尺寸（与邻居同排，看「认得出来吗」）
  2_chips_3x.png        同一行 NEAREST 放大 3×（§33.5：22px 图标要放大才看得清语法）
  3_scene_1x.png        画布：轻绳（松弛·下垂）+ 轻绳（绷直·直线）+ 铰链 + 杆，原始尺寸
  4_rope_hinge_3x.png   同一场景在轻绳/铰链一带 NEAREST 放大 3×

用法：python _shot_r101_appearance.py [html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite                                    # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
OUT = "_shot_r101"
os.makedirs(OUT, exist_ok=True)

SCENE = r"""()=>{
  ensureMatter&&ensureMatter();clearAll();
  // 松弛：d=200 而 len=260 ⇒ 下垂弧
  var slack=makeRope(260,250,460,250);
  if(slack){slack.len=260;refreshSpringGeom(slack);springSyncEnds(slack);}
  // 绷直：d=200 = len ⇒ 直线
  var taut=makeRope(260,420,460,420);
  if(taut){taut.len=200;refreshSpringGeom(taut);springSyncEnds(taut);}
  // 铰链（销钉）+ 杆（两端圆手柄）
  var h=makeHinge(700,250);
  var rod=makeRod(700,430,0,0);
  if(rod&&typeof setRodLen==='function')setRodLen(rod,180,false);
  window.__R=slack;
  return {slack:!!slack,taut:!!taut,hinge:!!h,rod:!!rod,
          devs:(typeof DEVICES!=='undefined')?DEVICES.map(function(d){return d.id;}):null};}"""


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ---- 1/2 chip 行 ----
        pg.click("#ttoggle"); pg.wait_for_timeout(150)
        pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(300)
        box = pg.evaluate("""()=>{
          var d=document.querySelector('#dsub');
          var r=d.getBoundingClientRect();
          return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)};}""")
        print("chip 行 bbox %s" % box)
        pad = 8
        pg.screenshot(path=os.path.join(OUT, "1_chips_1x.png"),
                      clip=dict(x=max(0, box["x"] - pad), y=max(0, box["y"] - pad),
                                width=box["w"] + 2 * pad, height=box["h"] + 2 * pad))
        print("  -> %s/1_chips_1x.png" % OUT)

        # 3× 放大：clone 一行到独立容器，scale(3) + pixelated
        pg.evaluate("""()=>{
          var d=document.querySelector('#dsub');
          var f=document.createElement('div');
          f.id='__zoomhost';
          f.style.cssText='position:fixed;left:10px;bottom:10px;z-index:9999;background:#F4F1EA;'
            +'padding:14px;border:1px solid #bbb;transform-origin:left bottom;image-rendering:pixelated;';
          var c=d.cloneNode(true);
          c.style.imageRendering='pixelated';
          f.appendChild(c);
          document.body.appendChild(f);
          f.style.transform='scale(3)';
          return 1;}""")
        pg.wait_for_timeout(300)
        zb = pg.evaluate("()=>{var f=document.getElementById('__zoomhost');var r=f.getBoundingClientRect();"
                         "return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)};}")
        print("放大版 bbox %s" % zb)
        pg.screenshot(path=os.path.join(OUT, "2_chips_3x.png"),
                      clip=dict(x=max(0, zb["x"]), y=max(0, zb["y"]),
                                width=min(zb["w"], 1380), height=min(zb["h"], 860)))
        print("  -> %s/2_chips_3x.png" % OUT)
        pg.evaluate("()=>{var f=document.getElementById('__zoomhost');if(f)f.remove();}")

        # ---- 3 场景 ----
        st = pg.evaluate(SCENE)
        print("场景 %s" % st)
        pg.wait_for_timeout(800)
        pg.screenshot(path=os.path.join(OUT, "3_scene_1x.png"))
        print("  -> %s/3_scene_1x.png" % OUT)

        # ---- 4 局部 3× 放大（从画布像素裁 240x170 ⇒ 720x510）----
        pg.evaluate("""()=>{
          var cv=document.querySelector('canvas.cv');
          var f=document.createElement('div');f.id='__zoomhost2';
          f.style.cssText='position:fixed;left:0;top:0;z-index:9999;overflow:hidden;'
            +'background:#F4F1EA;border:1px solid #bbb;';
          var c2=document.createElement('canvas');c2.width=720;c2.height=510;
          c2.style.imageRendering='pixelated';
          var ctx=c2.getContext('2d');
          ctx.imageSmoothingEnabled=false;
          ctx.drawImage(cv,230,200,240,170,0,0,720,510);
          f.appendChild(c2);
          document.body.appendChild(f);
          return 1;}""")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, "4_rope_hinge_3x.png"),
                      clip=dict(x=0, y=0, width=730, height=520))
        print("  -> %s/4_rope_hinge_3x.png" % OUT)

        print("APPEARANCE_SHOTS_DONE")
    return True


if __name__ == "__main__":
    main()
