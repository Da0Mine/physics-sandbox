from playwright.sync_api import sync_playwright
import os
with sync_playwright() as p:
    br=p.chromium.launch();pg=br.new_page(viewport={"width":1000,"height":700})
    pg.goto("file:///"+os.path.abspath("index.html").replace("\\","/"))
    pg.wait_for_timeout(900)
    pg.evaluate("()=>{try{localStorage.removeItem('sandbox_ui_mode');}catch(e){};if(typeof setUIMode==='function')setUIMode('desktop');}")
    pg.wait_for_timeout(300)
    pg.evaluate("""()=>{
      for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
      for(var fi=freeL.length-1;fi>=0;fi--)killLetter(freeL[fi]);
      if(!grab||grab==null)grab={kind:null};PHYS_MODE='uni';
      placeDevice('ground',600,1400);
      var pc=[];for(var k=0;k<32;k++){var a=k/32*6.2832;pc.push([420+Math.cos(a)*60,320+Math.sin(a)*60]);}
      var B=mkBoundary(pc,{shape:'circle',rad:60,closed:true});
      B.fixed=true;if(B.mb)Matter.Body.setStatic(B.mb,true);
      var rod=makeRod(300,320);
      rodPlaceEnds(rod,380,320,428,320,true);   // 下端插到球心附近
      rod.anc=[null,null];
      pointer.x=428;pointer.y=320;
      rodSnapPreviewScan();
      return 1;}""")
    pg.wait_for_timeout(600)
    pg.screenshot(path="_shot_center_dot.png",clip={"x":250,"y":180,"width":400,"height":300})
    br.close()
print("ok")
