# -*- coding: utf-8 -*-
"""_patch_r101.py —— R101 的产品改动（字节级、显式 \\r\\n、逐条落地自检）。

为什么不用 Edit 工具：index.html 是 **CRLF** 行尾，Edit 工具会把字符串里的 \\r 规范化掉，
多行 old_string 永远匹配不上（R101 实测：LF 版与 \\r 版都被拒）。本项目既有做法就是
`_patch_r77.py` 这种字节级补丁 —— 一份补丁里每一处都**当场自检命中数**，
不命中就大声报 MISS 并拒绝写出，避免「以为改了、其实没改」的静默失败。

用法：python _patch_r101.py <src.html> <dst.html> <key> [<key> ...]
  key=all 表示按表顺序全做。
每个 key 的替换都写成 (原文, 新文, 说明) 三元组；原文必须**在文件里恰好出现一次**。
"""
import io
import sys

SRC = sys.argv[1]
DST = sys.argv[2]
KEYS = sys.argv[3:]
CR = "\r\n"


def j(*lines):
    """把多行拼成 CRLF 段落（最后一行**不带**尾行尾，便于接在语句末尾）。"""
    return CR.join(lines)


PATCHES = {}

# ---------------------------------------------------------------- R101② 带面抓力
PATCHES["grip"] = [
    (
        j("//   取 0.02：传送带是**机器**，带面抓力本就该赢过一颗球的滚动阻力；46% 那个档位下，",
          "//   球相对带面看起来是往后的（正是用户抱怨的「往回滚」的观感来源），必须避开。",
          "var BELT_GRIP_TAU=0.02;"),
        j("//   取 0.02：传送带是**机器**，带面抓力本就该赢过一颗球的滚动阻力；46% 那个档位下，",
          "//   球相对带面看起来是往后的（正是用户抱怨的「往回滚」的观感来源），必须避开。",
          "//",
          "// ★R101②（用户：「传送带的箭头动画是不是太快了，和其实际的传送速度不符」）——定值 0.02 → 0.004。",
          "//   先量**动画本身**：纹路相位速率 +262.4 px/s vs conv=260（误差 0.9%，纹路周期",
          "//   BELT_DECO_STEP=26px）—— 动画速度是准的，用户看到的「不符」不是它算错。",
          "//   真正不符的是**货**：被带走的物件只走到带速的 96%（圆）/ 94%（方块），即箭头每 ~2s",
          "//   就超货一整格 —— 看起来就是「箭头比东西跑得快」。",
          "//   为什么贴不到 100%：Matter 对 W-vs-W 的摩擦**把带子当地面**（见 beltDragMatter 的 ★），",
          "//   它每帧把接触点切向速度往 0 拉，与这里注入的「往带面速度拉」顶牛；τ 越大，被顶回来的越多。",
          "//   实测（`_diag_r101e_grip.py`：长带 1200px，只取「已落在带面且已加速到位」的窗口，",
          "//   读数 = 稳态 v / 带速，圆 ÷ 方块）：",
          "//     τ=0.02 → 96% / 94%    | τ=0.008 → 99% / 99%    | τ=0.004 → 100% / 100%",
          "//     τ=0.002 → 100% / 100% | τ=0.001 → 100% / 100%",
          "//   高速档（conv=1040 = 4 m/s）同样 100% / 100%，y 峰峰 0.00–0.01px（不炸、不甩出、不发散）。",
          "//   取 **0.004**：两个形状 × 两档带速都到 100%，且比 0.002 留了余量（k=1−e^(−dt/τ)=0.985，",
          "//   不是把切向速度硬写成带速的「运动学钉死」）。",
          "//   注：这条**不动**打滑语义 —— 光滑带（μ=0）在两条牵引通道的入口早退里就整段跳过了，",
          "//   `_probe_r99` 组 D（μ=0 时物块原地不动）照旧绿。",
          "var BELT_GRIP_TAU=0.004;"),
        "R101② 带面抓力 τ 0.02 → 0.004（让货被带走的速度与箭头/带速逐一格对齐）",
    ),
]

# ---------------------------------------------------------------- R101④ 中间横线
PATCHES["beltline"] = [
    (
        j("  // ② 两个滚轮：整圆（参考图里两端是闭合的圆）",
          "  cvx.beginPath();",
          "  cvx.arc(-ex,0,r,0,6.2832);cvx.arc(ex,0,r,0,6.2832);",
          "  cvx.lineWidth=BND_HH*1.15;",
          "  cvx.stroke();"),
        j("  // ② 两个滚轮：整圆（参考图里两端是闭合的圆）",
          "  // ★R101④（用户：「传送带的绘制有问题，里面中间水平不是有一条横线吗，那个横线删掉」）：",
          "  //   两个 `arc` 写在**同一条 path** 里时，canvas 会按规范在「上一个子路径的终点」与「下一个",
          "  //   子路径的起点」之间**自动补一条直线**（HTML 规范：a new subpath is started, and the",
          "  //   点 is connected to the last point of the previous subpath）。第一个整圆结束于",
          "  //   (-ex+r, 0)、第二个整圆起始于 (ex-r, 0) —— 补出来的正是 y=0 那条水平线，",
          "  //   位置恰好落在『里面中间』。拆成两条独立子路径即可（先 stroke 再 beginPath，",
          "  //   线宽/颜色不变，笔迹逐像素相同，只是不再有那条连接线）。",
          "  //   ★这条**抓不到**：JS 钩子看不到 canvas 内部补的连接线（笔迹里根本没有 lineTo），",
          "  //   所以判据必须换成「两个整圆**不在同一条子路径**里」——见 _probe_r101 组 B。",
          "  cvx.beginPath();",
          "  cvx.arc(-ex,0,r,0,6.2832);",
          "  cvx.lineWidth=BND_HH*1.15;",
          "  cvx.stroke();",
          "  cvx.beginPath();",
          "  cvx.arc(ex,0,r,0,6.2832);",
          "  cvx.lineWidth=BND_HH*1.15;",
          "  cvx.stroke();"),
        "R101④ 两个滚轮整圆拆成独立子路径（删掉 canvas 自动补出的中间横线）",
    ),
]

# ---------------------------------------------------------------- R101③ 带子角度
SNAP90_SRC = ("function snapAngle90(a){var q=Math.PI/2,d=Math.PI*SNAP_DEG/180;"
              "var near=Math.round(a/q);return Math.abs(a-near*q)<=d?near*q:a;}")
SETBELT_TAIL = j(
    "  var stale=(B._mlen==null)||(Math.abs(B._mlen-d)>2);",
    "  if(force||stale){B._mlen=d;rebuildWBody(B,B.th);}   // 重建即按新宽度造体 + 摆到当前姿态",
    "  else{Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});Matter.Body.setAngle(B.mb,B.th);}",
    "}")
PATCHES["beltangle"] = [
    # ① 45° 吸附：新常量 + 通用吸附函数
    (
        SNAP90_SRC,
        j(SNAP90_SRC,
          "/* R101③（用户：「角度调节是鼠标悬浮出现旋转按钮（在每45度的倍数的角度有吸附功能）」）：",
          " * 带子（传送带）的角度是**量化**的 —— 一台钉在地上的机器，0/45/90/… 就是它能站的那些档。",
          " * 与 snapAngle90 的「落在 ±SNAP_DEG 带内才吸」不同：这里**总是**吸到最近的整数倍",
          " * （不保留任何自由斜角），所以判据可以写成硬断言「落点必是 45 的整数倍」——",
          " * `_diag_r101g_beltrot.py` 组 R 用 30/100/200/−70 四个**非**整数倍目标量它。",
          " * ★第一版夹具用 60/135/270/−45（天然就是 45 的倍数）⇒ 没有吸附的实现也能全绿，",
          " *   那是「夹具把自己的结论喂给自己」，已换掉。",
          " * 其余物体（杆 / 弹簧 / E 场）的吸附一格不动，仍是 90°±8°。 */",
          "var BELT_ANG_SNAP=45;",
          "function snapAngleDeg(a,stepDeg){",
          "  if(!(stepDeg>0))return a;",
          "  var q=stepDeg*Math.PI/180;",
          "  return Math.round(a/q)*q;",
          "}"),
        "R101③-a 新增 BELT_ANG_SNAP=45 与通用 snapAngleDeg（带子专用，不动旧 90° 吸附）",
    ),
    # ② 改角度的唯一咽喉
    (
        SETBELT_TAIL,
        j(SETBELT_TAIL,
          "/* R101③：改带子角度的**唯一咽喉** —— 绕 pivot（默认质心）把两端一起转到 th。",
          " * 为什么不是 `B.th=th`：带子的几何真值在**两端**（pts / hull / Matter 镜像都从它派生），",
          " * 只写 th 会让渲染转了、碰撞没转 —— 而 Matter 侧唯一的跟随通道是 stepMatter 里那句",
          " * 「grab.kind==='rot' 时 setAngle」，一旦松手、或者从参数面板改，就没有任何人在跟。",
          " * 走 setBeltEnds 则「pts 重写 + hull 作废 + 镜像板重建」三件事一次做全；且带长天然不变",
          " * （两端沿新方向各退 hl ⇒ 长度仍是 len，不会被 [MIN,MAX] 夹到）。 */",
          "function setBeltAngle(B,th,pivot){",
          "  if(!B||!B.belt)return;",
          "  var hl=((B.len!=null)?B.len:2*(B.hw||BELT_SPAWN_LEN/2))/2;",
          "  var px=(pivot&&pivot.x!=null)?pivot.x:B.x, py=(pivot&&pivot.y!=null)?pivot.y:B.y;",
          "  var ux=Math.cos(th),uy=Math.sin(th);",
          "  setBeltEnds(B,px-ux*hl,py-uy*hl,px+ux*hl,py+uy*hl,false);",
          "}"),
        "R101③-b 新增 setBeltAngle（带子改角度的唯一咽喉，复用 setBeltEnds）",
    ),
    # ③ 旋转拖拽分派：带子走量化角度 + setBeltAngle
    (
        j("    if(!springAssemblyRotate(Rb,tgt,s)){",
          "      if(Rb.kind==='S')springRotate(Rb,tgt);else Rb.th=tgt;"),
        j("    // R101③：带子（传送带）走**量化角度**（BELT_ANG_SNAP=45° 的整数倍）+ setBeltAngle 咽喉。",
          "    // 放在 springAssemblyRotate 之前：带子不是弹簧装配体，但它也是 W 体，必须先被认出来。",
          "    // 拖拽期间 stepMatter 每帧还会 setAngle 兜一次姿态（那条通道保持不变）。",
          "    if(Rb.kind==='W'&&Rb.belt){",
          "      setBeltAngle(Rb,shortAng(snapAngleDeg(raw,BELT_ANG_SNAP)),null);",
          "    }else if(!springAssemblyRotate(Rb,tgt,s)){",
          "      if(Rb.kind==='S')springRotate(Rb,tgt);else Rb.th=tgt;"),
        "R101③-c 旋转手柄拖动分派：带子 → snapAngleDeg(45) + setBeltAngle",
    ),
    # ④ 参数行 def
    (
        "  convspeed:{key:'convspeed',label:'带速 v',min:-1040,max:1040,step:10,unit:'m/s',siK:PX_PER_M,def:CONV_DEF}\r\n};",
        j("  convspeed:{key:'convspeed',label:'带速 v',min:-1040,max:1040,step:10,unit:'m/s',siK:PX_PER_M,def:CONV_DEF},",
          "  // R101③（用户：「也可以在里面的参数设置中调节（角度）」）：带子的角度行。",
          "  // 内部单位 = **弧度**（B.th 的本体），显示/输入单位 = 度：靠 siK=π/180 换算",
          "  // （面板口径是 internal = SI × siK，见 renderParamPanel 的 kSI）。于是：",
          "  //   滑块 min/max = ±π/(π/180) = ±180°，step = 1°，回读 = th×180/π。",
          "  // ★面板这一路是**自由角度**（37° 就存 37°）—— 45° 量化只属于旋转手柄那一路：",
          "  //   手柄是「快速摆到几个常用档」，面板是「要多少度给多少度」，两条各司其职。",
          "  //   两者最后都写同一个字段（B.th）且都经 setBeltAngle，所以不会打架。",
          "  beltangle:{key:'beltangle',label:'角度 θ',min:-Math.PI,max:Math.PI,step:Math.PI/180,unit:'°',siK:Math.PI/180,def:0}",
          "};"),
        "R101③-d PARAM_DEFS 增加 beltangle 行（内部弧度 / 显示度）",
    ),
    # ⑤ paramDef 暴露
    (
        "    if(B.belt)return ['convspeed'];",
        j("    if(B.belt)return ['convspeed','beltangle'];"),
        "R101③-e paramDef(belt) 增加 beltangle",
    ),
    # ⑥ paramV 回读
    (
        "  if(id==='convspeed'&&B&&B.belt)return B.conv||0;",
        j("  if(id==='convspeed'&&B&&B.belt)return B.conv||0;",
          "  // R101③：带子角度。角度**不是** B.param 里的条目而是 B.th 本体（与 sk/rodmass 同一条",
          "  // 「专用字段」纪律）—— 不特判的话面板永远显示 def=0，拖过手柄再开面板也会被 0 盖掉。",
          "  if(id==='beltangle'&&B&&B.belt)return B.th||0;"),
        "R101③-f paramV 回读 beltangle = B.th",
    ),
    # ⑦ applyParam 写回
    (
        j("    if(B.belt)B.conv=clamp(val,-1e5,1e5);",
          "  }else if(key==='wfrict'){"),
        j("    if(B.belt)B.conv=clamp(val,-1e5,1e5);",
          "  }else if(key==='beltangle'){",
          "    // R101③：面板改角度。写入走 setBeltAngle（pts/hull/镜像板一次做全），绕**质心**转，",
          "    // 带长与中心都不动。val 是弧度（面板已按 siK 换算），shortAng 归一化到 (−π,π]。",
          "    // 这里**不做 45° 量化**：量化只属于旋转手柄那条路（理由见 PARAM_DEFS.beltangle）。",
          "    if(B.belt)setBeltAngle(B,shortAng(val),null);",
          "  }else if(key==='wfrict'){"),
        "R101③-g applyParam 写回 beltangle → setBeltAngle",
    ),
    # ⑧ PARAM_OWNER
    (
        "wroll:'本体',convspeed:'本体'};",
        "wroll:'本体',convspeed:'本体',beltangle:'本体'};",
        "R101③-h PARAM_OWNER 增加 beltangle",
    ),
]

# ---------------------------------------------------------------- R101⑤⑥ chip 图标
PATCHES["chips"] = [
    # ⑤ 杆：两端改成小圆
    (
        j('    <!-- R98-2（用户：「再增加一个器件，叫做轻质杆……悬浮旋转按钮和弹簧一样，两端有长度手柄可以拖动调长短」）：',
          "         轻质杆 chip。图标 = 物理课本里「一根定长杆」的通用符号：一条水平杆 + 两端垂直端帽",
          "         `|———|`（`M5 7v10 M5 12h14 M19 7v10`）。"),
        j('    <!-- R98-2（用户：「再增加一个器件，叫做轻质杆……悬浮旋转按钮和弹簧一样，两端有长度手柄可以拖动调长短」）：',
          "         轻质杆 chip。★R101⑤（用户：「杆的图标修改一下，两端改成两个圆的端点，而不是现在的横线」）：",
          "         形态从「一条线 + 两端竖帽」`|———|` 改成「一条线 + **两端小圆**」`o———o`，",
          "         即 `M7.6 12h8.8` 加两个 `<circle cx=4.6/19.4 cy=12 r=3>`。",
          "         为什么这样更好（§33.2「像某种东西」翻译成几何语法）：",
          "           · 竖帽在 16px 下与一条竖着的「弹簧全反射」/「I 形」同形，读者要停顿一下才认；",
          "             小圆是端点的**通用符号**，与画布上杆两端真冒出来的那两个**圆手柄**字面同形 ——",
          "             「图标所见 = 拖到画布后拿到的把手」，语义直接闭环（这才是 R98-3 端帽想干的事）。",
          "           · 线只画在两圆**内切**之间（7.6→16.4，圆半径 3）⇒ 不穿过圆内部，读作「环-杆-环」。",
          "           · 与传送带 chip（两圆 + 两条平行线 + 一个方块）不撞：这里只有一个圆对、一条线。"),
        "R101⑤ 杆 chip 注释：记录「两端竖帽 → 两个小圆」的理由",
    ),
    (
        '      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#26221C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 7v10M5 12h14M19 7v10"/></svg>',
        '      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#26221C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7.6 12h8.8"/><circle cx="4.6" cy="12" r="3"/><circle cx="19.4" cy="12" r="3"/></svg>',
        "R101⑤ 杆 chip：两端竖帽 → 两个小圆",
    ),
    # ⑥ 传送带：上面加一个正方形
    (
        j("    <!-- R99 传送带 chip：图标 = **两个滚轮 + 上下两条带面**（正投影的传送带侧视图）。"),
        j("    <!-- R99 传送带 chip：图标 = **两个滚轮 + 上下两条带面**（正投影的传送带侧视图）。",
          "         ★R101⑥（用户：「传送带的图标你改成现在的基础上，上面放一个正方形」）：在现基础上，",
          "         上带面（y=9.5）**放一个正方形** `<rect x=9 y=4 width=6 height=5.5>` ——",
          "         底边恰好压在 y=9.5 上（4+5.5=9.5），读出来就是「带子上驮着个箱子」。",
          "         为什么是方形而不是别的（§33.2）：方形是**被搬运物**的最通用符号，且与「带」",
          "         （两条平行线）在拓扑上正交 —— 加了它，「这是一台在动的机器」才变成",
          "         「这是一台在**搬东西**的机器」，正是这个器件的用途本身。",
          "         16px 下：方块 4×3.67px、与上带面共边（有意重合，就是「压着」），线宽 1.47px ⇒ 分得开。"),
        "R101⑥ 传送带 chip 注释：记录「上面放一个正方形」的理由",
    ),
    (
        '      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#26221C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9.5h12M6 14.5h12"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="12" r="2.5"/></svg>',
        '      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#26221C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9.5h12M6 14.5h12"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="12" r="2.5"/><rect x="9" y="4" width="6" height="5.5"/></svg>',
        "R101⑥ 传送带 chip：上带面加一个正方形",
    ),
]


def main():
    s = io.open(SRC, encoding="utf-8", newline="").read()
    keys = list(PATCHES.keys()) if (not KEYS or "all" in KEYS) else KEYS
    nmiss = 0
    for k in keys:
        if k not in PATCHES:
            print("  ?? 未知 key %s" % k)
            nmiss += 1
            continue
        for a, b, why in PATCHES[k]:
            n = s.count(a)
            if n != 1:
                print("  !! MISS(命中 %d 次) [%s] %s" % (n, k, why))
                print("     原文片段：%s" % a[:120].replace("\n", "\\n"))
                nmiss += 1
                continue
            s = s.replace(a, b, 1)
            print("  ok  [%s] %s" % (k, why))
    if nmiss:
        print("\n!! 有 %d 处没落地 —— 拒绝写出，先修补丁。" % nmiss)
        return 1
    io.open(DST, "w", encoding="utf-8", newline="").write(s)
    print("\nwritten %s（%d bytes；CRLF=%d）" % (DST, len(s.encode("utf-8")),
                                                s.count("\r\n")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
