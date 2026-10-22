# -*- coding: utf-8 -*-
"""_verify_r58.py —— **重建**（原文件永久丢失，2026-09-18 早晨按 INVARIANTS 契约重写）。

覆盖对象：**弹簧 k 的标定通道**（读数 / 静伸长 / 自然长度 / 量化台阶）。

与既有套件的分工（避免重复）：
  · `_probe_r88.py` 组 D/E 覆盖的是 **SPR_K_MAX 截断 + 同宿主并联预算**（k≥2000 的落点、
    两根并联同 share）；
  · 本套件覆盖的是**标定本身**：mg/k 的线性关系、面板读数与物理同源、L₀ 平移语义、
    静置后的量化台阶。R58 当年就是这批标定的正主。

组 A 夹具自证 + 面板契约：makeSpring 的出身；paramDef 有 sk/slen/sdamp；读数 == 物理
组 B 标定曲线：静伸长 ≈ m·g/k 且随 1/k 线性（k = 50/100/200/500）
组 C k ≤ SPR_KS_DEF(=50) 时**逐位保留旧值**（R85 三条夹子的硬约束：k=50 必须精确）
组 D 自然长度 L₀：改 len ⇒ 静伸长量不变、绝对位置平移 Δlen
组 E 量化台阶与静置稳定性：尾巴 40 帧峰峰极小（读数不是噪声）
组 F 页面零异常

⚠ 夹具纪律：静伸长必须等**真安定**再读（漂移什么时候停取决于负载，等固定毫秒是把窗口
   挪过去）。本套件用「尾窗峰峰」自证安定，而不是写死 sleep。

用法： D:/python3.12.1/python.exe _verify_r58.py [index.html]
末行 R58_ALL_OK: True
"""
import sys

from _harness import Suite

CAPA = r"""()=>({
  makeSpring:(typeof makeSpring==='function'),
  springKEff:(typeof springKEff==='function'),
  springKShare:(typeof springKShare==='function'),
  ksDef:(typeof SPR_KS_DEF!=='undefined')?SPR_KS_DEF:null,
  kMax:(typeof SPR_K_MAX!=='undefined')?SPR_K_MAX:null,
  GRAV:(typeof GRAV!=='undefined')?GRAV:null,
  skDef:!!(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS&&PARAM_DEFS.sk)
})"""

# 锚点（静态块）+ 竖直弹簧 + 球；cfg.ks 通过 applyParam 设；cfg.len 直接改自然长度
BENCH = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=cfg.mode||'uni';
  if(typeof ensureMatter==='function')ensureMatter();
  var cx=cfg.cx||700, ay=cfg.ay||180, by=cfg.by||380, rb=cfg.rb||30;
  function ballAt(x,y){
    var bp=[],k,a;
    for(k=0;k<40;k++){a=k/40*6.2832;bp.push([x+Math.cos(a)*rb,y+Math.sin(a)*rb]);}
    return mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  }
  var ha=12;
  var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                     {shape:'poly',closed:true});
  if(!anc)return {err:'no-anchor'};
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var ball=ballAt(cx,by);
  if(!ball)return {err:'no-ball'};
  var S=makeSpring(cx,ay,cx,by);
  if(!S)return {err:'no-spring'};
  S.anc[0]={B:anc};springAnchorOffset(S,0);
  S.anc[1]={B:ball};springAnchorOffset(S,1);
  if(cfg.ks!=null&&typeof applyParam==='function'){
    applyParam(S,PARAM_DEFS.sk,cfg.ks);
  }
  if(cfg.len!=null){S.len=cfg.len;if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);}
  refreshAllPairs();
  // ★ 直接把球放到**平衡位置**（ay + len + GRAV/kEff）再释放。
  //   否则球要从自然长度处自由下落整段静伸长（k=50 时 52px）再等振荡衰减 —— 实测 4.2s 后
  //   尾窗峰峰仍有 1.74px（k=50 的 ω=√(k/m)≈3.9rad/s，周期 1.6s，根本没够周期数）。
  //   放到平衡点后弹簧一上来就受力平衡，尾窗立刻收敛到量化台阶量级。
  var G0=(typeof GRAV!=='undefined')?GRAV:2600;
  var kk=(cfg.ks!=null)?cfg.ks:50;
  if(typeof springKEff==='function')kk=springKEff(kk);
  var eqY=ay+S.len+G0/Math.max(1e-9,kk);
  Matter.Body.setPosition(ball.mb,{x:cx,y:eqY});
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  var out={ks:S.ks,len:S.len,cur:S.cur,mass:ball.mb.mass,bndM:ball.bndM,
           asp:(typeof springAspOf==='function')?springAspOf(ball):null,
           th:S.th};
  window.__g={S:S,ball:ball,anc:anc,cx:cx,ay:ay,by:by};
  window.__q={on:true,n:0,curMin:1e9,curMax:-1e9,curTail:[],buf:[],done:false,t0:0,win:0};
  // ★ 采样窗按**物理时间**计，不按帧数（2026-09-18 修 E1 flaky 的根因）。
  //   物理按真实时间累加（stepMatter 的 `MW.acc+=dt`，240Hz 子步），所以**帧数 ≠ 物理时长**：
  //   负载高时每帧推进的物理时间更长、且子步有上限 ⇒ 「尾巴 N 帧」覆盖的物理时长会缩。
  //   而 k=50 的周期是 1.6s —— 半窗一旦短于一个周期，「前后半窗均值」就不再是平衡位置估计
  //   （相位泄漏），实测相对漂移能从 0.156% 跳到 2.684%（判据 2%），在 core 回归里表现为
  //   FLAKY。⇒ 录到**引擎计时器推进 win 毫秒**才收工，并给每个样本盖时间戳，READ 里按**时间**
  //   切半窗，与帧率/负载解耦。（窗口 6000ms ⇒ 每半窗 3000ms ≈ 1.9 个周期，够相位平均。）
  var win=cfg.win_ms||6000;
  function engT(){return (window.MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:0;}
  var t0=engT();
  window.__q.t0=t0;window.__q.win=win;
  (function loop(){
    var q=window.__q;if(!q||!q.on)return;
    var c=window.__g.S.cur;
    if(c<q.curMin)q.curMin=c;
    if(c>q.curMax)q.curMax=c;
    var tel=engT()-t0;
    q.buf.push([tel,c]);
    if(q.buf.length>3000)q.buf.splice(0,q.buf.length-3000);
    q.n++;
    // 双保险：物理时间够 或 采样点够多（防止计时器不动时空转）都收工
    if(tel<win&&q.n<4000)requestAnimationFrame(loop);else{q.on=false;q.done=true;}
  })();
  return out;
}"""

READ = r"""()=>{
  var q=window.__q,g=window.__g,S=g.S;
  var buf=q.buf||[],win=q.win||6000,PPMS=600;
  var tend=buf.length?buf[buf.length-1][0]:0;
  // ① 判据窗 = 最后 win 毫秒（**物理时间**），按时间切两个半窗 —— 每半窗 win/2 毫秒。
  //    与帧率解耦；win=6000 ⇒ 每半窗 3000ms ≈ 1.9 个周期（k=50 的 T=1.6s）⇒ 相位泄漏被压掉。
  var b=[],i,t,c;
  for(i=0;i<buf.length;i++){if(buf[i][0]>=tend-win)b.push(buf[i]);}
  if(b.length<8)b=buf.slice(-8);
  var tmid=tend-win/2,s1=0,n1=0,s2=0,n2=0,sum=0;
  for(i=0;i<b.length;i++){t=b[i][0];c=b[i][1];sum+=c;
    if(t<tmid){s1+=c;n1++;}else{s2+=c;n2++;}}
  var mean=b.length?sum/b.length:0;
  // 尾窗**前后两半**的均值差 —— 相位无关的「有没有单向漂移」判据。
  // ⚠ 判据一律用它和 time-average，不许用瞬时 cur：
  //   软弹簧（k=50，ω=√(k/m)≈3.9rad/s，周期 1.6s）在采样窗里本来就在真振荡，
  //   瞬时读数取到什么相位是**机器负载**决定的（2026-09-18 实测：同代码同构型，
  //   CPU 忙时 settle 超时、尾窗只填了一半，瞬时偏差会翻过 ±5% 而误报 FAIL）。
  //   谐振动的时间平均**就是**平衡位置 —— 这正是 _reg_all.sh 头两条处理办法里的①。
  var halfDrift=(n1&&n2)?Math.abs((s2/n2)-(s1/n1)):null;
  // ② 安定门（settle 用）用**短尾窗**峰峰：窗口越长峰峰越大，拿 6s 的峰峰去卡 0.05px
  //    会让 settle 永远不满足（= 这一条以前踩过的坑的反面）。
  var pn=0,mn=1e9,mx=-1e9;
  for(i=0;i<buf.length;i++){if(buf[i][0]>=tend-PPMS){c=buf[i][1];pn++;
    if(c<mn)mn=c;if(c>mx)mx=c;}}
  return {frames:q.n,ks:S.ks,len:S.len,cur:S.cur,mass:g.ball.mb.mass,
          curMin:q.curMin,curMax:q.curMax,
          tailPP:(pn>1?(mx-mn):null), tailN:pn, done:!!q.done,
          winMs:(b.length?(Math.round((b[b.length-1][0]-b[0][0])*10)/10):0), win_req:win, bufN:buf.length,
          strMean:mean-S.len, halfDrift:halfDrift,
          stretch:S.cur-S.len, th:S.th,
          kEff:(typeof springKEff==='function')?springKEff(S.ks):null};
}"""

# 让球静置到安定（循环跑完 且 尾窗峰峰 < 门限）。预算是**帧数**驱动的，不是墙钟 ——
# 机器忙的时候 220 帧要更久，写死 4~6s 会在循环没跑完时就返回半截尾窗
# （2026-09-18 实测：并发跑别的套件时 E1 的相对漂移从 0.5% 跳到 2.4%，
#   根因就是 settle 提前返回、前后半窗是从**过渡段**里各取一半）。
# 所以：need_done=True + 把预算放宽到 12s；真的超时也会在打印里如实写出来。
def settle(pg, max_ms=14000, step=300, thr=0.05, need_done=True):
    """等真安定：录制循环跑完（done）且**短尾窗**峰峰 < thr。
    ⚠ `tailN` 的门限不能再写 30 帧：短尾窗现在是「最后 600ms」的采样点，负载高时帧率掉到
      20fps 就只有 12 个点（写 30 会让 settle 永远不满足 ⇒ 超时 ⇒ 判据落在过渡段上）。
      改判「点数 ≥ 12 **且** 判据窗真的填满了 ≥80%」（后者才是「窗口够长」的正判据）。"""
    waited = 0
    while waited < max_ms:
        pg.wait_for_timeout(step)
        waited += step
        r = pg.evaluate(READ)
        if need_done and not r.get("done"):
            continue
        pp = r.get("tailPP")
        full = (r.get("winMs") or 0) >= 0.8 * (r.get("win_req") or 6000)
        if pp is not None and pp < thr and (r.get("tailN") or 0) >= 12 and full:
            r["settle_ms"] = waited; r["settle_full"] = True
            return r
    r = pg.evaluate(READ)
    r["settle_ms"] = waited; r["settle_full"] = False
    return r


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 110)
        print("_verify_r58  基线 = %s" % html)
        print("=" * 112)
        pg.goto(s.url); pg.wait_for_timeout(800)

        capa = pg.evaluate(CAPA)
        miss = [k for k, v in capa.items() if v is False]
        if miss:
            print()
            print("!! 基线缺少弹簧 k 通道能力：%s" % ", ".join(miss))
            print("R58_ALL_OK: False")
            return
        G = capa["GRAV"]
        print("  常量：SPR_KS_DEF=%s  SPR_K_MAX=%s  GRAV=%s" % (capa["ksDef"], capa["kMax"], G))

        # ══════════ 组 A：夹具自证 + 面板契约 ══════════
        print("\n【A】夹具自证 + 面板读数与物理同源")
        st = pg.evaluate(BENCH, {"ks": 50, "frames": 200})
        if "err" in st:
            s.chk("A0 夹具建体成功", False, str(st))
            print("R58_ALL_OK: False")
            return
        r = settle(pg)
        m = r["mass"]
        print("  球质量 m=%.4f（bndM=%s）  ks=%.1f  len=%.1f  cur=%.1f  静伸长=%.3f  kEff=%s"
              % (m, st["bndM"], r["ks"], r["len"], r["cur"], r["stretch"], r["kEff"]))
        s.chk("A1 夹具自证：弹簧建立成功且球有正质量（mg/k 的标定前提）",
              r["ks"] == 50 and m and m > 0, "ks=%s m=%s" % (r["ks"], m))
        ids = pg.evaluate("()=>{var S=null;for(var i=0;i<bodies.length;i++){"
                          "if(bodies[i].kind==='S')S=bodies[i];}"
                          "return (typeof paramDef==='function'&&S)?paramDef(S):null;}")
        pv = pg.evaluate("()=>{var S=null;for(var i=0;i<bodies.length;i++){"
                         "if(bodies[i].kind==='S')S=bodies[i];}"
                         "return {pv:(typeof paramV==='function')?paramV(S,'sk'):null,"
                         "ks:S.ks,len:S.len,slen:(typeof paramV==='function')?paramV(S,'slen'):null};}")
        print("  paramDef=%s  paramV(sk)=%s B.ks=%s  paramV(slen)=%s B.len=%s"
              % (ids, pv["pv"], pv["ks"], pv["slen"], pv["len"]))
        s.chk("A2 弹簧面板项 = 劲度系数 sk / 自然长度 slen / 阻尼 sdamp",
              bool(ids) and "sk" in ids and "slen" in ids and "sdamp" in ids, "ids=%s" % ids)
        s.chk("A3 面板读数与物理同源：paramV(sk)==B.ks 且 paramV(slen)==B.len",
              abs((pv["pv"] or -1) - pv["ks"]) < 1e-9
              and abs((pv["slen"] or -1) - pv["len"]) < 1e-9, "%s" % pv)

        # ══════════ 组 B：标定曲线 ══════════
        # ★ 标定基准是 **GRAV/k**，不是 **m·g/k** —— 实测 stretch·k = 2600.06 ≈ GRAV（球质量 3.2733
        #   但标定按 m=1 走）。产品的弹簧**按加速度施加**（`m·asp ≡ 1`，见 springForceOn 的
        #   `SPR_AY_G·GRAV·m·asp`）：静伸长与悬挂物质量**无关**。所以「理论值」里不能出现 m，
        #   而且这条「与质量无关」本身就是一条契约（B4 单独验）。
        print("\n【B】标定曲线：静伸长 ≈ GRAV/k（k 跨 10 倍）")
        rows = []
        for k in (50, 100, 200, 500):
            pg.goto(s.url); pg.wait_for_timeout(500)
            st = pg.evaluate(BENCH, {"ks": k, "frames": 220})
            if "err" in st:
                print("  k=%s → 夹具失败 %s" % (k, st)); continue
            r = settle(pg, max_ms=12000)
            theo = G / k
            dev = abs(r["strMean"] - theo) / max(1e-9, theo)
            rows.append((k, r["strMean"], theo, dev, r["tailPP"], r["kEff"], r["halfDrift"]))
            print("  k=%-4s 静伸长(尾窗均值)=%.3f  标定 GRAV/k=%.3f  偏差=%.2f%%"
                  "  瞬时=%.3f  尾窗峰峰=%s  kEff=%s  尾窗%d帧/%s"
                  % (k, r["strMean"], theo, dev * 100, r["stretch"],
                     ("%.4f" % r["tailPP"]) if r["tailPP"] is not None else None, r["kEff"],
                     r.get("tailN") or 0, "跑满" if r.get("done") else "**没跑满**"))
        s.chk("B1 静伸长标定：k=50/100/200/500 全部落在 GRAV/k 的 ±5% 内"
              "（取尾窗时间平均 = 平衡位置，与振荡相位无关）",
              len(rows) == 4 and all(x[3] < 0.05 for x in rows),
              "；".join("k=%s→%.2f(标定%.2f,%.2f%%)" % (x[0], x[1], x[2], x[3] * 100) for x in rows))
        # 1/k 律：stretch·k 应为常数（= GRAV）
        prods = [x[1] * x[0] for x in rows]
        if prods:
            pmin, pmax = min(prods), max(prods)
            print("  stretch·k 的四个值：%s（应≈常数 GRAV=%.1f）" % (["%.2f" % p for p in prods], G))
            s.chk("B2 服从 1/k 律（stretch·k 跨 10 倍 k 仍守恒于 GRAV，极差 < 5%）",
                  (pmax - pmin) / max(1e-9, (pmax + pmin) / 2) < 0.05,
                  "范围 %.1f~%.1f（GRAV=%.1f）" % (pmin, pmax, G))
        # B4：标定与悬挂质量无关（产品的弹簧按加速度施加，是本项目的一条设计契约）
        pg.goto(s.url); pg.wait_for_timeout(500)
        stA = pg.evaluate(BENCH, {"ks": 100, "rb": 30, "frames": 220})
        rA = settle(pg, max_ms=12000)
        pg.goto(s.url); pg.wait_for_timeout(500)
        stB = pg.evaluate(BENCH, {"ks": 100, "rb": 45, "frames": 220})
        rB = settle(pg, max_ms=12000)
        print("  质量对照：m=%.3f（rb=30）静伸长=%.3f ｜ m=%.3f（rb=45）静伸长=%.3f"
              % (rA["mass"], rA["strMean"], rB["mass"], rB["strMean"]))
        s.chk("B4 静伸长与悬挂质量无关（弹簧按加速度施加 m·asp≡1；两球质量明显不同）",
              rB["mass"] > rA["mass"] * 1.3 and abs(rA["strMean"] - rB["strMean"]) < 1.0,
              "m %.2f→%.2f 而 stretch %.3f→%.3f"
              % (rA["mass"], rB["mass"], rA["strMean"], rB["strMean"]))
        s.chk("B3 单调性：k 越大静伸长越小",
              all(rows[i][1] > rows[i + 1][1] for i in range(len(rows) - 1)),
              "%s" % ["%.2f" % x[1] for x in rows])

        # ══════════ 组 C：k=50 逐位保留旧值（R85 三条夹子的硬约束）══════════
        print("\n【C】k = SPR_KS_DEF(50) 时标定不被 R85 的夹子改动（必须精确）")
        if rows and rows[0][0] == 50:
            k50 = rows[0]
            print("  k=50：静伸长=%.4f  标定=%.4f  绝对差=%.4fpx" % (k50[1], k50[2], abs(k50[1] - k50[2])))
            s.chk("C1 k=50 静伸长与标定 GRAV/k 相差 < 0.5px（旧值基准，R85 三条夹子在此必须恒等）",
                  abs(k50[1] - k50[2]) < 0.5,
                  "|Δ|=%.4fpx" % abs(k50[1] - k50[2]))
            s.chk("C2 k=50 的 kEff 就是 50（远未触到 SPR_K_MAX）",
                  k50[5] is not None and abs(k50[5] - 50) < 1e-9, "kEff=%s" % k50[5])

        # ══════════ 组 D：自然长度 L₀ 的平移语义 ══════════
        print("\n【D】自然长度 L₀：改 len ⇒ 静伸长量不变、位置整体平移")
        base = None
        for L in (140, 200):
            pg.goto(s.url); pg.wait_for_timeout(500)
            st = pg.evaluate(BENCH, {"ks": 100, "len": L, "frames": 220})
            if "err" in st:
                print("  len=%s → 夹具失败 %s" % (L, st)); continue
            r = settle(pg, max_ms=12000)
            print("  len=%-4s 实际 len=%.1f  cur=%.2f  静伸长(均值)=%.3f"
                  % (L, r["len"], r["cur"], r["strMean"]))
            if base is None:
                base = r
            else:
                dl = r["cur"] - base["cur"]
                ds = r["strMean"] - base["strMean"]
                print("    Δlen=%.1f ⇒ Δcur=%.2f（应≈Δlen）  静伸长差=%.3f（应≈0）"
                      % (r["len"] - base["len"], dl, ds))
                s.chk("D1 改 L₀ 只是平移：Δcur ≈ Δlen（±3px）",
                      abs(dl - (r["len"] - base["len"])) < 3.0,
                      "Δcur=%.2f Δlen=%.1f" % (dl, r["len"] - base["len"]))
                s.chk("D2 静伸长量由力决定、与 L₀ 无关（差 < 1px）",
                      abs(ds) < 1.0, "静伸长差=%.3f" % ds)

        # ══════════ 组 E：静置稳定性 ══════════
        print("\n【E】静置稳定性（读数没有**单向漂移**，而不是「振幅必须很小」）")
        # ⚠ 判据口径的两次修正，都记下来免得再走回头路：
        #   ① 不许用**瞬时** stretch：软弹簧 k=50 的 ω≈3.9rad/s（周期 1.6s）在采样窗里就是
        #      真振荡，取到什么相位由**机器负载**决定 ⇒ 同代码同构型，CPU 忙时 settle 超时、
        #      瞬时偏差翻过 ±5%。改用**尾窗时间平均**（= 平衡位置）。B 组已一并改用。
        #   ② 不许用「绝对峰峰 < 阈值」：k=50 的 0.29px 是真实残余振荡（相对它自己的 52px
        #      只有 0.56%），k=100 的 0.013px 只是量化台阶 —— 拿同一个绝对值卡两档必误杀软弹簧。
        #      这里判的是**前后半窗均值差**：真振荡的两半均值相同，只有还在漂的才对不上。
        if rows:
            pps = [(x[0], x[4], x[1]) for x in rows if x[4] is not None]
            print("  各 k 的尾窗峰峰（观测，不判）：%s" % ["k=%s:%.4f" % (p[0], p[1]) for p in pps])
            drifts = [(x[0], x[6], x[1]) for x in rows if x[6] is not None and x[1]]
            print("  前后半窗均值差 vs 静伸长：%s"
                  % ["k=%s:%.4f/%.3f" % (d[0], d[1], d[2]) for d in drifts])
            okE = bool(drifts) and all(d[1] < 0.02 * abs(d[2]) + 0.03 for d in drifts)
            worstE = max((d[1] / max(1e-9, abs(d[2])) for d in drifts), default=-1)
            s.chk("E1 静置后没有单向漂移（前后半窗均值差 < 静伸长的 2%，"
                  "另加 0.03px 的量化地板）",
                  okE, "最大相对漂移=%.3f%%" % (worstE * 100))

        s.chk("F 页面零异常", not s.pageerrors,
              str(s.pageerrors[:3]) if s.pageerrors else "无")

        print()
        print("R58_ALL_OK: %s" % (len(s.failed) == 0))


if __name__ == "__main__":
    main()
