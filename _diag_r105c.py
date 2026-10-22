# -*- coding: utf-8 -*-
"""_diag_r105c.py —— R105-2 真实鼠标流程下「弹簧吸附边中点」到底有没有出现。

用户：「我把弹簧移到物体的边旁边，没有显示那个中点啊，也没有靠近吸附的功能啊」。

R104-8 当时的验证（_probe_r104 组 H7）是**程序化**把端点搬到中点旁 —— 它证明 hostMidSnapPoint
本身对，但从没证明**真实交互**这条路上标记会画出来。本诊断只走真手势：
  A 组：从器件面板**拖出**一个弹簧虚影，让虚影端点落在方框下边中点旁 → 扫描砖红标记。
  B 组：放下一个弹簧，**抓它**把它拖到方框下边中点旁 → 扫描砖红标记 + 松手后看锚点 x。

判据只认**产物**：画布上砖红像素数（drawSnapMarker 的颜色 rgba(206,74,44)），
以及松手后 B.anc 的实际锚点坐标（不是「函数被调用」）。
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

TOOLS = r"""()=>{
  window.__mkHost=function(x,y,hw,hh){
    var L=BODY(x,y);L.hw=hw;L.hh=hh;L.th=0;
    L.fixed=true;if(L.mb)Matter.Body.setStatic(L.mb,true);
    window.__L=L;
    return {kind:L.kind===null?'null':String(L.kind),hw:L.hw,hh:L.hh,
            bottom:y+hh,mid:[x,y+hh],mb:!!L.mb,isStatic:!!(L.mb&&L.mb.isStatic)};
  };
  // ★夹具自证：BODY() 的 Matter 镜像可能是**懒建**的（建得比 setStatic 晚）⇒ 宿主其实没冻结，
  //   会在重力下慢慢漂（实测 2px 的假残差）。动手前再确认一次，不真冻结就现在冻上。
  window.__freezeAll=function(){
    var n=0;
    for(var i=0;i<bodies.length;i++){var B=bodies[i];
      if(B.kind==='S'||B.dead)continue;
      B.fixed=true;
      if(B.mb&&MW&&!B.mb.isStatic){Matter.Body.setStatic(B.mb,true);n++;}
      else if(!B.mb)n=-1;}
    return {newly:n,statics:bodies.filter(function(B){return B.mb&&B.mb.isStatic;}).length};};
  // 砖红标记像素扫描：drawSnapMarker = rgba(206,74,44) 的圆环 + 圆心点
  window.__scanRed=function(x0,y0,x1,y1){
    var Wp=cv.width,Hp=cv.height;
    cvx.setTransform(1,0,0,1,0,0);
    var img=cvx.getImageData(0,0,Wp,Hp).data,pts=[],x,y;
    for(y=Math.max(0,y0|0);y<Math.min(Hp,y1|0);y++)
      for(x=Math.max(0,x0|0);x<Math.min(Wp,x1|0);x++){
        var i=(y*Wp+x)*4;
        if(Math.abs(img[i]-206)<45&&Math.abs(img[i+1]-74)<45&&Math.abs(img[i+2]-44)<45)
          pts.push([x,y]);
      }
    return pts;
  };
  window.__chip=function(name){
    var b=document.querySelector('#dsub .tbtn[data-device="'+name+'"]');
    if(!b)return null;
    var r=b.getBoundingClientRect();
    return [r.x+r.width/2,r.y+r.height/2,r.width,r.height];
  };
  window.__openDev=function(){
    var cat=tRow.querySelector('[data-tool="device"]');
    if(cat)cat.click();
    return document.getElementById('dsub').classList.contains('on');
  };
  window.__springs=function(){
    var out=[];
    for(var i=0;i<bodies.length;i++){var B=bodies[i];
      if(B.kind==='S'&&!B.dead){
        // ★记录的**锚点世界坐标**（springAnchoredWorld）才是「吸到哪儿」的真值：
        //   e0/e1 是渲染/几何用的端点，高中模式下会被轴投影（refreshSpringGeom 的导轨投影）
        //   挪动最多几 px —— 拿 e1 判「有没有吸到中点」会把轴投影当成吸附失败（假红）。
        var aw=[null,null];
        for(var t=0;t<2;t++){if(B.anc[t]&&B.anc[t].B){var w=springAnchoredWorld(B,t);
          aw[t]=w?[+w.x.toFixed(2),+w.y.toFixed(2)]:null;}}
        // ★判据要做成**宿主相对量**：字母方框（BODY()）根本没有 Matter 镜像（夹具自证 mb:false），
        //   它自己会漂几 px —— 拿世界坐标绝对值判「有没有吸到中点」会把宿主漂移读成吸附失败。
        //   真值 = 锚点是否落在「宿主中心 ± 半高」那条边的**中点**上（横向居中 + 纵向贴边）。
        var hx=null,hy=null,hh=null,hw=null;
        for(var t=0;t<2;t++){var aa=B.anc[t];
          if(aa&&aa.B&&aa.B===window.__L){hx=aa.B.x;hy=aa.B.y;
            hh=(aa.B.hh!=null)?aa.B.hh:null;hw=(aa.B.hw!=null)?aa.B.hw:null;break;}}
        out.push({rope:!!B.rope,hinge:!!B.hinge,host:[hx,hy,hw,hh],
          e0:[+B.e0.x.toFixed(2),+B.e0.y.toFixed(2)],e1:[+B.e1.x.toFixed(2),+B.e1.y.toFixed(2)],
          x:+B.x.toFixed(2),y:+B.y.toFixed(2),aw:aw,
          dirLock:B.dirLock?{ux:+B.dirLock.ux.toFixed(3),uy:+B.dirLock.uy.toFixed(3),
                             mx:+B.dirLock.mx.toFixed(1),my:+B.dirLock.my.toFixed(1)}:null,
          anc:[B.anc[0]?(B.anc[0].B===window.__L?'HOST':'other'):null,
               B.anc[1]?(B.anc[1].B===window.__L?'HOST':'other'):null]});}
    }
    return out;
  };
  window.__grab=function(){return (typeof grab!=='undefined'&&grab&&grab.kind)?
    {kind:grab.kind,obj:grab.obj?(grab.obj.kind||'LETTER'):null}:null;};
  window.__midSnapFor=function(px,py){
    var q=hostMidSnapPoint(window.__L,px,py);
    return q?[+q.x.toFixed(2),+q.y.toFixed(2)]:null;};
  return 'r105c_ready';}"""


def reds(pg, x0, y0, x1, y1):
    return pg.evaluate("(a)=>window.__scanRed(a[0],a[1],a[2],a[3]).length",
                       [x0, y0, x1, y1])


def edge_mid_hostrel(rec, tol=0.6):
    """锚点是不是落在「宿主下边中点」上 —— 全部用**宿主自己的几何**当下限/基准：
      · 横向：锚点 x 与宿主中心 x 对齐（边中点 = 中心的垂直投影 ⇒ 横向偏移 0）
      · 纵向：锚点 y = 宿主中心 y + 半高（贴在下边那条线上）
    对照：R105-2 之前锚点落在「离端点最近的墨线点」，横向会偏 25~30px（实测 x=733 vs 700）。"""
    aw = [p for p in (rec.get("aw") or []) if p]
    hx, hy, hw, hh = rec.get("host") or [None] * 4
    if not aw or hx is None or hh is None:
        return False, "锚点/宿主几何缺失 aw=%s host=%s" % (aw, rec.get("host"))
    a = aw[0]
    dx = abs(a[0] - hx)
    dy = abs(a[1] - (hy + hh))
    return (dx < tol and dy < tol,
            "锚点=%s 宿主中心=(%.2f,%.2f) 边中点=(%.2f,%.2f) ｜ Δx=%.2f Δy=%.2f"
            % (a, hx, hy, hx, hy + hh, dx, dy))


def main():
    s = Suite(viewport=(1400, 900))
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        pg.evaluate("()=>{ensureMatter();return 1;}")

        # ---- 夹具：固定字母方框 120×80 @ (700,500)：下边 y=540，中点 (700,540) ----
        h = pg.evaluate("()=>window.__mkHost(700,500,60,40)")
        print("  宿主:", json.dumps(h, ensure_ascii=False))
        s.chk("A0 夹具自证：宿主是字母方框（kind=null、有 hw/hh）",
              h["kind"] == "null" and h["hw"] > 0 and h["hh"] > 0, str(h))
        # 函数级自证（与 R104-8 H1 同一条）：端点在下边中点旁 ⇒ hostMidSnapPoint 给中点
        q = pg.evaluate("()=>window.__midSnapFor(700,540)")
        s.chk("A0b 函数级：下边中点旁 ⇒ hostMidSnapPoint 返回 (700,540)",
              q is not None and abs(q[0] - 700) < 0.01 and abs(q[1] - 540) < 0.01, str(q))

        # ================= A 组：从面板**拖出**弹簧虚影 =================
        print("\n############ A 组：从器件面板拖出弹簧虚影，端点落在下边中点旁 ############")
        on = pg.evaluate("()=>window.__openDev()")
        s.chk("A1 器件行能展开（夹具自证）", on is True, str(on))
        chip = pg.evaluate("()=>window.__chip('spring')")
        print("  spring chip:", chip)
        s.chk("A2 chip 有真实坐标（不是 display:none 的 0,0）",
              chip and chip[2] > 10 and chip[3] > 10, str(chip))
        # 虚影中心放在 (645,540)：devEndsLocal 的弹簧两端在中心 ±55px ⇒ 右端正好落在 (700,540)
        pg.mouse.move(chip[0], chip[1])
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        pg.mouse.move(600, 460, steps=6)
        pg.wait_for_timeout(40)
        pg.mouse.move(645, 540, steps=6)
        pg.wait_for_timeout(220)          # ★不松手：停在「端点贴着下边中点」那一格
        st = pg.evaluate("()=>{var d=TOOL.devDrag;var e=d?devEndsLocal(d.id,d.x,d.y,110):null;"
                         "return {dev:d?{x:d.x,y:d.y,moved:!!d.moved,over:!!d.over}:null,"
                         "ends:e?e.map(function(p){return [+p.x.toFixed(1),+p.y.toFixed(1)];}):null};}")
        print("  A3 拖出状态:", json.dumps(st, ensure_ascii=False))
        n_red = reds(pg, 660, 500, 745, 585)
        print("  A4 下边中点周围砖红像素 =", n_red)
        s.chk("A3 虚影已经在画布上（moved + over）",
              st["dev"] and st["dev"]["moved"] and st["dev"]["over"], str(st["dev"]))
        s.chk("A4 ★拖出时就显示边中点标记（R105-2 判词之一）", n_red >= 20, "红像素=%d" % n_red)
        pg.mouse.up()
        pg.wait_for_timeout(500)
        sp = pg.evaluate("()=>window.__springs()")
        print("  A5 放下后场上的弹簧:", json.dumps(sp, ensure_ascii=False))

        # ================= B 组：抓已存在的弹簧拖到中点旁 =================
        print("\n############ B 组：抓弹簧本体拖到下边中点旁 ############")
        pg.evaluate("()=>{for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];"
                    "if(B.kind==='S'&&!B.dead)killBody(B);}return 1;}")
        pg.wait_for_timeout(150)
        made = pg.evaluate("()=>{var S=placeDevice('spring',645,600);"
                           "return S?{x:+S.x.toFixed(1),y:+S.y.toFixed(1),"
                           "e0:[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)],"
                           "e1:[+S.e1.x.toFixed(1),+S.e1.y.toFixed(1)]}:null;}")
        print("  夹具：放下一个弹簧", json.dumps(made, ensure_ascii=False))
        s.chk("B0 弹簧真的放下了", made is not None, str(made))
        gx, gy = made["x"], made["y"]
        pg.mouse.move(gx, gy)
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        g = pg.evaluate("()=>window.__grab()")
        print("  B1 pointerdown 后 grab =", g)
        s.chk("B1 pointerdown 抓到的是弹簧", g and g["kind"] == "body" and g["obj"] == "S", str(g))
        fz = pg.evaluate("()=>window.__freezeAll()")
        print("  B1b 二次冻结宿主:", json.dumps(fz, ensure_ascii=False))
        s.chk("B1b 夹具自证：宿主在产品眼里是固定物（hostIsAnvil）",
              pg.evaluate("()=>!!window.__L.fixed"), str(fz))
        # 往上拖 58px ⇒ 右端从 (700,600) 到 (700,542)（贴住下边、且在中点死区内）
        for i in range(1, 9):
            pg.mouse.move(gx, gy - 58 * i / 8)
            pg.wait_for_timeout(30)
        pg.wait_for_timeout(250)
        n_red2 = reds(pg, 660, 500, 745, 585)
        cur = pg.evaluate("()=>window.__springs()")
        print("  B2 拖动中端点:", json.dumps(cur, ensure_ascii=False))
        print("  B3 下边中点周围砖红像素 =", n_red2)
        s.chk("B3 ★拖动中就显示边中点标记（R105-2 判词之二）", n_red2 >= 20, "红像素=%d" % n_red2)
        pg.mouse.up()
        pg.wait_for_timeout(600)
        after = pg.evaluate("()=>window.__springs()")
        print("  B4 松手后:", json.dumps(after, ensure_ascii=False))
        a = after[0] if after else None
        # 松手后右端应该被吸到「下边中点」= (700,540)（x 与中点差 <1px 才算吸到中点）
        anchored = a and (a["anc"][0] is not None or a["anc"][1] is not None)
        s.chk("B4 ★松手后真的锚上了（R105-2 判词之三：靠近吸附）", bool(anchored), str(a))
        if anchored:
            mid = edge_mid_hostrel(a)
            s.chk("B5 记录的锚点落在**下边中点**（宿主相对：横向居中 + 纵向贴边）", mid[0],
                  mid[1])

        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

        # ================= C 组：宿主是**手绘/形状工具画的 W 方框** =================
        print("\n############ C 组：宿主 = W 体（画的方框）—— 用户最可能的场景 ############")
        # ★必须**全清**：B 组的字母方框与 C 组的 W 方框几何完全重合，留着它会让 C 组吸到
        #   上一组的宿主上（实测 anc='other'、host 读回 null）—— 判据就白量了。
        pg.evaluate("()=>{for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];"
                    "if(!B.dead)killBody(B);}return bodies.length;}")
        pg.wait_for_timeout(150)
        wh = pg.evaluate(r"""()=>{
          var K=mkBoundary([[640,460],[760,460],[760,540],[640,540]],{shape:'poly',closed:true});
          K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);
          window.__L=K;
          return {kind:String(K.kind),closed:!!K.closed,n:K.pts?K.pts.length:0,
                  x:K.x,y:K.y};}""")
        print("  W 方框宿主:", json.dumps(wh, ensure_ascii=False))
        s.chk("C0 夹具自证：宿主是 W 体、闭合、4 个角",
              wh["kind"] == "W" and wh["closed"] and wh["n"] == 4, str(wh))
        q2 = pg.evaluate("()=>window.__midSnapFor(700,545)")
        print("  函数级 hostMidSnapPoint(700,545) =", q2)

        on2 = pg.evaluate("()=>window.__openDev()")
        chip2 = pg.evaluate("()=>window.__chip('spring')")
        # 虚影中心 (620,545)：弹簧两端在中心 ±55 ⇒ 右端落在 (675,545)（下边中点右 25px、墨线上 5px）
        pg.mouse.move(chip2[0], chip2[1])
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        pg.mouse.move(580, 480, steps=6)
        pg.wait_for_timeout(40)
        pg.mouse.move(675, 545, steps=6)
        pg.wait_for_timeout(250)
        st2 = pg.evaluate("()=>{var d=TOOL.devDrag;var e=d?devEndsLocal(d.id,d.x,d.y,110):null;"
                          "return {dev:d?{x:d.x,y:d.y,moved:!!d.moved,over:!!d.over}:null,"
                          "ends:e?e.map(function(p){return [+p.x.toFixed(1),+p.y.toFixed(1)];}):null};}")
        print("  C1 拖出状态:", json.dumps(st2, ensure_ascii=False))
        n_red3 = reds(pg, 660, 500, 745, 585)
        print("  C2 下边中点周围砖红像素 =", n_red3)
        dbg = pg.evaluate(r"""()=>{
          var out={};
          out.mid730=hostMidSnapPoint(window.__L,730,545);
          out.mid700=hostMidSnapPoint(window.__L,700,545);
          var e={x:730,y:545},hit=null,bd=SPR_PAD;
          for(var i=0;i<bodies.length;i++){var h=bodies[i];
            if(h.dead||h===grab.obj)continue;
            var dd=distToHost(h,e.x,e.y);if(dd<bd){bd=dd;hit=h;}}
          out.bd=bd;out.hitKind=hit?(hit.kind||'LETTER'):null;
          out.q=hit?hostMidSnapPoint(hit,e.x,e.y):null;
          out.nBodies=bodies.length;
          out.pts=window.__L.pts?window.__L.pts.map(function(p){return [p[0],p[1]];}):null;
          // 标记是不是被**后画的东西盖住**了：直接画一次再扫
          cvx.setTransform(1,0,0,1,0,0);drawSnapMarker(700,540);
          out.afterManual=window.__scanRed(690,530,712,552).length;
          return out;}""")
        print("  C2b 就地调试:", json.dumps(dbg, ensure_ascii=False))
        # ★决定性实验：**手动**调一次 drawDeviceSnapHints 之后再扫。
        #   · 手动有墨 ⇒ 渲染循环没走到它 / 被后画的东西盖住；
        #   · 手动也没墨 ⇒ 提示逻辑本身在这条路径上不出点。
        pg.evaluate("()=>{document._redbg=1;}")
        man = pg.evaluate(r"""()=>{
          cvx.setTransform(1,0,0,1,0,0);
          drawDeviceSnapHints();
          var a=window.__scanRed(690,530,712,552).length;
          var st={dev:TOOL.devDrag?{id:TOOL.devDrag.id,moved:TOOL.devDrag.moved,
                   over:TOOL.devDrag.over,x:TOOL.devDrag.x,y:TOOL.devDrag.y}:null,
                  enc:(TOOL.devDrag?devEndsLocal(TOOL.devDrag.id,TOOL.devDrag.x,TOOL.devDrag.y,110):null)
                      .map(function(p){return [+p.x.toFixed(1),+p.y.toFixed(1)];})};
          return {manual:a,state:st};}""")
        print("  C2c 手动 drawDeviceSnapHints 后:", json.dumps(man, ensure_ascii=False))
        s.chk("C2c 手动调用能出标记（区分「逻辑不出点」与「渲染被盖」）", man["manual"] >= 20,
              "手动红像素=%d" % man["manual"])
        print("  pageerrors:", s.pageerrors[:3])
        s.chk("C2 ★W 方框上拖出时显示边中点标记", n_red3 >= 20, "红像素=%d" % n_red3)
        pg.mouse.up()
        pg.wait_for_timeout(600)
        sp2 = pg.evaluate("()=>window.__springs()")
        print("  C3 放下后（放置本身不吸附，与 A5 同口径）:", json.dumps(sp2, ensure_ascii=False))
        # ★吸附要看「拖一个已存在的弹簧松手」这条真实路径（与 B 组同构）——
        #   C2 的端点落在 (730,545)：离下边墨线 5px（<SPR_PAD）、离下边中点 30px（死区内），
        #   正是「该吸到中点」的构型。
        mk = sp2[0]
        gx2, gy2 = mk["x"], mk["y"]
        pg.mouse.move(gx2, gy2)
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        gg = pg.evaluate("()=>window.__grab()")
        s.chk("C3b pointerdown 抓到弹簧", gg and gg["kind"] == "body" and gg["obj"] == "S", str(gg))
        for i in range(1, 5):
            pg.mouse.move(gx2 + 3 * i / 4, gy2 + 3 * i / 4)
            pg.wait_for_timeout(30)
        n_red4 = reds(pg, 660, 500, 745, 585)
        print("  C3c 拖动中（端点贴边）砖红像素 =", n_red4, " ←★这个数**不能**当判据：")
        # ★假绿坑（本组实测抓到）：拖动中的弹簧自身高亮色落在同一色域里（近=51 / 远=0），
        #   「近−远」差值恰好是**弹簧自己的像素**，不是标记 —— 拿它判「标记存在」会永久绿。
        #   所以本组的判词只有两条**无歧义**的产物：①拖出虚影流程的红像素（C2，画布上没有弹簧，
        #   红像素只可能来自标记）；②松手后锚点的实际坐标（C4/C5，中点 vs 最近墨线点差 30px）。
        # ★负对照（同一会话、同一扫描窗）：把弹簧拖到**远离任何宿主**的地方再扫一次。
        #   差值才是「标记本身」的像素 —— 弹簧被拖动时自身的高亮色落在同一色域里，
        #   不扣掉这一份就会把「弹簧高亮」当成「标记存在」（= 假绿）。
        pg.mouse.move(400, 760, steps=6)
        pg.wait_for_timeout(250)
        n_red_far = reds(pg, 660, 500, 745, 585)
        print("  C3d 负对照（拖远）砖红像素 =", n_red_far)
        pg.mouse.move(gx2 + 3, gy2 + 3, steps=4)
        pg.wait_for_timeout(250)
        pg.mouse.up()
        pg.wait_for_timeout(600)
        sp3 = pg.evaluate("()=>window.__springs()")
        print("  C4 松手后:", json.dumps(sp3, ensure_ascii=False))
        a2 = sp3[0] if sp3 else None
        anch2 = a2 and (a2["anc"][0] is not None or a2["anc"][1] is not None)
        s.chk("C4 ★W 方框上松手后锚上了（R105-2 判词：靠近吸附）", bool(anch2), str(a2))
        if anch2:
            mid2 = edge_mid_hostrel(a2)
            s.chk("C5 记录的锚点被吸到**下边中点**（宿主相对），而不是墨线上的最近点(733,540)",
                  mid2[0], mid2[1])

    print("\nDIAG_R105C_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
