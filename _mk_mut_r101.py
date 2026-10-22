# -*- coding: utf-8 -*-
"""_mk_mut_r101.py —— R101 的变异体/试参副本生成器。

用法：python _mk_mut_r101.py <src.html> <dst.html> <key> [<key> ...]
每个 key 做一处**语义明确**的破坏，用来证明 R101 的尺子不是平凡判据。

key 一览：
  tau8 / tau2 / tau0   试参：BELT_GRIP_TAU 0.004 → 0.008 / 0.002 / 0.0005
  nodrag               整段关掉 beltDragMatter（组 A2 的负对照：货不该被带动）
  notract              整段关掉 beltTract（另一条通道；对 A2 应当**无影响**，是交叉对照）
  noface               接触门恒 null（两条通道一起废）
  lineback             把两个滚轮整圆塞回同一条 path（复活 R101④ 那条中间横线）
  linehalf             只画左滚轮（负对照：滚轮少一个也必须红）
  nocircle             两个滚轮一个都不画（同上，更极端）
  noflat               去掉 R101① 的「杆落地不反弹」（复活杆平放抖动/弹跳）

R101⑦（光滑铰链 + 轻绳）的变异键 —— 全部对着 `_diag_r101h_devices.py` 的组 D/F/G/I/J：
  norope               关掉 ropeVerletStep **和** ropeSolve（绳完全无约束）⇒ D1/D2/F1/F2/F3 红
                       ★只关 ropeSolve 是不够的（绳还有节点 Verlet 在拉）—— 见该分支注释。
  nohinge              关掉 hingeSolve（铰链不复位）⇒ I1/I5/I6 红
  conprojminus         把 conProj 的冲量符号改回 −vr/kk（**复活 bug 1**：每帧把分离速度翻倍）
                       ⇒ D/F/I 全红（发散）
  conpullzero          把 ropeSolve 的 conPull target 从 B.len 改成 0（**复活 bug 2**：
                       绳被当铰链往重合处拉）⇒ D1/D2 红（载荷反被上提）
  conpullneg           让 conPull 接受**负** over，并把两个位移门 `if(mN>1e-9)` 改成认负 ——
                       ★**实测一条都不红**：ropeSolve 的松弛早退 `if(!(d>B.len+0.01))return;`
                       在 conPull 之前就返回了。留下它当**交叉对照**，证明「不推」只靠早退成立。
  ropebilateral        ★G1 的真正变异体：conpullneg 的全部改动 **加上**去掉松弛早退
                       ⇒ 绳在 d<len 时真把两端推开 ⇒ G1 红（其余组绿）
                       ★坑（值得单独记）：只去掉早退 + 只放负 over 是**无效果**的 ——
                       conPull 里 `if(m0>1e-9)` / `if(m1>1e-9)` 只认正位移，负 pen 被静默吃掉。
  hingewelded          铰链把可动端 ω 归零（＝**半焊接**、传力矩）⇒ I3/I4 红、I1/I5/I6/I7 绿
                       ★它**打不红 I7**：I3 那套夹具的转动是位置级几何驱动的，清 ω 还剩 90°。
  hingepinned          ★R132-10o 新建：铰链锁**绝对角** + ω 归零（**真焊接**）⇒ I3/I4/**I7** 红
                       （I7 此前无牙：基线 130.3°、nohinge 127.0°、hingewelded 90.0° 全绿；
                        真焊接实测 20.9° < 30 ⇒ 红）。I1/I2/I5/I6 仍绿。
  noropesag            drawRope 不画下垂弧（绷直画法）⇒ J1 红、J2 绿
  nopin                drawHinge 不画销钉圆面 ⇒ J3 红、J4 绿
  nochip               删掉 rope 那枚 chip ⇒ `_probe_r100.py` C1 红（4 枚 vs DEVICES 5 项）
                       —— 用来证明改过的 C1（一一对应）不是平凡判据
  straychip            把 rope chip 的 data-device 改成 rope2（多一枚「没登记的」）
                       ⇒ C1 也必须红（旧判据 `len>=3` 会漏掉这种）
  stiffspring          ★R132-10o 加：弹簧弹性项刚度 ×100（下垂 26px → 0.26px，等价于「弹簧不可伸长」）
                       ⇒ **只该 D3 红**。用来验 D3 那条尺子**抓得住**「弹簧不会伸」（改判据形状后的验牙）。
                       反面（不该红的）：C2 / G2（压缩预推力，不受刚度影响）、D1/D2（绳）、F/G/I/J 照绿。
                       ★★别写成「把伸长量钳到 0.5px」：本产品弹簧给的是**力**不是位置约束，
                         钳伸长量 = 给弹力设上限 ⇒ 载荷吊不住一路下坠（实测 d=399.7）⇒ D3 照绿。
"""
import io
import sys

SRC, DST = sys.argv[1], sys.argv[2]
KEYS = sys.argv[3:]

# ★★换行风格**必须从 src 实测**，不能写死（R132-10o「一起重建」踩到，值得单独记）：
#   index.html 早期是 CRLF；后来某次产品改动走「安全写回」封装（`newline="\n"`）把整份文件
#   统一成了 **LF**（本次实测 CRLF=0 / bare LF=19247）。而本脚本当时写死 `CR="\r\n"` ⇒
#   **所有多行锚点命中 0 次** —— 9 个 key 集体 FAIL、2 个部分 MISS，而单行锚点照常 ok。
#   症状与「产品代码真的改了」的 MISS **长得一模一样**，很容易误判成产品回归。
#   ⇒ 读进来再定。
CR = "\n"


def j(*ls):
    return CR.join(ls)


s = io.open(SRC, encoding="utf-8", newline="").read()
orig = s
CR = "\r\n" if "\r\n" in s else "\n"          # ★自适应（见上）


def rep(a, b, why):
    global s
    n = s.count(a)
    if n != 1:
        print("  !! MISS(命中 %d 次) %s" % (n, why))
        print("     %s" % a[:110].replace("\r\n", "\\n"))
        return
    s = s.replace(a, b, 1)
    print("  ok  %s" % why)


for k in KEYS:
    if k == "tau8":
        rep("var BELT_GRIP_TAU=0.004;", "var BELT_GRIP_TAU=0.008;", "试参 τ=0.008")
    elif k == "tau2":
        rep("var BELT_GRIP_TAU=0.004;", "var BELT_GRIP_TAU=0.002;", "试参 τ=0.002")
    elif k == "tau0":
        rep("var BELT_GRIP_TAU=0.004;", "var BELT_GRIP_TAU=0.0005;", "试参 τ=0.0005")
    elif k == "nodrag":
        rep("function beltDragMatter(WB,oth){", "function beltDragMatter(WB,oth){if(1)return;",
            "关 beltDragMatter")
    elif k == "notract":
        rep("function beltTract(WB,oth,nx,ny,ov){", "function beltTract(WB,oth,nx,ny,ov){if(1)return;",
            "关 beltTract")
    elif k == "noface":
        rep("function beltFaceTouch(WB,oth){", "function beltFaceTouch(WB,oth){if(1)return null;",
            "关接触门")
    elif k == "lineback":
        rep(j("  cvx.beginPath();",
              "  cvx.arc(-ex,0,r,0,6.2832);",
              "  cvx.lineWidth=BND_HH*1.15;",
              "  cvx.stroke();",
              "  cvx.beginPath();",
              "  cvx.arc(ex,0,r,0,6.2832);",
              "  cvx.lineWidth=BND_HH*1.15;",
              "  cvx.stroke();"),
            j("  cvx.beginPath();",
              "  cvx.arc(-ex,0,r,0,6.2832);cvx.arc(ex,0,r,0,6.2832);",
              "  cvx.lineWidth=BND_HH*1.15;",
              "  cvx.stroke();"),
            "把两个整圆塞回同一条 path（复活中间横线）")
    elif k == "linehalf":
        rep(j("  cvx.beginPath();",
              "  cvx.arc(ex,0,r,0,6.2832);",
              "  cvx.lineWidth=BND_HH*1.15;",
              "  cvx.stroke();"),
            j("  cvx.lineWidth=BND_HH*1.15;",
              "  cvx.stroke();"),
            "只画左滚轮（负对照：滚轮少一个也必须红）")
    elif k == "nocircle":
        rep(j("  cvx.beginPath();",
              "  cvx.arc(-ex,0,r,0,6.2832);",
              "  cvx.lineWidth=BND_HH*1.15;",
              "  cvx.stroke();",
              "  cvx.beginPath();",
              "  cvx.arc(ex,0,r,0,6.2832);",
              "  cvx.lineWidth=BND_HH*1.15;",
              "  cvx.stroke();"),
            "",
            "两个滚轮都不画（同上的极端版）")
    elif k == "noflat":
        rep("  if(B.y+ey>groundY){B.y=groundY-ey;if(B.vy>0)B.vy=0;}",
            "  if(B.y+ey>groundY){B.y=groundY-ey;B.vy=-Math.abs(B.vy)*0.35;}",
            "复活 R101① 的杆落地反弹")
    elif k == "nosnap45":
        rep("      setBeltAngle(Rb,shortAng(snapAngleDeg(raw,BELT_ANG_SNAP)),null);",
            "      setBeltAngle(Rb,shortAng(raw),null);",
            "带子旋转不吸附（复活 R101③ 之前的自由角度）")
    elif k == "noanglerow":
        rep("    if(B.belt)return ['convspeed','beltangle'];",
            "    if(B.belt)return ['convspeed'];",
            "参数面板去掉角度行")
    elif k == "angthonly":
        # ★第一版变异体写成「B.th=val + setAngle」—— 那是**语义等价**的写法（轴对齐本地矩形
        #   绕质心转，setAngle 单独就够），尺子照绿是对的，不是假绿。真正naive 的实现是
        #   **只写 th、什么都不通知 Matter**：镜像板会停在旧姿态（P5 必须红）。
        rep("    if(B.belt)setBeltAngle(B,shortAng(val),null);",
            "    if(B.belt){B.th=shortAng(val);}",
            "面板改角度只写 B.th（不通知 Matter —— 镜像板应停在旧姿态）")
    elif k == "angleqs":
        rep("    if(B.belt)setBeltAngle(B,shortAng(val),null);",
            "    if(B.belt){B.th=shortAng(val);Matter.Body.setAngle(B.mb,B.th);}",
            "语义等价写法（对照组：应当照绿 —— 证明尺子不是靠实现细节抓红）")
    # ---------------- R101⑦ 光滑铰链 / 轻绳 -------------------------------------------
    elif k == "norope":
        # ★R132-10o 重建：绳现在有**三条**约束路径 —— 只关前两条 D1/D2 照绿（实测 80.000 纹丝不动）：
        #   ① ropeVerletStep（节点 Verlet：重力积分 + 段长约束迭代，两端钉死）
        #   ② ropeSolve（两端锚定时的 conPull/conProj 位置投影）
        #   ③ `stepSprings` 末尾 `springPinHostsToOtherAnchors(null,null)` 的**全场刚性收口**：
        #      把「杆 / 两端锚定的绳」当刚体关系，另一端是铁砧时把可动端**搬回去**满足
        #      `L = isRope ? S.len : _rodL`。★D 夹具正是「静态锚 + 载荷」⇒ 这条把载荷钉住。
        #      （F 夹具两端都可动 ⇒ 该函数要求「另一端是不可动铁砧」，整段跳过 ⇒ F 照红。
        #        所以旧版 norope 的读数看起来「对了一半」。）
        #   ⇒「绳完全无约束」必须三条一起关。
        rep(j("      ropeVerletStep(B,dt);",
              "      ropeSolve(B,dt,h0,h1);continue;"),
            "      continue;",
            "关 ropeVerletStep + ropeSolve ⇒ D/F 应红")
        rep("    if(!isRod&&!(R.kind==='S'&&R.rope))continue;",
            "    if(!isRod)continue;",
            "★③a 关 springFollowHostShift 对绳的效力（拖拽时的刚性跟随）")
        rep(j("      var isRope=(S.kind==='S'&&S.rope);",
              "      if(!isRod&&!isRope)continue;"),
            "      if(!isRod)continue;",
            "★③b 关 springPinHostsToOtherAnchors 对绳的效力（两端锚定的刚性收口）")
    elif k == "nohinge":
        rep("if(B.hinge){hingeSolve(B,dt,h0,h1);continue;}",
            "if(B.hinge){continue;}",
            "关 hingeSolve（铰链不复位）⇒ I 应红")
    elif k == "conprojminus":
        rep("var J=vr/kk;",
            "var J=-vr/kk;",
            "★复活 bug 1：conProj 冲量符号取反 ⇒ 每帧把分离速度翻倍（发散）")
    elif k == "conpullzero":
        rep("conPull(h0,e0.x,e0.y,h1,e1.x,e1.y,B.len,CON_DRAG_STEP,true);",
            "conPull(h0,e0.x,e0.y,h1,e1.x,e1.y,0,CON_DRAG_STEP,true);",
            "★复活 bug 2：轻绳的 conPull 目标写死 0（当成铰链往重合拉）")
    elif k == "conpullneg":
        # ★这一条本身就是个发现（见文件头）：`conPull` 里两个位移门 `if(mN>1e-9)` 是
        #   **只认正位移**的 —— 就算把 over 放成负数，负 pen 也会被这两个门静默吃掉，
        #   结果是**一处行为都不变**。所以「只改 over 门」这条变异体必然是**无红**的。
        rep(j("  var over=d-target;",
              "  if(!(over>0))return 0;",
              "  var pen=Math.min(over,maxStep);"),
            j("  var over=d-target;",
              "  var pen=Math.max(-maxStep,Math.min(over,maxStep));"),
            "conPull 接受负 over（但位移门仍只认正 ⇒ 无效果，交叉对照）")
        rep("  if(m0>1e-9){", "  if(Math.abs(m0)>1e-9){", "位移门 m0 改成认负")
        rep("  if(m1>1e-9){", "  if(Math.abs(m1)>1e-9){", "位移门 m1 改成认负")
    elif k == "ropebilateral":
        rep("  if(!(d>B.len+0.01))return;       // 松弛：轻绳零力，也不会把两端推开",
            "",
            "★去掉轻绳的松弛早退")
        rep(j("  var over=d-target;",
              "  if(!(over>0))return 0;",
              "  var pen=Math.min(over,maxStep);"),
            j("  var over=d-target;",
              "  var pen=Math.max(-maxStep,Math.min(over,maxStep));"),
            "★再让 conPull 接受负 over")
        rep("  if(m0>1e-9){", "  if(Math.abs(m0)>1e-9){", "★位移门 m0 改成认负（否则负 pen 被吃）")
        rep("  if(m1>1e-9){", "  if(Math.abs(m1)>1e-9){", "★位移门 m1 改成认负")
    elif k == "hingewelded":
        # ★R132-10o 重建：锚点由「conPull(目标0) 紧跟两条 conProj」改为**只锚两条 conProj**
        #   —— 中间现在插了 springSyncEnds / hingeContactUnfold / 大段注释，三行不再连续。
        rep(j("  conProj(h0,e0.x,e0.y,h1,e1.x,e1.y,1,0,false);",
              "  conProj(h0,e0.x,e0.y,h1,e1.x,e1.y,0,1,false);"),
            j("  conProj(h0,e0.x,e0.y,h1,e1.x,e1.y,1,0,false);",
              "  conProj(h0,e0.x,e0.y,h1,e1.x,e1.y,0,1,false);",
              "  if(h0.mb.inverseMass>0)Matter.Body.setAngularVelocity(h0.mb,0);",
              "  if(h1.mb.inverseMass>0)Matter.Body.setAngularVelocity(h1.mb,0);"),
            "铰链把可动端 ω 归零（＝半焊接）⇒ I3/I4 应红")
    elif k == "hingepinned":
        # ★R132-10o 新建：**I7「铰链不是焊接」此前一直没有牙**。实测（同一基线，三个变异体）：
        #   基线 130.3° / nohinge 127.0° / hingewelded 90.0° —— 全部 > 30° ⇒ I7 恒绿。
        #   根因：I3 那条夹具里的转动是**位置级几何**驱动的（conPull 把质心平移回销 +
        #   hingeContactUnfold 直接 `Matter.Body.rotate` 宿主），只归零 `angularVelocity`
        #   拦不住它（ω 每子步被清零，角位移照样一帧帧攒起来 ⇒ 还剩 90°）。
        #   ⇒ 需要一个把**角度本身**钉死的「真焊接」变异体，才对得上 I7 的文案。
        #   手法：每子步把两端可动宿主的绝对角锁在**首次见到的值**，并把 ω 归零
        #   （⇒ 相对转动恒 0）。状态挂在元件对象 B 上，SETUP 每次重建元件 ⇒ 不跨夹具泄漏。
        #   期望：I7 红（跨度 ≈0）；I3/I4 红（与 hingewelded 同因）；I1/I2/I5/I6 **绿**
        #   （位置约束照旧收敛 —— 这条夹具不需要转动就能把两点拉重合）。
        rep(j("  conProj(h0,e0.x,e0.y,h1,e1.x,e1.y,1,0,false);",
              "  conProj(h0,e0.x,e0.y,h1,e1.x,e1.y,0,1,false);"),
            j("  conProj(h0,e0.x,e0.y,h1,e1.x,e1.y,1,0,false);",
              "  conProj(h0,e0.x,e0.y,h1,e1.x,e1.y,0,1,false);",
              "  if(h0.mb.inverseMass>0){if(B._wld0==null)B._wld0=h0.mb.angle;Matter.Body.setAngle(h0.mb,B._wld0);Matter.Body.setAngularVelocity(h0.mb,0);}",
              "  if(h1.mb.inverseMass>0){if(B._wld1==null)B._wld1=h1.mb.angle;Matter.Body.setAngle(h1.mb,B._wld1);Matter.Body.setAngularVelocity(h1.mb,0);}"),
            "角度级**真焊接**（锁绝对角 + ω 归零）⇒ I7 应红、I1/I5/I6 应绿")
    elif k == "noropesag":
        rep(j("    var sag=Math.min(slack*0.55,90);        // 垂度上限：太长的绳不画成一口深井",
              "    cvx.quadraticCurveTo((x0+x1)/2,(y0+y1)/2+sag,x1,y1);"),
            "    cvx.lineTo(x1,y1);",
            "drawRope 不画下垂弧 ⇒ J1 应红、J2 应绿")
    elif k == "nopin":
        rep("  cvx.beginPath();cvx.arc(cx,cy,4.6,0,6.2832);cvx.fillStyle=col;cvx.fill();",
            "",
            "drawHinge 不画销钉圆面 ⇒ J3 应红、J4 应绿")
    elif k == "stiffspring":
        # R132-10o 验牙：D3 的判据形状改过（末点瞬时值 → 1.2s 后稳态均值）⇒ 必须证它**抓得住**
        #   「弹簧不会伸」这件事，否则新判据可能是平凡绿（不许「改了判据就跑一次绿了算」）。
        #   手法：弹性项刚度 ×100 ⇒ 平衡位下垂量 26px → 0.26px（d ≈ 80.3）⇒ D3（要求下垂 > 20px）应红。
        #   ★★第一版写的是「把伸长量钳到 0.5px」，实测**方向反了**（值得记）：本产品的弹簧给的是
        #     **力**不是位置约束 —— 钳住伸长量 = 给弹力设上限，载荷反而**吊不住**、一路下坠
        #     （实测 d 冲到 399.69，D3 照绿）。「不可伸长」只能用**刚度极大**表达。
        #   ★压缩侧不受影响 ⇒ C2（len=200/d=80 预推力）、G2 照绿 —— 说明这个变异是外科式的。
        rep("keff*(dEff-B.len)",
            "keff*100*(dEff-B.len)",
            "★刚度 ×100（下垂 26px→0.26px，等价不可伸长的绳）⇒ D3 应红、C2/G2 应绿")
    elif k == "nochip":
        # ★R132-10o 重建：chip 的 svg path 换过（旧 `M4 12h3c0 0 2.2 5.4 5 5.4S17 12 17 12h3`
        #   → 新 `M12 3q-3 2.25 0 4.5t0 4.5t0 4.5t0 4.5`）。锚点只保留**不会随图标变**的两端
        #   （button 开标签 + </button>），中间的 svg 整行用「头 + 尾」拼，避免再被图标改动打中。
        rep(j('    <button class="tbtn" data-device="rope" title="轻绳 —— 拖到画布上放下（也可以先点它，再点画布）">',
              '      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#26221C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3q-3 2.25 0 4.5t0 4.5t0 4.5t0 4.5"/></svg>',
              '    </button>'),
            "",
            "删掉 rope chip ⇒ _probe_r100 C1 应红")
    elif k == "straychip":
        rep('data-device="rope" title="轻绳',
            'data-device="rope2" title="轻绳',
            "rope chip 改成未登记的 rope2 ⇒ C1 也必须红（一一对应才抓得住）")
    else:
        print("  ?? 未知 key %s" % k)

if s == orig:
    print("  !! 一个字都没改，别拿它当变异体！")
    sys.exit(1)
io.open(DST, "w", encoding="utf-8", newline="").write(s)
print("written %s" % DST)
