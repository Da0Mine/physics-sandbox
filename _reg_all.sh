#!/bin/bash
# Regression suite, TIERED. Running everything on every iteration costs ~16 min, which
# is why iterations felt slow. Most rounds touch ONE subsystem (W-body physics / springs
# / dragging / Matter), so 55 suites is overkill mid-iteration.
#
#   bash _reg_all.sh quick    (~2 min)  last 3 rounds + spring core  -> WHILE ITERATING
#   bash _reg_all.sh core     (27min10s) all W-body/spring/physics   -> BEFORE BACKUP  ★串行（= 历史行为）
#   bash _reg_all.sh fast     (**10min06s**) 同 core 清单，但**并行首跑 PAR=3** -> ★★**日常迭代用这个**
#   bash _reg_all.sh all      (~16 min) everything                   -> FINAL SIGN-OFF
#   bash _reg_all.sh legacy   (~9 min)  R17..R45 era suites only     -> every few rounds
#   bash _reg_all.sh <file.py>          run one suite
#
# ★★`fast` 与 `core` 的**清单完全相同**（98 条目 / 缺盘 9 / 可跑 89），**只有并行度不同**：
#   2026-10-07 实测三轮，判定**逐支零差异**（pass=89 flaky=0 fail=0 stale=0），
#   单支耗时中位数只抬高 1.00~1.02，四个已知负载敏感支（r58/r88/r51/r120a）几乎零抬高。
#   细节 + 安全设计（只摊薄首跑、重试仍串行）+ 踩过的坑 → `.workbuddy/memory/OPS.md` §A4。
#   想复现历史墙钟/时序时用 `core`；`PAR=6 bash _reg_all.sh fast` 只再快 2.4%，不值得。
#
# Default (no arg) = "all", so old habits and any scripted caller keep full coverage.
#
# RETRY POLICY (unchanged): a failing script is re-run up to 2 more times.
#     PASS  -> passed first try
#     FLAKY -> failed once, passed on retry (reported loudly, counted separately)
#     FAIL  -> failed 3/3 (a real regression, or a genuinely broken script)
# FLAKY is never silently swallowed: that script still deserves a real fix
# (normalise by measured elapsed time instead of asserting on a raw delta).
# Since 2026-09-15 the FLAKY branch also prints the failing assertion of the last
# failed attempt -- otherwise there is nothing to diagnose from.
#
# ⚠ 2026-09-15 / R73 之后新增的一类「过期夹具」，见到 FAIL 先往这上面想：
#   出厂空气阻力改成 0（R73-C，用户要求）之后，**自由物体会一直动下去**（不再自己停下）。
#   凡是隐含「等 2~3 秒就稳住了」的夹具都会失效，而且往往表现为「读数在相位上乱跳」
#   （历史实测：旧 `_verify_r62.py` 的 1h 比值 0.53/1.37/1.84；`_verify_r64.py` 的 1e 因为导轨每帧
#    按锚点实时位置重算而少读一帧的漂移）。处理办法只有两条，都不是改产品：
#      ① 把判据换成**与相位无关**的量（时间平均 = 平衡值；谐振动的时间平均就是平衡位置）；
#      ② 把「读 → 动 → 比」压进**同一个同步时刻**（一次 evaluate 里取前后值），不留帧缝。
#    别忘了同时检查阈值是不是还定在实测值边缘。
#   ⚠ 2026-09-18 又补了第三条同类坑（当天修了三套 flaky，都是它）：
#      ③ **前置条件不许用固定墙钟/固定帧号去「凑」** —— 要么主动 poll 到条件成立
#        （`wait_touch` 等球落地），要么从「条件第一次成立的那一帧」起量。判据里出现
#        `S[1:6]` 这种硬帧号、或 `settle` 只写死 4s 预算，量到的都是**机器负载**：
#        当天实测 `_verify_r51_matter` D1（358/420 → 146/420）、`_verify_r58` E1
#        （0.5% → 2.4%）、`_probe_r91` B1（kick 打在空中的球上 ⇒ 读数 960）。
#        三套的修法分别见各自文件里「⚠」开头的注释块。
#     ③′ **同一类坑的第四例**：`_probe_r88.py` D5（负对照「固定等 3000ms 再量一次尾巴」，
#        读数 8.976px vs 判据 20px）。这次的载体是**时间函数**而不是前置条件：damp=0 时那套
#        夹具数值不稳定（振幅 25s 内 90→587px 单调增长），而 stepMatter 的累加器 `MW.acc+=dt`
#        是墙钟驱动的（每帧最多补 4 个 1/60）⇒ 负载重时物理走慢动作 ⇒ 「固定毫秒后量一次」
#        量到增长曲线的哪个点全看负载。同一时序连测 10 次：9 次 24~595px、1 次 8.976px
#        —— 旧注释里那个「离最低值 4.7 倍余量」是两次抽样的假象，真实散布 12 倍。
#        修法 = 判据形状从「第 N 帧那一刻有多响」换成「帧预算内**有没有响过**」（滑窗取最大），
#        并让夹具给解析下界（位移 100px ⇒ pp ≥ 200px）。重做后散布 1.5 倍、余量 11.6 倍。
#        ⇒ 通则：**判据一旦落到「某个时刻的瞬时读数」上，就要问一句「这个量会不会随时间变」**。
#     ③″ **同一族坑的第五例，载体是「窗口长度」**：`_verify_r58.py` E1（core 一次 flaky：
#        最大相对漂移 2.684% vs 判据 2%；单跑两次只有 0.156%/0.501%）。原来的尾窗是**40 帧**，
#        但物理按真实时间累加（`MW.acc+=dt`）⇒ **帧数 ≠ 物理时长**，负载重时窗长缩水；而 k=50 的
#        周期 1.6s，0.67s 的窗（0.42 周期）下「前后半窗均值」根本不是平衡位置估计，是相位泄漏。
#        修法 = 窗口按**物理时间**取（录到 `MW.engine.timing.timestamp` 推进 6000ms 才收工）+ 按
#        **时间**切半窗；安定门另用短尾窗（600ms）峰峰，别拿长窗峰峰卡小阈值。
#        散布由 0.156%~2.684% 收敛到 0.205%~0.210%（余量 ~10 倍）。明细见 INVARIANTS §25。
#        ⇒ 通则：**凡是靠「时间平均」得到的量（平衡位置/稳态值），窗口必须按被测系统自己的时间取，
#          且 ≥ 相关最慢模态的 1 个周期。**
cd "$(dirname "$0")"
# ★★★2026-10-28：**编码兜底**。探针里大量用 ⇒/→/中文到 stdout，而 Git-bash 默认 locale 是 GBK
#   ⇒ print() 抛 UnicodeEncodeError，**套件挂在第一支就在那儿不动**（实测：不设这个变量时
#   quick 回归零输出挂死；设了立刻正常）。pwsh/Direct 跑没事是因为继承了 UTF-8。
#   两行都留着：PYTHONIOENCODING 管 Python 的 stdio，PYTHONUTF8 管文件 IO 的默认编码。
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1
MODE="${1:-all}"
PASS=0; FAIL=0; FLAKY=0; STALE=0; FAILED=""; FLAKYLIST=""; STALELIST=""
# ★★2026-09-21 / R107 新增的第四种结果：**KNOWN_STALE**。
#   与 FLAKY 不同：FLAKY 是「偶尔失败」，STALE 是**那套探针自己
#   宣布自己失去了牙齿**：它的**负对照已经复现不出它要守的那个 bug**。
#   录入这个列表必须附上：① A/B 证据（改前/改后失败集逐条相同 ⇒ 不是本轮引入）；
#   ② 哪一条判据是探针的自检（例如「负对照必须红」）。
#   ★不是静默吞掉：每一轮都会大声打印 STALE 并列在最后的汇总里。
KNOWN_STALE=""   # ★★2026-10-07 **清空**：唯一的成员 `_probe_r105.py` 已**重建**（LIVE/STALE 两档，
#   判定只由 4 把活尺子决定）⇒ 不再恒红，也就不该再吃 STALE 的免重试待遇。
#   历史（留档，别再照旧口径读）：过期理由有**三条**，而不是旧注释写的两条 ——
#     ① R105 Q/T 组（`_diag_r105q.py`/`_diag_r105t.py`）：负对照（A1/A5a）已复现不出当年的
#        「铰链强制对压互埋 26.6~36.6px」（现测 0.09px）；
#     ② R117 起 R105-7 组（`_diag_r105v.py`）：触底挡板已按用户要求回退到「两端各自反号」旧语义，
#        U-2「保 Px」判据必然红 —— 是回退的目标状态，不是产品回归；
#     ③ ★2026-10-07 新发现（**原先完全没登记**）：`_diag_r105c.py`（R105-2 弹簧吸边中点）也是红的
#        （4 条全红：拖动时边中点标记没画出来 / 锚点没吸到中点）。红因 = 该行为**已被 R106 的
#        `_diag_r106c.py`（边中点吸附：杆/绳/弹簧 × 近/远）与 `_diag_r106f.py`（作用半径）取代**，
#        而这两把**都在 CORE 里且全绿** ⇒ r105c 属过期夹具，不是产品回归。
#     ★这 4 把过期子尺子**没有删**（`_diag_*` 纪律：不入册不删），改由 `_probe_r105.py` 的
#       `STALE` 档承载 —— 默认不跑（省时间），`R105_INCLUDE_STALE=1 _probe_r105.py` 可随时复看。
#     ★★这条也是「恒红的聚合器会**拔掉**子尺子的牙」的实例：重建前 `R105_ALL_OK` 恒 False，
#       剩下 4 把活尺子（j/a/b/d）再怎么坏都看不出来。

# --- tier definitions -------------------------------------------------------
# _probe_r72.py 是 R72 的**整轮探针**：一个文件、一次浏览器启动覆盖本轮 9 条需求
# （能量守恒 / 空气阻力 / 归属标注 / 真弧渲染 / 偏心形 / 自动吸附 / 全场接触区 / 无上限 /
#   回车提交）。以前是「一条需求一个文件」，光启动浏览器就要 9 次 —— 这是用户抱怨
#   「每次搞一次都得几十分钟」的主因之一。整轮探针进 QUICK 与 CORE。
# _probe_r75.py 同性质（R75 整轮探针，7 条需求 20 条断言：凹槽/弧 μ=0 能量守恒、
#   弹簧刚度/量程/无上限、接触即连+双击断联、压到极限不反向、单位换算链、弧 90° 吸附、
#   高中模式弹性默认 0）。其中组 A 是**回归守卫**：ECF_Z_GCOMP 一旦被改回 1.0，
#   凹槽漂移立刻掉到 -6%，A1/A2 会 FAIL —— 这条曾经静默漏过一轮，所以必须进 QUICK。
# _probe_r76.py 同性质（R76 整轮探针，4 条需求 17 条断言：高中默认 μ=0 且**读数与物理同源**、
#   高中默认 μ=0 不许把整套 μ=0 极值语义带出来（A4/A5 守卫）、设置按钮齿轮图标、高中弹簧只
#   有水平/竖直两个方向、凹槽 μ=0 不再「越滑越低」）。组 D 的两条机制锁（|ω| 峰值、转动能
#   峰值）对旧基线是 2~4 倍分离；D1（用户可见的下沉量）余量较薄，见探针内注释。

# _probe_r77.py 同性质（R77 整轮探针，3 条需求 15 条断言：设置图标换成通用「齿轮=设置」符号、
#   高中模式弹簧连接点不随宿主自转（组 A，含大学模式对照 A5 + 切模式零跳变 A6a/A6b）、
#   弹簧压到最短不再凭空注能（组 B，B2 直接盯 setPosition 第三参的注速次数：pre 基线 52 次、
#   单次最大 142.4px/步）。组 A 的 A2 对旧基线是 0.000px vs 44px 的硬分离量；组 B 的
#   B3/B4 对旧基线是「能量 89 倍 / 触底相对速度 5.9 倍」的单调放大。图标那条的断言落在
#   _probe_r76.py 组 B（本轮同步换成了 Feather settings 的判据）。
# _probe_r78.py 同性质（R78 整轮探针，1 条需求 8 条断言：「弹簧压缩到最小后碰撞吸能」）。
#   根因：frame() 的次序是「推进位置 → stepSprings 施力 → 触底块」，反射时误把**施力后**的
#   轴向速度当碰撞速度 ⇒ 每弹一次多扣一份整帧触底冲量。修法 = 反射作用在施力前的轴向速度上
#   （B._sv0/_sv1）。判别力：pre 基线 2/8（通过的恰是 A2a/B2 两条「未触及路径」守卫），
#   post 8/8 三次连过。核心断言 A1（区间振幅保留比 ≥0.70：post 0.868 / pre 0.1985）与
#   C1（触底反射速度比 =1.0000：post 10 次全 1.0000 / pre 均值 0.7425）。
#   ⚠ 探针里含 300 帧**预热段**且四段一律用「区间振幅 max|d−len|」口径 —— 别删，
#     理由写在探针文件头的「度量口径」一节（rAF dt 抖动 ⇒ 映射非自治 ⇒ 振幅会漂；
#     辛欧拉下朴素 E 以 ωh 振荡）。这类坑重犯一次就要再花一整轮。
# _probe_r79.py 同性质（R79 整轮探针，2 条需求 17 条断言）。
#   · 组 A「物体参数面板数字框不画原生 spinner」：那是 Chromium 给 input[type=number] 画的
#     **UA 内部控件** —— 取不到节点、截图比像素说不出根因，能查且真正决定「画不画」的只有
#     computed `appearance`。判别力：pre 基线 `auto`（画）→ 3 FAIL；post `textfield`（不画）。
#     A4 是**反向守卫**：不许用「把 type 改成 text」换外观（会顺手丢掉数字键盘、非法字符
#     拦截与 stepUp/stepDown）。
#   · 组 B（Task #135）「真圆 vs 多边形的解析碰撞通道」：核心判据是**独立 oracle**
#     （探针自己实现「圆心到多边形边界最近点」，不抄产品代码）在随机构型上的逐例比对 ——
#     depth ≡ R − d、normal ≡ 径向、接触点 ≡ 最近点，全是恒等式（实测偏差 0.000e+00），
#     不是标定值。B3 是 oracle 的**自检**：同会话关掉通道后 oracle 必须报错（3.71°/2.25px），
#     否则 B1 在量空气。B4 在**真实模拟**中逐次接触量力臂（恒 0；48 边形可达 3.47px）。
#   ⚠ 刻意**不**用「12s 后球陷进槽壁多深」当判据：那个凹槽夹具在 μ=0（⇒ pair 弹性=1）下是
#     **混沌**的 —— 同一份 48 边形基线两次会话分别给出 −0.377px 与 −21.066px。只在 B4 里当
#     观测打印。这条坑重犯一次就又要拿噪声当阈值（R78 已经付过一次学费）。
#   ⚠ 探针里的 `mode=1` 用例（圆心在多边形**内部**）不许删：初版产品在这一支**退回 SAT**，
#     B4b 当场抓到凹槽里 2/92 条接触力臂 3.47px（比正常上限 1.46 还大）。现在产品走凸多边形
#     标准 MTV（方向 = 圆心→最近点，推出量 = d + R），oracle 按同一推导判。
#   判别力：pre 基线 7/17（通过的恰是「未触及路径」守卫 A4/B1a/B1b/B3/B4a/B4c/B5），post 17/17。
# R80（用户「你觉得需要重建就重建」）：**名单与磁盘脱节**这件事本身被修掉了。
#   盘点（2026-09-17，R84 时点）：QUICK 列 16 个、CORE 列 28 个，磁盘上实际只有 **14** 个
#   （`_verify_r57 / r64 / r66` + `_probe_r72 / r74 / r75 / r76 / r77 / r78 / r79 / r80 / r82 / r83 / r84`）；
#   R80 之前下面的循环用
#   `[ -f "$f" ] || continue` **静默跳过**缺失文件 ⇒ 「core 全绿」实际等于「quick 全绿」，
#   一段被当成强证据的绿其实只是十分之一。三处修法：
#     ① 名单保持「计划口径」（该覆盖什么就写什么），**不**因为文件暂时不在就删掉 ——
#        文件一旦恢复就自动重新纳入；
#     ② 循环不再静默：缺失项收集到 MISSING，运行中与汇总里**大声打印**；
#     ③ 汇总里明写「本轮 pass 数不含这些套件」，杜绝把全绿读成全覆盖。
#   已确认永久丢失（历史轮次的原文件不在磁盘上）：见 MISSING_HISTORICAL。它们对应的契约
#   大多已并入后来的轮次探针或本轮组 B/C/D 的重建守卫里；剩下的等用户确认后再决定是否补写。
# ✅ 2026-09-23（R120，**重建 `_verify_r60b.py`：弹力的力矩通道 τ = r×F**，19 条断言）：
#    重建的动机是**实测出来的零覆盖**，不是「名单上缺个名字」：
#      `grep -l SPR_TAU_G *.py` ⇒ **0 个文件**。34 套现存回归没有任何一套碰过这条通道，
#      而 index.html:1092-1102 那段注释里 R63b/R88⑤ 的论证**全都引用它**（「『笔画/图形接上
#      自由旋转会被甩到 −205°』是 9.2g 时代的数字」）⇒ 删掉那三行，注释全变假的，无一套会红。
#    守什么（index.html:2431-2465）：① τ=rx·fy−ry·fx；② Iu：圆 rad²/2、多边形 (hw²+hh²)/3；
#      ③ `setAngularVelocity(ω+tq/Iu*dt/60)`（MU-01 量纲）；④ 多边形+GRAV>0 时
#      `|tq| ≤ tlim = SPR_TAU_G·GRAV·m·min(hw,hh)`，**圆不夹**、GRAV=0 不夹、**tlim 不含 gain**；
#      ⑤ `px==null` ⇒ 整段跳过（R65 `_lockRot` 与高中模式都是这么实现的）。
#    ★判据力（全部实跑，基线经 argv[1] 透传；产品文件一个字没动）：
#      index.html 19/19 ｜ R63b_post **只红 A7**（其 Δω 与现产品逐位相同 ⇒ 守的正是它引入的
#      通道；A7 红是因为 R65 还没到）｜ R62_post 红 A1 A2 A5 A6 B0 B1 B3 B4 B4b B5 B6 而
#      **C 组照旧绿**（圆的 τ 从 R60b 就有 ⇒ 两条通道确实分开量）｜ R59c_post 再**多红 C1 C2**
#      （**C1 实测 Δθ=0.00°** = 当年用户报的「转角恒 0°」原样复现）。
#    ★变异矩阵 8/8「只红期望组」（`_mut_r60b/*.html`，用完即删）：
#      M1 tlim→∞(B1 B2 B3 B4 B6) / M2 漏`/60`(A1 A6 B1 B2 B3 B4) / M3 min→max(B1 B2 B3 B4) /
#      M4 圆也夹(**只 B3**) / M5 删 `_lockRot` 门(**只 A7**) / M6 `Math.abs(tq)`(A2 B5 C2) /
#      M7 dt²(A1 **A5** A6 B2 B3) / M8 min→rw2(**B4b**)。
#      ⇒ A1/A2/A5/A6/A7/B1/B2/B3/B4/B4b/B5/B6 每条都有专属变异体打红。
#      ⚠ 如实登记：**A3（锚点在质心⇒0）/ A4（px=null⇒0）没有专属变异体**（r=0 时叉积本就是 0，
#        属数学近恒等式）⇒ 它们是**语义文档**，不许当「有判别力的守卫」引用。
#    ★★两处仪器坑（都只在**旧基线**上才暴露 —— 只跑现产品永远看不见）：
#      ① 信息串里 `0/0` 抛 Traceback（R59c/R62 的 Δω 恒 0）。「缺符号」的正确表现是大声报红 +
#         打印实测值，**不是崩掉**。修法 `div()/fmt()`。
#      ② `springAccGain` 是 R88⑤ 才有的符号 ⇒ R63b_post 上 12 条**假红**。修法：GRAV>0 分支
#         里 gain 缺失时**回退 gain=1**（R88⑤ 注释自己写着「ks ≤ 默认值时恒为 1，
#         逐位兼容 R63/R63b 的全部标定」）并记 `gain_fallback`。
#      ⇒ 通则：**「比期望值」的尺子必须检查期望值依赖的符号在该基线上存不存在**；
#        缺了要回退到**那时代的等价语义**。报红的正确理由是「行为不对」，不是「我算不出来」。
#      ⇒ 通则：**新套件的第一件事是往旧基线上跑一遍**（A/B 一起才是判据力的证据）。
#    MISSING 台账 13 → **12** 套。
# ---------------------------------------------------------------------------------------
# ✅ 2026-09-23（R120 第 2 件）修掉 `_probe_r72.py` C1 的 FLAKY —— **它不是时序抖动**，
#    也不是负载，而是**判据形态学**（这正是「套件负载下偶发」这个危险结论的第四次翻车）：
#    · 症状：core 两次跑出 `FAIL C1 wair=0+D=0 保留 79.3%`（阈值 90%），单跑 9/9 全绿。
#    · 成因一（★主因）：**每周期只有 5 个采样点**。本构型真实周期 **0.515s**
#      （ω=√(k/m)，出厂 k=150），而 100ms 一点 ⇒ 峰值估计被量化成 5 个离散相位，
#      最坏低估 1−cos(2π·0.1)=**19%**，再叠加 Python 往返抖动 ⇒ 每窗峰值读数 ±19% 内随机。
#      ⚠ 探针注释里那句「振荡周期约 2s」是 R72 时代 k≈12 的旧数 —— R118/R119 把出厂 k 从 50
#        一路抬到 150 之后就过期了。「夹具浮在出厂默认上」**第四次**复发（前三次：R118/R119 的
#        r74/r62/r78/r88/r63C1c）。
#    · 成因二：首窗 [0,2s] **含释放瞬态**（实测过冲可达 +10%，随释放那帧的 dt 变），末窗 [4,6s]
#      已是稳态 ⇒ 两窗比的是「瞬态 vs 稳态」，不是阻尼。79.3% = 量化系数 0.766 × 稳态 43 ≈ 33 ✓。
#    · ★被 `--load` 实测**排除**的假说：原本怀疑「负载让模拟时间落后墙钟」（主循环 dt 被
#      clamp 到 ≤0.033s）。实测 8 个忙进程压满 CPU，速率仍 **0.999×** ⇒ 本机不发生时间膨胀。
#      墙钟窗口只是**潜在**缺陷（换台更慢的机器才会咬人），已留档在 _diag_r120a.py 里。
#    · 修法（**判据与阈值一字未改**）：① 采样搬进页面 `Matter.Events.on(MW.engine,'afterUpdate')`
#      ⇒ 每物理子步一点 ≈240 点/模拟秒，量化误差降到 ~0.0002%；② 窗口锚到产品自带的子步
#      token（index.html:1371，240 token = 1 模拟秒）⇒ 窗口是**模拟时间**而非墙钟；
#      ③ 两窗都取稳态段（[4,6]s 与 [6,8]s）。实测：**3/3 跑出 99.9~100.0%**（修前 79.3~89.4%）。
#    · 判别力：R71_post 旧基线 ⇒ 大声退回旧口径 + 无 Traceback + C2 判红（18 条红）。
#    · 配套仪器 `_diag_r120a.py`（Z1 周期自证 / A1 相位免疫 / A1b 稳态比值 / A2 牙齿 /
#      A5 排除负载假说 / Z9），7/7 绿；留一条**报告**矩阵（旧口径在 r×窗偏移 全枚举下的取值
#      范围 0.97~1.03）—— 明确写成报告而不是断言，因为单条 trace 上瞬态幅度本身会变。
# ---------------------------------------------------------------------------------------
QUICK="_verify_r130_rec.py _verify_r129.py _verify_r128_tub.py _verify_r69.py _verify_r51_matter.py _verify_r57.py _verify_r58.py _verify_r61.py _verify_r62.py _verify_r63.py _verify_r64.py _verify_r66.py _probe_r72.py _probe_r74.py _probe_r75.py _probe_r76.py _probe_r77.py _probe_r78.py _probe_r79.py _probe_r80.py _probe_r82.py _probe_r83.py _probe_r84.py _probe_r88.py _probe_r89.py _probe_r91.py _probe_r92.py _probe_r93.py _probe_r94.py _probe_r96.py _probe_r97.py _probe_r98.py _probe_r99.py _probe_r100.py _probe_r101.py _probe_r102.py _probe_r103.py _probe_r104.py _probe_r105.py _diag_r106c.py _diag_r106e.py _diag_r106f.py _diag_r106g.py _diag_r106h.py _diag_r107a.py _diag_r107b.py _diag_r107c.py _diag_r108.py _diag_r109.py _diag_r110.py _diag_r114c_ramp.py _diag_r119.py _diag_r119d.py _diag_r119h.py _verify_r60b.py _diag_r120a.py _diag_r121a.py _diag_r122c.py _diag_r122b.py _verify_r138_e3.py _verify_r138_e2.py _verify_r139_e1.py _verify_r142_pmdrag.py _verify_r143_scenes.py _verify_r143e_sizeedit.py _verify_r143g_rot90.py _verify_r143h.py _verify_r143h2.py _verify_r143i.py _verify_r143k_ideal.py _verify_r143k_envrest.py _verify_r143l_hit.py _verify_r143l_brushrot.py _verify_r143m_iu.py _verify_r143m_trisnap.py _verify_r143m_ui.py _verify_r143m_physdd.py _verify_r143m_manual.py _verify_r143n_ui.py _verify_r143n_rope.py _verify_r143o_arc.py _verify_r143o_ui.py _verify_r143p_ui.py _verify_r143q_anchor.py _verify_r143q_tray.py _verify_r143r_rectcorner.py _probe_r143u_springload.py _probe_r143u_chain123.py _probe_r143v_delasm.py _probe_r143w_loadlimit.py _probe_r143y_copyparams.py _probe_r143y_hingefix.py _probe_r143z_weld.py _probe_r143z6_egate.py _probe_r143z8_carry.py _probe_r143z9_still.py _probe_r143z11_scnbox.py _probe_r143z18_ropesleep.py _probe_r143z19_mc2immune.py _probe_r143z20_springclip.py _probe_r143z21_springlen.py _probe_r143z22_fragslot.py _probe_r143z23_mvvr.py _probe_r143z24_keepmass.py _probe_r143z25_massgframe.py _probe_r143z26_penchar.py _probe_r143z27_promote_inbody.py _probe_r143z28_fixprogress.py _probe_r143z29_fixlayers.py _probe_r143z30_suggbox.py _probe_r143z31_mergeshape.py _probe_r143z32_mergeprops.py _probe_r143z33_mgflow.py _probe_r143z34_gravdef.py _probe_r143z35_mgreal.py _probe_r143z37_mglife.py _probe_r143z38_structglyph.py _probe_r143z39_4bugs.py _probe_r143z40_contcavity.py _probe_r143z42_negmergegrav.py _probe_r143z43_orphanboom.py _probe_r143z44_copyneg.py _probe_r143z45_savefixmen.py _probe_r143z48_ghostsubmit.py _probe_r143z49_radcircle.py \
      _probe_bh_stutter.py _probe_bh_low_speed.py _probe_formula_follow_place.py _probe_formula_all_follow.py _probe_formula_ghost.py _probe_r_smallcircle_jitter.py _probe_r_mg_merge_both.py _probe_r_hinge_no_rod.py _probe_r_hinge_jitter.py _probe_r_fixlist_sort.py"
# ★2026-09-22 R114：`_diag_r113_life.py` 已**移出名单** —— 它守的是 R113 的杆真约束
#   （`rodConstraintSync/_rcon`），而用户 12:20 决定**保持回退后的状态**（基线里没有这些符号）
#   ⇒ 守卫对象不存在，「还红的尺子不许留在套件里」。文件保留备查（R113 实现存
#   `backups/index_20260922_R113b_post.html`）。替代守卫 = `_diag_r114_roll.py`（滚动骤减）。
# ★2026-09-22 R114c：新增 `_diag_r114c_ramp.py` —— **薄壳**（把 R114_PHYS=high /
#   R114_MODES=ramp 钉死后转交 `_diag_r114_roll.py`）。为什么要壳：`PHYS_MODE` 是**页面级
#   全局**，一个进程只能测一个模式，而本轮修的 `highPureRoll` 只在高中模式存在
#   （大学模式那个函数第一行就 return）。守的两句用户原话：「高中模式下像是黏在地上一样…
#   只有向上抛才行」「高中也是那个问题，哪怕我把球从高处斜面释放，他也会被减速」。
#   负对照 = `backups/index_20260922_R114c_pre.html`（实测末次触斜面速率 **2px/s**、
#   Δx **−22.4px**；改后 **1327px/s** / **−774.2px**，分离度 ≈660× ⇒ 两条判据都有牙）。
# ★2026-09-22 R115（用户：「大概是引入了滚动摩擦导致的问题，把滚动摩擦的参数调节删了，回退回之前
#   没有滚动摩擦的相关圆的运动代码，就只留一个调节摩擦系数的」——追问确认：两个模式都有问题；
#   范围 = 只删滚动摩擦、保留「滚就是滚」）：
#   产品侧：R91① 滚动摩擦**整条链**删除（PARAM_DEFS.wroll / paramV 读数分支 / applyParam 写入分支 /
#     PARAM_OWNER 映射 / 参数面板那行 / appendPairRow 的 roll 分支 / wRollEff / applyWRoll /
#     ROLL_GRIP_SLIP / stepMatter 里的调用 / pairOv 三兄弟的 roll 字段）。
#     R91② `highPureRoll`（高中纯滚动 **运动学约束**，不是摩擦）**按用户要求保留**。
#   ★测试侧三处仪器适配（只改尺子，不改产品、不改判据强度）：
#     ① `_probe_r91.py` 组 A **反转**为 R115 结构守卫（wroll 必须不存在 / 圆的摩擦只剩 μ 一个旋钮 /
#        面板无「滚动摩擦」文案 / 无 B.wRoll 残字段）；原 A6（空中自旋不衰减）迁到 C2；
#        原 A4（**显式** roll=0 ⇒ 末速≈读数 320）升级为 C1（**默认**即如此）——
#        C1 就是「回退到没有滚动摩擦的圆的运动代码」的机器判据。
#        负对照 = `backups/index_20260922_R115_noroll_pre.html`（默认 wroll=0.01 ⇒ 球会停 ⇒ 红）。
#     ② `_probe_r92.py` 从 wroll **移植到 μ**（`appendPairRow` 那条分支还活着，且它的参照实现
#        本来就是 μ）＋新增 A4「面板里没有滚动摩擦行」；原 D 组（＝配对覆盖压过本体的**物理生效**）
#        如实退休为 SKIP —— R115 之后纯滚动没有耗散通道（Matter 的滑动摩擦只对**有相对滑移**的
#        接触做功），μ 通道**造不出**「覆盖面即停下」的可分离臂；硬造只能量到「滑动段长短」，
#        那是相位/负载敏感的量（R78/R79 各付过一次学费）。**不许为填坑伪造判据。**
#        ⚠ 覆盖损失如实登记：μ 行的「输入域 max/step」「逐物表行名」「接触区口径」原本只在 r92 里
#          有断言，移植后仍在（B3/B4/F1）；但「配对覆盖 → 物理停下」这条**全项目不再有人守**。
#     ③ `_diag_r114_roll.py` 采样点从 `applyWRoll` 换挂 `highPureRoll`（stepMatter 里**同一处、
#        同一节拍**：逐子步 × 逐 W 体）⇒ 采样粒度与 R114 逐位相同；两个负对照基线都有
#        `highPureRoll` ⇒ A/B 仍成立。
#     ⚠ 已知副作用（已告知用户）：纯滚动从此**没有耗散通道**，理想的球会一直滚下去
#       （想让它停就调 μ 或空气阻力）。这正是 `_probe_r91.py` C1 断言的形态。
CORE="_verify_r130_rec.py _verify_r129.py _verify_r128_tub.py _verify_r50_blocks.py _verify_r51_matter.py _verify_r56.py _smoke_r57.py \
      _probe_r57_tooltap.py _probe_r57_jitter.py _verify_r57.py _verify_r58.py \
      _verify_r59.py _verify_r60b.py _verify_r60c.py _verify_r61.py _verify_r62.py \
      _verify_r63.py _verify_r64.py _verify_r66.py _verify_r68_sym.py \
      _verify_r69.py _probe_r72.py _probe_r74.py _probe_r75.py _probe_r76.py \
      _probe_r77.py _probe_r78.py _probe_r79.py _probe_r80.py _probe_r82.py _probe_r83.py \
      _probe_r84.py _probe_r88.py _probe_r89.py _probe_r91.py _probe_r92.py _probe_r93.py \
      _probe_r94.py _probe_r96.py _probe_r97.py _probe_r98.py _probe_r99.py _probe_r100.py _probe_r101.py \
      _probe_r102.py _probe_r103.py _probe_r104.py _probe_r105.py \
      _diag_r106c.py _diag_r106e.py _diag_r106f.py _diag_r106g.py _diag_r106h.py _diag_r107a.py _diag_r107b.py _diag_r107c.py _diag_r108.py _diag_r109.py _diag_r110.py _diag_r114c_ramp.py _diag_r119.py _diag_r119d.py       _diag_r119h.py _diag_r120a.py _diag_r121a.py _diag_r122c.py _diag_r122b.py \
      _diag_r250.py _diag_r261.py _diag_r265.py _diag_r266.py _diag_r280.py \
      _diag_r320_touch.py _diag_r321_r27.py _diag_r322_vparam.py \
      _diag_r323_snap.py \
      _diag_r338_arcfix.py _diag_r341_closed.py \
      _diag_r344_panelrot.py _diag_r345_qcharge.py _diag_r355_hingemiter.py \
      _diag_r363_qdrag.py _diag_r365_fricown.py \
      _diag_r367_errtip.py _diag_r361_qhole.py _diag_r412_touchplace.py \
      _diag_r137c_recmode.py _diag_r137d_ui.py \
      _verify_r132_10o_fixlist.py _verify_r132_10p.py \
      _verify_r132_10t_trough.py _verify_r132_10t_devplace.py \
      _verify_r132_10u_rec.py _verify_r132_10u_vc.py \
      _verify_r132_10v_touchptr.py \
      _verify_r133_trail.py _verify_r133_trail_ui.py _verify_r133h_rec_letters.py \
      _verify_r138_e3.py _verify_r138_e2.py _verify_r139_e1.py \
      _verify_r142_pmdrag.py _verify_r143_scenes.py _verify_r143e_sizeedit.py _verify_r143g_rot90.py _verify_r143h.py _verify_r143h2.py _verify_r143i.py _verify_r143k_ideal.py _verify_r143k_envrest.py _verify_r143l_hit.py _verify_r143l_brushrot.py \
      _verify_r143m_iu.py _verify_r143m_trisnap.py _verify_r143m_ui.py _verify_r143m_physdd.py _verify_r143m_manual.py \
      _verify_r143n_ui.py _verify_r143n_rope.py _verify_r143o_arc.py _verify_r143o_ui.py _verify_r143p_ui.py _verify_r143q_anchor.py _verify_r143q_tray.py _verify_r143r_rectcorner.py _probe_r143u_springload.py _probe_r143u_chain123.py _probe_r143v_delasm.py _probe_r143w_loadlimit.py _probe_r143y_copyparams.py _probe_r143y_hingefix.py _probe_r143z_weld.py _probe_r143z6_egate.py _probe_r143z8_carry.py _probe_r143z9_still.py _probe_r143z11_scnbox.py _probe_r143z18_ropesleep.py _verify_r41.py _verify_r41_phys.py _probe_r143z19_mc2immune.py _probe_r143z20_springclip.py _probe_r143z21_springlen.py _probe_r143z22_fragslot.py _probe_r143z23_mvvr.py _probe_r143z24_keepmass.py _probe_r143z25_massgframe.py _probe_r143z26_penchar.py _probe_r143z27_promote_inbody.py _probe_r143z28_fixprogress.py _probe_r143z29_fixlayers.py _probe_r143z30_suggbox.py _probe_r143z31_mergeshape.py _probe_r143z32_mergeprops.py _probe_r143z33_mgflow.py _probe_r143z34_gravdef.py _probe_r143z35_mgreal.py _probe_r143z37_mglife.py _probe_r143z38_structglyph.py _probe_r143z39_4bugs.py _probe_r143z40_contcavity.py _probe_r143z42_negmergegrav.py _probe_r143z43_orphanboom.py _probe_r143z44_copyneg.py _probe_r143z45_savefixmen.py _probe_r143z48_ghostsubmit.py _probe_r143z49_radcircle.py"
# ★★2026-10-08 **R138 入册** —— 用户同一条消息里的三件事（E②/E③/E④），另加一条只登记待查（E①）：
#   · **E②** `1791275665251`「禁止弹簧连接到轻绳 / 杆 / 光滑铰链 / 传送带 / 弹簧本身」
#     ⇒ 守卫 `_verify_r138_e2.py`（**16 条**，实跑 ≈25s，输出 `R138E2_ALL_OK`）＋牙 `_mut_r138_e2.py`（4 条）。
#     ★★口径是**配对**约束、不是「谁主动」约束 ⇒ 三个锚定入口
#     （`springTryAnchor` 拖 S 族松手 / `springTryAnchorByHost` 拖物体松手 / `rodTryAnchor` 拖杆松手）
#     必须**双向**判：只堵「弹簧主动」会留下反向漏洞（拖根绳把它的自由端搭到弹簧上照样连上）。
#     ★★入口 1 的 `B` 可能是**弹簧 / 轻绳 / 光滑铰链三者**（`if(B.kind==='S'){…springTryAnchor(B)…}`）
#     —— 这也正是反向漏洞的来源。器件识别三条硬事实：`S` 族三者**同 kind**（靠 `hinge`/`rope` 区分）、
#     杆 = `'T'`、传送带 = **`h.belt`**（它是复用 W 体的 `kind==='W'` + `B.belt=true`，**不能用 kind 判**）。
#     ★★**入口 3 刻意只堵「杆端 → 弹簧」**，不堵「杆端 → 轻绳 / 传送带」：用户那五条只管弹簧，
#     杆被绳吊着当摆是既有可用摆位 ⇒ `E3K` 是**口径守卫**（变异体 `M-E3B` 把它写宽成
#     `h.kind==='S'||h.belt` 时必须报红）。首版正是写宽的，属**越界改动**，已收窄。
#     牙的红集**互不重叠**：{E1,E1R} / {E2,E2R} / {E3} / {E3K}。
#   · **E③** `1791279286977`「高中模式下弹簧一端连接物体，另一端没连东西，弹簧不该对它施力」
#     ⇒ 守卫 `_verify_r138_e3.py`（**7 条**，实跑 ≈20s，输出 `R138E3_ALL_OK`）＋牙 `_mut_r138_e3.py`（2 条）。
#     ★★真因：`freeEndOnly` 的赋值**寄生**在「自由端跟随」块里、带 `!B.dirLock` 前提
#     ⇒ **方向锁定（导轨）的弹簧漏判**；而**高中模式下 `makeSpring` 会自动补 `dirLock`**
#     ⇒ 用户点名的场景 100% 命中。摆位由 `springRailFollow` 保证 `d≡自然长度`⇒弹力项 0，
#     残下的**阻尼项**（`SPR_DAMP=0.8`）就成了对宿主的恒定轴向虚假阻力 = 「弹簧拖住了物体」。
#     第二条施力通道 = `springGuideForce`（自调 `springForceOn`，独立于 `freeEndOnly`）。
#     ★★标定（L071 双版本法，逐位复现）：A1 末速 基线 **4.333333** / 变异体 **1.528901**；
#     高中臂 基线 4.333333 / 变异体 **0.021234**；B1 单元级 dv 基线 **0** / 变异体 **4.224141**。
#     ★★B1 **必须**做单元级驱动：产品里 `springRailFollow` 的单端分支每帧把导轨钉在锚端
#     （`Lk.mx=pA.x`）⇒ `off≡0` ⇒ 产品级路径下这条门控**看不见**（负对照实测两版逐位相同）；
#     唯一会让 `off>0` 的交互路径（拖弹簧本体时 `springRailFollow` 早退）上宿主已被
#     `springMoveRig` 接管、读数被污染 ⇒ 只能在函数契约上量。A3/B2 是反向对照（双端必须照常施力）。
#   · **E④** 删「高中模式」：设置面板那一整行（含 `#qphys`）＋ `syncModeUI` 的 `.sbtn` 遍历
#     ＋ `smenu` click 委托的整个 `.sbtn` 分支＋`bindQBtn('qphys')`＋`QPOP_TEXT.qphys` 全删，
#     大学（`'uni'`）成为唯一模式。★`var PHYS_MODE='uni'` 常量与 38 处 `high` 分支**刻意保留**
#     （值恒 'uni' ⇒ 不可达死路径 ⇒ 产品行为与删前**逐位一致**；且回归套件仍可「直接赋
#     `PHYS_MODE='high'`」覆盖它们）⇒ 两把受影响的 CORE 尺子同步改：`_verify_r129.py`（夹具改为
#     直接赋值 + 复刻委托里本组判据依赖的两步）、`_verify_r130_rec.py`（R7 改为直接验合约）。
#     ★★**连带过期探针 8 支**（2026-10-08 修完，`_reg_all.sh fast` ⇒ pass=93 / fail=0）：
#       `_probe_r74.py`（D4）/ `_probe_r76.py`（B3 + 切模式）/ `_probe_r77.py`（组 A 两处）/
#       `_probe_r89.py` / `_probe_r91.py` / `_probe_r96.py`（B4 + 切回）/ `_probe_r103.py` /
#       `_probe_r104.py`（组 G）。**它们全部靠「点设置里那颗高中按钮」切模式** ⇒ E④ 删 UI 后：
#         · `querySelector('.sbtn[data-mode="high"]').click()` ⇒ 拿 null 抛 TypeError（探针**炸**，
#           后面全部读数丢失 —— 比假红更糟）；
#         · `pg.click('#smenu .sbtn[data-mode="high"]')` ⇒ Playwright auto-wait 等不到元素**超时**。
#       修法（与 `_verify_r129.py` 同一范式）：新增 `SET_MODE`/`CLICKMODE` = **直接赋 `PHYS_MODE`**
#       ＋**逐条复刻原 smenu click 委托的全部副作用**：① `syncModeUI()`；② 扫 `kind==='W'`
#       `applyWFrict`+`applyWBounc`；③ 可动 W 体 `setAngularVelocity(…,0)`；④ 扫 `kind==='S'`
#       逐端 `springAnchorOffset` ＋ high 补 / uni 摘 `dirLock.auto`。
#       ★★**④ 那一步不是可选项**：`_probe_r77.py` A6b 判的就是「切模式按当前几何重算锚点偏移 ⇒
#       零跳变」，漏了它该判据前提根本不存在（修后实测跳变 0.00000 px）。
#       ★两条**改判据而非删用例**（`_verify_r130_rec.py` R7 先例，删了会**静默丢覆盖**）：
#         `_probe_r74.py` D4 ⇒「模态开/关正常 ＋ `#smenu` 内 `.sbtn[data-mode]` 计数 == 0 ＋
#         程序化切 high/uni 仍生效」；`_probe_r76.py` B3 ⇒ 计数期望 `2` → `0`（并收窄到 `#smenu` 作用域）。
#       ★★★**通则**：任何「删 UI 入口」的改动，收尾必须 `grep` 全仓库的**选择器字面量**
#       （`.sbtn[data-mode]` / `#qphys` / `#ttoggle` …），逐支确认「点得到 / 等得到」；
#       只改产品、不看尺子 ⇒ 下一轮回归必红一片。
#       ★★★**第 9 支（静默型，普查才挖出，比上面 8 支危险）**：`_diag_r355_hingemiter.py`
#       —— 它在 CORE 运行名单内（本文件 `_diag_*` 段），但 `SWITCH` 写了 `if(!b)return {err:'no btn'}`
#       **兜底** ⇒ E④ 后**静默不切、不炸、不红**，`N3b「高中模式静置不自激」`实际在**重复测大学
#       模式**（照样进 PASS 名单）。修法：`SWITCH` 改程序化 + **返回 `mode` 并新增 `N3b-pre`
#       断言「真的切到 high」**（不许再有静默分支）。实测 `SWITCH={'mode':'high'}`、N3b 恢复真高中
#       后 θ 极差仍 **0.000°** ⇒ 产品高中侧没问题；diag 22/0。
#       ★★**教训**：`grep` 出选择器后必须逐条看**有没有 `if(!b)return` 这类兜底** —— 有兜底的
#       不会出现在 FAIL 名单，机器筛不出来，只能人看。「不报错的过期」比「报错的过期」更阴。
#   · **E①**「黑洞出现时右上角托盘下拉按钮点不动」（**只登记，未改产品**）：本机四轮实验
#     （手泵 / 真实 rAF / 触屏 UI / 真触屏上下文 × stage0/stage1/终局全相位）**全部无法复现**
#     ⇒ 按「没量过不下结论」登记为**未判定**并回溯复现细节，不凭空改代码。
# ★★2026-10-07 **R133h** 入册 —— `_verify_r133h_rec_letters.py`（5 条断言，实跑 ≈10s）：
#   守「**录屏必须看得见无 Matter 镜像的字母体**」（用户 bug `rec_2026-10-07-08-20-38.json`
#   里 `bs` 恒空）。真因 = `recSnap` 里 `if(!mb&&!_isRod&&!_isField)continue;` 把「从调色板
#   拖出来的字符体（`kind:null`、有 massG/glyphs、无 `mb`）」**整类静默跳过** —— 而它恰恰是
#   用户最常拖的东西。★入册理由：这是 R133h 的产品修复的**唯一回归锚**（`_verify_r133_trail*`
#   两支守的是轨迹，管不到录屏通道）。★判别力已按 L071 双版本标定复验：同一把尺子对
#   `backups/index_20261007_R133h_pre-adopt.html` **L1/L2 红、L3 绿** ⇒ 红的正是「本次要修的
#   那一类」，不是"整个录制通道坏了"。★L3 是**正对照**（有 `m` 的圆一直有记）—— 少了它，
#   「把 `continue` 一刀删干净」也能让 L1 绿，尺子就没牙。
# ★★2026-10-05 **R132-10o** 新增一套 —— `_verify_r132_10o_fixlist.py`（**31 条断言**；
#   ★断言数随各代改口径而变：**23 → 30 → 31**（R143-b 加 U6c2 / U6c3 / U8f；R143-c 只改期望值；
#     **R143-d 加 U17**）；变异体 `_mut_r10o_fixlist.py` 的**判据键 19 个**
#     （R143-c 加 `u6c4`、R143-d 加 `u17`））：
#   ① 黑洞单召唤门控**不再看 stage**（用户 bug `1791077880063`）——原判据 `bh.stage>=1`，
#      而新生黑洞在 stage 0 停 0.8s（`stepBlackHole` 的 `k=bh.t/0.8`）⇒ 0.8s 内放两次
#      史瓦西公式 = 两个黑洞。G1 守「连放第二个不坍缩」；G2 守**反向**（清场后还能再造，
#      别把后续黑洞永久挡死 —— R131-44 踩过这个坑）。
#   ② 设置面板「Bug 记录」下的「Bug 修复列表」按钮 → 次级菜单（U1~U15）：按钮在**面板打开后**
#      才量可见性（关着时它自己是 display:none，顺序写反会得到假红）；次级菜单量**有效可见性**
#      （自身 opacity × 祖先之积 >0.05）；表头 5 列文案、行数、状态分布、编号唯一且
#      13 位纯数字、时间格式、✕ 可收起。
#   ★R132-10v（2026-10-06 用户「可以，一并并入」）条数 44 → **86**（并入回收站第二批 42 条）：
#     U6 行数==86；**U6b 前 42 行必须是第二批**（状态 ∈ {未判定,已修复} ∧备注 **startswith**
#     机检档位三选一 ∧首末编号对得上 ∧顺序同 bug_list.md）——防「并进来了但插错位置」；
#     U7 状态分布 = 未判定 34 / 待修复 40 / 已修复 10 / 待提交 2（**且 len(st)==4**，防冒出第五种
#     状态）；U9 =「空备注 40 ∧ 机检档位 检出 20 / 未检出 18 / 无画面 4」（三数取自
#     `_buganalysis2.json`，42/42 ok）；U10 唯一 86。
#   ★★R132-11（2026-10-06 用户「批量查看现有 bug 列表，优先修复容易修的」）：第二批里 **8 条实测
#     复现并修好** ⇒ 状态「未判定」→「已修复」，备注**只追加**「｜R132-11 已修复：<依据>」
#     （档位原文必须仍在**行首** ⇒ U6b/U9b 一律改 `startswith`，否则档位计数假跌成 16/14/4）。
#     ★U6b 的判据钉的是**「哪 8 条」而不是「有 8 条」**（`fixids == set(FIXED8)`）——只量计数的话，
#     把另外 8 条错标成已修复也能绿。那 8 条 = 1791272101066（黑洞淡出）、1791134563665 /
#     1791263032193 / 1791263035366（传送带副本丢身份）、1791262537162 / 1791262536181 /
#     1791258453287 / 1791138871622（复制凭空造 m）。
#   ★2026-10-06 追加「待提交」第二条 `1791086366554`（自行决断：录屏不含定根因所需信息 ⇒ 不写「待修复」
#     也不假装修好）：U8d = 该行「待提交 + 指定备注 + 北京时间 11:59」（仿先例 U8c 的 `1791083198360`）。
#   ★★该批**状态只能写「未判定」，绝不能写「待修复」**——写「待修复」等于凭空断言 bug 存在
#     （记忆 §五：没量过就不下结论）；备注只写**机器预筛档位**（`_an_bugs.py`），不许冒称人工判定。
#     42 条录屏已全部下载（~207 MB）并机器预筛 ⇒ 检出异常 20 / 未检出异常 18 / 录屏无画面 4。
#     ★R132-11 例外：这 8 条已**人工判定**（逐条真跑探针量末态）⇒ 允许写「已修复」。
#       禁的是**凭空断言**，不是禁止在量过之后改状态。剩下的 34 条不变。
#   ★U14 是「时区无关」锁：用 Playwright 建 `America/New_York` 与 `Asia/Shanghai` 两个 context，
#     要求 `bugFixTime` 两边同值 —— 守住「+8h 后用 getUTC* 读」这个实现（改回 getHours()
#     会在别的时区红）。
#   ★`_mut_r10o_fixlist.py` 已配**十一处**退回（① 已修复→待修复 / ②④ 待提交→待修复 /
#     ③ 未判定→待修复 / ⑤ 已修复→待修复（保留档位前缀 ⇒ 专打 U6b 的「哪几条」语义、不搭 U9b 便车）/
#     ⑥ 第三批已修复→待修复（专打 U6c）/ ⑦ 「部分修复」偷升「已修复」（专打 U8e）/
#     ⑧ 已修复→待修复（2026-10-08 R137 新增，专打 U6b 的「哪 N 条 + 各自修复标记」）/
#     ⑨ 未判定→**待提交**（R137 新增；R137D **落点已换**，专打 U6b 里那条「上界」断言）/
#     ⑪ 第四批某条「未判定」→「已修复」（2026-10-09 R139 新增，专打新判据 **U6d**；
#        ★它**替换**了旧的⑩ —— 旧⑩ 打的是 U6a，而 U6a 与被它钉住的**聊天登记条**已在 R139
#          按用户指示一起撤回 ⇒ 旧⑩ 留着就是一条打不到任何东西的变异体，必须一并删掉）
#     ⇒ 真产品 **11/11** 绿（U6b/U6c/U6d/U7/U7b/U8b/U8c/U8d/U8e/U9/U9b）、
#     变异体 **11/11** 红 —— 尺子有牙（`MUT_R10O_FIXLIST_ALL_OK: True`）。
#   ★★2026-10-08 **R137D**（用户逐字「还有把那些只有无效信息的bug记录直接清除从列表里面」）：
#     清掉 17 条名称含「无有效信息」的记录（唯一保留已标「已修复」的 `1791273176929`）⇒
#     总行数 **118 → 101**、状态 **未判定 49 / 已修复 17 / 待修复 33 / 待提交 2**、
#     机检档位 **28 / 30 / 6**、空备注 **32**；U6=101、U6c 前 **29** 行、U6b 第 **30~64** 行（35 行）。
#     ★★第二批**从此不含任何「待提交」行**（唯一那条 `1791264904385` 被清）⇒ `B2_PEND` 变**空集**、
#     那条断言退化成**上界**断言（「本批不得出现待提交」）—— 必须给它独立攻击者（变异⑨ 已换落点）。
#     ★教训（已写进 `_mut_r10o_fixlist.py` 的 R137D 段）：**任何"删条目 / 改基线"的动作，都要回头
#     问一遍「原来那些判据的专属攻击者还在不在」** —— 否则尺子静默变空转（这次两处都撞上了：
#     落点蒸发 + 语义退化）。
#   ★★2026-10-08 **R138**（用户「还增加一条…」+「着手修复1791275665251」+「同步修复1791279286977」）
#     —— 清单尺子同步改（`_verify_r132_10o_fixlist.py` / `_mut_r10o_fixlist.py` 两边都动）：
#     · **E① 新增 U6a**：全表**首行 = 聊天登记条**（`1791470490935`：编号 + 「未判定」+ 备注非空且
#       **不带 `机检:` 档位**）。★它**不属于第三批**（第三批 ≡ 有录屏 + 有档位的那 29 条）⇒
#       按批切分的下标**整体右移 1 行**：U6c 前 29 行 → **第 2~30 行**、U6b 第 30~64 行 → **第 31~65 行**、
#       U6 = **102**、U10 = **102**；U7 = 未判定 **48** / 已修复 **19** / 待修复 33 / 待提交 2。
#       ★专配**变异⑩**（把这条偷改成「已修复」）⇒ U6a 不是空转的尺子。
#     · **E②/E③**：`1791275665251` / `1791279286977`「未判定」→「已修复」（备注**只追加**）⇒
#       第三批已修复 5 → **7**。★★`B3_FIX`（集合）与 `B3_FIX_TAG`（编号→标记）**两处都要加**，
#       且**两个脚本各加一遍** —— 本轮实测就漏了变异体脚本那一份，真产品 U6c 先**假红**过一次
#       （只改了切片没改集合）。教训：改「哪几条已修复」时，凡是复制过这段判据的地方都要一起改。
#     ⇒ 档位 28/30/6 与空备注 32 **不变**（只追加、前缀没动；聊天登记条既不空也不带档位）。
#     实跑：守卫 **24/24**；变异体真产品 **11/11** 绿 ∧ 变异体 **11/11** 红。
#   ★★2026-10-09 **R139**（用户同一条消息四条）—— 本轮**又改了一次尺子**（第 4 次「删条目/改基线」）：
#     · **E① 是需求不是 bug**：黑洞在场 ⇒ 托盘**强制展开 + 把手锁死**，消失后恢复
#       ⇒ 新增守卫 **`_verify_r139_e1.py`**（9 条 F1~F8，实跑 ≈12s，输出 `R139E1_ALL_OK`）
#       ＋牙 **`_mut_r139_e1.py`**（3 个变异体，红集**两两不相交**：{F3} / {F4,F4b} / {F6,F7}）。
#       ★★F3 的仪器教训：**必须"点完在同一任务内同步读"**折叠态 —— `syncTrayLock` 每帧把托盘
#         拉回展开，隔帧读会被抹平 ⇒ 旧写法（点完等 250ms 再读）**恒绿**，变异体 M-LOCK 打不中。
#         同步读测的是「click 处理器当帧有没有改状态」，正是用户说的「点不动」。
#       ★★F5/F6/F7 改成**方向无关**（只看「点得动」）/不预设展开态 —— 首版 F4 的折叠残留污染了
#         F5/F6（`_mut_r139_e1.py` 报「污染了本该绿的」）⇒ 判据要**各自自洽**，别让上一条的落点
#         决定下一条的结果。
#     · **撤回聊天登记条**（用户「我口头和你复述的 bug 不要加进 bug 列表里面」）⇒
#       `CHAT_ONLY` 通道退役（只留墓碑 `CHAT_RETRACTED` + 三条**反向**自检）；
#       **U6a 与「按批下标右移 1 行」一并撤销**，旧变异⑩ 同删。
#     · **并入第四批 4 条**（线上回收站，2026-10-08 提交）⇒ 新增 **U6d** 逐条钉住「前 4 行的编号+顺序」，
#       配**变异⑪**当专属攻击者。⇒ U6 = **105**、U10 = **105**、
#       U7 = 未判定 **51** / 已修复 19 / 待修复 33 / 待提交 2；档位 **29/33/6**；空备注 32；
#       U6c 前 29 行 → **第 5~33 行**、U6b → **第 34~68 行**（35 行）。
#     实跑：守卫 **24/24**；变异体真产品 **11/11** 绿 ∧ 变异体 **11/11** 红（变异体分布
#     未判定 48 / 待修复 39 / 已修复 17 / 待提交 1；档位 29/32/6；空备注 36）。
#     ★★这已是**第四次**「删条目 / 改基线 ⇒ 回头问专属攻击者还在不在」（R137 → R137D → R138 → R139），
#       每次都真的撞上：R139 是「判据与被钉住的条目一起消失 ⇒ 攻击者成了空转」。**这条要机械执行。**
# ★★2026-10-15 **R143-g**（用户逐字：「这里的存档是不是有问题，我之前保存的存档和我后面加载后的
#   弹簧拉动物体运动的运动效果完全不一样，保存后的存档好像是把弹簧的拉力变的很小很小，怎么回事儿？
#   存档系统是不是有问题，再同步检查其他同类是不是也有这个问题」+「还有那个弹簧在旋转到90度时的
#   自动吸附到底是不是90度，我怎么感觉目视有点歪斜，再同步检查一下杆和绳子」）：
#   · ★★★**根因链（全部实测，不是推的）**：`springKBook()` 把「一个宿主身上所有弹簧的有效刚度之和」
#     记在 `B._kS` 上，并用**它的真假**当「这一轮见没见过」的标记
#     （`if(!a.B._kS){a.B._kS=0;SPR_KHOST.push(a.B);}`）；而 `_kS` 是普通 number ⇒
#     `scnState` 的通用捕获**把它存进了存档** ⇒ 读档写回一个**真值** ⇒ 宿主永远进不了 `SPR_KHOST`
#     ⇒ 开头的复位循环永远零不到它，`_kS+=ke` 照跑 ⇒ **逐帧无限增长**（实测 45 帧 250 → 11250）
#     ⇒ `springKShare = SPR_K_MAX/_kS` 塌到 0.178 ⇒ 弹簧有效刚度只剩 **18%**。
#   · **症状实测**（`_tmp_probe_scn_period.py`，同一场景同一位移释放，两次现建做噪声对照）：
#       现建 **T=395ms / 395ms**（噪声 1ms）→ 读档后 **T=1988ms** ⇒ k_eff 只剩 **~4%**（弱 25 倍）。
#     力通道逐项对账（`_tmp_probe_scn_force.py`）：读档臂 `ks/keff/share/gain/fmax`
#       从 250/250/1/1.667/40000 变成 **51.28/51.28/0.205/1/24000**。
#   · **三道修复（互为兜底，缺一条都有对应变异体证明判据会红）**：
#     ① `scnState` —— **下划线前缀一律不进存档**（用规则，不维护名单；白名单只有 `_nm`/`_pid`，
#        前者是用户可见的物体名、后者是摩擦配对键，丢了会「改名 / 配对跑掉」）；
#     ② `springKBook` —— 「这一轮见过没有」改用**显式查表** `SPR_KHOST.indexOf(a.B)<0`，
#        不再依赖 `_kS` 的真假（任何来源的脏值都不怕）；
#     ③ `rotPivotOf` —— 旋转手柄的**支点 = 真正的旋转中心**（含按下侧，见下）。
#   · ★★**同批查出的第二类缺陷：读档把 W 体的朝向转了「两遍」**
#     `scnMkW` 曾把**本地 pts 按 `a` 预旋转**再交给 `scnAlignTo` 设角度 ⇒ 整体姿态变 `R(2a)`。
#     证据（用户自己的录屏 `rec_2026-10-15-02-17-34.json` 逐帧可查）：存前 `pts` 横 + `a=1.5708`
#     （世界竖直）→ 读后 `pts` **竖** + `a=1.5708`（**世界水平，那块板躺平了**）。
#     实测（`_tmp_probe_scn_rot.py`）：poly/rect/tri/ring/tub/trough/arc **七种 W 体全中**；
#     杆/绳/弹簧本来就正常。⇒ `scnMkW` 改为**不预旋转**（照 `copyBody` 的口径：
#     「直接把本地 pts 平移过去，不把转角烘进点里，转角单独用 th 还原」）。
#   · 第三类：**E 场源的场方向 `B.th` 没被还原**（读档后箭头回到水平）。`th` 在 `SCN_BLK` 里、
#     通用写回被拦 ⇒ 必须由 `scnMkField` 显式还原。
#   · 第四类：`scnAlignTo` 只写 `mb.angle` 不写 `B.th` ⇒ **`TIME_SCALE=0`（暂停）时读档**，
#     转过角的物体会以错误朝向渲染（`B.th` 要等 `stepMatter` 那一帧才同步；暂停时不跑）。
#     ⇒ 补 `if(n.a!=null)B.th=n.a;`（渲染与 `springAnchoredWorld` 读的都是 `B.th`）。
#   · ★★★**判据盲区（为什么 53 条 S-判据全绿却在骗人）**：`SNAP` 是**朝向无关**的
#     （只记 x/y/hw/hh/len/anc…，**不记 `th`、也不记世界顶点**），而夹具里**所有物体 th=0**
#     ⇒ 「读档转两遍」这类错一条都抓不到（与 R143-e 的 E24「只在 th=0 下测」同型）。
#     ⇒ 夹具补「转过 90° 的 poly」+「转过 45° 的 E 场源」，判据补 **S28/S29/S30/S30a/S30b**（53 → **58**）。
#   · ★**旋转手柄的 90° 吸附**（用户第二问，实测）：两端自由弹簧 / 杆 / 绳 都 **90.000000 精确**；
#     **单端锚定**的弹簧/绳只有 **63.96°**（支点用错：`springRotate` 绕**锚定端**转，而拖拽侧拿的是
#     `tAnchor` = 中点 ⇒ 中点每帧跟着动，实测跑 (−30.9,+49.4)px ⇒ `a1` 从移动支点量角 ⇒ 自反馈漂移）；
#     两端都锚定的弹簧**没有旋转手柄**（规格，`springCanRotate`）。⇒ 抽 `rotPivotOf` 唯一真源，
#     **按下与拖动同源**（只改拖动侧会从 −26° 变 +44°，实测过）。
#   · **守卫**：`_verify_r143_scenes.py` 53 → **58 条**（S28~S30b）｜新增 `_verify_r143g_rot90.py`
#     （**9 条**：R1 前提 / R2abc 自由弹簧带内吸·带外不吸 / R3 单端锚定弹簧 / R4 单端锚定绳 /
#      R5 杆 / R6 双端锚定无手柄 / R7 无异常）。
#   · **变异体（6 个，各打红对应判据）**：`_tmp_mut_scn_wrot.html`⇒S28｜`_tmp_mut_scn_th.html`⇒S28｜
#     `_tmp_mut_scn_field.html`⇒S29｜`_tmp_mut_scn_usave.html`⇒S30a｜`_tmp_mut_scn_kbook.html`⇒S30b｜
#     `_tmp_mut_rotpivot.html`⇒R3/R4。
#   · ★★★**R143-g2（同日收尾跑全量回归时发现的第三个缺陷）：手柄显示与旋转支点「不同源」**
#     `rotPivotOf` 把交互支点改到了**锚定端**，但 `#handle` 的**绘制圆心**仍在**中点**
#     （@9776 `s2=hov2.massG?slot(...):{x:hov2.x,y:hov2.y}`）⇒ 变成「手柄绕中点画、角度按锚点算」。
#     实测（`_tmp_probe_r84_spin.py`，高中模式 one 夹具即单端锚定、SNAP_DEG=8°）：
#       用户目视把指针拖 **75°** 才跳一格，而 R143-e 基线只要 **8°** ⇒ 体感 = R84 那条
#       「高中模式弹簧连接物体后转不动」又回来了（**全量回归 `_probe_r84.py` 的 C3 当场红**）。
#     ⇒ `#handle` 更新处补 `if(hov2.kind==='S'&&hov2.anc&&hov2.e0&&hov2.e1)s2=rotPivotOf(hov2);`
#       （非单端锚定的 S ⇒ `rotPivotOf` 回落 `tAnchor` = `{S.x,S.y}` = 中点 ⇒ 手柄位不变；
#        其它 kind（T/E/W/表达式体）**完全不碰** —— `tAnchor` 对「既有 kind 又有 massG」的体与上式不等价）。
#     实测改后：目视首跳 Δ 回到 **8°**（= SNAP_DEG）；DOM 真手柄与「按支点算的圆心」偏差 **0.00px**。
#     ★**新判据 `_probe_r84.py` C0d**：手柄显示 == `rotPivotOf` 圆心（两个**独立**来源：DOM 元素 vs 函数）。
#     ★**探针同步更新**：`HPOS` 的手柄圆心从 `tAnchor` 改成 `rotPivotOf`（回落 `tAnchor`）——
#       不同源的话指针会落在**过期位置**（C1 直接红 `grab=None`）。
#     **负对照（L071）**：改前 `backups/index_20261015_R143g_435ff3e6_scnsnap.html` ⇒ C0d=**100.00px 红**（C1/C3 连带红）；
#       R143-e 基线与改后 = **0.00px 绿**。
#       （改后备份 = `backups/index_20261015_R143g2_c7357323_handlepivot.html`，md5 `c7357323…`）
#     **全量回归**：`bash _reg_all.sh fast` ⇒ **pass=98 / flaky=0 / fail=0**（2026-10-15）。
# ★★2026-10-15 **R143-i**（用户逐字：「在那个存档列表增加一个拖动按钮，可以拖动改变其排列顺序的，
#   采取丝滑补位的动画」＋「那个覆盖按钮，点击后要有一个弹窗，确认用户是否要覆盖此存档」＋
#   「还有你这个杆拖钩还是没有被修复啊…这还是可以拖动且错位啊 @image#1 这个也没有被修复」）：
#   · **① 存档拖动重排（丝滑补位）**：行首加拖动柄 `.scndrag`（`⠿`）；实现 = **FLIP 补位** ——
#     拖动中只改各行的 `translateY`（被拖那行跟指针 + 关过渡，其余行带 `.18s` 过渡平滑让位），
#     **松手才 `splice` + `scnWriteStore()`**。★「跟手」与「提交」**必须分离**：每帧重排 + 重渲染
#     会打断 pointer 捕获（R142 参数面板同款坑）。
#   · **② 覆盖确认弹窗** `#scncfm`（`.bbox` 外观、`z-index:32` 抬到存档面板之上）：点「覆盖」
#     只弹窗、**不落地**；确定/取消/✕/点遮罩四个出口。★**弹窗挂在 `#scnbox` 之外** ⇒
#     `scnRender()` 重建列表不会把它清掉；`openScenes/closeScenes` 里成对 `scnCfmClose()` 防孤儿层。
#     ★点遮罩**只收弹窗、不收面板**（否则用户想反悔一下，整个存档面板跟着没了）。
#   · **③ 弹簧锚点落点（用户第三轮截图那条）** —— **本轮真正的根因，且可复现**：
#     `makeSpring` 的 `len=clamp(d,110,340)`，当宿主与起点间距 **<110** 时远端被沿轴**推出去**，
#     正好插进宿主内部；R143-h 的 `_keepIn`（端点在内部就不搬到表面）随后拒绝收回 ⇒
#     **锚点圆点停在离宿主表面 7~8px 处**。
#     ★**证据**：用户截图 `Clipboard_Screenshot.png`（从 `.workbuddy/clipboard-images/` 取回）用
#       距离变换标定 —— 锚点圆点绘制半径 **4.4 世界 px** 在图上量到 **8.55px** ⇒ 比例 **1.943**；
#       右端圆点中心离箱子轮廓中线 **14.5 图 px = 7.5 世界 px**（在**箱子外面**、与墨线边缘相切
#       ⇒ 看上去「搭着」细看「没粘上」）；两端圆点间距 **190 图 px = 97.8 世界 px < 110**。
#     ★**修法 = 收窄 `_keepIn`**：只有**深度 > `SPR_PAD`(15)** 才算「用户有意塞进去」；
#       浅于吸附半径一律照 R61 收到宿主表面（位移 ≤15px 本就是吸附本来的量级，不会造出长度突变；
#       R143-h 真正要挡的是 75px 量级的深塞：`cur` 113.4→37.99 那次）。
#       **两个入口逐字同改**（`springTryAnchor` / `springTryAnchorByHost`）。
#     ★**实测**（`_diag_r143i_shortdrag.py`，间距 95/97.8/103 三档）：改前 14 / 12.2 / **7.13** px
#       → 改后 **全部 0.00px**；`_verify_r143h.py` 的 **A4 冲量 |v| = 11.50 px/s**（改前基线 −64.4）
#       ⇒ 没把 R143-h 治的「猛冲」放回来。
#     ★★**已知边界（故意不动）**：间距 < 95 ⇒ 端点插进宿主 >15px ⇒ `dd<SPR_PAD` 不成立
#       ⇒ 产品**压根不吸附**（这一端保持自由）。那是既有的吸附半径边界，不是落点问题。
#   · **④ 杆「拖钩/错位」的真因（**真回放**才查出来，R143-h2 没治到）**：
#     用户那句「还是可以拖动且错位」→ **真回放**他的录屏 `rec_2026-10-15-09-15-11.json`
#     （原始事件流，1:1 重放；录屏已随项目存 `_recs/r143i_rod_ball_drag.json`）：
#       · 用户全程抓的是**球**（`grab.obj===BALL` **298/522 帧**）—— **压根不走 R143-h2 改的
#         「抓杆」通道**，所以那次修复对他无效（这是本轮第一个关键事实）。
#       · 采样点必须是**真正渲染的那一刻**（`render()` 前）：拖动期的权威摆放与碰撞解算都在
#         `frame()` 内部，帧间（rAF）读到的是「还没被钳回约束」的中间态 ⇒ **假绿假红都可能**。
#       · 【改前】渲染时刻 522 帧里 **172 帧分离 >1px、97 帧 >10px、最大 21.4px**（中位数 0.01）；
#         而 `rodSyncAnchors` 的进出口锚距恒为 170 ⇒ **约束本身是对的，坏的是"这一帧画出来时"**。
#     · **真因**：拖动期的钳位 `conDragConstrain` 只在 `stepMatter` 子步循环里跑；**它之后还有相位
#       会再动宿主** —— 最典型：把球往墙里拖，`collideBodies()` 的接触解算把球顶出去几十 px
#       ⇒ 到 `render()` 时锚距 127.2 ≠ 杆长 170，而杆是刚体、只能按 `_rodL` 画
#       ⇒ **每端差 (170−127.2)/2 = 21.4px** = 用户看到的「错位/脱钩」。
#     · **修法 = 把同一味钳位补在渲染前**（所有物理相位之后、`render()` 之前）：
#       ① `conDragConstrain` 把被拖体钳回约束（位移量精确等于越界量）；
#       ② **顺手把 `mb` 一起写**（它的铁砧分支只写 `B.x/B.y`，不写镜像 ⇒ 会被
#          `stepMatter` 的写回 `B.x=mb.position.x` 冲掉）；
#       ③ 再 `rodResyncRodPose` 刷一次姿态缓存（只摆姿态、不碰速度）。
#       ★只在「**正在拖一个 W 体且它被绳/铰链/杆锚住**」时动手，且钳位**幂等**（满足即不动 ⇒ 完全跟手）；
#         单端锚定（`!oh.B`）本函数直接跳过 ⇒ R143-h2 的「单端仍能绕锚点转」不受影响。
#     · **实测（真回放，渲染时刻）**：**172 帧 >1px / 最大 21.4px → 0 帧 / 最大 0.20~0.29px** ✓
#   · ★**排查过程中被否掉的三个假设**（都实测过、别回头再试）：
#     ① `rodResyncRodPose` 提到渲染前**单独**加：172→162 帧，**没治到本**（因为锚距本身就是错的）；
#     ② 链解 `rodDragPinChain` 的 "弹 seed" 分支缺 Matter 镜像：补上后 172→170，**本探针打桩停掉
#        整条链解后数字仍不变** ⇒ **它不是元凶**；
#     ③ 「杆端落后宿主一帧（渲染读 `mb.position`、锚点读 `B.x`）」：换渲染口径复测仍 0.00 ⇒ 否。
#   · **守卫**：新增 `_verify_r143i.py`（**37 条**：A0~A5 拖动重排 / B0~B5 覆盖确认 / D×5 锚点落点 /
#     **E0~E3 真回放**（E1 钉「确实抓到球」、E2 钉「渲染时刻全窗分离 ≤1px」）/ C1 无异常），
#     已入册 QUICK+CORE。
#   · **全量回归**：`bash _reg_all.sh fast` ⇒ **pass=101 / flaky=0 / fail=0**（2026-10-15，
#     含本轮新增的 E 组真回放；改前后各跑一次，两次都全绿）。
#   · 备份 = `backups/index_20261015_R143i_1d621d98_dragreorder_scncfm.html`（前半：两条新功能 +
#     弹簧落点）、`backups/index_20261015_R143i2_6c66112d_rodrenderclamp.html`（**最终交付版**：
#     再加杆「渲染前补钳位」）。
#     **负对照（L071）**：改前 `backups/index_20261015_R143h2_04822207_roddrag.html` ⇒
#       **A1/A2a~A2f/A3a~A3c/A4 全红**（没有拖动柄）+ **B1a/B1b/B2/B3/B4b/B5b 红**（没有确认弹窗，
#       「覆盖」直接落地 / 点遮罩连面板一起关）+ **D 三档红**（7 / 12.2 / 14 px）
#       + **E2 红（最大 21.39px、160/517 帧 >1px）** ✓
#   · ★★**同时修掉 `_verify_r143h.py` 两处口径问题**：
#     ① **A2 旧判据（de<0.05）随规格变更作废** —— 它把「深塞 75px 不许搬」和「浅到 14.68px 也
#        不许搬」混成一件事，正是用户「没固定到物体上」的直接来源。新口径 = **吸附后落点必须在
#        宿主表面上**（R61 本义），「不改写长度」由「位移 ≤ SPR_PAD」保证。
#     ② **A5 原来是假绿**：旧位形把端点放到宿主外 **30.85px**（远超 SPR_PAD=15）⇒ 产品本来就不该
#        吸，而判据末尾 `or ao["dist"]>=15.0` 又给「本来就不吸」开了绿灯 ⇒ 改前也过。
#        改成**在外部但仍在 SPR_PAD 内（8.0px）** ⇒ 真量到 `距表面 8.00→0.00`。
#     ★负对照：`_verify_r143h.py` 在改前基线上 **A2 红（距表面 14.68→14.68）** ✓
#   · ★★**「探针是瞎的」实例（本轮最大的尺子教训）**：查弹簧时我先写了个动态探针量
#     `|e1 − hostClosestPoint(host, e1)|`，跑 120 帧、宿主速度到 −433px/s，读数**恒为 0.00**
#     ⇒ 差点得出「产品没问题」。换**渲染口径**（`mb.position`，见 `render()` 的 `pos=` 取值）复测
#     仍是 0.00 —— 才排除「端点落后宿主一帧」。**教训：判据必须量产品真正用来画的那个量**，
#     而且要**在不同阶段各量一次**（静止 / 拖动中 / 松手后），单点读数会漏掉动态滞后。
#
# ★★2026-10-15 **R143-j**（用户逐字：「这个存档还是少记了一个，就是**弹簧的固定方向**，没有被
#    正确保存，并且**找一下有没有其他同类问题**」＋「弹簧的虚空吸附还是没有解决，有一个原因就是，
#    把物体靠近弹簧本身就靠近不了，隔着一段距离，**两者的碰撞箱就撞上了**，松手就连上了，
#    就导致了这种虚空吸附」）：
#   · **① 弹簧「固定方向」不进存档 —— 根因是"归错类"，不是"少写一行"**：
#     `SCN_BLK`（通用捕获的黑名单）里明写 `dirLock:1`，注释说它「由建体分支专门处理」——
#     可**还原侧根本没有任何专门通道**（`scnPhys` 的专门通道只有 通用 stt / gnd+belt /
#     fixed+setStatic / `n.pr` / `applyWMul`）⇒ 存档里**零引用**，读档后静默丢失。
#     ⇒ 修法两条一起：① 把它从黑名单里**删掉**（`dirLock` 是 `{mx,my,ux,uy[,auto]}` 的普通对象，
#        `scnPlain` 天然放行 ⇒ 交给通用捕获就够，这也正是"别用白名单、用规则＋通用捕获"的本义）；
#        ★顺带保住了 `auto` 标记 —— 高中模式的**自动**锁（宿主自转不冻）与右键的**手动**锁
#        是两种语义，走"建体时按模式重算"的通道会把手动的悄悄改成 `auto:true`。
#   · **② 「同类问题」= 右键菜单五个动作里另外两个真状态**（我用五个动作逐个过）：
#     「固定方向」与「杆固定角度」（`B._rodAngleLock`）——后者被**下划线前缀规则**挡掉
#     （那个规则是 R143-g 为 `_kS` 立的，`_kS` 是每帧重算的缓存，但 `_rodAngleLock` 是真状态：
#     没有别的东西能派生出它，而 `_rodLK`/`_hinged` 才是它每帧的下游产物）。
#     ⇒ 进 `SCN_KEEP` 白名单（第三个），并在那里写下**分诊规则**：
#       ① 用户能不能主动把它置上/改掉？ ② 产品里有没有另一处能把它推回来？
#       两问都「否」= 真状态（进白名单）；任一是「是」= 缓存/派生量（留在规则外）。
#   · **③ 弹簧「虚空吸附」的后半 —— 用户给的机制对了，但背锅的不是 Matter 镜像板**：
#     `_diag_r143j_cap.py`（只量数）把「碰撞箱的有效挡面」全部换算到**墨迹口径**：
#       · `springMirror` 那块 `max(8,cur)×8` 的静态板法向半厚 **4.00px** < 画出来的线圈半厚
#         （`amp 8 + 线宽 2.4/2` = **9.20px**）⇒ **它比墨迹细，不会"隔空挡人"**（反过来物体能
#         压进线圈 5.2px 才被它碰到 —— 那是另一件事，本轮不碰）；
#       · 真正的幻影是**端帽**：旧值 `SPR_CAP_W=40 / SPR_CAP_T=10` 且判据里端帽**以端点为心**
#         ⇒ 外表面比画出来的端头**多探 5px**、横向比线圈墨迹**宽 10.8px**，而这两块**画面上
#         完全看不见** ⇒ 实测物体**墨迹**离端点还有 **7.325px** 就被挡停、从侧面则是
#         **13.1px**；而松手时 `springTryAnchor` 的 `SPR_PAD=15` 从端点量到宿主**墨迹**（只差 5px）
#         ⇒ 仍然命中 ⇒「隔空粘住」。
#     ⇒ 修法（把「画多粗撞多粗」补到端帽上）：端帽几何**由画出来的线圈导出**，共用一组常量
#       （`SPR_AMP/SPR_LINE/SPR_INK_HW`，`drawSpring` 也改读它们 ⇒ 以后改外观背面自动跟）：
#       半宽 = `SPR_INK_HW`（9.2）、厚度只朝**内**（`SPR_CAP_T=0` ⇒ 挡面与端点齐平）。
#       实测：轴向幻影 5.000 → **0.000px**、横向 13.100 → **2.300px**（这 2.3 是**所有**物体都有的
#       `BND_INK` 外扩，不是弹簧的账）；**像素**量出来的画面白缝 **4px → 1px**。
#   · **④ 守卫扩到 53 条**（`_verify_r143i.py` 新增 F 组 12 条 + G 组 6 条）：
#     F = 存档对象级状态完整性（固定方向逐位保真 / 手动锁不许被塞 auto / 自动锁 auto 保真 /
#         杆固定角度 / 瞬态 `wedit`+`editLock` **负对照**不许进存档 / 推宿主 60px 后方向不变）
#     G = 碰撞箱不许超出画出来的线圈（轴向幻影 / 横向幻影 / 端帽与线圈同源 /
#         ★**canvas 像素**独立来源量线圈半厚 9.00 vs 常量 9.20 / ★**像素**量画面最长白缝 ≤2px）
#     **负对照（L071）**：改前 `backups/index_20261015_R143j_6c66112d_pre-scnlocks.html` ⇒
#       **F2/F4/F5/F7a/F7b/F7c 红**（固定方向 & auto & 杆角度全丢；F7b 无导轨时 `th` 被拽斜
#       **−0.17467 rad**）+ **G2(幻影 4.975)/G3(13.100)/G4(CAP_W 40≠18.4)/G6(白缝 4px) 红**
#       （G5 量的是画面本身、改前改后一致，保持绿 —— 这条正是"尺子没瞎"的证据）✓
#   · **⑤ 两个尺子教训（都是本轮自己踩的，记下来）**：
#     a. **夹具闭包捕获了加载前的旧体 ⇒ 比对的两个值是同一个对象**：存档是「清场 + 重建」，
#        建体时的 `S1/BOX/...` 在 `loadScene` 之后仍指向那批**已死的旧对象** ⇒ `D1` 与 `D2`
#        恒等 ⇒ F2~F5 全部假绿。修法：`snap()` 一律**按 `_nm` 现查活体**，并加一条
#        「四个体都按 `_nm` 找得到」的前提判据。
#     b. **"阈值扫描"写成"每次命中都覆盖"⇒ 阈值被报成扫描下界**（G2/G3 第一版全绿是假的）。
#        阈值 = **最远**还能吃到的那个值 ⇒ 从大到小扫、取**第一次**命中。
#     c. 顺带修掉一个**夹具伪红**：参数不该手写 `B.param.mass`（那只是面板显示值），
#        要走产品自己的写入咽喉 `applyParam(B,PARAM_DEFS.wmass,…)`，否则 `mb.mass` 停在旧值
#        ⇒ 往返 diff 冒出一条假的 `stt.mass 1 → 7.5`。
#   · **回归**：`bash _reg_all.sh fast` —— 同一版跑两次：一次 **pass=101 / flaky=0 / fail=0 / stale=0**，
#     留日志那次 **pass=100 / flaky=1 / fail=0 / stale=0**（日志 `_reg_r143j_fast.log`）。
#     ★flaky = `_verify_r63.py` 的 **B0c 夹具自证**（「A 真的被拖了」位移 > 0.5×鼠标行程）——
#     那一支是**负载敏感**的：留日志那次正赶上回归在跑，量到 149.9px（阈值 150.0）。
#     **5+5 采样对照**（产品 218.5/239.5/239.1/232.2/236.3 vs 改前基线 223.4/231.2/239.0/240.9/221.4）
#     ⇒ 同分布，**不是回归**、也不是本轮的改动引起的。
#     改前快照 `backups/index_20261015_R143j_6c66112d_pre-scnlocks.html`；改后 md5 **`06e8a2e2…`**（未推送）。
#
# ★★2026-10-15 **R143-h**（用户逐字：「为什么现在这个弹簧都无法挂在物体上了，往那边会把物体隔空
#   推开，隔着一段距离就吸附上了，虚空吸附了」＋「一连上弹簧就突然猛冲出去，这点压缩量也没这么大的
#   推力啊」＋「在存档页面每个存档后面加一个覆盖的按钮，就是将现在的覆盖这个存档记录，相当于延续
#   这个的命名」＋「不能同时命名两个相同的存档」）：
#   · ★★★**弹簧根因（实测，不是推的）**：吸附把**端点瞬移到宿主表面** ⇒ **弹簧长度被"吸附"这一步
#     改写** ⇒ 凭空冒出一段弹力 ⇒ ①把物体推开（用户看到的「隔空推开」）②猛冲。物理上还会**正反馈**：
#     一压缩就把物体推开 ⇒ 锚点跟着物体走 ⇒ 压得更狠。
#     实测（`_tmp_probe_anchor_step.py`，场景照抄 `rec_2026-10-15-02-25-14.json` 的 frame 489）：
#       吸附这一步 e1 位移 改前 **14.68px** → 改后 **0.00px**；吸后 +60ms 冲量 vx −64.4 → **−17.9**。
#     ⇒ 改法：端点**在宿主内部**时**只记锚点、不搬端点**（用现成的 `hostInsideInk` 判定，射线/奇偶
#       规则）；端点**在外部**时仍吸到表面（R61 的手感不许回退 —— 那种情况位移天然 ≤SPR_PAD）。
#       ★只对**普通弹簧/轻绳**（`kind==='S'` 且非铰链）生效：铰链有 R105-1「锚点必须落在碰撞面上」
#       （两锚点重合 ⇒ 两碰撞体相切而非互埋），不能松。
#     ★这是**老 bug**：改前基线 R143d / R143-e 同样复现（−1179 / 0→1159 px/s），不是本轮引入。
#     ★**两个入口都要改**（`springTryAnchor` 与 `springTryAnchorByHost`）—— 用户报的那条正是后者
#       （该函数开头的注释就写着「拖物体松手 ⇒ 扫所有弹簧的自由端」）。
#   · **存档两条需求**：① 每行加「**覆盖**」按钮（新增 `scnOverwrite`：用当前场景**原位替换**、
#     **名字沿用原来的**、id 不变、`t` 与 `sig` 更新；配额满时把三个字段**整组回滚**）；
#     ② **保存/重命名拒收同名**（新增 `scnNameTaken`，返回 `err:'dup'`；重命名传 `exceptId`
#     ⇒ 改成**自己原来的名字**不算冲突）；③ **导入自动加后缀**（`名字 (2)`、`名字 (3)`…）——
#     批量操作**不能拒收**，否则等于静默丢数据；★两个来源都要查（库里已有的 + 本批已排进去的）。
#   · **守卫**：新增 `_verify_r143h.py`（**13 条**：A0~A5 吸附 / H0~H9 存档），已入册 QUICK+CORE。
#     **负对照（L071）**：改前 `backups/index_20261015_R143g2_c7357323_handlepivot.html` ⇒
#       **A2**（e1 位移 **14.680px**）/ **H1**（没有「覆盖」按钮）/ **H3**（同名不拒收）/ **H4** 红 ✓
#   · ★★**探针夹具坑（白跑过）**：W 体只在**墨线（轮廓）上**响应 hover（`nearInk`）—— 点矩形
#     **中心空白**抓不到物体（`hover=None`，看起来像"物体不存在"）。必须按在**边框**上
#     （录屏里用户按的 (786.5,555.5) 就是上边框）。
#   · ★★`scnRender` **没有暴露给探针** ⇒ 造完档要再调一次 `window.openScenes()` 才会重渲染
#     （它顺带从 localStorage 重读，反而更贴近真实路径）。
#   · **全量回归**：`bash _reg_all.sh fast` ⇒ **pass=99 / flaky=0 / fail=0**（2026-10-15）。
# ★★2026-10-15 **R143-h2**（用户逐字：「杆不是已经固定在球和地面了吗，不应该往那边拖不动吗，
#   但是拖这个，它为了使它能拖动，而将原本固定的点给拖钩了」）：
#   · **现象（录屏 `rec_2026-10-15-07-50-45.json` 逐帧算出来的）**：墙+杆+球+地面，杆 `anc=[1,1]`。
#       静止 杆端0↔球心 **0.00px** → 拖动中最大 **21.94px** → 松手后 **0.03px**。
#     ⇒ `anc` 全程 `[1,1]`（**锚定并没有被解除**），分开的是**杆端与锚点本身**。
#   · **根因：两处「为了让杆能拖得动」的让路**
#       ① `rodSyncAnchors` 开头 `if(grab.obj===B&&(grab.kind==='body'||grab.kind==='rodlen'))return false;`
#          （R130c 当年**故意**让路，原注释自述「实测：杆被拽回锚点、拖不动」）
#       ② `rodIntegrate` 里 `if(grab.kind==='body'&&grab.obj===B)return false;` —— 连锚点投影一起跳过
#     ⇒ 抓杆身时**锚点投影被整步跳过** ⇒ 杆完全归指针、锚定端不再被拉回。
#   · **修法**：抓杆身时**不再让路**（锚点投影照跑）⇒ 两端都锚定 = **整体拖不动**（正是用户期望），
#     只锚一端 = 仍能绕那一端转。★只保留 `rodlen`（长度手柄）的让路 —— 那一步改的是 `len`，
#     与「把端点拉回锚点」直接冲突。
#   · **实测**（`_tmp_probe_roddrag.py`）：拖动中最大分离 **25.85 → 0.06px**，球位置不变（拖不动）。
#   · **守卫**：新增 `_verify_r143h2.py`（**7 条**：R1/R2 前提、R3 拖动中不分离、R4 两端锚定整体
#     拖不动、R5 松手仍贴上、R6 单端仍能绕锚点转、R7 无异常），已入册 QUICK+CORE。
#     **负对照（L071）**：改前 `backups/index_20261015_R143h_2ac466df_springanchor_scnover.html`
#       ⇒ **R3 红（25.85px）** ✓
#     ★R6 阈值取 5px 有据：单端锚定的「固有滞后」基线实测 改前 1.62 / 改后 3.07 ⇒ 量级本在 1~3px；
#       而 R6 守的语义是「单端仍能转」（分离量的主判据是 R3）。
#   · ★★★**已知 flaky（与本轮无关，已实测）**：`_probe_r105.py` → `_diag_r105b.py` 的 **B3**
#     （「停顿期杆端仍贴住锚点」，判 `stillMean < 1.0`）现在会红。**关键证据**：改前基线
#     `2ac466df` 跑同一探针**同样红**（全窗 max 33.40 / mean **4.17**，与本轮改后的
#     33.40 / **3.58** 同值，改后 mean 反而更小）；而**上一轮全量回归里同一份产品它 PASS**
#     ⇒ 判为**时序敏感**，不是本轮引入。连跑 3 次 `_diag_r105b.py`：max = 29.07 / 17.79 / 17.79
#     （每次不同）⇒ 佐证。
#   · ★★**探针夹具三坑（都白跑过）**：① 地面线是 `groundY=round(H*0.8)`（**随视口变**），
#     夹具写死 601 会让方块悬空掉下去、还能从竖墙下缘溜过去；② 弹簧是 **XPBD 位置约束** ——
#     `Body.setPosition` 造初条件无效（一帧就被投回自然长度，实测 800→617），必须**真鼠标拖**；
#     ③ 「逐点对拍轨迹」对**松手时刻差一帧**极度敏感（相位差 ⇒ 立刻分叉），
#     **周期**才是相位无关的可观测量。
#   · **负对照（L071）**：`backups/index_20261015_R143e_6dcc4d1d_allshapes.html`（改前）⇒ S28/S29 red。
# ★★2026-10-15 **R143-e**（用户逐字：「现在开始修复bug1791344698852，方式为，在圆的参数里面增加
#   编辑半径大小的控制项，是一个像运动轨迹的那个开启按钮一样的按钮，打开后进入调试模式
#   （下面出现半径大小输入框，并且此时圆固定住，鼠标放到圆边缘处显示那个拉动改变半径大小的按钮）」
#   + 其余 6 种形状各自口径；**尺寸参数统一用国际单位制**）：
#   · ★★**bug 根因（实测定位）**：圆的几何是**两套** —— `B.pts`（32 点，只服务渲染/命中）与
#     物理体（`buildMatterBody` 另建的 `polygon(CIRCLE_SIDES)` 实心圆盘，半径 `B.rad+BND_INK`）。
#     源码注释原话「三者各说各话」⇒ 只改 pts 就是「看着变大了、碰撞还是旧尺寸」= 用户说的
#     「圆无法改变大小 / 连接后物理碰撞错乱」。
#   · 修法 = 公共出口 **`wSetRadius(B,r)`**：改 `B.rad`+`B.pts`+`hw/hh` → `rebuildWBody(B,B.th)`
#     （后者是既有唯一咽喉，会照新 `B.rad` 重建实心圆盘）⇒ 两条几何一起动。
#   · UI = **独立区块** `renderSizePanel()`（仿 `renderTrailPanel`；源码自己写明「刻意不挂进
#     `PARAM_DEFS`/`applyParam`/`paramV`，那是物理参数通道」）+ `.tsw` 胶囊开关 + SI 输入框。
#     开关态 `B.wedit`：出现输入框 / 物体固定 / 允许悬停出手柄。固定走 **`B.editLock`**
#     （`rebuildWBody` 按 `wasFixed||B.editLock` 兜静态 —— 拖动中每帧都重建，没有它第一帧就掉）。
#   · 手柄 `.wres`（18px 圆点、金描边）+ `updateWRes()` + `grab.kind='wres'`。
#   · ★★**看图才发现一个副作用（12 条判据当时全绿）**：打开编辑 ⇒ 体变 static ⇒
#     `trailFrozen()` 判「固定体永远没轨迹」⇒「运动轨迹」**整行消失**。可那是系统的**临时**固定
#     ⇒ 修 `trailFrozen`：`if(ent.wedit&&!ent._wWasFixed)return false;`（只在原本没固定过时放行）
#     ⇒ 补判据 **E10**。
#   · **守卫 `_verify_r143e_sizeedit.py`（**49 条**，已入册 QUICK+CORE）**：核心是 **E5/E6 量
#     「物理体顶点外接半径」**（★只量 `B.rad` 的话「只改 pts」的旧实现也能全绿 = 尺子空转）。
#     **负对照（L071）**：`backups/index_20261015_R143d_pre-shapedit.html` ⇒ **0 OK 全红** ✓
#   · 验证（**第一轮·仅圆**的记录）：`_syntax.py` OK ｜ 守卫 12/12 ｜ 负对照 0 OK ｜
#     `fast` **pass=97 / flaky=0 / fail=0**。
#   · ★★**同日续做其余 6 种形状**（用户：「继续做其他的图形」→「一起做完再向我报告」）——
#     **7 种形状全部完成**（圆/矩形/三角/圆环/弧/凹槽/半凹槽），守卫 **12 → 49 条**：
#     矩形 E13/E14（宽高两框 + 拖右边只改宽）｜三角 E15/E16（三角框按比例缩放 + 拖顶点近 90°
#     吸附到 90°，Thales 投影）｜圆环 E17/E18（内外半径两框 + 分别拖内外圈；壁厚从全局常量
#     `BND_INK` 变成**每体可调** `B.bndInk` ⇒ `bndSegs` 与描边宽度都走它）｜
#     弧 E19/E20（角度/弧长两框，几何出口**复用既有 `arcResample`**，不另造一套）｜
#     凹槽·半凹槽 E21~E23。
#   · ★★**凹槽/半凹槽（用户口径：「这两个**没有参数调节框**」+「和画图时一样，拖动一个角的点时，
#     固定住对角的点来调节大小」）**：只有**包围盒的角手柄**，拖动 = 以**对角为不动点**的
#     **轴向仿射缩放**。★为什么不用「按新包围盒重新生成规范形」：规范形的开口朝向由画图时的
#     宽高比反推（`wide = wT>=hT` 决定用四个等距变换里的哪一个）⇒ 用户一旦把包围盒拖成另一个
#     宽高比，**开口方向会突然翻转 90°**；仿射与宽高比无关 ⇒ 开口/平台宽度/弧的占比全部照
#     「你拖出来的形状」走。★代价 = 正圆弧被拉成**椭圆弧** ⇒ `arcs[]` 从 `r` 扩成 **`rx/ry`**，
#     `traceWPath` 认这一对走 `c.ellipse`（★参数角必须按各轴半径归一 `atan2(dy/ry,dx/rx)`；
#     走向判据不用改 —— 轴对齐椭圆的叉积恒等于 `rx·ry·sin(Δt)`，与圆同形）。
#     判据 E23 用**假 canvas 直接调 `traceWPath`** 记录它走 `arc` 还是 `ellipse`（比截原型稳）。
#     ★★角手柄的**可达性**：半凹槽包围盒的右上角就是那条四分之一弧的**圆心**（不在墨线上），
#     只认 `nearInk` 的话手柄画得出来、点不中 ⇒ 照弧端点手柄的先例在 `hoverW` 里补一条同型判定
#     （**判据函数与 `updateWRes` 共用 `wTubCornerNear`**，两处各算一遍迟早漂移）。
#   · ★★★**E24 —— 本轮最贵的一条：判据全绿 ≠ 没问题，尺子只在 `th=0` 下测就是瞎的。**
#     `trough/tub/ring` 走 `segCompound`（`bndSegs`→`bndPts` **按 `B.th` 旋转**取世界顶点），
#     而 `buildMatterBody` 末尾还会 `setAngle(mb, prevTh)` 再转一次 ⇒ 调用方不把 `B.th` 归零，
#     物理体就被**转两遍**。★实测（`_tmp_probe_tubrot.py`，把体拧到 40° 再改尺寸）：
#       物理顶点到渲染中线的最大间隙 **3.29px（正常）→ 177.78px（凹槽）/ 203.60px（半凹槽）**
#       —— 就是「拖完角，碰撞体整个歪到别处去」。圆/矩形/三角**不受影响**（`fromVertices`/
#       `polygon` 建体时不读 `B.th`）⇒ 只在凹槽/半凹槽/环/弧上暴露。
#     ★★**环是圆的 ⇒ 量位置量不出来**（实测 part 中心只有 0.09px 偏差）—— 必须量 **part 的朝向**：
#       实测差 **+40.00°**（正好等于拧的角度）。E24 就是这条（`mb.parts[i+1].angle` vs `bndSegs[i].th`）。
#     ⇒ `wSetTubCorner` 与 **`wSetRing`** 都改成「`B.th=0` → `rebuildWBody(B, 真th)`」（照 `arcResample`）。
#     **负对照**：`_tmp_mut_tub_noth0.html`（退回旧写法）⇒ E24 **三条全红**（40.00°），
#       E21/E22/E23 **全绿** —— 正好证明「只在 th=0 下测」的尺子是瞎的。
#   · ★★**两条「以为必需、实测是死代码」的块（别再写回去）**：
#     ① 「重建后把定点扳回」：实测定点漂移与物理↔渲染间隙**有/无它都是 0.000**
#        （`_tmp_probe_tubsnap.py`）⇒ 死代码，**已删**；
#     ② 「质心搬家」：删掉后同样是 0.000（`buildMatterBody` 的「原点重定位」已等价补偿），
#        保留只为让 `wRefitBox` 在重定位**之前**量到正确的原点。★注释已按实测口径改写。
#   · **负对照（E21 的牙）**：`_tmp_mut_tub_center.html`（把仿射不动点从「对角」换成「包围盒
#     中心」= 最 naive 的绕中心缩放）⇒ 实测定点漂 **(−120.00, −79.85)**（凹槽）/
#     **(−120.00, −79.75)**（半凹槽）—— 正好等于拖拽量，E21/E21c 当场红。
#   · ★★**用户实测后同日两个修复**（守卫 12 → **17 条**）：
#     ① 「打开尺寸调节后再右键圆，参数面板不出来」（**我引入的**）—— 手柄是 `cv` 的**兄弟节点**
#        ⇒ 落在 `.wres` 上的右键**不冒泡到画布** ⇒ 菜单不弹。★**只加 pointerdown 左键守卫修不掉**
#        （事件压根没到画布；实测往 `#wres` 派发 contextmenu ⇒ 菜单不开、往 `#cv` 派发 ⇒ 开）。
#        正解 = **转发**给 `cv`；★**这是手柄这一族的共性缺陷**（弧端点/杆长/场域/旋转手柄全都没有）
#        ⇒ 一次补齐。判据 E11/E11a/E11b（用**合成** contextmenu —— 真鼠标测不到这条路）。
#     ② 「固定后拖动还按力矩旋转」⇒ 要求「固定后拖动保持角度」—— `stepMatter` 的自动旋转判据
#        `… && !G.fixed && …` **看不见「编辑态的固定」**（`wEnterEdit` 只设 static、不动 `B.fixed`）
#        ⇒ 判据补 `!G.editLock` + `pointermove` 补一句显式 `setAngle` 加固。
#        ★负对照（E12 的牙）：去掉 `&&!G.editLock` ⇒ rect/tri 拖后 th 变 **−1.1993 / −0.6651**。
#     ★探针踩的两个夹具坑：**W 体只在墨线上可抓**（拿质心去按 ⇒ 拖不动、位移恒 0）；
#       **测编辑态必须先清 `B.fixed` 做隔离**（否则分不清是谁在起作用）。
#   · ★★**第 25 条判据 E25（存档往返）**：`scnState` 是**通用捕获 + 黑名单**（`SCN_BLK`，
#     设计口径「新字段自动被保存」）⇒ `wedit`/`editLock`/`_wWasFixed` 默认会进存档
#     ⇒ 读回来「还在编辑中」+ 重建把物体钉死 ⇒ 三个键加进黑名单。
#     ★反向也守住：`B.bndInk`（环壁厚）与 `B.arcs`（含 `rx/ry`）是**几何**，实测往返逐位一致。
#     **负对照**：`_tmp_mut_scn_noblk.html` ⇒ E25a 红 ✓
#   · **本轮最终验证**：`_syntax.py` OK ｜ 守卫 **51/51** ｜ 负对照（改前基线）**0 OK 全红** ✓
#     ｜ 四个变异体各打红对应判据 ✓ ｜ `bash _reg_all.sh fast` ⇒
#     **pass=96 / flaky=1 / fail=0**（96+1=97；flaky 那条 `_probe_r103.py` 在 R143b 那轮
#     就是同一条「timing-sensitive, NOT a regression」⇒ **不是本轮引入**）。
#   · ★★**第二次流程违规（同型）**：又在回归跑着时改了产品（`SCN_BLK`）⇒ 整轮作废重跑。
#     ★且**第一次 kill 没杀干净**：`TaskStop` 只杀主 bash，下游 **`xargs -P 3` 调度器**还活着、
#     每 ~10s 又拉起一批 worker。**正解 = 顺 `ps -W` 父子关系先杀 xargs**
#     （★`taskkill //PID <MSYS PID>` 找不到进程，必须用 `ps -W` 第 4 列的 **Windows PID**）。
# ★★2026-10-14（第三轮）**R143-c**（用户逐字：「把那些修复列表里面，已修复的项目，备注里关于最开始
#   机检的说明都删掉」）：
#   · **范围 = 32 条「已修复」里的 28 条**（执行前实测：22 条去前缀留结论 / 6 条变空串 /
#     4 条本来没有机检字样 ⇒ 一字不动）；「待修复」89 / 「待提交」4 一律不动。
#   · 分布不变，但 **空备注 30 → 36**、**机检档位 40/40/8 → 26/29/5**（检出 −14 / 未检出 −11 /
#     无画面 −3 = 28 ✓）。★「档位掉下来」是规格变更的**可量证据**。
#   · **四处同改**：`ROWS` → `_bugfix_list.js.txt` → 产品内联 → **守卫**（30 条不变；U6b/U6c/U9
#     期望值改 + **新增反向从句**「已修复行不许带 `机检:`」）→ **变异体**（新增 `u6c4`，
#     判据键 **17 → 18**）→ `_tmp_live_check.py`（**新增判据 L**，★兼作**换代判据**：旧版 28 ⇒ 新版 0）。
#   · ★★**两个「按行/按段替换」的坑（现场踩的）**：① **同族条目备注可逐字相同**（R133f 那 3 条
#     一模一样）⇒ 全文唯一性假说不成立，必须限定到「该 id → 下一条目」的窗口；② **长备注在源码里
#     被拆成多段字符串**（Python 隐式拼接，实测 `1791279286977` 跨 **4 行**）⇒ 整段字面量必然找不到，
#     正解是在窗口内只删 **`"机检:` 前缀**（有 `｜` 留其后，无 `｜` 则两引号贴住 = 空串）。
#   · ★★**「改基线 ⇒ 回头查牙的锚点」第六次兑现**：R143-b 刚保留的「档位前缀」被本轮删掉 ⇒
#     **变异⑤ / ⑥ / ⑧ 的锚点全部失配、变异⑮ 的动作失去载体**。改法：⑤⑥⑧ 一律「**只退回状态、
#     备注原样**」（归因反而更干净）、⑮ 改成「**把前缀加回去**」当新反向断言的攻击者。
#     ★没有这一步，变异体会 `assert` 失配**直接炸**，而人容易误读成「产品红了」。
# ★★2026-10-14（第三轮追加）**R143-d**（用户逐字：「还有这里这种的，不要搞这么长段话，就直接已修复就行，
#   我没特意说备注的不要自己搞一大段备注」—— 附截图指 `R138/R137 已修复：…` 那种长段话）：
#   · **清空我自写的 17 条修复结论**（R132-11×8 / R133f×4 / R135 / R137 / R138×2 / `正常运动状态`）；
#     **保留用户点名给过原文的 9 条**（7 条「新版本复现过程中未发现有异常，可能在版本更新中已被修复」+
#     2 条历史「2.0版本已修复，需刷新网页加载新资源」）⇒ 已修复 32 = **23 空 + 7 + 2**。
#   · **空备注 36 → 53**；档位三项**不变**（17 条早已不带 `机检:`）。
#   · **四处同改**：`ROWS` → `js.txt` → 产品内联 → **守卫 30 → 31 条**（新增 **U17**「已修复行备注
#     只允许空或用户点名的两条原文」）→ **变异体 18 → 19 个判据键**（新增 `u17`）→
#     `_tmp_live_check.py`（判据 F/G/I 三处「备注含 `R133f`/`R135`/`R138`」**全改成「备注 == 空」**）。
#   · ★★**第七次兑现**：`B2_FIX_TAG` 值清空后，`all(B2_FIX_TAG[x[0]] in x[4] …)` 变成 **`"" in x[4]` 恒真**
#     ⇒ **空转的尺子**（判据还在、什么都不判）⇒ **必须删**、职责交 U17。
#     ★变异⑤⑥⑧ 的锚点**第二次改**（目标备注这次真空）⇒ 同样「只退回状态」。
# ★★2026-10-14（第二轮）**R143-b**（用户逐字：「bug1791043250702，状态修改为已修复，备注，新版本复现
#   过程中未发现有异常，可能在版本更新中已被修复 / 把左上角设置和保存按钮互换一下位置 / …（共 15 条）/
#   把 bug 回收站里的记录同步清除 / 然后提交上去」）：
#   · ① **工具行「设置」「保存」互换位置** ⇒ `… device, save, settings, fullscreen`。
#     ★★**连锁（改 UI ⇒ 回头查尺子）**：`_verify_r143_scenes.py` 的 **S1a 判据必须翻面** ——
#       原来钉「保存紧跟设置**右**边」，现钉「保存紧跟设置**左**边」（`indexOf(st)===indexOf(sv)+1`
#       ∧ `st.left >= sv.right − 1`）。**翻转而不是删除**：删掉等于「换位置」再无人守。
#     ★线上尺子也补了一条：`_tmp_live_check.py` 新增**判据 K**（工具行 DOM 序 + 水平关系）。
#   · ② **清单 15 条改状态**（13 → 已修复 / 2 → 待提交）⇒ 分布 **未判定 0 / 待修复 89 /
#     已修复 32 / 待提交 4**（总数仍 125；机检档位 **40/40/8 一个没动**；空备注 32 → **30**）。
#     · 备注一律**追加式**（`机检:<档位>｜<用户原话>`）⇒ 档位前缀仍在行首、计数不变；
#       只有 2 条**原备注是空串**的（第一批 `1791043250702` / `1791127892592`）直接写结论。
#     · 守卫 **27 → 30 条**：新增 **U6c2**（第三批已修复行的备注：5 条带结论用 `in` +
#       6 条逐字未动用 `==`）/ **U6c3**（2 条待提交行备注 `==`）/ **U8f**（第一批那 2 条）；
#       **U6c / U7 / U9** 期望值同步。
#       ★**为什么把原 U6c 拆成 U6c + U6c2 + U6c3**：每组备注**各有专属攻击者** ⇒ 红线可精确归因
#       （与 R140 拆 U16a/U16b 同一条道理 —— 捆成一条则「只打一个从句也全红，归因就糊了」）。
#     · 变异体新增 **⑮⑯⑰**（三者都**只改备注、不动任何计数** ⇒ 只红对应那一把）：
#       ⑮ 改 `1791306247429` 备注 ⇒ U6c2；⑯ 改 `1791295184655` 备注 ⇒ U6c3；
#       ⑰ 截短 `1791043250702` 结论 ⇒ U8f。实测真产品 **17/17** 绿 ∧ 变异体 **17/17** 红。
#   · ③ **后端 KV 回收站清掉「本次处理过的 15 条」**（用户拍板口径 —— ★我按「不可逆操作先确认」的
#     纪律就三义问过用户：只清已修复 / **清本次 15 条** / 清空 120 条 ⇒ 他选**清本次 15 条**）。
#     · 删前取证：15/15 本地归档 `json.loads` 成功 ∧ `rec.frames` > 0（合计 **30.30 MB**），
#       且「本地字节 ↔ 后端 `metadata.b`（**UTF-16 码元数**）」逐条同式对得上 ⇒ 归档 ≡ 远端原文。
#     · 删后重拉对账：残留 **0** / 误伤 **0** / 其间新增 **1 条**（`1791983308694`，21:08 新提交）
#       ⇒ 120 − 15 + 1 = **106**。
#     ★★**尺子坑（本轮踩了一个）**：首版对账把「误伤」定义成 `删后 ∩ ¬(删前 − 目标)` ⇒
#       把**删除与重拉之间新提交进来的条目**误判成「本不该动的条目消失」（现场差值 14 而非 15 = 假红）。
#       正解是**三分解**：`删前−目标−删后 = 误伤`（须空）｜`目标∩删后 = 残留`（须空）｜
#       `删后−删前 = 新增`（允许，逐条报出）；恒等式 `删前−删后 = |目标| − |新增|`。
#   · ★★本轮最贵的一条教训：**批次归属只能按 ROWS 实际索引量，不能按 `_gen_bugfix.py` 的源码行号猜**
#     —— 我按行号（327 / 358）把那 2 条第一批的判成了第二批，被 U6b 当场打红
#     （「与期望差集=['1791127892592']」）；实测量出来是 **88 / 119**。
#   · ★产品 md5（已推送 `1c055a3`） = `270d1739ec57d8b1a26e638a4d044237`。
#     ★★**记一条自己的笔误**：commit `1c055a3` 的信息里写的是「真产品 18/18 绿 ∧ 变异体 18/18 红」，
#       那是**误报** —— 从实跑输出（`_tmp_mut_after.log`）数出来判据键是 **17 个**，全绿 / 全红。
#       **写 commit message 的数字必须从输出里抄，不能凭印象凑**（与「先量后改」同源）。
#   · 验证：`_syntax.py` OK ｜ 守卫 **30/0** ｜ 变异体真产品 17 绿 ∧ 变异体 17 红 ｜
#     `_verify_r143_scenes.py` **53/53** ｜ `fast` **pass=96 / flaky=0 / fail=0 / stale=0** ｜
#     线上 `LIVE_IS_R133_SERIES: True`（含判据 K）。
# ★★2026-10-14 **R143 入册**（用户逐字：「在左上角的设置按钮右边增加一个保存的按钮，点击后打开存档界面，
#   里面分别可以保存当前界面，加载以前保存的界面，导出数据，导入数据，保存的界面可以命名，以前保存的
#   也可以重命名，你看怎么排版美观简洁 / 在右上角有一个问号的解释，"保存后仅保存在当前浏览器，切换
#   浏览器请导出数据" / 每次导出数据可以选择导出哪几个，也可以全选，导入数据会自动识别相同模板，避免
#   重复，删除时也可以多选或者全选删除」）：
#   · 守卫 **`_verify_r143_scenes.py`**（**53 条断言** S1~S23，实测 ≈115s，输出 `R143SCENES_ALL_OK`）——
#     ★★**用户第二轮反馈（2026-10-14 当天）把三条判据级缺口逼出来了**（全量审计见 OPS §A3）：
#       `S14a/S14b` **组合体**（`kind:null` 那一整类，第一版被静默跳过）/ `S15` **速度与角速度**
#       （用户：「用 `t` 暂停了时间，这时候保存很多就会没有保存上」）/ `S16a/S16b` **过渡态**
#       （黑洞召唤一半 `bh`、mc² 爆炸一半 `infl/mc2/blastT/explodeStage`）/ `S17` **全局粒子** /
#       `S18` **一个都不能少**（体数+字母数与存前完全相同）。
#     全部走**真鼠标/真键盘**：S1 按钮在「设置」**紧邻右边** + 点击开面板 / S2 走真 UI 保存 / S3 `?`
#     展开的说明**逐字等于用户原话** / S4 行内重命名（Enter 提交）/ S5 **加载逐项还原** / S6 多选+全选 /
#     S7 导出只带勾选的 / S8 导入**按内容签名去重**（加 1 跳 3，含同批内互相重复）/ S9 删除**二次确认**
#     （第一次只上膛、条数不变）/ S10 整页 reload 后仍在 / S11 无 pageerror。
#   · ★★**负对照（L071）**：`backups/index_20261014_R143_pre_scenes.html` ⇒ 从 S1 起全红
#     （改前既没有按钮也没有 `__scn`）⇒ 尺子不是恒真。
#   · 依赖面（存档还原用到、改这些符号前先看本守卫）：`recSnap(true)`（**唯一序列化真源**）、
#     `mkBoundary/makeRod/makeSpring/makeRope/makeHinge/spawnField/GD/freeLetter/refreshSpringGeom/
#      clearAll/ensureMatter/initWorld/GD`、以及 `slot()` 只用 `sx/sy` 这条口径。
#   · ★★三条**判据级教训**（都实测踩过，别重犯）：
#     ① **弹簧 / 轻绳不在 `bs` 里**（`recSnap` 把无 Matter 镜像的 S 体统一收进 `sp`，只有铰链进 `bs`）
#        ⇒ 遍历必须取 **bs ∪ sp 的并集**，否则弹簧/绳**整类静默消失**（实测 6 体只还原 4 体）。
#        ★`_repro_loader.js` 的 `buildFrame` 只遍历 `bs` —— 那是视频管线的既有缺口，**别照抄**。
#     ② **`sp` 记录里没有 `k` 字段** ⇒ 用 `n.k==='S'` 判弹簧**永不成立**，会掉进"场源"分支建出空体。
#        正解：**有 `sp` 记录就直接 `scnMkLink`**（它先判 `hg` ⇒ 铰链也对）。
#     ③ **`refresh(B)` 绝不许落在 W 体上**（`layoutField` 的 else 分支用恒为 null 的 `B.fg` 炸掉，
#        并留下 `glyphs=[null]` 每帧连环报错）；字形摆位一律**只写 `sx/sy`、不调任何排版函数**
#        —— 与产品自己的 `promoteFreeLetter` 同一手法（`slot()` 只吃 `sx/sy`）。
#   · ★★★**R143 第三轮（用户：「全量检查一下，到底还有哪些是没有正确保存的」）—— 三条根因级教训**：
#     ① **不能靠白名单想字段**：第一版逐字段列白名单，审计一量就漏了一长串（`bh`/`infl`/`mc2`/
#        `blastT`/`explodeStage`/`family`/`wob`/`trailOn`/`_bph`…）。⇒ 改成**通用状态捕获**
#        （`SCN_BLK` 黑名单 + `scnPlain` 判定 JSON 安全），**将来新加的字段自动被保存**。
#     ② ★★★**捕获必须是"快照副本"，不能是活引用**：`bh` 是对象，第一版直接把**同一个对象**
#        塞进存档；场景一销毁，产品就地把它改成 `dead:true`（"黑洞被移除"），于是
#        **存档里的数据被悄悄改了**。两个后果一起爆：读回来 `bh.dead` 错（S16a 红）＋
#        **`scnSig` 重算对不上**（"相同模板"去重失效，S8 红）。⇒ `scnState` 一律 `JSON` 深拷贝。
#     ③ ★★★**"语法通过"不等于"能跑"**：我在注释里写了「加粗标记紧贴斜杠」，**三连字符把块注释
#        提前闭合**，后面的中文当场变成代码。而 `形状/公式/参数` **恰好是合法的除法表达式**
#        （双星号还是幂运算符）⇒ `new Function` 照样通过，症状是运行时
#        `ReferenceError: 形状 is not defined`、`window.__scn` 直接不存在（**所有存档判据一起假死**）。
#        ⇒ 给 `_syntax.py` 加了**静态规则**（源码里不许出现该三连字符），并做了阳性对照。
#     ④ 顺带：`_syntax.py` 的静态规则**自己**有牙 —— 注入该三连字符 ⇒ 规则红。
#     ⑤ 本次还修了两处"唯一真源漏用"：`scnMkLink`（弹簧/绳/铰链）与 `scnMkField`（场源）
#        都忘了调 `scnPhys` ⇒ 它们的速度/状态整类不还原。审计的按键 diff 一眼看出。
#   · ★**另修一个真 bug**：行内改名的 `blur` 与「确定」点击会**同时**提交、两条路径各写一次
#     `innerHTML` 互踩（报 `The node to be removed is no longer a child…`）⇒ 闭包 `done` 一次性闸门
#     + blur 提交 `setTimeout(…,0)` 延后。**它是被 S11「无 pageerror」抓出来的。**
#   · ★★**2026-10-14 用户实测反馈三件事 → 全部修好并固化成常驻判据（S12/S13）**：
#     ① 「问号按钮的样式和触发不是这样的，你参考设置里面的那个」⇒ 弃掉自造的 `.scnq`（圆角方钮 +
#        内联说明行），改用设置面板**同一套**：`.qbtn`（正圆）+ 共享气泡 `#qpop` + `bindQBtn()`
#        （桌面 hover / 触屏 click，文案登记在 `QPOP_TEXT.scnhelpq`）。
#        ★连带发现并修：`#qpop` 的 `z-index` 18 只够压住 `#smenu`(16)，而**存档面板用的是 `.bbox`(20)**
#        ⇒ 气泡被面板盖住一截（截图里「保存」两字被吃掉）⇒ 提到 **21**。
#     ② 「保存再加载后，那个地面器件变成了一个方块，而且原有的固定效果也没了」
#        ⇒ 三个独立缺口，**全是 `recSnap` 没记、而还原侧也没补**的字段：
#        · `B.gnd`（地面/墙面**器件身份**，`makeGround` 设的）—— 丢了就退回"普通木板"。
#          产品自己在 `copyBody` 里踩过**两次**（R110 地面 / R132-11 传送带），配方就在那儿。
#        · `B.belt` + `B.conv`（传送带身份与带速）—— 同一族，丢了画成光板方框（「神秘方框」）。
#        · **`fixed` 只写 `B.fixed` 是没用的** —— 真正让它不动的是 Matter 的 `isStatic`；
#          `makeGround`/`makeBelt`/`copyBody` 三处都是「`fixed=true` + `setStatic(mb,true)`」配套写。
#        ★**判据 S12a/S12b/S12c** 分别钉「还是地面 / 还是传送带 / 真的还是 static」。
#     ③ 「加载后会把保存的字符在界面左上角也复制堆积了一份」
#        ⇒ 场源体（`spawnField` 建体时**自带**一个 `E`/`q` 字形）被我**又造了一个**、并用
#        `B.glyphs=list` 整体替换 ⇒ 原字形**当场成孤儿**：仍在 DOM、但已不在任何 `B.glyphs` 里
#        ⇒ `syncGlyphs` 永不再摆它 ⇒ 停在 `.char` 的 CSS 默认位置 **(0,0)**（正是用户说的左上角堆积）。
#        ⇒ 判据：**该体已有非空 `glyphs` 就跳过字形重建**。**判据 S13** 数「画布上停在 (0,0) 的 `.char`」。
#     ④ 用户另问「参数这些有没有同步保存」⇒ 逐字段量过，**发现两处新缺口**：
#        · **`B.mMul`（质量倍率）根本没还原** —— 它是场力加速度的分母，漏了加载后受力就不对。
#        · **μ 用错了字段**：`recSnap` 的 `mu` 是 `wEffMu`（**有效值**），而产品对「调过 μ」与
#          「没调过」走**两条不同物理路径**（调过的走自算库仑摩擦、`mb.friction` 被清零）
#          ⇒ 照有效值写回会把"没调过"的体改成自算路径。正解＝用**原始值** `muf`
#          （`recSnap` 的 full 分支只在 `B.wFrict!=null` 时记它），写完还要 `applyWFrict(B)`
#          把路径接上（`makeBelt` 的配方；不调则带子的 `mb.friction` 留在默认 1）。
#        ★**判据 S12d/S12e** 钉「参数+质量倍率逐项相等」「没调过 μ 的体加载后仍是 null」。
#     ★★这一轮最贵的教训：**同一段逻辑在两处各写了一遍** —— `scnAlignTo`（W 体）与 `scnMkRod`（杆）
#       各有一份 μ/e 赋值，我只修了前者 ⇒ 杆加载后 `wFrict` 从 `null` 变 0.08（S12e 当场打红）。
#       ⇒ 现在抽成**唯一真源 `scnPhys(B,n)`**，两条建体路径都调它。**同口径两处各写，必漏一处。**
#   · ★★★**R143 第四轮（同日，"全量检查"的收口）—— 全局量也得进存档**：
#     用户第三轮要的是「全量检查一下，到底还有哪些是没有正确保存的」。物体字段被通用捕获兜住了，
#     但**不在物体身上的全局量**还漏一个。★量法很便宜：`recSnap()` 的返回体里**本来就有** `f.g`（`GRAV`）
#     与 `f.mode`（`PHYS_MODE`），而 `scnFrame` 只取了 `bs`/`sp`/`fl` ——
#     **把 `recSnap` 已经算好的量丢掉**是最容易被漏的一类。
#     · **真缺口只有 `GRAV`**：`g` 字符的「重力」参数改的就是**全局** `GRAV`（`applyParam` 的
#       `key==='grav'` 分支，R71⑬ 注释写明「不再写进本体的 `B.grav`」），而**面板显示值读的是
#       `B.param.grav`**（`paramV` 兜底）⇒ 只还原后者 = **「面板显示 5200、世界跑的是 2600」自相矛盾**。
#     · 修法两处成对：`scnFrame` 末尾 `if(f.g!=null)out.g=f.g;`（`scnSig` 连带更新去重口径）+
#       `scnBuild` 末尾 `GRAV=+frame.g`。★**只写 `GRAV`**：Matter 的重力在 `stepMatter` 里**每帧**
#       由 `MW.engine.gravity.y=GRAV/1000;` 同步，在这里再写一遍就是"同口径两处各写"。
#       ★`frame.g==null` ⇒ 整块跳过 ⇒ **老存档不会被清零**。
#     · **刻意不存 `TIME_SCALE`（Δt）**：它是**播放控制**不是场景内容，存进去会让"暂停时刻保存的场景"
#       加载后像卡死；用户要的是物体状态别丢（速度/角速度已在 `bvx/bvy/bom`）。★产品判断，非技术限制。
#     · **判据 S19a~d**：S19a 前置（存前 = 夹具改过的 5200）｜**S19b 改脏臂**（存完立刻把 `GRAV` 改成
#       1234 —— 没它 S19c 会**空转**）｜S19c 加载后回到存档值｜S19d `g` 控件面板值 == 全局重力。
#       ★★**第一版夹具造错了**：`BODY()+GB.glyphs=[gg]+refresh(GB)` 里的 `refresh` 把 `glyphs` 清空
#       ⇒ 该体在存档里没有字形、加载时静默丢一件 ⇒ S14a/S15/S16b/S18 **一起红**。
#       ⇒ 改成给已有的 `B1` 再挂一个 `g` 字形（其面板就出「重力」行）+ `applyParam(B1,PARAM_DEFS.grav,…)`
#       —— **夹具造体要走产品真实路径，别自己拼一半。**
#     · **牙 `_mut_r143_globgrav.py`**：两个锚点一起拿掉 ⇒ **S19c/S19d 红**
#       （`S5b` 因快照含 `grav`/`gctl` 会**同因**一起红，属预期、非归因污染）
#       ⇒ 实测 `MUT_R143_GLOBGRAV_ALL_OK: True`。
#     · 验证：`_verify_r143_scenes.py` **39/39** ｜ `bash _reg_all.sh fast` **pass=95 / flaky=1 / fail=0**。
#     · 改前快照 `backups/index_20261014_R143_pre_globgrav.html` ⇒ 产品 md5 `e29e83a3…`（**仍未推送**）。
#   · ★★★**R143 第五轮（同日）—— Δt 进存档 + 存档界面版式**：
#     ① 用户否掉我上一轮的判断（我判"Δt 是播放控制、刻意不存"，用户：「**要啊，有的时候就是要保存
#        暂停的那一瞬间啊**」）⇒ `scnFrame` 记 `out.ts`、`scnBuild` 里 `TIME_SCALE=clamp(+frame.ts,0,20)`。
#        两个全局量（`GRAV`/`TIME_SCALE`）**都按产品自己的上界钳一次** —— 导入的 JSON 是外来数据。
#        判据 **S19e/S19f**；★这一臂必须放在 S5/S15/S18 **之后**（它要让世界真的跑起来，否则把
#        "位置逐项相等"的判据带红）；牙 `_mut_r143_tscale.py` 只红 S19f（**S5b 不受影响**）。
#     ② 版式（用户：「这个界面好像排版不是很美观，你再截图检查一遍」）—— 截图 + 量测查出两处真问题：
#        · **问号气泡压住右上角的 ✕**（`?`=[846,350,26,26]、`✕`=[872,353,27,21]，气泡从 882 起 ⇒
#          盖住 ✕；✕ 深墨字 + 气泡深色底 = 看不见）⇒ `qpopShow(btn,outside)`：`outside` 时 left 抬到
#          **面板右外沿 +12**；存档面板传 `true`，**设置面板一字不动**。判据 **S20**。
#        · **列表溢出时底部正好切在半行**（12 条实测 `场景 01` 只剩上半截）⇒ 溢出 ∧ **没滚到底**挂
#          `.scnlist.scnmore`（mask 底部 22px 渐隐）。★`mask` 挂在容器盒子上、不随内容滚动 ⇒
#          **必须判"滚到底"**否则最后一行被无端淡掉。判据 **S21**（验 `scnMask` 机制，不造 12 条存档）。
#        · 小修：回执里的名字 `scnShort()` 截断、`.scnimp` 间距 2→8px、`.scnit:hover`。
#        · 牙 `_mut_r143_scnlayout.py` ⇒ S20+S21 红且**不误伤 S3**。
#     · ★★**踩到的坑**：给 `GRAV=+frame.g` 补 `clamp()` 后 `_mut_r143_globgrav.py` 的**锚点失配**、
#       牙自己 `AssertionError` 挂掉 ⇒ **改产品必回头查「牙」的锚点**。
#     · 验证：`_verify_r143_scenes.py` **43/43** ｜ 三牙全 OK ｜ `fast` **pass=96 / flaky=0 / fail=0**
#       （日志 `_reg_R143_fast.log`）｜ 改前快照 `backups/index_20261014_R143_pre_tscale.html`
#       ⇒ 产品 md5 `68baf421…`（**仍未推送**）。
#   · ★★★**R143 第六轮（同日）—— 人工实操全量核验，又补一个"不在体身上的全局量"**：
#     用户：「**你再检查一下这个保存还有什么没有保存的，或者漏掉的，你自己模拟人工实操核验**」。
#     · **方法**：用**真鼠标**把"用户能造的东西"全造一遍（7 形状拖出 / 6 器件点放 / 物品栏拖字符 /
#       右键固定 / 参数滑块 / 轨迹胶囊 / 公式示例 / 画笔一笔 / 右键复制）⇒ 全量 dump 每个体与每个
#       自由字符的**所有自有字段** + 全局量 ⇒ 真 UI 存 → 清场 → 读 ⇒ 逐字段 diff。
#       ⇒ **整类都不丢**；只剩「存档 `toFixed` 四舍五入」与「`trailOn:undefined→null`」（都 falsy）。
#       ★量尺教训：第一版按 `round(x),round(y)` 配对 ⇒ 327.5/327.6 撞键、报**假"整件丢失"**（9→9 守恒）
#         ⇒ **配对要带容差**。
#     · **真缺口 = `retiredTrails`（残影池）**：体被物理消灭（`shatter`/`explodeBody`）后，轨迹还要按自己
#       life 淡完的**实体**；它是**模块级数组**、不在体身上 ⇒ 通用捕获必然抓不到（`particles`/`rings` 早处理了）。
#       ★★★**关键是时间戳**：绘制逐点按 `trailTime` 淡出，而 `trailTime` 是**实时钟**（Δt=0 也走）
#         ⇒ 同会话看不出；**跨会话**（重开页面、时间轴归零）旧时间戳 > 新 `trailTime` ⇒ 年龄**为负**
#         ⇒ `alphaAt>1` ⇒ 残影**满不透明且永不过期**。⇒ 还原必须**重基** `t' = 现在-(存时trailTime-t)`。
#       ⇒ 判据 **S22a~d**（S22b 是"reload 后池子真空"的前置；S22d 专钉重基）；
#         夹具走产品真实顺序：**先 `bodies.splice` 再 `trailRetire`**（否则体还在被采样、点数一直长）。
#       　牙 `_mut_r143_retired.py`：A「不记」⇒ S22c 红；B「记了但不重基」⇒ **S22c 绿、S22d 红**
#         （实测年龄 **−1.049**）——★只看"有没有存"抓不到 B。
#     · **`BOSS` 状态机未还原，判定"不建议修"**：平台是 **DOM**(`BOSS.plat`)、`ek` 是**体引用**、还有相位
#       与计时器 ⇒ 还原＝重写 boss 入场编排（`bossBuildPlat` 那一路已按用户要求回退、无调用点）。
#       ★**已知限制**，写在这里，别下次又当新 bug 查一遍。
#     · 验证：`_verify_r143_scenes.py` **47/47** ｜ 牙两变异成立 ｜ `fast` **pass=95 / flaky=1 / fail=0**
#       （flaky=`_diag_r121a.py`，重试即过）｜ 改前快照 `backups/index_20261014_R143_pre_retired.html`。
#   · ★★★**R143 第七轮（同日）—— 轨迹的「点」与「设置项」**（用户：「还有那个轨迹的设置项有没有保存」）：
#     ✅ 体的**设置项**早就存住（`trailOn` + `trailCfg` 都是体字段，走通用捕获）；
#     ✗ ★★★**体的轨迹点几乎从来存不下来**：`trail` 是数组，而通用捕获判「JSON 安全」的**数组上限 64 项**，
#       而 `TRAIL_MAX_PTS`=**900** ⇒ **超过 64 点整条静默拒收**。实测 `scnPlain(trail)` 60 点 true / 70 点 false；
#       120 点的存档里**没有 `trail` 字段**、读回 pts=0。★采样阈值 `TRAIL_MIN_SEG=2`px ⇒ 500px/s 时约 250 点/秒
#       ⇒ **轨迹超过约 0.26 秒就丢**（不是边角情况）。
#     ✗ 自由字符更彻底：不走通用捕获（走 `fl` 记录）⇒ `trailOn`/`trailCfg`/`trail` **一个字段都没记**。
#     · 修法：`SCN_BLK` 加 `trail/trailLast`（黑名单）+ 专用通道 `o.tr`（体）/ `lo.tr`+`lo.tOn`+`lo.tCf`（字母）
#       + 新常量 **`TRAIL_KEEP=240`**（存档只留最近 240 点，控体积）+ **时间戳重基** + 时间基准统一成 `out.tt`。
#     · 判据 **S23a~f**；牙 `_mut_r143_trailpts.py` 三个变异（不记点 / 不重基 / 不补字母设置）。
#       ★★**判据设计教训**：第一版用「点数完全相等」「时间跨度相等」⇒ **偶发误红** —— 加载后 `stepTrails`
#         会**再补一个采样点**（体回到原处、轨迹末点还在几百像素外 ⇒ 过了 2px 去重门）⇒ 点数 +1、跨度被
#         尾部拉长（5.95→10.46）。⇒ 改用**不受尾部扰动的不变量**（首点坐标 `f0` + 首点年龄 `age0`），
#         并连跑三次确认稳定。**判据要钉不变量，别钉会被别的东西扰动的派生量。**
#     · 验证：`_verify_r143_scenes.py` **53/53** ｜ 牙三变异成立 ｜ `fast` **pass=96 / flaky=0 / fail=0**
#       ｜ 改前快照 `backups/index_20261014_R143_pre_trailpts.html` ⇒ 产品 md5 `5565d54d…`。
# ★★2026-10-13 **R142 入册**（用户逐字：「增加一个功能，参数面板出来后，拖动空白区域可以拖动移动参数面板」）：
#   · 守卫 **`_verify_r142_pmdrag.py`**（**12 条断言**，实测 ≈30s，输出 `R142PMDRAG_ALL_OK`）——
#     守参数面板 `#pbox` 的「空白处可拖动」：P1 位移 == 鼠标位移 / P2 松手不回弹 /
#     P6 拖面板 ≠ 调参 / P7 面板不被误关 / **P9 拖动中途重画 `#prows` 仍跟手** /
#     **P3 从滑杆拖动 ⇒ 面板纹丝不动 ∧ P3b 滑杆仍可用** / P5 拖到视口外被夹回 / P4 ✕ 仍能关。
#     ★★**P9 是本功能最容易踩的坑**：指针捕获必须挂在 **`pbox` 自己**身上 —— `#prows`/`#pcontacts`
#       会被 `renderParamPanel()`/`updateParamContacts()` 用 `innerHTML` 重建，捕获挂在子节点上
#       会随节点一起消失 ⇒ 一重建就断流。P9 用一个显式的 `renderParamPanel()` 把这条钉住。
#     ★**双版本标定（L071）已实测**：正臂 12/12 绿；改前备份
#       `backups/index_20261013_R142_pre_pmdrag.html` ⇒ **P1/P9 红**（面板纹丝不动 `0.0,0.0`）。
#   · 牙 **`_mut_r142_pmdrag.py`**（1 个变异体）：把排除表里的 `input` 拿掉 ⇒ 拖滑杆也会拖面板。
#     ★为什么挑 `input` 而不是"整个关掉拖动"：P1 在**改前备份**上本来就是红的，**它不是这条判据的牙**；
#       真正需要被钉住的是「**别把控件当空白**」那一半。变异打在排除表上 ⇒ 红线**只**归因到 P3
#       （实测未误伤 P1 ⇒ 归因干净）。
#   · `touch-action:none` 加在 `.params` 上（同 `.cv`/`.char`/`.trash` 的 `_tmp_r314` 根因：
#     否则真机上浏览器把拖动判成滚动手势、发 `pointercancel` 掐断整条 pointer 流）；
#     `.pcontacts` 单独声明 `touch-action:pan-y` 保住它自己的滚动。
#   · ② **同日又一句**（「在更新记录里面加一条：参数面板现在可以自由拖动」+「推送上去」）：
#     用户**点名**给 `UPDATE_LOG` 加了第 3 条 ⇒ `UPDATE_LOG[0].v` 由 `R140` 变 **`R142`**、
#     `REC_APP_VER` → `R142`。★**规格变更 ⇒ grep 找全旧尺子**，本轮改了三处：
#       `_verify_r133_trail_ui.py` 的 **U11**（`nlog 2→3`、`vers` 加 `'R142'`、`n 2→3`）、
#       `_tmp_live_check.py` 的**判据 D**（`updN 2→3`、`updVers` 三元素）+ `APP_VER_EXPECT='R142'`、
#       `_tmp_upddot_verify.py` 的 **R1b/R3b/R4b**（钉的是「红点记哪个版本」，写死 `'R140'` 会假红）。
#     ★顺带把 `_tmp_dot_diag.py` 里写死的 `sandbox_upd_seen='R140'` 改成读 `UPDATE_LOG[0].v`
#       —— 写死的那种「模拟已读」会随条目一增就**静默反相**成「模拟未读」。
#     ★★副作用（是要的，不是 bug）：`UPDATE_LOG[0].v != 已读版本` ⇒ **老用户下次打开红点自动复现**
#       （用户 R140 定的口径就是「每次这里发生更新则红点出现，看过一次后消失」）。
# ★★2026-10-08 **R137C / R137D 两代验收入册**（本轮新加到 CORE 列表末尾）：
#   · `_diag_r137c_recmode.py`（**17 条断言**，实测 ≈70s，输出 `R137C_RECMODE_ALL_OK`）——
#     守「Bug 记录」两颗按钮的**状态驱动显隐**：空闲=「开始记录」/ 录制中=「停止并导出（…」/
#     停止后=「继续提交」+「重新录制」/ 提交或下载过=只留「开始记录」；外加提交框截图区
#     （S1~S7：两颗按钮、合成图**真有内容**非背景像素 >0.5%、上限 4 张、提交流量里带 `shots`）。
#     ★S1 因 R137D 改图标而同步过（钉「无文字 + 有 svg + title 非空」，见脚本内注释）。
#   · `_diag_r137d_ui.py`（**13 条断言**，实测 ≈50s，输出 `R137D_UI_ALL_OK`）——
#     守 R137D 两处 UI 改动：①「截图」= 纯剪刀图标（无文字/有 svg/title 非空）且**点了仍能合成**；
#     ② 点缩略图 → 看图浮层 `contain`（渲染比例≈原图比例、不超视口、中心点是最上层），
#     点留白/Esc/✕/关提交框 四条退出路径都收干净；③ 后端 429 → 提示「一小时内最多 20 次」。
#   ★两个脚本都**拦截 fetch**（不真提交），可安全进日常回归；负对照 `_negctl_r137c_recmode.py`
#     按惯例**不入册**（双版本标定，改尺子时手动跑：臂A 全 True ∧ 臂B 全 False）。
# ★★2026-10-06 **R132-10p** 新增一套 —— `_verify_r132_10p.py`（10 条断言 V0a~V9）：
#   用户 bug `1791079470959`（三条交互门控）：
#     ① 黑洞召唤后「删除键（垃圾桶）不可拖动，但双击仍清屏」；
#     ② 此时抓着字符，字符**不该被吸走**；
#     ③ 其余字符（含面板里 docked 的）全吸完后，**手指还按着**终局也要开始，并强制脱手，
#        此后不能再抓握。
#   ★★终局死锁根因：`maybeStartFinale()` 原句 `if(grab.kind||trashDrag.active)return;`
#     ⇒ **手指按着时终局永远进不来**（改前实测 3000 帧/52s `nfree=0/docked=0/nbody=1/live=1`，
#     一松手 30 帧内 `fin=true` —— 逐字对应录屏「最后只要把手指松住才会吞噬」）。
#   ★★`state==='grab'` 是**过时判据**：`gdDown` 只在「面板拖出」分支写 `state='grab'`，
#     画布上重新抓起的自由字符是 `state='free'`（R131-51 放宽）⇒ 用 state 判「被抓住」
#     对画布抓取**完全失效**。全库 2 处（L11103 黑洞引力环 / L10878 `blastAt` 冲击波），
#     V3/V5 各守一处。
#   ★★锁的实现：**实例绑定式自愈**（`BH_LOCKH` + `BH_FINALE`），绝不用布尔量锁死 ——
#     布尔锁有两雷：①漏解锁 = 用户从此拖不动字符；②终局后再召唤第二颗洞会被旧锁永久粘住。
#     `grabLocked()` 只认 `BH_FINALE || (BH_LOCKH && !dead && in bodies)`，洞没了自动解锁。
#     V8 专守「门控必须能自动解除」（终局跑完 + 清屏后 lock=false 且能重新抓住）。
#   ★判别力（同一夹具 `_diag_1791079470959.py` 改前/改后双跑）：
#     V1 位移 改前 +147/−133 px → 改后 0/0；V3 改前 dead=True/fade=0.1/speed=1664 → 改后
#     dead=False/fade=1/speed=0；V6 改前 3000 帧 fin 不来 → 改后第 700 帧开始。
#     ★V2 是 V1 的护栏（不许「堵拖动」顺手把双击也堵了）；**V4/V5 对照组是防空转门**
#     （没被抓住的那颗必须被吞/被汽化，否则 V3/V5 是 vacuous）。
# ★★2026-10-06 **R132-10t** 新增两套（外部来源：GitHub PR#6 与用户追问，均本机独立复核） ——
#   `_verify_r132_10t_trough.py`（6 条断言 V0~V5）：**极窄半凹槽的弧半径不得为负**。
#     来源 = PR#6 最后一个 commit `7d71674b`（作者自己写的 bug：拖很小的半凹槽时绘制异常）。
#     ★机理：`shapeOutline('trough')` L14975 `R5=Math.min(hT,wT-t5)`、`t5=Math.max(12,wT-hT)`
#       ⇒ 包围盒宽 `wT<12` 时 `wT-t5<0` ⇒ `R5<0`（实测 wT=4/8/11 ⇒ −8/−4/−1）；该值经
#       `arcs5[0].r` 进 `B.arcs`，渲染在 `traceWPath` 的 `c.arc(...,A.r,...)` 以负半径调用
#       ⇒ canvas 抛 `IndexSizeError`（实测 `radius provided (-7) is negative`），而
#       `drawBoundaries` 在 `render()` 里**每帧**都跑 ⇒ 那个形状一存在就每帧抛、画面一直不完整。
#     ★修法与**同文件 `tub` 分支 L15024 的既有写法对齐**（`Math.max(2,…)`；tub 早就写了，
#       只有 trough 漏）⇒ V4 专守「两分支不许再分叉」。
#     ★V3 是**护栏**：宽盒（wT≥14）必须逐位不变 = `min(hT, wT−12)`（wT=40/140 ⇒ 28/128）。
#     ★判别力：改前副本上 V1/V2/V5 红（6 条里 3 红），真产品 6/6 绿。
#   `_verify_r132_10t_devplace.py`（8 条断言 V0~V7）：**触屏「器件模式点一下放一个」不许读旧坐标**。
#     来源 = 用户 2026-10-06 追问「触屏点放器件会读旧坐标这个bug还存在吗，我记得好像修过一次」——**存在**。
#     ★机理：`cv` 的 pointerdown 里 `TOOL.mode==='device'` 分支（改前 L7177）在
#       「按本次事件坐标刷新 pointer」（改前 L7193）**之前**就 `placeDevice(TOOL.device,pointer.x,
#       pointer.y)` 并 `return` ⇒ 器件分支永远读不到本次坐标。R131-59/R131-27 两轮只把刷新插到
#       **命中扫描之前**，没覆盖器件分支。触屏按下前没有 pointermove ⇒ `pointer` 停在上一次 pointerup 处。
#     ★改前实测（真触摸 CDP，`_diag_r132_10t_devplace_pre.txt`）：连点 (120,470)→(340,620)→(90,790)，
#       落点是 (356,56)→**(120,470)**→**(340,620)** —— 每次落在**上一次**的位置，第 2 次与第 1 次
#       点击点距离 **0.0px**。改后三次全部 0.0px。
#     ★修法 = 刷新**上移到函数入口**（`if(e.button!==0)return;` 之后一句），与 gdDown 同口径，
#       删掉中段两处重复刷新 ⇒ **全函数一个入口**，以后加任何新分支都不会再漏。
#     ★V6 是**解析式尺子**：源码里 `pointer.x=e.clientX;pointer.y=e.clientY;}` 首次出现必须早于
#       `placeDevice(TOOL.device,pointer.x,pointer.y)`（★必须先剥整行注释再找 —— 本轮修复注释里
#       就写着 `placeDevice(TOOL.device,pointer.x,pointer.y)` 原文，第一版尺子被自己的注释骗到、
#       两边都红）。改前副本上 V2/V3/V4/V6 红（8 条里 4 红），真产品 8/8 绿。
#     ★V0 是防空转前提门（三个落点必须在画布内且不被字母面板/垃圾桶遮挡 —— 第一版夹具把落点
#       选在面板矩形里，第 3 次点击变成「点面板」，什么都没放下）。
# ★★2026-10-06 **R132-10u** 新增两套（来源全是用户当日口述的两条） ——
#   `_verify_r132_10u_rec.py`（8 条断言 V0~V7）：**录屏快照要能定位、能重放、限时 30 秒**。
#     来源 = 用户「那个 bug 记录的功能是不是现在没有详细记录整个事件的快照？补齐一下，免得以后
#       这边又放不了，导出的文件要能精确定位问题，并且能直接重放整个过程，并且对快照时间增加限时，
#       只能录 30 秒的内容」。
#     ★改前三个真缺口（都在源码里核过，不是猜的）：
#       ① **录屏从半路开始**：`recTick` 的环形缓冲 `while(frames.length>REC_MAX) frames.shift()`
#          一旦超上限就把**首帧（初始态）**丢掉 ⇒ JSON 没有起点，**无法重放整个过程**。
#       ② **「90 秒」名不副实**：`REC_MAX=5400` 的注释写 `// 90s @60fps`，但 rAF 在高刷屏是 120Hz
#          ⇒ 实际只有 45 秒。**帧数上限 ≠ 时长上限** —— 所以「加限时」必须先改成按**时间**判。
#       ③ **快照缺「物理身份」**：逐帧只有体心/速度/角速度/质量/μ/e + 几何顶点，**没有**
#          `B.mem`（公式记忆）/`B.mMul`（质量倍率 —— 场力 `a=E_FIELD_ACC·(q/q_ref)·(E/E_ref)/(m/m_ref)`
#          用的就是它，不是 Matter 的 mb.mass）/`B.wFrict`（用户调过 μ 的体走**自算库仑摩擦**那条
#          独立路径）/半径/稳定名 ⇒ 判不出「这个 W 体到底是什么」。
#     ★修法：`REC_MS=30000`（**按时间判停**，到点 `recAutoStop()`；刻意**不弹提交框**，免得打断
#       正在复现的用户）+ `REC_MAX=3600` 降级为帧数硬兜底 + 新增 `REC.init`（起点**完整**快照，
#       环形缓冲永远丢不到它）+ `recSnap(true)` 补 `mem/mMul/muf/rad/nm/shp/ptsF`（**逐帧不记**，
#       V3 就是这条体积护栏）+ `recPayload()` 升 `v:2` 并带 `env`（版本/UA/DPR/视口/UI 模式/工具态）。
#     ★V6 是**行为判据**：把 `REC.t0` 拨到 31 秒前 + 推 3 帧 ⇒ `REC.on===false`（改前没有时长门，
#       仍然在录 ⇒ 这条红）。
#     ★判别力：改前副本上 V1/V2/V4/V5/V6 红（8 条里 5 红），真产品 8/8 绿。
#   `_verify_r132_10u_vc.py`（7 条断言 V0~V6）：**手机版 v 的大小输入框必须能输入字母 c**。
#     来源 = 用户「目前还存在一个 bug，就是手机版模式下，那个 v 的输入框输入不了符号 c」。
#     ★真根因**不是**那段 keydown 特例（桌面用物理键盘敲 c 一直是好的），而在输入框的元素类型：
#       `nu.type='number'` ⇒ 手机调起的是**数字键盘，上面根本没有字母键** ⇒ 用户物理上够不到 c，
#       那句 keydown 永远等不到事件。**同一个 bug 在桌面永远复现不出来**，所以一直没被发现。
#     ★修法：① **只给 vsize 这一行**换 `type='text'` + `inputmode='text'` + 关掉
#       `autocapitalize/autocomplete/spellcheck`（iOS 的 text 框会把 c 变成 C 或弹候选词）。
#       敢换的依据：本行读写点全项目只有 `applyParam` 那几处，取值一律走 `+nu.value`
#       （`type=text` 下 `+"123"` 与 `type=number` 等价），NaN/空串在 blur 已有兜底。
#       ② 补一条 **`input` 兜底**：手机软键盘/IME 常常不派发可用的 keydown（Android 给
#       `key='Unidentified'`、iOS 走 IME 给 `'Process'`），但 `input` 一定带上已落进 value 的字符。
#     ★V4 是**反例门**（同一面板的 `vang` 行仍须是 `type='number'`，不许被连带改掉）；
#       V3/V5 是**防回归**（桌面 keydown 通道、数字写回通道 —— 它们在本变异下本来就该绿）。
#     ★判别力：改前副本上 V1/V2 红（7 条里 2 红），真产品 7/7 绿。
#     ★★夹具坑（第一版两条 FAIL 的真因，**不是产品 bug**）：原来自己设 `paramBody/paramLetter`
#       再调 `renderParamPanel()` ⇒ `#pbox` **没打开（仍 display:none）** ⇒ `focus()` 不生效、
#       也不派发 `blur` ⇒ V3/V5 全落空。**必须走产品真入口 `openParams(B,d)`**。
#       教训：凡是要 `focus/blur/键盘` 的判据，先证「元素可见」（量 `getBoundingClientRect().width>0`）。
# ★★2026-10-06 **R132-10v** 新增一套（来源 = 上游 PR#1 `fisHarly0/fix/touch-drag-start`，用户
#   「解决回复一下那几条 fork，能采用的就采用」） ——
#   `_verify_r132_10v_touchptr.py`（8 条断言 V0~V7）：**「按下即读 pointer」这条缺口**。
#     病：触屏没有 hover ⇒ pointerdown 之前不会有任何 pointermove ⇒ 任何在 pointerdown 里读
#       全局 `pointer` 的处理都拿到**上一次**的坐标。此前只有两条入口各自补了刷新
#       （`gdDown` / `cv.pointerdown`），而 `handle`（旋转手柄）、`rszHandle`（场域半径手柄）
#       等仍是「按下即读」。
#     ★本机实测的缺口证据（`_tmp_probe_pr1.py`）：pointer 钉在 (100,100) 后往 `#trash` 派发
#       一个 (900,800) 的 pointerdown ⇒ **pointer 纹丝不动**（仍是 (100,100)）。
#     ★修法 = 采纳 PR#1：`document` **捕获阶段**统一刷新（只写坐标、无其它副作用），
#       L859 处 `DD` 尚未定义（L5940 才赋值）⇒ 必须写 `document`。与那两条入口的刷新**幂等**，
#       故保留它们不动（各自还兼着「用本次事件而非最后一次事件」的注释），本行是**全局保证**。
#     ★判据是**不变式**（不绑实现）：对**每个可按下表面**各量一次「按下后 pointer == 事件坐标」
#       —— #trash(V1) / body(V2) / **真实触摸 CDP**(V3) / 面板字符 `.char`(V4) / 画布 `#cv`(V5)。
#     ★判别力（`_mut_r132_10v_touchptr.py`，删掉那一行）：真产品 8/8 绿、变异体 **V1/V2 红**
#       而 **V3/V4/V5 保持绿**（画布与字符两条入口改前就有各自刷新）⇒ 红线精确绑在新覆盖面上，
#       没有把旧入口一起打红的假信号。★探针全部 `try` 包裹 + `err` 归位（不许抛异常）。
#     ★★夹具坑：第一版 V4 用「造假 event 直调 `gdDown`」⇒ 在 `gdDown` 里
#       `d.el.getBoundingClientRect()` 抛异常、整个探针崩掉。**探针绝不许抛异常**；
#       且「反向门」这类判据不该靠造内部对象，应改成**在真实表面上量同一条不变式**。
# ★★2026-10-06 **R132-10v 收尾：两条假红（都是尺子过期，不是产品回归）** ——
#   ① `_verify_r130_rec.py` 的 **R6 判据过期**：用户⑤把时长上限从 90s 收到 **30s**（`REC_MS=30000`），
#      `REC_MAX` 由 5400 降级成**帧数硬兜底 3600**（=120fps×30s），而这条尺子还停在 5400 ⇒ 实测
#      `长度=3600 首帧t=2401` 判红 ⇒ **不是产品回归**。
#      ⇒ 判据拆两条：**R6a** 帧数兜底（写 6000 条再推 1 帧 ⇒ 只留 3600、首帧 ≥2400）；
#        **R6b** 时长上限（夹具只把 `REC.t0` 往回挪来模拟时间流逝 = 假时钟，**不碰被测语义**：
#        29.5s 仍在录、30.5s ⇒ 自动停止 + 提示「已录满 30 秒」，判的还是 `recTick` 那句时长门）。
#      ★泄漏面核查：`_verify_r132_10u_rec.py` 的 V1/V6 早已按 30s 口径改过 ⇒ 本次只有 R130 这条漏改。
#      ★顺带修 R2c 的**空帧保护**：原来直接读 `f.sp`，记录没起来时抛
#        `Cannot read properties of undefined` **把整支探针打断**（R4/R6/R7 一条都不跑）——
#        **探针绝不许抛异常**，缺帧 ⇒ 判红，不是崩。
#   ② `_diag_r108.py` 的 **S4 是夹具伪影**（连红 2 次，非偶发）：R132-10v 给产品加了
#      「**捕获阶段按本次事件坐标刷新 `pointer`**」的全局兜底 ⇒ 夹具那种「鼠标不动、
#      往 `#handle` 合成派发 pointerdown」的写法，事件的 clientX/Y 与真实鼠标位置**脱钩**，
#      产品照实读到合成坐标（a0 由 0 变 −1.6815），而期望值是按「鼠标停在哪」推的。
#      ★★★定性靠 A/B（`_tmp_rot_ab.py`：改前/改后 × 夹具/真实 四条同量）：
#        真实鼠标路径 **改前=改后逐位一致**（a0=−1.5708、lx,ly=(700,544)、末态 th=2.3562）
#        ⇒ **产品无回归**；回滚二分：10u_pre / 10v_pre / 10v-pre-touchptr 全 OK，
#        含全局捕获的 10v-pre-remark 起 FAIL ⇒ 红只在合成派发那条路径上。
#      ⇒ 重建夹具（**不是改产品、不是放宽阈值**）：改走**真实鼠标按下**（`mouse.move(手柄中心)`
#        + `mouse.down()`），基准角改读产品报出的 `grab.a0` 反推目标点；S4a 顺带加一条自检
#        「按下点 == 产品读到的 pointer」。★牙（`_tmp_teeth_r108_s4.py`，摘掉 `snapAngleDeg(raw,45)`）：
#        S4b 红（th=0.7036）而 S4a/S4c 不受影响 ⇒ 换了夹具没把牙换掉。
#   ★新增在册变异体 `_mut_r130_rec.py`（4 条；一条命令 ⇒ `MUT_R130_REC_ALL_OK: True`）：
#     M-A 摘掉 recbtn 的 click 监听 ⇒ 主红 {R1b,R3,R5}（+级联 {R2,R2b,R2c,R7}）；
#     M-B `recSnap` 的 `o.mu/o.e` 换源成 `mb.friction/mb.restitution` ⇒ 红 {R2b}；
#     M-C `REC_MAX`→1e9 ⇒ 红 {R6a}；M-D `REC_MS`→1e9 ⇒ 红 {R6b}。
#     真产品 13/13 绿；四个变异体各自**只**打中自己的红线（R4 / R6a / R6b 互不污染）。
#     ★补这条牙的原因：本守卫 docstring 一直写着 M-A/M-B/M-C，但**从来没有对应的变异体文件**
#       （`grep -rln _verify_r130_rec` 只命中守卫自己 + 本文件）⇒ 文档与事实不符，一并补齐。
# ★★2026-10-06 **R133**（用户新功能：「物体运动轨迹显示，默认关闭 / 固定物体不显示 /
#   开启后运动的字符和物体在后面显示一条黑色的会逐渐变淡消失的轨迹 / 旁边一个外观按钮进
#   次级菜单调 实线-虚线·颜色·多久消失·是否消失 / 每个物体的参数面板里也能单独开关该物体
#   的轨迹和单独控制外观」）新增两套 + 三条变异体 ——
#   `_verify_r133_trail.py`（10 条 A~I，~14s）：数据层 + **画布像素**。
#     A 默认关 / B+B2 静止不长点（含「钉死后点数恒定」）/ C 运动即有轨迹（像素差 590、
#     平均色 = 黑）/ D 传送带等固定体 0 点 / E 颜色可调（红 255,0,0 / 蓝 0,0,255）/
#     F 实线 590 > 虚线 447 / G 寿命 life=8→555、life=0.3→0（**噪声基线 0**，阈值 ≤80）/
#     H 「不消失」档同寿命下仍有 614 / I 逐物体隔离（普通体 38 点、`trailOn=2` 体 0 点）。
#   ★★2026-10-07 **R133b 规格变更（用户澄清）** + **R133c（采纳 PR #8）** —— 三份尺子同步：
#     用户原话：「我不是要在设置里面加那个总按钮，就是**每个符号物体单独一个**，只控制那个
#     物体，而且**一级菜单只有那个开启的按钮和一个外观按钮**，次级菜单才是调节其他的，那个
#     开启按钮我要的是那种**左右胶囊切换**的那种按钮」＋「设置界面最下面增加一个更新记录
#     标题，下面有一个历史记录按钮，点击进入次级菜单」。
#     ⇒ ① 设置里的**全局总开关整行删除**；② 一级区块 = **左右胶囊 + 外观**两件，
#        「实线/虚线·颜色·多久消失·是否消失」全搬进次级菜单且**只写该物体**；
#        ③ `TRAIL_CFG` 从「全局开关」降级为「**默认外观模板 + 从没动过的物体的回落值**」。
#     ★★由此**只有 `_verify_r133_trail_ui.py` 与 `_mut_r133_trailoff.py` 需要重写**；
#       `_verify_r133_trail.py` **一条都不用改**（原样全绿）—— 因为它量的是**回落口径**，
#       而「未设置过的物体回落到 TRAIL_CFG」恰好是这次**保留下来**的语义。这是一条值得记的
#       经验：规格变更后先跑一遍旧尺子，能精确划出「哪把尺子真的被波及」。
#   ★★2026-10-07 **R133d**（用户 2026-10-07：「为什么我打开了轨迹开关，但是那个的运动还是
#     没有轨迹呢？」）—— 修**两类死开关 + 一处判据过宽**，`_verify_r133_trail_ui.py` 12 → **15 条**：
#     · **符号物体**（公式示例 / 带字母的物体）：右键命中的是**字母**（`openMenu(x,y,B,g)`
#       ⇒ `menuLetter=g`）⇒ `trailTarget()` 返回字母 ⇒ 旧版把 `trailOn` 写在**字母**上；
#       而 `stepTrails` 对贴体字母显式 `if(d.inBody||d.body)continue;`（体已代表它）⇒
#       **字母永不被采样、宿主又还是关的** ⇒ 开关是开的、一个点都出不来。
#       实测（`_diag_r133d5_symobj.py` 同一支脚本跑两版）：旧版 `字母 trailOn=1 / 本体 undefined /
#       本体点=0`；新版 `字母 undefined / 本体 trailOn=1 / 本体点=29`。
#       修：`trailOwner(ent)` 把作用对象归一到宿主体（`inBody&&body ? body : ent`），
#       `renderTrailPanel` / `openTrailBox` 两条路径都过它。⇒ **U13**。
#     · **冻结体**（右键固定过的 / Matter 静态体如传送带）：`trailFrozen` 下**连点都不采**
#       ⇒ `trailOn=1`、`enabled=True`、点数恒 0（实测传送带 / 地面器件两条全中）⇒
#       **整行不出**（不是给一个「开了什么也不发生」的假开关；与「固定物体不显示轨迹」一致，
#       取消固定后这一行会自己回来）。⇒ **U14**。
#     · ★★**收尾（同日，由 `_verify_r66.py` 6c 判红追出来）：`trailFrozen` 的静态口径过宽** ——
#       上面那条「静态体整行不出」首版写成 `mb.isStatic` 即冻结，理由注释是「引擎常驻的
#       地面/墙/顶墙也是 isStatic，一并被挡住」。**这条理由查证不成立**：ground/wl/wr/wt 只
#       `Composite.add(E.world,…)`、**从来不进 `bodies[]`**（ensureMatter 尾部）⇒ 永远走不到
#       `trailFrozen`；用户画的「地面/墙面」另有 `makeGround` 器件、走 `fixed`（= U14 那条路）。
#       而它**真的误伤弹簧**：`springMirror` 造的 `B.mb` 是**位置驱动**的静态薄板（每帧
#       `setPosition/setAngle` 跟着 e0→e1 摆；L3946 `isStatic:true`）⇒ 明明会动的弹簧被判冻结
#       ⇒ 面板整行消失 ⇒ `_verify_r66.py` 6c 两条全红（`附加=[]`）。
#       修：`trailFrozen` 改成 `mb.isStatic && !mb._kinShell`，`_kinShell` 标记写在 `springMirror`
#       的**唯一创建点**；`mb.isStatic` 那条**保留不删**（兜底「没有 fixed 却被置成静态」的体；
#       删它属于「删看起来多余的代码」，纪律上先问它拦的是什么）。⇒ **U15**。
#       ★钉死这条的**三层实测**：① `_diag_r133d10_sprpanel.py` 复现 r66 组6 ⇒ 弹簧
#         `hasMb:True/mbStatic:True/frozen:True`；② `_diag_r133d12_whoflip.py` 枚举「去掉
#         `mb.isStatic` 谁会翻转」⇒ **只有弹簧一条**（地面/墙/传送带/引力场/黑洞都不翻）；
#         ③ `_diag_r133d14_sprtrail.py` 收窄后跑真实点击 ⇒ 行在、`frozen:False`、**采到 22 点**
#         （⇒ 不是把假开关又装回去）。
#       ★★连带教训（**改一个判据要先跑依赖它的老尺子**）：`_verify_r66.py` 6c 是本轮唯一因此
#         判红的**既有**尺子；它的期望**不改**（R133b 起弹簧面板就有这一行，判红的是产品）。
#         `_verify_r61.py` / `_probe_r72.py` 不受波及（不碰轨迹链）。
#     ★★三条夹具坑（都实测过，写在这里省下一轮）：
#       ① **落点必须贴近地面**：`spawnWhole(ps,x,groundY-150)` 落地后稳定（`nGlyph:2/gBodyIsB:True`）；
#          从 `y=180`（自由落体 ~500px）砸下来会「撞墙分裂」⇒ `nGlyph:0 / inBodies:-1`、句柄成
#          **陈旧引用**（这是下面老坑①的另一面：不是只有「0.8s 自解体」，**高落点也会**）。
#       ② **必须先开开关、再让它动**：`trailPush` 的门控 `if(!trailEnabled(ent))return;` 决定
#          「**开关打开之前**走过的位移一个点都不记」（实测：落地后才开关 ⇒ 点数 **1**；
#          开完再抬到 `groundY-200` 落一次 ⇒ **29** 点）。⇒ 夹具里那次出生下落**不能**当出点证据。
#       ③ ★★**要移动有刚体的体（`mkBoundary` 的 W 体）必须写 Matter，不能裸写 `B.x/B.y`**：
#          位置真源是 `B.mb.position`（产品每帧反向同步回 `B.x/B.y`）⇒ 裸写 `A.y-=200` 被下一帧
#          覆盖 = **物体根本没动**（U15 首轮假红：点数停在 1、弹簧中点只挪 8px；改用
#          `Matter.Body.setPosition` 立刻 22 点）⇒ 又一次「探针红先审量尺」。
#          ★与「`spawnWhole` 的公式体**没有**刚体 ⇒ 裸写 `.y` 有效」（坑②就是那么写的）
#          **正好相反** —— 同一句写法在两种体上语义不同。
#     ★★旧记忆里一条**错标**（本轮实测推翻）：`mkBoundary` 造的体**不是**静态的
#       （`{'hasMb':True,'mbStatic':False,'fixed':False}`，开 `trailOn=1` 跑 1.2s 采到 **35 点**）。
#       「boundary 永远不出轨迹」的真因只是 `shapeOutline` 少传第五参（NaN ⇒ `mkBoundary` 返 null）。
#   `_verify_r133_trail_ui.py`（**15 条 U1~U15**，~70s）：**UI 层，一律真实点击**。
#     U1 一级**恰为**胶囊 + 外观两件（`#ptrail button` 文案 == `['','外观']`，且区块内
#        色/滑/数三类输入控件**数量全为 0**）/ U2 胶囊初始关 → 点一下 trailOn=1 /
#        U3 外观次级菜单打开且**作用对象 == 面板里那个物体** /
#        U4~U7 线型·颜色·多久消失·是否消失 —— **每条都同时断言「写进了该物体」与「全局
#        `TRAIL_CFG` 一动不动」** / U8 ★换到第二个物体，它读到的生效值仍是全局默认
#        （逐物体隔离）/ U9 关次级菜单且作用对象归 null / U10 ★胶囊关 ⇒ **只清这一个物体**
#        的点（另一个物体点数一个不少）、再开旧点不复活 / U11 设置里**没有**旧全局开关、
#        底部有「更新记录」分区 + 「历史记录」次级菜单 / U12 `PHYS_MODE` 没被写坏 /
#        **U13 ★符号物体（贴体字母）⇒ 开关写本体**（字母自己不落 `trailOn`、本体真的出点、
#        关掉同样清本体）/ **U14 ★冻结体整行不出**（固定体与传送带都不出这行 ⇒ 取消固定后回来）/
#        **U15 ★会动的器件（弹簧）这一行必须出、且开关真能出点** —— 同一条里**同时**钉住前提
#        「它的 `mb` 确实是静态的、且带 `_kinShell` 标记」（否则这条判据测的是别的东西），
#        以及结论「行在 + 点开 `trailOn=1` + 抬起两宿主后真的采到点」。
#     ★★**U13/U14 的判别力当场验过**：把同一把尺子指向 R133d 之前的备份
#       （`backups/index_20261007_R133c_pre-trailowner.html`）⇒ **只有 U13/U14 红，U1~U12 一条不动**。
#       ★**U15 的判别力**由变异体 F 验（见下：回退壳豁免 ⇒ 只红 V8，且夹具读数正是
#         `frozen=True / 点=0` 的「假开关」现象）+ 由 `_verify_r66.py` 6c 反向印证。
#     ★U12 守的是一个**产品级陷阱**：`#smenu` 的 click 委托把**任何** `.sbtn` 当物理模式
#       按钮读 `data-mode`，命中无 `data-mode` 的按钮就把 `null` 写进 `PHYS_MODE`（静默、
#       无可见症状）⇒ 挂在 `#smenu` 里的按钮**只能用 `.rbtn`**；`#tbox`/`#histbox` 挂在
#       `<body>` 下、事件到不了那个委托，才可以用 `.sbtn/.sseg`。
#   ★★本功能交付前**读代码自查**抓到的真缺陷（不是探针红）：关掉轨迹原本只**停画**不清点 ⇒
#     `fade=false`（「一直保持不消失」）档下再打开会冒回整条旧路径、并与关闭期间实际走过的
#     位移连成一条**横跨画面的「瞬移直线」**。修法两处：胶囊「关」时的 `trailClearOne(ent)`
#     + 采样门控 `trailPush` 的 `if(!trailEnabled(ent))return;`。
#     （R133b 里 `trailDropHidden()` 已**删除** —— 它唯一的理由是「全局关时别误伤实体的
#       强制开启」，全局开关一取消这个理由就消失了；全局取消后的清点只剩探针 `__trailReset()`。）
#   ★判别力（`_mut_r133_trailoff.py`，**各只改一处**；一条命令 ⇒ `MUT_R133_TRAILOFF_ALL_OK: True`）：
#     真产品 V1~V8 全绿；**A**（删「胶囊关 ⇒ 清点」`if(!turnOn)trailClearOne(t);`）⇒ 红 {V1,V2}；
#     **B**（删采样门控）⇒ 红 {V1 连带, V3}；**C**（把 `ent.trailCfg[k]=v;` 改成写全局
#     `TRAIL_CFG[k]=v;`）⇒ 红 {V4}；**D**（R133d：作用对象归一改成恒等 `return ent;`）⇒ 红 {V6}；
#     **E**（R133d：删「冻结体整行不出」`if(trailFrozen(ent))return;`）⇒ 红 {V7}；
#     **F**（R133d：壳豁免回退 —— `if(ent.mb&&ent.mb.isStatic&&!ent.mb._kinShell)return true;`
#     改回 `if(ent.mb&&ent.mb.isStatic)return true;`）⇒ 红 {V8}。
#     ★★F 用**语义替换**（回退成旧行）而不是删成注释：删成注释会让这条判据整个消失
#       （`fixed` 那条还在 ⇒ V7 仍绿）⇒ 测不到「口径过宽」这件事本身。
#     ★B 的 V1 是**连带红不是假红**：门控一摘，`trailClearOne`
#     清成 0 后**下一帧**又会收下一个点（`trailLast` 已置 null ⇒ 首次必然接受）⇒「关掉后该
#     物体点数为 0」的前提本身不成立 —— 同一缺陷确实同时踩两条。
#     ★★D 的替换串**不能**用通用的「删成注释」：`trailOwner` 删成注释后函数返回 `undefined`
#       ⇒ `renderTrailPanel` 的 `if(!ent…)return` 直接不出行、`openTrailBox` 也早退 ⇒ 会**连带**
#       打红 V4/V7（那是「函数没了」不是「归一没了」）。改成恒等才是干净的一处差异。
#     ★★A 的锚点随 R133d 重写从 `if(!turnOn)trailClearOne(ent);` 变成
#       `if(!turnOn)trailClearOne(t);`（点击时**重取**作用对象，不用渲染时捕获的旧引用）
#       —— 锚点不改会以「锚点出现 0 次」的**报错**形式暴露（不是判红，是崩）。
#     ★V5 只作**守卫**（本轮无专属变异体，如实登记）。
#   ★★三条夹具坑（都实测过，写在这里省下一轮）：
#     ⓪ **白盒门控测试（`__gateTest`）必须放在「关掉」之后、「再打开」之前**：实体一旦被
#        打开，`trailPush` 本来就该接受新点，这时再测「拒收」等于测了个恒真的东西 ——
#        真产品也会红（首轮就栽在这，属夹具错位，不是产品缺陷）。
#     ① `spawnWhole(...)` **返回的确实是实体句柄**，但那个「整块」在 ~0.8s 后**自行解体**
#        （`bodies=[]` / `freeL=['m','g']`）⇒ 句柄变**陈旧引用**、点数**定格不再增长**
#        （`_tmp_whole_handle.py` 逐帧取证：T+300ms in bodies=0 pts=23；T+800ms in bodies=-1 pts=38 死住）。
#        凡「读某个实体的轨迹点数」要么用 `mkBoundary` 造的**活实体**，要么**按 `bodies`+`freeL`
#        数组遍历**（与产品 `stepTrails`/`drawTrails` 同一口径）。
#        ★★另注：`shapeOutline` 是**五参** `(shape,x0,y0,x1,y1)`；少传一个 ⇒ `Math.max(y0,undefined)`
#          = **NaN** ⇒ 半径 NaN ⇒ `mkBoundary` 过滤掉全部点后返回 **null**（症状是
#          `Cannot set properties of null`，容易误判成产品问题）。
#     ② 参数面板每帧被 `clampParamPanel()` 按**实际高度**夹回视口；面板渲染后还会变高
#        （接触区行数逐帧增减 + 本功能又加了一块）⇒ W 体面板 557→640px、**整体上移 72~83px**
#        ⇒「先量按钮坐标、再鼠标点击」会点空（症状像「点默认没反应」）。修法 = 点击前**重取坐标**，
#        且等「连续两次读数一致」（`_verify_r61.py` 的 `stable_btn_rect`）或用 Playwright
#        **元素相对定位**（它点击前会等 bounding box 连续两帧不变）。
#   ★★规格变更的连带（本轮现场）：本功能给**每个物体**的面板都加了一行「运动轨迹」⇒ 两条老尺子过期
#     （都是**改尺子**、不动产品、不放宽阈值）：`_verify_r66.py` 的 6b/6c 原把「W 体 4 行 / 弹簧 3 行」
#      写死 ⇒ 改成**按行名集合**断言（`phys` 逐字逐序 == 清单 ∧ `extra` 只允许 `['运动轨迹']`，
#      并按 id `#ptrail` 分区）；`_probe_r72.py` 的 D1/D2 是「**每个** `.prow` 都要有非空归属标注」的
#      **全称判据**，而轨迹块是纯视觉行、刻意不写 `PARAM_OWNER` ⇒ 把作用域**收窄到物理参数行**
#      （只按具名 id `#ptrail` 单列，且 skip 的行名也钉住）。★不是给轨迹行硬塞一个假归属。
# ★★2026-10-02 **R132-9o**（用户：「跷跷板…把那个三角形固定后整体会抽搐…切为高中模式后更加严重」）新增一套 ——
#   `_diag_r355_hingemiter.py`：**铰链销落在顶点上时必须落在碰撞壳的斜接角**（= inflateHull 相邻
#     外偏线交点，离顶点 pad/sin(半内角)）。旧口径沿单条边法线只推 pad ⇒ 本宿主壳角点朝另一宿主
#     多戳 pad(1/sinψ−1)（直角 0.96px、顶角 40° 4.47px）⇒ 两宿主稳态互埋 ≥2.0px = 跨过
#     `HINGE_UF_EPS` ⇒ R105-1 的**无解构型**（接触解算与销互相追打）⇒ unfold 每帧把宿主
#     `Matter.Body.rotate`（只改 angle/position 不改 angularVelocity）⇒ 自维持极限环。
#     判据 N1 顶点落点=解析斜接距离 / N2 稳态互埋≈0 / N3 大学与高中静置都不自激 /
#     N4 平直边仍是 pad（不许把直线段也放大）/ N5 无异常。
#     ★实测分离度（同一夹具、同一吸附链）：改前互埋 4.123/2.348/1.90/1.07px、高中 θ 极差
#       9.884°/0.000°/0.000°/3.680°；改后互埋 0.000px、θ 极差 0.000°。改前副本上 14 条红 ⇒ 有牙。
#   `_diag_r360_bossfly.py`：**已按用户要求整体回退并退册**（2026-10-02 晚）——
#     用户「那个黑洞动画回退回上一版，这样做的还是不好看」。`bossBuildPlat` 恢复
#     R132-9d/e 的「四周随机、半径 55~150px」+ 基准项出生即亮；两个辅助函数
#     （bossPanelSrc / bossCharSrcFromPanel）保留留档但**已无调用点**。
#   `_diag_r363_qdrag.py`：用户「q 字符运动没有阻力（一动就一直动）」。`stepPhysics` 里
#     `if(B.kind!=='q')` 把 q **整条摘在阻尼外**，而 q 又无 `hasG`（不受重力）⇒ 甩出去永滑。
#     改：q 用**与自由字符同档**的 0.94^(dt·60)。实测逐帧衰减 1.00000 → 0.94000。
#     Q1/Q2 改前红（100% 剩余、系数 1.00000）⇒ 有牙；Q3 负对照保证非 q 的体不被连坐。
#     ★判据坑：Q1 必须用 **|v|** —— 撞墙后 vx 变号，用带符号速度会让「无阻尼」也判成假绿。
#   `_diag_r323_snap.py` 的 **S5 判据本轮显式更新**（不是放宽）：旧口径写「偏移量==pad」，
#     那是旧规则的结果；新口径 = 「落点 = 壳的斜接角」，期望值由**独立解析式**算出
#     （5.210 vs 实测 5.199px），并保留 `≥ pad` 的下界 ⇒ R132-9j 的「跳过外推」回归仍会被抓住。
# ★★2026-10-02 **R132-9m**（用户第二批 10 条）新增两套 ——
#   `_diag_r344_panelrot.py`：面板槽位真源 B1（清屏闪烁）、参数面板标题 B2（t/q/v 不再是"物体1"）、
#     高中模式旋转锁只作用于真弹簧 B3（器件杆/绳可转任意角）、v 赋予**叠加** B4。
#     ★B1/B2/B3/B4 在修复前副本上都红（B3 修复前实测被量化到 90.000°）⇒ 有牙。
#   `_diag_r345_qcharge.py`：q 电荷两条取值路径。Q1 世界实例路径、Q2/Q3 面板模板路径、
#     **Q4 守住 W1 契约**（`_diag_r322_vparam` 要求 dock 单例不被写回）。
# ★★2026-10-02 **R132-9l**（圆弧端点拖动数值爆炸）新增两套 ——
#   `_diag_r338_arcfix.py`：用户报「拖动圆弧两端加长延伸时，圆弧和上面的按钮不断抽搐、
#     最后直接飞出整个屏幕」。4 个姿态臂（0°/90°/141.73°/180°）× 5 条判据：
#       A1 有界（|B.x|<1e3）  A2 世界锚点漂移<0.05px  A3 **物理≡渲染<5px**
#       A4 手柄跟随指针<2°   A5 仍在视口内
#     ★A1/A3 是**专量这个 bug** 的判据（在修复前基线上红、修复后绿）；
#       A2/A4 是「修法自身完备性」的守卫（缺任一改动就打红）。
#     ★它带 3 个变异体（`_mk_mut_r338.py` → `_mut_r338/`），红集各不相同：
#       m1 完整回退 → A1/A3；m2 缺绕原点平移 T → A2/A4；m3 只补 T → 全红。
#   `_diag_r341_closed.py`：**零回归守卫** —— 同一段「原点重定位补偿」闭合形状也走，
#     对 index.html 与修复前副本各跑一遍，要求 th=0/45°/120° 三档**逐位一致**。
# ★★2026-10-02 **R132-9j**（铰链「对角吸附有偏移」）`_diag_r323_snap.py`：
#   按用户给的方案（「画一个小三角形，就像那个跷跷板的那么大，再模拟吸附功能测试」）建解析对照。
#   S1/S2 `hostCornerSnapPoint` 在真实角点旁探针 ⇒ 返回点与真实角点距离 ≤0.5px（0°/30°/60° 三档 × 三角三角）
#   S3 `snapPickCandidate`（铰链）候选点 = 角点（★它的返回形状是 `{q:{x,y},hit,d}`，不是 `{x,y}`）
#   S4 负对照：探针离角 999px ⇒ 必须返回 null
#   S5 ★**端到端**：铰链一端放在角上 ⇒ 走产品真函数 `springTryAnchor()` 后锚点仍在该角。
#      改前实测偏移 **2.325px**（= 宿主表面 pad），改后 **0**。
#   ★它抓到的根因：`springTryAnchor` 里角点已经落在碰撞面上，`hingeSurfacePoint` 又按最近边
#     外法线推出去 pad ⇒ "看着吸上了、松手差几个像素"。修：**角点跳过这次推力**（`!_cornerQ`）。

# ★★2026-10-01 **R132-9d**（用户第二轮修正：字符参数交互 + BOSS 式子形态）：
# ① `_diag_r322_vparam.py` —— **字符参数（v）交互**守卫
#    W1 面板（dock）单例 `vO` **不再被数值写回** ⇒ 之后拖出的克隆不带它
#       （用户：「改一个字符 v 的值，怎么后面拖出来所有的 v 里面数值都变了？」）
#    W1b 世界里那个字符本身**照旧**写回（改谁只影响谁）
#    W2 光速态下按**数值**写入 ⇒ 光速态被清掉（用户：「v 数值改成 c 后，怎么再修改数值都修改不了了？」）
#    W2b 三处（vO / paramLetter / paramBody）都不残留 vLight
#    W3 负对照：光速态在按数值之前确实成立（否则 W2 是空判）
# ② `_diag_r280.py` 判据随模型再同步（48 条）—— R132-9d 把平台从「无限条带 + 滚动」
#    改成「**有限式子 + 三行静态布局**」：
#    · A8/A9 行数 2~4 → ≤3（半行 + 一行 + 半行）；
#    · A12 判据换成**静态行间相位关系**：`tx[k] = tx[0] − k·W`（常量）；
#    · **A12b 整条换掉**：旧口径「平台持续左移、速率 = BOSS_SCROLL」已作废 ⇒
#      新口径「式子总墨迹 ≈ 2×视口宽（半行+一行+半行）、末项是 `⋯`、行数 ≤3」，
#      数据源改成**录制中快照**（录制跑完 BOSS 已撤场，live probe 恒 null）；
#    · A25/A31 的周期口径从「= 行数×W」改成「∈[1.80,2.30]×W」。
#    变异体：m3（式子长度不自适应 → A12b+A31+A25）、m12（行间相位不叠加行宽 → A12+A30）、
#    m13（首行起点不居中 → A31）。**15/15 各只打该打的判据**。

# ★★2026-10-01 **R132-9**（用户阶段二 17 条需求的后半段：触摸交互 / BOSS 动画 / 新功能）：
#
# ① `_diag_r320_touch.py` —— **触摸交互守卫**（用户四条原话见文件头）
#    ★★它为什么必须存在：用户报的「物体拖不动 / 垃圾桶拖不动 / 画不出形状」三条是**同一个根因**，
#      而那个根因**只有真实触摸才量得到**：浏览器在 `touch-action:auto` 的元素上会把拖动判成
#      滚动手势并发 `pointercancel` **掐断整条 pointer 流**（后续 pointermove/pointerup 全收不到）。
#      CDP `Input.dispatchTouchEvent`（走浏览器手势管线）实测修改前每次触摸都是
#      `pointerdown=1 / pointermove=1 / pointercancel=1`；`.cv` 与 `#trash` 加 `touch-action:none`
#      后 `pointercancel=0`、跟手 283px、垃圾桶可拖 305px、形状画得出来。
#      ★**合成 PointerEvent 测不到** —— 那是"直接喂给产品监听器"，绕过了手势识别器
#        （`_tmp_r312` 就是这么量出"能画"的假绿的）。本守卫只用真实触摸。
#    T0 解析量（`.cv`/`#trash` 的 touch-action == none）/ T1 拖 W 体 ≥150px 且 cancel=0 /
#    T2 拖垃圾桶 ≥60px 且 cancel=0 / T3 选中方形→按下-滑动-松开 画出 1 个 W 体 /
#    T4 设置面板 7 种手机尺寸（含横屏 640x300、568x320）都不越界 /
#    T5 ★**负对照**：当场把 `.cv` 的 touch-action 退回 auto ⇒ 同一手势 pointercancel ≥1
#      （证明 T1 量的就是这件事，尺子有牙）。
#
# ② `_diag_r321_r27.py` —— **新功能守卫**（GM/r²→g、光速 v 拒绝）
#    P1 `M→G→r→r` 拼出 GM/r² ⇒ 整体化成一个 `g` 字符（中途 mem=['G','r'] 不许提前变形）
#    P2 负对照 `M→m→G→r→r`（GMm/r² 引力井）⇒ 不许变 g
#    P3 光速 v 落普通物体 ⇒ mem 不变 / 框没拿到速度 / v 被弹开 >500px/s / 落点 `.errtip` 出现
#    P3b 该提示 2.4s 后自动消失（「上浮消失，就好像一行代码划过一样」）
#    P4 负对照 普通 v 照旧赋予速度且不报 error
#    P5 负对照 光速 v 落到 ½mv² 仍走 BOSS 通道（新规则没把召唤打断）
#
# ③ `_diag_r280.py` **判据随模型同步**（R132-9 把平台从「3 行各自循环」重做成
#    「**同一条条带**铺两行、行 k 相位差 k·W」）：48 条。改了/新增的：
#    · A8/A9 三行 → **BOSS_ROWS=2 行**；A20 的「平台帧」过滤 nrow 3 → 2。
#    · A12 判据**换掉**：旧版是「三行 track transform 逐字符相同（共用同一个 off）」，
#      现版是「`tx[k] ≡ tx[0] + k·W (mod 条带周期)`」—— 这正是「右边出去立刻从下面左边界出来」
#      的**机制**；A30 是它的**行为**验证（同一项在两行的两处必须恰好差一个行宽 W，
#      且同一项不许在同一行出现两次；解析扫掠整圈实测 117 次接力、||Δx|−W| ≤ 0.01px）。
#    · A13 阈值从「跨度 > 0.05 rad」改成「各行相位互不相同」—— 行数 3→2 后
#      两个独立均匀值落在 0.05 窗口的概率 ≈ **1.6%**（实测首跑就撞上：跨度 0.055 判红），
#      那是**尺子 flaky**；「相位真的作用在动画上」由 A13b（行为反解）负责，不受随机影响。
#    · A13b/A14 从硬编码 3 行泛化成 NROW 行（两两组合 dmod / 间隙按行数算）。
#    · A25 口径从「填满单行宽」改成「填满**条带周期** = 2W」。
#    · A26 的 `max(steps) ≤ 8` 放宽到 ≤40 且加「build 时长 45~240 帧」绝对量
#      （字符袋从 311 → 720：条带横跨两行 ⇒ 四份拷贝（2 行 × 2 拷贝）都要逐字符）。
#    · **新增 A31**（「从 mv²/2 在屏幕中间开始」：揭示起点处第 0 项居中 |x−W/2|≤15、
#      条带周期 = 2W、项数 ≤14、墨迹 ≤1.85 行）、
#      **A32**（「那些数字怎么高低不平」的直证：同一线上所有可见项的**分数线同高**，
#      极差 ≤0.5px —— 旧版实测最高 **24.26px**：逐字符"飞入"的 transform 对行内元素无效、
#      只作用在 `display:block` 的 `.fracbar` 上 ⇒ 数字没动、分数线在跳）、
#      **A33**（「以 mv²/2 为基准向左右两边逐步补全」：揭示顺序的项号序列必须 = 0,1,m−1,2,m−2,…）。
#    · 变异体 15 个（`_tmp_mut_run5.sh` → `_mut_r280/RESULT5.txt`，`_tmp_mut_analyze5.py` 复核）：
#      新增 m12（行间相位不加 k·W → A12+A30）、m13（不居中 → A31）、
#      m15（逐项竖向抖动 → A32）、m16（揭示顺序退化 → A26+A33）；
#      **15/15 各只打该打的判据，0 连带**。

# ★★2026-10-01 R132 **BOSS 召唤**（`_diag_r280.py`，用户整段规格逐句落地）：
#   · F0 夹具（½mv² 被 `bossIsEk` 认出）/ A1 面板数字框输 c ⇒ 光速态（vO + 面板体 + 滑块 max=3e8）
#     / A2 dock 拖出的克隆继承光速态 / A3-A5 三次放置（前两次 repel、第三次 rise）
#     / A3b ★防「反冲把公式推走」复发（|Δy| ≤ 1px，实测 0.00）
#     / A6-A7 升空单调 + 「能量粒子汇聚」（rise 每帧都有 seek 粒子、平均距离 723→457）
#     / A8-A9 三行平台（宽窗口 24 项/首行、total 26）/ A10-A10b 泰勒系数解析式
#     （`C(2n,n)/4ⁿ` **必须 BigInt**：n≥27 超 2^53，Number 版系数全错）
#     / A11 每项都走 `\frac`（真上下分数）/ A12 三行左右同相（track transform 逐字符相同）
#     / A13-A13b 三行**上下相位不等**：★判据必须用「行为反解」（最小二乘解 `y=B+A·sin(ωt+φ)`）
#     —— 相关系数判不出相位差（同频正弦 r 必趋 ±1）、「极值落在第几帧」在 <1 周期窗口上
#     纯属采样混叠（实测假红 `峰帧=[17,4,0]`）。
#     / A14 行距保障（严格行序 + 间隙 36 > 2×BOSS_AMP=22）/ A15 platform 恰好 180 帧 = 3.000s
#     / A16-A17 闪黑两次 → 长黑屏（台阶 `[0,1,0,1,0,1,0]`、最长连续黑屏 2.600s）
#     / A18 收尾回到初始加载态 / A19 全程无 JS 异常。
#   · 臂 B 负对照（**尺子有牙**）：普通 v 照旧并进 `mem` / 光速 v 落空白 / 光速 v 落 `mv²/r`
#     —— 三条都不许启动 boss。
#   · 臂 C 中止路径：清屏（双击垃圾桶）中止、`BOSS.live` 递减到 0 的超时兜底，都要收干净。
#   ★★量尺坑（本探针踩过、已写进注释防复发）：① 录制必须在**页面侧逐帧**做
#     （`rec_start` 采样器长在 `__tick` 内部），混用 2/3/5/9 帧步长会造出三处假红；
#     ② 平台/项数的 DOM 证据必须在**录制过程中快照**——700 帧跑完 boss 已 `bossFinish()`
#     撤场，事后再查 `.bossplat` 恒为 0（第一版 `items0=0` 的假红）；
#     ③ CSS `transition` 与手泵冲突 ⇒ **截图前必须 `wait_for_timeout(900)`** 给真实时间。
#   ★★2026-10-01 二次标定（**尺子自身的 flaky 被变异体抓出来**，两处）：
#     · ①`WIN_MIN`：原来写死「build+platform ≥ 200 帧」**过于保守**。`_tmp_r280_win.py`
#       注入真实 DOM 位置噪声（拟合残差 ~0.005px）的 **40 倍**（0.2px）后扫窗口长度，
#       P95(derr)= 60帧 0.156 / 90帧 0.054 / 120帧 0.026 / 180帧 0.011（门槛 0.15）
#       ⇒ 定 **120 帧**。且窗口不足时改记 **SKIP**（前提不成立≠判据失败）——
#       混成 FAIL 会让 M2（BOSS_HOLD 3.0→1.5）连带打红 A12b/A13/A13b/A14 四条无关判据。
#     · ②A13 跨度阈值 1.0 rad → **0.05 rad**：三个 `Math.random()*2π` 的极差分布有解析式
#       P(span≤s)=3x²−2x³（x=s/2π）⇒ s=1.0 时**误报 6.80%**（蒙特卡洛 2e6 实测 6.801%）。
#       M4（BOSS_LH 58→16）连跑 4 次红 2 次就是它（实测跨度 0.645/0.714），**与行距无关**。
#       s=0.05 误报 0.019%，而真变异（三行共用相位）跨度**恒为 0.000**（M1 实测）⇒ 余量够。
#     ★教训：**变异体不只验产品，也验尺子**。M2/M4 的连带红若不追，两次都会被误判成
#       「产品有别的毛病」或「变异没牙」，而真实原因是判据阈值拍脑袋。
#   ★变异体验牙（`_mk_mut_r280.py` 从**当前产品**现场重建，每个只差一处；跑法）
#     `_mut_r280/m1_phase.html` → 只红 A13b（相位同相）
#     `_mut_r280/m2_hold.html`  → 只红 A15（平台 1.5s）
#     `_mut_r280/m3_scroll.html`→ 只红 A12b（不滚动）
#     `_mut_r280/m4_half.html`  → 只红 A14（行距 16 < 2×AMP=22，严格行序 False）
#     `_mut_r280/m5_stray.html` → 只红 A5b/A20（吸收时不 killLetter ⇒ 残留 2 个 v）
#     ★★m1..m4 必须**从 R132-2 基线重建**：第一版是从「加吸收段之前」的基线生成的，
#       红线里混着 A5b/A20 的假阳性，"只打该打的判据"根本没法证明。
#   ★★2026-10-01 R132-4/5：**用户四条抱怨的守卫**（A21~A26，全部是**在册判据**）。
#     A21 Ek 全程不消失 / A22 Ek 单调飘到屏幕中央 `round(W/2)`（末帧 |Δ|≤1px）
#     / A23 Ek 墨迹底与平台首行盒顶间距 ≥ BOSS_AMP / A24 平台 48px（与带 `.bossterm`
#     的离屏量测节点同字号）/ A25 项盒间距处处相等（行内与跨副本同 g，极差 ≤0.01）
#     / A26 逐行逐字符累加 == bossTotalChars、分数线 count == nfrac、reveal 单调且
#     步长 ≤8、有效可见数单调增长。
#     ★新增三个定向变异体（各自只打该打的）：
#       `_mut_r280/m6_ekkill.html`  → A21/A23（bossBurst 退回"爆发即销毁 Ek"＝用户抱怨原貌）
#       `_mut_r280/m7_scale.html`   → A24（`.bossterm` font-size 48→19px）
#       `_mut_r280/m8_nofracbar.html`→ A26（`fracInsertBars` 不给分数线加 `bcharg`）
#     ★★坑（本段两处，都已写进 INVARIANTS §63）：
#       ① **CSS `opacity` 沿 DOM 树相乘**：项容器 `.bossterm` 若设 0，内部 `.bcharg`
#          设 1 也永远不可见 ⇒ 可见性**只能由一层控制**；探针必须量**有效透明度**
#          （自身 × 全部祖先之积），否则报"可见"而截图整块空白（本轮真踩）。
#       ② 分数线 `\frac` 必须是**独立元素** `.mfrac > .fracbar`——若做成 `.mnum` 的
#          border-bottom / `::after`，那是**父元素**的装饰，子元素控不了其 opacity ⇒
#          build 期会挂一排全亮 `______`（子元素逐个点亮对父边框无效）。
#       ③ `_mk_mut_r280.py` 报「锚点命中 0 次」先别改锚点——**同一份锚点文本
#          `raw.count()` 实测 = 1**；那次 FAIL 是脚本改动中途的旧运行结果，
#          重跑即过。**修锚点前先 `raw.count()` 复核**，否则会把好锚点改坏。
#   ★★★2026-10-01 R132-6：**A27/A28 —— 「分数结构」与「字形」必须同口径缩放**
#     （用户抱怨①的**残留第二层**；前一层「Ek 被销毁」已在 R132-3 修掉）。
#     · 现象（人工看 `_shot_r283/s2_rise_end.png`）：rise 末尾的 Ek 被渲染成
#       `m   v ²`（**散架**）+ 分数线变成一根**戳在外面的长横杠**。
#     · 根因（三处口径分叉，全是同源）：
#       ① `render()` 画分数线用 `sc = B.sc||1`，而 `syncGlyphs()` 用
#          `sc2 = popScale(pop)·sc·infl` ⇒ **少了 pop 与 infl**；
#       ② `slot()`（算字形**中心**）只乘 `B.sc`，而 `place()` 用 `sc2`（**元素尺寸**）
#          ⇒ pop 时各字形**原地缩小、中心不动** ⇒ 互相拉开 = 散架；
#       ③ 爆发粒子（240 颗）同帧全部生成在 `(W/2, BOSS.y)` ⇒ 截图里那个「黑方块」
#          其实是**粒子种子堆叠**（逐帧实测：+0 帧 104x16 的块 → 20 帧内膨胀成 429x407 的环）。
#     · 修法：`render()` 的分数线改用与 `syncGlyphs()` **同一个 `sc2` 表达式**（含 pop/infl，
#       含 `TIME_SCALE<=0` 的 0.6 保底）；`syncGlyphs()` 的字形偏移按 `sK=sc2/B.sc`
#       同比例放大 = **以质心为原点整体缩放**。改完逐帧 ink 宽从「恒 104px 不缩」
#       变成「58→…→与字形同步收放」。
#     · ★★量法纪律（第一版量尺就错了）：**别用「canvas 全屏近黑像素 bbox」**——
#       `bossBurst()` 同帧撒 240 颗粒子，粒子 bbox 从 15px 膨胀到 441px，
#       量到的**根本不是分数线**。正确量法（`_tmp_r288_cal2.py`，已存）：
#         ① 不启动 boss，只造一个 Ek；② **手动注入 `Ek.pop`**（避开爆发粒子）；
#         ③ 量「质心水平条带 y±8px 内**最长连续近黑行程**」= 分数线宽（解析、无歧义）；
#         ④ 与 DOM 字形并集收缩比对拍。
#     · 标定（同一脚本跑两版本，A/B 对照）：
#
#       | 量 | 改前 R132-4 | 改后 R132-6 |
#       |---|---|---|
#       | 分数线宽收缩比 pop 0→0.9 | **1.0000**（纹丝不动） | 0.6923 |
#       | 字形并集高收缩比 | 0.8303 | 0.6854 |
#       | ★两者之比 | **1.204**（分叉） | **1.010**（同口径） |
#       | 字形并集长宽比漂移 | 0.085 | **0.0009** |
#
#       ⇒ A27 判「之比 ≤1.10」且「0.30 ≤ 分数线收缩比 ≤ 0.85」（**同时**要求真在缩，
#         否则"两边都不缩"也会假绿）；A28 判「长宽比漂移 ≤0.05」。
#     · 新增两个定向变异体：
#       `_mut_r280/m9_barnopop.html`    → A27（分数线退回只乘 `B.sc`）
#       `_mut_r280/m10_slotnocent.html` → A28（字形中心不随尺寸同比 ⇒ 散架）
#       实测：m9 只红 A27（分数线收缩比 1.0000）；m10 只红 A28（长宽比漂移 0.0850）。
#     · ★★两处**假绿**被变异体抓出来（「变异体是尺子的验尸官」第 N 次）：
#       M6 本该打红 **A21+A23** 两条，第一版只红 A21 —— 因为 `Ek` 被销毁后
#       `ekBottom` 退化成初值 **0**，`gap = lineTop − 0` 天然巨大 ⇒ **A23 反而通过**。
#       修：A23 先要求 `ekN > 0`（Ek 真存活且有可量字形）。同理 A22 判的是
#       **模块状态量 `BOSS.x`**（Ek 死了它照样缓动）⇒ 补 `ekAlive` 前置。
#   ★★★2026-10-01 R132-7：**A29 —— 公式菜单分数线零回归**（换渲染路径后的独有盲区）
#     · 风险面（`_tmp_r285_bars.py` 量出来的）：R132-4 把分数线从「`.mnum` 的
#       `border-bottom`」换成「独立元素 `.mfrac > .fracbar`」，而兜底 `fracInsertBars()`
#       **只在 boss 平台构建时**被调 ⇒ 不走 boss 的 `.mfrac`（公式菜单 `#fmgrid`、
#       参数面板、任何 `mthHTML()` 直出的地方）**只有** `mthHTML` 自带的那根线。
#     · **盲区**：A26 只数 boss 平台内 `.fracbar` 的**个数**；A27/A28 量的是
#       **canvas 画**的 Ek 分数线 ⇒ 删掉 `mthHTML` 里那行分数线，菜单静默丢线而三条全绿。
#     · A29 判三条（同时）：① 菜单 ≥2 条 `.mfrac` 且每条都有 `.fracbar`；
#       ② 其 rect 宽 >0.5、高 >0.15；③ **有效可见性**（自身 opacity × 全部祖先 opacity 之积）
#       >0.05 **且** 计算后 `background-color` 的 alpha >0.05；④ `.mnum` 的
#       `border-bottom-width ≈ 0`（= 单一真源，两套都画也算回归）。
#       ★必须量**有效**可见：CSS `opacity` **沿 DOM 树相乘**，且 `rect.width` 是按布局算的、
#       与 opacity 无关 ⇒ 只查 rect 会**假绿**（R132-3 真踩过这条）。
#     · 变异体 `_mut_r280/m11_nomenubar.html`（锚点 = `mthHTML` 里的
#       `'<span class="fracbar"></span>'+` → `''+`）**只打 A29**：
#       菜单 3 条全部异常（可见线 0/线数 0/α=0），失败项列表只有 A29。
#       ★为什么只打 A29：`mthHTML` 是**所有** `.mfrac` 的唯一产地；删线后 boss 平台因
#       `fracInsertBars` 的**幂等兜底**会把线补回来 ⇒ A26 仍绿（正好证明 A29 覆盖独有盲区）。
#     · 零回归实测：改后菜单 3 条全部 `[可见线=1, 线数=1, .mnum 边框=0, α=1, 背景α=1]`。
#   ★★纪律（2026-10-01 本会话真凶）：**变异体/回归一律单进程串行**。
#     `_tmp_mut_run.sh` 与 `_tmp_mut_run2.sh` 被并发拉起、都往同一 `RESULT.txt` 追加
#     ⇒ 文件里出现 557 字节 NUL 填充块、把 `m2_hold` 整段吞掉，重解析只看到 6 个块、
#     FAIL 列表还串到别人头上（看着像"parse 正则错位"，真因是**文件被写坏**）。
#     ⇒ 一份输出一个文件（`RESULT3.txt`/`RESULT4.txt`）；解析前先 `raw.count(b"\x00")` 自检。
# ★★2026-09-30 R131-64：**用户四 bug 的首批在册守卫**（本轮之前这四条**全都没有守卫**，
#   这正是同类问题反复复发的直接原因 —— 见 INVARIANTS §61 与 2026-09-30.md）。
#   · `_diag_r250.py` 天花板（bug①）：C1 顶墙 bounds 内缘 −26.3 / C2 上抛&左抛都被接住且末 20 帧位移 0.00 /
#     C3 静置跨度 0.000（不误伤）/ C4 方块与圆 W 体都被接住。
#     ★它守的坑很阴：原先 `var CEL_INNER=-(BND_INK+CEL_INSET)` 在 `BND_INK` 定义**之前**求值
#       ⇒ NaN ⇒ 顶墙 bounds 塌成 `[-200, inf, 1600, -inf]`：**存在、isStatic、却什么都挡不住**。
#   · `_diag_r261.py` 真复摆 + bug③ 直测：O0 现状（30°/60°）err≈0 / 正漂 ≤0.05 / 有真摆动（极值≥2、幅度≥0.3θ0）
#     / 末态收到 0 附近；O1 对照（ROD_HINGE_TORQUE=true）**必须仍注能**（负对照，它绿了就说明尺子没牙）；
#     bug3 横向单端杆 ⇒ 物体跨度 0.00、|ω|峰 0.00000（用户原话「另一端没有连接时应该是不能影响物体运动」）。
#   · `_diag_r265.py` **用户录屏 rec_12-55-39 逐字复现**（墙-杆1-A-杆2-B）：W0 现状 θA 0→+0.5048（右沉）+0.0035；
#     W1 对照 +2.7021（翻圈）/+1.1178 **必须仍注能**（负对照）。
#   · `_diag_r266.py` bug② 真实斜向几何（弹簧(460,244.5)/方块(929.75,388.44)）：V0 方块位移 (0.00,0.00)；
#     V1 还原死码闸 ⇒ 方块 (62.52,−211.34)、最大单帧 143.15 **必须仍发散**（负对照）。
#   ⚠ 四个探针都有「现状臂 + 负对照臂」成对判据：**只绿现状臂不算通过**，对照臂必须**照旧红**。
# ✅ 2026-09-23（R121，**小球急刹：按真实物理修产品**）：
#    用户原话（授权改产品）：「我看到的现象是这样的，你就**按照真实世界的物理规律**来进行修改，
#      符合真实物理现象就行，反正**真实世界肯定不是会突然急刹这样的事儿发生的**」。
#    产品两处改动：
#      A `index.html:4758` 一带：圆的**松手注入**原先只写线速度（`setVelocity`）⇒ 球**纯滑动**
#        发射；改成同时注入与平动一致的滚动自旋 `ω=v/R`（R=`mb.circleRadius`）。
#      B `index.html:9183`（圆创建分支内，紧跟 `mb._circleR=_R`）：Matter 的 `Body._inertiaScale=4`
#        让 `mb.inertia=4×(½mR²)=2mR²`（λ'=I/(mR²)=2，圆盘应为 0.5）；改成物理值 `½mR²`。
#        「纯滑动→纯滚动」收敛速度 `v_f=v₀/(1+λ')` ⇒ 由 `v₀/3` 回到物理的 `2v₀/3`。
#    新增 `_diag_r121a.py` —— **修后守卫**（前身 `_diag_r120d.py` 是定位仪器；它的 D1/D2/D6/D7/D7b
#      断言的是「缺陷在位」，修好后必然红 ⇒ **不入册**，留档备查 + 作 A/B 证据）。
#      五臂：P1 真手势·大学 / P2 真手势·高中 / S1 合成纯滑动 / S2 合成纯滚动 / S3 合成·高中。
#      实测（大学 μ=0.08）：
#        P1 真手势：改前 ωR/v=0.000、保留 **33.5%**、80ms 刹完 ⇒ 改后 ωR/v=**1.000**、保留 **100.0%**、
#                   无滑移占比 **100%**；
#        S1 纯滑动：改前 33.7% ⇒ 改后 **67.3%**（物理圆盘 2/3，λ' 实测 0.5000）；
#        S2 纯滚动：两版都 100.0%（分离臂的对照）；P2/S3 高中：两版都 100.0%（μ≡0，无过渡）。
#      变异体（`_mk_mut_r121.py`，锚点自检命中==1，**分开红**）：
#        M-A 去自旋  ⇒ 只红 D1/D2/D6/D7b（真手势回落到 67.0% ≡ 合成纯滑动 67.3%），D7/D8 仍绿；
#        M-B 去惯量修 ⇒ 只红 D7/D8（λ' 回 1.9943、S1 回 33.7%），D1/D2/D6 仍绿。
#      ⇒ 两条改动各有**独立**的机器牙齿。
# ✅ 2026-09-23（R122，**「4 倍惯量」不止圆：闭合笔画的惯量写回物理值**）：
#    承 R121 的同一句用户授权（「按照真实世界的物理规律来修改，符合真实物理现象就行」），
#    清偿 R121 在 `index.html:9179` 亲手登记的那条欠账「方块/公式体同一处 4 倍偏差未处理」。
#    先量后改（`_diag_r122a.py`，**同一把尺子、同一页面**量出全形状）：
#      尺子 = `mb.inertia ÷ 纯几何物理惯量`，其中物理惯量用 `Matter.Vertices.inertia` 算，
#      ★**必须把顶点先减质心**（`body.vertices` 是**世界坐标**！直接喂进去量到的是「关于坐标
#      原点」的惯量：120x80 矩形给 423040 = 解析值 16640 的 **25.42 倍** —— 本探针第一版就
#      栽在这里，D0 自证当场把它抓出来。减质心后比值 1.000000，尺子才算立住）。
#      实测基线：方块 **4.0000** / 三角 **4.0000** / 圆 **1.0029**（R121 已改 ⇒ 对照臂）。
#      复合体（trough/tub/ring/arc）：**逐 part 也是 4**，但**根** `inertia` 还额外**漏掉平行轴
#      项 m·d²`（环的平行轴占完整物理惯量 **99.7%**）⇒ 两个偏差方向相反、净效果不定。
#    产品改动（`index.html:9265`，`closed` 分支末尾**一行**）：
#      `if(mb)Matter.Body.setInertia(mb,mb.inertia/4);`
#      写法理由：`/4` 精确等价于「把库的 `_inertiaScale` 从 4 改成 1」，不假设形状；
#      显式 `Vertices.inertia(...)` 对 `fromVertices` 可能产生的**多 part**结果会用**凸包**
#      顶点算，反而会错（非凸形丢信息）。
#    ★**有意不动的部分**：`trough/tub/ring/arc` 走 `segCompound`，若跟着 `/4` 只会让本来就
#      偏小的根惯量再小 4 倍（环会从偏小 77 倍变成偏小 307 倍）⇒ **比物理更远**。
#      必须**先补平行轴合成**才谈得上除 4 ⇒ 留作单独课题（INVARIANTS §50 覆盖账）。
#    两把新尺子（都已入册 QUICK+CORE）：
#      · `_diag_r122c.py` —— 守**惯量口径**：Grect/Gtri lam≈1.0（改后 1.0000），
#        Gcircle≈1.0（对照臂：确认本轮没把圆带偏）。复合体只打印不判（是已登记的欠账，
#        判了会把「已登记」变成假红）。
#      · `_diag_r122b.py` —— 守**用户可见症状**：方块斜 20° 从空中落下，
#        落地后 500ms 窗口内 `max|ω|`。实测 **12.17 rad/s**（阈值 ≥8.0），4 倍惯量下 **5.20**。
#        ★三档落高（y=300/150/80）的 A/B 比值稳定在 **2.34×**（5.20→12.17 / 6.21→14.52 /
#        6.68→15.60）—— 不是 4× 的原因：落地是**连续接触**、方块的回转会改变接触点相对速度
#        ⇒ J 也随 I 变。比值对落高不敏感 ⇒ 这个判据比绝对读数更稳。
#      · **不入册**：`_diag_r122a.py`（定位仪器，判据期望 lam=4 = 缺陷在位，修后必然红）、
#        `_mut_r122_A_noset.html`（变异体）。
#    变异体（`_mk_mut_r122.py`，锚点自检命中==1）：M-A 摘掉那一行
#      ⇒ `_diag_r122c.py` 的 Grect/Gtri **精确退回 4.0000**（Gcircle 仍 1.0029，对照臂不受牵连）、
#        `_diag_r122b.py` 的 W1 退回 **5.20** ⇒ 两把尺子都有独立牙齿，且夹具自证仍绿
#        （证明红来自产品、不是夹具）。
# ✅ 2026-09-23（R119 收尾，**把「修好了」变成可复现的尺子**）：
#    用户本轮加了一条纪律：「每次你搞完一轮，告诉我我需要去验证什么」。要写出**不靠嘴**的
#    验证清单，就得先回答「这个修复在哪个速度区间才有差别、差别多大」。于是补两套：
#    · `_diag_r119d.py` —— **反弹率 vs 撞击速度**的隔离台曲线（GRAV=0 + 无地面 + 静态墙，
#      把「多接触对」和「滚动圆盘撞墙 v_f≈0」两条合法物理都绕开；球也走 Matter.Body.setPosition
#      摆位）。实测对照表（e_eff = −min(vx)/v，BALL_REST=0.52）：
#          v(px/s) | A 臂(修前) | B 臂(修后)
#               30 |     0.000 |     0.520
#               60 |     0.000 |     0.520
#               90 |     0.000 |     0.520
#              110 |     0.000 |     0.519
#              130 |     0.521 |     0.521
#              160 |     0.520 |     0.520
#              220 |     0.520 |     0.520
#              320 |     0.520 |     0.520
#      ⇒ ①**「改前也绿」的告警真出现过**：修前 A 臂在 v≤110 时 e_eff 恰为 0（完全无反弹），
#          130 起才 0.52 ⇒ Matter 的 `u=−_restingThresh·l=−2×0.25=−0.5px/子步=**−120px/s**`
#          这条门限**被实测钉在 110~130 之间**；②同时验证了门控③「快分支本来就对」这条前提
#          （所以只修慢速是对的）；③B 臂全区间 0.520 ⇒ 修复兑现的 e 与 BALL_REST 逐位一致。
#    · `_diag_r119h.py` —— 给「人工验证清单」用的**肉眼场景**：低重力(g=200)+离地 34px 自由落体。
#      速度窗 ⇒ 高度窗 h=v²/(2g)：g=2600 时只有 0.012~2.68px（比描边还细，肉眼无解），
#      g=200 时 0.16~34.8px ⇒ 才落到能看见的量级。实测：A 臂**一次都不弹**（vy 全程无下→上翻转，0 次），
#      B 臂 vImp=111.67px/s → vUp=58.50px/s（**0.524**≈e），首跳顶点 **9.13px**（理论 e²h=9.2），
#      全程弹 **3** 次。判据就写这个对立（A 无翻转 / B 比值∈[0.45,0.60] 且首跳≥5px）。
#    ★负对照（两套都跑过 `backups/index_20260922_R119_pre.html`）：r119d → B 臂慢速带全 0.000
#       ⇒ R119D_ALL_OK False；r119h → 两臂都没翻转 ⇒ R119H_ALL_OK False。**尺子有牙。**
#    ★★本轮最贵的仪器坑（第三次踩「尺子」的同类坑，务必记住）：
#      **绝不能直接写 `body.position.x/y`**。Matter 的 position 是 vertices 的派生量；直写只挪质心、
#      不动 vertices/bounds，而**宽相 Detector 读的是 bounds** ⇒ 球对求解器「原地不动」，会**穿过墙**，
#      并量出 **A 臂 e_eff=−1.000** 这种「改前也绿」的假绿（第一版 `_diag_r119d.py` 就是这个读数，
#      与 `_diag_r119.py` 的 A 臂 −0.14 直接矛盾才发现）。必须走 `Matter.Body.setPosition`
#      （内部 Vertices.translate + Bounds.update）；收速度则再补写 positionPrev=新位置。
#      产品自己的注释就写着这条契约（index.html:2771）。
#      判别法：量到的「物理量」在 A 臂（应复现 bug 的那一臂）也完美 ⇒ 先怀疑夹具没造出接触。
#    ★另一条：`_diag_r119e.py`（逐子步轨迹诊断）第一版忘了设 `window.__L.restFix`，
#      A 臂实际跑的是**修复开的**分支 ⇒ 110px/s 读到 −57.2px/s（=0.52×110）「修前也弹」。
#      ⇒ 凡「唯一变量 = 某个开关」的夹具，**先断言这个开关真的按臂设上了**（读回手臂标），
#        不要靠 SETUP 里「我记得写了」。r119d 的 SETUP 里 `restFix:!!arg.fix` 是对的，
#        r119e 漏了 —— 两个文件对同一物理读出相反结论，根因就是这个漏写。
# ✅ 2026-09-23（R119 收尾第 13 件）`_verify_r63.py` 的 FLAKY 查清并真修 —— **它不是「时序抖动」**：
#    断言原文 `FAIL C1c … y=610.0 推导 577.0 差 33.0px`。两个毛病叠加，都不是产品回归：
#    ① 硬编码旧出厂值（本文件开头那一族第三次咬人）：`exp_eq` 里 k 写死 **50**，
#       R118→100 / R119→150 后推导伸长 2600/50=52 vs 实际 2600/150=17.3 ⇒ **恒定偏 34.7px**；
#    ② R118 把 damp 7.1→0.8（ζ 0.5→0.033）后方块停不下来（衰减时间常数 ≈4.4s），
#       而原判据是「等固定墙钟 2.5s 量一次瞬时 y」= 量**相位**。
#    修：① 推导读页面实际 `stc["ks"]`（判据强度一字不改，同 r74 读 SPR_DAMP 现值的先例）；
#        ② C1c 拆两条，都换成**与相位无关**的量 ——
#           C1c1「没被弹飞」= 自然阻尼下整段峰峰上界 400px（依据：起始偏移 213px，低于 2×213 无意义；
#                 实测 154.6/188.7/203.3/224.7 ⇒ 余量 1.78~2.6×）；
#           C1c2「停在静平衡位」= 夹具临时把 sdamp 调到上限 30（ζ≈3 过阻尼）让它真落定再量
#                 （平衡位只由 k/m/g 定，与阻尼无关）⇒ 实测 542.3/542.5/542.5 vs 推导 542.3，
#                 误差 ≤0.2px（±25px 带宽，100× 余量）。采样窗按物理时间（满 4000ms 收工）。
#        ③ 变异体（弹力通道质量 ×3 ⇒ 静平衡伸长 ×3）⇒ 落定 577.0、差 34.6px > 25 ⇒ FAIL ✓ 有牙。
#        ⚠ 覆盖变化如实登记：C1c2 不再直接守「动态被弹飞」，那一半交给 C1c1。断言数 20 → 21。
#    ★经验：**「套件负载下偶发」是危险结论** —— 同一个脚本两次 core 各红一次，就必须把断言原文
#      抓出来看，不能用「单跑全绿」结案（上一轮我把它归因到 B 组拖拽，判错了）。
# ✅ 2026-09-22/23（R119，**圆的恢复系数兑现**）：`_diag_r119.py` 登记 QUICK+CORE。
#    守卫对象 = Matter 0.20 静置累加分支的「冲量追回（clawback）」：`circleRestitutionFix`
#    在 collisionStart 自己施加 j=−(1+e)·Un/(iA+iB) 并把该 pair 本步 restitution 置 0。
#    判据是**双臂**的（唯一变量 window.__L.restFix）：A 臂 restFix=false 必须复现 bug
#    （minVx > −5，实测 −0.14），B 臂默认必须真反弹（minVx ≤ −20，实测 −39.21）。
#    ⚠ 仪器坑（本轮最贵的一条）：**必须按子步采样**（挂在 beforeUpdate 上）—— rAF 60Hz
#      整段抓不到负速度 ⇒ 会给出「没修好」的假阴性。原因不是修法不灵：滚动球的反弹只
#      存活几子步（法向冲量过球心、对自转零力矩 ⇒ 自转不变 ⇒ 地面摩擦立刻把「倒着走、
#      正着转」的球搓回正转；滚动圆盘撞墙解析解 v_f=((1/2)−e)/1.5·v₀ ≈ 0）。
#      ⇒ 「滚球撞墙会停」是真实刚体物理，不是本轮要修的 bug；本轮修的是「一步内连反弹都没有」。
# ✅ 2026-09-22（R117，**用户拍板的两条回退**）：
#    ① 圆的运动回退到 R91_pre（用户原话：「找到没有分滚动摩擦和滑动摩擦的那一版，然后把这个圆的
#       运动回退回去，用之前的来」）⇒ `highPureRoll` 定义 + stepMatter 调用**整体删除**（R116 §44.1
#       实测定位：高中带自旋的球一撞东西 ω 保留 99.3%→0.2%，根因就是它把真实自旋改写成噪声值）。
#       名单变动：`_diag_r114_roll.py` **移出 QUICK/CORE**（其采样钩子硬包 highPureRoll，缺符号即
#       大声 throw —— 守卫对象已删，「还红的尺子不许留在套件里」，R113 先例；文件保留备查）；
#       `_diag_r114c_ramp.py` **保留**（R117_post 实测仍 PASS：斜面「球能滑下去 >300px/s」的判据
#       在删除约束后依然成立且更有余量，负对照 R114c_pre 仍红 —— 它是有牙的活守卫）。
#       `_probe_r91.py` 组 B1（「推一下就滚」）改大声 **SKIP**（守卫对象没了，覆盖损失如实登记，
#       不许伪造判据填坑）；组 A 新增 A6「highPureRoll 不存在」= R117 结构守卫（负对照 R114c_post 红）。
#    ② R105-7 触底挡板回退（用户原话：「高中模式弹簧被大初速撞击后像完全非弹性＋整体反方向运动，
#       这个也回退回去，弹簧改成之前的模式」）⇒ 撤掉「两端之间 1D 碰撞」，恢复 R78 时代的
#       「两端各自反号绝对轴向速度」。`_probe_r78.py` 的 R78 语义判据逐字保留、R117_post 实测 PASS；
#       `_probe_r105.py` 的 R105-7 组（_diag_r105v）随之失去判据 —— 它已在 KNOWN_STALE（本轮起
#       多一条过期理由：R105-7 组负对照即 R105_springstop_pre 的旧行为，回退后 U-2 判据必然红）。
# 磁盘上确实不存在、但**仍属于应覆盖范围**的套件（缺失由 runner 大声报出）
# ✅ 2026-09-17 深夜：`_verify_r51_matter.py` 已**重建**（T 杆手写通道 14 条断言，
#    覆盖杆自身的出身/质量/重力/积分契约 —— 这些此前在磁盘上零覆盖；判别力经变异测试证实）。
#    MISSING 台账从 17 套降到 16 套。重建是「一轮一套」，别一口气造完 —— 每套都要先跑绿、
#    再做变异测试证明它抓得住，才准登记。
# ✅ 2026-09-18 早晨：`_verify_r58.py` 已**重建**（弹簧 k 的标定通道 10 条断言）。
#    与 _probe_r88 组 D/E 的分工：那边管 SPR_K_MAX 截断 + 并联预算，这边管标定本身
#    （静伸长 = GRAV/k、与悬挂质量无关、L₀ 平移语义、量化台阶）。判别力经变异测试证实。
#    MISSING 台账 16→15 套。
# ✅ 2026-09-18 上午：`_verify_r62.py` 已**重建**（出厂参数派生 + 弹簧不推宿主 + 只剩弹力，
#    15 条断言）。核心是 B 组「弹簧**不推**它自己拴住的字母宿主」——那条 `collideBodies()`
#    手写 SAT 里的 `if(seg.kind==='S'){...continue;}` 此前**磁盘上零覆盖**。
#    判别力：对 R61 基线（宿主跳过落地之前）B1 宿主臂 63.852px vs 0.000px；变异测试
#    （删掉那段 continue）B1 立刻红。R62 当年的 ①默认劲度 与 ④弧端点吸附 已被
#    r58/r75/r76/r84/r88 接管，本套件不重复造第二套夹具（文件头有逐条交代）。
#    MISSING 台账 15→14 套。
# ✅ 2026-09-18 下午：`_verify_r63.py` 已**重建**（弹簧把方块掀翻的水平加速度限幅，
#    20 条断言）。核心 = `springForceOn()` 里 `SPR_AX_G·g·m·max(0.25,hw/hh)·gain` 这段 ——
#    R63b 的 τ 通道注释与 R88⑤ 的 gain 缩放**全都引用它**，而它此前零覆盖（删掉不会红）。
#    判别力（三路交叉验证，全部实跑）：
#      · 变异①「if(GRAV>0) → if(false)」整段关掉 ⇒ 9 红（A1/A1b/A2/A3/A4/A5/A6 + B2/B3），
#        而 A5b(gain=1)/A7(GRAV=0)/C 组照旧绿 —— 该红红、不该红不红；
#      · 变异②「纵横比一刀切 asp=1」⇒ 只红 A2/A3/A4（三条纵横比断言独立有牙）；
#      · 真实前基线 `backups/index_20260913_R62_post.html` ⇒ A/C 组**大声 SKIP**（缺
#        SPR_AX_G / SPR_AY_G 符号，不是 Traceback），B2/B3 **红**：远端块翻 152.5°，
#        现产品 0.06°（差 3 个量级）。
#    MISSING 台账 14→13 套。
# ✅ 2026-09-18 傍晚：新增 `_probe_r93.py`（**R93 契约**：弹簧的连接点每帧钉在物体上 + 弹簧不斜，
#    26 条断言）。用户报的原话是「我知道弹簧现在状态下是刚体，但是有个问题就是弹簧与物体连接后，
#    **弹簧会在与物体的连接面上移动**，但是我要的是它**不移动**，连带着固定点成为弹簧垂直方向的刚体」。
#    根因：refreshSpringGeom 的端点投影会把端点钉在导轨上，而锚点记在宿主上 ⇒ 宿主锚点离开导轨
#    （法向偏移 o）时端点就与锚点分开，那个差值就是「连接点在物体表面爬」。诊断实测
#    （`_diag_r93b_slide.py`）：静止锚+垂直初速 ⇒ **永不衰减**的 ±29.5px 振荡（高中 damp=0，
#    导向力没有耗散通道）；同夹具开重力 ⇒ **恒定 160px**（弹簧画在方块外面）；两端自由 ⇒ 14.2px。
#    修法：`springRailFollow` 里 R66 的「绝对对齐」从**只在拖拽时**升级为**每帧**（只对齐可动宿主，
#    法向速度在无静止/拖拽参考时取可动宿主的**平均** ⇒ 保动量、保 R65 的「整体一起动」）。
#    **本套件与 r64 的分工**：r64 管导轨跟随/复制的几何契约，本套件管「对齐发生在每一帧」这条新
#    契约 + 「不斜」+ 「整体平移不许被清零」三件事；两边都不重复造第二套夹具的语义判据。
#    注意这条契约**没有新符号**可用，所以产品里挂了能力标记 `springRailFollow._r93`（见彼处注释），
#    旧基线靠它**大声 SKIP** A 组、而不是拿旧行为当判据假红。
# ✅ 2026-09-18 傍晚（R94）：新增 `_probe_r94.py`（**R94 契约**，17 条断言）。用户四条：
#    ①「被固定端拴住时，物体只能沿弹簧方向被拖，垂直方向拖不动」；
#    ②「弹簧固定两个物体后，两个物体高度不一致，一个悬空，则会出现一直抖动的 bug」；
#    ③「高中不考虑力矩，弹簧对连接物体的力都施加在重心上」；
#    ④ 审计高中模式弹簧是否符合高中物理定律。
#    ② 的根因（用户澄清是「悬空物体在**垂直于弹簧的方向**不停抖动，带动另一个在地上**穿模**」）：
#    R93 的 springRailFollow 每帧把可动宿主锚点绝对搬到导轨，参考取两端平均时，落不了地的悬空端
#    把支撑端一起拖向自己 ⇒ 支撑端**每帧被按进地面 1.19px**、接触又顶回来 ⇒ **永不收敛的拉锯**
#    （= 用户看到的抖动与穿模）。修法：新增 `railHostSupported(h)`，把「被不可动物支撑」升格为导轨的
#    **参考**（导轨钉在它身上 ⇒ 它自己的校正量恒 0 ⇒ 永不被搬；**仅限 springRailFollow**，
#    且只在「恰好一端被支撑」时生效 —— 拖拽锁定不认它，见下方 ★★★ 边界）；
#    `dragAxisLock` + `dragPtrAxis` 实现 ①（刚性参考只认真固定）。
#    判别力（全部实跑，三个针对性变异体）：
#      · M-a `mut_r94_nopin.html`（去掉「被支撑端钉参考」那行）⇒ **B1 末段 1.1921px/帧 + B2 净空 -1.14px**；
#      · M-b `mut_r94_pm.html`（去掉 stepMatter 每帧摆放的投影）⇒ **A1 Δy=-199.55px**（轴锁失效）；
#      · M-c `mut_r94_broad.html`（轴锁把「压地」也算刚性参考 = R94 第一版）⇒ **A4**（grab.axis 非空、
#        Δy=0.5px）。★M-c 就是下面那条回归的复现体，它与 `_verify_r66.py` 组3 的红法完全一致。
#    ★★★ 靠回归才发现的边界（本轮第三个教训）：第一版把「压在不可动物上（railHostSupported）」
#      也当成**拖拽轴向锁**的刚性参考 ⇒ `_verify_r66.py` 组3 3a/3b **当场变红**（旧运行 pass=23
#      fail=0，本轮首次 core 变成 fail=1，唯一 FAIL 就是它）。该组夹具正是「**两只方块都压地**、
#      水平弹簧相连、拖其中一只向上」= R65/R66 用户明确要求的「拖哪里都一样、整体垂直一起动」。
#      收窄（两处都写进产品注释）：
#        ① `dragAxisLock` 只认 **static / fixed**（用户①原话就是「被**固定**端拴住」）；
#        ② `springRailFollow` 的钉参考改成「**恰好一端**被支撑」才钉，且优先级**低于「被拖端」**；
#           并**撤销**第一版加的「冻结被支撑端」分支 —— 冻结会让整体抬不起来（3b 要 liftB>30）。
#           撤销后 B1 必须量**末段**：初段有落地瞬态，全窗均值 0.0244px/帧（余量仅 2×），
#           末段 0.0000px/帧（余量 24×）。
#    ★测试侧三条教训：
#      (a) 一个「指针 → 位姿」的契约，**写入点有几处就得改几处**。第一版只改了 pointermove 的
#          即时摆放，漏了 `stepMatter` 里**每帧**的摆放（`grab.obj.kind==='W'`）⇒ 后者以未投影的
#          指针覆盖前者，轴锁「看起来完全没生效」。判决实验：强制 axis=(0,1) 后水平拖仍整段位移
#          200px。修法：抽 `dragPtrAxis()` 两处共用，杜绝再次分叉。
#      (b) 测「能拖多远」必须量**拖拽峰值**（`mouse.up()` 之前），不能量松手后：k=50 的弹簧会在
#          500ms 内把 200px 拉伸位拉回去 ⇒ 把「轴锁完全没生效」读成 Δx=17px；反向更险 ——
#          「垂直拖不动」在松手后**永远读到 0**（法向偏移也被拉回）⇒ 假绿整整一版。
#      (c) 判据里别用**只在开头出现的瞬态峰值**（第六例 flaky）：穿透峰值同一条变异体三次跑出
#          -0.99/+0.84/+1.29；改「录制起点搬进 SETUP（recNow）」+「判据用全窗平均净空」。
# ✅ 2026-09-18 深夜（R95，user 否掉了 R93/R94 的方向）：`_probe_r94.py` **扩到 24 条**（组 B 重写、
#    组 D 换夹具），`_probe_r93.py` 夹具改到大学模式。用户原话：
#    「那个悬空抖动还是没有解决，改一个东西吧，高中模式下，如果弹簧是水平的，则两端的连接点可以
#      变动，保证两个物体与地面接触」。
#    根因（诊断 `_diag_r95_relax.py`，两版同一夹具实测）：**水平导轨的法向就是重力方向**，
#    R93 的「每帧绝对对齐」+ R94 的「钉参考」都是拿一根无形竖杆把宿主吊在半空 ——
#    两端都悬空的夹具里 A 落地、**B 恒停在离地 92px 的半空**且每帧被 setPosition 搬 1.26px
#    （改正量与接触/重力逐帧互抵 ⇒ 永不收敛）= 用户看到的「悬空 + 抖动」。位置改正 / 速度清零
#    两条路都不自洽（前者落不了地、后者整块动不了）⇒ 「连接点可以变动」才是唯一正确解释。
#    修法：新增 `springRailRelaxed(B)`（能力标记 `_r95`）= `PHYS_MODE==='high' && |Lk.uy|<1e-3
#    && 没有一端正被鼠标拖`；命中时 `springRailFollow` **只把导轨摆到两端锚点高度的平均**
#    （clamp 进两端宿主都够得着的公共区间）、**不搬任何宿主、不改任何速度**，并且 `stepSprings`
#    里**一并跳过 `springGuideForce`**（它的横向小弹簧在水平导轨上就是竖直力 = 换个法子继续吊着）。
#    保留**拖拽豁免**（R65/R66 的整体抬起是拖拽场景、悬空抖动是静置场景，不重叠）。
#    判别力（三个针对性变异体，全部实跑）：
#      · M-a `mut_r95_off.html`（放松整段关掉，保留 _r95 标记不许静默 SKIP）⇒ **B1/B7 红**
#        （B.y=662.7 = 离地 92px）；
#      · M-b `mut_r95_uni.html`（去掉 `PHYS_MODE==='high'` 门）⇒ **B11 红**（ΔB.y=87.7、|o|=45）；
#      · M-c `mut_r95_alldir.html`（去掉 `|Lk.uy|` 门）⇒ **B10/D1/D2 红**（竖直导轨也被放松）。
#      ⇒ 三处门**各自**被抓 = 每组判据都有独立抓握力。
#    ★★ 本轮最大的教训（第二次印证 R94 那条）：**新功能「放宽」旧判据时，判据的适用面要靠回归
#       重新定界**。R95 一落地 `_probe_r93.py` 当场红 7 条（A1/A2/A3/A4/C1）—— 红得全部正确：
#       它们钉的正是被用户推翻的「高中 + 水平导轨的法向刚性」。处理：该套件夹具从高中挪到
#       **大学 + 手动固定方向**（`BASE.mode='uni'` + `lock:True`），判据/阈值一字未改（大学那条
#       路径 R95 一字未动）；换完**数值与原高中版完全一致**（A1 |o|=0.000、C1 携带比 1.000），
#       且**重做变异测试**仍有抓握力（M1 对齐退回只在拖拽时 ⇒ 红 7 条在 A 组；M2 法向速度一律清零
#       ⇒ 红 4 条在 C 组）。★**换夹具必须重做变异测试** —— 否则你只知道它绿，不知道它还抓不抓得住。
#       `_probe_r94.py` 组 D 同理从水平导轨改到竖直导轨（D1 初速改横向）。
#    ★测试侧两条新教训：
#      (a) **负对照夹具的「水平」必须真水平**：SETUP 默认 ±8px 落差（高中用）在大学模式里会画成
#          斜弹簧（uy=-0.236）⇒ 负对照退化成白测。加 `cfg.level` 后 B11 才能用 |o|（0 vs 45）判别。
#      (b) 峰值/末段的老坑又踩了一次：B11 首版拿「全窗每帧搬动峰值」卡 0.05 ⇒ 实测 3.8688 假红
#          （落地瞬态本来就有几帧大位移）；改**末段均值**转绿，全窗峰值仍打进 info 当观测。
#    ★顺带：`_syntax.py`（逐段 node `new Function` 语法体检）入仓 —— 改完先在本地拦住语法错，
#      别让探针去面对「夹具建不起来」这类误导性现象。
# ✅ 2026-09-18 深夜（R96，**纯 UI 新功能**：工具下拉新增类别「器件」）：新增 `_probe_r96.py`（23 条）。
#    用户原话：「再在左上角下拉框增加一个类别按钮，叫做器件，里面是可以拉出各种器件的，首先第一个
#    叫做弹簧，也就是那个 kx 组成的弹簧可以从这里面直接拖出」。
#    实现要点（**不新造物理**）：弹簧就是 `makeSpring`（= k 与 x 拼出来的那一个，逐字段相同）；
#    `DEVICES` 是一张只有一行的器件表（以后加器件只追加），`placeDevice(id,cx,cy)` 是**唯一创建
#    咽喉** —— 面板拖出、器件模式点画布两条路都走它；默认尺寸 = 水平、自然长度 `SPR_SPAWN_LEN=170`
#    （R87-E 注释里那个「自然长度 170px」）。交互：点「器件」展开 `#dsub` 并武装（与形状行同构，
#    两行互斥），点画布放一个（单击只放一次 = R57 契约）；或**直接从 chip 拖到画布松手**就放下，
#    阈值 6px 区分「点击(武装)」与「拖出(放置)」，丢回浮层上松手 = 取消。
#    落点虚影 = 直接调 `drawSpring`（喂一个桩对象），所以「虚影所见 = 松手所得」是**结构保证**。
#    判别力（三个针对性变异体 + 一个实测出来的产品缺陷，全部实跑）：
#      · M-a `mut_r96_nodrag.html`（chip 的 pointerdown 不再登记 devDrag）⇒ **红 7 条**
#        （C1a/C1b/C1c/C1d/C1/C2/C3/D1），A 组/B 组/D2~D4 全绿 = 断言分组是分开的；
#      · M-c `mut_r96_len.html`（`SPR_SPAWN_LEN` 170→240）⇒ **只红 B2/C1**（长度），
#        **D1（同源）照旧绿** —— 证明 D1 测的是「两条入口逐字段相同」而不是长度；
#      · M-d `mut_r96_noghost.html`（`drawDeviceGhost` 里插 `if(true)return;`）⇒ **只红 C1d**，
#        C1c 照旧绿。★这条是**仪器缺陷自己暴露的**：C1c 原本只数「函数被调用了几次」，
#        挖空函数身体后计数照样 20 ⇒ 假绿。修法 = 再加一把**直接量画布笔迹**的尺子
#        （hook `cvx.moveTo/lineTo/stroke` 攒出每条完整路径；空画布上拖动时每帧唯一一条 stroke
#        就是虚影），于是「起止点 == 器件两端、锯齿振幅 ≈ 8px」可以直接判。通用教训：
#        **「函数被调到了」不等于「东西画出来了」—— 尺子要量到产物，不要量调用。**
#      · M-b（把 `endDeviceOut` 里那句「放下后解除武装」删掉）⇒ C2 红、并连锁 C3 红
#        （残留武装让下一次点「器件」被 toolTap 读成「取消」⇒ #dsub 收起 ⇒ chip 取不到坐标）。
#        这一条不是人为构造的变异 —— 是探针第一版跑出来的**真实产品缺陷**，已修在产品里。
# ✅ 2026-09-18 深夜（R96c，**R96b 的图标反馈**）：`data-tool="device"` 类别按钮的图标从「锯齿折线
#    （想画弹簧）」换成**六角螺母** —— 类别按钮不该拿某个具体器件当符号，稀疏折线在 22px 下会被读成
#    心电波形。★审美判断**没有诚实的机器判据，不许伪造一条**：曾想加 A5「类别图标 ≠ 器件 chip 图标」，
#    但那两串路径在被投诉之前就已经不同 ⇒ 拿坏版本跑照样绿（白测），已删。图标只能靠 `_shot_r96.py`
#    出图 + 人眼（22px 图标要 CSS `zoom:3` 才判得了）。
# ✅ 2026-09-18 深夜（R96c 附带：修掉 `_verify_r57.py` 57-9 的偶发 FLAKY）：core 跑出过一次
#    `{'sp':1,'k':0,'x':0}`（双击解散没生效）。已定性为**墙钟手势在负载下「送不到位」**，与 R96 无关
#    （`_verify_r57.py` 全程不武装工具，R96 新增分支对它全空转）。已排除「夹具在两次点击之间插的
#    evaluate 把页面侧间隔撑过 500ms」（`_diag_r96c_dblgap.py` 实测页面侧 up→up 仅 149~168ms）。
#    改法（**只改测试，判据一个字没松**）：每次点击前重取活坐标；用**产品自己的口径**（`dblState.body`
#    === 该弹簧、`segPointDist < SPR_GRAB`、`gap < 450ms`）自查这一对**送到位没有**；送不到位 ⇒ 重试
#    （≤3 次）；**送到位却不解散 ⇒ 立刻停手报红**。于是 flaky 与真回归被分开：只有后者会红。
#    判别力（两个方向都实跑）：
#      · M-a `mut_r57_nodissolve.html`（把 S 分支的 `dissolveSpring(B)` 挖空）⇒ **57-9 红**，
#        `sp=1`、notes = `送到位`、**只点 2 次**（说明「送到位」这条路上没有回退重试）；
#      · M-b `mut_r57_nodeliver.html`（把 `if(mvdS<14)dsS.t=nowS;` 挖空 ⇒ 第一下永不落账）⇒ **57-9 红**，
#        6 次点击、3 轮全 `没送到位`，最终断言仍红 —— 重试**不能**把真失败洗成绿。
#    ★教训：**变异打错分支 = 假绿**。第一次 M-a 我改的是 `index.html:3792` 那个
#      `if(B.kind==='S')dissolveSpring(B);else splitOne(...)` —— 它对弹簧是**死代码**（S 分支在
#      `3706` 自己走了一遍双击判定并 `return`），结果变异体照样 PASS。改对地方（3706）才红。
#      所以「报绿先怀疑变异没生效」不只是防探针加载错文件，还要**先确认那个写入点在这条路径上真的会执行**。
# ✅ 2026-09-20（R104，**器件精修九项：铰链图标 / 绳虚影弯曲 / 绳·铰链去掉「固定方向」/
#    绳不可拉长 / 铰链刚性不拉线 / 轻质杆连物体 / 高中阻尼语义 / 弹簧吸边中点 / 铰链两体跟随**）：
#    新增 `_probe_r104.py` —— 一轮一台浏览器跑完 A~I 九组（44 条断言 + 1 条外观 SKIP）：
#      A R104-1 铰链 chip = 合页（两耳板 + 贯穿销轴 + 中段小箍；旧「圆环 + 正交双臂」必须消失）
#      B R104-2 绳的**落点虚影**画成弯曲的绳（负对照：len==跨度的产品绳照旧画直线）
#      C R104-3 绳/铰链的「固定方向」条目隐藏 + 点不到（负对照：弹簧照旧显示且真生效）
#      D R104-4 拖绳一端跑 360px，绳**全程不超长**（d ≤ len+1.5）
#      E R104-5 拖铰链一端跑 360px，销**刚性**（稳态 d 中位 ≤2 / max ≤8）＋ 双锚时**不画臂**（墨点=0）
#      F R104-9 铰链连两自由体：拖一个另一个**跟着走**（ΔA、ΔB 都 ≥150px 且相对差 ≤25%）
#      G R104-7 高中模式 springDamp = 2ζ√(k·μ)（**不再是恒 0 的死阻尼**）＋ 默认值真的把振子平息
#      H R104-8 弹簧吸到**边中点**（含死区 >80px 不抢 / 非方框宿主不参与 的负对照）
#      I R104-6 从面板把杆拖到物体上 ⇒ 放下即锚（负对照：周围无物体时 anc 全空）
#    ★本轮病历（三条，都进 INVARIANTS §41）：
#      ① **过约束**（用户④⑤⑨ 的共同根因）：拖拽期的权威摆放是 2(指针钉抓取点) + 2(销钉钉锚点)
#         = 4 个方程对刚体 3 个自由度 ⇒ **无解**。旧 `conPull(allowGrab)` 的「按 1/m 分配」
#         数学上不可能收敛：`_diag_r104p` 逐帧实测 dpost 恒 > dpre（0→10.4、4.8→77.5、240.7→375.4），
#         B.th 一路转到 −72.6°、B.x 在 ±100px 来回跳，整段 dmax=11681（极限环）。
#         正解 = **删掉一个方程**：另一端是铁砧 ⇒ 精确投影 `B.pos += (q−p)`（销钉唯一决定位姿，
#         th 仍自由）；另一端是可动 W 体 ⇒ 把它沿 p→q 搬 `need` ⇒ 本帧 d **恒等于** target。
#      ② 松手瞬间的 d 尖峰（实测 ~126px）：pointerup 把指针速度原样抛出、约束事后追不上。
#         正解 = `releaseConstrainVel`：把速度**先投影到可行域**（铰链只留绕销切向、绳去掉向外径向；
#         另一端可动则同速传递）。修后 dmax 4.8。
#      ③ 绳虚影的「垂度」量纲：`ROPE_GHOST_SAG` 喂给 `drawRope` 的二次贝塞尔控制点，
#         **可见垂深 = sag/2**，26 → 只垂 13px（肉眼看不出）⇒ 改 50（垂 25px，占 110px 弦的 12.5%）。
#    ★★本轮最贵的教训（进 INVARIANTS §41.4）：**判据取瞬态峰值 = 判据取旋转相位**。
#      E1/F1 原先判「逐帧 d 的 max ≤ 2.5」。两个**纯渲染**变异（M2 把绳虚影垂度归零、
#      M6 把 drawHinge 的 bothAnc 门拿掉）竟让这个「纯物理量」假红 —— 渲染路径不可能改物理。
#      用 `_diag_r104u.py`（官方 E 夹具重复 16 次同款拖拽）量清散布后定案：
#        峰值散布 1.217×7 / 1.757×2 / 4.823×1，而单次运行内 d 的直方图主体恒在 ~1.22
#        （例：{'1.22':60,'0.00':22,'1.07':8,'4.82':2}；残差来源 = 两块 80px 板共用销所在那条边，
#        产品自己的 collideBodies 每子步顶开一点点、销钉再拉回来）。
#      ⇒ 判词改挂**稳态样本的中位数**（与相位无关，跨全部分支恒 1.22；紧：≤2.0）＋
#        **稳态 max 上界**（松：≤8，实测最坏 4.83）。瞬态峰值仍原样回报，但**不参与判词**。
#      （同族坑第 7 例；前六例见本文件顶部 ③ / ③′ / ③″ 与本块下方 R88/R58 的记录。）
#    ★F3 收回到**拖动期**判「不瞬移」：松手后那段 53.5px/帧是夹具的销钉落在两板公共边上、
#      方块绕它转到 73° 时几何必然互嵌（真实铰链页片是有厚度的）—— 出厂基线同款（46.75 vs 50.16，
#      逐帧几乎重合）⇒ 不作为本轮判据、只回报。**不冒充成「本轮功能」。**
#    ★仪器盲区（如实登记，与 R103 的 M9 同类）：`_mut_r104.py` 的 **M10**（把
#      `conDragConstrain` 的「另一端可动 ⇒ 搬它」分支关掉）**稳态判据抓不住** ——
#      实测 ΔA/ΔB 与产品逐位相同（232.0/204.3 vs 231.4/204.6）、稳态读数反而更好
#      （1.069/1.425 vs 1.217/1.217），唯一差别是瞬态峰值 6.209 vs 1.217；而瞬态已被判定
#      不可作判据 ⇒ 数学上抓不住。该分支保留的理由改述为：铁砧那一臂承重（M5 证明）+ 可动
#      那一臂给精确语义与快拖余量。详见 `_mut_r104.py` 头注。
#    变异测试 `_mut_r104.py`（9 项，全部「只红期望组」）：M1 销轴 / M2 虚影垂度 / M3 dirlock 门 /
#      M4 绳长 / M5 铰链刚性(期望 E+F，同一行的两个用法) / M6 bothAnc 门 / M7 杆吸附半径 /
#      M8 ζ 归零 / M9 边中点吸附。
#    产品改动：`conDragConstrain`（重写）+ `hostIsAnvil`/`hostMovableByConstraint` +
#      `releaseConstrainVel` + `ROPE_GHOST_SAG` 26→50 + drawHinge 的 bothAnc 门 +
#      `hostMidSnapPoint`/`SPR_MID_ZONE`/`drawSnapMarker` + springDamp 高中分支与标签 +
#      rodTryAnchor 调用 + hinge chip SVG。
#    ★R104 收尾（同日）：CORE 抓到 **3 个真回归 = 1 产品自伤 + 2 条尺子过期**；三条都修完后
#      `bash _reg_all.sh core` = **pass 33 / flaky 0 / fail 0**，其中 `_probe_r104.py` 仍 44/44：
#      ① `_probe_r102.py` D2 —— **真·产品自伤（改产品）**：R104-6 新开的 `kind==='T'` 落地分支
#         `rodTryAnchor(B); …; grab.kind=null; return;` **提前 return 漏了 `dblState.t` 装填**，
#         而 R102 的「双击杆解除锚定」正是靠两次 pointerdown 的时间差 ⇒ 杆从此再也解不开。
#         ★教训：**新加的「提前 return」必须核对它跳过了哪些副作用** —— 只搬 3 行代码，
#           却静默吃掉了另一个功能的全部入口。
#      ② `_probe_r74.py` D2b —— **尺子过期（重写判据，不是放松阈值）**：原判 `dampH==0` 守的正是
#         R104-7 **有意废止**的旧契约（高中②恒 0）。拆成 D2b（③空气阻力仍=0）/ D2b2（`dampH>0`
#         且 ζ=0 ⇒ `dampH0==0`）/ D2b3（滑块=DIV ⇒ ζ=1 ⇒ D 应为默认的 DIV/7.1 倍）——**比旧版更严**
#         （旧版只验「恒 0」，抓不到 ζ 公式被写成常数偏置）。
#         ★顺带修掉一个隐藏的尺子错：`springDamp` 已是三分支签名 `(B,h0,h1)`，旧尺子按一参数调用
#           ⇒ **走的不是产品实际那条路**（μ 被归一到 1）。
#           **通则⑥：改签名／加可选参数的函数，必须先全局 grep 调用点** —— 尺子里「少传参数也能
#           跑」的调用不会报错，只会**悄悄换一条分支**。
#      ③ `_probe_r94.py` B9 —— **尺子过期（夹具隔离变量）**：原判「竖直导轨自由振荡振幅 > 50px」
#         被 R104-7 的默认 ζ=0.71 吃掉（同一夹具 cur 振幅 130.5px → 8.4px）。**导轨机制与阻尼
#         是正交的两件事** ⇒ 夹具新增 `cfg.damp0`（SETUP 里 `S.damp=0`；产品注释明写「ζ→0（滑块
#         拉到 0）= 完全无耗散，理想简谐振荡照旧保留」⇒ 属**产品支持**的配置，不是为了让判据变绿）
#         ＋ B9′ 自证 `S.damp==0`；隔离后振幅回到 122.2px。
#         ★**危害登记**：`8.4 < 50 < 122.2` —— 阈值恰好卡在「隔离／未隔离」之间 ⇒ **B9′ 不可删**。
#         **通则⑦：判据依赖的「默认手感」被有意改动时，先在夹具里把该变量隔离掉再验靶子；
#           隔离必须带自证断言。**
#      ④ **变异活体检验**（改写过的判据不许是橡皮图章；用 `sys.argv[1]` 透传外部 HTML，产品文件
#         不动）：`_dbg_r104x/r74m_zeta0.html`（高中分支 `return 0`，即 R104-7 回退）⇒
#         **只红 D2b2/D2b3**，其余 11 条全绿；`_dbg_r104x/r94m_freeze.html`（在 `stepSprings` 里把
#         dirLock 导轨的**轴向相对速度焊死**，模拟「为了修抖动而冻结导轨」的过度修正）⇒
#         振幅 122.2 → 24.5px，**只红 B9**、B10 仍绿。⇒ 两条新判据都「打中靶子且不误伤邻居」。
#         ★已固化为 `_mut_r104ruler.py`（基线全绿自证 → 变异点唯一性 → 失败条数/靶子双检），
#           一条命令复验：`D:/python3.12.1/python.exe _mut_r104ruler.py` ⇒ `MUT_R104RULER_ALL_OK: True`。
#           **通则⑧：改判据之后必须造一个「命中该判据所守护的失败模式」的变异体来证明它还有牙齿。**
#      ⑤ 备份（只增不减）：`index_20260920_R104_pre.html`(794299) → `_R104_post.html`(822589，
#         九项初落地但含 r102 自伤) → `_R104_final_post.html`(823516，r102 修好后的最终态，
#         md5 6e23ec76833848884271ccd0b4605d74)。
# ✅ 2026-09-20（R105：铰链连两物体仍抖动+穿模 / 弹簧吸边中点 / 杆铰链标记 / 拖杆·拖绳不脱手 /
#    铰链参数「固定铰链」 / ★高中弹簧大初速撞击反常）：新增 `_probe_r105.py`。
#    ⚠ 如实登记：它**不是**单浏览器整轮探针，而是**聚合器** —— 本轮 7 条里有 4 条必须走真实鼠标手势，
#      夹具/GIF 时序/判据形态各不相同，18:55~19:33 已各自成形。代价与逐条登记进 QUICK/CORE 完全一样
#      （同样 8 次浏览器启动），换来单一入口与单一定论。
#    R105-1① 铰链锚点落**碰撞面**（不是墨迹中线）       <- _diag_r105j.py
#    R105-1② 绕销展开 + 阈值两端夹逼（0.97px / 4.4px） <- _diag_r105q.py / _diag_r105t.py
#    R105-2  弹簧吸边中点（真鼠标：要显示、要吸附）       <- _diag_r105c.py
#    R105-3  轻质杆的铰链标记画在**被连接的那一端**       <- _diag_r105a.py
#    R105-4/5 拖杆不脱手 / 拖绳不伸长（真鼠标）           <- _diag_r105b.py
#    R105-6  铰链参数「固定铰链」开关（默认关）           <- _diag_r105d.py
#    R105-7  高中弹簧触底挡板 = 两端之间的 1D 碰撞          <- _diag_r105v.py
#    ★本轮病历（**三条都是仪器缺陷，不是产品退化** ——「同一症状、两种性质」的又一次复现）：
#      ① `_probe_r102.py` D1 **flaky（裸跑 1/3 绿）**，曾被误判为「R105 窗口引入的回归」
#         （错在**对 flaky 判据做单次 A/B**）。真因：夹具 `hp = C_READ.pos` 与 `C_STEP` **同一帧**，读到的是
#         「刚被写入、下一帧就被求解器归位的**瞬时值**」`[670,370]`；R105-2 把已锚端点从角点挑到
#         边中点后，这个瞬时点离锚点 30.09px（> SPR_PAD=15）⇒ 点击落空。旧基线是**侥幸绿**
#         （那时角点本身就是锚点，dmin=0）。修法：放一帧 + 按**当前**端点取坐标 + 新增 **D1a 自证**
#         （落点必须在 SPR_PAD 内）。修后 3/3 稳定绿，dmin=0.325px。
#      ② `_diag_r105t.py` **T5 恒红**：`run()` 里 `__setEPS` 写的是**产品那个全局** `HINGE_UF_EPS`
#         且**会留存**，G0 先把它改成 0.15，而 G1 用 `eps=None` 表示「用产品现值」⇒ G1 实际在 0.15 下
#         跑（量到焊接态 2.6°）。修法：G1 显式恢复 `__install` 存下的 `window.__EPS0`。修后 T5 =
#         171.8°/173.4°、nonzero=0 ⇒ **两段阈值（EPS=2.0 / DONE=0.2）得到重新确认**。
#      ③ `_diag_r105t.py` **T8 约 1/2 假红**：`__rawDepth(bx,by)` 的 `bx/by` 是**从未使用**的死参数，读的是 B 的
#         **当前**位置；两次 evaluate 之间 rAF 会把 B 从 (440,340) 拉回 (440,300) ⇒「远摆」被污染成
#         「近摆」（0.6500）。修法：删死函数，改**同一次 evaluate 内建场景 + 立刻量深度**。修后 3/3：
#         近 0.6500 / 远 0.0000。
#      ★通则⑨（本轮新增）：**扫描/换档类尺子必须显式设置每一档**，不许用「不设 = 用产品现值」表达
#        「这一档等于产品」—— 前一组对同一全局的写入会泄漏过来。要「产品现值」就**存下再恢复**。
#      ★通则⑩（本轮新增）：**夹具写下的几何量，下一帧就会被求解器改掉**。凡是「夹具刚写完
#        就读」的读数（点击坐标、端点、纯几何深度）都必须在**同一次 evaluate 内**取完。
#      ④ `_mut_r102.py` **M3 期望集合漏了 A5**（跨基线非单调 ⇒ 本变异体固有的近阈值抖动，R103 就已如此，
#         **不是 R105 的账**）：M3 恢复杆重力 ⇒ A4 杆掉 418px、A5 的物理前提（杆还在原位）随之消失，
#         实测 dTh 在阈值附近抖（0.043~0.152 vs 阈值 0.1）。处置：A5 补进 M3 期望集合（**A5 对真产品的
#         判力不变**，真产品 dTh=1.183 = 阈值 11.8 倍）。
#      ⑤ `_mut_r102.py` 新增 **M7/M8**（判据活体检验，通则⑧）：M7 解除通道掉死、M8 双击门永不打开 ⇒ 都是
#         **D1/D2 红、D1a/D2a 仍绿**（红来自产品、不是夹具）。矩阵 8/8 `R102_MUT_ALL_OK: True`。
#      ⑥ `_mut_r102.py` 加 **基线透传 + 按名过滤**（`argv[1]` 基线、`argv[2]` 名字片段）—— 跨基线 A/B
#         不必再冒险动 index.html。
#    备份（只增不减）：`index_20260920_R105_pre.html`(824265) → `_R105_mech2_pre.html`(839678) → `_R105_mech2b_pre.html`(848756)
#      → `_R105_springstop_pre.html`(851906) → `_R105_final_post.html`(855465, md5 03f7e6efa604708fb01cb4effe5f481c) = 当前 index.html。
#    ★core 实测（2026-09-20 22:1x）：`bash _reg_all.sh core` = **pass 34 / flaky 0 / fail 0** ——
#      其中 `_probe_r102.py`（D1 修后）与 `_probe_r105.py`（新登记）均 PASS；比 R104 收尾时多 1 套
#      就是本轮新增的 `_probe_r105.py`。13 套 MISSING 是历史缺席（见上面的 MISSING 台账），
#      **pass 数不含它们，不许读成「整个项目全绿」**。
#    ★本轮收尾**产品零改动**：`index.html` md5 仍是 `03f7e6efa604708fb01cb4effe5f481c`（855465）——
#      三处改动全在尺子侧（`_probe_r102.py` D1 夹具、`_diag_r105t.py` G1/T8、`_mut_r102.py` M3/M7/M8）。
# ✅ 2026-09-19（R101，**杆贴地抖动 / 传送带箭头·角度·中间横线 / 器件图标 / ★光滑铰链 + 轻绳**）：
#    新增 `_probe_r101.py` —— 本轮的**整轮探针**，一台浏览器跑完 A~E 五组（一次 900ms 启动），
#    组体**全部 import 自本轮的 diag 尺子**（同 R100 的 `rodlink_group` 做法，不复制第二份）：
#      A R101① 杆平放不抖/不蹦床   <- _diag_r101a_rodflat.py  : rodflat_group
#      B R101② 带面抓力 τ ⇒ 货速   <- _diag_r101e_grip.py     : grip_group
#      C R101④ 传送带中间横线已删   <- _diag_r101f_beltline.py : beltline_group
#      D R101③ 带子角度（45°吸附）  <- _diag_r101g_beltrot.py  : beltrot_group
#      E R101⑦ 光滑铰链 + 轻绳      <- _diag_r101h_devices.py : devices_group（A~J + Z）
#      F R101⑤⑥ 器件图标 —— 外观，**大声 SKIP**（§30.2：不为审美伪造判据；chip 有无/30px
#        由 `_probe_r100.py` 组 C 用 DEVICES 表一一对应来卡）
#    改完必须**重做变异测试**（新功能光跑绿只证明尺子不叫，不证明它抓得住）。
#    本轮 11 个变异体（生成器 `_mk_mut_r101.py`，扫描器见文件头记录）：
#      norope / nohinge / conprojminus / conpullzero / conpullneg（交叉对照，期望无红）/
#      ropebilateral / hingewelded / noropesag / nopin / nochip / straychip
#    ★本轮病历（两条求解器 bug，都进 INVARIANTS §37；都是「代码照跑、语法全绿、肉眼不可见」）：
#      ① `conProj` 冲量符号写成 `J=-vr/kk` ⇒ 每帧把**分离速度翻倍**（绳/铰链主动把两端越推越远）。
#         正解 `J=+vr/kk`。实测竖直悬挂 1.5s 掉 287px、d 从 80 冲到 367.5；两端自由 max d=1323。
#      ② `conPull` 缺 **target** 参数（目标恒 0）⇒ 轻绳一绷直就被当铰链往「两点重合」拉。
#         正解加 target：绳传 `B.len`、铰链传 `0`，且只做「超出多少收回多少」。
#    ★另有两处「尺子过时」（不是产品回归，修尺不修产品）：
#      · `_probe_r100.py` **C1**：R101⑦ 有意新增 hinge/rope 两枚 chip（3→5 枚）
#        ⇒ 断言从「恰好 3 枚」改成「与 DEVICES 表**一一对应**」（还多抓一种：未登记的 stray chip）。
#      · `_probe_r100.py` 组 C 之外，R101③ 有意新增 `beltangle` 参数行 ⇒ D1 白名单已改（上一轮）。
#    产品改动：①地面口径收口 `var ROD_HH=2` + 杆落地不反弹（夹子降级为深穿透安全网）；
#      ②`BELT_GRIP_TAU` 0.02→0.004；③`BELT_ANG_SNAP=45`+`snapAngleDeg`+`setBeltAngle`+`beltangle` 行；
#      ④两滚轮整圆拆独立子路径；⑤⑥chip 图标；⑦`makeRope`/`makeHinge`（**复用 kind='S' + 标志**）
#      + `ropeSolve`/`hingeSolve` + `drawRope`/`drawHinge` + rlen 参数行。
# ✅ 2026-09-19（R100，**器件精修：杆连接 / 图标 / 带子外观与两端拖长 / 球被带走**）：
#    新增 `_probe_r100.py`（六组，共 28 条）。尺子本体：R100① 在 `_diag_r100d_rodlink.py`
#    （`rodlink_group(s,pg)` 供两边共用，**不复制第二份**）；其余五组在 probe 内。
#    组 A 杆能和物体直接连接（G 守卫/A 连接/B 随动/C 解除/D 无锚定对照）
#    组 B 杆只被积分一次（旧 bug：位移比 1:2.05 ⇒ 修后 1.000）
#    组 C 器件 chip 图标 30px（★R101⑦ 起由「恰好 3 枚」改成「与 DEVICES 表一一对应」，见上）；
#        组 D 带子参数面板只有 convspeed（负对照：普通 W 仍四条；R101③ 起带子多了 beltangle）
#    组 E 带子轮廓 = 体育场形 + 两端闭合整圆滚轮（量画布笔迹，不量「函数被调用了」）
#    组 F 两端拖长（几何 + clamp + 槽位角色 + **镜像板三态宽度**）
#    组 G 球被带走（只在「球还在带面上」的采样点上判，见下）
#    ★本轮病历（三条，都进 INVARIANTS §36）：
#      ① `ROD_PAD` 同名覆盖：文件里早有 `var ROD_PAD=0.5`（笔迹外扩，3101 行），新常量撞名后
#         整个运行期都是 0.5 ⇒ 「够近就吸」的 15px 从来没生效。新常量改名 `ROD_SNAP`。
#      ② `setRodEnds` 是**槽位序**（slot0=钉死端/slot1=被拖端，setBeltEnds 的 clamp 靠这个角色），
#         而按端点的代码用的是**索引序**，两者恒反 ⇒ 加了 `rodPlaceEnds` 做唯一换算点。
#      ③ 杆被**积分两次**：`stepPhysics` 的筛子只跳 'B'/'E'/'W'，漏了 'T' ⇒ 与 rodIntegrate
#         叠加（位移比 1:2.05，落体速度约两倍）。位移只归 rodIntegrate。
#      ＋ 带子改长度后碰撞镜像板不跟：`bndHullLocal` 只在 `B.hull` 为空时重算，而 setBeltEnds 是
#        **整数组替换** B.pts ⇒ 缓存凸包指向旧点对象。修法 = 几何真值改写处 `B.hull=null`。
#    ★两条牵引通道各归各的尺子（不许混）：`beltTract` = W-vs-**公式体**（bndHit 手写 SAT）
#      ⇒ 由 `_probe_r99` 管；`beltDragMatter` = W-vs-**W 刚体**（在 continue 交给 Matter 之前补一刀）
#      ⇒ 由本 probe 组 G 管。搞混就会写出「变异体全绿」的假验证：把 beltTract 关掉组 G 依旧全绿
#      （实测 Δx 照样 +445），而关掉 beltDragMatter 立刻 Δx=+0.00、G1/G4/G6 三红。
#    变异测试（分开红）：M1 `mut_r100_a_nohull.html`（去掉 `B.hull=null`）⇒ **只红 F6b/F6c、
#      F6a 仍绿**（＝复现刚修的 bug）；M2 `mut_r100_b_inflate20.html`（镜像板膨胀减 20px）
#      ⇒ F6a/b/c 各窄 40px + G5 红；M3 `mut_r100_c_nodragmatter.html`（关 `beltDragMatter`，
#      即复现用户原症）⇒ G1/G4/G6 红、Δx=+0.00；M4 `mut_r100_d_notract.html`（关 `beltTract`）
#      ⇒ 组 G **全绿**、`_probe_r99` 红（证明两条牵引通道各归各的尺子，见下）。
#    ★组 G 尺子重新定界（放宽旧判据前先查更早的用户要求）：带子只有 260px 长，球被带走 ~154px
#      后**必然**从远端滚出去落到地面。旧判据拿「末次读数」当稳态 ⇒ 量到的是自由落体与地面滚动。
#      用户报的是「球会往回滚」（方向），不是「球永不离开带子」⇒ 判据一律只在球还在带面上时量，
#      并把「确实被带出远端」反过来断言（否则「球被冻住」也能骗过窗口内的判据）。
#      ＋期望高度 = `beltTop − r − 2·BND_INK`（带子镜像板与球体**都**被 BND_INK 膨胀过），
#        实测 559.36 vs 上式 559.35；按名义面 beltTop−r=564 去比会白红 4.6px。
#      ＋落地那几帧 y 在 525~557 之间跳是**弹跳瞬态**（球有恢复系数），按「峰值先问是不是瞬态」
#        只量稳定段（末 3 个在带采样点，实测 |Δy|=0.02）。
# ✅ 2026-09-18 深夜（R99，**传送带器件**）：新增 `_probe_r99.py`（13 条）。
#    ★本轮最能复用的发现（写进 _diag_r99a_belt.py 文件头）：**公式体没有 Matter 镜像**
#      （实测 khasMb=false）⇒ 它与 W 边界的接触只走 collideBodies 里 bndHit 那条**手写 SAT**，
#      Matter 社区那套「给静态体 setVelocity 当传送带」在本页**完全无效**（M0/M1/M2 三组 Δx 全 0.00）。
#      而那条手写通道原本**只有法向响应、没有切向耦合** ⇒ 牵引只能加在 bndHit 那个写入点上。
#    产品改动：beltTract（μ 门控的切向指数松弛，τ=0.1s）+ makeBelt（复用 W 体，自带 μ=0.6）
#      + DEVICES/placeDevice/ghost/chip + 参数 convspeed（内部 px/s，显示 m/s，可为负=反向）。
#    变异测试（分开红）：notract ⇒ B/C/E 红、**D 绿**；nomu ⇒ **只有 D1 红**；noconv ⇒ 只有 A1 红。
#    夹具教训：**落体与安定阶段必须先 conv=0** —— 带速落体会让物块在安定那 1.5s 里被送出带尾
#      （260px/s × 1.5s = 390px > 带长 260），量到的全是「半悬空/已落地」的东西（C2/E2 假红的根因）。
#      且 μ=0 的负对照必须「从静止开始也不动」—— 本页手写通道没有切向摩擦，μ=0 只是不再驱动，
#      原本的速度照样留着（第一版读到 vx=250.7 就误判成「牵引没关掉」）。
# ✅ 2026-09-18 深夜（R98，**轻质杆器件 + 两端长度手柄**）：新增 `_probe_r98.py`（15 条）。
#    尺子本体在 `_diag_r98a_rodhandle.py`（main(html=...)），probe 只是给它套回归认得的名字 —— 不复制第二份。
#    产品改动：① R98-1 `setRodLen`/`rebuildRodMirror` 唯一咽喉（修「改杆长后碰撞镜像板不跟」的既有 bug，
#      ROD_MIRROR_TOL=6，仿 springMirror）；② R98-2 器件入口 rod（DEVICES/placeDevice/ghost/chip）；
#      ③ R98-3 两端长度手柄（rodh0/rodh1 + grab.kind='rodlen' + 6 处冻结门）。
#    变异测试（三个变异点**分开红**）：nofreeze ⇒ B1/B3/C1/C3 红（B2/C2 仍绿：长度对、位置不对）；
#      nohandle ⇒ A1/A2/A3/B0/C0 红；farend（每帧现取远端）⇒ C1/C2/C3 红（B 组水平拖、th 不变所以不红，
#      斜拖的 C 组才抓得住 —— 判据里必须有斜拖那一组）。
#    判据教训（写进探针注释）：端点**编号**在 th 翻 180° 后会左右互换，判「远端不动」必须用**几何身份**；
#      冻结不能靠「SETUP 悬空」验 —— 要按住后注入 grav=null + vy=300 再读，判质心 == 固定端与指针的中点。
# ✅ 2026-09-18 夜（R97，**器件面板体验 + 两条入口参数一致**）：新增 `_probe_r97.py`（10 条）。
#    用户原话：「还有那个弹簧拖出来的应该要和那个拼出来的参数一致」/「且直接用弹簧当做图标，
#    不要再在按钮上写一个弹簧，鼠标悬浮时出现弹簧字样即可」。
#    ① **先量后改**（`_diag_r97_sprparam.py` 把两条路径的 48 个自有字段逐字段对比）：
#       差异 10 个，其中**只有 1 个是独立参数** —— `len`（kx 拼出来=110，＝ `clamp(两字母间距,
#       110,340)` 的**下限**；面板=170＝旧的 SPR_SPAWN_LEN）。`cur/hw/th/_ax/_ay/x/y` 全是派生量，
#       `pop/orbPulse` 是落体动画标记。物理参数 ks/bounc/mass/anc 本来就逐字段相同。
#       ⇒ 修法 = SPR_SPAWN_LEN 170 → **110**（与 kx 拼接实际拿到的那一个逐字段一致）。
#    ② 器件 chip 去掉 `<span class="dvtxt">弹簧</span>`，名称走 `title` 原生悬浮提示 ——
#       至此 `#dsub` 与 `#tsub` 的按钮盒子**逐条 CSS 相同**（都是 46×38 的纯图标方钮）。
#    判别力（三个变异体，红集互不重叠，全部实跑）：
#      · M-a `mut_r97_len.html`（SPR_SPAWN_LEN 110→170，= 回退到 R96 旧值）⇒ **只红 A1/A2**；
#        C1 照旧绿 —— 因为 C1 的期望值也是从同一个常量算的，它管的是「虚影没写死第二个常数」，
#        **不该红**，这正是「不该红的绿」的正对照。
#      · M-b `mut_r97_text.html`（把中文名加回 chip）⇒ **只红 B1/B3**（B3 红是因为真实宽度
#        46→73px）；B2/B4 绿。
#      · M-c `mut_r97_hard.html`（`drawDeviceGhost` 里把 `d.len` 换成字面 170）⇒ **只红 C1**。
#    ★尺子自身的坑（本轮踩到）：`getComputedStyle` 对**隐藏元素**返回的是**指定值**（`width:auto`）
#      而不是用后值（`46px`）。`#tsub` 与 `#dsub` 是互斥的，量其中一个时另一个必然隐藏 ⇒
#      「两行盒子不同」是自己造出来的**假红**。与 §29.5（`display:none` 的 boundingRect 全 0）同族。
#      改法：**各自展开时量各自可见的那个**，比「用后宽度」，不比某个时刻的字符串。
# ★★2026-09-23（R120）**覆盖账的真实规模**（明细与推理见 INVARIANTS §48.1）：
#   以前每轮只看到 core 模式报的 12~13 套，于是「MISSING 13 套」被当成了全部。按名单 vs 磁盘
#   逐档算清之后：
#       档       名单   存在   缺失
#       QUICK     53     51     2   (r65 / r73)              ← R123 重建 r61 后（原 50/3）
#       CORE      62     51    11                            ← R123 重建 r61 后（原 50/12）
#       LEGACY    29      0    29   (R17~R45 全代)
#       MISC       9      0     9
#       并集     100     51    49   ⇒ 49 套不在磁盘上（R120 记的是 50）
#   `legacy` / `all` 模式会把这 38 套一起大声报出来，`core` 模式看不到。
#
# ★★★2026-10-28 盘点（上表的数字是 R123 时点，保留原样作历史；现状见下）：
#   · LEGACY 30 → **2**：27 条文件已永久丢失（R17~R45 全代 + round20~26 + grav_e2e +
#     r41 的 fields/fixes/resize/superpos），且 `_verify_r41.py` 在名单里**重复了两次**。
#     丢失的 23 条已并入 MISSING_HISTORICAL（11 → 34）统一记账，本档只留盘上真有的 2 支。
#     ⇒ `legacy` 从此跑出**真结果**（2026-10-28 实测 pass=2 fail=0），不再是 27 行 MISSING 噪声。
#   · 那 2 支已**并入 CORE**（参数面板是用户天天点的面，却只在没人跑的 legacy 档里）：
#     `_verify_r41.py` 15 条（字母→spec 映射/applyParam/默认值/per-body 隔离/复制继承）+
#     `_verify_r41_phys.py` 7 条（g→GRAV 解析链、scale→碰撞框）。
#   · ★`_verify_r41.py` 修了 4 条**假红**：R133（2026-10-06）在参数面板末尾追加了「运动轨迹」
#     非参数区块，探针 2026-09-24 定型时还没有 ⇒ 按「多一行」误判。改为只数参数行（按标签排除），
#     判据语义与强度一字未动；牙谱四具复跑仍全中（MC⇒M2/M7、MB⇒M10、MD⇒M8）。
#   · ★`_verify_r41_phys.py` 的 P2 三组改 **SKIP**：守的是 R131-34 用户**明确删除**的
#     「v=弹性」语义（index.html:10933 原文在案）⇒ 守卫对象不存在；v→vsize 已由
#     `_verify_r132_10u_vc.py` 守。
#   · 另移除 2 条**从未存在过**的条目：`_verify_r65.py` / `_probe_r73.py`（git 历史、备份目录、
#     全盘皆无同名，也不在 MISSING_HISTORICAL）。QUICK 100→98。
#   · 新增 `KNOWNLOST` 输出：MISSING_HISTORICAL 在案的单列一行，MISSING 只留意外的
#     （混着喊会让真缺失被噪声淹没）。
#   ⇒ 「core 全绿 ≠ 项目全绿」现在是**量化**的：core 全绿 = 50/100 绿。
#   ⚠ 不许拿「LEGACY 是 R17~R45 老时代、没人动过」当免罪符：R85-C/D + R88 把**真弧渲染**
#     重做过（R68 死代码就在这条通道上）、R69 又加了正圆/SI/q·I ⇒ 老时代的**弧/圆/公式**
#     是被改过的，而它们只由 R82/R83/R88-H 组接力守着（接力面窄）。
#   ㊟ 重建顺序（一轮一套，每套必须先跑绿 + 变异测试证明抓得住，才准登记）：
#        ① r61  —— hostClosestPoint 六宿主语义 ✅ **已于 R123 重建**（见下）
#        ② r50_blocks —— 微偏体倾倒的镜像对称 + 抖动<1px + 叠成堆（全库无任何关键词命中）
#        ③ r69  —— 正圆渲染 / SI 单位 / q·I 符号（LEGACY 那 29 套全没了，公式族只剩它）
#        ④ LEGACY 的 r41 弧族 —— 弧是本项目被改动最多、接力面最窄的老通道
#
# ★★2026-09-23（R123）**重建 `_verify_r61.py`** —— 覆盖账 ① 项落地。R124 扩到 **32 条**。
#   依据：R61 轮（2026-09-13）在日志里留下的设计记载（18 条）+ 本台账「① r61 优先级最高」。
#   量什么（A 组 = 单元级纯几何 ⇒ 确定性、无时序、无鼠标）：
#     · A1 六宿主（圆/矩形/三角/横线/竖线/折线）× 48 采样点：返回点**落在墨迹上**且是**最近点**
#       —— 两把独立尺子（探针自写的点到线段距离 / 产品 `inkPointDist`）交叉
#     · A2 null 语义（host=null、dead、场源 kind E/B/q/I）／A3  T 杆／A4  S 弹簧
#       ／A5 字母刚体（框外夹边 + **框内推到最近的边**，含旋转框）
#   D 组（原 3a~3g 的**函数层**）：默认值三处一致 + `paramV` 读**专用字段**
#     ★期望值全部从页面常量派生 —— 当年这组把默认劲度写死成 94，R62 改 180 后整组假红。
#   ★判据设计的两条硬纪律（都来自本轮实测）：
#     ① **最近性用解析式判，密采样只作自证**：第一版拿 200 点密采样当判据，`tri` 读到
#        0.01916px（阈值 0.02）—— 那是**离散化误差**，不是产品问题（与 §48.5 相位网格同族坑）。
#     ② **证 `paramV` 特判必须先把字段改成偏离默认的值**：D4 的 `sk` 半边在「无特判」变异体下
#        照样成立（默认时 `B.ks` 恰好 == `spec.def` = 150）⇒ 光看默认值是**瞎的**。
#   ★未覆盖（同轮如实登记，别读成已覆盖）：1b/1c 真鼠标贴面/不锚定、2a~2d 垃圾桶四路径、
#     3a~3g 的**「在真实滑块上拖值」**那半条（「点『默认』复位」那半条 R124 已补，见下）。
#   变异体（生成器 `_mk_mut_r61.py`，**四具**均**不入册**）：M-A 不吸附 / M-B 不推边 /
#     M-C 无 k·L₀ 特判 / M-D 面板闭包共享 ⇒ 红集 **{A1×6} / {A5-center, A5-rot} /
#     {D4, D5, D6} / {D8, D9, D10, D11}**，两两互不重叠。
#
# ★★2026-09-23（R124）**面板「默认」按钮的闭包共享缺陷（真产品 bug）** —— 见 INVARIANTS §52。
#   用户原话：「那个弹簧出生也不是110啊，我这里显示的是0.423，并且点默认也没变化」。
#   · Q1（0.423）**不是缺陷**：`SPR_SPAWN_LEN=110`px，面板走 SI 通道 `显示值=内部值/siK`、
#     `PX_PER_M=260` ⇒ `110/260 = 0.4231 m`。与 `PARAM_DEFS.slen.def=170` 是**两个不同的量**。
#   · Q2 **是真 bug**：`renderParamPanel` 里 `var spec=PARAM_DEFS[ids[i]]` 是**函数作用域**，
#     而 `dflt` 的 handler **直接闭包引用它** ⇒ 循环结束后 `spec` 停在**最后一行** ⇒
#     面板上**每一行**的「默认」都只改最后一行（弹簧面板只动 sdamp、W 体面板只动 wair）。
#     修法 = 同款 IIFE 捕获本行 `spec2`（`index.html:6643`）。
#   · md5：pre `57244394bc4bd3b842f7ae37d097a3b9` → post `74aa74ae5794f4b164b56d201d3871b6`。
#   · 守卫：`_verify_r61.py` **D8~D11**（真实鼠标；**先 arm 成非默认值**，否则判据是瞎的）
#     ⇒ 该套件 28 → **32 条**。
#   · **A/B 双臂实测**：
#       臂 / 结果
#       `backups/index_20260923_R124_pre.html`（真实旧产品）⇒ D8/D9/D10/D11 **FAIL 4 条**（其余 28 绿）
#       `_mut_r61_D_specclosure.html`（合成变异体）      ⇒ 同样 **FAIL 4 条**（红集一致，互相印证）
#       `index.html`（修后）                              ⇒ **32/32 绿**
#   · ★我预写文档猜「D11 在缺陷下必然绿（负对照）」—— **猜错了，实测也红**。
#     教训：「不该动」型判据**不等于**负对照；要问「在缺陷下它会不会也动」，会动就是正探测器。
#   · 终态回归 `_core_r124.log`：**pass=54 flaky=0 fail=0 stale=1**（R122 的 53 + r61 由 MISS 转 PASS）。
#     ★上一轮 `_core_r123.log` 因我在跑动中途改产品而**作废**，已改名 `_core_r123_VOID.log` 留痕。
#
# ★★2026-09-23（R125）**同上那句话的**第二条**通道：参数表 `def` 的 `var` 提升坑** —— INVARIANTS §53。
#   起因：用户 R124 之后**仍**报「点默认按钮雀食没反应，也不退回去」，并明确指向**工作文件**。
#   ⇒ 第一件事不是怀疑用户没刷新，而是先假设**我上轮漏了通道**（「同一句话的 bug 有几个通道？」）。
#   · **我漏在哪（结构性盲区）**：R124 的 D8~D11 拿 `paramRows` 枚举行，而 `renderParamPanel` 对 W 体有
#     独立分支（`wbounc`/`wfrict` → `appendPairRow` 后 **`continue`**，**不登记进 `paramRows`**）
#     ⇒ μ / e 两行（W 体面板的**头两行**）对那把尺子**结构性不可见**。
#     ⇒ 本轮仪器改成**遍历 DOM**（`#prows > .prow`）。★教训：拿产品内部登记表枚举 UI = 用可能不全的清单当尺子。
#   · **扩面实测（含否定结果）**：9 类器件（W-rect/circle/poly、spring、rope、rod、belt、hinge、ground）
#     × 全部行，逐行 arm → 真实鼠标点「默认」→ 看是否回到 `spec.def`：
#       通用行全部正常；W 体 μ/e（R124 盲区）**正常**；铰链「固定铰链」行**本来就没有**「默认」按钮（是开关）；
#       ★**地面「长度 length」行坏了**：arm 290 → 点「默认」→ **60**（量程下限），不是 260。
#   · **根因**：`gndlen` 的 `def:GROUND_SPAWN_LEN`，而 `var GROUND_SPAWN_LEN=260;` 声明在 **11644 行**、
#     `PARAM_DEFS` 在 **5999 行** ⇒ 字面量求值那一刻它是 `undefined`（`var` 只提升声明不提升赋值）
#     ⇒ `applyParam` 入口 `val=+val||0` ⇒ 0 ⇒ 夹到 `GROUND_MIN_LEN=60`。
#     ★★这是 **R102 在 `CONV_DEF` 上踩过的同一个坑、当时还留了注释，但只搬了那一个常量、没做全量扫描**；
#       R108 加地面参数时又踩一遍。⇒ 不是谁粗心，是**缺一把全量的尺子**。
#   · 修法：把 `var GROUND_SPAWN_LEN=260;` **前移**到 `PX_PER_M`/`CONV_DEF` 那一区（现 5977 行），
#     原位留指针注释（写明「别再声明回去，全文件唯一真源」）。
#     md5：pre `74aa74ae5794f4b164b56d201d3871b6` → post `1ada4d96717c4822aa6185ed32a50060`。
#   · 守卫：`_verify_r61.py` 32 → **34 条**
#       D12 全量审计——参数表里**写了**的 min/max/step/siK/def 运行时必须都是 number
#           （★「字段没写」是**合法缺省**如 siK，不算缺陷；只把「写了却 undefined/NaN」算缺陷）
#       D13 地面「长度 length」行 arm → **真实鼠标**点「默认」→ 必须回 `GROUND_SPAWN_LEN`
#   · **A/B 双臂**：真实 pre 备份 ⇒ **{D12,D13} 红**；合成变异体 M-E（把声明搬回后半，**两处**替换）
#     ⇒ **同样 {D12,D13}**；修后 ⇒ **34/34 绿**。五具红集两两不重叠：
#     {A1×6} / {A5-center,A5-rot} / {D4,D5,D6} / {D8~D11} / {D12,D13}。
#   · ★**本轮我自己的仪器也错了一次**（如实记录）：第一版按 `.plab` 文本反查 key，而全文件有 **3 个标签
#     被两个以上参数共用**（`质量 mass`→mass/rodmass/wmass 等）⇒ 杆面板上把 `rodmass` 行解析成 `wmass`
#     ⇒ 报**假红** `rod/wmass NO-REVERT`。识破线索：**显示值 1 kg 与 paramV 读数 1.3 自相矛盾** ——
#     两把尺子打架先判哪把坏了。改法：key 取**行序 = `paramDef()` 的 ids 顺序**。
#   · 终态回归 `_core_r125.log`：**pass=54 flaky=0 fail=0 stale=1**（与 R124 持平 ⇒ 改动无回归）。
#
# ★★2026-09-23（R126）**「默认 ≠ 出生」的第三条通道 + 把「默认 = 出生」做成不变式** —— INVARIANTS §54。
#   起因（用户原话）：「你这个弹簧的默认长度和初始长度不一致啊，**肯定以初始长度为准啊**」。
#   （我在 R125 收尾时预告过「弹簧『默认』回的是滑块占位 170px、不是出生 110px，要改你说一声」⇒ 用户拍板改。）
#   · **一句话三个通道**（穷举，不修一半；用新仪器 `_diag_r126a.py` 逐行实测 9 类器件）：
#       ① `spring/slen`  出生 110px(0.423 m) → 点默认 170px(0.654 m)   ← 用户报的
#       ② `rope/rlen`    出生 110px(0.423 m) → 点默认 170px(0.654 m)   ← 同一病理，用户还没报
#       ③ `W-circle/wbounc` 出生 0.52(`BALL_REST`) → 点默认 0          ← **默认值不可能是个常数**
#       其余 22 行全部一致 ✅
#   · **根因**：①②= **同一个语义两处真源**（`index.html:10766` R97 的注释明写「把默认改成 110，两条入口
#       的默认参数就完全一致」，但它只改了**出生**那半条 `SPR_SPAWN_LEN`，参数表 `def` 留在 170）；
#       ③= 读数按本体分派、而「默认」按钮写**静态** `spec.def`（同一语义两处表达式）。
#   · **修法**：① 出生尺寸常量区（现 5989~5992，**在 `PARAM_DEFS` 之前**）收齐
#       `SPR_/ROPE_/ROD_/BELT_SPAWN_LEN`，原位改指针注释；② 参数表 `slen/rlen/rodlen.def` 改成**引用常量**
#       （不再出现 `def:170`）；③ 新增 `wBouncDef(B)` + `paramDefVal(B,spec)` 作**唯一分派点**，
#       **6 处「回默认」写入**全部接过去。md5：pre `1ada4d96…` → post `9f498a6ec82541094aab32a0d75c50db`。
#   · 守卫：`_verify_r61.py` 34 → **36 条**：**D14 结构性**（`{slen,rlen,rodlen,gndlen}.def` 必须**逐位等于**
#       对应 `*_SPAWN_LEN`；只读常量、不点鼠标，漂移在行为可见之前就红）+ **D15 黑盒**（出生读数 → arm →
#       **真实鼠标**点默认 → **逐位**回出生读数；一个内部字段都不读）。
#   · **A/B 双臂**：真实 pre 备份 ⇒ **{D14,D15}**；合成变异体 M-F（`slen.def` 写死 170）⇒ **同样 {D14,D15}**
#       （逐条一致）；M-G（只回退通道③）⇒ **{D15}** 且明细里**只有 `W-circle/wbounc`**（证明独立有牙）。
#   · ★**变异体全部重测**（产品常量一变，红集就会移动 —— 不许沿用旧记录）：
#       M-A {A1×6}｜M-B {A5-center,A5-rot}｜**M-C {D5,D6}**｜**M-D {D8,D9,D10,D11,D13,D15}**｜
#       **M-E {D12,D13,D14}**｜**M-F {D14,D15}**｜**M-G {D15}**。
#       ⇒ M-D 由 4 条扩到 6、M-E 由 2 扩到 3（**新判据多抓到的**）；**M-C 由 3 条缩到 2** ——
#         把 `slen.def` 与出生值对齐后 **D4 的牙被移走了**（判别力全落 D5/D6）。红集是会移动的，不是档案。
#   · ★**本轮我的仪器错了两次**（都靠「先量后改」抓出来）：
#       (a) v1 拿**静态** `PARAM_DEFS[k].def` 当期望值 ⇒ 修完①②后圆的弹性**必然假红**（那行本就不是常数）
#           ⇒ 判据改**纯黑盒**（点进去多少、读出来多少）。
#       (b) D15 **时红时绿**（1/6 次：出生 0.52 → 点后 0.55 = arm 值，点击没落地，**无页面异常**）。
#           逐项**否证**：按钮位移 0.00px（400ms 与 1.6s＋下落中）、元素身份未被重建；
#           两条「冻结世界」手段实测**都无效**：`timing.timeScale=0`（产品**直接**调
#           `Matter.Engine.update(MW.engine,1000/240)`，见 `index.html:10230`）、`MW.engine.enabled=false`
#           （400ms 仍位移 145px）。**正解 = 静场**：先把本体**钉成静态**（`Body.setStatic`）⇒ 5/5 稳定，
#           且重试次数**全是「试1次」**（有界重试只是保险，**次数原样打印**，不偷偷兜底）。
#   · 终态回归 `_core_r126.log`：**pass=54 flaky=0 fail=0 stale=1**，且与 `_core_r125.log`
#     **逐条 diff 完全一致** ⇒ 本轮改动零回归。覆盖账不变（`_verify_r61.py` 在册）。
# ★★2026-09-23（R127）**补齐复合体惯量合成**（`segCompound`：trough/tub/ring/arc + 开链笔画）
#   —— 还的是 §50.5 的欠账，INVARIANTS §55。用户原话：「然后按你说的做，继续」（授权先做这条）。
#   · 根因（**两条错一起犯**）：Matter `Body.setParts` 合成**根**惯量走 `_totalProperties`，
#     `properties.inertia += part.inertia` —— **只是把各 part 的 `inertia` 相加**，
#     **漏掉平行轴项** `Σ m_i·d_i²`（`d_i` = part 质心到根质心）；而每个 part 的 `inertia` 又是
#     「纯几何惯量 × `Body._inertiaScale`(=4)」（`Body.setVertices` 里的库默认）。
#     ⇒ 根 = `4·Σ I_cm`，物理值 = `Σ I_cm + Σ m_i·d_i²`。
#   · 实测基线（`_diag_r122c.py`，`R127_pre`）**根 lam**（= 根 I / 完整物理 I）：
#       trough(32 parts) **0.8108**（平行轴占 79.7%）｜tub(46) **0.6087**（84.8%）｜
#       ring(48) **0.0130**（**99.7% ⇒ 偏小 77 倍**）｜arc(21) **0.0434**（98.9%）
#     **逐 part lam 恒为 4**（`_inertiaScale` 本身）。
#   · ★数值对账（证明「根就是 Σpart.inertia、确实没有平行轴」，不是猜的）：
#       缺口 `1−0.797 = 0.203` ⇒ `0.203×4 = 0.812 ≈ 实测 0.8108` ✓ 同理 tub `0.152×4=0.608` ✓
#   · 修法 = §50.5 的四步（★R127 实测**推翻了其中一条的理由**；代码 = `index.html` 的
#     `segCompoundInertia`，插在 `segCompound` 之前，`segCompound` 首行改为
#     `if(parts.length>1)return segCompoundInertia(Matter.Body.create({parts:parts}));`）：
#       ① 逐 part 撤 scale（`p.inertia / Matter.Body._inertiaScale`）—— **不是行为必需**；
#       ② 根按**平行轴**重新合成 `Σ(I_part + m_i·d_i²)` —— **这一步才是行为真源**；
#       ③ 必须在 `Body.create({parts})`（内部走 `setParts`）**之后**写 —— 否则被 `_totalProperties` 的 Σ 覆盖；
#       ④ `Body.setInertia` 同时写 `inverseInertia` ⇒ 求解器那一侧跟着变。
#   · ★★**本轮最重要的一条纠正（源码级，已作废两处旧断言）**：§50.5 / R79 / R82 都写着
#     「求解器读 **part** 的 `inverseInertia`」——**从源码看是错的**：`Detector` 交给 `Collision` 的
#     确实是 part（`i.bodyA.parent`），但 `Pair.update` 立刻折回根
#     （`var a=t.parentA,s=t.parentB; e.inverseMass=a.inverseMass+s.inverseMass; e.friction=…`），
#     `Resolver.solveVelocity` 也只取 `g=collision.parentA / x=collision.parentB`、
#     力矩臂 `L=顶点−g.position`（量自**根**）
#     ⇒ **求解器读的是【根】的 `inverseMass / inverseInertia / friction`，part 只提供几何。**
#     ⇒ ① 保留的理由只剩**口径一致性**（part 若留 4 倍，任何读者/重组成员拿到的就是 4 倍值）；
#       判据 `P*` 守的是这条一致性，**不是**「求解器那一侧」（文案已改）。
#   · ★★**首跑踩坑（已固化成一具变异体，别改回去）**：`_inertiaScale` 是 **`Matter.Body` 上的模块级静态**
#     （源码 `Body._inertiaScale=4`），**不是体实例属性** ⇒ 写 `p._inertiaScale` 读到 `undefined`、
#     `||1` 一兜底 `Ip` 就等于 `p.inertia`（已含 4 倍）⇒ ① 退化成**空操作**，而 ② 照旧把平行轴叠上去
#     ⇒ 根变成 `4·ΣI_cm+Σm·d²`（**超调**）。实测过这个错：trough **1.6081**（=4×0.203+0.797）、
#     tub **1.4565**（=4×0.152+0.848）逐位吻合，且**逐 part lam 仍是 `[4,4,…]`**——那就是「① 没生效」的铁证。
#   · 修后（同一把尺子）：**根 lam 与逐 part lam 全 = 1.0000**（四条手臂、逐 part 抽 8 个）。
#   · 顺带加严与扩臂：**逐 part 采样上限 3 → 8**（`_diag_r122a.PROBE`，前 8 个已跨越整圈）；
#     **新增 `arc` 手臂**（21 parts，平行轴占 98.9%）；`_diag_r122c.py` 原来那句「复合体只打印不判」
#     **已过期**，现改为**真判** —— 判据 4 条 → **12 条**（D0 + Grect/Gtri/Gcircle + 4×(H 根, P 逐part)）。
#   · ★探针缺 A/B 能力（纪律要求「探针必须透传 argv[1] 基线」）⇒ 本轮给 `_diag_r122c.py` 补上
#     `[基线.html]` 入参（缺省 `index.html`），否则「量变异体却量到产品」。
#   · 变异体（生成器 `_mk_mut_r127.py`，**三具**、均**不入册但也不删**）——红集**两两不重叠、各有牙**：
#       M-H `_mut_r127_H_nocall.html` 摘掉调用（回退 R127）⇒ FAIL **8** = {H*,P*} 全 8
#           ★与真备份 `R127_pre` 的红集**逐条一致**（真备份 FAIL 8，同样全 8）⇒ 互相印证
#       M-I `_mut_r127_I_nopart.html` **只改根、不写 part** ⇒ FAIL **4** = {Ptrough,Ptub,Pring,Parc}
#           ★H* 全绿、只有 P* 红 ⇒ 证明 P* 与 H* **不是复读机**、各有独立靶。
#             ⚠️ 但**不许**把它读成「只改根 = 物理上没修」—— 那是本轮**已推翻**的旧断言
#             （求解器读的是根）。准确说法：M-I 只破坏了**逐 part 口径一致性**，
#             而**行为不变**。这条红集恰恰证明 `P*` 守的正是那条一致性、不是行为。
#       M-J `_mut_r127_J_scale.html` 读成 `p._inertiaScale`（首跑实盘错误）⇒ FAIL **6** =
#           {Htrough,Htub, Ptrough,Ptub,Pring,Parc}
#           ★如实记录一处**没抓到**：M-J 的 `Hring`(1.0098) 与 `Harc`(1.0325) 落在 ±10% 容差内 ⇒ 绿。
#             原因不是判据写松了，是**偏差量本身**只有 +0.98%/+3.25%（平行轴占 99%+ ⇒ 超调量 ≈3×I_cm
#             只占 0.3%×3）⇒ 这个量级没有哪把尺子能在不误伤的前提下抓住；该变异体由 P* 与 trough/tub 的
#             H* 抓住，结论不变。
#   · 覆盖账：`_diag_r122c.py` 仍在册（QUICK + CORE），**判据变多、覆盖变宽**；`_diag_r122a.py` 仍**不入册**
#     （定位仪器：判据期望 lam=4，修好后必然红），`_mk_mut_r127.py` / 三具变异体不入册；
#     新增 `_diag_r127d.py`（**定位仪器，不入册**，末行只报 `R127D_DONE`）。
#
#   · ★★**首跑回归暴露的一处真实后果（不是缺陷，是物理变对了）**：`_probe_r72.py` 由 PASS→FAIL，
#     失败项是 **G1/G2/G3**（R72 用户需求「圆弧自由落体停稳后自动吸附地面」），**与 B 组无关**：
#         pre  `R127_pre`：`_snapped=True`  倾角 **+0.001**  墨迹下缘 719.90（地面 720）间隙 **+0.10px**
#         R127 现产品   ：`_snapped=False` 倾角 **−3.142**  墨迹下缘 721.09 间隙 **−1.08px**
#     取证 `_diag_r127d.py`（A 臂 = r72-G 逐字复刻，8s 时间线）：
#         pre  ：I=**166.41**，落地后停在近水平，**t=0.74s 吸附成功**（末态 切线 −1.5°）
#         现在 ：I=**13962.6**（**84 倍**），落地后**滚翻 180°**（t≈1.0 已 −1.845，t≈1.4 到 −3.141），
#                **t=1.55s 起 |v|=0 完全静止却从未吸附**；卡住的门 = **够平**（最低点局部切线 **−57.3°** ≫ SNAP_A=9°）
#     ⇒ 结论：**吸附功能本身没坏**。同一份仪器里两条**正对照都吸附成功**：
#         B 臂（不倾斜、离地 15px）⇒ snapped=True、th=−0.000、gap=+0.11（切线 +1.5°）
#         C 臂（倾斜 0.35 rad、离地 15px）⇒ snapped=True、th=−0.209
#        （C 臂原设计想当负对照，结果**也吸附了** —— 因为门判的是「最低点**局部切线**」而不是本体倾角，
#          摆动过程会扫过近平位姿。如实记录：C 是**第三个正对照**，不是负对照。）
#     物理核对（解析式）：细圆弧绕自身质心 `I_cm = mR²(1−(sinα/α)²)`，α=1.045 ⇒ `0.316·mR²`；
#       代入 `I=13962.6`、R≈115px ⇒ m≈3.3，与该「240px×4.65px 墨带」的质量量级相符
#       ⇒ **新的根惯量就是物理值**（另有 `_diag_r122c.py` 用顶点解析式独立复算，lam 逐位 1.0000）。
#     ⇒ 于是「高空斜落的弧会翻过去」是**惯量变对之后的真物理**（旧的 84 倍偏小把它按住了）。
#       ★用户 2026-09-23 拍板：**保留这条物理**（它是惯量变对之后的真物理、不是缺陷），
#       由工作台**重建 r72-G 夹具**为「姿态稳健的落低吸附」臂 —— 见下面「R127 收口（续）」。
#     ⚠ 同时纠正一处口径（已在产品注释/探针文案里改）：`_probe_r72.py` 的失败明细行是
#       **两空格缩进**（`  FAIL …|`），本脚本的 `grep -iE "^FAIL|Error|Traceback"` **抓不到**它
#       ⇒ 首跑日志里 `FAIL _probe_r72.py` 后面一条明细都没有。查这类探针要手跑。
#   · `_probe_r77.py` 转 FLAKY：**与 R127 无关，已证**。① 它的夹具只用
#     `mkBoundary(…,{shape:'circle',…})` 与方块，**根本不经过 `segCompound`**；
#     ② A/B 各 2 次：现产品 B5 末窗/首窗 **0.9633 / 0.9706**（离散度 3.75% / 2.99%，控制段 E ≤1.15·E0c），
#       `R127_pre` **0.9191 / 0.9961**（离散度 **16.04%** / 2.18%，控制段 E 最大 **1.92·E0c**）
#       ⇒ **两把基线都在这条量上不稳**（pre 的离散度还更大），首跑那次 1.5089/37% 是罕见离群。
#       登记为**新观察到的 flaky**（旧台账只写了 r88）。
#   · 终态回归（`_core_r127.log`，**注释纠正后**的冻结态，md5 `cef202a81cd7434a97d8e18e6b2eaab5`）：
#       mode=core  TOTAL **pass=53 flaky=0 fail=1 stale=1**
#     与 `_core_r126.log`（`pass=54 flaky=0 fail=0 stale=1`）逐条比对：**唯一差异 = `_probe_r72.py`**
#     （PASS→FAIL）。r77/r88 在首跑各 flake 一次、终态这一次都是首跑绿 ⇒ 那两条是**偶发**、不是持续回归。
#     首跑（注释纠正前，md5 `63550949…`）留档 `_core_r127a.log`：`pass=51 flaky=2 fail=1 stale=1`。
#   · 补量：**手绘开链笔画**（`_diag_r127e.py`；夹具走 `mkBoundary(pts,{shape:'poly',closed:false})`
#     = `index.html:12357` 手绘提交路径）—— 这才是**用户每天在用的那一类**，旧口径也偏得最狠：
#       长直线 420px（21 点/20 parts，平行轴占 **99.6%**）：pre 根 I **527.209**（lam **0.0154** = 偏小 **65 倍**）
#                                                        → R127 **34149.347**（lam **1.0000**）
#       V 形（21 点/20 parts，74.5%）：pre lam **1.0186**（★**巧合**：4× 恰好抵掉缺掉的平行轴）→ 1.0000
#       短笔画 60px（5 点/4 parts，88.8%）：pre lam **0.4473**（偏小 2.2 倍）→ 1.0000
#     ⇒ **口径**：旧值 = `4·ΣI_cm / 物理`（**两个因子相乘**：4 倍放大 × 缺平行轴的缩小）
#       ⇒ 误差**不是单向偏小**：越摊开越偏小（长直线 65 倍）、越紧凑越趋近 4 倍、
#         个别形状（V 形）因两因子相消而**恰好 ≈1** ⇒ **不能按「形状名单」判有没有问题，只能按口径算**。
#
# ---------------------------------------------------------------------------
# R127 收口（续）—— 2026-09-23 晚：`_probe_r72.py` G 组**夹具重建** + 五具打靶变异体
#   （用户原话：「继续，按你的推荐来」= ①保留物理 ②换姿态稳健的落低吸附臂 ③造变异体证明新夹具仍有牙）
#
#   ① 换臂（构型选自 `_diag_r127f.py` 的 8 种矩阵，两条基线各跑一遍后挑的**跨基线稳健**那一档）：
#      旧臂 = 默认深弧 + 0.35 rad + ~430px 高空（R127 后滚翻 180° 属真物理）
#      新臂 = **浅弧**（`shapeArcPts(700,200,140,90,1.0,Math.PI-1.0)`）+ 净空 **120px** + 倾角 **0.12 rad(6.9°)**
#      实测（两条基线都全绿）：现产品 峰值|v|=13.00 / `_snapped`=True / th=**−0.018** / gap=**−0.00**
#                             `R127_pre` 13.00 / True / **+0.000** / **+0.04**
#      · 保留 6.9° 倾角：不吸附就会歪着停住 ⇒ G3 才不会退化成「它本来就是平的」。
#      · 净空 120px：太小的话产品每帧的安定判据（`|v|²<0.25`）在**第 0 帧**就成立 ⇒ 加 **G0** 自证落体。
#
#   ② 判据 G0~G4（`_probe_r72.py`），以及**每一条的牙**（`_mk_mut_r72g.py` 五具，全部不入册、不许删）：
#       G0 夹具自证：落体峰值 |v|>5px/子步 —— 防夹具退化成「放上去就吸」
#       G1 触发吸附（`_snapped`）—— **唯一能抓住「这条通道整个没了」的判据** ⇒ **M-K 打红**
#           M-K `_mut_r72g_K_nosnap.html`：摘掉 `10276` 的 `if(snapWToGround(B))B._snapped=true;`
#           ⇒ 红 **G1 + G3**（`_snapped=False`，末态 th=**0.052**）。★精准打靶：拖拽松手那条
#           吸附路径（`4805` 的 `snapWToGround(B,true)`）**原样未动**。
#       G2 末态贴地 —— **弱判据**（重力兜底）：M-N/M-P 末态 gap 仍是 −0.00 ⇒ **打不红**。
#          保留它只因它描述的是用户看得见的末态现象。
#       G3 末态摆平 —— 对**有后果**的形态有牙：
#           **M-M** `_mut_r72g_M_skew.html`（`10391` 多转 1.2rad = 把物体搬歪）⇒ 红 **G3**（th=**−0.112**）
#           M-L（摘掉 `10391` 摆平）⇒ **全绿**。★判读：**行为等价变异体** —— 浅弧落在平地上，
#            重力自己就会把它摆平（末态 th=−0.006）⇒ 用户看不见差别 ⇒ 绿是**正确的**，不该抓。
#       **G4**（本轮新增）吸附**动作本身**写下的竖直位置 —— 补 G2 的弱：
#           **M-N**（`10395` +40px）⇒ 红 G4，瞬间 gap=**−40.00px**（末态 G2 却 −0.00）
#           **M-P**（`10395` +200px 深埋）⇒ 红 G4，瞬间 gap=**−200.00px**（末态 G2 仍 −0.00）
#           ⇒ 产品/pre 瞬间都是 **0.00px**，跨基线一致。
#
#   ③ ★★本轮**撤掉的一把坏尺子（如实记录）**：曾加过 **G5 = 吸附瞬间的姿态**，实测
#       现产品 −0.017（绿）vs `R127_pre` **−0.271**（红）—— **同一段吸附代码**只因惯量不同而翻面。
#       根因：它测到的是「吸附写入 + 吸附后一帧物理」的混合物，而**姿态**这一维会被重力矩继续改写
#       ⇒ 跨基线不稳 ⇒ 按「两把尺子打架先判哪把坏了」判定 **G5 是坏尺子，撤**。
#       姿态这一维的牙交给末态 G3（对搬歪形态有牙，见 M-M）。
#   ⇒ 一句话：**G1 是主判据；G3 管「搬歪」；G4 管「搬错竖直位置」；G2 只作现象描述；G0 夹具自证。**
#
#   ④ 收口后的**终态回归**（`_core_r127b.log`，产品 md5 仍 `cef202a81cd7434a97d8e18e6b2eaab5`）：
#       mode=core  TOTAL **pass=53 flaky=1 fail=0 stale=1** —— ★**`_probe_r72.py` 由 FAIL 转 PASS**
#       （本轮唯一目标达成；`fail` 归零）。与 `_core_r127.log`（53/0/**1**/1）逐条比对：唯一差异就是它。
#   · 本次的 flaky = **`_diag_r120a.py`**（A1：稳态段换窗起点 摆幅 ≤3%，实测 **9.72%**，
#     振幅序列 41.3 39.2 38.5 37.3 37.3 **单调下降**）。★判清：**与 R127 收口无关**（本轮只改了
#     `_probe_r72.py` 的 G 组 + 注释，没碰产品、没碰这条探针的夹具）：
#       A/B 各 2 次 —— 现产品 **0.08% / 0.18%**（振幅 40.2 稳定）、`R127_pre` **0.05% / 1.93%**
#       （振幅 33.5 / 46.9，**pre 自己的离散度更大**）⇒ **四次全绿**，且**改后比改前更稳**。
#       ⇒ 判读：**时序敏感型偶发**（该脚本自标 `timing-sensitive`）：回归那次负载高 ⇒ 模拟推进不足
#         ⇒ **还没进稳态就采样**（振幅序列单调下降正是"仍在衰减中"的指纹，不是相位问题）。
#     登记为**新观察到的 flaky**（旧台账已记 r88、R127 首跑记 r77）。
# ---------------------------------------------------------------------------
# ★2026-09-23 深夜：**重建 `_verify_r50_blocks.py`**（覆盖账 ② 项落地）。12 条，两条基线全绿。
#   依据：2026-09-11 日志里 R50 的设计记载（三条用户 bug）+ **`_diag_r50a.py` 实测基线**（先量后改）。
#
#   ★★**必须先量、不能照抄旧期望值**：R51 之后 W 体整体搬进了内嵌的 Matter.js 世界
#     （`index.html:8782-8792` 的文档写明），R50 三条里**两条的实现已经换了**：
#       · `stepTopple` 整条没了（grep 0 命中）⇒ ②「微偏体倾倒」现由 Matter 真实刚体承担
#       · `bndSolidHit` 唯一调用点 `5484` 注释自认 "no longer reachable; kept as a guard"
#         （W–W 在 `5472` 就 continue 交给 Matter）⇒ ③「叠堆不抖」也由 Matter 承担
#     ⇒ 旧期望值（L 形 `+1.1764 rad`、抖动 `≤0.02px`）是**手搓时代**的产物，照抄 = 必然假红。
#
#   ★★夹具最大的坑：**不能用凹形状（L 形）当"微偏体"**。实测 L 形 6 顶点 → 碰撞体只剩
#     **5 个**（凸包，凹点被去掉、底边被填成满宽 104px）⇒ 质心落回支撑区内 ⇒ **物理上就不该倒**。
#     ⇒ 改用**凸的偏心体**：平行四边形（凸包 = 自身），顶边比底边右移 60px ⇒ 线质心 x=50
#       偏出底边 [0,40] 有 **10px** ⇒ 实测倒到 **±0.8627 rad**，镜像和 **+0.0005**。
#     ★顺带确认了一条语义（`10541-10563`）：W 体的重量是**沿墨迹线**分布的（线密度），
#       不是面积 ⇒ 这才是 R50 ②「要有重量分布来旋转」的本意。
#
#   ★★第二个坑（更隐蔽）：**`bndPts` 的世界坐标 ≠ 截图的屏幕坐标**。第一版 A 组拿世界 bbox
#     当取样矩形，实测金点被画在屏幕 y=638 而世界 bbox 是 y∈[300,440]（差 **268px**）
#     ⇒ 取样框落在空白上 ⇒ 产品 0、把金点画回来的变异体也是 0 ⇒ **改前改后都绿（尺子失效）**。
#     改成**整张截图**统计 ⇒ 产品 **0** / M-A **1214** ⇒ 牙回来了。
#
#   判据（12 条）与牙（三具变异体，`_mk_mut_r50.py`，不入册、不许删）：
#     A 无金点      ：A0 4 个 W 体建成 · **A1 全画布金像素 == 0** · A2 墨迹像素 >3000（防空白假绿）
#                     ⇒ **M-A**（把金点画回来）打红 **A1**
#     B 微偏体倾倒  ：B0 碰撞体 4 顶点（凸包未退化）· **B1 末态 |角| > 0.05（实测 0.8627）**
#                     · B2 镜像和 < 0.02（实测 0.0005）· B3 倒完仍贴地 < 0.6px
#                     ⇒ **M-B**（`10106` 重力同步改成 0）打红 **B1 + B3**
#     C 叠堆        ：C0 后段 >50 点 · C1 稳态 Δx/Δy < 1.0px（实测 0.000）· C2 仍上下叠着
#                     · **C3 下体不陷进地面 < 0.6px**
#                     ⇒ **M-C**（`positionIterations=12`→`0`）打红 **B3 + C3**（陷地 766/763px）
#     ⚠ 已知弱点（如实记录，不美化）：**C1（抖动）没有被任何变异体打红过** —— 叠堆抖动在
#       Matter 下实测恒为 0.000px，找不到一个"产品级缺陷"能让它抖起来 ⇒ C1 只作现象描述/回归保护。
#       真正为 C 组提供牙的是 **C3**（陷地）。
#   ★M-B 首版打的是 `ensureMatter` 里的 `E.gravity.y=GRAV/1000`（`8797`）⇒ **无效**：
#     `10106` 每帧都会重写一次（注释明说 "gravity is read EVERY frame"）⇒ 变异被当场覆盖，
#     探针全绿 —— 那不是"判据没牙"，是**变异没生效**。★变异体也必须验证它真的生效了。
#
#   ⑥ 登记后跑 core（`_core_r127c.log`；产品 md5 未变 `cef202a81cd7434a97d8e18e6b2eaab5`）：
#      mode=core  TOTAL **pass=54 flaky=1 fail=0 stale=1** —— ★`_verify_r50_blocks.py` **PASS**。
#      （`MISSING` 清单已从 11 项删掉它；`_verify_r60b.py` 原本就不在 MISSING 里，在 CORE 内。）
#   · 本次 flaky = **`_verify_r60b.py`** C1（球绕挂点转 |Δθ|>30°，实测 **−28.55°**，差 1.45° 过线）。
#     ★判清：**与本轮无关**（本轮只新增探针文件，没碰产品）：A/B 各 2 次 ——
#       现产品 **−30.38° / −63.27°**、`R127_pre` **−39.28° / −44.71°** ⇒ **四次全绿**。
#     ⇒ 真正的问题在**判据自己**：这条读数离散度极大（产品两次差 **2 倍**），而阈值 30° 正落在
#       分布**下尾** ⇒ 时红时绿（与 §48.5「阈值附近随机红绿」同族）。
#       ⚠ **待办（不是本轮任务）**：C1 要么把阈值往下挪、要么换量法（例如量峰值 |Δθ|）。
#       ⇒ 通则：**读数离散度大到跨过阈值的判据 = 迟早 flaky**，判据体检要加这一项。
#
# ---------------------------------------------------------------------------
# R128（2026-09-24 早）—— 用户报 bug：「全凹槽画得过小会穿模，上面的线都出来了」（附截图）
#   · 根因（数值确认）：`shapeOutline('tub')` 里 R 与平台**各自独立 clamp**
#       `R6=max(10,min(0.92h,0.43w))`、`t6=max(10,w/2−R6)` ⇒ 小尺寸时 **R+t > W/2**
#       ⇒ 弧的两端伸进顶边平台（耳朵）。实测侵入：W120 +1.60 / W70 **+5.10** / W45 +6.85 /
#         W24 **+8.32** px；**默认 W160 恰好 0.00** ⇒ 平时看不见、画小了才暴露。
#     对比：`trough`（半凹槽）没病 —— 它先定平台（t5=max(12,w−h)）再用 `wT−t5` 压 R，
#       弧端永远从平台末端起（顺序对了）。
#   · 修法（`10712` 附近）：**先给平台留 10px，再把 R 压进剩余空间**
#       `R6=max(2,min(0.92h,0.43w,w/2−10))`、`t6=max(2,w/2−R6)`
#       ⇒ 弧端与平台内沿**逐位衔接**；★W≥143 的大形状逐位不变（那时 0.43w 本来就 ≤ w/2−10）。
#       产品 md5：`cef202a8…`（pre）→ `1368e09e787ae7cb5ca6af0446323639`（post）。
#       备份 `backups/index_20260924_R128_{pre,post}.html`。
#   · 守卫 **`_verify_r128_tub.py`**（17 条，在册 QUICK+CORE）：
#       T1 弧端与平台衔接（≤0.05px）· T2 不伸进平台 · T3 不越出外框（×5 个尺寸 W160/120/70/45/24）
#       + T4 小 tub 落地仍贴地 + Z9 无 JS 异常。
#       ★产品 17/17 绿；**`R128_pre` 与变异体各红 8 条（T1/T2 × 4 个小尺寸臂），
#         侵入量与 python 数值预测逐位一致**；W160 两边都绿（正是 bug 长期没被发现的原因）。
#       变异体 `_mut_r128_oldclamp.html`（`_mk_mut_r128.py` 还原旧 clamp），不入册、不许删。
#       ⚠ 这是**产品修复**型守卫：旧备份上 T1/T2 本来就该红，别拿「pre 上红」当回归。
#
# ---------------------------------------------------------------------------
# R69 重建（2026-09-24）—— 台账 ③：`_verify_r69.py` 原文件永久丢失，按 `2026-09-14.md`
#   R69 段（35~103 行）考古重建，v2 终态 14/14 绿（**① 按 R71⑭ 新语义重写**，见下）。
#   · ①弧（R71⑭ 语义，不是当年的内切圆）：按下=圆心、松开=弧的扫过中点、永远 90° 弧、
#       shapeArcPts 段数强制奇数（R70 n|=1）、等角步长。A1 扁拖300×50 / A2 高拖50×300 /
#       A3 方拖200×200 —— 每条复合 7 分量（rx==ry==max(30,hypot)、半径偏差≤0.05、
#       扫角==90°、段数==派生值且奇数、等角步≤1e-9、松开点==圆心+R(cosθ,sinθ)、
#       θ 落在中央段正中）。
#   · ②SI：S1 换算链（PX_PER_M=260、grav.def/siK==10、engine.gy==GRAV/1000）·
#       S2 自由落体 g（确定性步进+最小二乘，实测 g=2600.00 偏差 0.000%）·
#       S3 弹簧静态伸长 = m·GRAV/ks（k=150 ⇒ 17.333px，实测 17.798 ✓）。
#   · ③q/I：Q1 闭合竖条 / Q2 I 同款 / Q3 开放折线（7537 同款 closed:false）——
#       右缘贴墙（maxx+hw≤左缘+30）且 minvx<0（★末态 vx 不可靠：弹回后还会撞左墙翻正；
#       Q1 minvx=−562.5 与当年 R69 日志「vx 1500→−562」逐位一致）。
#   · ④连续模式：C1 双击 chip+提示条 · C2 连点 3 下 Δn=0（12383 门）· C3 拖出 Δn=1 ·
#       C4 单次单击 Δn=1。★工具栏默认折叠（.trow display:none）⇒ 夹具先真鼠标点 #ttoggle。
#   · ★★仪器教训（v1 首跑 13 红，全部是尺子病、不是产品病，_diag_r69/_diag_r69b 实证）：
#       a) **headless rAF 帧率≠60Hz ⇒ stepSprings（每帧）与 Matter 子步（acc 累积 1/60）的
#          施加频率比偏离 1，弹簧静态伸长偏 −20%（P4 实测 14.0 vs 17.33）** ⇒ SI 判据必须在
#          evaluate 里**固定 dt=1/60 手动调 stepMatter/stepSprings/collideBodies**（确定性
#          步进），不做真实时间采样；b) 场上无体时 frame() 不步进 Matter（MW.acc 恒 0、
#          afterUpdate 不发）⇒ 真实运行类采样必须先造体；c) **setInterval 高频轮询拖慢 tick
#          6.5 倍**（2ms 轮询，q 位移缩水）⇒ 采样用 rAF 挂钩；d) 弹簧**单端锚定内力恒 0**
#          是设计语义（R71③：自由端跟随宿主、弹簧整体飘走）⇒ 悬挂类夹具必须**双端锚定**
#          （上端锚 setStatic 块）。
#   · 牙谱（四具变异体 `_mk_mut_r69.py`，红集两两不重叠，全部命中）：
#       M-A 摘 `|1`（段数偶数）⇒ A1~A3 红（n=20、halfE=0.079）·
#       M-B **AK+BK 双侧**摘 'q' ⇒ Q1/Q3 红（q 穿墙 maxx=1376；I 仍绿）★首版只摘 AK 侧
#         ⇒ 全绿（W-vs-q 从 B 侧照常进入 = 改一半等于没改）——变异体必须验证生效；·
#       M-C 摘 12383 单击门 ⇒ C2 红（Δn=3）·
#       M-D 弹簧 setVelocity /60→/75 ⇒ S3 红（ext=56.2）。
#   · 变异体不入册、不许删。MISSING 台账 10 → **9** 套。
#
# ---------------------------------------------------------------------------
# R129（2026-09-24 日）—— 用户四问轮：①圆急刹=撞墙 e=0（物理正确，R115 拍板沿用，未改）；
#   ③ks=150 全链生效实证（静挂伸长 17.333px 逐位==mg/k，T1）——两者零产品改动。
#   ②切模式旋转复发（**产品改动**，唯一一处）：用户「切回高中还是会出现物块的连接点变动
#   旋转……旋转分量被清除了但旋转约束也没了，碰撞又会出现」。根因=springSyncLocks 对
#   dirLock.auto 无条件豁免宿主冻结（R83 为「球连弹簧还能滚」设计）+ R118 只在切换瞬间清
#   一次 ω ⇒ 碰撞注入的 ω 无衰减通道，物块永远转（_diag_r129e 实测 3rad/s 四秒不衰减）。
#   修法：高中模式 auto 锁也冻结宿主自转，**球除外**（R83 契约保住）；大学不变。
#   守卫 `_verify_r129.py` 4 条（A1 物块冻/A2 球可滚/A3 大学不冻/Z9），变异体两具
#   （M-A 摘模式条件打 A1；M-B 摘球豁免打 A2；M-C 行为等价不生成）。
#   ⚠A3 判据坑：大学模式切换处理器会摘 auto 锁（dirLock=null）且力矩通道自由演化，
#   「θ 增长」尺子不成立 ⇒ 改判「一帧后 ω 仍 >1.0」。
#   产品 md5：pre `1368e09e…` → post `2a7f726b…`。备份 index_2026-09-24_R129_{pre,post}。
#
# R41 主守卫重建（2026-09-24 日）—— 台账 ④：LEGACY 清单里 r41 系六套全部确认丢失
#   （`ls _verify_r41*.py` 为空）。本轮先重建**主守卫** `_verify_r41.py`（15 条，纯守卫轮，
#   产品 md5 恒 `1368e09e…` 零改动）。剩余五套（phys/fields/resize/superpos/fixes）移入
#   MISSING_HISTORICAL 逐轮重建。
#   · 契约（2026-09-10.md，R41 + 细化 5 项 + 二轮 5 修复）：右键符号 → 「参数」按钮 →
#     滑条/输入框/「默认」；右键哪个字母调哪个字母的参数（specIdForLetter）；无参字母
#     参数 item 隐藏；复制带参；per-body 隔离；GMm 右键 M 独立（massM→massCap）。
#   · ★语义换代（判据按当前产品）：grav 右键 g = **全局 GRAV**（R71⑬，当年 B.grav 私有
#     覆盖断言作废）且面板输入口径=SI m/s²（内部=×siK=260，输 5 判 1300）；
#     massM 独立 key；默认按钮走 paramDefVal（R126 动态默认 + R124 IIFE 行绑定）。
#   · ★夹具三坑：a) 公式体右键**不在画布**（cv.contextmenu 只管 W/S/T）——在字形 DOM el 上
#     （611 行，条件 d.body && glyphs.indexOf(d)>=0，spawnWhole 会回写）；b) spawnWhole 有
#     **pop 出场动画**（scale 0.425→1 ~400ms）⇒ 等 600ms 再取 el rect 中心（动画中途 rect
#     是小框、真右键落空）；c) 公式体会落地碎裂（SHATTER_SPEED=1100，当年坑①）⇒ 全臂 GRAV=0。
#   · ★判据牙陷阱：M6「默认按钮」的 arm 原走滑条（与被测的 applyParam 链同一条）⇒ MA 变异
#     体上 arm 写不进去、mass 恒 1、点默认「碰巧绿」= 无牙。修法 = **arm 直写 B.param/mass
#     绕开被测链**（模拟「用户之前改过」）⇒ MA 下 M6 红（mass 卡 2.5）。「重置类」判据的
#     arm 必须与被测写入链分离。
#   · 牙谱（四具 `_mk_mut_r41.py`，红集两两不重叠，全部命中）：
#       MA applyParam 摘 mass 写值 ⇒ M4/M5/M6（M6 卡 2.5）·
#       MB copyBody 摘参数继承（6561）⇒ M10（param.mass=None）·
#       MC specIdForLetter 摘 'g'→grav ⇒ M2/M7（面板 0 行）·
#       MD applyParam 摘 massCap 写入 ⇒ M8（massCap 恒 1）。
#   · 终态：产品 15/15 绿；在册 LEGACY；变异体不入册不许删。
#
# ---------------------------------------------------------------------------
# R41 物理效果守卫重建（2026-09-24 日）—— 用户选 B（只补这一套就收尾，台账冻结）
#   契约（2026-09-10.md 当年 A/B/C）：g=1000 比 2600 落得慢 2.6×；bounc=0.2/0.92 回弹
#   不同；scale=2 碰撞框 2×（几何版已由主守卫 M14 覆盖 ⇒ 本套验**物理消费端**）。
#   · P1 面板 g（SI 输 1000/260）⇒ GRAV==1000+gy==1.0；确定性步进 fit 落体斜率，
#     与 2600 的比 == 1000/2600 ±2%（每步阻尼因子两次相同 ⇒ 比值消掉，解析式判据）。
#   · P2 面板 v→bounc 0.2/0.92 ⇒ e_est = v_up/((v_imp+G·dt)·damp) == e ±0.015（walls 单步
#     顺序 = 重力→阻尼→积分→反射 ⇒ 反射用「本步重力后」的 vy，需解析修正）；h(0.92)>10×h(0.2)。
#   · P3 触地帧钳制位 y==groundY−hh·(B.sc||1)（walls 顺序 ⇒ 触地帧 y 即钳制值，**与 e 无关**
#     ⇒ 不依赖 bounc 链——MP-B 连带教训）；scale=2 后抬升 == hh0 ±1.5px。
#   · ★夹具两坑：a) **mv 体 hasG=false 不会自己下落**——直写 B.hasG=true 的臂会被
#     applyParam('scale')→refresh(3414 重扫字形) **洗掉** ⇒ 第二落无重力悬空（y2==y0，
#     _diag_r41p 实证）；修法 = P3 改用 **mg 体**（g 字形在 mem ⇒ refresh 后 hasG 恒真，
#     零夹具臂）。b) 防碎裂：GRAV=2600 落距 <232px ⇒ 统一落 190px（v≈945<1100）。
#   · 牙谱（三具 `_mk_mut_r41_phys.py`，红集两两不重叠）：
#       MP-A applyParam 摘 GRAV 写入 ⇒ P1a/P1b/P1c（比值退化 1.0000）·
#       MP-B walls 摘 e=B.bounc ⇒ P2a/P2c（arm 0.2 仍按 0.92 弹，e_est=0.92）·
#       MP-C refresh 摘 scaleParam 乘法 ⇒ P3b/P3c（hh 不变，抬升 0）。
#   · 终态：产品 10/10 绿（P1×3+P2×3+P3×3+Z9）；在册 LEGACY；MISSING_HISTORICAL 14→**13** 套。
#   · ★收尾：用户拍板「选择B」——本套为台账重建最后一套，其余 13 套冻结等未来大改再说。
#
MISSING_HISTORICAL="_probe_r57_jitter.py _probe_r57_tooltap.py _smoke_r57.py _verify_grav_e2e.py \
_verify_r17.py _verify_r28.py _verify_r29.py _verify_r30.py \
_verify_r31.py _verify_r32.py _verify_r35.py _verify_r36.py \
_verify_r37.py _verify_r39.py _verify_r40.py _verify_r41_fields.py \
_verify_r41_fixes.py _verify_r41_resize.py _verify_r41_superpos.py _verify_r42.py \
_verify_r43.py _verify_r44.py _verify_r45.py _verify_r56.py \
_verify_r59.py _verify_r60c.py _verify_r68_sym.py _verify_round20.py \
_verify_round21b.py _verify_round22.py _verify_round23.py _verify_round24.py \
_verify_round25.py _verify_round26.py"
# R17..R45 era: typography / formulas / fields / arcs / gravity. Untouched by recent
# W-body+spring work -- run them every few rounds, not on every single iteration.
LEGACY="_verify_r41.py _verify_r41_phys.py"
# ★★★2026-10-28 瘦身：原来 30 条里 **27 条文件已永久丢失**（R17~R45 全代 + round20~26 +
#   grav_e2e + r41 的 fields/fixes/resize/superpos），且 `_verify_r41.py` 还被**重复列了两次**。
#   丢失的 23 条（不在 MISSING_HISTORICAL 里的那批）已**移入 MISSING_HISTORICAL** 统一记账，
#   本档只留真正在盘上的 2 支。这样 `legacy` 跑出来是**真结果**，而不是 27 行 MISSING 噪声。
#   ⚠ 台账④「r41 弧族是接力面最窄的老通道」的结论不变 —— 弧/圆/公式仍由 R82/R83/R88-H + r69 守着。
MISC="_verify_r47.py _verify_r48.py _verify_r49_well.py _verify_r52.py \
      _smoke_r53.py _smoke_r54.py _probe_r54.py _check_r55.py _sweep_gap.py"

case "$MODE" in
  quick)  LIST="$QUICK" ;;
  core)   LIST="$CORE" ;;
  # ★★2026-10-07 新增 `fast`：**= core 的清单 + 默认并行首跑 PAR=3**（实测 27min10s → 10min06s）。
  #   单独立一个模式而**不改 `core` 的默认**，是为了守住「`core` 逐字复现历史行为」这条底线：
  #   想复现历史墙钟/时序时照旧 `bash _reg_all.sh core`；日常迭代用 `bash _reg_all.sh fast`。
  #   `PAR` 仍可显式覆盖（`PAR=6 bash _reg_all.sh fast`），因为下面那句是 `${PAR:-1}`，已设则不覆盖。
  fast)   LIST="$CORE"; : "${PAR:=3}" ;;
  legacy) LIST="$LEGACY" ;;
  all)    LIST="$LEGACY $MISC $CORE" ;;
  *)      LIST="$MODE" ;;            # a single filename
esac

run_one(){ D:/python3.12.1/python.exe "$1" 2>&1; }
# ★★2026-10-07（用户：「顺便检查一下其他尺子…看能不能缩短时间」）：**可选并行首跑**。
#   动机（实测）：core 89 支、单支均值 ≈19s；其中很大一块是**每支一次浏览器启动 + 页面加载**的
#   固定开销，而机器是 16 核 —— 串行跑等于「一次只用 1~2 核」。
#   ★★但本项目有**明确的负载敏感史**，这条不是「显然安全」的优化：
#     · `_verify_r58.py` 头注：并发跑别的套件时 E1 相对漂移 **0.5% → 2.4%**（判据 2%）；
#     · `_verify_r51_matter.py` 头注：CPU 忙时整段落体被拉长（D1 358/420 → 146/420）；
#     · `_diag_r120a.py` 干脆**故意**起忙进程做负载对照（压 CPU 会让带「等固定毫秒」的夹具失真）；
#     · 本文件头 ③/③′/③″ 三条坑全是这一类。
#   ⇒ 所以：**`core` 的默认仍是 `PAR=1`（串行，行为与以前逐字一致）**；要用走 `bash _reg_all.sh fast`
#     （= core + PAR=3），或显式 `PAR=3 bash _reg_all.sh core`，并**自担偶发假红**（FLAKY/FAIL 会重试并吵闹，不会被吞）。
#   ★★2026-10-07 **实测（三轮全量 core，产品 md5 全程 `e9acb8c4…` 未动）**：
#     | 跑法   | 墙钟     | 判定                                    | 首次调用耗时之和 |
#     | 串行   | 27min10s | pass=88 flaky=0 fail=0 stale=1（r105 当时还在 STALE） | 26.6 min |
#     | PAR=3  | **10min06s** | pass=89 flaky=0 fail=0 stale=0      | 26.4 min |
#     | PAR=6  | 9min51s  | pass=89 flaky=0 fail=0 stale=0          | 25.7 min |
#     · **判定与串行的逐支差异 = 0**（`diff` 过：唯一差异就是 r105 由 STALE 变 PASS，那是 r105 重建的功劳，
#       与并行无关）；**单支耗时抬高 中位数 ≈1.00~1.02、P90 ≈1.03~1.24**，且**四个已知负载敏感支几乎零抬高**
#       （r58 121.0→122.1→120.8 / r88 101.9→101.9→102.1 / r51 38.5→38.0→38.2 / r120a 22.5→22.6）。
#     · **PAR 3→6 只再快 2.4%**（606s→591s）⇒ 已到「长杆决定临界路径」区（r58 121s 一支占满一整槽），
#       **继续加并行度收益可忽略**。故取 **PAR=3** 作推荐档，`PAR=6` 无额外收益且负载更高。
#     · ★上表全是「**首次调用**」的耗时之和；`fast` 档下**重试仍串行**（见下面主循环），
#       所以并行只摊薄首跑 —— 这也是它安全的原因：判红的支仍然在不吵的环境里被复跑两次。
#   实现：首跑用 `xargs -P` 铺开（`_par_one.sh` 一支一个文件 ⇒ 无共享写）；**重试仍串行**；
#   判定/汇总**逐字复用**下面同一段 ⇒ 唯一区别是「首次调用的耗时」被并行摊薄。
PAR="${PAR:-1}"
case "$PAR" in ''|*[!0-9]*) PAR=1 ;; esac      # 非法值（空/非数字）一律退回串行，绝不因为拼错参数而改变行为
PAROUT="${PAROUT:-_par_out}"
PAR_ONE="$PWD/_par_one.sh"
PAR_RUN=""                                      # 本轮 run id；只在 PAR>1 时赋值（见下方并行首跑块）
# ★★2026-10-07（用户：「有没有尺子是冗余重复的…看能不能缩短时间」）：
#   **给每支套件计时**。想压缩墙钟时间，先得知道时间花在哪 —— 旧日志只有 PASS/FAIL、
#   一个耗时数字都没有，「哪支最慢」全靠猜（实测 88 支 / ≈27min ⇒ 均值 ≈18s，但分布极不均）。
#   产物 `_reg_times.tsv`：每**调用**一行「毫秒<TAB>脚本」；重试会留多行，摘要取**首次**调用
#   （= 该脚本的真实成本；重试是额外惩罚，单列在 FLAKY 里）。
_t_ms(){ date +%s%3N; }
REG_TIMES="${REG_TIMES:-_reg_times.tsv}"
: > "$REG_TIMES"
# 注意：`o=$(...)` 本身就会剥掉尾部换行，`printf '%s'` 同理 ⇒ 与原来 `out=$(run_one ...)` 语义逐位一致，
#       不会给下游的 `verdict`（grep ALL_OK）引入任何差异。
timed_one(){ local t0 o; t0=$(_t_ms); o=$(run_one "$1"); echo "$(($(_t_ms)-t0))	$1" >> "$REG_TIMES"; printf '%s' "$o"; }
# ★★2026-10-07：**取「首次运行」的输出** —— 并行产物优先，**任何不确定都退回串行重跑**（安全 > 快）：
#   并行模式下首次调用的输出在 `$PAROUT/$f.out`、耗时在 `$PAROUT/$f.time`（`_par_one.sh` 写）。
#   判定为「不可信」的四种情况一律走 `timed_one`：
#     ① PAR 未开；② `.out` 不存在；③ `.out` 是空文件（正常套件至少打一行 ALL_OK，空 = 没跑起来）；
#     ④ ★`.time` 第 3 列（run id）**不等于本轮 `PAR_RUN`** —— 即上一轮的残留。
#   ⇒ 最坏情况只是「白跑一次」，**绝不会把过期文件当成本轮结论**。
#   ★★为什么不「开跑前清空 `$PAROUT`」：那条 `rm` 在本机**参数一多就卡死**（实测 83 个参数 >2min
#     没返回，安全删除 shim 在起作用）⇒ 整轮回归挂在原地、日志停在 MISS 之后一行不动。
#     改用 run id 登记制后**完全不需要 rm**，且防残留比「清空」更精确（清空还可能被别的并发调用踩掉）。
first_out(){
  local f="$1"
  if [ "$PAR" -gt 1 ] && [ -s "$PAROUT/$f.out" ] && [ -f "$PAROUT/$f.time" ] \
     && [ "$(cut -f3 "$PAROUT/$f.time" 2>/dev/null)" = "$PAR_RUN" ]; then
    cut -f1,2 "$PAROUT/$f.time" >> "$REG_TIMES"   # 只取 毫秒<TAB>脚本 两列 ⇒ 与 timed_one 逐字一致
    cat "$PAROUT/$f.out"                          # `$(...)` 会剥掉尾部换行 ⇒ 与 `out=$(timed_one ...)` 等价
  else
    timed_one "$f"
  fi
}
verdict(){ echo "$1" | grep -E 'ALL_OK:' | tail -1 | grep -q 'True'; }   # ★★R107 修正：旧版用 `grep -qE "ALL_OK: True|..."` 匹配**整份输出**，而**聚合器探针**（_probe_r105.py）会打印子探针的 `DIAG_R105A_ALL_OK: True` ⇒ 它自己那行 `R105_ALL_OK: False` **永远被遮盖**，所以 r105 一直「PASS」。现取**最后一行 ALL_OK** 作为结论。

echo "== mode: $MODE =="
# 缺席套件：**不许静默跳过**（R80 修）。见 QUICK/CORE 上方注释。
# ★2026-10-07：缺席扫描**独立成一遍**（原先与「跑」耦合在同一循环里）—— 因为并行首跑必须
#   先把「谁在盘上」钉死，否则 xargs 会把不存在的文件也派下去（白起一堆空进程）。
MISSING=""
LIST_OK=""
# ★★★2026-10-28：把「已知永久丢失」与「意外缺失」分开报。
#   为什么分开：MISSING_HISTORICAL 里那批（R41/R56/R57/R59/r60c/r68）早就不在盘上、契约已另建，
#   若每轮都混进 MISSING 一起喊 ⇒ **真正的意外缺失被噪声淹没**（game_mode 那边就这么漏了 19 轮沉默红）。
#   已知的单独列 KNOWN-LOST，MISSING 只留意外的。
MISSING=""
KNOWNLOST=""
for f in $LIST; do
  if [ ! -f "$f" ]; then
    case " $MISSING_HISTORICAL " in
      *" $f "*) KNOWNLOST="$KNOWNLOST $f"; continue ;;
    esac
    MISSING="$MISSING $f"; echo "MISS  $f  (not on disk -- NOT covered by this run)"; continue
  fi
  LIST_OK="$LIST_OK $f"
done

# ★★并行首跑（仅 PAR>1 时）：先 `xargs -P` 把**首次运行**铺开，再回到下面**逐字不变**的判定/重试段。
#   · **不做任何 `rm`**（见上面 `first_out` 的长注释：本机大批量 `rm` 会卡死）；
#     残留靠 `PAR_RUN` run id 登记制识别，比清空更稳。
#   · `PAR_RUN` 每轮新生成（时间戳 + `$$`）⇒ 同名文件的旧内容一定带着旧 id ⇒ 一定被拒收。
#   · `export PAR_RUN`：worker（`_par_one.sh`）要读它写进 `.time` 第 3 列。
#   · 重定向到 `/dev/null`：worker 自己把输出写进 `.out`，xargs 这层没有要看的输出。
#   · `|| true`：个别支失败（rc≠0）是预期内的事（红判据就是 rc≠0），不许打断整轮。
if [ "$PAR" -gt 1 ]; then
  mkdir -p "$PAROUT"
  PAR_RUN="$(date +%Y%m%d-%H%M%S)-$$"; export PAR_RUN
  echo "---- 并行首跑 PAR=$PAR（$PAR_ONE，一支一个输出文件）run=$PAR_RUN ----"
  printf '%s\n' $LIST_OK | xargs -P "$PAR" -I{} "$PAR_ONE" {} >/dev/null 2>&1 || true
  echo "---- 并行首跑结束，按原顺序读回并判定 ----"
fi

for f in $LIST_OK; do
  out=$(first_out "$f")
  if verdict "$out"; then
    PASS=$((PASS+1)); echo "PASS  $f"; continue
  fi
  # ★★2026-10-04（用户：「整段 29 分钟还是太久，能不能在不降低效果的情况下跳过一些冗余项」）：
  #   **已知过期套件（KNOWN_STALE）不重试**。它的红是**预期状态**（负对照早已复现不出它要守的
  #   bug），重试 2 次只是白等 —— 实测 `_probe_r105.py` 单次 88.1s ⇒ 3 次 264s，占整轮 20%。
  #   改后只跑 1 次 ⇒ 省 176s（≈2.9 min），**覆盖一点没减**（照样跑、照样在汇总里大声报 STALE）。
  #   ★「它变绿」也不会被漏掉 —— 上面那句 verdict 已经先判过 PASS 了。
  #   ★FLAKY 与 FAIL 项**不走**这条捷径：它们的重试是「区分偶发与真红」的必要手段，不许省。
  if [ -n "$KNOWN_STALE" ] && echo " $KNOWN_STALE " | grep -q " $f "; then
    STALE=$((STALE+1)); STALELIST="$STALELIST $f"
    echo "STALE $f  (已知过期夹具：负对照复现不出它要守的 bug —— NOT a product regression；已跳过重试)"
    echo "$out" | grep -iE "^  FAIL|^FAIL" | head -4
    continue
  fi
  got=0
  for k in 1 2; do
    out2=$(timed_one "$f")
    if verdict "$out2"; then got=$k; break; fi
    out="$out2"
  done
  if [ "$got" -gt 0 ]; then
    FLAKY=$((FLAKY+1)); FLAKYLIST="$FLAKYLIST $f"
    echo "FLAKY $f  (passed on retry $got -- timing-sensitive, NOT a regression)"
    # FLAKY 也要把**失败那一次**的断言打出来。否则下次想修它时只剩一句「FLAKY」，
    # 复现都无从下手 —— 而规则是 FLAKY 不许静默吞掉。`out` 此时存的正是最后一次失败输出。
    # ★★2026-10-04 修（实测踩到）：旧模式只认 `^  FAIL` / `^FAIL`，而 `_diag_*` 系探针
    #   打的是 **`  [FAIL] …`**（方括号包裹）⇒ 匹配不到 ⇒ 日志里 FLAKY 后面**一行诊断都没有**
    #   （本轮 `_diag_r121a.py` 就是这情况，明明丢了信息却看不出来）。补 `\[FAIL\]`。
    echo "$out" | grep -iE "^  FAIL|^FAIL|\[FAIL\]|Error|Traceback|失败项" | head -4
  else
    FAIL=$((FAIL+1)); FAILED="$FAILED $f"; echo "FAIL  $f"
    echo "$out" | grep -iE "^FAIL|Error|Traceback" | head -4
  fi
done
echo "================================"
echo "mode=$MODE  TOTAL pass=$PASS flaky=$FLAKY fail=$FAIL stale=$STALE"
[ -n "$STALELIST" ] && echo "STALE (已知过期夹具，需重建而非产品回归)：$STALELIST"
[ -n "$FLAKYLIST" ] && echo "FLAKY (fix these):$FLAKYLIST"
[ -n "$FAILED" ] && echo "FAILED:$FAILED"
# ⚠ 关键：把「绿的范围」讲清楚。缺失套件不参与统计，所以 pass 数**不是**全覆盖的证据。
if [ -n "$KNOWNLOST" ]; then
echo "ℹ KNOWN-LOST (MISSING_HISTORICAL 在案、文件已永久丢失；不计入统计、不算回归失败):$KNOWNLOST"
fi
if [ -n "$MISSING" ]; then
  echo "⚠ MISSING (not run, NOT covered):$MISSING"
  echo "⚠ 上面的 pass 数**不含**这些套件 —— 全绿只证明「在跑的这些都绿」，"
  echo "  不能读成「整个项目全绿」。要么补齐文件，要么明确接受这个覆盖范围。"
fi
# ★★耗时摘要（2026-10-07 新增，见上方 `timed_one`）：按**首次调用**耗时降序，找「一支吃掉整轮」的。
if [ -s "$REG_TIMES" ]; then
  echo "---- 单支最慢 TOP12（首次调用，秒）----"
  awk -F'\t' '!seen[$2]++{print $1"\t"$2}' "$REG_TIMES" | sort -rn | head -12 | awk -F'\t' '{printf "  %6.1fs  %s\n", $1/1000, $2}'
  awk -F'\t' '!seen[$2]++{s+=$1; n++} END{printf "  合计 %.1f min（%d 支首次调用耗时之和）\n", s/60000, n}' "$REG_TIMES"
fi
exit 0
#   `_diag_r367_errtip.py`：用户「那个调成光速的 v 放到 mv²/2 上不是也会被弹开两次吗，
#     **前两次弹开时也要冒出 error**」。E1/E2 前两次 `bossRepel` 都在落点冒 `Error`
#     （文案**恰好**是 Error，沿用 R132-9b 口径）、E3 融合那次**不**冒。
#   ★`_diag_r366_bossamp.py` 已作废（它守的是被用户否掉的「设置面板内输入框」）。
#   ★**BOSS 振幅/频率改到独立调参页 `boss_tune.html`**（产品文件的一份副本 + 自动进 build
#     相位 + 悬浮面板，暴露 AMP/AMPX/LH/WT/FS/HOLD/BUILD_SEC/PAD_X + 两个频率）。
#     生成器 `_mk_boss_tune.py`；定稿后由用户把值回填到 index.html 的常量。
#   `_diag_r361_qhole.py`：用户「那个 q 的赋予问题还是没有解决」。两条根因 ——
#     R132-9y **空心形状里丢 q 找不到目标**：`Matter.Query.point` 判的是「在碰撞多边形内」，
#       而空心形状（圆环）的碰撞多边形就是那圈墨迹 ⇒ **环心是空的**；兜底 `distToHost` 量的是
#       「到墨迹的距离」（环心≈一个半径 ≫22px）⇒ 找不到目标 ⇒ q 走 `spawnField('q')` 退化成
#       场源体（用户原话「变成只有碰撞箱的字符、赋予不了」）。修：`bodyFillHit` 补一层
#       「闭合形状（或首尾重合的开链）**凸包**内 + 22px 容差」。
#     R132-9z **面板 q 右键后留孤儿宿主**：临时宿主已从 `bodies[]` 摘掉却仍挂在 `d.body` 上，
#       而 `promoteFreeLetter` 开头 `if(d.body)return d.body;` ⇒ 下次右键复用这个已摘除的宿主。
#       修：菜单照常用 B2，但立刻 `d.body=null`。
#     改前副本上 H1/H2/H3 红 ⇒ 有牙。
#
# ★★2026-10-16 **R143-m 入册**（用户第七批 **8 条**：①拖角 90° 吸附"还是没有" ②编辑态边缘黄光
#   ③右键最右「退出调节模式」 ④弧拖半径画虚线 ⑤绳/杆吊起时的惯量是否按质量分布 ⑥摩擦/弹性/
#   空气阻力收进「物理参数」一级折叠 ⑦设置→更新记录下面加「说明书」全屏板块（搜索+下载 md）
#   ⑧"其他我没说的字少在面板上添加"）。产品改前 md5 `df4de43b` ⇒ 改后 **`fa910677`**
#   （备份 `backups/index_20261016_R143m_fa910677_final.html`）。
#   · **5 支新守卫全部入册 QUICK + CORE**（每支都已按 L071 做**双版本标定**）：
#       `_verify_r143m_iu.py`     ⑤ 惯量口径（**34 条**／≈25s）｜量法 = **直调 `springForceOn`**、
#         GRAV=0 + TIME_SCALE=0（两支限幅都在 `GRAV>0` 里）⇒ 用已知 (fx,fy,px,py) 算出精确 τ，
#         再从 `mb.angularVelocity` 的前后差反解 **产品真正用的 Iu**（行为读数，不读源码）。
#         oracle **不读 `mb.inertia`**：墨条带用 `bndI/bndM`、圆 ½(rad+BND_INK)²、
#         矩形 ((hw+BND_INK)²+(hh+BND_INK)²)/3、三角形用**自算多边形面积公式**（实测与引擎值
#         **逐位相同** 2980.8）。七种形状实测：环 6420.9 / 凹槽 26193.0 / 半凹槽 17885.4 /
#         L 形笔 2066.9 / 单段笔 13335.1（旧口径差 0.1%~50.1%）。
#         **负对照**：改前版本 ⇒ A1 在 circle 6.33% / ring 50.16% / rect 6.57% / tri 35.59% /
#         tub / trough / penL 全部红（A1+A3 共 16 条红）。
#       `_verify_r143m_trisnap.py`  ① 两档可见性（**6 条**／≈50s）｜A2 吸附档：角被吸到精确
#         `90.000000` + `_tri90` 指向被拖的那个顶点 + **红像素 52**（基线 0）；A3 预热档：
#         角离 90° 还有 16.84° 时就有**淡墨**反馈（**灰像素 11 相对基线**）。
#         **负对照**：改前版本 ⇒ A3 红（增量 0）、A2 照旧绿 ⇒ 证明这条只抓预热档。
#         ★★**夹具铁律（本轮踩到）**：读**本轮新加的**全局量（`W_TRI_PRE_DEG`）必须
#         `typeof …!=='undefined'` 兜底 —— 否则拿它当尺子去量改前版本会直接 `ReferenceError`
#         **崩掉**，而"崩掉"不算"报红"（纪律要求「改前基线上**跑完**并报红」，第一版就是这么崩的）。
#       `_verify_r143m_ui.py`       ②③④ 三合一（**15 条**／≈60s）｜②黄光三态用**相对基线**数
#         暖黄像素（页面上本来就有"手柄金"），并要求**开+悬停**时仍是黄（改前是两段并列 if ⇒
#         蓝光把黄光整圈盖掉 ⇒ 目视是蓝的）；③`[data-act="wexit"]` 出现+**右缘 == 菜单内所有
#         可见项的最右缘**+点了就退出且再右键不再出现；④沿「圆心→弧中点」采样 13 点，
#         未拖=0（负对照）/ 拖动中 ≥10。
#         **负对照**：改前版本 ⇒ B1 B2 C2×2 C3 D2 全红。
#       `_verify_r143m_physdd.py`   ⑥ 折叠块（**6 条**／≈20s）｜收起时三行不渲染、点一次出三行
#         且文案变「收起 ▴」、再点收起；**A4 折叠不许越界**（展开前后的公共行一个不少、
#         行数刚好 +3）；A5 重开面板回收起（默认值 == 出生值）；**B 负对照**：弹簧（S）面板里
#         **没有**「物理参数」（用户只要求"调整形状的"面板）。
#       `_verify_r143m_manual.py`   ⑦ 说明书（**14 条**／≈25s）｜按钮在「更新记录」区且位于
#         「历史记录」**下面**（★用户原话是"下面"，实测 `.srow` 是 `flex-wrap:wrap`、两颗
#         358px 按钮**纵向叠放** top=547.4/591.4 —— 第一版我按"同一水平行"写，是自己臆断）；
#         `#manual` 外框**逐位等于视口**（[0,0,1400,900]）；10 板块 / 44 条；搜索「90°」⇒
#         44→1、高亮 2 处、跳到第 1 个命中；清空回 44；下载 = `物理沙盒-说明书.md`（1674B、
#         10 个 `##` 标题）；点 ✕ 关闭。
#   · ★★★**规格变更 ⇒ 5 支旧尺子被改动打断，全部按"改尺子不动产品"修好**（这是本轮最大的一笔
#     连带改动，也是全量回归抓出来的）：
#       `_verify_r60b.py`（⑤）——原期望值里写死 `Iu=(hw²+hh²)/3` ⇒ 改成读**产品真正用的那个数**；
#         并**补** A6b：Iu 必须落在**各自几何的解析口径**上（圆 ½(rad+BND_INK)²、方块 (w²+h²)/12，
#         容差 3%）。20 条断言。**负对照**：改前版本 ⇒ **A1 A6 B2 B3** 红（6.3%）。
#         ★A6b 在**改前版本上也绿**（它只读 `mb.inertia`，那时的**体**本来就是物理惯量）——
#         **不许把 A6b 当成"改前会红"的判据引用**（牙在"体被改回包围盒"那条路上）。
#       `_verify_r66.py`（⑥）——6b 的「本体参数 == 4 条清单」在原规格下是 4 行、新规格下**默认
#         只渲染「质量」1 行 + 一行折叠头** ⇒ 改成**收起态 + 展开态两次快照**（展开态仍 == W6_LABS
#         四条，即 R77 那条"弹簧的 k/L₀/D 没被抢走"的牙**原样保留**，不是放宽）。
#         ★同时给它补上 `html=argv[1]` 透传 —— 它原来**写死**跑 index.html，导致我第一次跑的
#         负对照**假绿**（打印"绿"，其实跑的还是现产品）。**新套件第一件事是往旧基线上跑**
#         这条纪律，在"夹具硬编码基线"的套件上会静默失效。
#       `_probe_r72.py`（⑥）——D1/D2 按 id 单列区块标题；`#pphys` 与 `#ptrail` 同款（**收窄
#         作用域**，其余任何 `.prow` 缺归属照样红）；并**补 D1b**：展开后 μ/弹性/空气三行都在
#         且各有归属（不补的话 D1/D2 只剩「质量」一行在守 ⇒ 牙会掉）。
#       `_probe_r92.py`（⑥）——`open_ball_panel` 补一次「展开物理参数」（它守的是 μ 行的渲染
#         分支 `.pdd` + 逐物表，与在第几级无关；不补则 A1/A2/A3 全红）。
#       `_verify_r61.py` + 它复用的 `_diag_r126a.py`（⑥）——★★**下标对齐被打破**：`__R126.rows()`
#         与 `btn()` 原来是「第 i 个 `.prow` ↔ `ids[i]`」，而折叠头**插在 wmass 与 wfrict 之间**
#         且**不在** `ids` 里 ⇒ 从 i=1 起全部错位（实测报「`W-circle/wbounc` 该行没有「默认」按钮」，
#         因为 `ids[1]='wfrict'` 对上了折叠头）。修法 = 抽一个 `plist()`：① 先幂等展开
#         「物理参数」；② 把 `#pphys` 从列表里剔除 ⇒ 恢复 `pr[i] ↔ ids[i]`。
#         ★这是本类坑的**第五例**（"夹具的隐式结构假设被规格变更打断"），与 L0xx 的
#         "同一段逻辑两处各写 ⇒ 必漏一处"同族：**凡是按序号对齐的夹具，改面板结构就要重查**。
#   · **全量回归结果**（三遍，如实交代过程）：
#     ① 产品改完、旧尺子未修 ⇒ `pass=99 flaky=1 fail=5`（5 条全是上面那 5 支旧尺子）；
#     ② 5 支旧尺子修好 + 5 支新守卫入册 ⇒ `pass=108 flaky=1 fail=1`（只剩 `_verify_r61.py` D13）；
#     ③ D13 修好 ⇒ **`pass=109 flaky=1 fail=0`** ← 本轮签字。
#     `flaky=1` 三遍各不相同、全是负载敏感族（`_diag_r120a` / `_diag_r119d` / `_verify_r143l_brushrot`），
#     三次**都在重试第 1 次就过** ⇒ 非回归。缺盘 9 支（历史台账，与本轮无关）。
#     **5 支新守卫三遍全 PASS**。
#   · **本轮纪律产出（已写进 OPS §J）**：① 新尺子读"本轮新加"的符号必须 `typeof` 兜底；
#     ② 负对照一定要确认**基线真的被透传**（夹具硬编码 = 假绿）；③ 按序号对齐的夹具是
#     "隐式结构假设"，规格变更必须重查（`grep` 找全旧尺子**包括它们依赖的 `_diag_*` 共享模块**）。
#   · ★另修一支**与本轮无关的 FLAKY**（收口必须清干净）：`_verify_r61.py` 的 **D13**
#     （`点地面「长度 length」行的「默认」⇒ 290 → 290`；R143-l 那次它就是 FLAKY、单跑也 1 红 1 绿）。
#     定位 → `_diag_r143m_d13.py`（把 D13 那段逐字照抄、同会话连做 6 次）：`pbox.style.left`
#     在 **857px / 842px** 两档之间跳（差 **15px** = 面板让位带），而旧夹具量的按钮矩形是
#     `GRD_ARM` **那次 evaluate 的快照** ⇒ 按下时可能已过期 ⇒ 按进缝里。
#     修法 = **点之前当场重取**（新 `GRD_BTN`）+ **有界重试 ≤3 并原样打印 `tries`**；
#     **断言一字未改**（值必须回到出生值 且 `B.len` 同回）。连跑 3 次全绿（其中一次 `tries=2`）。
#     ⇒ 通则（→ `OPS.md` §J6）：**凡判据依赖"某个时刻的 DOM 矩形/布局"，先问它会不会在帧间变**。
#
# ★★2026-10-16 **R143-n 入册**（用户第八批 **6 条**：①三角「**任意一个角**到 90° 都要吸附」
#   ②弧拖半径的弧心「**就搞一个点**」 ③绳绷紧后「像**两条绳**」 ④杆拖画笔图形后「**越摆越快**」
#   ＋低点突然翘起 ⑤设置里说明书按钮「**单独标题 / 立即阅读**」 ⑥说明书「**分块网格 + 图标、
#   不要斜体**」）。产品改前 md5 `fa910677` ⇒ 改后见 `backups/index_20261016_R143n_*.html`。
#   · **2 支新守卫入册 QUICK + CORE**（L071 双版本标定见各自文件头）：
#       `_verify_r143n_ui.py`     ①②（**8 条**／≈90s）｜U 组 6/6 组合（解析式夹具，i≠j）
#         `pickGot==j` 且角后 == **90.0000**；E 组真鼠标至少 2 支「吸到**别的角**」且那角
#         == `90.000000°`；D 组环带 6~13px、扣掉虚线方向后红像素 **0**。
#         **负对照**：改前 ⇒ U（6/6，缺符号）/ E（0 支）/ D（**151**）三组全红，且**不崩**
#         （新符号一律 `typeof` 兜底）。★`_tri90` 语义已变更：**"哪个角是直角" ≠ 被拖顶点**。
#       `_verify_r143n_rope.py`   ③（**6 条**／≈25s）｜★夹具第二版才有牙（第一版作废）：
#         绳长**故意** 180px < 两端 230px ⇒ `d>len+0.01` 恒成立 ⇒ **每帧**必定 conPull；
#         每帧把载荷推回原位 + `springSyncEnds` ⇒ 端距被撑回 230 ⇒ 定常绷紧（再无瞬态主导）。
#         标定：`max|pl−d|` 改前 **37.07px** / 改后 **0.00px**（阈值 2px，余量 18.5×）；
#         `t_max` 改前 **1.103**（越过锚点 = 用户看的"第二条绳"）/ 改后 0.874。
#         ⇒ **P2/P3 有牙；P4（dev）两版都 0.00，不具判别力**，留作同基线自检（已在注释里写明）。
#         ★★**作废的第一版**（用 `Matter.Body.setVelocity` 甩）留下的教训：① `setVelocity`
#         单位是 **step**（写 900 实为 54000px/s）；② 更要命的是**新旧两版读数逐位相同**
#         ⇒ 那把尺子**根本没牙**，只是看着像在量东西。**"能跑出数字"≠"有判别力"**。
#   · ★★★**规格变更 ⇒ 旧尺子必须跟着改**（本轮两处）：
#       `_verify_r143m_manual.py`（⑤⑥）——A1 从「与历史记录同一 `.srow` 且在其下」改成
#         「**独立 `.sdiv` 标题逐字『说明书』** + 按钮逐字**『立即阅读』** + 位于『更新记录』下方」；
#         新增 A3b（`.msec.mscard` 数 == 板块数 且包在 `.mgrid` 里）/ A3c（`.mico svg` 数 == 板块数）
#         / A3d（同一水平行 ≥ 2 张卡）/ A8（`.mttl`/`.msec h3`/`.mitem` 的 computed
#         `font-style` 全 `normal`）。**负对照**：改前 ⇒ A1 A3b A3c A3d A8 **5 条红**。
#       `_verify_r143m_trisnap.py`（①）——见下面「R143-n 连带」。
