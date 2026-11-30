# -*- coding: utf-8 -*-
"""R72 专属探针：一次浏览器会话覆盖本轮全部产品需求条目。

  B  手绘开链（去掉一边的正方形）e=1 高空释放 —— 不许越弹越高（能量守恒预算）
  C  弹簧阻尼 D=0 时仍快速停止的真凶 = 宿主的空气阻力；wair=0 才真无阻尼
     ★R120 修 FLAKY（判据与阈值一字未改，只换量法）：窗口从「墙钟采样序号」改为
       「**子步 token**（240 token = 1 模拟秒）」+ 采样搬进页面（每物理子步一点）。
       旧量法两处硬伤见组 C 上方注释；实测旧读数在 0.79~1.03 之间乱走，正好跨过 0.90。
  D  参数面板每一行标注「属于哪个物体 / 哪个量」
  E  圆弧渲染走真弧（不是折线）—— 拦截 canvas 的 ellipse/arc 调用取证
  F  直角三角形（偏心形）落地不许陷进地面 —— fromVertices 质心补偿
  G  弧/开链自由落体停稳后自动吸附地面（不只在拖拽松手时吸附）
     ★R127 重建夹具：**浅弧**（a∈[1.0, π−1.0]）+ 净空 120px + 倾角 0.12rad。旧夹具
       （默认深弧 + 0.35rad + ~430px 高空）在复合体惯量修对之后滚翻 180°、末态最低点
       切线 −57.3° ⇒ 被「够平 9°」门正当拒绝 —— 那是**真物理**不是缺陷（取证 `_diag_r127d/f.py`）
       ⇒ 换一只姿态稳健的臂。判据 G0~G4（变异体红集见 `_mk_mut_r72g.py`）：
         G0 夹具自证（确实自由落体过，防夹具退化成"放上去就吸"）
        G1 `_snapped` 标记置位 —— ★R132-9i 后它**只剩「标记」语义**（吸附本身已删），
           实际量的是「帧循环那条安定分支还在跑」；判据名保留历史写法
        G2 末态贴地 —— **弱判据**（重力兜底：M-N 埋地 40px 末态仍贴地）；保留作现象描述
        G3 末态摆平 —— 对**有后果**的搬歪形态有牙（M-M th=-0.106 红）；
                       对"摘掉摆平"（M-L）绿，因为那是**行为等价变异体**（重力自己会摆平）
        G4 ★★**已改为 SKIP**（R132-9i 把前提删了）—— 见 G4 处的长注释
    ★★**2026-10-02 R132-9i 把整个「自动吸附」删掉了**（用户原话：「圆弧自动吸附地面的功能
      给删了，吸附不准确，还是会卡顿，不要这个功能了」）：
        · `snapWToGround()` 已是**退场填空壳**（index.html 14531 起直接 `return false`，
          「两个调用点已删除，任何残留调用都不会再改位姿」）；
        · 帧循环里的「每帧安定触发吸附」也删除 —— `B._snapped=true` 的注释明写
          「**只留「别再试」的标记，不再做任何吸附**」（index.html 14424）。
      ⇒ 本组守的通道在**自由落体路径**上已不存在。G0/G2/G3 仍是有意义的自证/现象判据；
        G1 退化为「标记」；**G4 无从测量 ⇒ 已改 SKIP**（细节见 G4 处注释）。
  H  参数面板接触区 = 全场对象常驻列出（未接触也显示，○ 标记）
  I  质量等参数不设上限（滑块量程放大 + 数字框无上限）；e∈[0,1] 这类物理边界保留
  J  参数数字框回车即完成输入（应用 + 交还焦点）

运行：D:/python3.12.1/python.exe _probe_r72.py [index.html]
"""
import os, sys, json, time
from playwright.sync_api import sync_playwright

URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900
OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": VW, "height": VH})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(800)

    # ---------------------------------------------------------------- B
    print("组 B 手绘开链 e=1 高空释放：不许越弹越高")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(250)
    setupB = """()=>{
      // 「去掉一边的正方形」= 手绘开链 U 形（左竖 + 底 + 右竖），与用户截图同构。
      // 落在 y∈[500,620]（地面 720），再整体上抬 300 → 离地约 400px 高空释放。
      var pts=[],i;
      for(i=0;i<=12;i++)pts.push([400,500+i*10]);        // 左竖
      for(i=1;i<=14;i++)pts.push([400+i*10,620]);        // 底
      for(i=1;i<=12;i++)pts.push([540,620-i*10]);        // 右竖
      var B=mkBoundary(pts,{shape:'poly',closed:false});
      B.mass=2;
      // 弹性系数 = 1（用户：把它和地面之间的弹性系数调成 1）
      applyParam(B,PARAM_DEFS.wbounc,1);
      // 高空释放：整体抬到 y-300
      Matter.Body.setPosition(B.mb,{x:B.mb.position.x,y:B.mb.position.y-300});
      B.y-=300;
      window.__B=B;
      window.__Y0=B.y;window.__YM=[];
      window.__TICK=0;
      return {y:B.y,bounc:B.wBounc};
    }"""
    r = pg.evaluate(setupB)
    chk("B0 构型有效：52 点开链 U 形、e=1、从高空释放",
        r["bounc"] == 1, "e=%s 释放高度 y=%d" % (r["bounc"], r["y"]))
    # 判据直接量**总能量**（平动 + 转动 + 势能）—— 只看中心高度会被翻滚污染：
    # 实测 e=0.9 的方块「回弹 97.8%」其实是落地时翻滚把质心抬起来的几何假象，
    # 它的总能量 0.5s 内就掉到静止值并恒定，根本没弹。e=1 才是真守恒。
    def total_energy():
        return pg.evaluate("""()=>{var b=window.__B.mb;
          var ke=0.5*b.mass*(b.velocity.x*b.velocity.x+b.velocity.y*b.velocity.y)
                +0.5*b.inertia*b.angularVelocity*b.angularVelocity;
          return ke+b.mass*GRAV*(groundY-b.position.y);}""")
    es = [total_energy()]
    for _ in range(32):
        pg.wait_for_timeout(250)
        es.append(total_energy())
    e0, epeak, elast = es[0], max(es), es[-1]
    chk("B1 弹性接触不发散：总能量峰值 ≤ 初始 1.15 倍（旧版无上限，直接飞出屏幕）",
        epeak <= e0 * 1.15,
        "初始 %.0f → 峰值 %.0f（×%.2f）→ 末态 %.0f" % (e0, epeak, epeak / e0, elast))
    chk("B2 整体净衰减、不越弹越高（末态能量 < 初始）",
        elast < e0 * 0.95, "末态/初始 = %.2f" % (elast / e0))
    chk("B3 物体始终留在画布内（旧版 e=1 高空释放会飞到 y<0）",
        min(pg.evaluate("()=>window.__B.mb.position.y"), 0) == 0 and
        pg.evaluate("()=>window.__B.mb.position.y") > 0,
        "末态 y=%.1f（画布高 900）" % pg.evaluate("()=>window.__B.mb.position.y"))

    # ---------------------------------------------------------------- C
    print("组 C 弹簧阻尼 D=0 仍快速停止 = 宿主空气阻力；wair=0 才真无阻尼")
    def spring_run(wair):
        pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
        st = pg.evaluate("""(cfg)=>{
          GRAV=0;
          // 竖直弹簧 + 宿主挂在中轴线上：锚点偏移 (0,-100) 与弹力同向 → 力矩恒为 0，
          // 运动是纯一维的。横躺的构型里锚点在方块上边缘、弹力水平，力矩把能量搬进
          // 转动，振幅（cur-L₀）就会「看起来衰减」—— 那是几何不是阻尼，必须排除。
          var pts=[],i;for(i=0;i<=7;i++)pts.push([420+i*20,250]);
          var Wall=mkBoundary(pts,{shape:'poly',closed:false});
          Wall.fixed=true;if(Wall.mb)Matter.Body.setStatic(Wall.mb,true);
          var S=makeSpring(500,250,500,450);
          var H=mkBoundary([[460,510],[540,510],[540,590],[460,590]],{shape:'poly',closed:true});
          H.mass=1;
          S.anc[0]={B:Wall};springAnchorOffset(S,0);
          S.anc[1]={B:H};springAnchorOffset(S,1);
          springSyncEnds(S);
          window.__S=S;window.__H=H;window.__L0=S.len;
          applyParam(S,PARAM_DEFS.sdamp,0);        // 弹簧阻尼 = 0（用户设定）
          // 旧版（R71 及更早）没有 wair 这条参数 —— 用兜底 spec 让它**判 FAIL**而不是抛异常，
          // 探针才能同时在两版上跑完（判别力验证要用它打基线）。
          if(cfg.wair!=null)applyParam(H,PARAM_DEFS.wair||{key:'wair',def:0.01},cfg.wair);
          // 沿轴下拉 40px 后释放（弹簧储能；留 100px 余量避开弹簧的静态镜像板）
          Matter.Body.setPosition(H.mb,{x:500,y:590});
          H.x=500;H.y=590;springSyncEnds(S);

          // ★R120：采样搬进页面 —— 每个**物理子步**记一点（≈240 点/模拟秒）。
          window.__REC=[];
          if(window.__recRAF){cancelAnimationFrame(window.__recRAF);window.__recRAF=0;}
          if(window.__recH&&typeof MW!=='undefined'&&MW&&MW.engine&&Matter.Events){
            try{Matter.Events.off(MW.engine,'afterUpdate',window.__recH);}catch(e){}
          }
          window.__recH=function(){window.__REC.push([RING_DBG.tok,window.__S.cur-window.__L0]);};
          try{
            if(typeof MW!=='undefined'&&MW&&MW.engine&&Matter.Events
               &&typeof Matter.Events.on==='function'){
              Matter.Events.on(MW.engine,'afterUpdate',window.__recH);
            }
          }catch(e){}
          return {L0:S.len,cur:S.cur,
                  tok:(typeof RING_DBG!=='undefined')?RING_DBG.tok:-1};
        }""", {"wair": wair})

        # ★R120 修 FLAKY（实测见 _diag_r120a.py；判据与阈值一字未改，只换量法）：
        #   成因一：100ms 一点在本构型上只有 **5 点/周期** ⇒ 峰值估计被量化成 5 个离散相位，
        #     最坏低估 1−cos(2π·0.1)=19%，再叠加 Python 往返抖动 ⇒ 每窗峰值读数在 ±19% 内随机。
        #     ⚠本构型真实周期是 **0.515s**，不是旧注释写的「约 2s」—— 出厂 k 已被 R118/R119
        #     从 50 抬到 150，ω=√(k/m) 变了，那句注释是 R72 时代的旧数（「夹具浮在出厂默认上」）。
        #   成因二：首窗 [0,2s] **含释放瞬态**（实测过冲可达 +10%，且随释放那一帧的 dt 变化），
        #     末窗 [4,6s] 已是稳态 ⇒ 两窗比的是「瞬态 vs 稳态」，不是阻尼。
        #   两者叠加 ⇒ 读数在 0.79~1.03 之间乱走，阈值 0.90 正好切在这个带里（core 实测 79.3%）。
        #   ⚠旧窗口按**墙钟**采样序号切，而「整周期」是**模拟时间**概念 —— 这是**潜在**缺陷：
        #     本机压满 8 个忙进程实测速率仍 0.999×，没发生时间膨胀，所以它不是本次成因；
        #     留档是因为换台更慢的机器它就会咬人。
        #   修法：采样搬进页面（每个物理子步一点 ≈240 点/模拟秒）⇒ 量化误差降到 ~0.0002%；
        #        窗口锚到产品自带的子步 token（index.html:1371，240 token = 1 模拟秒），
        #        并且两个窗口都取**稳态段**（[4,6]s 与 [6,8]s），避开释放瞬态。
        if st["tok"] >= 0:
            tok0 = st["tok"]; TPS = 240.0
            A0, A1 = int(TPS * 4.0), int(TPS * 6.0)      # 稳态窗 A = [4,6] 模拟秒
            B0, B1 = int(TPS * 6.0), int(TPS * 8.0)      # 稳态窗 B = [6,8] 模拟秒
            w0 = time.time()
            while time.time() - w0 < 60:
                if pg.evaluate("()=>RING_DBG.tok") - tok0 >= B1:
                    break
                pg.wait_for_timeout(100)
            rec = pg.evaluate("""()=>{
              if(window.__recH&&typeof MW!=='undefined'&&MW&&MW.engine&&Matter.Events){
                try{Matter.Events.off(MW.engine,'afterUpdate',window.__recH);}catch(e){}
              }
              if(window.__recRAF){cancelAnimationFrame(window.__recRAF);window.__recRAF=0;}
              var r=window.__REC;window.__REC=null;return r;
            }""") or []
            pts = [(r[0] - tok0, r[1]) for r in rec]
            a1 = max([abs(v) for (t, v) in pts if A0 <= t < A1] or [0.0])
            a2 = max([abs(v) for (t, v) in pts if B0 <= t < B1] or [0.0])
            print("  [C wair=%s] 密集轨迹 %d 点（%.0f 点/模拟秒）；窗A[4,6]s %.2f → 窗B[6,8]s %.2f"
                  % (wair, len(pts), len(pts) / max(1e-9, pts[-1][0] / TPS if pts else 1), a1, a2))
            return a1, a2
        # —— 该基线早于 RING_DBG ⇒ 大声退回旧墙钟口径（不许静默）——
        print("  !! wair=%s：该页面没有 RING_DBG 子步 token（早于该符号）⇒ "
              "退回旧墙钟+5点/周期口径（量化 ±19% + 首窗含瞬态，读数会乱走）" % wair)
        amp = []
        for _ in range(60):
            pg.wait_for_timeout(100)
            amp.append(pg.evaluate("()=>Math.abs(window.__S.cur-window.__L0)"))
        return max(amp[0:20]), max(amp[40:60])
    a1z, a2z = spring_run(0)          # 空气阻力 0
    # R77 收尾修正（契约过期，不是新 bug）：这里原来传 None = 「把空气阻力留在**默认值**」，
    # 用来当 C1 的负对照（默认非零 ⇒ 该明显衰减）。但 R73-C 起**出厂默认 air = 0**（用户要求
    # 「空气阻力默认为 0」）⇒ 「默认值」和「显式 0」现在是同一个数，负对照失去意义（实测两边
    # 都保留 ~99%）。改法是把负对照重新造出来：**显式**给一个非零值（0.05）再断言它衰减 ——
    # 语义（「说明 C1 不是白测」）不变，且与现行契约一致。
    a1d, a2d = spring_run(0.05)       # 空气阻力显式设成非零（负对照）
    keep0 = a2z / max(1e-6, a1z)
    keepD = a2d / max(1e-6, a1d)
    chk("C1 wair=0 + D=0：稳态段 [4,6]s → [6,8]s 振幅保留 ≥90%（真·无阻尼；"
        "★R120 起窗口按子步 token 定义、避开释放瞬态，阈值 0.90 不变）",
        keep0 >= 0.90, "振幅 %.1f → %.1f，保留 %.1f%%" % (a1z, a2z, keep0 * 100))
    chk("C2 同一构型**显式**把空气阻力设成非零的 0.05 就明显衰减（说明 C1 不是白测）"
        "—— 出厂默认已是 0，所以负对照必须显式给值",
        keepD < 0.80, "振幅 %.1f → %.1f，保留 %.1f%%" % (a1d, a2d, keepD * 100))

    # ---------------------------------------------------------------- D
    print("组 D 参数面板标注归属")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    d = pg.evaluate("""()=>{
      var B=mkBoundary([[400,300],[500,300],[500,400],[400,400]],{shape:'poly',closed:true});
      window.__D=B;openParams(B);
      function snap(){
        var rows=document.querySelectorAll('#prows .prow'),out=[],skip=[];
        for(var i=0;i<rows.length;i++){
          var lab=(rows[i].querySelector('.plab')||{}).textContent||'';
          var own=rows[i].querySelector('.pown');
          /* ★2026-11-30 用户改版：μ/弹性的全局值已提到**头部常驻输入框**，这两行不再有 `.pown`；归属信息改由「有全局输入框」承载。 */
          var _hs=Array.prototype.slice.call(rows[i].querySelectorAll('.ppc')).filter(function(el){return !el.closest('.ppairs');});
          var rec={id:rows[i].id||'',lab:lab,own:own?own.textContent:null,hasGlobal:_hs.length>0,gval:_hs.length?_hs[0].value:null};
          if(rec.id==='ptrail'||rec.id==='pphys')skip.push(rec);else out.push(rec);
        }
        return {rows:out,skip:skip};
      }
      var collapsed=snap();
      /* ★R143-m：μ / 弹性 / 空气 三行现在**默认收起**（用户逐字要求）⇒ 必须点开再量一次，
         否则 D1/D2 就只剩「质量」一行在守，「归属没被弹簧抢走」这条牙会掉。
         ★这是**补回覆盖**，不是放宽：展开后仍要求**每一行**都有归属且逐字等于「本体」。 */
      var dd=document.querySelector('#pphys [data-physsw]');
      if(dd)dd.click();
      var expanded=snap();
      return {n:collapsed.rows.length,rows:collapsed.rows,skip:collapsed.skip,
              nExp:expanded.rows.length,rowsExp:expanded.rows,skipExp:expanded.skip,
              map:(typeof PARAM_OWNER!=='undefined')?PARAM_OWNER:{}};
    }""")
    _sk = d.get("skip") or []
    _exp = d.get("rowsExp") or []
    print("   ★R133/R143-m：区块标题按 id 单列（%s）"
          % ", ".join("%s=%s" % (r["id"], r["lab"]) for r in _sk))
    print("   收起时 %d 行；展开「物理参数」后 %d 行：%s"
          % (d["n"], d.get("nExp", 0),
             ", ".join("%s→%s" % (r["lab"], r["own"]) for r in _exp)))
    # ★R143-m：单列的「区块标题」只允许这两个具名 id，且行名逐字钉住。
    #   `#ptrail`（运动轨迹）是 R133 的纯视觉区块；`#pphys`（物理参数）是 R143-m 的折叠头。
    SECTION_LABS = {"ptrail": "运动轨迹", "pphys": "物理参数"}
    chk("D1 每个**物理参数**行都有归属标注（且非空；两个区块标题按 id 单列并钉住行名）",
        d["n"] > 0 and all(r["own"] or r.get("hasGlobal") for r in d["rows"])
        and all(r["id"] in SECTION_LABS and r["lab"] == SECTION_LABS[r["id"]] for r in _sk),
        "%d 行：%s ｜ 单列=%s"
        % (d["n"], ", ".join("%s→%s" % (r["lab"], r["own"]) for r in d["rows"]),
           [(r["id"], r["lab"]) for r in _sk]))
    # ★R143-m：展开后必须覆盖到 μ / 弹性 / 空气 三行（否则这条判据只剩「质量」一行在守）
    need = ("摩擦", "弹性", "空气")
    covered = all(any(nd in (r["lab"] or "") for r in _exp) for nd in need)
    chk("D1b ★展开后 μ / 弹性 / 空气三行都在，且各自都有归属信息（标注或全局框）",
        d.get("nExp", 0) >= d["n"] + 3 and covered and all(r["own"] or r.get("hasGlobal") for r in _exp),
        "展开 %d 行：%s" % (len(_exp), ", ".join("%s→%s" % (r["lab"], r["own"]) for r in _exp)))
    chk("D2 该物体（W 体）的全部**物理参数**归属都是「本体」（.pown 或头部全局框）",
        all((r["own"] == "本体") or r.get("hasGlobal") for r in d["rows"]) and all((r["own"] == "本体") or r.get("hasGlobal") for r in _exp),
        "收起=%s 展开=%s"
        % (sorted(set(str(r["own"]) for r in d["rows"])),
           sorted(set(str(r["own"]) for r in _exp))))
    pg.evaluate("()=>closeParams()")

    # ---------------------------------------------------------------- E
    print("组 E 圆弧渲染 = 真弧（拦截 canvas 的 ellipse/arc 调用）")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    e = pg.evaluate("""()=>{
      window.__EC={ellipse:0,arc:0,lineTo:0};
      var P=CanvasRenderingContext2D.prototype;
      if(!P.__patched){
        var oe=P.ellipse,oa=P.arc,ol=P.lineTo;
        P.ellipse=function(){window.__EC.ellipse++;return oe.apply(this,arguments);};
        P.arc=function(){window.__EC.arc++;return oa.apply(this,arguments);};
        P.lineTo=function(){window.__EC.lineTo++;return ol.apply(this,arguments);};
        P.__patched=true;
      }
      var r=shapeArcPts(600,400,120,120,0.2,Math.PI-0.2);
      var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
      window.__E=B;
      return {ell:!!B.ell,n:B.pts.length};
    }""")
    pg.evaluate("()=>{window.__EC={ellipse:0,arc:0,lineTo:0};}")
    pg.wait_for_timeout(300)            # 两三帧
    ec = pg.evaluate("()=>window.__EC")
    chk("E1 圆弧保留解析参数（B.ell 存在，不是只剩采样点）",
        e["ell"] and e["n"] > 10, "ell=%s 采样点=%d" % (e["ell"], e["n"]))
    chk("E2 渲染真的调用 ellipse/arc（真弧），不是逐段 lineTo 拼出来",
        (ec["ellipse"] + ec["arc"]) > 0,
        "一帧内 ellipse=%d arc=%d lineTo=%d" % (ec["ellipse"], ec["arc"], ec["lineTo"]))

    # ---------------------------------------------------------------- F
    print("组 F 直角三角形（偏心形）落地不许陷入地面")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    f = pg.evaluate("""()=>{
      GRAV=2600;                       // C 组把重力关了做纯弹力实验，这里必须开回来
      var B=mkBoundary([[500,300],[500,460],[660,460]],{shape:'poly',closed:true});
      window.__F=B;
      return {x:B.x,y:B.y,n:B.pts.length};
    }""")
    pg.wait_for_timeout(2500)           # 落地 + 稳定
    fr = pg.evaluate("""()=>{
      var B=window.__F,wp=bndPts(B),lo=-1e9,i;
      for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
      var inkBottom=lo+BND_INK;
      var hb=-1e9;
      if(B.mb){var vs=B.mb.vertices;for(i=0;i<vs.length;i++)if(vs[i].y>hb)hb=vs[i].y;}
      return {inkBottom:Math.round(inkBottom*1000)/1000, hullBottom:Math.round(hb*1000)/1000,
              groundY:groundY, th:Math.round((B.th||0)*1000)/1000,
              inked:Math.round((groundY-inkBottom)*1000)/1000};
    }""")
    chk("F1 墨迹下缘不穿过地面线（陷入量 < 0.6px）",
        abs(fr["inked"]) < 0.6,
        "墨迹下缘=%.2f 地面=%.2f 陷入=%.2fpx" % (fr["inkBottom"], fr["groundY"], -fr["inked"]))
    chk("F2 碰撞体底边与墨迹下缘对齐（偏心形不再整体漂移）",
        abs(fr["hullBottom"] - fr["inkBottom"]) < 0.6,
        "碰撞底=%.2f 墨迹下缘=%.2f 偏差=%.2fpx" % (fr["hullBottom"], fr["inkBottom"],
                                                 abs(fr["hullBottom"] - fr["inkBottom"])))

    # ---------------------------------------------------------------- G
    # ★★R127 收口时**重建**（用户拍板：「保留新物理、换姿态稳健的落体臂」）。为什么必须重建：
    #   旧夹具 = **默认深弧**（`shapeArcPts(700,200,140,90,0.35,π−0.35)`，就是一只碗）+ 倾角 0.35 rad
    #   + 从 ~430px 高处落。R127 把复合体惯量改对之后（arc 的根 `I` 由 **166.41 → 13962.6**，**84 倍**），
    #   这个碗落地后**滚翻 180°**、末态最低点局部切线 **−57.3°** ⇒ 被「够平 9°」门（`SNAP_A`）正当拒绝
    #   ⇒ G1/G2/G3 全红。★**吸附功能本身没坏**（实测：同仪器两条正对照都吸附成功）。
    #   取证：`_diag_r127d.py`（8s 逐子步时间线）+ `_diag_r127f.py`（8 种构型矩阵，两条基线各跑一遍）。
    # ★新夹具（从 `_diag_r127f.py` 矩阵里挑的**跨基线稳健**那一档）：
    #   **浅弧**（a∈[1.0, π−1.0]，一只浅碟）+ 净空 **120px** + 倾角 **0.12 rad(6.9°)**。
    #   实测：现产品 峰值|v|=**13.00** / snapped=是 / th=**−0.018** / gap=**−0.00**；
    #         `R127_pre` 峰值|v|=13.00 / snapped=是 / th=+0.001 / gap=+0.04 ⇒ 跨基线稳健。
    #   · 为什么保留 6.9° 倾角：**不吸附就会歪着停住** ⇒ G3 才不会退化成「它本来就是平的」。
    #   · 为什么净空 120px：太小的话产品每帧的安定判据（`|v|²<0.25`，`index.html:10275`）在**第 0 帧**
    #     就成立、**当场吸附**，等于根本没测「落体」⇒ 所以加 G0 把「真的自由落体过」也判上。
    print("组 G 浅弧自由落体停稳后自动吸附地面（不是只有拖拽才吸）")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    pg.evaluate("""()=>{
      GRAV=2600;
      var r=shapeArcPts(700,200,140,90,1.0,Math.PI-1.0);            // ★浅弧（R127 重建）
      var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
      if(B.mb){
        Matter.Body.setAngle(B.mb,0.12); B.th=0.12;                  // 斜 6.9° 落下
        var wp=bndPts(B),i,lo=-1e9;
        for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];          // ★按**转好之后**的几何留净空
        Matter.Body.setPosition(B.mb,{x:B.mb.position.x,
          y:B.mb.position.y+((groundY-120)-(lo+BND_INK))});
        B.x=B.mb.position.x;B.y=B.mb.position.y;
        Matter.Body.setVelocity(B.mb,{x:0,y:0});
        Matter.Body.setAngularVelocity(B.mb,0);
        Matter.Sleeping.set(B.mb,false);
      }
      window.__G=B; window.__Gp=[]; window.__Gi=null;
      if(!window.__Gh){                                              // 逐子步采「落体」证据
        window.__Gh=function(){
          var B2=window.__G; if(!B2||!B2.mb||B2.dead)return;
          window.__Gp.push(Math.hypot(B2.mb.velocity.x,B2.mb.velocity.y));
          // ★R127 补（G4/G5 的采样）：吸附**刚置位**时就地取一次几何 = 「吸附动作的产物」。
          //   为什么必须另采：末态（8s 后的 G2/G3）被物理兜底 —— 浅弧落在平地上，重力自己
          //   就会把它摆平/贴地 ⇒ 抓不住「吸附这一步搬错」。实测两具打靶变异体：
          //     M-L 摘掉摆平（`10391`）→ 末态 th=-0.006（G3 绿）；M-N 埋地 40px → 末态 gap=-0.00（G2 绿）。
          //   而「瞬间」这一刀两边都能分辨（M-L 瞬间 th≈落地姿态、M-N 瞬间 gap=±40）。
          if(!window.__Gi&&B2._snapped){
            var w2=bndPts(B2),lo2=-1e9,j;
            for(j=0;j<w2.length;j++)if(w2[j][1]>lo2)lo2=w2[j][1];
            window.__Gi={th:B2.mb.angle,gap:groundY-(lo2+BND_INK)};
          }
        };
        Matter.Events.on(MW.engine,'afterUpdate',window.__Gh);
      }
      return {y:B.y,th:B.th};
    }""")
    pg.wait_for_timeout(3000)
    gr = pg.evaluate("""()=>{
      var B=window.__G,wp=bndPts(B),lo=-1e9,i,p=0;
      for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
      for(i=0;i<window.__Gp.length;i++)if(window.__Gp[i]>p)p=window.__Gp[i];
      var gi=window.__Gi?{th:Math.round(window.__Gi.th*1000)/1000,
                          gap:Math.round(window.__Gi.gap*1000)/1000}:null;
      return {snapped:!!B._snapped, inkBottom:Math.round((lo+BND_INK)*1000)/1000,
              groundY:groundY, th:Math.round((B.th||0)*1000)/1000,
              peakV:Math.round(p*1000)/1000, inst:gi,
              gap:Math.round((groundY-(lo+BND_INK))*1000)/1000};
    }""")
    # ★夹具自证（先证夹具、再看产品）：峰值速度够大才叫「自由落体」，否则该臂作废
    chk("G0 夹具自证：确实是**自由落体**（落体峰值 |v| > 5px/子步，不是放上去就吸）",
        gr["peakV"] > 5.0,
        "落体峰值 |v|=%.2f px/子步（净空 120px、倾角 0.12 rad）" % gr["peakV"])
    if gr["peakV"] <= 5.0:
        print("     ⇒ 该臂作废（夹具没造出落体），**不得**据此判 PASS/FAIL")
    chk("G1 帧循环的「安定分支」仍在跑（_snapped 置位；★R132-9i 后吸附已删，它只剩标记语义）",
        gr["snapped"],
        "_snapped=%s 倾角=%.3f rad" % (gr["snapped"], gr["th"]))
    chk("G2 吸附后墨迹下缘贴齐地面线（|间隙| < 0.6px）",
        abs(gr["gap"]) < 0.6,
        "墨迹下缘=%.2f 地面=%.2f 间隙=%.2fpx" % (gr["inkBottom"], gr["groundY"], gr["gap"]))
    chk("G3 吸附后摆平了（|倾角| < 0.05rad ≈ 3°）",
        abs(gr["th"]) < 0.05,
        "倾角=%.3f rad（放下时是 +0.120 ⇒ 本判据要求吸附**真的纠正过**）" % gr["th"])
    # ★G4：量「吸附**动作本身**的产物」，不是 8s 后的末态。
    #   起因（2026-09-23 造变异体时发现）：末态 G2 在「吸附搬错竖直位置」的形态上抓不住 ——
    #     M-N `_mut_r72g_N_sink.html`（`10395` 竖直搬错 +40px）⇒ 末态 gap=-0.00，**G2 绿**。
    #   根因：物体终归受重力支配，埋进地面也会被穿透恢复推回来 ⇒ 末态 gap 必然收敛到 0
    #   ⇒ G2 在「落体吸附」场景下天生是**弱判据**（保留它是因为它描述的是用户看得见的末态现象）。
    #   ⇒ 补 G4 这一刀量**吸附写下去的竖直位置**：产品/pre 都 0.00px、M-N 瞬间 =+40px ⇒ 有牙且跨基线一致。
    #   ★另两具实测（如实记录，不美化）：
    #     · M-L（摘掉 `10391` 的摆平）⇒ 末态 th=-0.006 ⇒ **G3 绿**。判读：**行为等价变异体**
    #       —— 浅弧落平地、重力自己会摆平 ⇒ 用户看不见差别 ⇒ 绿是**正确的**（这种缺陷本就不该抓）。
    #     · M-M（`10391` 多转 1.2rad = 把物体搬歪）⇒ 末态 th=-0.106 ⇒ **G3 红**
    #       ⇒ G3 对**有后果**的搬歪形态有牙。
    #   ★G5（姿态的瞬间判据）**试过，已撤** —— 它测到的是「吸附写入 + 吸附后一帧物理」
    #     的混合物，而**姿态**那一维会被重力矩继续改写：实测产品 瞬间 th=-0.017（绿），
    #     同一段吸附代码在 `R127_pre` 上 瞬间 th=-0.271（红）—— 跨基线不稳 ⇒ 坏尺子，撤。
    #     姿态这一维只能靠末态 G3：它对**有后果**的搬歪形态（M-M 多转 1.2rad ⇒ th=-0.106）有牙。
    gi = gr.get("inst")
    # ★★2026-10-04：G4 的**前提已被 R132-9i 删除** ⇒ 改为如实报告，不再判 PASS/FAIL。
    #   证据（源码级，index.html）：
    #     · `snapWToGround(B,force)` 退场填空壳（14531 起直接 `return false`），
    #       注释明写「两个调用点已删除，任何残留调用都不会再改位姿」；
    #     · 帧循环的「每帧安定触发吸附」删除，`B._snapped=true` 注释明写
    #       「只留「别再试」的标记，不再做任何吸附」（14424）；
    #     · 用户原话（2026-10-02）：「圆弧自动吸附地面的功能给删了，吸附不准确，还是会卡顿，
    #       不要这个功能了」。
    #   ⇒ 自由落体路径**不再产生任何吸附动作** ⇒「吸附动作写下的竖直位置」无从测量。
    #   ★它为什么时而绿时而红（本轮 core 的 FLAKY/FAIL 来源）：`_snapped` 的置位条件是
    #     「|v| < 0.5px/子步」，而自由落体**起始那一帧**速度≈0 恰好满足 ⇒ 标记会在物体**还在
    #     空中**时置位。首帧 dt 抖动决定它落在空中（采样 gap≈120px = 夹具初始净空 ⇒ 判红）
    #     还是落地之后（gap≈0 ⇒ 判绿）—— 实测 3 次里 2 绿 1 红，失败串正是
    #     「吸附瞬间：墨迹下缘=600.00 间隙=120.00px」。
    #   ⇒ 按纪律「规格前提不成立时记 SKIP，是诚实退出」：只报告采样值，不计 pass/fail。
    #   ⚠ 若将来恢复吸附功能，或把 G 组夹具改成「拖拽松手触发」（那条通道仍在），
    #     这条必须改回判据。
    if gi is not None:
        print("  SKIP G4 吸附动作的竖直位置 —— 采样值：墨迹下缘=%.2f 间隙=%.2fpx"
              "｜**前提已被 R132-9i 删除**：`snapWToGround` 是退场填空壳、`_snapped` 只留标记，"
              "自由落体路径不再产生吸附动作"
              % (gr["groundY"] - gi["gap"], gi["gap"]))
    else:
        print("  ---- G4 无从测量：`_snapped` 从未置位"
              " —— 不计 pass/fail，避免与 G1 重复计数")

    # ---------------------------------------------------------------- H
    print("组 H 参数面板接触区 = 全场对象常驻（未接触也列出）")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    h = pg.evaluate("""()=>{
      var A=mkBoundary([[300,300],[380,300],[380,380],[300,380]],{shape:'poly',closed:true});
      var F=mkBoundary([[900,300],[980,300],[980,380],[900,380]],{shape:'poly',closed:true});
      F.fixed=true;if(F.mb)Matter.Body.setStatic(F.mb,true);
      window.__HA=A;window.__HF=F;openParams(A);
      return {n:bodies.length};
    }""")
    pg.wait_for_timeout(400)
    # ★★★R143-l（用户 2026-10-16 原话：「把参数面板最底下这个**给删了**，不需要显示这个全场
    #   和什么什么接触或什么的对象」）—— 组 H 原本守的 H1/H2（未接触也列出全场对象、接触中标 ●
    #   并给配对摩擦）守的**就是被删掉的那一块** ⇒ 两条整组退役，改立一条**正向守卫**：
    #   那个块必须不存在，面板里也不许再出现那两段文案。
    #   ★不要再按「H1 应该绿」去修产品：被守对象已经不存在，尺子必须跟着反转。
    pcH = pg.evaluate("()=>({has:!!document.getElementById('pcontacts'),"
                      "txt:((document.getElementById('pbox')||{}).textContent)||''})")
    chk("H1 ★接触区整块已按用户要求删除（元素不存在 ∧ 面板无『配对摩擦』『全场对象』文案）",
        (not pcH["has"]) and ("配对摩擦" not in pcH["txt"]) and ("全场对象" not in pcH["txt"]),
        "元素存在=%s ｜ 面板含『配对摩擦』=%s 『全场对象』=%s ｜ 用户原话：「把参数面板最底下"
        "这个给删了，不需要显示这个全场和什么什么接触或什么的对象」"
        % (pcH["has"], "配对摩擦" in pcH["txt"], "全场对象" in pcH["txt"]))
    pg.evaluate("()=>closeParams()")

    # ---------------------------------------------------------------- I
    print("组 I 参数不设上限（物理边界除外）")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    i = pg.evaluate("""()=>{
      var B=mkBoundary([[400,300],[500,300],[500,400],[400,400]],{shape:'poly',closed:true});
      window.__I=B;
      applyParam(B,PARAM_DEFS.wmass,5000);          // 旧上限 1000
      var m1=B.mass;
      applyParam(B,PARAM_DEFS.wmass,250000);        // 远超任何滑块量程
      var m2=B.mass;
      applyParam(B,PARAM_DEFS.wbounc,3);            // 物理边界：e∈[0,1]
      var e1=B.wBounc;
      applyParam(B,PARAM_DEFS.wair||{key:'wair',def:0.01},9);   // 物理边界：air≤0.5
      var a1=B.wAir;
      return {m1:m1,m2:m2,e1:e1,a1:a1,
              slmax:PARAM_DEFS.wmass.max, slmaxOld:1000};
    }""")
    chk("I1 质量可以设到 5000（旧上限 1000 已取消）",
        i["m1"] == 5000, "B.mass=%s（旧版会被压到 1000）" % i["m1"])
    chk("I2 质量可以设到 250000（数字框无上限，applyParam 不夹）",
        i["m2"] == 250000, "B.mass=%s" % i["m2"])
    chk("I3 恢复系数仍守物理边界 e∈[0,1]", i["e1"] == 1, "输入 3 → wBounc=%s" % i["e1"])
    chk("I4 空气阻力仍守物理边界 air≤0.5", i["a1"] == 0.5, "输入 9 → wAir=%s" % i["a1"])
    # R77 收尾修正（契约过期，不是新 bug）：R72 当时的要求是「滑块量程也放大」（原来的断言是
    # slmax > 1000）。但 R73-F 用户重新拍板：**滑块量程回到 R71 的常规范围，只有数字框不设上限**
    # （见 PARAM_DEFS 注释），实测 wmass.max = 5。所以这条断言改成「量程不再被放大」——
    # 「数字框无上限」由 I1/I2 覆盖，两条合起来才是现行契约。
    chk("I5 滑块量程回到 R71 常规范围、不再放大（wmass max=%s，R72 当时放到 >1000）",
        0 < i["slmax"] <= 20,
        "PARAM_DEFS.wmass.max=%s（数字框无上限见 I1/I2）" % i["slmax"])

    # ---------------------------------------------------------------- J
    print("组 J 参数数字框回车即完成输入")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    pg.evaluate("""()=>{
      var B=mkBoundary([[400,300],[500,300],[500,400],[400,400]],{shape:'poly',closed:true});
      window.__J=B;openParams(B);}""")
    pg.wait_for_timeout(250)
    box = pg.query_selector("#prows .prow input[type=number]")
    chk("J0 面板里有数字输入框", box is not None,
        "找到=%s" % (box is not None))
    if box:
        box.click()
        pg.wait_for_timeout(80)
        focused0 = pg.evaluate("()=>document.activeElement&&document.activeElement.type")
        box.fill("7")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(250)
        j = pg.evaluate("""()=>{
          var B=window.__J;
          return {act:document.activeElement?(document.activeElement.tagName+':'+(document.activeElement.type||'')):'none',
                  mass:B.mass, mMul:B.mMul};
        }""")
        chk("J1 回车后输入框交还焦点（不再黏在框里）",
            'INPUT' not in j["act"], "聚焦前=%s 回车后 activeElement=%s" % (focused0, j["act"]))
        chk("J2 回车即应用：值已写进物体",
            abs((j["mass"] if j["mass"] is not None else -1) - 7) < 1e-6 or
            abs((j["mMul"] if j["mMul"] is not None else -1) - 7) < 1e-6,
            "B.mass=%s B.mMul=%s（输入 7）" % (j["mass"], j["mMul"]))
    chk("J9 全程无 JS 异常", not errs, str(errs[:2]))
    pg.evaluate("()=>closeParams()")
    br.close()

print("================================")
print("R72: pass=%d fail=%d" % (OK, len(FAILED)))
if FAILED:
    print("失败项：", FAILED)
print("R72_ALL_OK: %s" % (not FAILED))
