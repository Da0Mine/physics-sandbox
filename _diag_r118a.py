# -*- coding: utf-8 -*-
"""_diag_r118a.py —— R118：大学模式「圆突然急刹」扫描（bug 在 R117 回退后仍存在）

## 用户原话
「看来这个圆突然急刹的原因不是滚动摩擦，这个bug还存在，你继续排查，看看是什么原因导致的，
这个在大学模式中出现」

## 已知事实（R116/R117 排查史）
- R116① 的急刹 = highPureRoll 覆写自旋（高中）→ 已整体回退，_diag_r116c 验收 ω 保留 100%。
- _probe_r91 C1：大学模式平地 kick 240px/s，3.3s 内 vx 稳定在 80px/s（无刹车）。
  ⇒ **平地 + 无障碍**测不出 ⇒ 本探针把「表面 / 障碍 / 自旋 / 碰撞对象」当自变量扫描。

## 场景矩阵（全部大学模式）
  S1 平地 baseline       ：球落地 → kick 240px/s → 滚 6s（含撞右墙，看墙弹是否「干净」）
  S2 地上纸箱侧壁        ：画一个坐在地面上的方框（镜像板比地面高 2.325px 的「台阶」），球滚过去撞
  S3 地面器件            ：球放在 ground 器件上 kick → 滚到器件边缘掉落 → 落地
  S4 带自旋 kick         ：vx=240 + ω=±8rad/s（自旋方向两种）
  S5 球撞球              ：滚动的球撞静止的球
  S6 斜面→平地接缝       ：球沿斜线滑/滚下来，在坡脚转平地
  S7 平躺的轻质杆        ：球滚进躺在地上的杆（镜像板 2px 小障碍）

## 判「急刹」的形态学口径（§0.1：末态+绝对量）
  单帧 |vx| 掉 >40% 且前一帧 |vx|>60px/s 且 |vy|<40px/s（排除落地/弹跳的竖直分量）。
  每个命中帧打印：前后 5 帧 + ±150ms 内的 collisionStart（撞了谁、相对速度多大）。

末行 `R118A_ALL_OK: True`（扫描完成即 True；结论看打印）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
FLOOR_Y = 720            # 画布地面

# 每个场景的装配：wipe（连窗口引用一起清，R106 纪律）→ 建场景 → 等安定
SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();   // ★MW 懒创建 —— 不先造好监听器装不上
  window.__L={frames:[],colls:[],sub:[],trace:false,SG:(window.__L?window.__L.SG:0)+1,scn:arg.scn};
  if(!window.__collInstalled&&typeof MW!=='undefined'&&MW){
    window.__collInstalled=true;
    Matter.Events.on(MW.engine,'collisionStart',function(ev){
      var L=window.__L;if(!L)return;
      function lb(bd){
        bd=bd.parent||bd;
        for(var i=0;i<bodies.length;i++){
          if(bodies[i].mb===bd){
            var nm=(typeof nameBase==='function')?nameBase(bodies[i]):('W'+i);
            return nm+'#'+i;
          }
        }
        return 'static:'+(bd.label||'?');
      }
      for(var k=0;k<ev.pairs.length;k++){
        try{
          var p=ev.pairs[k],a=p.bodyA.parent||p.bodyA,b=p.bodyB.parent||p.bodyB;
          L.colls.push({t:+MW.engine.timing.timestamp.toFixed(1),
                        a:lb(a),b:lb(b),
                        rv:+Math.hypot(a.velocity.x-b.velocity.x,a.velocity.y-b.velocity.y).toFixed(1)});
        }catch(e2){}
      }
    });
    // ★子步级记录（每次 Engine.update = 一个物理子步）：球 vx/vy + 与**非地面**静体的 pair 内部。
    //   只在 kicker 启动后开始记（KICK 置 window.__L.trace=true），环形缓冲 900 条。
    Matter.Events.on(MW.engine,'afterUpdate',function(){
      var L=window.__L;if(!L||!L.trace)return;
      var B=null,i;
      for(i=bodies.length-1;i>=0;i--){
        if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
      }
      if(!B||!B.mb)return;
      var mb=B.mb, st=null;
      var lst=MW.engine.pairs.list;
      for(i=0;i<lst.length;i++){
        var pr=lst[i];
        if(!pr.isActive)continue;
        var a=pr.collision.bodyA.parent||pr.collision.bodyA,
            b=pr.collision.bodyB.parent||pr.collision.bodyB;
        var other=null;
        if(a===mb)other=b; else if(b===mb)other=a;
        if(other&&other.isStatic&&other!==MW.ground&&other!==MW.wl&&other!==MW.wr){
          var ct=(pr.contacts&&pr.contacts[0])||{};
          st={rest:+(pr.restitution||0).toFixed(2),
              ni:+(ct.normalImpulse||0).toFixed(3),
              sep:+(pr.separation||0).toFixed(3),
              depth:+(pr.collision.depth||0).toFixed(3)};
          break;
        }
      }
      L.sub.push({vx:+(mb.velocity.x*60).toFixed(2), vy:+(mb.velocity.y*60).toFixed(2),
                  om:+(mb.angularVelocity*60).toFixed(2),
                  pair:st});
      if(L.sub.length>900)L.sub.shift();
    });
  }
  var sc=arg.scn;
  if(sc==='S2'){                       // 坐在地上的方框（右边 700~820）
    mkBoundary([[700,660],[820,660],[820,720],[700,720]],{shape:'rect',closed:true});
  }else if(sc==='S2b'){                // 悬空固定框（底边 706，留 2px 缝）—— 纯侧面碰撞，无角楔
    var bx=mkBoundary([[700,650],[820,650],[820,706],[700,706]],{shape:'rect',closed:true});
    if(bx&&bx.mb)Matter.Body.setStatic(bx.mb,true);
  }else if(sc==='S3'){                 // 地面器件（底边贴地）
    placeDevice('ground',900,720-9);
  }else if(sc==='S5'){                 // 静止的目标球
    mkBoundary([[800,660],[860,660],[860,720],[800,720]],{shape:'circle',closed:true});
  }else if(sc==='S6'){                 // 斜线（坡脚在 x=760 落地）
    mkBoundary([[560,610],[760,719]],{shape:'line',closed:false});
  }else if(sc==='S7'){                 // 平躺的轻质杆（在地面上）
    placeDevice('rod',760,720-4);
  }
  return {scn:sc,mode:PHYS_MODE,mw:!!MW,inst:!!(window.__L&&window.__L.colls)};
}"""

# 画球（真路径）：从 (x,y0) 拖到 (x,y1) —— 直径 |y1-y0|；然后等 settle 落地
# 球心最终停在 FLOOR - r - 2.325(BND_INK) 附近
DRAW_BALL = r"""(arg)=>{
  TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';
  return {armed:TOOL.armedKey};
}"""

DROP = r"""(arg)=>{
  // 在 (x, y) 生成球并等它落地（poll：mb 圆出现且 |vy|<5 持续 10 帧）
  var x=arg.x, y=arg.y, r=arg.r;
  // 直接走产品的画圆路径太绕；这里用与 draw_circle 相同的工具落墨：模拟已由 Python mouse 完成
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  Matter.Sleeping.set(B.mb,false);
  return {found:true, pos:[+B.mb.position.x.toFixed(1),+B.mb.position.y.toFixed(1)], r:B.mb.circleRadius||B.rad};
}"""

KICK = r"""(arg)=>{
  var B=null,i,nc=0,nr=0;
  // ★R120 修：不许假设「最后一个 W 圆」有半径 —— S5 的目标球两种半径字段都没有，
  //   旧写法 `(B.mb.circleRadius||B.rad).toFixed(2)` 直接抛 TypeError
  //   ⇒ 本探针从 R118 之后**一次都没能跑完**，也就从没进过回归（用户原话症状等于无尺子）。
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle'){
      nc++;
      var rr=bodies[i].rad||(bodies[i].mb&&bodies[i].mb.circleRadius)||0;
      if(rr>0){nr++; if(!B)B=bodies[i];}     // 倒序 ⇒ 取「最后一个带半径的圆」
    }
  }
  if(!B)return {err:'no-ball', circles:nc, withRad:nr};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:arg.vx/60,y:(arg.vy||0)/60});
  if(arg.om)Matter.Body.setAngularVelocity(B.mb,arg.om/60);
  window.__L.trace=true;   // 启动子步级记录
  // 采样（px/s 真值 = prop*60）
  var gen=++window.__L.SG;
  var t0=performance.now();
  (function tick(){
    if(window.__L.SG!==gen)return;
    var mb=B.mb; if(!mb||mb.dead)return;
    var np=0;
    if(MW){var LP=MW.engine.pairs.list;
      for(var q=0;q<LP.length;q++){if(!LP[q].isActive)continue;
        var pa=LP[q].bodyA.parent||LP[q].bodyA,pb=LP[q].bodyB.parent||LP[q].bodyB;
        if(pa===mb||pb===mb)np++;}}
    window.__L.frames.push({t:+(performance.now()-t0).toFixed(1),
      x:+mb.position.x.toFixed(1), y:+mb.position.y.toFixed(1),
      vx:+(mb.velocity.x*60).toFixed(1), vy:+(mb.velocity.y*60).toFixed(1),
      om:+(mb.angularVelocity*60).toFixed(3), sl:!!mb.isSleeping, np:np});
    if(performance.now()-t0<(arg.ms||6000))requestAnimationFrame(tick);
  })();
  return {kicked:true, pos:[+B.mb.position.x.toFixed(1),+B.mb.position.y.toFixed(1)],
          rest:+(B.mb.restitution||0).toFixed(3), fric:+(B.mb.friction||0).toFixed(3),
          r:+((B.mb.circleRadius||B.rad||-1)).toFixed(2), circles:nc, withRad:nr};
}"""

READ = r"""()=>{
  var L=window.__L;
  // 球相关的 Matter pair 快照（pair 对象在接触结束后仍保留，isActive 变 false）
  var ball=null,i;
  for(i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')ball=bodies[i];
  }
  var pairs=[];
  if(ball&&ball.mb&&MW){
    var lst=MW.engine.pairs.list;
    for(i=0;i<lst.length;i++){
      var pr=lst[i];
      var a=pr.collision.bodyA.parent||pr.collision.bodyA,
          b=pr.collision.bodyB.parent||pr.collision.bodyB;
      if(a===ball.mb||b===ball.mb){
        pairs.push({act:!!pr.isActive, rest:+(pr.restitution||0).toFixed(3),
          restA:+((pr.collision.bodyA||{}).restitution||0).toFixed(3),
          restB:+((pr.collision.bodyB||{}).restitution||0).toFixed(3),
          other:(b===ball.mb)?
            ('st:'+(a.isStatic?1:0)+'/r'+(+((pr.collision.bodyA||{}).restitution||0).toFixed(2))+'/v'+(a.vertices?a.vertices.length:'?')):
            ('st:'+(b.isStatic?1:0)+'/r'+(+((pr.collision.bodyB||{}).restitution||0).toFixed(2))+'/v'+(b.vertices?b.vertices.length:'?')),
          sep:+(pr.separation||0).toFixed(3)});
      }
    }
  }
  return {L:L, ballRest:ball&&ball.mb?+(ball.mb.restitution||0).toFixed(3):null, pairs:pairs,
          sub:(L&&L.sub)||[]};
}"""


def colls_near(colls, t, win=150.0):
    out = []
    for c in colls:
        if abs(c["t"] - t) <= win:
            out.append(c)
    return out


def classify(a, b):
    """给每个「单帧 |vx| 骤降」候选贴标签。
    ★R120：旧版把三类现象**一律**叫「急刹」，于是命中数里混着大量正常现象，
    结论不可用（这就是它从 R118 起「看着有输出、其实没人能用」的原因）。
      · 反弹       ：vx 反号（球被弹回来了）—— 这是修复后**期望**出现的形态
      · 滑动转滚动 ：ω 上升 —— 球从滑动过渡到纯滚动，vx 必然掉（正确物理）
      · 真·急刹    ：其余 ⇒ 这才是用户原话「突然急刹」的形态
    """
    if a["vx"] * b["vx"] <= 0 and b["vx"] != 0 and abs(b["vx"]) >= 0.15 * abs(a["vx"]):
        return "反弹"
    if b["om"] > a["om"] * 1.15:
        return "滑动转滚动"
    return "真·急刹"


def analyze(scn, frames, colls):
    if len(frames) < 10:
        print("  !! 帧数不足 (%d)" % len(frames))
        return {"n": 0, "真·急刹": 0, "反弹": 0, "滑动转滚动": 0}
    hits = []
    for i in range(1, len(frames)):
        a, b = frames[i - 1], frames[i]
        if abs(a["vx"]) > 60 and abs(b["vx"]) < 0.6 * abs(a["vx"]) and abs(b["vy"]) < 40:
            hits.append(i)
    print("  采样 %d 帧 (%.0fms)  末态 vx=%.1f vy=%.1f ω=%.2f sleeping=%s"
          % (len(frames), frames[-1]["t"], frames[-1]["vx"], frames[-1]["vy"],
             frames[-1]["om"], frames[-1]["sl"]))
    vmax = max((abs(f["vx"]) for f in frames), default=0)
    print("  |vx| 峰值 %.1f px/s   collisionStart 共 %d 次" % (vmax, len(colls)))
    cnt = {"n": 0, "真·急刹": 0, "反弹": 0, "滑动转滚动": 0}
    if not hits:
        print("  —— 单帧 |vx| 掉 >40% 的帧：0 处")
        return cnt
    # 去重：连续命中的只报第一帧
    ded = [hits[0]] + [h for h, hp in zip(hits[1:], hits) if h - hp > 3]
    cnt["n"] = len(ded)
    print("  ★单帧 |vx| 骤降候选 %d 处（按形态学分类）：" % len(ded))
    for h in ded[:8]:
        a, b = frames[h - 1], frames[h]
        cls = classify(a, b)
        cnt[cls] += 1
        print("    t=%.0fms  x=%.0f y=%.0f np=%s   vx %.1f → %.1f  vy=%.1f  ω %.2f→%.2f   [%s]"
              % (b["t"], b["x"], b["y"], b.get("np"), a["vx"], b["vx"], b["vy"],
                 a["om"], b["om"], cls))
        for c in colls_near(colls, b["t"])[:3]:
            print("       collisionStart t=%.1f  %s × %s  relV=%.1f"
                  % (c["t"], c["a"], c["b"], c["rv"]))
    print("    ⇒ 真·急刹 %d / 反弹 %d / 滑动转滚动 %d"
          % (cnt["真·急刹"], cnt["反弹"], cnt["滑动转滚动"]))
    return cnt


def run_scenario(pg, scn, ball_geo, kick, settle_ms=1200, ms=6000, tgt=None):
    pg.reload()
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP, {"scn": scn})
    # 画球：真工具路径。click 一次 = 默认 r=10 的圆落在点击点（实测拖拽被当作点击）
    x, cy, r = ball_geo
    pg.evaluate(DRAW_BALL, {})
    if tgt:
        pg.mouse.move(tgt[0], tgt[1])
        pg.mouse.down()
        pg.mouse.up()
        pg.wait_for_timeout(600)
    pg.mouse.move(x, cy - r)
    pg.mouse.down()
    pg.mouse.move(x, cy + r, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(settle_ms)
    d = pg.evaluate(DROP, {})
    if d.get("err"):
        print("  !! %s 没找到球：%s" % (scn, d))
        return
    k = pg.evaluate(KICK, {"vx": kick.get("vx", 240), "vy": kick.get("vy", 0),
                           "om": kick.get("om", 0), "ms": ms})
    if k.get("err"):
        print("  !! %s kick 失败：%s" % (scn, k))
        return
    print("  [球] rest=%s fric=%s r=%s 起=%s" % (k["rest"], k["fric"], k["r"], k["pos"]))
    pg.wait_for_timeout(ms + 400)
    rd = pg.evaluate(READ)
    frames, colls = rd["L"]["frames"], rd["L"]["colls"]
    print("\n== %s ==" % scn)
    print("  [球] rest=%s fric=%s r=%s 起=%s  场景=%s"
          % (k.get("rest"), k.get("fric"), k.get("r"), k.get("pos"), info.get("scn")))
    if rd.get("pairs"):
        print("  [球相关 Matter pair] (%d 条)" % len(rd["pairs"]))
        for pr in rd["pairs"][:8]:
            print("     active=%s pair.rest=%s  对方(%s)  分离=%s"
                  % (pr["act"], pr["rest"], pr["other"], pr["sep"]))
    cnt = analyze(scn, frames, colls)
    sub = rd.get("sub") or []
    if sub:
        # ★定位急刹子步：vx 从 >60px/s 跳到 <10px/s 的那条（±20 子步窗口打印）
        j0 = None
        for i in range(1, len(sub)):
            if abs(sub[i-1]["vx"]) > 60 and abs(sub[i]["vx"]) < 10:
                j0 = i
                break
        print("  [子步尾迹] 共 %d 条；急刹子步=%s"
              % (len(sub), ("#%d" % j0) if j0 is not None else "未命中（打印末 30 条）"))
        if j0 is not None:
            lo, hi = max(0, j0 - 20), min(len(sub), j0 + 21)
        else:
            lo, hi = max(0, len(sub) - 30), len(sub)
        for i in range(lo, hi):
            s = sub[i]
            ps = s.get("pair")
            mark = "  <<<" if (j0 is not None and i == j0) else ""
            print("   #%3d vx=%8.2f vy=%7.2f om=%7.2f   %s%s"
                  % (i, s["vx"], s["vy"], s["om"],
                     ("rest=%s ni=%s sep=%s depth=%s" % (ps["rest"], ps["ni"], ps["sep"], ps["depth"])) if ps else "-",
                     mark))


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1000)

        # S1 平地 baseline（球心 cy = FLOOR-30，r=30）
        run_scenario(pg, "S1", (300, FLOOR_Y - 30, 30), {"vx": 240})
        # S1b 大初速撞右墙（R116d 当年急刹点）
        run_scenario(pg, "S1b", (1100, FLOOR_Y - 30, 30), {"vx": 600})
        # S2 坐地方框侧壁
        run_scenario(pg, "S2", (300, FLOOR_Y - 30, 30), {"vx": 240})
        # S2b 悬空固定框：纯侧面碰撞（无角楔）
        run_scenario(pg, "S2b", (300, FLOOR_Y - 30, 30), {"vx": 240})
        # S3 地面器件（器件顶 702，球放器件上：cy = 702-30-3≈669）
        run_scenario(pg, "S3", (700, FLOOR_Y - 51, 30), {"vx": 240})
        # S4a/S4b 自旋
        run_scenario(pg, "S4a", (300, FLOOR_Y - 30, 30), {"vx": 240, "om": 8})
        run_scenario(pg, "S4b", (300, FLOOR_Y - 30, 30), {"vx": 240, "om": -8})
        # S5 球撞球（target=点击放的默认球）
        run_scenario(pg, "S5", (300, FLOOR_Y - 30, 30), {"vx": 600}, tgt=(830, 700))
        # S6 斜面→平地
        run_scenario(pg, "S6", (600, 560, 30), {"vx": 0}, settle_ms=2500, ms=5000)
        # S7 平躺杆
        run_scenario(pg, "S7", (300, FLOOR_Y - 30, 30), {"vx": 240})
        br.close()

    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR118A_ALL_OK: %s" % (not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
