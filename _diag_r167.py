# -*- coding: utf-8 -*-
# _diag_r167.py —— 精确验证：把端点【放进质心带内】⇒ 杆应锚质心(ox=oy=0)、铰链应锚表面(非0)
import os, sys
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
with sync_playwright() as p:
    br=p.chromium.launch();pg=br.new_page(viewport={"width":1100,"height":800})
    pg.on("pageerror", lambda ex: print("  [PAGEERROR]", str(ex)[:130]))
    pg.goto("file:///"+os.path.abspath(HTML).replace("\\","/"))
    pg.wait_for_timeout(900)
    r=pg.evaluate("""()=>{
      for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
      for(var fi=freeL.length-1;fi>=0;fi--)killLetter(freeL[fi]);
      if(!grab||grab==null)grab={kind:null};PHYS_MODE='uni';
      placeDevice('ground',600,1400);
      // 方块 80×80，中心 (440,440)，半径带 = min(hw,hh)=40 ⇒ 质心带 = 28px
      var B=mkBoundary([[400,400],[480,400],[480,480],[400,480]],{shape:'poly',closed:true});
      B.fixed=true;if(B.mb)Matter.Body.setStatic(B.mb,true);
      var out={};
      // ① 杆：一端端点放在【正中心】(440,440)（距质心 0 ⇒ 带内）⇒ 应锚质心 ox=oy=0
      var rod=placeDevice('rod',540,440);
      rodPlaceEnds(rod,440,440,640,440,true);
      rod.anc=[{B:B},null];
      springAnchorOffset(rod,0);
      out.rodAtCenter=[+(rod.anc[0].ox||0).toFixed(1),+(rod.anc[0].oy||0).toFixed(1)];
      // ② 铰链：同样把端点放在正中心 ⇒ 按新规则【不吸质心】，应锚到表面（ox/oy 非 0）
      var hg=placeDevice('hinge',440,440);
      hg.e0={x:460,y:440};hg.e1={x:460,y:440};   // ★偏离中心 20px（仍在 28px 带内）※原写成 # 注释 ⇒ JS 语法错，探针长期跑不起来
      hg.anc=[{B:B},null];
      springAnchorOffset(hg,0);
      out.hingeAtCenter=[+(hg.anc[0].ox||0).toFixed(1),+(hg.anc[0].oy||0).toFixed(1)];
      out.hingeAtCenterRaw=[+(hg.anc[0].ox||0).toFixed(1)];
      // ③ 对照：杆端在质心带【外】(距中心 35px > 28) ⇒ 也不应锚质心
      var rodC=placeDevice('rod',540,440);
      rodPlaceEnds(rodC,460,440,640,440,true);
      rodC.anc=[{B:B},null];
      springAnchorOffset(rodC,0);
      out.rodInBand20=[+(rodC.anc[0].ox||0).toFixed(1),+(rodC.anc[0].oy||0).toFixed(1)];
      var rod2=placeDevice('rod',540,475);
      rodPlaceEnds(rod2,475,475,640,475,true);
      rod2.anc=[{B:B},null];
      springAnchorOffset(rod2,0);
      out.rodOutside=[+(rod2.anc[0].ox||0).toFixed(1),+(rod2.anc[0].oy||0).toFixed(1)];
      return out;}""")
    print("① 杆端在【正中心】⇒ 锚点偏移=%s（期望 [0,0] = 质心）" % r["rodAtCenter"])
    print("② 铰链端距中心20px(带内) ⇒ 局部偏移=%s（应≈[20,0] = 材料点，**不是**质心[0,0]）" % r["hingeAtCenter"])
    print("② b 杆端距中心20px(带内) ⇒ 局部偏移=%s（应为 [0,0] = 质心）" % r["rodInBand20"])
    print("③ 杆端在质心带外 ⇒ 锚点偏移=%s（期望非 [0,0]）" % r["rodOutside"])
    ok = (r["rodAtCenter"]==[0,0]) and (abs(r["hingeAtCenter"][0]-20)<3) and (r["rodOutside"]!=[0,0])
    print("⇒ %s" % ("三项语义正确 ✓" if ok else "有偏差 ✗"))
    br.close()
print("DONE")
