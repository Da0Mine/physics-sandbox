# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-13 —— 把 B/E 源、黑洞、凹槽、固定铰链等也排一遍。"""
import os, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
say = lambda *a: print(*a, flush=True)
SNIP = """()=>{
  var out=[];
  for(var i=0;i<bodies.length;i++){
    var o=bodies[i];
    out.push({tag:o.__tag||('kind='+o.kind), kind:o.kind, hasMb:!!o.mb,
      mbStatic:(o.mb?!!o.mb.isStatic:null), fixed:!!o.fixed, dead:!!o.dead,
      frozen:trailFrozen(o),
      wouldFlip:(!!(o.mb&&o.mb.isStatic)&&!o.fixed&&!o.dead)});
  }
  return out;}"""
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={"width":1280,"height":860})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("typeof spawnField === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      function add(n,o){ if(o)o.__tag=n; return o; }
      add('B源', spawnField('B', 300, 260, 0, 0));
      add('E源', spawnField('E', 560, 260, 0, 0));
      add('引力场g', spawnField('g', 820, 260, 0, 0));
      add('弹簧', makeSpring(1080, 300, 1300, 300));
      return true;}""")
    pg.wait_for_timeout(1200)
    for x in pg.evaluate(SNIP): say("   ", json.dumps(x, ensure_ascii=False))

    # 黑洞：史瓦西半径公式
    pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var ps=null; for(var i=0;i<WHOLE_PRESETS.length;i++)if(WHOLE_PRESETS[i].name==='2GM/c²')ps=WHOLE_PRESETS[i];
      var H=spawnWhole(ps, 500, 300); if(H)H.__tag='黑洞前身';
      window.__H=H; return true;}""")
    pg.wait_for_timeout(2500)
    say("   黑洞: ", json.dumps(pg.evaluate("""()=>{var o=window.__H;
      return {hasMb:!!(o&&o.mb), mbStatic:(o&&o.mb?!!o.mb.isStatic:null), fixed:!!(o&&o.fixed),
              dead:!!(o&&o.dead), bh:!!(o&&(o.__bh||o.bh)), frozen:(o?trailFrozen(o):null),
              wouldFlip:(!!(o&&o.mb&&o.mb.isStatic)&&!o.fixed&&!o.dead)};}"""), ensure_ascii=False))
    say("   黑洞后 bodies:", json.dumps(pg.evaluate(SNIP), ensure_ascii=False))
    say("PAGEERRORS:", errs if errs else "无"); say("DONE"); b.close()
