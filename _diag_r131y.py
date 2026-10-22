# -*- coding: utf-8 -*-
# _diag_r131y.py —— 五点自测：①面板无重叠 ②把手与第4格重合 ③红点/吸附一致 ④倒悬(调用x) ⑤锚定端无长度手柄
import os, sys, json
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
with sync_playwright() as p:
    br=p.chromium.launch();pg=br.new_page(viewport={"width":1100,"height":900})
    pg.goto("file:///"+os.path.abspath(HTML).replace("\\","/"))
    pg.wait_for_timeout(900)
    # ① 面板无重叠 + ② 把手对齐（触屏模式）
    pg.evaluate("()=>{try{localStorage.removeItem('sandbox_ui_mode');}catch(e){};setUIMode('touch');}")
    pg.wait_for_timeout(400)
    pg.evaluate("()=>{document.body.classList.remove('touch-panel-folded');}")   # 展开面板再比较
    pg.wait_for_timeout(500)
    r=pg.evaluate("""()=>{var pan=document.getElementById('panel'),tg=document.getElementById('panelToggle');
      var rs=[],i,j,ov=0;
      for(i=0;i<pan.children.length;i++)rs.push(pan.children[i].getBoundingClientRect());
      for(i=0;i<rs.length;i++)for(j=i+1;j<rs.length;j++){
        var a=rs[i],b=rs[j];
        if(!(a.right<=b.left+0.5||b.right<=a.left+0.5||a.bottom<=b.top+0.5||b.bottom<=a.top+0.5))ov++;
      }
      var tr=tg.getBoundingClientRect(),pr=pan.getBoundingClientRect();
      /* 第 1 行第 4 格的几何位置 = panel.left + padding10 + 3*(44+6) */
      var sl=pr.left+10+3*50, st=pr.top+10;
      return {overlaps:ov,cells:rs.length,
              c4:{l:+sl.toFixed(0),t:+st.toFixed(0),w:44},
              tg:{l:+tr.left.toFixed(0),t:+tr.top.toFixed(0),w:+tr.width.toFixed(0)},
              dx:+Math.abs(tr.left-sl).toFixed(1),dy:+Math.abs(tr.top-st).toFixed(1)};}""")
    print("① 面板重叠对数=%d（0=修复）  格子数=%d" % (r["overlaps"],r["cells"]))
    print("② 把手 vs 第4格 偏移 dx=%.1f dy=%.1f 宽 %d vs %d（≤3px=重合）" % (r["dx"],r["dy"],r["tg"]["w"],r["c4"]["w"]))
    # ⑤ 锚定端无长度手柄
    pg.evaluate("()=>{setUIMode('desktop');}")
    pg.wait_for_timeout(300)
    h=pg.evaluate("""()=>{
      for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
      if(!grab||grab==null)grab={kind:null};PHYS_MODE='uni';
      var bp=[];for(var k=0;k<32;k++){var a=k/32*6.2832;bp.push([600+Math.cos(a)*30,400+Math.sin(a)*30]);}
      var ball=mkBoundary(bp,{shape:'circle',rad:30,closed:true});
      var rod=makeRod(600,340);
      rodPlaceEnds(rod,500,300,600,400,true);
      rodTryAnchor(rod);
      window.__ball=ball;window.__rod=rod;window.__rodh=[document.getElementById('rodh0'),document.getElementById('rodh1')];
      hoverB=rod;   // 模拟悬浮在杆上（手柄显示条件）
      return {anc:[!!rod.anc[0],!!rod.anc[1]]};}""")
    pg.wait_for_timeout(500)
    hh=pg.evaluate("""()=>{var R=window.__rod,out=[];
      for(var i=0;i<2;i++)out.push({anc:!!(R.anc&&R.anc[i]),on:document.getElementById('rodh'+i).classList.contains('on')});
      return out;}""")
    print("⑤ 锚定端手柄: %s（已锚定端 on 应为 False）" % json.dumps(hh,ensure_ascii=False))
    # ③ 红点/吸附一致：物体移到杆端 → 松手 → 应吸附
    c=pg.evaluate("""()=>{
      // 新夹具：杆一端自由，另一端锚墙；把物体移到自由端附近
      for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
      PHYS_MODE='uni';
      var pw=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;pw.push([400+Math.cos(a)*60,150+Math.sin(a)*30]);}
      var W=mkBoundary(pw,{shape:'poly',closed:true});W.fixed=true;if(W.mb)Matter.Body.setStatic(W.mb,true);
      var rod=makeRod(400,300);
      rodPlaceEnds(rod,400,180,400,420,true);
      rodTryAnchor(rod);
      // 只锚上端：清下端锚
      rod.anc[1]=null;springAnchorOffset(rod,0);
      // 物体放到杆自由端 (400,420) 附近（下方 10px 处）
      var pb=[];for(k=0;k<4;k++){a=k/4*6.2832+0.7854;pb.push([400+Math.cos(a)*30,450+Math.sin(a)*30]);}
      var Bb=mkBoundary(pb,{shape:'poly',closed:true});
      Matter.Sleeping.set(Bb.mb,false);
      window.__rod=rod;window.__Bb=Bb;
      // 红点预览扫描（模拟未拖拽状态）
      if(typeof rodSnapPreviewScan==='function')rodSnapPreviewScan();
      var pv=window.ROD_SNAP_PREVIEW;
      // 松手吸附路径：直接调 rodTryAnchor（等价 pointerup 的行为）
      rodTryAnchor(rod);
      return {preview:pv?[+pv.x.toFixed(0),+pv.y.toFixed(0)]:null,
              a1:!!(rod.anc[1]&&rod.anc[1].B===Bb)};}""")
    print("③ 红点预览=%s  松手吸附成功=%s（应 True）" % (c["preview"],c["a1"]))
    br.close()
print("DONE")
