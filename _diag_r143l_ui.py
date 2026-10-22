# -*- coding: utf-8 -*-
"""诊断（不入册）：R143-l 的 ①（删配对摩擦块）/ ②（面板自适应不遮挡物体）/ ⑦（标题改名）。

① 用户逐字：「把参数面板最底下这个**给删了**，不需要显示这个全场和什么什么接触或什么的对象」
② 用户逐字：「参数面板显示位置要**自适应**，**不能遮挡调节的物体**，要**刚好在旁边一点**的位置」
⑦ 用户逐字：「把那个**编辑尺寸**按钮的标题改成**形状调节模式**」

判据：
  ① `#pcontacts` 元素**不存在**；且面板 textContent 里**没有**「全场对象」「配对摩擦」字样
  ② 物体放在三个典型位置（画面中央 / 靠右缘 / 靠左缘）打开面板：
       面板外框与**物体墨迹世界 bbox** **不相交**；且水平间距 `gap ∈ [0, 60]`（「旁边一点」）
  ⑦ 面板里有「形状调节模式」、**没有**「编辑尺寸」

末行：`R143L_UI_MEASURED: True`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  PHYS_MODE='uni';TIME_SCALE=0;
  var cx=cfg.cx,cy=cfg.cy;
  var r=shapeOutline('rect',cx-80,cy-60,cx+80,cy+60);
  var B=mkBoundary(r.pts,{shape:'rect',closed:true});
  if(!B)return {err:'no-rect'};
  B.x=cx;B.y=cy;
  Matter.Body.setPosition(B.mb,{x:cx,y:cy});
  B.th=0;B.vx=0;B.vy=0;
  if(typeof openParams==='function')openParams(B);else return {err:'no-openParams'};
  return {ok:true,box:[B.x,B.y],hw:B.hw,hh:B.hh};
}"""

READ = r"""()=>{
  var rr=pbox.getBoundingClientRect(),B=paramBody;
  if(!B)return {err:'no-paramBody'};
  var xs=[],ys=[],cs=Math.cos(B.th||0),sn=Math.sin(B.th||0);
  for(var i=0;i<B.pts.length;i++){
    var px=B.pts[i][0],py=B.pts[i][1];
    xs.push(B.x+px*cs-py*sn);ys.push(B.y+px*sn+py*cs);
  }
  var bx0=Math.min.apply(null,xs),bx1=Math.max.apply(null,xs);
  var by0=Math.min.apply(null,ys),by1=Math.max.apply(null,ys);
  var inter=!(rr.right<bx0||rr.left>bx1||rr.bottom<by0||rr.top>by1);
  var txt=document.getElementById('pbox').textContent||'';
  return {panel:[+rr.left.toFixed(1),+rr.top.toFixed(1),+rr.right.toFixed(1),+rr.bottom.toFixed(1)],
          box:[bx0,by0,bx1,by1],intersects:inter,
          gapRight:+(rr.left-bx1).toFixed(1),gapLeft:+(bx0-rr.right).toFixed(1),
          gapTop:+(by0-rr.bottom).toFixed(1),gapBottom:+(rr.top-by1).toFixed(1),
          pcontactsExists:!!document.getElementById('pcontacts'),
          hasAllField:txt.indexOf('全场对象')>=0, hasPairFric:txt.indexOf('配对摩擦')>=0,
          hasShapeMode:txt.indexOf('形状调节模式')>=0, hasOldTitle:txt.indexOf('编辑尺寸')>=0,
          title:(document.querySelector('#pbox .plab')||{}).textContent||''};
}"""


OUT = os.path.dirname(os.path.abspath(__file__))


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        cases = [("画面中央", 700, 450), ("靠右缘", 1270, 300), ("靠左缘", 150, 500)]
        for name, cx, cy in cases:
            pg.goto(s.url); pg.wait_for_timeout(800)
            st = pg.evaluate(SETUP, {"cx": cx, "cy": cy})
            if "err" in st:
                print("  · %s ERR=%s" % (name, st["err"])); continue
            pg.wait_for_timeout(250)
            # ② 纪律「改 UI 必须自己先看画面」⇒ 每个位置留一张截图供**目视**
            pg.screenshot(path=os.path.join(OUT, "_shot_r143l_panel_%s.png"
                                            % {"画面中央": "center", "靠右缘": "right",
                                               "靠左缘": "left"}[name]))
            r = pg.evaluate(READ)
            if "err" in r:
                print("  · %s ERR=%s" % (name, r["err"])); continue
            gap = max(r["gapRight"], r["gapLeft"])
            print("  · %-6s 物体@(%.0f,%.0f) 面板=[%.0f,%.0f,%.0f,%.0f] 相交=%s "
                  "｜ 水平间距: 右%.0f 左%.0f（取 %.0f）"
                  % (name, cx, cy, r["panel"][0], r["panel"][1], r["panel"][2], r["panel"][3],
                     r["intersects"], r["gapRight"], r["gapLeft"], gap))
            print("    ① pcontacts 元素存在=%s ｜ 面板含『全场对象』=%s 『配对摩擦』=%s"
                  % (r["pcontactsExists"], r["hasAllField"], r["hasPairFric"]))
            print("    ⑦ 含『形状调节模式』=%s ｜ 含旧『编辑尺寸』=%s ｜ 第一个 .plab=%r"
                  % (r["hasShapeMode"], r["hasOldTitle"], r["title"]))
        print("页内异常：", s.pageerrors[:3])
        print("R143L_UI_MEASURED: True")


if __name__ == "__main__":
    main()
