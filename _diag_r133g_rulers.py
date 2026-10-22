# -*- coding: utf-8 -*-
"""_diag_r133g_rulers.py —— R133g 七条 UI 判据重造前的**量尺标定台**（只读，绝不改任何文件）。

目的（L042 先量后改 + L044 自证判别力）：把「新规格（R133g）」与「旧规格（R133f 备份）」在
**同一套夹具**下的实际读数并排量出来，据此**钉死阈值**，并证明新尺子对旧实现**必然判红**。

被测两条产品线：
  NEW = index.html                              （R133g：整面板进次级页 / 撞碎继承 / butt+分段渐变）
  OLD = backups/index_20261007_R133g_pre.html   （R133f：就地展开 / 撞碎复位 / 96 透明度档 + round）

量七组：
  R1 一级行：`#ptrail` 的按钮/胶囊/外观文案/输入控件/行内 `.tpane`
  R2 点「外观」：整面板是否切进次级页（`#ptrail` 消失、`#tpane.on` 在面板内、`#trailback`、标题）
  R3 点「‹ 返回参数」：是否退回参数页（`#ptrail` 回来、`#tpane` 没了、trailPaneOpen/TRAIL_TGT 复位）
  R4 更新记录：UPDATE_LOG 条数 / 历史条目数 / 分区标题 / 旧全局开关残留
  R5 撞碎：碎出字符的 `trailOn` / `trailEnabled` / `trailCfg`（继承 vs 复位）
  R6 轨迹绘制原语：一帧 stroke 次数 / 每段 lineTo 次数 / lineCap / 渐变 stop 接缝
  R7 像素剖面：轨迹中心带 alpha 一维剖面的「正向跳变」与「二阶差分」（= 用户看到的圆点/阶梯）
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
def U(f):
    return "file:///" + os.path.join(HERE, f).replace("\\", "/")

NEW = U("index.html")
OLD = U("backups/index_20261007_R133g_pre.html")

OUT = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.append(s)

HOOK = """()=>{
  if(window.__RH)return true;
  window.__RH=1;
  window.__INT=0; window.__FRAME=null; window.__FRAMES=[];
  window.__GRADS=[]; window.__G=null;
  window.__CL=0; window.__CM=0;
  var Pt=CanvasRenderingContext2D.prototype;
  var _lt=Pt.lineTo, _mv=Pt.moveTo, _st=Pt.stroke;
  Pt.lineTo=function(){ if(window.__INT)window.__CL++; return _lt.apply(this,arguments); };
  Pt.moveTo=function(){ if(window.__INT)window.__CM++; return _mv.apply(this,arguments); };
  Pt.stroke=function(){
    if(window.__INT){
      window.__FRAME.push({cap:String(this.lineCap),lw:this.lineWidth,
        lt:window.__CL,mv:window.__CM,
        ss:(typeof this.strokeStyle==='string'?String(this.strokeStyle):'<grad:'
            +((this.strokeStyle&&this.strokeStyle.__n)||0)+'>')});
      window.__CL=0; window.__CM=0;
    }
    return _st.apply(this,arguments);
  };
  var CG=window.CanvasGradient&&CanvasGradient.prototype;
  if(CG&&CG.addColorStop){
    var _acs=CG.addColorStop;
    CG.addColorStop=function(o,c){
      if(window.__INT){
        if(!window.__G){window.__G=[];window.__GRADS.push(window.__G);}
        window.__G.push([o,String(c)]);
      }
      return _acs.apply(this,arguments);
    };
  }
  var _clg=(window.CanvasRenderingContext2D&&CanvasRenderingContext2D.prototype.createLinearGradient)
    ? CanvasRenderingContext2D.prototype.createLinearGradient : null;
  if(_clg){
    CanvasRenderingContext2D.prototype.createLinearGradient=function(){
      var g=_clg.apply(this,arguments);
      if(window.__INT)window.__G=null;   // 新渐变开张 ⇒ 之前那条收尾
      return g;
    };
  }
  var oD=window.drawTrails;
  window.drawTrails=function(){
    window.__INT=1; window.__FRAME=[]; window.__G=null;
    window.__FRAMES.push(window.__FRAME);
    if(window.__FRAMES.length>120)window.__FRAMES.shift();
    window.__GRADS=[]; window.__GRADFRAMES=window.__GRADFRAMES||[];
    window.__G=null;
    var gf=window.__GRADS;
    window.__LASTG=gf;
    try{return oD.apply(this,arguments);} finally{window.__INT=0;}
  };
  return true;}"""


def run(pw, b, path, tag):
    errs = []
    pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    pg.goto(path)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=40000)
    pg.wait_for_timeout(700)
    pg.evaluate("()=>{if(typeof setUIMode==='function')setUIMode('desktop');"
                "if(typeof applyUIModeClasses==='function')applyUIModeClasses();return true;}")
    pg.wait_for_timeout(250)

    P("")
    P("#" * 78)
    P("### %s   (%s)" % (tag, os.path.basename(path)))
    P("#" * 78)

    # ---------------- R1 / R2 / R3 ----------------
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      var o=shapeOutline('rect',430,240,150,150);
      var A=mkBoundary(o.pts,{shape:o.shape});
      window.__A=A; openParams(A); return true;}""")
    pg.wait_for_timeout(900)
    r1 = pg.evaluate("""()=>{
      var w=document.getElementById('ptrail');
      if(!w)return {found:false};
      var top=w.querySelector('.prhead');
      var bs=top?top.querySelectorAll('button'):[];
      var pane=w.querySelector('.tpane');
      return {found:true,nbtn:bs.length,
        txt:[].map.call(bs,function(x){return x.textContent;}),
        ttl:[].map.call(bs,function(x){return x.title||'';}),
        nsw:w.querySelectorAll('.tsw').length,
        nkn:w.querySelectorAll('.tsw .kn').length,
        nap:w.querySelectorAll('[data-trailappear]').length,
        ninputTop:top?top.querySelectorAll('input').length:-1,
        hasPane:!!pane, paneOn:pane?pane.classList.contains('on'):null,
        paneId:pane?pane.id:null,
        nCtrlInRow:w.querySelectorAll('input').length,
        label:(w.querySelector('.plab')||{}).textContent};}""")
    P("[R1] 一级行 found=%s nbtn=%s txt=%s nap=%s nsw=%s nkn=%s 行内input=%s"
      % (r1.get("found"), r1.get("nbtn"), r1.get("txt"), r1.get("nap"),
         r1.get("nsw"), r1.get("nkn"), r1.get("ninputTop")))
    P("     一级行内 .tpane 存在=%s on=%s id=%s ｜ 整行 input 个数=%s"
      % (r1.get("hasPane"), r1.get("paneOn"), r1.get("paneId"), r1.get("nCtrlInRow")))
    P("     按钮 title=%s" % (r1.get("ttl"),))

    # 点「外观」
    e2 = None
    try:
        pg.locator("#ptrail [data-trailappear]").click(timeout=8000)
    except Exception as e:
        e2 = str(e)[:100]
    pg.wait_for_timeout(500)
    r2 = pg.evaluate("""()=>{
      var box=document.getElementById('pbox');
      var ptrail=document.getElementById('ptrail');
      var pane=document.getElementById('tpane');
      var back=document.getElementById('trailback');
      var pr=pane?pane.getBoundingClientRect():null;
      var br=box?box.getBoundingClientRect():null;
      var inside=null;
      if(pr&&br)inside=(pr.left>=br.left-2&&pr.right<=br.right+2
                        &&pr.top>=br.top-2&&pr.bottom<=br.bottom+2);
      var pcon=document.getElementById('pcontacts');
      return {hasPtrail:!!ptrail, hasPane:!!pane,
        paneOn:pane?pane.classList.contains('on'):null,
        hasBack:!!back, backTxt:back?back.textContent:null,
        title:(document.querySelector('#pbox .ptitle')||{}).textContent,
        inside:inside,
        paneRect:pr?[Math.round(pr.left),Math.round(pr.top),Math.round(pr.width),Math.round(pr.height)]:null,
        boxRect:br?[Math.round(br.left),Math.round(br.top),Math.round(br.width),Math.round(br.height)]:null,
        tgtIsA:(typeof TRAIL_TGT!=='undefined')?(TRAIL_TGT===window.__A):null,
        nSolid:document.querySelectorAll('#tpane #tlineSolid').length,
        nDash:document.querySelectorAll('#tpane #tlineDash').length,
        nCol:document.querySelectorAll('#tpane #tcolor').length,
        nRng:document.querySelectorAll('#tpane #tlife').length,
        nNum:document.querySelectorAll('#tpane #tlifen').length,
        nFade:document.querySelectorAll('#tpane #tfade').length,
        pconOn:pcon?pcon.classList.contains('on'):null};}""")
    P("[R2] 点外观: #ptrail 还在=%s ｜ #tpane=%s on=%s 在面板框内=%s ｜ #trailback=%s %r"
      % (r2.get("hasPtrail"), r2.get("hasPane"), r2.get("paneOn"),
         r2.get("inside"), r2.get("hasBack"), r2.get("backTxt")))
    P("     面板标题=%r 作用对象==A:%s ｜ 控件 实线/虚线/色/滑/数/消失=%s/%s/%s/%s/%s/%s"
      % (r2.get("title"), r2.get("tgtIsA"), r2.get("nSolid"), r2.get("nDash"),
         r2.get("nCol"), r2.get("nRng"), r2.get("nNum"), r2.get("nFade")))
    P("     rect: pane=%s box=%s ｜ pcontacts.on=%s"
      % (r2.get("paneRect"), r2.get("boxRect"), r2.get("pconOn")))
    if e2:
        P("     click异常=%s" % e2)

    # 返回参数（两种规格各试各的收尾按钮）
    e3 = None
    if r2.get("hasBack"):
        try:
            pg.locator("#trailback").click(timeout=6000)
        except Exception as e:
            e3 = str(e)[:100]
    elif r2.get("hasPane"):
        try:
            pg.locator("#ptrail [data-trailappear]").click(timeout=6000)
        except Exception as e:
            e3 = str(e)[:100]
    pg.wait_for_timeout(500)
    r3 = pg.evaluate("""()=>{
      var p=document.getElementById('ptrail'),pane=document.getElementById('tpane');
      return {hasPtrail:!!p, hasPane:!!pane,
        paneOn:pane?pane.classList.contains('on'):null,
        rowCtrl:p?p.querySelectorAll('button,input').length:-1,
        open:(typeof trailPaneOpen!=='undefined')?trailPaneOpen:null,
        tgt:(typeof TRAIL_TGT!=='undefined')?(TRAIL_TGT?1:0):null};}""")
    P("[R3] 返回后: #ptrail 回来=%s ｜ #tpane=%s on=%s ｜ trailPaneOpen=%s TRAIL_TGT=%s"
      % (r3.get("hasPtrail"), r3.get("hasPane"), r3.get("paneOn"),
         r3.get("open"), r3.get("tgt")))
    if e3:
        P("     click异常=%s" % e3)

    # ---------------- R4 更新记录 ----------------
    pg.evaluate("""()=>{if(typeof closeParams==='function')closeParams();
      var sm=document.getElementById('smenu'),sk=document.getElementById('smask');
      if(sm)sm.classList.add('on'); if(sk)sk.classList.add('on'); return true;}""")
    pg.wait_for_timeout(400)
    r4a = pg.evaluate("""()=>({hasOld:!!document.getElementById('trailbtn'),
      hasOldAppear:!!document.getElementById('trailappear'),
      sdiv:[].map.call(document.querySelectorAll('#smenu .sdiv'),function(x){return x.textContent;}),
      hasHist:!!document.getElementById('histbtn'),
      nlog:(window.UPDATE_LOG||[]).length,
      items:[].concat.apply([],(window.UPDATE_LOG||[]).map(function(u){return u.items||[];})),
      vers:(window.UPDATE_LOG||[]).map(function(u){return u.v;})})""")
    e4 = None
    try:
        pg.locator("#histbtn").click(timeout=6000)
    except Exception as e:
        e4 = str(e)[:100]
    pg.wait_for_timeout(450)
    r4b = pg.evaluate("""()=>({box:document.getElementById('histbox').classList.contains('on'),
      mask:document.getElementById('histmask').classList.contains('on'),
      n:document.querySelectorAll('#histlist .histit').length,
      li:[].map.call(document.querySelectorAll('#histlist li'),function(x){return x.textContent;}),
      t:(document.querySelector('#histlist .ht')||{}).textContent||''})""")
    P("[R4] 旧全局开关残留=%s/%s 分区=%s 历史按钮=%s"
      % (r4a["hasOld"], r4a["hasOldAppear"], r4a["sdiv"], r4a["hasHist"]))
    P("     UPDATE_LOG=%d 条 vers=%s ｜ 历史框 on=%s 条目=%d 首条时间=%r"
      % (r4a["nlog"], r4a["vers"], r4b["box"], r4b["n"], r4b["t"]))
    P("     条目正文=%s" % (r4b["li"],))
    P("     items=%s" % (r4a["items"],))
    if e4:
        P("     click异常=%s" % e4)
    pg.evaluate("()=>{try{closeHistList();}catch(e){};"
                "try{closeParams();}catch(e){};"
                "var sm=document.getElementById('smenu'),sk=document.getElementById('smask');"
                "if(sm)sm.classList.remove('on'); if(sk)sk.classList.remove('on');return true;}")
    pg.wait_for_timeout(250)

    # ---------------- R5 撞碎继承 ----------------
    pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      GRAV=0;
      var S=spawnWhole(WHOLE_PRESETS[0],340,300);
      var g=(S.mem&&S.mem.length)?S.mem[S.mem.length-1]:null;
      window.__T=S; window.__TX=g;
      S.trailOn=1;
      S.trailCfg={color:'#ff8800',dash:true,life:3.5,fade:false};
      if(g){g.trailOn=1; g.trail=[{x:100,y:100,t:0}];}
      return true;}""")
    pg.wait_for_timeout(500)
    r5a = pg.evaluate("""()=>({hostOn:String(window.__T.trailOn),
      hostCfg:window.__T.trailCfg?Object.keys(window.__T.trailCfg).length:-1,
      lOn:(typeof window.__TX.trailOn==='undefined')?'undefined':String(window.__TX.trailOn)})""")
    pg.evaluate("()=>{try{shatter(window.__T,'split');return true;}catch(e){return 'ERR:'+e;}}")
    pg.wait_for_timeout(450)
    r5b = pg.evaluate("""()=>{
      var out=[];
      for(var i=0;i<freeL.length;i++){var d=freeL[i];
        out.push({ch:String(d.ch!=null?d.ch:d.type),
          on:(typeof d.trailOn==='undefined')?'undefined':String(d.trailOn),
          en:!!trailEnabled(d),
          cfgKeys:d.trailCfg?Object.keys(d.trailCfg).sort().join(','):'none',
          cfgColor:d.trailCfg?d.trailCfg.color:null,
          pts:(d.trail?d.trail.length:(d.trail===null?-1:-2)),
          inBody:!!d.inBody, state:d.state||null});}
      return {letters:out, hostInBodies:bodies.indexOf(window.__T),
        retired:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1};}""")
    P("[R5] 撞碎继承: 宿主 on=%s cfg键=%s 待碎字母 on=%s ｜ 宿主在bodies=%s 残影=%s"
      % (r5a["hostOn"], r5a["hostCfg"], r5a["lOn"], r5b["hostInBodies"], r5b["retired"]))
    for L in r5b["letters"]:
        P("     碎出字符 %r on=%s en=%s cfg=%s(color=%s) 点=%s inBody=%s state=%s"
          % (L["ch"], L["on"], L["en"], L["cfgKeys"], L["cfgColor"], L["pts"],
             L["inBody"], L["state"]))

    # ---------------- R6 绘制原语 ----------------
    pg.evaluate(HOOK)
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=0;
      var S=spawnWhole(WHOLE_PRESETS[0],300,600);
      window.__S=S; S.trailOn=1;
      S.trailCfg={color:'#111111',dash:false,life:2.0,fade:true,width:6};
      window.__FRAMES.length=0;
      window.__MX=300; window.__MOVE=1;
      (function loop(){
        if(!window.__MOVE)return;
        var B=window.__S;
        if(B){ window.__MX+=3.0; if(window.__MX>900){window.__MX=900;window.__MOVE=0;}
          B.x=window.__MX; B.y=600; B.vx=0; B.vy=0; }
        requestAnimationFrame(loop);
      })();
      return true;}""")
    pg.wait_for_timeout(1600)
    pg.evaluate("()=>{window.__MOVE=0;return true;}")
    pg.wait_for_timeout(300)
    r6 = pg.evaluate("""()=>{
      var L=(window.__S&&window.__S.trail)?window.__S.trail.length:0;
      var fr=window.__FRAMES.filter(function(f){return f.length;});
      var last=fr.length?fr[fr.length-1]:[];
      var segs=fr.map(function(f){return f.length;});
      var lts=last.map(function(s){return s.lt;});
      var caps={};last.forEach(function(s){caps[s.cap]=(caps[s.cap]||0)+1;});
      var g=window.__LASTG||[];
      var seams=[];
      for(var i=1;i<g.length;i++){
        var a=g[i-1],b=g[i];
        var a1=a.length?a[a.length-1]:null, b0=b.length?b[0]:null;
        if(a1&&b0){
          var ma=/,\\s*([0-9.]+)\\s*\\)$/.exec(a1[1]), mb=/,\\s*([0-9.]+)\\s*\\)$/.exec(b0[1]);
          seams.push([ma?parseFloat(ma[1]):null, mb?parseFloat(mb[1]):null]);
        }
      }
      var seamDiff=[];
      for(var j=0;j<seams.length;j++)
        if(seams[j][0]!=null&&seams[j][1]!=null)seamDiff.push(Math.abs(seams[j][0]-seams[j][1]));
      return {pts:L, frames:fr.length, seg:last.length,
        segMax:Math.max.apply(null,segs.concat([0])),
        ltMax:lts.length?Math.max.apply(null,lts):0,
        ltMin:lts.length?Math.min.apply(null,lts):0,
        ltSum:lts.reduce(function(a,b){return a+b;},0),
        caps:caps,
        nseg:(typeof TRAIL_SEG_MIN_PTS!=='undefined')
             ? Math.max(1,Math.min(TRAIL_SEG_MAX,Math.round((L-1)/TRAIL_SEG_MIN_PTS)))
             : (typeof TRAIL_NA!=='undefined'?TRAIL_NA:-1),
        segConst:[(typeof TRAIL_SEG_MIN_PTS!=='undefined')?TRAIL_SEG_MIN_PTS:-1,
                  (typeof TRAIL_SEG_MAX!=='undefined')?TRAIL_SEG_MAX:-1,
                  (typeof TRAIL_NA!=='undefined')?TRAIL_NA:-1],
        nGrad:g.length,
        gLens:g.map(function(x){return x.length;}),
        seamDiffMax:seamDiff.length?Math.max.apply(null,seamDiff):-1,
        seamN:seamDiff.length};}""")
    P("[R6] 绘制原语: 点数=%s 一帧stroke=%s(最多=%s) 每段lineTo min/max=%s/%s 合计=%s"
      % (r6["pts"], r6["seg"], r6["segMax"], r6["ltMin"], r6["ltMax"], r6["ltSum"]))
    P("     公式段数=%s 常量(SEG_MIN,SEG_MAX,NA)=%s lineCap=%s ｜ 渐变段数=%s"
      % (r6["nseg"], r6["segConst"], r6["caps"], r6["nGrad"]))
    P("     每渐变stop数=%s 接缝alpha最大差=%s(n=%s)"
      % (r6["gLens"], r6["seamDiffMax"], r6["seamN"]))

    # ---------------- R7 像素剖面 ----------------
    r7 = pg.evaluate("""()=>{
      var S=window.__S,L=(S&&S.trail)||[];
      var xs=[];for(var i=0;i<L.length;i++)xs.push(L[i].x);
      var wbox=L.length?[Math.round(Math.min.apply(null,xs)),Math.round(Math.max.apply(null,xs))]:null;
      var cvs=cvx.canvas;
      var sc=(W>0)?(cvs.width/W):1;
      /* 世界 y 恒为 600（夹具），带高 ±6 世界像素 */
      var x0=Math.round((wbox?wbox[0]-10:290)*sc), x1=Math.round((wbox?wbox[1]+10:910)*sc);
      var y0=Math.round((600-6)*sc), y1=Math.round((600+6)*sc);
      var wdt=x1-x0, hgt=y1-y0;
      if(wdt<=0||hgt<=0)return {err:'bad rect',wbox:wbox,sc:sc};
      var d=cvx.getImageData(x0,y0,wdt,hgt).data;
      var prof=[];
      for(var c=0;c<wdt;c++){
        var m=0;
        for(var r=0;r<hgt;r++){ var a=d[(r*wdt+c)*4+3]; if(a>m)m=a; }
        prof.push(m);
      }
      var nz=[]; for(var i2=0;i2<prof.length;i2++)if(prof[i2]>4)nz.push(i2);
      var lo=nz.length?nz[0]:0, hi=nz.length?nz[nz.length-1]:0;
      var cut=Math.round((hi-lo)*0.15);
      var seg=prof.slice(lo+cut,hi-cut+1);
      var d1=[],d2=[];
      for(var j=1;j<seg.length;j++)d1.push(seg[j]-seg[j-1]);
      for(var k=1;k<seg.length-1;k++)d2.push(Math.abs(seg[k+1]-2*seg[k]+seg[k-1]));
      var loc=0;
      for(var m2=1;m2<seg.length-1;m2++){
        if(seg[m2]>=seg[m2-1]+6&&seg[m2]>=seg[m2+1]+6)loc++;
      }
      var ds=[],stp=Math.max(1,Math.floor(seg.length/40));
      for(var q=0;q<seg.length;q+=stp)ds.push(seg[q]);
      return {wbox:wbox, sc:sc, ink:hi-lo,
        len:seg.length,
        max:seg.length?Math.max.apply(null,seg):0,
        min:seg.length?Math.min.apply(null,seg):0,
        d1max:d1.length?Math.max.apply(null,d1):-1,
        d2max:d2.length?Math.max.apply(null,d2):-1,
        localMax:loc, prof:ds};}""")
    P("[R7] 像素剖面: 世界x范围=%s sc=%s 墨宽=%s 采样=%s alpha范围=%s..%s"
      % (r7.get("wbox"), r7.get("sc"), r7.get("ink"), r7.get("len"),
         r7.get("min"), r7.get("max")))
    P("     正向最大跳变 d1max=%s ｜ 二阶差分 max=%s ｜ 局部亮点数=%s"
      % (r7.get("d1max"), r7.get("d2max"), r7.get("localMax")))
    P("     剖面(降采样): %s" % (r7.get("prof"),))

    P("[PAGEERR] %s" % (errs if errs else "无"))
    try:
        pg.close()
    except Exception:
        pass


try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for path, tag in ((NEW, "NEW  R133g"), (OLD, "OLD  R133f")):
            try:
                run(pw, b, path, tag)
            except Exception as e:
                P("!! [%s] 采集异常(非产品): %s" % (tag, str(e)[:200]))
        print("DONE")
        with open(os.path.join(HERE, "_diag_r133g_rulers.out.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(OUT))
except Exception as e:
    print("FATAL(非产品): %s" % str(e)[:200])
    print("DONE")
