# -*- coding: utf-8 -*-
"""R77 补丁：4 处锚定式替换，每处断言命中数 == 1，读一次写一次（避免并行编辑互相覆盖）。

需求映射：
  E1 用户③ 设置图标 -> 通用设置符号（Feather/Lucide settings 原路径）
  E2 用户④ 高中模式弹簧连接点不随宿主自转（偏移不做 R(th) 旋转）
  E3 用户⑤ 弹簧压到最短后动能叠加（setPosition 第三参 true -> 省略）
  E4 配套：切换模式时按当前几何重算锚点偏移（零跳变）
"""
import io
import sys

P = "index.html"
src = io.open(P, encoding="utf-8").read()
n0 = len(src)
edits = []

# ---------------------------------------------------------------- E1 设置图标
E1_OLD = u'''    <button class="tbtn" data-tool="settings" title="设置">
      <!-- R76（用户②「设置按钮的图标换成齿轮图标」）：旧图标是「小圆 + 8 根放射线」，读起来像太阳。
           换成真齿轮：外齿圈 r=6.6 + 中心轮毂 r=2.5 + 8 个短齿（轴向 4 个 + 对角 4 个，
           齿根在齿圈上 r=6.6、齿顶 r=9.4）。线宽与其它工具按钮一致（2.1 / round）。 -->
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#26221C" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="6.6"/><circle cx="12" cy="12" r="2.5"/><path d="M12 2.6v2.8M12 18.6v2.8M21.4 12h-2.8M5.4 12H2.6M18.65 5.35 16.67 7.33M7.33 16.67 5.35 18.65M18.65 18.65 16.67 16.67M7.33 7.33 5.35 5.35"/>
      </svg>
    </button>'''
E1_NEW = u'''    <button class="tbtn" data-tool="settings" title="设置">
      <!-- R77（用户③「设置的那个图标你改成那个一般的设置的图标，不是这个图标，是那种一般通用的
           设置符号图标」）：R76 那版是自绘的「齿圈 + 8 根细短齿」，齿形太细，整体读起来仍像太阳，
           不是「通用设置符号」。换成 **Feather / Lucide 的 settings 图标原路径** —— 一圈带 8 个
           梯形齿的工业齿轮轮廓 + 中心 r=3 圆孔，就是各类 App 里最常见的那个「齿轮 = 设置」符号。
           线宽/圆角沿用工具行的 2.1 / round，视觉重量与相邻按钮一致（viewBox 24、渲染 22px）。 -->
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#26221C" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>
      </svg>
    </button>'''
edits.append(("E1 设置图标->通用齿轮", E1_OLD, E1_NEW))

# ---------------------------------------------------------------- E2 锚点不随自转
E2_OLD = u'''function springAnchorOffset(B,i){
  var a=B.anc[i];if(!a||!a.B)return;
  var h=a.B,e=springEnd(B,i);
  var dx=e.x-h.x,dy=e.y-h.y,c=Math.cos(h.th||0),s=Math.sin(h.th||0);
  a.ox=dx*c+dy*s;a.oy=-dx*s+dy*c;
}
function springAnchoredWorld(B,i){
  var a=B.anc[i];
  if(!a||!a.B)return null;
  var h=a.B,c=Math.cos(h.th||0),s=Math.sin(h.th||0);
  return {x:h.x+a.ox*c-a.oy*s,y:h.y+a.ox*s+a.oy*c};
}'''
E2_NEW = u'''// R77（用户④「高中模式下弹簧连接球后怎么还能转动？……这里有个反直觉的事儿，就是高中模式下，
//   球虽然能滚动，但弹簧与其的连接点不随球的转动而变化，始终只给那一个方向的力，因为高中的题
//   不考虑球的自转」）：**高中模式把锚点偏移冻结在质心系里（不做 R(th) 旋转）**。
//   两条通道一起改才算数（改一条会出现「记进去是旋转的、取出来不旋转」的错位）：
//     · 记：a.ox/a.oy = 锚点相对质心的**世界分量**（= 锚定那一刻的 dx/dy，原样存）；
//     · 取：world = 质心 + (ox,oy)，不含 th ⇒ 宿主怎么转，连接点的世界位置只跟着质心平移。
//   于是球照样能被地面摩擦/弹力滚起来（自转不受任何限制），但弹力**永远作用在同一个物理点上**、
//   方向恒定 —— 正是高中题「光滑球/不计自转」的画法。大学模式保持原样（R(th)·local，绕挂点转正）。
//   切换模式必须在**切换那一刻按当前几何重算**偏移，否则端点会瞬移（见 setMode 处理器 E4）。
function springAnchorOffset(B,i){
  var a=B.anc[i];if(!a||!a.B)return;
  var h=a.B,e=springEnd(B,i);
  var dx=e.x-h.x,dy=e.y-h.y;
  if(PHYS_MODE==='high'){a.ox=dx;a.oy=dy;a._noRot=true;return;}
  var c=Math.cos(h.th||0),s=Math.sin(h.th||0);
  a.ox=dx*c+dy*s;a.oy=-dx*s+dy*c;a._noRot=false;
}
function springAnchoredWorld(B,i){
  var a=B.anc[i];
  if(!a||!a.B)return null;
  var h=a.B;
  if(a._noRot)return {x:h.x+a.ox,y:h.y+a.oy};      // 高中：只跟平动（R77 用户④）
  var c=Math.cos(h.th||0),s=Math.sin(h.th||0);
  return {x:h.x+a.ox*c-a.oy*s,y:h.y+a.ox*s+a.oy*c};
}'''
edits.append(("E2 锚点不随宿主自转", E2_OLD, E2_NEW))

# ---------------------------------------------------------------- E3 触底注速
E3_OLD = u'''    //    穿透更大），质量加权分配（重的少动）。setPosition(true) 同步平移 positionPrev，
    //    不产生幻影速度。'''
E3_NEW = u'''    //    穿透更大），质量加权分配（重的少动）。
    //    ⚠ R77（用户⑤「弹簧连接两个物体碰撞时，一旦弹簧被压缩到最小后，碰撞就会产生大于之前
    //    的动能，导致一直叠加」）的关键：**第三参必须省略**。本工程内嵌的 Matter 0.20 里
    //    setPosition(e,t,n) 的 n 是「把位移当速度」的传送语义 ——
    //        n 真 : velocity = delta（且 positionPrev = 旧位置）
    //        n 缺省: positionPrev += delta（速度原样保留）
    //    旧代码传 true，于是每次触底都凭空把两端速度**赋值**成 penG，与碰撞前的动能毫无关系；
    //    弹回去再来一次就再加一次 ⇒ 越弹越快。实测（_diag_r77_sprmin.py，GRAV=0/damp=0 的
    //    隔离台，总机械能必须守恒）：注入 50+ 次、单次最大 142.6px/步，触底相对速度
    //    1699→1746→2022→2284→3888→9825 px/s，末窗能量 94 倍。缺省值 = 位置修正而速度不变，
    //    再配合下面的速度清零 = 触底当「完全非弹性挡板」，能量单调不增。
    //    （全工程另外 6 处 setPosition 调用本来就没给第三参，这一处是唯一的例外。）'''
edits.append(("E3a 触底注速注释", E3_OLD, E3_NEW))

E3_SITES = [
    u"          Matter.Body.setPosition(h0.mb,{x:h0.mb.position.x-penG*s0g*ux,y:h0.mb.position.y-penG*s0g*uy},true);",
    u"          Matter.Body.setPosition(h1.mb,{x:h1.mb.position.x+penG*s1g*ux,y:h1.mb.position.y+penG*s1g*uy},true);",
    u"          Matter.Body.setPosition(h0.mb,{x:h0.mb.position.x-penG*ux,y:h0.mb.position.y-penG*uy},true);",
    u"          Matter.Body.setPosition(h1.mb,{x:h1.mb.position.x+penG*ux,y:h1.mb.position.y+penG*uy},true);",
]
for k, s in enumerate(E3_SITES):
    edits.append(("E3b%d 触底 setPosition 去 true" % (k + 1), s, s.replace(u"},true);", u"});")))

# ---------------------------------------------------------------- E4 切模式重算
E4_OLD = u'''  for(var ji=0;ji<bodies.length;ji++){if(bodies[ji].kind==='W')applyWFrict(bodies[ji]);}
});'''
E4_NEW = u'''  for(var ji=0;ji<bodies.length;ji++){if(bodies[ji].kind==='W')applyWFrict(bodies[ji]);}
  // R77（用户④ 配套）：切换模式后**按当前几何重算**所有弹簧锚点的本地偏移 —— 高中模式记的是
  //   「相对质心的世界分量」（不随自转），大学模式记的是「R(θ)·local」。就在此刻重算，新约定下
  //   算出来的偏移恰好让端点停在它现在所在的位置 ⇒ 切换瞬间零跳变，之后才按新约定跟随。
  //   漏了这一步的后果：球已经滚到某个角度时切模式，端点会按新约定突然跳到另一个位置。
  for(var js=0;js<bodies.length;js++){
    var S78=bodies[js];
    if(S78.kind!=='S'||S78.dead)continue;
    for(var je=0;je<2;je++){if(S78.anc[je]&&S78.anc[je].B)springAnchorOffset(S78,je);}
  }
});'''
edits.append(("E4 切模式重算锚点偏移", E4_OLD, E4_NEW))

# ---------------------------------------------------------------- apply
for name, old, new in edits:
    c = src.count(old)
    if c != 1:
        print(u"✗ %s：命中 %d 次（必须恰好 1 次），中止" % (name, c))
        sys.exit(1)
    src = src.replace(old, new, 1)
    print(u"✓ %s" % name)

io.open(P, "w", encoding="utf-8", newline="").write(src)
print(u"\n写回 %s：%d -> %d 字节（%+d）" % (P, n0, len(src), len(src) - n0))
