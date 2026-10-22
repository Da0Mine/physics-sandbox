# -*- coding: utf-8 -*-
# _diag_r174.py —— 物体【角】上连杆之后是否"凭空受力"（匀速漂移）
#   夹具：顶部固定墙 ── 杆端0 ── 杆端1【钉在方块的角上】⇒ 方块悬挂在角上
#   判据（末态 + 绝对量）：
#     · 静置 2.0s 之后取 1.5s 窗口：质心位移 ≤ 3px、速度 ≤ 5px/s ⇒ 不再被凭空搬运
#     · 对照：若故意留一个残留 grab（kind='body'），应看到明显位移（证明尺子有牙）
import os, sys
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = """()=>{
  closeMenu&&closeMenu();
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  for(var k=freeL.length-1;k>=0;k--)killLetter(freeL[k]);
  PHYS_MODE='uni';TIME_SCALE=1;TOOL.mode=null;
  if(grab){grab.kind=null;grab.obj=null;}window.__ptrDown=false;
  placeDevice('ground',600,900);
  // 顶部固定墙（当作天花板）
  var wall=mkBoundary([[380,180],[620,180],[620,210],[380,210]],{shape:'poly',closed:true});
  wall.fixed=true;if(wall.mb)Matter.Body.setStatic(wall.mb,true);
  // 方块：中心(500,340)，角 左上(470,320) 右上(530,320)
  var B=mkBoundary([[470,320],[530,320],[530,360],[470,360]],{shape:'poly',closed:true});
  Matter.Sleeping.set(B.mb,false);
  window.__B=B;window.__wall=wall;
  return {bx:B.x,by:B.y};}"""

def sample(pg):
    return pg.evaluate("""()=>{var B=window.__B;
      return {x:+B.x.toFixed(2),y:+B.y.toFixed(2),
              v:B.mb?+Math.hypot(B.mb.velocity.x*60,B.mb.velocity.y*60).toFixed(2):null,
              th:B.mb?+B.mb.angle.toFixed(4):null};}""")

def run(pg, label, residual=False):
    pg.evaluate(SETUP)
    pg.wait_for_timeout(200)
    pg.evaluate("""()=>{
      var B=window.__B,wall=window.__wall;
      var rod=makeRod(500,270);
      rodPlaceEnds(rod,500,195,500,320,true);          // 端0 贴天花板，端1 贴方块上边中点附近
      rod.anc=[{B:wall},{B:B}];
      /* ★把端1 钉到【左上角】(470,320)：按角吸附的语义给本地偏移 */
      var e1=rodEndWorld(rod,1);
      springAnchorOffset(rod,0);
      rod.anc[1]={B:B};springAnchorOffset(rod,1);
      window.__rod=rod;
      return true;}""")
    pg.evaluate("""()=>{var rod=window.__rod,B=window.__B;
      /* 精确摆到角：把杆端1 放到角 (470,320)，再重算本地偏移 */
      var e0=rodEndWorld(rod,0);
      rodPlaceEnds(rod,e0.x,e0.y,470,320,true);
      rod.anc[1]={B:B};springAnchorOffset(rod,1);
      window.__len0=+rod.len.toFixed(2);}""")
    if residual:
        pg.evaluate("()=>{grab={kind:'body',obj:window.__B,gx:0,gy:0,lx:0,ly:0,t:performance.now()};window.__ptrDown=false;}")
    # 判据修正（第一版判据是错的）：挂在角上的物体 = 单摆，在无空气阻力、e=0 的设定下
    #  本来就不会停（速度永远不为 0）。「凭空受力」的特征不是"有速度"，而是
    #  单向匀速平移（REC 实证：x 544→639、y 不变、21~42px/s）。
    #  ⇒ 判据换成：① 前 1.5s 与后 1.5s 的质心均值之差 ≤3px（没有单向漂移）
    #     ② 位置序列有界（最大偏离均值 ≤40px = 在摆动，不是被搬走）。
    pg.wait_for_timeout(1500)
    pts = []
    for _ in range(15):
        s = sample(pg); pts.append((s["x"], s["y"])); pg.wait_for_timeout(200)
    mx = sum(p[0] for p in pts) / len(pts); my = sum(p[1] for p in pts) / len(pts)
    amp = max(((p[0] - mx) ** 2 + (p[1] - my) ** 2) ** 0.5 for p in pts)
    m1 = [pts[i] for i in range(0, 7)]; m2 = [pts[i] for i in range(8, 15)]
    c1 = (sum(p[0] for p in m1) / len(m1), sum(p[1] for p in m1) / len(m1))
    c2 = (sum(p[0] for p in m2) / len(m2), sum(p[1] for p in m2) / len(m2))
    drift = ((c2[0] - c1[0]) ** 2 + (c2[1] - c1[1]) ** 2) ** 0.5
    rodlen = pg.evaluate("()=>({len:window.__rod?+(window.__rod.len).toFixed(2):null,len0:window.__len0,anc:window.__rod?[!!(window.__rod.anc&&window.__rod.anc[0]),!!(window.__rod.anc&&window.__rod.anc[1])]:null})")
    print("%s: 质心均值(%s,%s)  3s 内摆幅=%.1fpx  前段均值(%s,%s)→后段(%s,%s) 漂移=%.2fpx  杆长 %s→%s 锚定=%s"
          % (label, round(mx, 1), round(my, 1), amp, round(c1[0], 1), round(c1[1], 1),
             round(c2[0], 1), round(c2[1], 1), drift, rodlen["len0"], rodlen["len"], rodlen["anc"]))
    print("    轨迹:", " ".join("%d,%d" % (round(p[0]), round(p[1])) for p in pts))
    print("    ⇒ %s" % ("OK 有界摆动、无单向漂移" if (drift <= 3.0 and amp <= 40.0) else "★疑似凭空受力（单向搬运）"))
    return drift

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1200, "height": 860})
    pg.on("pageerror", lambda ex: print("  [PAGEERROR]", str(ex)[:160]))
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(900)
    run(pg, "① 干净态（无残留 grab）")
    run(pg, "② 对照：故意留残留 grab", residual=True)
    br.close()
print("DONE")
