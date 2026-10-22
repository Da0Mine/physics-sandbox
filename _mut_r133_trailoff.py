# -*- coding: utf-8 -*-
"""R133b 验牙：「关掉轨迹」与「逐物体外观」这两条语义有没有牙（三个变异体，各打一条链）。

★★尺子订正记录（2026-10-07，R133b 规格变更后）—— 旧版三个锚点有两个已被产品删除：
  旧 A 锚点 `if(!TRAIL_CFG.on)trailDropHidden();`（全局开关那一路）与旧 B 锚点
  `if(pp[1]===2)trailClearOne(ent);`（参数面板三态按钮那一路）都随「全局总开关整行删除 +
  三态按钮改胶囊」而**不复存在** ⇒ 旧脚本会在 `assert n == 1` 上直接崩掉（不是判红，是崩）。
  按用户 2026-10-07 的新规格重锚（「每个符号物体单独一个，只控制那个物体」）：
      新 A：胶囊「关」⇒ 清该物体已采点   `if(!turnOn)trailClearOne(ent);`
      新 B：关掉的实体不再采样           `if(!trailEnabled(ent))return;`
      新 C：外观改动**只写该物体**       `ent.trailCfg[k]=v;`   （改成写全局即为变异）
  ★新 C 是本轮**新增的验牙对象** —— 逐物体隔离是 R133b 的核心，必须有专属变异体，
    不能再像旧版那样只做守卫。

★★R133d 再加两个锚点（用户 2026-10-07：「为什么我打开了轨迹开关，但是那个的运动还是没有轨迹呢？」）：
      新 D：轨迹控件的**作用对象归一**   `return (ent.inBody&&ent.body)?ent.body:ent;`
              （改成恒等 `return ent;` ⇒ 贴在体上的**字母**变成作用对象 ⇒ 开关写字母、字母不被采样
               ⇒ **开关是开的、一个点都出不来**）
      新 E：**冻结体整行不出**的守卫      `if(trailFrozen(ent))return;`
              （删掉 ⇒ 固定体 / 静态体也拿到一个「开了什么也不发生」的**死开关**）
  ★★D 的替换串**不能**用通用的「删成注释」：`trailOwner` 删成注释后函数返回 `undefined`
    ⇒ `renderTrailPanel` 的 `if(!ent…)return` 直接不出行、`openTrailBox` 也早退
    ⇒ 会**连带**打红 V4/V7（那是「函数没了」不是「归一没了」）。改成恒等才是干净的一处差异。

★★R133d 收窄 `trailFrozen` 后**再加一个**锚点（同一天，由 `_verify_r66.py` 6c 判红追出来）：
      新 F：`trailFrozen` 里那条**位置驱动壳**的豁免
              `if(ent.mb&&ent.mb.isStatic&&!ent.mb._kinShell)return true;`
              （回退成 `if(ent.mb&&ent.mb.isStatic)return true;` ⇒ 弹簧的静态**碰撞壳**被判成
               「不会动」⇒ 弹簧整行消失；实测 r66 6c `附加=[]`）
  ★F 用**语义替换**（回退成旧行）而不是删成注释 —— 删成注释会让这条判据整个消失（`fixed`
    那一条还在，V7 仍绿），测不到「口径过宽」这件事本身。

★★R133e（用户 2026-10-07）：「对于**字符组合体**的轨迹，只追踪其**中心**的，而不追踪其某一个
  字符，**解散后则自动回到默认没有轨迹的状态**」。
      新 G：复位只做**开关**、不做**清点**     `trailResetOn` 里去掉 `trailClearOne(ent);`
              （⇒ 解散后开关是关的，但已采的点还留着 ⇒ `trail !== null`）
      新 H：复位只做**清点**、不做**开关**     `trailResetOn` 里去掉 `ent.trailOn=0;`
              （⇒ 点清了，但开关还是开的 ⇒ `trailEnabled` 仍 true，下一帧又开始采）
      新 I：`splitOne` 里**两处复位全删**        `trailResetOn(B)` + 拆出字母那两行
  ★G/H/I 都必须是**语义替换**：把 `trailResetOn` 整个删成注释会让它返回 `undefined`
    ⇒ `splitOne` 里那两行调用白跑、字母卡在体上 ⇒ 会**连带**打红 V9 以外的判据，
    测不到「只做了复位的一半」这件事本身。
  ★★V9 里**必须有阳性载荷**：先把待拆字母写成 `trailOn=1` + 两个旧点，再拆。否则
    「拆出来的字母没有轨迹」可能只因它本来就没设过 ⇒ 空集陷阱、尺子失效。

★★R133g（用户 2026-10-07）：「我的那个次级菜单**不是说展开，而是整个这个参数面板进入次级菜单**」
  ⇒ 外观从「一级页里就地展开」改成**整块面板切进轨迹次级页**（`renderTrailSubview`）；而该函数里
  pane 是**游离态**建控件的（`buildTrailPane(pane,ent)` 之后才 `appendChild`）⇒ `buildTrailPane`
  末尾必须 `syncTrailPane(pane)` **显式传 pane**。
      新 J：轨迹次级页「**首次进入**」必须显示**该物体自己的**设置
             锚点 `syncTrailPane(pane);` ⇒ 语义替换成 `syncTrailPane();`（回退成「按 id 从文档找」）
  ★这就是 R133f 那个真缺陷的**语义回退**（教训 L070 / L071）：不传 pane ⇒ 游离节点按 id 取不到
    ⇒ 四件控件停在**创建时写死的默认值**（`1.6` / `#111111` / 无 `.act`）。
  ★J 必须是**语义替换**而不是删成注释：删掉是「少一次同步」，回退是「同步到错对象」——
    两者红法相同，但改的**东西**不同，后者才是现场那个 bug。
  ★★V10 是 `_verify_r133_trail_ui.py` **U20** 的牙：此前 U20 只有一次性 A/B 背书（`_diag_r133f_panesync_ab.py`，
  已随目录清理），**现补入册**。判据只挂**产品级语义**（四件控件 == `trailCfgOf(ent)` 的生效值），
  **不钉文案字串**（L064）。

背景 —— 交付前读代码自查抓到的**真缺陷**（不是探针红）：关掉轨迹原本只**停画**不清点。
`stepTrails→trailPush` 早退（不采新点）、`drawTrails` 门控（不画），但已采的点仍留在
`ent.trail` 里。`fade=true` 时老点过龄不可见（看不出问题）；**`fade=false`（「一直保持
不消失」）时所有点永远满亮度绘制** ⇒ 关掉再打开，整条旧路径冒回来，还与关闭期间物体实际
走过的位移连成一条**横跨画面的「瞬移直线」**。

做法：把产品复制三份，**各只改一处**，对「真产品」与三个变异体跑同一段判据：

    目标红线（每条都指向具体一行）
      V1 胶囊「关」⇒ **那一个实体**已采的点归零、`trailOn==2`（读数取活句柄 `__A.trail.length`）
      V2 再开 ⇒ 旧点不复活（残留点的 t 必须都 ≥ 关闭那一刻的 trailTime）
      V3 关掉后 `trailPush` 不再接受新点（白盒定点刺激，不靠物体还在动）
      V4 ★改外观只写该物体：`ent.trailCfg` 变、全局 `TRAIL_CFG` **一动不动**、
         且**另一个物体**读到的生效值至今仍是全局默认
    守卫（本轮**无专属变异体**，如实登记）
      V5 关掉的实体 `trailEnabled` 为 false，而**别的实体**仍 enabled —— 门控语义没被误伤
    新判据（R133d）
      V6 ★符号物体（贴体字母）⇒ 开关写**本体**、字母自己不落 `trailOn`、本体真的出点
      V7 ★冻结体（固定 / 静态）⇒ **整行不出**；取消固定后这一行要自己回来
      V8 ★★会动的器件（弹簧）⇒ **行在、开关真出点**（它的 `mb` 是位置驱动的静态壳 `_kinShell`；
         判据里同时钉住「壳确实是静态的且有标记」这个前提）
新判据（R133e）
      V9 ★★组合体「解散」（`splitOne`）⇒ **体与拆出的字符都回默认**：`trailEnabled` 为 false
         且 `trail` 已清（读数 -1）；同时钉住前提 —— 字母拆前确实带阳性载荷（`trailOn=1` + 2 点）
         且在体上、拆后确实成了自由字母
新判据（R133g）
      V10 ★★轨迹次级页**首次进入**（只点「外观 ›」、**不点任何控件**）⇒ 四件控件显示的是
         **该物体的生效值**（颜色 / 线型 / 寿命 / 是否消失），不是创建时的默认值；同时钉住前提
         「次级页真的开了」与「`‹ 返回参数` 在」

期望：真产品 V1~V10 全绿；A ⇒ **只** V1/V2 红；B ⇒ V1 + V3 + **V9（连带，见上）** 红；**C ⇒ 只 V4 红**；
      **D（去归一）⇒ 只 V6 红**；**E（删冻结守卫）⇒ 只 V7 红**；
      **F（壳豁免回退）⇒ 只 V8 红**；**G/H/I（复位只做一半 / 全不做）⇒ 各只 V9 红**；
      **J（次级页同步回退成「按 id 从文档找」）⇒ 只 V10 红**。
★每个红都归因到具体那一行。
★★B 的 V1 是**连带红，不是假红**（如实记录，不改阈值去躲）：摘掉采样门控后，`trailClearOne`
  刚把点清成 0，**下一帧** `trailPush` 就又会收下一个点（`trailLast` 已置 null ⇒ 首次必然接受）
  ⇒「关掉后该物体点数为 0」这条**前提本身**不成立了。判据没错，缺陷确实同时踩两条。
★★B 的 **V9 同理**（2026-10-07 实测：拆后 `on=0 / en=false` 但点数 体 **13** / 字母 **7**）：
  开关复位那半边**生效了**，是"清点"这半边被采样门控的缺失当场推翻 —— 清完立刻又被采。
  同一根因的两条判据，如实登记为连带红。
★全程只读真 index.html（UTF-8 读、断言锚点唯一），绝不写回。
"""
import io, os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
MUTS = {
    "A": (os.path.join(HERE, "_tmp_mut_r133_noclear.html"),
          "if(!turnOn)trailClearOne(t);"),               # 删「胶囊关 ⇒ 清该物体的点」
          # ★R133d：这一行的形参随 `renderTrailPanel` 重写从 `ent` 改成 `t`（点击时**重取**
          #   作用对象，不用渲染时捕获的旧引用）⇒ 锚点必须跟着改，否则会以
          #   「锚点出现 0 次」的**报错**形式暴露（不是判红，是崩）。
    "B": (os.path.join(HERE, "_tmp_mut_r133_nogate.html"),
          "if(!trailEnabled(ent))return;"),              # 删「关掉的实体不再采样」
    "C": (os.path.join(HERE, "_tmp_mut_r133_globcfg.html"),
          "ent.trailCfg[k]=v;"),                         # 改成写全局 TRAIL_CFG
    # ★R133d
    "D": (os.path.join(HERE, "_tmp_mut_r133_norm.html"),
          "return (ent.inBody&&ent.body)?ent.body:ent;"),  # 作用对象归一 ⇒ 改成恒等
    "E": (os.path.join(HERE, "_tmp_mut_r133_frozen.html"),
          "if(trailFrozen(ent))return;"),                # 删「冻结体整行不出」的守卫
    "F": (os.path.join(HERE, "_tmp_mut_r133_kinshell.html"),
          "if(ent.mb&&ent.mb.isStatic&&!ent.mb._kinShell)return true;"),  # 壳豁免 ⇒ 回退成过宽口径
    # ★R133e（用户 2026-10-07：「…**解散后则自动回到默认没有轨迹的状态**」）
    #   复位口径只有两件事：**开关关**（`trailOn=0`）+ **已采的点清掉**（`trailClearOne`）。
    #   三个变异体各打一半，用来证明 V9 这条判据**两个维度都有牙**：
    "G": (os.path.join(HERE, "_tmp_mut_r133_noclear2.html"),
          "  ent.trailOn=0;\n  trailClearOne(ent);"),   # 只去「清点」⇒ 开关复位了、旧点留着
    "H": (os.path.join(HERE, "_tmp_mut_r133_noong2.html"),
          "  ent.trailOn=0;\n  trailClearOne(ent);"),   # 只去「开关复位」⇒ 点清了、开关还是开的
    "I": (os.path.join(HERE, "_tmp_mut_r133_noreset.html"),
          "  trailResetOn(B);\n  for(var m2=0;m2<out.length;m2++)trailResetOn(out[m2]);"),
                                                       # 删「splitOne 里的两处复位」⇒ 解散后照旧
    # ★R133g（用户 2026-10-07：「整个这个参数面板进入次级菜单」）
    #   次级页首次进入必须显示**该物体自己的**设置 ⇒ `buildTrailPane` 末尾要 `syncTrailPane(pane)`
    #   显式传 pane（此刻 pane 还没 `appendChild`，按 id 从文档里找会扑空）。
    "J": (os.path.join(HERE, "_tmp_mut_r133_panesync.html"),
          "  syncTrailPane(pane);"),                    # 语义回退成「按 id 从文档找」
}
# 替换串：默认「删成注释」；C/D/F 需要**语义替换**才是一处干净差异
REPL = {
    "C": "TRAIL_CFG[k]=v;",
    "D": "return ent;",
    "F": "if(ent.mb&&ent.mb.isStatic)return true;",
    # ★G/H 也必须是**语义替换**（不是删成注释）：把 `trailResetOn` 整个删成注释的话，函数返回
    #   undefined ⇒ `splitOne` 里那两行调用直接抛（体没死、字母却卡在体上）⇒ 会**连带**打红
    #   V9 之外的东西，测不到「少做了一半」这件事本身。
    "G": "  ent.trailOn=0;",
    "H": "  trailClearOne(ent);",
    "I": "  /*MUT_I: 解散不复位轨迹*/",
    # ★J 必须是**语义替换**：`syncTrailPane()` 无参时回退成「按 id 从文档找」—— 那正是 R133f
    #   现场那个缺陷的形态（L070）。删成注释虽然也会红，但改的「东西」不同（少一次同步 vs
    #   同步到错对象），测不到这条判据真正要守的那件事。
    "J": "  syncTrailPane();",
}

HELPERS = """()=>{
  window.__n=function(e){return (e&&e.trail)?e.trail.length:0;};
  window.__minT=function(e){var L=(e&&e.trail)||[],m=1e18;
    for(var i=0;i<L.length;i++)if(L[i].t<m)m=L[i].t;return L.length?m:-1;};
  window.__anyEnabled=function(){
    var o=window.__trailStats().ents;
    for(var i=0;i<o.length;i++)if(o[i].enabled)return true;
    return false;};
  /* ★白盒定点刺激：直接调产品的采样入口喂一个**够远**的候选点（距离 > TRAIL_MIN_SEG）。
     只回答一件事 ——「这一帧该不该接受这个点」。不依赖「物体还在动」这种易变前提。 */
  window.__gateTest=function(){
    var E=window.__A,n0=window.__n(E);
    trailPush(E,E.x+40,E.y+40);
    var n1=window.__n(E);
    return {n0:n0,n1:n1};};
  return true;}"""


def make_mutants():
    t = io.open(REAL, encoding="utf-8").read()
    diffs = {}
    for tag, (path, anchor) in MUTS.items():
        n = t.count(anchor)
        assert n == 1, "锚点 %r 出现 %d 次（期望 1）—— 变异体与产品不是同一版本基线" % (anchor, n)
        rep = REPL.get(tag, "/*MUT_%s: 删掉这一处*/" % tag)
        t2 = t.replace(anchor, rep)
        assert t2 != t
        io.open(path, "w", encoding="utf-8", newline="\n").write(t2)
        diffs[tag] = len(t) - len(t2)
    return diffs


def run(pg, url):
    o, det = {}, {}
    pg.goto(url)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    pg.evaluate(HELPERS)
    # 把设置面板显示出来（正常由左上角「工具 → 设置」打开；这里直接置类，等价于已打开）
    pg.evaluate("()=>{document.getElementById('smenu').classList.add('on');return true;}")

    # ---- 夹具：两个 `mkBoundary` 造的 W 方块 —— **一直在 `bodies` 里**的活实体 ----
    #   ★不用 `spawnWhole` 的返回值：那个「整块」~0.8s 后自行解体（`bodies=[]`/`freeL=['m','g']`），
    #     句柄变陈旧引用、点数定格（`_tmp_whole_handle.py` 逐帧取证）⇒ 断言会骑在错对象上。
    #   ★两个都 `trailOn=1`：A 供 V1/V2/V3，B 只做「别人有没有被误伤」的对照（V4/V5）。
    pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      var o1=shapeOutline('rect',380,180,140,140);
      var o2=shapeOutline('rect',760,180,520,140);
      var A=mkBoundary(o1.pts,{shape:o1.shape});
      var B=mkBoundary(o2.pts,{shape:o2.shape});
      window.__A=A; window.__B=B;
      A.trailOn=1; B.trailOn=1;
      openParams(A); return true;}""")
    pg.wait_for_timeout(1500)                      # 让两个实体各采到点

    s0 = pg.evaluate("""()=>({a:window.__n(window.__A),b:window.__n(window.__B),
      enA:!!trailEnabled(window.__A),enB:!!trailEnabled(window.__B),
      found:!!document.getElementById('ptrail')})""")
    det["S0"] = s0
    mark = pg.evaluate("()=>trailTime")            # 「关闭」那一瞬的产品时钟
    det["mark"] = round(mark, 3)

    # ================= 相位 1：胶囊「关」⇒ 只清 A，B 一个点不少 =================
    #   ★真实鼠标 + 元素相对定位（Playwright 点击前等 bounding box 连续两帧不变
    #     ⇒ 免疫 `clampParamPanel()` 那种「面板渲染后还在挪」的位移）。
    #   ★try 包裹：点不到要变成**判红**，不是把整支脚本崩掉（纪律：探针绝不许抛异常）。
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
        cerr = None
    except Exception as _e:
        cerr = str(_e)[:160]
    pg.wait_for_timeout(420)
    s1 = pg.evaluate("""()=>({on:window.__A.trailOn,enA:!!trailEnabled(window.__A),
      enB:!!trailEnabled(window.__B),a:window.__n(window.__A),b:window.__n(window.__B),
      cls:document.querySelector('#ptrail .tsw').className})""")
    det["S1"] = dict(s1, cerr=cerr)

    o["V1"] = (cerr is None) and s0["found"] and (s0["a"] > 0) and (s0["enA"] is True) \
        and (s1["on"] == 2) and (s1["a"] == 0) and ("on" not in s1["cls"])
    o["V5"] = (s1["enA"] is False) and (s1["enB"] is True)

    # ================= 相位 1b：白盒定点刺激（关掉的实体，`trailPush` 必须拒绝）=================
    #   ★★必须放在**重新打开之前**：实体一旦被打开，`trailPush` 本来就该接受新点，
    #     这时再测「拒收」等于测了个恒真的东西 —— 真产品也会红（首版就栽在这，属夹具错位）。
    gate = pg.evaluate("()=>window.__gateTest()")
    det["gate"] = gate
    o["V3"] = (gate["n1"] == gate["n0"])

    # ================= 相位 2：再开 ⇒ 旧点不复活 =================
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
        cerr2 = None
    except Exception as _e:
        cerr2 = str(_e)[:160]
    pg.wait_for_timeout(420)
    s2 = pg.evaluate("""()=>({on:window.__A.trailOn,n:window.__n(window.__A),
      mn:window.__minT(window.__A),b:window.__n(window.__B)})""")
    det["S2"] = dict(s2, cerr=cerr2)
    o["V2"] = (cerr2 is None) and (s2["on"] == 1) and ((s2["n"] == 0) or (s2["mn"] >= mark))

    # ================= 相位 3：外观改动**只写该物体** =================
    pg.evaluate("()=>{openTrailBox(window.__A);return true;}")
    pg.wait_for_timeout(300)
    try:
        pg.locator("#tlineDash").click(timeout=8000)
        cerr3 = None
    except Exception as _e:
        cerr3 = str(_e)[:160]
    pg.wait_for_timeout(250)
    s3 = pg.evaluate("""()=>({own:(window.__A.trailCfg||{}).dash,effA:trailCfgOf(window.__A).dash,
      g:TRAIL_CFG.dash,effB:trailCfgOf(window.__B).dash,
      tgtIsA:TRAIL_TGT===window.__A})""")
    det["S3"] = dict(s3, cerr=cerr3)
    o["V4"] = (cerr3 is None) and s3["tgtIsA"] and (s3.get("own") is True) \
        and (s3["effA"] is True) and (s3["g"] is False) and (s3["effB"] is False)
    pg.evaluate("()=>{closeTrailBox();return true;}")

    # ================= 相位 4（R133d）：符号物体（贴体字母）⇒ 开关写**本体** =================
    #   ★夹具：公式示例 `mg`。★落点必须**贴近地面**（`groundY-150`）——从高空砸下来会
    #     「撞墙分裂」（整块解体 ⇒ 句柄成陈旧引用，实测 `nGlyph:0 / inBodies:-1`）。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      var S=spawnWhole(WHOLE_PRESETS[0], 300, groundY-150);
      var SG=S.massG||S.glyphs[0];
      window.__S=S; window.__SG=SG;
      openParams(S,SG); return true;}""")
    pg.wait_for_timeout(1200)                      # 落地 + 稳定
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
        cerr4 = None
    except Exception as _e:
        cerr4 = str(_e)[:160]
    pg.wait_for_timeout(220)
    s4a = pg.evaluate("""()=>({gOn:(typeof window.__SG.trailOn==='undefined'?'undefined':String(window.__SG.trailOn)),
      sOn:(typeof window.__S.trailOn==='undefined'?'undefined':String(window.__S.trailOn)),
      row:!!document.getElementById('ptrail')})""")
    # ★★先开开关、再让它动：`trailPush` 门控 ⇒ 开关打开**之前**走过的位移一个点都不记
    pg.evaluate("()=>{window.__S.y=groundY-200;window.__S.vy=0;window.__S.vx=0;return true;}")
    pg.wait_for_timeout(1300)
    s4b = pg.evaluate("""()=>({pts:window.__n(window.__S),
      gPts:(window.__SG.trail?window.__SG.trail.length:-1),
      nGlyph:window.__S.glyphs.length})""")
    det["S4"] = dict(s4a, **s4b); det["S4"]["cerr"] = cerr4
    o["V6"] = (cerr4 is None and s4a["row"] and s4a["gOn"] == "undefined"
               and s4a["sOn"] == "1" and s4b["pts"] >= 20 and s4b["gPts"] == -1
               and s4b["nGlyph"] == 2)

    # ================= 相位 5（R133d）：冻结体整行不出；取消固定后回来 =================
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      var o=shapeOutline('rect',300,200,420,60);
      var F=mkBoundary(o.pts,{shape:o.shape});
      F.fixed=true;                    // = 右键「固定」
      window.__F=F; openParams(F); return true;}""")
    pg.wait_for_timeout(300)
    s5a = pg.evaluate("""()=>({row:!!document.getElementById('ptrail'),
      frozen:trailFrozen(window.__F)})""")
    pg.evaluate("()=>{window.__F.fixed=false;openParams(window.__F);return true;}")
    pg.wait_for_timeout(300)
    s5b = pg.evaluate("""()=>({row:!!document.getElementById('ptrail'),
      frozen:trailFrozen(window.__F)})""")
    det["S5"] = {"on": s5a, "off": s5b}
    o["V7"] = ((not s5a["row"]) and s5a["frozen"] and s5b["row"] and (not s5b["frozen"]))

    # ================= 相位 6（R133d）：会动的器件（弹簧）⇒ 行在 + 开关真能出点 =================
    #   ★夹具照抄 `_verify_r66.py` 组6：A/B 是 mkBoundary（动态），S 两端锚在它们身上。
    #   ★等 900ms 才开面板：`springMirror` 首帧还没造出静态壳（实测 `smbStatic:false`）⇒
    #     「壳是静态的」这个**前提**本身要在造出来之后才成立。
    #   ★★移动宿主必须走 Matter：W 体位置真源是 `B.mb.position`，裸写 `A.y-=200` 被下一帧覆盖
    #     （首轮假红：点数停在 1、弹簧中点只挪 8px；改 Matter 后 22 点）。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=2600;
      var y0=groundY-40;
      var r1=shapeOutline('rect',430,y0-30,490,y0+30);
      var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
      var r2=shapeOutline('rect',600,y0-30,660,y0+30);
      var B=mkBoundary(r2.pts,{shape:'poly',closed:true});
      var S=makeSpring(A.x+30,A.y,B.x-B.hw,A.y);
      S.anc[0]={B:A};springAnchorOffset(S,0);
      S.anc[1]={B:B};springAnchorOffset(S,1);springSyncEnds(S);
      window.__SA=A;window.__SB=B;window.__SP=S;
      openParams(S); return true;}""")
    pg.wait_for_timeout(900)
    s6a = pg.evaluate("""()=>({row:!!document.getElementById('ptrail'),
      mbStatic:!!(window.__SP.mb&&window.__SP.mb.isStatic),
      kinShell:!!(window.__SP.mb&&window.__SP.mb._kinShell),
      frozen:trailFrozen(window.__SP)})""")
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
        cerr6 = None
    except Exception as _e:
        cerr6 = str(_e)[:160]
    pg.wait_for_timeout(300)
    s6b = pg.evaluate("""()=>({on:String(window.__SP.trailOn),en:!!trailEnabled(window.__SP)})""")
    pg.evaluate("""()=>{
      [[window.__SA],[window.__SB]].forEach(function(t){
        var o=t[0];if(!o||!o.mb)return;
        Matter.Body.setPosition(o.mb,{x:o.mb.position.x,y:o.mb.position.y-220});
        Matter.Body.setVelocity(o.mb,{x:0,y:0});
      });
      return true;}""")
    pg.wait_for_timeout(1500)
    s6c = pg.evaluate("()=>({pts:(window.__SP.trail?window.__SP.trail.length:0)})")
    det["S6"] = dict(s6a, **s6b); det["S6"].update(s6c); det["S6"]["cerr"] = cerr6
    o["V8"] = (cerr6 is None and s6a["mbStatic"] and s6a["kinShell"]
               and (not s6a["frozen"]) and s6a["row"]
               and s6b["on"] == "1" and s6b["en"] and s6c["pts"] >= 15)

    # ================= 相位 7（R133e）：组合体「解散」⇒ 轨迹回默认 =================
    #   ★夹具 `mg`（`WHOLE_PRESETS[0]`）+ **`GRAV=0` 悬空**：不落地 ⇒ 不会撞墙 `shatter`
    #     （`mc²` 那类有 `hasC/cCount>=2`，`shatterIfFast` 明确 `return false`，但到点会
    #      `explodeBody`）—— 两种都会污染读数。
    #   ★★**阳性载荷**：`__TX`（将要被拆下来的那个字母）先写成 `trailOn=1` + 两个旧点。
    #     没有这一步的话，「拆出来的字母没有轨迹」可能只因它本来就没设过 ⇒ **空集陷阱**。
    #   ★开关与点都直接写字段（绕过面板）：本条只考「解散那一步有没有复位」，面板那一路
    #     已有 V1/V2/V6 覆盖。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=0;
      var S=spawnWhole(WHOLE_PRESETS[0], 340, 300);
      var g=(S.mem&&S.mem.length)?S.mem[S.mem.length-1]:null;
      window.__T=S; window.__TX=g;
      S.trailOn=1; S.trail=[{x:340,y:300,t:0}];
      if(g){g.trailOn=1; g.trail=[{x:100,y:100,t:0},{x:400,y:300,t:0.1}];}
      return true;}""")
    pg.wait_for_timeout(600)
    s7a = pg.evaluate("""()=>({on:String(window.__T.trailOn),n:window.__n(window.__T),
      gOn:String(window.__TX.trailOn),gN:window.__n(window.__TX),gInBody:!!window.__TX.inBody})""")
    pg.evaluate("""()=>{try{splitOne(window.__T,window.__TX);}catch(e){return 'ERR:'+e;} return true;}""")
    pg.wait_for_timeout(400)
    s7b = pg.evaluate("""()=>({
      on:String(window.__T.trailOn),
      n:(window.__T.trail===null?-1:window.__n(window.__T)),
      en:!!trailEnabled(window.__T),
      gOn:String(window.__TX.trailOn),
      gN:(window.__TX.trail===null?-1:window.__n(window.__TX)),
      gEn:!!trailEnabled(window.__TX),
      gInBody:!!window.__TX.inBody, idx:freeL.indexOf(window.__TX)})""")
    det["S7"] = {"before": s7a, "after": s7b}
    #   ★「回默认」判 **`trailEnabled==false` + 点已清（`trail===null` ⇒ 读数 -1）** 两条
    #     产品级语义；`trailOn` 的数值只打印、不进判据（0 与 undefined 等价，别把"字段怎么存"
    #     钉进尺子）。★同时钉住前提：字母拆前确实在体上、拆后确实成了自由字母。
    o["V9"] = (s7a["on"] == "1" and s7a["gOn"] == "1" and s7a["gN"] == 2 and s7a["gInBody"]
               and (not s7b["en"]) and s7b["n"] == -1
               and (not s7b["gEn"]) and s7b["gN"] == -1
               and (not s7b["gInBody"]) and s7b["idx"] >= 0)

    # ============ 相位 8（R133g）：轨迹次级页「首次进入」必须显示该物体自己的设置 ============
    #   ★★这是 `_verify_r133_trail_ui.py` **U20** 的牙 —— 补入册（此前只有一次性 A/B
    #     `_diag_r133f_panesync_ab.py` 背书，那个脚本已随目录清理）。
    #   ★判据只挂**产品级语义**：四件控件的显示值 == `trailCfgOf(ent)` 的**生效值**；
    #     **不钉文案字串**（`fadeTxt` 只判「非空」——那是 R133f 缺陷现场的直接症状）。
    #   ★夹具：普通 W 方块 + **四件全偏离默认**的外观（#ff8800 / 虚线 / 3.5s / 不消失）——
    #     这样「显示默认值」与「显示该物体值」在数值上**可分**（默认 = #111111 / 实线 / 1.6 / 淡出）。
    #   ★只「点一次外观 ›」、**此后不点任何控件** —— 这正是 R133f 从未被激励过的那条路径（L070）。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=2600;
      var o=shapeOutline('rect',420,220,260,120);
      var P=mkBoundary(o.pts,{shape:o.shape});
      P.trailCfg={color:'#ff8800',dash:true,life:3.5,fade:false};
      window.__P=P;
      openParams(P); return true;}""")
    pg.wait_for_timeout(320)
    try:
        pg.locator("#ptrail [data-trailappear]").click(timeout=8000)
        cerr8 = None
    except Exception as _e:
        cerr8 = str(_e)[:160]
    pg.wait_for_timeout(360)
    s8 = pg.evaluate("""()=>{
      var eff=trailCfgOf(window.__P);
      var e=function(id){return document.getElementById(id);};
      var num=e('tlifen'), rng=e('tlife'), col=e('tcolor'), fd=e('tfade'),
          dsh=e('tlineDash'), sol=e('tlineSolid');
      return {
        sub:!!document.getElementById('tpane'),
        back:!!document.getElementById('trailback'),
        allCtl:!!(num&&rng&&col&&fd&&dsh&&sol),
        numOk: (!!num) && Math.abs(parseFloat(num.value)-(+eff.life))<1e-6,
        rngOk: (!!rng) && Math.abs(parseFloat(rng.value)-(+eff.life))<0.15,
        colOk: (!!col) && String(col.value).toLowerCase()===String(eff.color).toLowerCase(),
        dashOk: (!!dsh)&&(!!sol)&&(dsh.classList.contains('act')===!!eff.dash)
                &&(sol.classList.contains('act')===(!eff.dash)),
        fadeTxt: fd?String(fd.textContent).replace(/^\\s+|\\s+$/g,''):'',
        eff:[eff.color,!!eff.dash,+eff.life,!!eff.fade]};}""")
    det["S8"] = dict(s8); det["S8"]["cerr"] = cerr8
    #   ★前提（次级页真开了 + 返回键在 + 六件控件齐）与语义（四件 == 生效值 + 文案非空）**分开写**，
    #     红了能一眼看出是「路径没走到」还是「同步错了」。
    o["V10"] = (cerr8 is None and s8["sub"] and s8["back"] and s8["allCtl"]
                and s8["numOk"] and s8["rngOk"] and s8["colOk"] and s8["dashOk"]
                and s8["fadeTxt"] != "")
    return o, det


def main():
    diffs = make_mutants()
    print("变异体已生成：" + " / ".join("%s(%d 字符差)" % (k, v) for k, v in sorted(diffs.items())))
    res = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for tag in ("real", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J"):
            path = REAL if tag == "real" else MUTS[tag][0]
            pg = b.new_page(viewport={"width": 1280, "height": 860})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            o, det = run(pg, "file:///" + path.replace("\\", "/"))
            o["_err"] = (not errs)
            res[tag] = o
            print("\n[%s] %s" % (tag, " ".join("%s=%s" % (k, "✅" if v else "❌")
                                              for k, v in sorted(o.items()) if k[0] == "V")))
            print("     夹具：A 点=%s B 点=%s enA=%s enB=%s found=%s ｜ mark=%s"
                  % (det["S0"]["a"], det["S0"]["b"], det["S0"]["enA"], det["S0"]["enB"],
                     det["S0"]["found"], det["mark"]))
            print("     关后：trailOn=%s enA=%s enB=%s ｜ A 点=%s B 点=%s class=%r%s"
                  % (det["S1"]["on"], det["S1"]["enA"], det["S1"]["enB"], det["S1"]["a"],
                     det["S1"]["b"], det["S1"]["cls"],
                     ("  点击异常=%s" % det["S1"]["cerr"]) if det["S1"]["cerr"] else ""))
            print("     再开：trailOn=%s A 残留=%s minT=%s（须 ≥ mark 或为空）｜ B 点=%s"
                  % (det["S2"]["on"], det["S2"]["n"],
                     (round(det["S2"]["mn"], 3) if det["S2"]["mn"] >= 0 else -1), det["S2"]["b"]))
            print("     外观：作用对象==A:%s ｜ A.trailCfg.dash=%s effA=%s ｜ 全局 dash=%s "
                  "｜ B 生效 dash=%s"
                  % (det["S3"]["tgtIsA"], det["S3"].get("own"), det["S3"]["effA"],
                     det["S3"]["g"], det["S3"]["effB"]))
            print("     白盒：gateTest n0=%s → n1=%s（关掉后必须相等）"
                  % (det["gate"]["n0"], det["gate"]["n1"]))
            print("     符号物体：行在=%s 字母 trailOn=%s 本体 trailOn=%s ｜ 本体点=%s 字母点=%s nGlyph=%s%s"
                  % (det["S4"]["row"], det["S4"]["gOn"], det["S4"]["sOn"], det["S4"]["pts"],
                     det["S4"]["gPts"], det["S4"]["nGlyph"],
                     ("  点击异常=%s" % det["S4"]["cerr"]) if det["S4"]["cerr"] else ""))
            print("     冻结体：固定时 行在=%s frozen=%s ｜ 取消固定后 行在=%s frozen=%s"
                  % (det["S5"]["on"]["row"], det["S5"]["on"]["frozen"],
                     det["S5"]["off"]["row"], det["S5"]["off"]["frozen"]))
            print("     弹簧：行在=%s 壳静态=%s 标记=%s frozen=%s ｜ 开→on=%s en=%s ｜ 点=%s%s"
                  % (det["S6"]["row"], det["S6"]["mbStatic"], det["S6"]["kinShell"],
                     det["S6"]["frozen"], det["S6"]["on"], det["S6"]["en"], det["S6"]["pts"],
                     ("  点击异常=%s" % det["S6"]["cerr"]) if det["S6"]["cerr"] else ""))
            print("     解散：拆前 体 on=%s 点=%s ｜ 字母 on=%s 点=%s inBody=%s"
                  % (det["S7"]["before"]["on"], det["S7"]["before"]["n"],
                     det["S7"]["before"]["gOn"], det["S7"]["before"]["gN"],
                     det["S7"]["before"]["gInBody"]))
            print("           拆后 体 on=%s 点=%s en=%s ｜ 字母 on=%s 点=%s en=%s inBody=%s 在freeL=%s"
                  % (det["S7"]["after"]["on"], det["S7"]["after"]["n"], det["S7"]["after"]["en"],
                     det["S7"]["after"]["gOn"], det["S7"]["after"]["gN"], det["S7"]["after"]["gEn"],
                     det["S7"]["after"]["gInBody"], det["S7"]["after"]["idx"]))
            print("     次级页首次进入：次级页开了=%s 返回键在=%s 六件齐=%s ｜ 数字框=%s 滑块=%s 颜色=%s "
                  "｜ 虚线选中=%s 实线选中=%s ｜ 是否消失文案=%r%s"
                  % (det["S8"]["sub"], det["S8"]["back"], det["S8"]["allCtl"],
                     det["S8"]["numOk"], det["S8"]["rngOk"], det["S8"]["colOk"],
                     det["S8"]["dashOk"], not det["S8"]["dashOk"], det["S8"]["fadeTxt"],
                     ("  点击异常=%s" % det["S8"]["cerr"]) if det["S8"]["cerr"] else ""))
            print("     （该物体生效值 color/dash/life/fade = %s）" % (det["S8"]["eff"],))
            print("     PAGEERRORS: %s" % (errs if errs else "无"))
            pg.close()
        b.close()

    GOLD = ["V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10"]
    TAGS = ("real", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J")
    red = {t: [k for k in GOLD if not res[t][k]] for t in TAGS}
    ok = (not red["real"] and res["real"]["_err"]
          and red["A"] == ["V1", "V2"] and red["B"] == ["V1", "V3", "V9"] and red["C"] == ["V4"]
          and red["D"] == ["V6"] and red["E"] == ["V7"] and red["F"] == ["V8"]
          and red["G"] == ["V9"] and red["H"] == ["V9"] and red["I"] == ["V9"]
          and red["J"] == ["V10"]
          and all(res[t]["_err"] for t in TAGS if t != "real"))
    for tag in MUTS:
        try:
            os.remove(MUTS[tag][0])
        except Exception:
            pass
    print()
    print("真产品红线：%s（期望 []）" % red["real"])
    for tag in ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J"):
        print("变异体 %s 红集：%s" % (tag, red[tag]))
    print("  期望：A=['V1','V2']（删「胶囊关⇒清点」） B=['V1','V3','V9']（删采样门控；V1/V9 是**连带红**，见文件头）"
          " C=['V4']（外观写成了全局）")
    print("        D=['V6']（去归一：作用对象不再归到宿主体） E=['V7']（删「冻结体整行不出」守卫）"
          " F=['V8']（壳豁免回退：弹簧的静态壳被判成不会动）")
    print("        G=['V9']（复位只做开关、不清点） H=['V9']（复位只清点、不做开关）"
          " I=['V9']（splitOne 里两处复位全删）—— 三条各打「解散⇒回默认」的一半/全部")
    print("        J=['V10']（次级页同步回退成「按 id 从文档找」⇒ 首次进入显示默认值，即 R133f 那个真缺陷的形态）")
    print("  ★V5 是**守卫**，本方无专属变异体（如实登记）")
    print("判据有牙: %s" % ok)
    print("MUT_R133_TRAILOFF_ALL_OK: %s" % ok)
    sys.exit(0 if ok else 1)


main()
