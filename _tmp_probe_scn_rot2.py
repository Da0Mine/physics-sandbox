# -*- coding: utf-8 -*-
"""探针：读档把「转过角的 poly」的 th 弄成了 0 —— 差在哪一步？（逐阶段读）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

with Suite(viewport=(1400,900), html=HTML) as s:
    pg=s.page; errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof scnSave === 'function'", timeout=30000)
    pg.wait_for_timeout(500)
    print(pg.evaluate(r"""()=>{
      clearAll(); GRAV=2600;
      var BR=mkBoundary([[980-130,300-9],[980+130,300-9],[980+130,300+9],[980-130,300+9]],
                        {closed:true,shape:'poly'});
      if(BR.mb)Matter.Body.setAngle(BR.mb,Math.PI/2);
      BR.th=Math.PI/2;
      window.__BR=BR;
      /* 看看 scnFrame 到底把 a 记成什么 */
      var fr=scnFrame();
      var o=null;
      for(var i=0;i<fr.bs.length;i++) if(fr.bs[i].k==='W') o=fr.bs[i];
      return {Bth:BR.th, mbAng:BR.mb?BR.mb.angle:null,
              frame_a:o?o.a:null, frame_x:o?o.x:null,
              nparts:BR.mb?BR.mb.parts.length:null, npts:BR.pts.length};
    }"""))
    print(pg.evaluate(r"""()=>{
      var sv=scnSave('__r2'); var r=scnLoadScene(sv.id);
      var BR=null;
      for(var i=0;i<bodies.length;i++){var B=bodies[i];
        if(B&&!B.dead&&B.kind==='W'&&Math.abs((B.x||0)-980)<70){BR=B;}}
      return {loadOK:!!r.ok, found:!!BR,
              Bth:BR?BR.th:null, mbAng:(BR&&BR.mb)?BR.mb.angle:null,
              hw:BR?BR.hw:null, hh:BR?BR.hh:null,
              wp:BR?BR.pts.slice(0,2):null, nparts:(BR&&BR.mb)?BR.mb.parts.length:null};
    }"""))
    pg.wait_for_timeout(600)
    print(pg.evaluate(r"""()=>{
      var BR=null;
      for(var i=0;i<bodies.length;i++){var B=bodies[i];
        if(B&&!B.dead&&B.kind==='W'&&Math.abs((B.x||0)-980)<70){BR=B;}}
      return {after600_Bth:BR?BR.th:null, after600_mbAng:(BR&&BR.mb)?BR.mb.angle:null,
              TIME_SCALE:TIME_SCALE};
    }"""))
    print("pageerrors:", errs[:3])
