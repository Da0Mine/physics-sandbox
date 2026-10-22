var f=()=>{
  clearAll(); ensureMatter(); TIME_SCALE=1; GRAV=2600;
  var cx=700, cy=430, R=40;
  function board(ang,off){
    var L=150,T=8;
    var c=Math.cos(ang),s=Math.sin(ang);
    var px=cx+off*Math.cos(ang+Math.PI/2), py=cy+off*Math.sin(ang+Math.PI/2);
    var wp=[[-L,-T],[L,-T],[L,T],[-L,T]].map(function(q){
      return [px+q[0]*c-q[1]*s, py+q[0]*s+q[1]*c];});
    var b=mkBoundary(wp,{closed:true,shape:'poly'});
    b.x=px;b.y=py;
    if(b.mb){Matter.Body.setPosition(b.mb,{x:px,y:py});Matter.Body.setAngle(b.mb,0);}
    b.fixed=true; if(b.mb)Matter.Body.setStatic(b.mb,true);
    b.wFrict=0.08; b.wBounc=0;
    if(typeof applyWFrict==='function')applyWFrict(b,0.08);
    if(typeof applyWBounc==='function')applyWBounc(b);
    return b;
  }
  /* 左板 +45°、右板 −45°，交叉点在球下方（V 形），板面向内 */
  var A=board( Math.PI/4, -R*1.42), Bb=board(-Math.PI/4, R*1.42);
  var ball=mkBoundary([[cx,cy-R],[cx+R,cy],[cx,cy+R],[cx-R,cy]],
                      {closed:true,shape:'circle',rad:R});
  ball.x=cx;ball.y=cy;
  if(ball.mb){Matter.Body.setPosition(ball.mb,{x:cx,y:cy});
              Matter.Body.setAngle(ball.mb,0);
              Matter.Body.setVelocity(ball.mb,{x:(60*Math.cos(Math.PI/4))/60,(60*Math.sin(Math.PI/4))/60});
              Matter.Body.setAngularVelocity(ball.mb,0.9/60);
              Matter.Sleeping.set(ball.mb,false);}
  ball.wFrict=0.08; ball.wBounc=0;
  if(typeof applyWFrict==='function')applyWFrict(ball,0.08);
  if(typeof applyWBounc==='function')applyWBounc(ball);
  window.__V={ball:ball,ys:[],xs:[]};
  return {ball:[+ball.x.toFixed(1),+ball.y.toFixed(1)],mu:wEffMu(ball),
          rf:+ball.mb.restitution.toFixed(2),n:bodies.length};
};