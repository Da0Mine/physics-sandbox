# -*- coding: utf-8 -*-
"""_diag_r106a.py —— R106 第 1 批：**按用户原话**复现（真鼠标 + 真器件流程），只量产物。

用户的六句话 → 四组：
  G1「我用它连接两个物体，一个物体在空中固定，另一个物体下落直接把杆子拖到地上去了」
     「此时再拖动杆子，杆子还会和那个固定的物体拖钩，松开才会弹」  ← 杆能不能吊住重物 / 会不会脱钩
  G2「我用鼠标抓取一个物体在空中，就搁那儿抓着不动，物体就会在那里不断抖动」  ← 抓持静置抖动
  G3「抓着绳子带动物体上移，鼠标一旦停止运动，绳子和物体的整体就会往下掉，哪怕不松也没用」
                                                                  ← 停顿期「被抓的东西」相对指针漂移
  G4（G3 的铰链同款）铰链当绳子抓：停顿期是否同样下掉

★本文件的判据形态（针对 R105 那把尺子暴露的盲区写的）：
  R105 的 `_diag_r105b.py` **确实量到了** bug（方块 y：600→519→**677**，停顿窗掉回 158px），
  但它只判了「绳长 ≤ len+2」与「用全窗 min 看方块有没有被提上去」——
  前者在「整体掉落但绳仍绷紧」时恒真，后者用 min（最好时刻）替掉了「结束时刻」。
  ⇒ 本文件的判据一律：
    ①「指针**最后不动**的那个窗口里，被拖的东西相对指针漂了多少」（漂移=产物）
    ②「结束时刻的状态」，不用 min/max 替掉末态
    ③ 每一组都打**自证**（夹具真的建成 / 真的抓到 / 指针真的静止）

用法：D:/python3.12.1/python.exe _diag_r106a.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R106a 用户场景复现   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__mkbox=function(cx,cy,h,fixed){
    var B=mkBoundary([[cx-h,cy-h],[cx+h,cy-h],[cx+h,cy+h],[cx-h,cy+h]],
                     {shape:'poly',closed:true});
    if(fixed){B.fixed=true;if(B.mb)Matter.Body.setStatic(B.mb,true);}
    return B;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    // ★仪器坑（本文件第一版踩过）：清场必须**同时清掉窗口引用**，否则上一组的死对象
    //   还被 __probe 当活体读 ⇒ 后面所有组的读数全是上一组的（G2/G3/G4 全废）。
    window.__A=null;window.__B=null;window.__R=null;window.__S_=null;window.__HB=null;
    return bodies.length;};
  // 指针轨迹（只读监听，不改产品）
  window.__arm=function(){
    window.__S=[];window.__on=true;window.__PT=null;
    if(!window.__ptB){document.addEventListener('pointermove',function(e){
      window.__PT=[e.clientX,e.clientY];},true);window.__ptB=1;}
    return 1;};
  window.__unarm=function(){window.__on=false;return (window.__S||[]).length;};
  window.__rows=function(){return window.__S||[];};
  // 逐帧采样器：每帧调用 __probe() 取一行
  window.__watch=function(){
    window.__S=[];window.__on=true;
    function tick(){
      if(!window.__on)return;
      var r=null;
      try{r=window.__probe();}catch(e){r={err:String(e)};}
      window.__S.push(r);
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);return 1;};

  /* ---------- G1 夹具：A 固定在空中，B 自由，杆两端各锚一个 ------------------------ */
  window.__g1=function(){
    window.__clear();ensureMatter();
    var A=window.__mkbox(500,200,30,true);
    var B=window.__mkbox(500,460,30,false);
    var R=makeRod(500,330,0,0);
    setRodLen(R,200,false);
    R.x=500;R.y=330;R.th=Math.PI/2;R.vx=0;R.vy=0;R.om=0;
    refresh(R);
    rodTryAnchor(R);
    window.__A=A;window.__B=B;window.__R=R;
    return {rodSnap:(typeof ROD_SNAP!=='undefined')?ROD_SNAP:null,
            len:R.len,anc:[!!R.anc[0],!!R.anc[1]],
            e0:[+rodEndWorld(R,0).x.toFixed(1),+rodEndWorld(R,0).y.toFixed(1)],
            e1:[+rodEndWorld(R,1).x.toFixed(1),+rodEndWorld(R,1).y.toFixed(1)],
            Ay:A.y,By:B.y};};
  window.__probe=function(){
    var A=window.__A,B=window.__B,R=window.__R;
    if(R&&R.kind==='T'){
      var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1);
      var w0=springAnchoredWorld(R,0),w1=springAnchoredWorld(R,1);
      var L=Math.hypot(e1.x-e0.x,e1.y-e0.y);
      return {t:1,By:+B.y.toFixed(2),Bx:+B.x.toFixed(2),
              L:+L.toFixed(2),len:+(R.len||0).toFixed(2),
              r0:w0?+Math.hypot(e0.x-w0.x,e0.y-w0.y).toFixed(2):null,
              r1:w1?+Math.hypot(e1.x-w1.x,e1.y-w1.y).toFixed(2):null,
              a0:!!R.anc[0],a1:!!R.anc[1],Ry:+R.y.toFixed(2)};
    }
    // S 族（弹簧/绳/铰链）被拖：量「被抓的材料点」与指针的距离 + 宿主 y
    var S=window.__S_;
    if(S){
      var pp=[pointer.x,pointer.y];
      // 被抓的材料点：按按下时的本地偏移还原到世界系
      var g=(typeof grab!=='undefined')?grab:null;
      var wx=null,wy=null;
      if(g&&g.kind==='body'&&g.obj===S){
        var th=S.th||0,c=Math.cos(th),s2=Math.sin(th);
        wx=S.x+((g.glx!=null)?g.glx:0)*c-((g.gly!=null)?g.gly:0)*s2;
        wy=S.y+((g.glx!=null)?g.glx:0)*s2+((g.gly!=null)?g.gly:0)*c;
      }
      var host=window.__HB;
      return {t:2,Sx:+S.x.toFixed(2),Sy:+S.y.toFixed(2),
              e0:[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)],
              e1:[+S.e1.x.toFixed(1),+S.e1.y.toFixed(1)],
              d:+Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y).toFixed(2),
              len:+(S.len||0).toFixed(2),
              px:+pp[0].toFixed(1),py:+pp[1].toFixed(1),
              gx:wx===null?null:+wx.toFixed(1),gy:wy===null?null:+wy.toFixed(1),
              drift:(wx===null)?null:+Math.hypot(wx-pp[0],wy-pp[1]).toFixed(2),
              hostY:host?+host.y.toFixed(2):null,
              anc:g?[!!S.anc[0],!!S.anc[1]]:null,
              gk:g?g.kind:null};
    }
    /* ★R106-4 仪器修复：**「抓着 W 体」这一支原来根本不存在** —— G2 抓的是 __HB（画出来的
     * 方框，W 体），而 __probe 只认「杆」和「S 族」，于是 G2 每帧都落到 `return {t:0}`，
     * 判据拿不到 Sx/Sy ⇒ 永远走 `else` 分支报「停顿窗采样」FAIL（实测**改前 3/3 也红**，
     * 与产品改动无关 —— 是尺子自己的盲区，如实修尺子而不是放宽判据）。
     * 量的是**被抓的材料点**（与 S 族同口径）：W 体的位姿由 Matter 掌管，用按下时的本地偏移
     * 还原到世界系，再看它相对指针漂不漂 —— 这正是用户「抓着不动却不断抖动」的判词。 */
    var HB=window.__HB;
    if(HB){
      var gh=(typeof grab!=='undefined')?grab:null;
      var hx=null,hy2=null;
      if(gh&&gh.kind==='body'&&gh.obj===HB){
        var th2=HB.th||0,ch=Math.cos(th2),sh=Math.sin(th2);
        hx=HB.x+((gh.glx!=null)?gh.glx:0)*ch-((gh.gly!=null)?gh.gly:0)*sh;
        hy2=HB.y+((gh.glx!=null)?gh.glx:0)*sh+((gh.gly!=null)?gh.gly:0)*ch;
      }
      return {t:3,Sx:+HB.x.toFixed(2),Sy:+HB.y.toFixed(2),
              gx:hx===null?null:+hx.toFixed(1),gy:hy2===null?null:+hy2.toFixed(1),
              drift:(hx===null)?null:+Math.hypot(hx-pointer.x,hy2-pointer.y).toFixed(2),
              gk:gh?gh.kind:null};
    }
    return {t:0};
  };
  /* ---------- G3 夹具：自由方块 + 绳（一端锚在方块上），抓绳中点 -------------------- */
  window.__g3=function(){
    window.__clear();ensureMatter();
    var B=window.__mkbox(700,600,40,false);
    var S=makeRope(700,560,700,360);
    springTryAnchor(S);
    window.__S_=S;window.__HB=B;
    var k=(S.anc[0]?0:(S.anc[1]?1:-1));
    window.__K=k;
    return {anc:[!!S.anc[0],!!S.anc[1]],len:S.len,
            e0:[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)],
            e1:[+S.e1.x.toFixed(1),+S.e1.y.toFixed(1)],By:B.y,
            mid:[(S.e0.x+S.e1.x)/2,(S.e0.y+S.e1.y)/2]};};
  /* ---------- G4 同款：铰链当绳抓（两端：一端锚方块、一端自由）-------------------- */
  window.__g4=function(){
    window.__clear();ensureMatter();
    /* ★R106-4 仪器修复（G4b 一直 1/3 抓空的真因）：**不是坐标过期那么简单** ——
     * 原夹具的方块是自由体、在 GRAV=2600 下持续下落，而铰链 len=0、中点必然压在方块墨线上，
     * 「读活坐标 → 80ms 后按下」这段时间里方块又掉了 ~20px ⇒ 点空（实测 grab=null）。
     * 又因为 len=0 让铰链的可抓区与宿主墨线**必然重合**，靠「把中点挪开」是躲不掉的
     * （试过：挪到静态宿主上 ⇒ 两端都锚 ⇒ 过约束，拖不动，G4c 变 25.6px）。
     * 正解：让方块**先落到地面站稳**（不再动）⇒ 铰链中点坐标静止 ⇒ 点击必中，且
     * 「拖铰链提起方块」的用户场景**一字不改**。 */
    /* ★R106-4 第二版（第一版把方块放到地面上 ⇒ 宿主不再动 ⇒ **28px 滞后那格被掩盖**，
     *   改前备份也全绿 = 尺子失去判别力，实测发现后回退）。恢复用户场景：方块**悬空**、
     *   被重力持续拉走（28px 滞后只在这种情况下出现），但抓取时机的随机性必须消掉 ——
     *   用「锚定后立刻点、并把点击坐标与提升基准都锚在**同一次 evaluate** 里现读」，
     *   再让夹具自证（G4a）守住「锚上了」这一前提。 */
    var B=window.__mkbox(700,600,40,false);
    var S=makeHinge(700,560);
    S.e0.x=700;S.e0.y=560;S.e1.x=700;S.e1.y=560;
    if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
    springTryAnchor(S);
    window.__S_=S;window.__HB=B;
    return {anc:[!!S.anc[0],!!S.anc[1]],len:S.len,
            e0:[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)],
            e1:[+S.e1.x.toFixed(1),+S.e1.y.toFixed(1)],By:B.y,cur:S.cur};};
  /* 重试锚定（方块还在下落，端点可能已飘出 SPR_PAD）+ **原子取数**：
   * ★R105 通则⑫「夹具写下的几何量，下一帧就会被求解器改掉」⇒ 锚定与读数必须在**同一次
   * evaluate 内**完成，跨 evaluate 读到的中点已经过期（这正是 G4b 1/3 抓空的老病）。 */
  window.__g4arm=function(){
    var B=window.__HB,S=window.__S_;
    if(!B||!S)return {err:'no fixture'};
    var e=anyEndPoint(S,0)||S.e0;
    S.e0.x=e.x;S.e0.y=e.y;S.e1.x=e.x;S.e1.y=e.y;
    if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
    springTryAnchor(S);
    var mx=(S.e0.x+S.e1.x)/2,my=(S.e0.y+S.e1.y)/2;
    return {anc:[!!S.anc[0],!!S.anc[1]],By:+B.y.toFixed(2),
            e0:[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)],
            mid:[+mx.toFixed(1),+my.toFixed(1)]};};
  /* ---------- G2 夹具：空中一个自由方块（真鼠标抓它）------------------------------ */
  window.__g2=function(withRope){
    window.__clear();ensureMatter();
    var B=window.__mkbox(700,300,40,false);
    var S=null,A=null;
    if(withRope){
      A=window.__mkbox(700,80,25,true);
      S=makeRope(700,110,700,240);
      springTryAnchor(S);
    }
    window.__S_=S;window.__HB=B;window.__A=A;
    return {By:B.y,Bx:B.x,rope:withRope?{anc:[!!S.anc[0],!!S.anc[1]],
            e0:[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)],
            e1:[+S.e1.x.toFixed(1),+S.e1.y.toFixed(1)],len:S.len}:null};};
  window.__grabState=function(){return (typeof grab!=='undefined'&&grab)?
    {kind:grab.kind,obj:(grab.obj&&grab.obj.kind)||null}:null;};
  return 'r106a_ready';}"""


def rows(pg):
    return pg.evaluate("()=>window.__rows()")


def stat(rs, key, tag=""):
    """取 key 的 min/max/首值/末值（末态必须给，不许被 min 替掉）"""
    v = [r.get(key) for r in rs if isinstance(r, dict) and r.get(key) is not None]
    if not v:
        return None
    return dict(n=len(v), first=v[0], last=v[-1], vmin=min(v), vmax=max(v))


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        pg.evaluate("()=>{ensureMatter();return 1;}")

        # ================= G1 杆吊重物（A 固定在空中 + B 自由） =================
        print("\n" + "=" * 70)
        print("G1 杆：A 固定在空中、B 自由、杆两端各锚一个 —— 杆能不能吊住 B？")
        print("=" * 70)
        g1 = pg.evaluate("()=>window.__g1()")
        print("  夹具:", json.dumps(g1, ensure_ascii=False))
        s.chk("G1a 夹具自证：杆两端都锚上了（r0/r1 两处都要）",
              g1["anc"][0] and g1["anc"][1], str(g1["anc"]))
        pg.evaluate("()=>window.__watch()")
        pg.wait_for_timeout(2500)
        rs = rows(pg)
        pg.evaluate("()=>window.__unarm()")
        by = stat(rs, "By")
        L = stat(rs, "L")
        r0 = stat(rs, "r0")
        r1 = stat(rs, "r1")
        print("  B.y   :", by)
        print("  杆长 L:", L, " 夹具 len =", g1["len"])
        print("  端0 残差:", r0)
        print("  端1 残差:", r1)
        s.chk("G1b ★杆吊住了 B（结束时刻 B.y ≤ 起点+8px；用末态，不用 min）",
              by and abs(by["last"] - g1["By"]) < 8.0,
              "B.y 起 %.1f → 末 %.1f（窗内 min=%.1f）" % (g1["By"], by["last"], by["vmin"]))
        s.chk("G1c ★杆没被拉长（结束时刻 |L−len| ≤ 2px）",
              L and abs(L["last"] - g1["len"]) <= 2.0,
              "L 末=%.2f vs len=%.2f（窗内 max=%.2f）" % (L["last"], g1["len"], L["vmax"]))
        s.chk("G1d 两端锚都没松（结束时刻 anc=[1,1] 且残差 ≤2px）",
              rs[-1].get("a0") and rs[-1].get("a1")
              and r0["last"] <= 2.0 and r1["last"] <= 2.0,
              "末帧 anc=[%s,%s] r0=%.2f r1=%.2f"
              % (rs[-1].get("a0"), rs[-1].get("a1"), r0["last"], r1["last"]))

        # ================= G2 抓空中方块静置（不含绳 / 含绳） =================
        for withRope in (False, True):
            tag = "含绳" if withRope else "空手"
            print("\n" + "=" * 70)
            print("G2(%s) 真鼠标抓空中方块 → 按住不动 2s：抖不抖？" % tag)
            print("=" * 70)
            g2 = pg.evaluate("(w)=>window.__g2(w)", withRope)
            print("  夹具:", json.dumps(g2, ensure_ascii=False))
            pg.evaluate("()=>window.__arm()")
            pg.evaluate("()=>window.__watch()")
            # ★纪律「墙钟手势：点击前重取活坐标」（MEMORY §2）—— 自由方块在 GRAV=2600 下
            #   200ms 就掉 50px，用夹具建时的坐标去点必然抓空（本文件第一版就是这么废的）。
            live = pg.evaluate("()=>[window.__HB.x,window.__HB.y]")
            pg.mouse.move(live[0], live[1] - 40)   # ★W 体只认墨线：抓**上边缘**
            pg.wait_for_timeout(20)
            pg.mouse.down()
            pg.wait_for_timeout(60)
            gs = pg.evaluate("()=>window.__grabState()")
            print("  pointerdown 后 grab =", gs)
            s.chk("G2(%s)a 抓到的确实是那个方块（kind=body/W）" % tag,
                  gs and gs["kind"] == "body" and gs["obj"] == "W", str(gs))
            pg.wait_for_timeout(2000)
            rs = rows(pg)
            pg.evaluate("()=>window.__unarm()")
            pg.mouse.up()
            # 停顿窗 = 后半段（指针已经不动了）
            half = rs[len(rs) // 2:]
            xs = [r.get("Sx") for r in half if r.get("Sx") is not None]
            ys = [r.get("Sy") for r in half if r.get("Sy") is not None]
            if xs:
                amp = (max(xs) - min(xs)) + (max(ys) - min(ys))
                print("  停顿后半窗：x 跨度=%.2f  y 跨度=%.2f  n=%d"
                      % (max(xs) - min(xs), max(ys) - min(ys), len(xs)))
                s.chk("G2(%s)b ★抓着不动时的抖动幅度 < 1.0px（用户报的「不断抖动」）" % tag,
                      (max(xs) - min(xs)) < 1.0 and (max(ys) - min(ys)) < 1.0,
                      "x 跨度=%.2f y 跨度=%.2f" % (max(xs) - min(xs), max(ys) - min(ys)))
            else:
                s.chk("G2(%s)b 停顿窗采样" % tag, False, str(rs[-3:]))
            pg.wait_for_timeout(300)

        # ================= G3 绳：抓绳中点提升后停住（指针不动） =================
        print("\n" + "=" * 70)
        print("G3 绳：自由方块 + 一端锚在方块上的绳，真鼠标抓绳中点 → 提升 → 停住 2s")
        print("=" * 70)
        g3 = pg.evaluate("()=>window.__g3()")
        print("  夹具:", json.dumps(g3, ensure_ascii=False))
        s.chk("G3a 夹具自证：绳锚上了", g3["anc"][0] or g3["anc"][1], str(g3["anc"]))
        pg.evaluate("()=>window.__arm()")
        pg.evaluate("()=>window.__watch()")
        pg.mouse.move(g3["mid"][0], g3["mid"][1])
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        gs = pg.evaluate("()=>window.__grabState()")
        print("  pointerdown 后 grab =", gs)
        s.chk("G3b 抓到的确实是绳（kind=body/S）",
              gs and gs["kind"] == "body" and gs["obj"] == "S", str(gs))
        for i in range(1, 8):
            pg.mouse.move(g3["mid"][0], g3["mid"][1] - 140 * i / 7)
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(120)
        pg.wait_for_timeout(2000)      # ★停住不动 2s
        rs = rows(pg)
        pg.evaluate("()=>window.__unarm()")
        pg.mouse.up()
        dr = stat(rs, "drift")
        hy = stat(rs, "hostY")
        dd = stat(rs, "d")
        print("  被抓材料点相对指针的漂移 drift:", dr)
        print("  方块 y:", hy, "（起点 %.1f）" % g3["By"])
        print("  绳长 d:", dd, " len=", g3["len"])
        half = [r.get("drift") for r in rs[len(rs) // 2:] if r.get("drift") is not None]
        print("  停顿后半窗 drift: n=%d max=%.2f"
              % (len(half), max(half) if half else -1))
        s.chk("G3c ★停顿期「被抓住的那一点」仍在指针下（drift ≤ 3px）",
              bool(half) and max(half) <= 3.0,
              "停顿后半窗 drift max=%.2f（全窗末值 %s）" % (max(half) if half else -1,
                                                          dr and dr["last"]))
        s.chk("G3d ★停顿期方块没往下掉（末态 hostY ≤ 起点+8px）",
              bool(hy) and hy["last"] <= g3["By"] + 8.0,
              "方块 y 起 %.1f → 末 %s（窗内 min=%s）"
              % (g3["By"], hy and hy["last"], hy and hy["vmin"]))

        # ================= G4 铰链当绳抓 =================
        print("\n" + "=" * 70)
        print("G4 铰链：一端锚在自由方块上，真鼠标抓铰链中点 → 提升 → 停住 2s")
        print("=" * 70)
        g4 = pg.evaluate("()=>window.__g4()")
        print("  夹具:", json.dumps(g4, ensure_ascii=False))
        # ★R106-4：方块悬空下落（28px 滞后只在这种「宿主持续被重力拉走」时才出现）⇒
        #   锚定后**立刻**取活中点并点击，不插任何 wait（窗口越长越容易点空）。
        g4a = pg.evaluate("()=>window.__g4arm()")
        print("  锚定:", json.dumps(g4a, ensure_ascii=False))
        s.chk("G4a 夹具自证：铰链锚上了", g4a.get("anc") and (g4a["anc"][0] or g4a["anc"][1]), str(g4a))
        pg.evaluate("()=>window.__arm()")
        pg.evaluate("()=>window.__watch()")
        # ★R105 通则⑫：**按下前一刻**原子现读中点（方块在 GRAV=2600 下持续下落，
        #   任何跨 evaluate 的坐标都会过期 —— 这是 G4b 1/3 抓空的老病，不修判据只修取数时机）。
        mid4 = pg.evaluate("()=>{var S=window.__S_;return [(S.e0.x+S.e1.x)/2,(S.e0.y+S.e1.y)/2];}")
        pg.mouse.move(mid4[0], mid4[1])
        pg.mouse.down()
        pg.wait_for_timeout(60)
        gs = pg.evaluate("()=>window.__grabState()")
        print("  pointerdown 后 grab =", gs, "（点击坐标 %.1f,%.1f）" % (mid4[0], mid4[1]))
        s.chk("G4b 抓到的确实是铰链（kind=body/S）",
              gs and gs["kind"] == "body" and gs["obj"] == "S", str(gs))
        # ★提升段也必须用**当前**指针位置做基准（mid4 是按下前读的、已过期）：
        #   Playwright 的 mouse.move 是绝对坐标，所以从「按下时的坐标」逐段往上推。
        pcur = pg.evaluate("()=>({x:pointer.x,y:pointer.y})")
        for i in range(1, 8):
            pg.mouse.move(pcur["x"], pcur["y"] - 140 * i / 7)
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(120)
        pg.wait_for_timeout(2000)
        rs = rows(pg)
        pg.evaluate("()=>window.__unarm()")
        pg.mouse.up()
        dr4 = stat(rs, "drift")
        hy4 = stat(rs, "hostY")
        half4 = [r.get("drift") for r in rs[len(rs) // 2:] if r.get("drift") is not None]
        print("  drift:", dr4)
        print("  方块 y:", hy4, "（起点 %.1f）" % g4["By"])
        print("  停顿后半窗 drift: max=%.2f" % (max(half4) if half4 else -1))
        s.chk("G4c ★停顿期被抓的铰链点仍在指针下（drift ≤ 3px）",
              bool(half4) and max(half4) <= 3.0,
              "停顿后半窗 drift max=%.2f" % (max(half4) if half4 else -1))

        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R106A_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
