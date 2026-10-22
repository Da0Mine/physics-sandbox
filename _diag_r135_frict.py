# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：摸清「公式体在面上滑动」的可用入口与字段名。
动机：1791354654888「滑动（公式体）没有摩擦」——先确认能不能程序化造出这个场景。
"""
import os, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

PROBE = """()=>{
  var o={};
  o.presets = (typeof WHOLE_PRESETS!=='undefined')?WHOLE_PRESETS.map(function(p){return p.name;}):null;
  o.has = {
    groundY: (typeof groundY!=='undefined')?groundY:null,
    W: (typeof W!=='undefined')?W:null,
    world: (typeof world!=='undefined'),
    openFormulaMenu: (typeof openFormulaMenu==='function'),
    dissolveBody: (typeof dissolveBody==='function'),
    applyWFrict: (typeof applyWFrict==='function'),
    W_FRICT_PRESETS: (typeof W_FRICT_LEVELS!=='undefined')?'W_FRICT_LEVELS':null
  };
  if(typeof bodies!=='undefined'&&bodies.length){
    var B=bodies[0];
    var ks=Object.keys(B).filter(function(k){return /fric|mu|Frict/i.test(k);});
    o.bodyFricKeys=ks.map(function(k){return [k,B[k]];});
    o.bodySample={x:B.x,y:B.y,hw:B.hw,hh:B.hh,vx:B.vx,vy:B.vy,kind:B.kind,hasMb:!!B.mb};
    if(B.mb)o.mbFric={friction:B.mb.friction,frictionStatic:B.mb.frictionStatic,frictionAir:B.mb.frictionAir,mass:B.mb.mass,isStatic:B.mb.isStatic};
  } else o.bodyFricKeys='(场上无物体)';
  // 参数定义里跟摩擦有关的
  try{
    var pd=[];
    for(var k in PARAMS){ if(/fric|mu/i.test(k)) pd.push([k,PARAMS[k].key,PARAMS[k].label,PARAMS[k].def,PARAMS[k].unit]); }
    o.paramFric=pd;
  }catch(e){o.paramFric='ERR '+e;}
  return o;
}"""

def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1260, "height": 900})
        pg.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop')}catch(e){}")
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof openSettings === 'function'", timeout=30000)
        pg.wait_for_timeout(500)
        print("--- 入口/字段 ---")
        print(json.dumps(pg.evaluate(PROBE), ensure_ascii=False, indent=1)[:2600])
        print("pageerror:", errs)
        b.close()
    print("DIAG_R135_FRICT DONE")

main()
