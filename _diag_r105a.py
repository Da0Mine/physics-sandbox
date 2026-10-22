# -*- coding: utf-8 -*-
"""_diag_r105a.py —— R105 诊断（第 1 批）

用户本轮 7 条投诉，本文件先做「能被一条桌面鼠标手势复现」的那几条的**量化诊断**。
每个组都可以单独跑（`--g A`），默认全跑。

组 A  R105-3  轻质杆锚到物体上后，铰链销标记画在哪一端？
      量法：canvas 清空 → **只调 drawRodPlank(rod)**（产品自己的杆渲染）→
            分别在两端 9px 圆盘内数非白像素。被锚住的那一端应当明显更墨（销 = 实心点 + 外圈）。
      这条量的是**产物**（像素），不是「函数被调用」。

用法： D:/python3.12.1/python.exe _diag_r105a.py [基线html名] [组名...]
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
GROUPS = [a.upper() for a in sys.argv[2:]] if len(sys.argv) > 2 else ["A"]
print("R105 诊断 a  基线 = %s  组 = %s" % (HTML, GROUPS))

# 通用：清场 + 重力开关 + 只画一根杆并扫描两端的墨量
# ★R105 仪器坑（新）：Playwright 的 `evaluate(字符串)` 会把**求值结果**当函数调用 ——
#   注入串若以 `window.__xxx=function(){…}` 结尾，CompletionValue 就是那个函数，于是
#   它会被立刻调用一次（实测：`__grav(on=undefined)` → `GRAV=0` → `MW.engine` 为 null 崩）。
#   ⇒ 注入串一律写成**箭头函数并显式 return**，不要靠语句列表兜底。
TOOLS = r"""()=>{
window.__clear=function(){
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  return bodies.length;
};
if(window.__g0==null)window.__g0=null;
// ★MW 在页面刚加载时是 **null**（还没有任何刚体 ⇒ ensureMatter 没跑过）⇒ 这里必须自己兜。
window.__grav=function(on){
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=on?window.__g0:0;
  if(MW&&MW.engine&&MW.engine.gravity)MW.engine.gravity.y=GRAV/1000;
  return GRAV;
};
// 只画被测的杆（白底 + drawRodPlank），再数两端圆盘里的非白像素。
window.__rodEndInk=function(rod,R){
  var Wp=cv.width,Hp=cv.height;
  cvx.setTransform(1,0,0,1,0,0);
  cvx.fillStyle='#fff';cvx.fillRect(0,0,Wp,Hp);
  drawRodPlank(rod);
  var img=cvx.getImageData(0,0,Wp,Hp).data;
  var out=[];
  for(var k=0;k<2;k++){
    var e=rodEndWorld(rod,k),n=0;
    for(var y=(e.y-R)|0;y<=(e.y+R);y++)
      for(var x=(e.x-R)|0;x<=(e.x+R);x++){
        if(x<0||y<0||x>=Wp||y>=Hp)continue;
        var dx=x-e.x,dy=y-e.y;
        if(dx*dx+dy*dy>R*R)continue;
        var i=(y*Wp+x)*4;
        if(img[i]<245||img[i+1]<245||img[i+2]<245)n++;
      }
    out.push(n);
  }
  return out;
};
return 'r105a_ready';
}"""


def rod_anchor_fixture(pg):
    """造一个字母方框 + 一根杆，让**索引 1 端**压在方框顶边附近，然后走产品自己的 rodTryAnchor。"""
    return pg.evaluate(r"""()=>{
      window.__clear();
      if(typeof ensureMatter==='function')ensureMatter();
      window.__grav(false);
      if(typeof ensureMatter==='function')ensureMatter();
      var L=BODY(700,755);L.hw=45;L.hh=45;L.th=0;
      L.fixed=true;if(L.mb)Matter.Body.setStatic(L.mb,true);
      var rod=makeRod(640,712,0,0);
      setRodLen(rod,170,false);
      // ★入参按**索引**：rodPlaceEnds(B,e0x,e0y,e1x,e1y) ⇒ index0=(580,712)、index1=(700,712)
      rodPlaceEnds(rod,580,712,700,712,true);
      var w0=rodEndWorld(rod,0),w1=rodEndWorld(rod,1);
      var d1=distToHost(L,w1.x,w1.y),d0=distToHost(L,w0.x,w0.y);
      rodTryAnchor(rod);
      return {anc:[rod.anc[0]!==null,rod.anc[1]!==null],   // ★注意语义：true = 这一端**已锚**
              e0:[+rodEndWorld(rod,0).x.toFixed(2),+rodEndWorld(rod,0).y.toFixed(2)],
              e1:[+rodEndWorld(rod,1).x.toFixed(2),+rodEndWorld(rod,1).y.toFixed(2)],
              d0:+d0.toFixed(2),d1:+d1.toFixed(2),
              snap:typeof ROD_SNAP!=='undefined'?ROD_SNAP:null,
              ink:window.__rodEndInk(rod,9)};}""")


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        pg.evaluate(TOOLS)

        if "A" in GROUPS:
            print("\n############ 组 A  R105-3 杆的锚定端标记画在哪一端 ############")
            r = rod_anchor_fixture(pg)
            print("  夹具：%s" % r)
            ink0, ink1 = r["ink"]
            # 自证：必须**恰好一端**被锚，且被锚的那一端就是离方框近的那一端（d1≈0）
            a = 0
            if r["anc"][1] and not r["anc"][0]:
                a = 1
            elif not (r["anc"][0] and not r["anc"][1]):
                a = -1
            s.chk("A1 夹具自证：恰好一端被锚，且锚的是**靠近方框的那一端**（d=%s≈0）"
                  % (r["d1"] if a == 1 else r["d0"]),
                  a == 1, "anc=[%s,%s] d0=%.2f d1=%.2f e0=%s e1=%s"
                  % (r["anc"][0], r["anc"][1], r["d0"], r["d1"], r["e0"], r["e1"]))
            if a >= 0:
                f = 1 - a
                print("     ⇒ 锚定端 = index %d；两端 9px 圆盘墨量 = [%d, %d]" % (a, ink0, ink1))
                s.chk("A2 销标记画在**锚定端**（该端墨量 ≥ 未锚端的 2 倍）",
                      r["ink"][a] >= 2 * r["ink"][f],
                      "锚定端(index %d)墨=%d 自由端(index %d)墨=%d（比值 %.2f）"
                      % (a, r["ink"][a], f, r["ink"][f],
                         (r["ink"][a] / r["ink"][f]) if r["ink"][f] else 0))

        print("\nPAGEERRORS:", s.pageerrors)
        print("DIAG_R105A_ALL_OK: %s" % (not s.failed))
        if s.failed:
            print("失败：%s" % s.failed)


if __name__ == "__main__":
    main()
