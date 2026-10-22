# -*- coding: utf-8 -*-
"""_diag_r101a_rodflat.py —— 量「轻质杆平放在地面时不断抖动」（用户 R101 第 1 条）。

用户原话：「轻质杆有bug，平方（平放）在地面时一直在地面附近卡bug，不断抖动」

★思路：不猜，把「谁在搬杆」分三路记账，逐帧对齐看：
    ① `rodIntegrate`（重力+耗散+锚点投影）搬了多少 y
    ② `rodResolve`（支撑冲量 + 有界位置推出）搬了多少 y
    ③ 帧边界（用户看到的）上的 y / th 序列 —— 真正的产物
  另外记 `_hinge`（本子步是否吃到铰链接触）：平放时两个接触点都在**端点**上，
  `|sAlong| = 半长 > ROD_PIVOT_BAND×半长` ⇒ 理论上永远不该是铰链。若实测 _hinge 频繁为真，
  那就是「平放被当成跷跷板」——质心速度被清零、只留转动，抖动就来自这里。

用法：python _diag_r101a_rodflat.py [html]
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R101a rodflat baseline: %s" % HTML)

SETUP = """(mode)=>{
  ensureMatter&&ensureMatter();clearAll();
  // ---- A/B：杆那一支的三种口径（只改 walls 的杆分支，其余一字不动）------------------
  //   mode 0 = 原样（B.hh=4 当半高 + 地面 0.5 反弹）
  //   mode 1 = 地面用**墨迹半厚 2**（与 rodResolve 同口径）+ 不反弹
  //   mode 2 = 地面 + 左右墙都**交给 rodResolve**（那里是正规的接触冲量 + 有界位置推出），
  //            walls 只保留顶边
  var _walls=walls;
  walls=function(Bb){
    if(Bb&&Bb.kind==='T'&&mode>0){
      var lenh=(Bb.len||170)/2,c=Math.abs(Math.cos(Bb.th||0)),s=Math.abs(Math.sin(Bb.th||0));
      if(mode===2){
        var ey2=lenh*s+2*c;
        if(Bb.y-ey2<-8){Bb.y=-8+ey2;Bb.vy=Math.abs(Bb.vy)*0.5;if(Math.abs(Bb.vy)<60)Bb.vy=0;}
        return;
      }
      var t=2,ex=lenh*c+t*s,ey=lenh*s+t*c;
      if(Bb.y-ey<-8){Bb.y=-8+ey;Bb.vy=Math.abs(Bb.vy)*0.5;if(Math.abs(Bb.vy)<60)Bb.vy=0;}
      if(Bb.y+ey>groundY){Bb.y=groundY-ey;if(Bb.vy>0)Bb.vy=0;}
      if(Bb.x-ex<-8){Bb.x=-8+ex;Bb.vx=Math.abs(Bb.vx)*0.5;if(Math.abs(Bb.vx)<60)Bb.vx=0;}
      if(Bb.x+ex>W+8){Bb.x=W+8-ex;Bb.vx=-Math.abs(Bb.vx)*0.5;if(Math.abs(Bb.vx)<60)Bb.vx=0;}
      return;
    }
    return _walls(Bb);
  };
  // 平放：杆心摆在地面上方 40px，水平（th=0）。
  // R102（杆无重力）夹具修正：不再有重力替它下落 —— 给一记向下的初速让它**走到**地面，
  // 否则它悬在 680 不动，P6/P7 量的「落点高度/不反弹」全变成平凡结果。
  var gy=(typeof groundY!=='undefined')?groundY:720;
  var R=makeRod(500,gy-40,0,0);setRodLen(R,170,true);R.vy=500;
  window.__R=R;
  var M={pushDy:0,pushN:0,integDy:0,integN:0,hinge:0,resN:0,tr:[]};
  window.__M=M;
  function note(tag,b,a){ if(Math.abs(a-b)>0.01&&M.tr.length<200)M.tr.push([tag,+b.toFixed(3),+a.toFixed(3)]); }
  var _rs=rodResolve;
  rodResolve=function(B){var y0=B.y,v0=B.vy||0;var r=_rs(B);
    if(B===R){M.pushDy+=B.y-y0;M.pushN++;M.resN++;if(B._hinge)M.hinge++;note('R',v0,B.vy||0);} return r;};
  var _it=rodIntegrate;
  rodIntegrate=function(B,dt){var y0=B.y,v0=B.vy||0;var r=_it(B,dt);
    if(B===R){M.integDy+=B.y-y0;M.integN++;note('I',v0,B.vy||0);} return r;};
  var REC=[];window.__REC=REC;
  (function loop(){
    REC.push([Math.round(performance.now()),R.y,R.th,R.vy||0,R.om||0,0,R._hinge?1:0]);
    if(REC.length<4000)requestAnimationFrame(loop);
  })();
  return {gy:gy,y0:R.y,th:R.th,len:R.len,mb:!!R.mb,
          hh:R.hh,hw:R.hw,bnd:typeof BND_INK!=='undefined'?BND_INK:null,
          pen:typeof PEN_HW!=='undefined'?PEN_HW:null};}"""

READ = """()=>{var R=window.__R,M=window.__M;
  return {rec:window.__REC.slice(),tr:M.tr.slice(),mb:{x:R.mb?R.mb.position.x:null,y:R.mb?R.mb.position.y:null},
          pushDy:M.pushDy,pushN:M.pushN,integDy:M.integDy,integN:M.integN,
          hinge:M.hinge,resN:M.resN,
          gy:(typeof groundY!=='undefined')?groundY:720,
          len:R.len,anc:[R.anc&&R.anc[0]?1:0,R.anc&&R.anc[1]?1:0],
          rodhh:(typeof ROD_HH!=='undefined')?ROD_HH:null};}"""

# 第二阶段：带 1400px/s 下坠初速「落到」地面（原从 320px 高处靠重力落，落速 ~1275px/s；
# R102 杆无重力后必须自带初速，量「落地后有没有弹起来」的判据不变）
SETUP2 = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var gy=(typeof groundY!=='undefined')?groundY:720;
  var R=makeRod(500,gy-320,0,0);setRodLen(R,170,true);R.vy=1400;
  window.__R2=R;
  var REC=[];window.__REC2=REC;
  (function loop(){ REC.push([Math.round(performance.now()),R.y]); if(REC.length<1600)requestAnimationFrame(loop); })();
  return {gy:gy,y0:R.y};}"""


READ2 = """()=>{var R=window.__R2;
  return {rec:window.__REC2.slice(),hh:(typeof ROD_HH!=='undefined')?ROD_HH:null,
          gy:(typeof groundY!=='undefined')?groundY:720};}"""


def ab(viewport=(1400, 900), html=None, modes=(0, 1, 2)):
    """A/B：三种口径各跑一次，只打印数据（不改产品）。"""
    out = {}
    for md in modes:
        with Suite(viewport=viewport, html=html or HTML) as s:
            pg = s.page
            pg.goto(s.url)
            pg.wait_for_timeout(900)
            st = pg.evaluate(SETUP, md)
            pg.wait_for_timeout(2500)
            pg.evaluate("()=>{var M=window.__M;M.pushDy=0;M.integDy=0;M.hinge=0;M.resN=0;M.tr.length=0;window.__REC.length=0;}")
            pg.wait_for_timeout(1600)
            d = pg.evaluate(READ)
            rec = d["rec"]
            ys = [r[1] for r in rec]
            vys = [r[3] for r in rec]
            ths = [r[2] for r in rec]
            out[md] = dict(
                ypp=max(ys) - min(ys), ymin=min(ys), ymax=max(ys), ymean=sum(ys) / len(ys),
                vpp=max(vys) - min(vys),
                thpp=(max(ths) - min(ths)) * 180 / 3.14159265,
                push=d["pushDy"], integ=d["integDy"], hinge=d["hinge"], n=len(rec))
            print("  mode %d: y 均值=%.3f 峰峰=%.3f（%.3f~%.3f）  vy 峰峰=%.1f  th 峰峰=%.4f°  "
                  "push=%.2f integ=%.2f _hinge=%d 帧=%d"
                  % (md, out[md]["ymean"], out[md]["ypp"], out[md]["ymin"], out[md]["ymax"],
                     out[md]["vpp"], out[md]["thpp"], d["pushDy"], d["integDy"],
                     d["hinge"], len(rec)))
    return out


def rodflat_group(s, pg):
    """R101 整轮探针的一个组：由 `_probe_r101.py` 在**已开好的** Suite 上调用。
    本文件仍可独立运行（`main()` 会自己开 Suite 再调它）。
    改造是纯机械的，见 `_tmp_mk_group_r101.py` 的文件头。"""
    st = pg.evaluate(SETUP, 0)
    print("SETUP %s" % st)
    pg.wait_for_timeout(2500)          # 落体 + 安定
    snap = pg.evaluate("()=>{var M=window.__M;var r={pushDy:M.pushDy,integDy:M.integDy,hinge:M.hinge,resN:M.resN};M.pushDy=0;M.integDy=0;M.hinge=0;M.resN=0;window.__REC.length=0;return r;}")
    print("落体+安定阶段累计：%s" % snap)
    pg.wait_for_timeout(1600)          # 观察窗
    d = pg.evaluate(READ)
    rec = d["rec"]
    print("观察窗 %.2fs，%d 帧；pushDy=%.3f(%.0f 次) integDy=%.3f(%.0f 次) _hinge=%d/%d"
          % (len(rec) / 60.0, len(rec), d["pushDy"], d["pushN"],
             d["integDy"], d["integN"], d["hinge"], d["resN"]))
    print("地面 y=%.1f  杆长=%.1f  锚定=%s  mb=(%s,%s)"
          % (d["gy"], d["len"], d["anc"], d["mb"]["x"], d["mb"]["y"]))
    print("  ★几何口径：B.hh=%s  B.hw=%s  BND_INK=%s  PEN_HW=%s"
          % (st.get("hh"), st.get("hw"), st.get("bnd"), st.get("pen")))
    print("  ⇒ walls() 的落点 = groundY − ey = %.3f（ey=B.hh，水平时）；"
          "rodResolve 的接触线 = groundY − 2 = %.3f"
          % (d["gy"] - (st.get("hh") or 0), d["gy"] - 2))
    if not rec:
        s.chk("P1 观察窗有帧", False, "rec 为空")
        s.skip_report()
        return not s.failed
    ys = [r[1] for r in rec]
    ths = [r[2] for r in rec]
    vys = [r[3] for r in rec]
    oms = [r[4] for r in rec]
    hg = [r[6] for r in rec]
    t0 = rec[0][0]
    mny = sum(ys) / len(ys)
    print("  y  均值=%.3f  峰峰=%.3f  min=%.3f max=%.3f"
          % (mny, max(ys) - min(ys), min(ys), max(ys)))
    print("  th 峰峰=%.5f rad (%.3f°)   vy 峰峰=%.2f   om 峰峰=%.4f"
          % (max(ths) - min(ths), (max(ths) - min(ths)) * 180 / 3.14159265,
             max(vys) - min(vys), max(oms) - min(oms)))
    print("  _hinge 帧数 = %d / %d" % (sum(hg), len(hg)))
    # 主导频率：以均值为阈数穿越
    cross = 0
    for i in range(1, len(ys)):
        if (ys[i - 1] - mny) * (ys[i] - mny) < 0:
            cross += 1
    span = (rec[-1][0] - t0) / 1000.0
    print("  穿越次数=%d  ⇒ 主导频率≈%.1f Hz（观察窗 %.2fs）"
          % (cross, cross / 2.0 / max(0.001, span), span))
    print("  末 12 帧 y = %s" % ["%.3f" % v for v in ys[-12:]])
    print("  末 12 帧 vy= %s" % ["%.2f" % v for v in vys[-12:]])
    tr = d["tr"]
    print("  vy 变化迹（tag: I=rodIntegrate 内、R=rodResolve 内；共 %d 条）:" % len(tr))
    for row in tr[:24]:
        print("     %s  %8.3f → %8.3f" % (row[0], row[1], row[2]))
    s.chk("P1 观察窗够长（≥900ms）", span >= 0.9, "span=%.2fs" % span)
    s.chk("P2 平放不乱转（th 峰峰 < 2°，平放不该被当跷跷板）",
          max(ths) - min(ths) < 0.035,
          "th 峰峰=%.3f°" % ((max(ths) - min(ths)) * 180 / 3.14159265))
    s.chk("P3 平放不抖（y 峰峰 < 0.3px；改前 0.717~3.73）", max(ys) - min(ys) < 0.3,
          "y 峰峰=%.3fpx（%.3f~%.3f）" % (max(ys) - min(ys), min(ys), max(ys)))
    s.chk("P4 平放不该被判成铰链接触（_hinge 帧数 = 0）", sum(hg) == 0,
          "_hinge=%d/%d 帧" % (sum(hg), len(hg)))
    # P6：落点必须 = groundY − ROD_HH（杆的碰撞半厚），**不能**停在 groundY − B.hh(=716)
    hh = st.get("hh")
    rodhh = d.get("rodhh")
    print("  ROD_HH=%s" % rodhh)
    want_y = d["gy"] - (rodhh if rodhh else 2)
    s.chk("P6 停在地面线上（= groundY − ROD_HH），不是悬空 2px 的 groundY − B.hh",
          abs(mny - want_y) < 0.3,
          "y 均值=%.3f  期望 %.3f（B.hh=%s ⇒ 悬空线 %.1f）"
          % (mny, want_y, st.get("hh"), d["gy"] - (st.get("hh") or 0)))
    # ---- 第二阶段：高落不反弹（改前的地面夹子是 0.5 恢复系数的蹦床）-------------------
    st2 = pg.evaluate(SETUP2)
    pg.wait_for_timeout(2200)
    d2 = pg.evaluate(READ2)
    rec2 = d2["rec"]
    ys2 = [r[1] for r in rec2]
    i0 = None
    for i, v in enumerate(ys2):
        if v + 2 >= d2["gy"] - 0.2:
            i0 = i
            break
    if i0 is None:
        s.chk("P7 高落后落到地面线（能观测到反弹判据）", False, "全程未触地")
    else:
        rebound = max(ys2[i0:]) - ys2[i0]
        print("  高落：触地帧 idx=%d y=%.3f → 之后最高 y=%.3f（回升 %.3f）"
              % (i0, ys2[i0], max(ys2[i0:]), rebound))
        s.chk("P7 高落后**不反弹**（回升 < 0.5px；改前地面有 0.5 恢复系数的蹦床）",
              rebound < 0.5, "回升=%.3fpx（触地 y=%.3f，全程最低 y=%.3f）"
              % (rebound, ys2[i0], min(ys2)))
    s.chk("P5 无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    s.skip_report()

def main(viewport=(1400, 900), html=None):
    with Suite(viewport=viewport, html=html or HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        rodflat_group(s, pg)
        s.skip_report()
    return not s.failed


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "ab":
        print("---- A/B：杆的地面口径 ----")
        ab(html=HTML if len(sys.argv) < 3 else sys.argv[2])
    else:
        ok = main()
        print("R101A_RODFLAT_DIAG_OK: %s" % ok)
