# -*- coding: utf-8 -*-
"""_verify_r62.py —— **重建**（原文件永久丢失，2026-09-18 按 INVARIANTS + 记忆里的契约重写）。

R62 当年是四条需求：①默认劲度 180 ②弹簧方向语义（锚点锁宿主本地系 + 只有一个弹力）
③弹簧把字母宿主 m 推走 ④弧端点 90° 吸附。
到 2026-09-18，②的锚点面与④已被后来的整轮探针接管，①也进了 r58/r75/r88。逐条交代：

  · ①「默认劲度」——`_verify_r58.py` 判**标定**（静伸长 = GRAV/k、1/k 律、量化台阶），
    `_probe_r88.py` 组 D/E 判 SPR_K_MAX 截断与并联预算。**没人在判的是「出厂值必须派生
    自页面常量」**（R61 用户原话「弹簧的默认劲度系数没改变啊」的真身：面板 def 写死 26，
    建出来却是 SPR_KS_DEF）——那是 A 组。
  · ②「锚点锁在宿主本地系 / 只跟平动」——`_probe_r77.py` 组 A 已用真循环扫一整圈判死
    （大学随自转扫、高中 _noRot、平移逐位跟随，含「球真转了一圈」的自证与模式门对照）。
    本套件**不重造第二套夹具**，只在 A3 里判那条规则的**配套性**（阻尼比 ζ 随 k 派生）。
  · ②③ 的另一半「弹簧不能给物体施加左右方向的力，只有一个弹力」——**磁盘上零覆盖**。
    实现是 `collideBodies()` 手写 SAT 里那条
        if(seg.kind==='S'){ if(anchors 里有 oth) continue; }
    Matter 侧 SPR_CGROUP=-2 只管得到**有 mb 的实体**；字母刚体没有 mb，走的就是这条路。
    这是 B 组（本套件的核心）。
  · ④「弧端点 90° 吸附」——`_probe_r75.py` F1/F3（世界系口径 + 真鼠标残差 <0.01°）与
    `_probe_r76.py`/`_probe_r84.py` 已覆盖，本套件不重复。

分组：
  A 出厂参数是**派生**的（不是写死的）：面板 def == 页面常量；实物 == 面板默认值；ζ 配套
  B 弹簧不推它自己拴住的宿主（真鼠标拖字母 → 产品自己的自动升体路径 → 字母体无 mb）
    B1 宿主臂：GRAV=0 + 原长 ⇒ 字母 2 秒位移 < 1px
    B2 通道存活对照：摘锚 + 把板端插进字形中心（探针自造的极端重叠）⇒ 字母**必须**被推走
    B3 B2 的位移量 = hh + ROD_PAD（**几何恒等式**，不是标定值：SAT 要解到没有重叠为止）
  C 「只剩弹力」的正面证据：字母宿主照样吃弹力（B 组只证明了「板不推」，没证明「力还在」）
    C1 拉伸 ⇒ 字母被拉向桩；C2 压缩 ⇒ 被推离桩（同一构型反向，证明是带符号的轴向力）
  D 零异常

判别力（实测，本文件在写完之后逐个量过）：
  · B 组对 **R61 基线**（= 宿主跳过规则落地之前，`backups/index_20260913_R61_post.html`）：
    B1 宿主臂 63.852px vs 0.000px —— 硬分离；B2/B3 两基线同为 14.5px（对照臂本就不该变，
    这正是「单变量」的证明）。
  · 变异测试（把产品那份的 `if(seg.kind==='S'){...continue;}` 整段删掉）：B1 立刻红。

用法： D:/python3.12.1/python.exe _verify_r62.py [index.html]
末行 R62A_ALL_OK: True（沿用历史套件的 verdict 名，_reg_all.sh 的正则已认）
"""
import sys

from _harness import Suite, drag_letter

VW, VH = 1400, 900

# ------------------------------------------------------------------ 能力体检
CAPA = r"""()=>({
  makeSpring:(typeof makeSpring==='function'),
  springTryAnchor:(typeof springTryAnchor==='function'),
  springSyncEnds:(typeof springSyncEnds==='function'),
  springSetEnd:(typeof springSetEnd==='function'),
  springAnchorOffset:(typeof springAnchorOffset==='function'),
  springDamp:(typeof springDamp==='function'),
  refreshSpringGeom:(typeof refreshSpringGeom==='function'),
  mkBoundary:(typeof mkBoundary==='function'),
  PARAM_DEFS:(typeof PARAM_DEFS!=='undefined'&&!!PARAM_DEFS),
  SPR_KS_DEF:(typeof SPR_KS_DEF!=='undefined')?SPR_KS_DEF:null,
  SPR_DAMP:(typeof SPR_DAMP!=='undefined')?SPR_DAMP:null,
  ROD_PAD:(typeof ROD_PAD!=='undefined')?ROD_PAD:null
})"""

# ------------------------------------------------------------------ A 组
# 建一根弹簧 → 读实物 → 删掉（不留场上），全程只用产品自己的 makeSpring / springDamp。
A_PANEL = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
    removeMatterBody(b);bodies.splice(i,1);}}
  wipe();
  var S=makeSpring(300,300,500,300);
  var out={sKs:S.ks, damp:S.damp, sDamp:(typeof springDamp==='function')?springDamp(S):null,
           sDamp0:null};
  out.pdSk=(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS.sk)?PARAM_DEFS.sk.def:null;
  out.pdDamp=(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS.sdamp)?PARAM_DEFS.sdamp.def:null;
  // ★R130：出厂默认 ks=300 而锚点冻结在 150 ⇒ 有效阻尼 = D·√(300/150)=1.1314（R88 的
  //   ζ 保持设计，与旧手动 300 逐位一致）。判据期望值必须按页面常量派生，不能再拿面板
  //   D 直接等（那个等号只在 gain=1、即默认==锚点时成立）。
  out.dampGain=(typeof springDampGain==='function'&&typeof springKEff==='function')
               ?springDampGain(springKEff(S.ks)):null;
  if(typeof springDamp==='function'){S.damp=0;out.sDamp0=springDamp(S);S.damp=null;}
  out.sDampBack=(typeof springDamp==='function')?springDamp(S):null;
  wipe();
  return out;
}"""

# ------------------------------------------------------------------ B 组（核心）
# 字母体就从「真鼠标把面板里的 m 拖到画布」这条产品路径自己产生的那个来取 —— 不手搓
# glyphs/mem（那是复制语义子集，ink 盒与真实字形不一致，撞不出真实重叠）。
B_SETUP = r"""(cfg)=>{
  var L=null;
  for(var i=0;i<bodies.length;i++){var B=bodies[i];
    if(!B.kind&&B.glyphs&&B.glyphs.length&&!B.mb){L=B;break;}}
  if(!L)return {err:'no letter body on canvas',nBodies:bodies.length,
                kinds:bodies.map(function(B){return String(B.kind);}).join('|')};
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;
  if(typeof ensureMatter==='function')ensureMatter();
  L.vx=0;L.vy=0;L.th=0;
  var S=makeSpring(L.x,L.y,L.x+cfg.len,L.y);   // 起点在字母**中心** ⇒ 板必然压住字形盒
  springTryAnchor(S);
  if(!S.anc[0])return {err:'spring did not anchor',d:distToHost(L,S.e0.x,S.e0.y),pad:SPR_PAD};
  if(S.anc[0].B!==L)return {err:'anchored on the wrong body'};
  springSyncEnds(S);
  var st={L:L,S:S,frames:0,N:cfg.N,done:false,x0:L.x,y0:L.y,maxd:0,maxv:0};
  window.__b62=st;
  (function s(){
    st.frames++;
    var d=Math.hypot(L.x-st.x0,L.y-st.y0); if(d>st.maxd)st.maxd=d;
    var v=Math.hypot(L.vx||0,L.vy||0);     if(v>st.maxv)st.maxv=v;
    if(st.frames<st.N)requestAnimationFrame(s);else st.done=true;
  })();
  return {L:{x:L.x,y:L.y,hw:L.hw,hh:L.hh,glyphs:L.glyphs.length,
             hasMb:!!L.mb,hasG:!!L.hasG,kind:String(L.kind)},
          S:{len:S.len,cur:S.cur,e0:[S.e0.x,S.e0.y],anc:[!!S.anc[0],!!S.anc[1]]}};
}"""

B_READ = r"""()=>{var st=window.__b62;
  return {frames:st.frames,done:!!st.done,maxd:st.maxd,maxv:st.maxv,
          dx:st.L.x-st.x0,dy:st.L.y-st.y0,hh:st.L.hh,
          pad:(typeof ROD_PAD!=='undefined')?ROD_PAD:null,
          cur:st.S.cur,len:st.S.len};}"""

# 通道存活对照：两端锚都摘掉（e0 从此没人改写），再把板端**直接插进字形中心**。
# 这不是产品会产生的构型，是探针自己造的极端重叠 —— 唯一目的是证明「板真的会推字母」。
B_DEEP = r"""()=>{var st=window.__b62,L=st.L,S=st.S;
  S.anc[0]=null;S.anc[1]=null;
  springSetEnd(S,0,L.x,L.y);springSetEnd(S,1,L.x+S.len,L.y);
  refreshSpringGeom(S);
  L.vx=0;L.vy=0;L.th=0;
  st.x0=L.x;st.y0=L.y;st.maxd=0;st.maxv=0;st.frames=0;st.done=false;
  (function s(){
    st.frames++;
    var d=Math.hypot(L.x-st.x0,L.y-st.y0); if(d>st.maxd)st.maxd=d;
    var v=Math.hypot(L.vx||0,L.vy||0);     if(v>st.maxv)st.maxv=v;
    if(st.frames<st.N)requestAnimationFrame(s);else st.done=true;
  })();
  return {e0:[S.e0.x,S.e0.y],e1:[S.e1.x,S.e1.y],cur:S.cur,anc:[!!S.anc[0],!!S.anc[1]]};}"""

# ------------------------------------------------------------------ C 组
# 拉伸/压缩同一构型。桩是静态 W 体（真实 existe 的固定物），另一端锚在字母**顶边**上。
# 双锚 ⇒ 内力不为 0（R71③ 的自由端规则接不到这里），字母宿主就该被弹力拽走。
C_SETUP = r"""(cfg)=>{
  // 清场但**留下字母体**（真鼠标拖出来的那个）—— 上一次跑剩下的弹簧/静态桩必须清掉，
  // 否则它还锚在同一个字母上，两组力会叠在一起。
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(!b.kind&&b.glyphs&&b.glyphs.length&&!b.mb)continue;
    removeMatterBody(b);bodies.splice(i,1);}
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;
  if(typeof ensureMatter==='function')ensureMatter();
  var L=null;
  for(var i=0;i<bodies.length;i++){var B=bodies[i];
    if(!B.kind&&B.glyphs&&B.glyphs.length&&!B.mb){L=B;break;}}
  if(!L)return {err:'no letter body'};
  var cx=cfg.cx||700, ay=cfg.ay||150;
  var anc=mkBoundary([[cx-14,ay-14],[cx+14,ay-14],[cx+14,ay+14],[cx-14,ay+14]],
                     {shape:'poly',closed:true});
  if(!anc)return {err:'no anchor'};
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var S=makeSpring(cx,ay,cx,ay+200);          // 自然长度正好 200（clamp 带内）
  var y=ay+200+cfg.off;                        // off>0 = 拉伸；off<0 = 压缩
  L.x=cx;L.y=y;L.vx=0;L.vy=0;L.th=0;
  springSetEnd(S,1,cx,y-L.hh);
  S.anc[0]={B:anc};springAnchorOffset(S,0);
  S.anc[1]={B:L};springAnchorOffset(S,1);
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  var st={L:L,S:S,frames:0,N:cfg.N,done:false,y0:L.y,maxd:0};
  window.__c62=st;
  (function s(){
    st.frames++;
    var d=Math.abs(L.y-st.y0); if(d>st.maxd)st.maxd=d;
    if(st.frames<st.N)requestAnimationFrame(s);else st.done=true;
  })();
  return {len:S.len,cur:S.cur,stretch:S.cur-S.len,off:cfg.off,hh:L.hh,
          anc:[!!S.anc[0],!!S.anc[1]]};
}"""

C_READ = r"""()=>{var st=window.__c62;
  return {frames:st.frames,done:!!st.done,dy:st.L.y-st.y0,maxd:st.maxd,
          cur:st.S.cur,len:st.S.len,y0:st.y0,y:st.L.y};}"""


def main():
    # ⚠ 必须把 argv 透给 Suite：`Suite.__init__` 的默认是 "index.html"，不透的话
    #   「拿新探针跑旧基线 / 跑变异副本」会**静默地又去跑现行版**，于是变异测试报绿 ——
    #   而它其实什么都没测（2026-09-18 首次变异测试就是这么被骗过一次）。
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(VW, VH)) as s:
        pg = s.page
        print("=" * 100)
        print("_verify_r62  基线 = %s" % html)
        print("=" * 100)
        pg.goto(s.url); pg.wait_for_timeout(900)

        capa = pg.evaluate(CAPA)
        print("能力体检: %s" % capa)
        lack = [k for k, v in capa.items() if k.startswith(("makeSpring", "springTryAnchor",
                                                            "springSyncEnds", "springSetEnd",
                                                            "springAnchorOffset", "springDamp",
                                                            "refreshSpringGeom", "mkBoundary"))
                and not v]
        if lack:
            s.skip("A/B/C 全部", "该基线缺少 R62 能力：%s" % ",".join(lack))
            print("R62A_ALL_OK: False")
            return
        if not (capa["SPR_KS_DEF"] and capa["SPR_DAMP"] and capa["PARAM_DEFS"]):
            s.skip("A/B/C 全部", "该基线没有 SPR_KS_DEF / SPR_DAMP / PARAM_DEFS")
            print("R62A_ALL_OK: False")
            return

        # ---------------------------------------------------------- A 出厂参数是派生的
        print("\nA 组：弹簧的出厂参数必须**派生**自页面常量（R61「默认值没改变」的真身）")
        a = pg.evaluate(A_PANEL)
        print("  实测: %s" % a)
        s.chk("A1 面板 sk.def === 页面常量 SPR_KS_DEF（写死 26/94/180 一律红）",
              a["pdSk"] == capa["SPR_KS_DEF"],
              "面板 def=%s SPR_KS_DEF=%s" % (a["pdSk"], capa["SPR_KS_DEF"]))
        s.chk("A2 面板 sdamp.def === 页面常量 SPR_DAMP",
              a["pdDamp"] == capa["SPR_DAMP"],
              "面板 def=%s SPR_DAMP=%s" % (a["pdDamp"], capa["SPR_DAMP"]))
        # ζ = D/(2√(k·m))，m=1。派生式：改了 k 忘了改 D 就红。
        # ★R118（用户点名「阻尼比0.08」= **高中口径** ζ=damp/SPR_HIGH_ZETA_DIV=0.8/10；
        #   本行算的是大学解析口径 ζ=D/(2√(k·m))）。
        # ★★R130：默认 k 150→300（用户原话「把弹簧默认参数改成300」），**阻尼 D 不改**
        #   （它是有量纲阻尼系数，与 k 无关的物理量）⇒ 出厂 ζ 按 1/√k 从 0.0327 降到
        #   **0.0231**（=0.0327/√2）。这是物理必然，不是「改了 k 忘了改 D」。
        #   所以判据不能再用 R118 那条的绝对带 [0.03,0.05]（那是**浮在出厂默认上**的带，
        #   §2 的老坑第四次）⇒ 改成**与 R118 点名工况（D=SPR_DAMP、k=150）相差 ≤2 倍**：
        #   D 量级被改 / k 被改到 4 倍以外 ⇒ 红；本次 0.707 倍 ⇒ 绿。
        #   ★★R130 再修（M-D 变异体验牙暴露）：zeta_nom 原先也用 capa["SPR_DAMP"]，D 在
        #   比值里**约掉了** ⇒ D 被改判据天生看不见（牙被自己吃掉）。修法 = R118 点名
        #   工况**冻结硬编码**（D=0.8、k=150 都是当时用户点名的锚点，不是浮动出厂值）：
        #   现产品比值 0.707 绿；D 减半 ⇒ 0.354 红；D 翻倍 ⇒ 1.414 绿（≤2 倍带内）。
        # ★★R143-y（用户 2026-10-18 点名「把所有弹簧的默认阻尼参数调成 6.8」）：
        #   锚点里的 D 从 R118 的 0.8 **重锚成 6.8**。注意 D 必须留在**分子**里不能约掉：
        #   zeta 用产品值、zeta_nom 用冻结常量 6.8 ⇒ 比值 = (D/6.8)·√(150/k)，D 被改照样红。
        #   （R130 那次把 zeta_nom 也写成 capa["SPR_DAMP"]，D 在比值里约掉、牙被自己吃掉。）
        #   现产品 D=6.8、k=250(R130c) ⇒ 0.2150/0.2776 = 0.775 绿；D 减半 0.387 红；D 翻倍 1.549 绿。
        zeta = capa["SPR_DAMP"] / (2.0 * (capa["SPR_KS_DEF"] ** 0.5))
        zeta_nom = 6.8 / (2.0 * (150.0 ** 0.5))   # R143-y 点名工况，冻结：D=6.8、k=150 → ζ=0.27761
        s.chk("A3 阻尼与刚度配套：出厂 ζ=D/(2√(k·m)) 与 R143-y 点名工况（D=6.8、k=150）相差 ≤2 倍"
              "（R130c k 默认 250；R143-y 用户点名 D=6.8 ⇒ ζ=%.4f，比值 %.3f）"
              % (zeta, zeta / zeta_nom),
              0.5 <= zeta / zeta_nom <= 2.0,
              "ζ=%.4f（R143-y 点名工况 ζ=%.4f，比值 %.3f）" % (zeta, zeta_nom, zeta / zeta_nom))
        exp_damp = a["pdDamp"] * a["dampGain"] if a.get("dampGain") else a["pdDamp"]
        s.chk("A4 出厂实物 == 面板默认值（ks 逐位相等；有效阻尼 = 面板 D × √(ks/锚点150)——"
              "R88 ζ 保持设计，与旧手动 300 逐位一致；gain=1 时有效值==面板值）",
              a["sKs"] == a["pdSk"] and abs(a["sDamp"] - exp_damp) < 1e-9,
              "实物 ks=%s damp=%s / 期望 D·gain=%s（面板 D=%s gain=%s）"
              % (a["sKs"], a["sDamp"], exp_damp, a["pdDamp"], a.get("dampGain")))
        s.chk("A5 阻尼 0 必须原样回传（不许被 `||` 吞成默认值）",
              a["sDamp0"] == 0 and abs(a["sDampBack"] - exp_damp) < 1e-9,
              "damp=0 -> %s，清空后 -> %s（期望 D·gain=%s）"
              % (a["sDamp0"], a["sDampBack"], exp_damp))

        # ---------------------------------------------------------- B 弹簧不推宿主
        print("\nB 组：弹簧**不推**它自己拴住的字母宿主（R62②③ 核心，磁盘上零覆盖）")
        pg.goto(s.url); pg.wait_for_timeout(900)
        if not drag_letter(pg, "m", 500, 300):
            s.skip("B 组", "面板里没有 'm' 字")
        else:
            b = pg.evaluate(B_SETUP, {"len": 200, "N": 120})
            print("  夹具: %s" % b)
            if b.get("err"):
                s.skip("B 组", "夹具没搭起来：%s" % b["err"])
            else:
                L = b["L"]
                s.chk("B0 夹具自证：字母体有 glyphs、**没有 mb**（所以只能走手写通道）、"
                      "弹簧那一端确实锚在它身上",
                      L["glyphs"] >= 1 and not L["hasMb"] and L["kind"] == "null"
                      and b["S"]["anc"][0],
                      "glyphs=%s mb=%s kind=%s anc=%s" % (L["glyphs"], L["hasMb"],
                                                          L["kind"], b["S"]["anc"]))
                pg.wait_for_timeout(2300)
                r = pg.evaluate(B_READ)
                print("  ①宿主臂: %s" % r)
                s.chk("B1 宿主臂（GRAV=0、弹簧在原长）：字母 2 秒位移 < 1px"
                      "（R61 基线实测 63.85px）",
                      r["done"] and r["maxd"] < 1.0,
                      "maxd=%.3fpx (dx=%.3f dy=%.3f)" % (r["maxd"], r["dx"], r["dy"]))
                s.chk("B1b 宿主臂的速度全程为 0（R62 的诊断指纹：位置被直接写，"
                      "速度积分里不会出现）",
                      r["maxv"] < 1.0, "max|v|=%.4f" % r["maxv"])

                d = pg.evaluate(B_DEEP)
                print("  ②通道存活对照: %s" % d)
                pg.wait_for_timeout(2300)
                rd = pg.evaluate(B_READ)
                print("  ②位移: %s" % rd)
                s.chk("B2 通道存活对照（摘锚 + 板端插进字形中心的深重叠）："
                      "字母**必须**被推走 ≥ 10px —— 否则 B1 是在量空气",
                      rd["done"] and rd["maxd"] >= 10.0, "maxd=%.3fpx" % rd["maxd"])
                want = (rd["hh"] or 0) + (rd["pad"] or 0)
                s.chk("B3 对照位移 = hh + ROD_PAD（几何恒等式：SAT 要解到没有重叠为止，"
                      "不是标定值）",
                      abs(rd["maxd"] - want) <= 1.0,
                      "maxd=%.3fpx  期望 hh+ROD_PAD=%.3f (hh=%s pad=%s)"
                      % (rd["maxd"], want, rd["hh"], rd["pad"]))

        # ---------------------------------------------------------- C 只剩弹力
        print("\nC 组：「只剩弹力」的正面证据 —— 板不推了，但弹力必须照给字母宿主")
        pg.goto(s.url); pg.wait_for_timeout(900)
        if not drag_letter(pg, "m", 700, 300):
            s.skip("C 组", "面板里没有 'm' 字")
        else:
            c1 = pg.evaluate(C_SETUP, {"off": 120, "N": 720, "cx": 700, "ay": 150})
            # ★R118：默认 ζ 0.5→0.04（用户点名），振荡收敛 τ 变长 ~12 倍 ⇒ 观测窗 1.5s→12s，
            #   C1b 的 ±2px 终态判据本身不变（不是放松，是给足收敛时间）。
            print("  拉伸夹具: %s" % c1)
            if c1.get("err"):
                s.skip("C 组", "夹具没搭起来：%s" % c1["err"])
            else:
                s.chk("C0 夹具自证：两端都锚上、初始是**拉伸**（cur > len）",
                      c1["anc"][0] and c1["anc"][1] and c1["stretch"] > 50,
                      "cur=%.2f len=%.0f stretch=%.2f" % (c1["cur"], c1["len"],
                                                          c1["stretch"]))
                pg.wait_for_timeout(12700)
                rc1 = pg.evaluate(C_READ)
                print("  拉伸结果: %s" % rc1)
                s.chk("C1 拉伸弹簧把字母宿主**拉向**桩（Δy 为负、量级 ≥ 40px）",
                      rc1["done"] and rc1["dy"] <= -40.0,
                      "Δy=%.3fpx (y %.1f -> %.1f)" % (rc1["dy"], rc1["y0"], rc1["y"]))
                s.chk("C1b 收尾荡到**自然长度**才停（cur == len ± 2px：末端无载荷的解析终态）",
                      abs(rc1["cur"] - rc1["len"]) <= 2.0,
                      "cur=%.3f len=%.1f" % (rc1["cur"], rc1["len"]))

                c2 = pg.evaluate(C_SETUP, {"off": -120, "N": 720, "cx": 700, "ay": 150})
                print("  压缩夹具: %s" % c2)
                if c2.get("err"):
                    s.skip("C2", "压缩夹具没搭起来：%s" % c2["err"])
                else:
                    pg.wait_for_timeout(12700)
                    rc2 = pg.evaluate(C_READ)
                    print("  压缩结果: %s" % rc2)
                    s.chk("C2 压缩弹簧把字母宿主**推离**桩（同一构型反向 ⇒ 力是带符号的"
                          "轴向力，不是单向吸引）",
                          rc2["done"] and rc2["dy"] >= 40.0,
                          "Δy=%.3fpx (y %.1f -> %.1f)" % (rc2["dy"], rc2["y0"], rc2["y"]))
                    s.chk("C2b 收尾同样停在自然长度（压缩与拉伸走同一条收敛终态）",
                          abs(rc2["cur"] - rc2["len"]) <= 2.0,
                          "cur=%.3f len=%.1f" % (rc2["cur"], rc2["len"]))

        # ---------------------------------------------------------- D 零异常
        print("\nD 组：页面零异常")
        s.chk("D1 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))

        sr = s.skip_report()
        print("\n失败项: %s" % (s.failed if s.failed else "无"))
        print("SKIP: %s" % sr)
        print("R62A_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
