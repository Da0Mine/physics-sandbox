# -*- coding: utf-8 -*-
"""截图：说明书新版式 / 设置面板（分区互换）/ 参数面板（细长滑动条）/ 弧夹角叠加。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ① 设置面板（说明书 / 更新记录 分区顺序）
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_settings.png"))

        # ② 说明书总览
        pg.evaluate("()=>{if(typeof openManual==='function')openManual();}")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_manual_top.png"))
        pg.evaluate("()=>{var b=document.getElementById('manbody');if(b)b.scrollTop=560;}")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_manual_mid.png"))
        pg.evaluate("()=>{var b=document.getElementById('manbody');if(b)b.scrollTop=0;}")
        pg.fill("#mansearch", "摩擦")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_manual_search.png"))
        pg.fill("#mansearch", "")
        pg.evaluate("()=>{if(typeof closeManual==='function')closeManual();}")
        pg.wait_for_timeout(250)

        # ③ 参数面板 + 细长滑动条（**真右键走正常流程**：内部函数直接调不出面板）
        cx, cy = 620, 380
        pg.evaluate(r"""()=>{
          try{if(typeof clearAll==='function')clearAll();}catch(e){}
          for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
          if(typeof refreshAllPairs==='function')refreshAllPairs();
          TIME_SCALE=0;
          var r=shapeDefault('circle',620,380);
          var B=mkBoundary(r.pts,{shape:'circle',rad:r.rad,closed:true});
          window.__B=B;paramBody=B;
          if(typeof renderParamPanel==='function')renderParamPanel();
        }""")
        pg.wait_for_timeout(300)
        pg.mouse.click(cx, cy, button="right")
        pg.wait_for_timeout(350)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_menu.png"))
        pg.locator('#menu [data-act="param"]').click()
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_panel.png"))
        # 展开「物理参数」看三行滑块
        pg.evaluate(r"""()=>{
          var hs=document.querySelectorAll('#prows .prow');
          for(var i=0;i<hs.length;i++){
            if((hs[i].textContent||'').indexOf('物理参数')>=0){
              var b=hs[i].querySelector('button');if(b)b.click();break;}
          }
        }""")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_panel_sliders.png"))

        # ④ 弧：形状调节模式下拖端点 ⇒ 两条半径 + 圆心夹角
        pg.evaluate(r"""()=>{
          try{if(typeof clearAll==='function')clearAll();}catch(e){}
          for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
          if(typeof refreshAllPairs==='function')refreshAllPairs();
          TIME_SCALE=0;
          var r=shapeDefault('arc',660,360);
          var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:false,ell:r.ell,arcs:r.arcs});
          B.__id='arc';window.__A=B;paramBody=B;
          if(typeof wEnterEdit==='function')wEnterEdit(B,true);
          if(typeof renderParamPanel==='function')renderParamPanel();
        }""")
        pg.wait_for_timeout(300)
        ae = pg.evaluate("()=>{var p=arcEndWorld(window.__A,0);return {x:p.x,y:p.y};}")
        pg.mouse.move(ae["x"], ae["y"])
        pg.wait_for_timeout(120)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        pg.mouse.move(ae["x"] + 60, ae["y"] - 70)
        pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_arc_angle.png"))
        pg.wait_for_timeout(100)
        pg.mouse.up()
        pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_arc_after_up.png"))
        # 松手 2s 后弧还在不在原地（判「没固定」修好没有）
        pg.evaluate("()=>{TIME_SCALE=1;}")
        pg.wait_for_timeout(2000)
        pg.screenshot(path=os.path.join(OUT, "_shot_o_arc_after_2s.png"))

        print("shots done")
        print("pageerrors:", s.pageerrors[:3])


if __name__ == "__main__":
    main()
