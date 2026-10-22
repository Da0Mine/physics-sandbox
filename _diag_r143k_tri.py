# -*- coding: utf-8 -*-
"""诊断（不入册）：三角形顶点拖动的两个症状 —— ①另两个顶点会不会跟着动；②90° 吸附到底有没有生效。

用户逐字（2026-10-15 第五批）：
> 「还有那个三角形怎么我在拖动那个角的端点时，怎么没有实现这个效果（拖动过程中当其中一个角度
>   接近 90 度的时候有自动吸附的效果）还有我在拖动一个端点时，另外两个端点为什么也在动，
>   应该是**只有这一个端点动**啊」

已有守卫 `_verify_r143e_sizeedit.py` 的 E15/E16 是绿的，但它的夹具是**先用产品函数把角摆到恰好
92°、再沿切线拖**（切线方向**不改变**该角 ⇒ 顶点一直停在吸附窗口内）—— 那是**代理动作**，
不是用户动作。本诊断按用户动作来：**真鼠标、斜着拖、逐步记录三个顶点的世界坐标**。

量三件事：
  A `pts` 与 `B.hull` 是不是**同一批点对象**（决定「原点重定位补偿」会不会被搬两遍）；
  B 拖动过程中**未被拖的两个顶点**的世界位移（应为 0.000px）；
  C 拖动过程中三个角的变化 + 是否落进 90°±`W_TRI_SNAP_DEG` 并被吸附。

末行：`R143K_TRI_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

# 造三角形 + 进编辑模式 + 暴露一个「三顶点世界坐标 / 三角 / 别名检查」采样器
JS_SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  var r=shapeDefault('tri',600,300);
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  if(!B)return {err:'no-tri'};
  B._nm='TRI';
  window.__B=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  window.__V=function(){
    var p=B.pts,c=Math.cos(B.th||0),s=Math.sin(B.th||0),v=[],i;
    for(i=0;i<p.length;i++)v.push([+(B.x+p[i][0]*c-p[i][1]*s).toFixed(4),
                                  +(B.y+p[i][0]*s+p[i][1]*c).toFixed(4)]);
    return {v:v,ang:(wTriAngles(B)||[0,0,0]).map(function(a){return +a.toFixed(3);}),
            x:+B.x.toFixed(3),y:+B.y.toFixed(3),th:+(B.th||0).toFixed(5),
            pts:B.pts.map(function(q){return [+q[0].toFixed(3),+q[1].toFixed(3)];}),
            mbp:[+B.mb.position.x.toFixed(3),+B.mb.position.y.toFixed(3)],
            mba:+(B.mb.angle||0).toFixed(5),
            npts:p.length,nhull:(B.hull?B.hull.length:0),
            /* ★A：pts 与 hull 是不是**同一批点对象**（引用相同 ⇒ 补偿会被搬两遍） */
            share:!!(B.hull&&B.pts&&B.hull.length&&B.pts.length&&B.hull[0]===B.pts[0]),
            snapDeg:(typeof W_TRI_SNAP_DEG!=='undefined')?W_TRI_SNAP_DEG:null};
  };
  return {ok:true,setup:window.__V()};
}"""

JS_HANDLE = r"""()=>{
  var e=document.getElementById('wres');
  return {on:e.classList.contains('on'),edge:e.getAttribute('data-edge'),
          left:parseFloat(e.style.left),top:parseFloat(e.style.top)};
}"""


def main():
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("target = %s" % tgt)
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        st = pg.evaluate(JS_SETUP)
        if not st.get("ok"):
            print("建三角形失败: %s" % st)
            print("R143K_TRI_MEASURED:", False)
            return
        s0 = st["setup"]
        print("三角形：npts=%s nhull=%s ★pts 与 hull 共用点对象=%s  吸附窗口=90±%s°"
              % (s0["npts"], s0["nhull"], s0["share"], s0["snapDeg"]))
        print("  初始三角 = %s  顶点 = %s" % (s0["ang"], s0["v"]))

        # ---- 真鼠标：悬停顶点 0 → 按下 → **斜着**逐步拖（刻意让「顶点 0 自己的角」离开 90°，
        #      同时观察另外两个角会不会经过 90°）
        v0x, v0y = s0["v"][0]
        pg.mouse.move(v0x, v0y)
        pg.wait_for_timeout(160)
        h = pg.evaluate(JS_HANDLE)
        print("悬停顶点0 ⇒ 手柄 on=%s edge=%s（期望 edge=v0）" % (h["on"], h["edge"]))
        pg.mouse.down()
        pg.wait_for_timeout(50)
        rows = []
        for i in range(1, 15):
            pg.mouse.move(round(v0x + i * 6), round(v0y + i * 3))
            pg.wait_for_timeout(45)
            rows.append(pg.evaluate("()=>window.__V()"))
        pg.mouse.up()
        pg.wait_for_timeout(200)
        fin = pg.evaluate("()=>window.__V()")
        print("-" * 100)
        print("步  V1位移    V2位移    三内角(°)                        拖动顶点自身位移")
        for i, r in enumerate(rows):
            d1 = ((r["v"][1][0] - s0["v"][1][0]) ** 2 + (r["v"][1][1] - s0["v"][1][1]) ** 2) ** 0.5
            d2 = ((r["v"][2][0] - s0["v"][2][0]) ** 2 + (r["v"][2][1] - s0["v"][2][1]) ** 2) ** 0.5
            print(" %2d %8.3f %8.3f   %-30s %8.3f  B=(%.2f,%.2f) dpts0=(%+.2f,%+.2f) mb=(%.2f,%.2f)"
                  % (i + 1, d1, d2, "%.2f / %.2f / %.2f" % tuple(r["ang"]),
                     ((r["v"][0][0] - v0x) ** 2 + (r["v"][0][1] - v0y) ** 2) ** 0.5,
                     r["x"], r["y"],
                     r["pts"][0][0] - s0["pts"][0][0], r["pts"][0][1] - s0["pts"][0][1],
                     r["mbp"][0], r["mbp"][1]),
                  end="")
            print("  dpts1=(%+.2f,%+.2f) dpts2=(%+.2f,%+.2f)"
                  % (rows[i]["pts"][1][0]-s0["pts"][1][0], rows[i]["pts"][1][1]-s0["pts"][1][1],
                     rows[i]["pts"][2][0]-s0["pts"][2][0], rows[i]["pts"][2][1]-s0["pts"][2][1]))

        mv1 = max(((r["v"][1][0] - s0["v"][1][0]) ** 2 + (r["v"][1][1] - s0["v"][1][1]) ** 2) ** 0.5 for r in rows)
        mv2 = max(((r["v"][2][0] - s0["v"][2][0]) ** 2 + (r["v"][2][1] - s0["v"][2][1]) ** 2) ** 0.5 for r in rows)
        print("-" * 100)
        print("★B 拖动全程：**未被拖的两个顶点**最大位移 = V1 %.3fpx / V2 %.3fpx"
              "（用户要求 0；不为 0 就是「另外两个端点也在动」）" % (mv1, mv2))
        # 三内角里，除被拖顶点自己之外的两个角，有没有进过吸附窗口
        band = s0["snapDeg"] or 4
        near = []
        for i, r in enumerate(rows):
            for k in range(3):
                if k == 0:
                    continue
                if abs(r["ang"][k] - 90) <= band:
                    near.append((i + 1, k, r["ang"][k]))
        print("★C 拖动中**另外两个角**落进吸附窗口的记录（%s 条）：%s" % (len(near), near[:6]))
        print("     被拖顶点自己的角（第 0 个）序列：%s"
              % [r["ang"][0] for r in rows])
        print("     是否出现过 ==90.000（真吸附的证据）：%s"
              % any(abs(r["ang"][0] - 90) < 0.05 for r in rows))
        # ---------------- 第二阶段：参数框「输入角度 + 回车」 ----------------
        print("-" * 100)
        print("★D 参数框：真键盘往「角 A」框里输入 100 再按回车")
        # 打开参数面板并选中三角形（面板是编辑尺寸框的宿主）
        pg.evaluate("()=>{try{closeParams();}catch(e){} try{openParams(window.__B);}catch(e){}}")
        pg.wait_for_timeout(250)
        box = pg.evaluate("""()=>{
          var ins=document.querySelectorAll('[data-sizein]');
          var a=[];
          for(var i=0;i<ins.length;i++){
            a.push({i:i,lab:(ins[i].parentNode.firstChild.textContent||''),
                    val:ins[i].value, dis:ins[i].disabled});
          }
          return {n:ins.length,ins:a};
        }""")
        print("    尺寸输入框：%s" % box)
        if box.get("n"):
            el = pg.query_selector_all("[data-sizein]")[0]
            el.click()
            pg.keyboard.press("Control+A")
            pg.keyboard.type("100", delay=60)
            mid = pg.evaluate("""()=>{
              var i=document.querySelectorAll('[data-sizein]')[0];
              return {val:i.value,
                      focused:(document.activeElement===i)?'size-input':(document.activeElement&&document.activeElement.tagName),
                      ang:(wTriAngles(window.__B)||[]).map(function(a){return +a.toFixed(2);})};
            }""")
            print("    键入 100 之后（未回车）：框值=%s 焦点=%s 三角=%s" % (mid["val"], mid["focused"], mid["ang"]))
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(250)
            after = pg.evaluate("""()=>{
              var i=document.querySelectorAll('[data-sizein]')[0];
              return {val:i?i.value:null,
                      n:document.querySelectorAll('[data-sizein]').length,
                      focused:(document.activeElement&&document.activeElement.tagName),
                      ang:(wTriAngles(window.__B)||[]).map(function(a){return +a.toFixed(2);}),
                      sum:+(wTriAngles(window.__B)||[0]).reduce(function(a,b){return a+b;},0).toFixed(2)};
            }""")
            print("    按回车之后：框值=%s 框数=%s 焦点=%s 三角=%s 内角和=%s"
                  % (after["val"], after["n"], after["focused"], after["ang"], after["sum"]))
        print("R143K_TRI_MEASURED:", True)


if __name__ == "__main__":
    main()
