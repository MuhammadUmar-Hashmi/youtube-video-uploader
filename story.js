// Beyond Ordinary • character-driven fiction stage for the local Tall Tale engine.
import * as G from 'three';
import {ctx as c} from './core/lib.js';
import {L,T} from './core/timing.js';
import {camera} from './core/engine.js';
import {interior,signBoard} from './core/world.js';
import {Toon} from './core/toon.js';
const script=await (await fetch('./script.json')).json();
const pi=Math.PI, ink='#132339', gold='#fdb542', milk='#ffefcf', teal='#116869';
const add=(p,m,x=0,y=0,z=0)=>{p.add(m);m.position.set(x,y,z);return m};
const group=(p,...v)=>add(p,new G.Group(),...v);
function shape(p,g,col,...v){
 const a=add(p,new G.Mesh(g,new G.MeshStandardMaterial({color:col,roughness:.55})),...v);
 a.castShadow=a.receiveShadow=true;return a
}
function box(p,col,x,y,z,w,h,d){return shape(p,new G.BoxGeometry(w,h,d),col,x,y,z)}
function ball(p,col,x,y,z,w,h=w,d=w){
 const a=shape(p,new G.SphereGeometry(1,28,18),col,x,y,z);a.scale.set(w,h,d);return a
}
const cyl=(p,col,x,y,z,r,h,b=r)=>shape(p,new G.CylinderGeometry(r,b,h,32),col,x,y,z);
const ring=(p,col,x,y,z,r,w)=>shape(p,new G.TorusGeometry(r,w,12,48),col,x,y,z);
function glow(a,col,n){a.material.emissive.set(col);a.material.emissiveIntensity=n;return a}
function sign(p,str,x,y,z,w,h,bg=ink,fg=milk){
 return add(p,signBoard(str,{w,h,bg,fg,font:'Inter'}),x,y,z)
}
function cast(stage,engineer){
 const actor=new Toon(engineer?{body:'#fcb842',pattern:'overalls',patCol:'#365584',hat:'bun',hatCol:'#5a3026',extra:['pencil','freckles']}:
 {body:'#eccb8c',hat:'cap',hatCol:'#854630',pattern:'vest',patCol:'#116964',neck:'bowtie',neckCol:'#be372d',extra:['mustache','glasses','blush']},{height:2.18,res:2});
 stage.add(actor.group);return actor
}
function rookBot(p){
 const bot=group(p,.72,0,-.44),head=group(bot,0,1.58);
 cyl(bot,ink,0,.27,0,.27,.48,.33);
 ball(bot,teal,0,.89,0,.36,.5,.32);
 box(bot,gold,0,1,.3,.28,.09,.04);
 ball(head,milk,0,0,0,.53,.412,.435);
 ball(head,ink,0,0,.204,.477,.342,.29);
 const eyes=[],arms=[];
 for(const k of [-1,1]){
  const ear=cyl(head,teal,k*.5,0,0,.168,.115);ear.rotation.z=pi/2;
  ball(head,gold,k*.56,0,0,.04,.114,.114);
  eyes.push(glow(ball(head,'#81fff4',k*.145,.04,.49,.042,.09,.022),'#46eaff',1.2));
  const arm=group(bot,k*.33,1.07,0);arms.push(arm);
  cyl(arm,ink,0,-.19,0,.064,.38);ball(arm,milk,0,-.39,0,.115);
 }
 const mouth=ring(head,'#aaffec',0,-.073,.481,.067,.012);
 mouth.geometry=new G.TorusGeometry(.067,.012,8,28,pi);
 cyl(head,teal,0,.48,0,.021,.21);const antenna=ball(head,gold,0,.6,0,.067);
 return (t,u,joy,thinking)=>{
  const blink=t%3.8<.12;
  eyes.forEach((a,i)=>{a.scale.y=blink?.009:thinking?.038:.086;a.rotation.z=thinking?(i?-.3:.3):0});
  mouth.rotation.z=joy?pi:0;mouth.position.y=joy?-.066:-.14;
  head.rotation.set(thinking?.22:.08+.05*Math.cos(t*3),-.29+.17*Math.sin(t*2),joy?.14:Math.sin(t*2)*.065);
  head.position.y=1.59+.023*Math.sin(t*4);
  arms[0].rotation.x=-.85-.5*Math.sin(u*pi);arms[1].rotation.z=joy?2+.24*Math.sin(t*8):.3;
  glow(antenna,joy?'#ffc346':'#e54428',.7+.55*Math.cos(t*7));
 }
}
function club(E,lab){
 const room=interior(E,{wall:lab?'#304972':'#276566',motif:lab?'#3f5884':'#317574',floor:'#8a5031',counterOn:false,picture:false,litter:false,signText:''});
 const s=room.scene,root=group(s,0,0,-2.65);
 room.window.material.color.set(lab?'#688ad0':'#ffd28e');
 add(s,new G.DirectionalLight(lab?'#96cbff':'#ffd59c',1.33),3,6,3);
 for(const k of [-1,1]){
  const shelf=group(root,k*2.48,0,-3.5);
  box(shelf,'#502e24',0,1.46,0,1.47,2.92,.39);
  for(let j=0;j<5;j++){
   box(shelf,'#b67544',0,.18+j*.53,.23,1.53,.075,.32);
   for(let b=0;b<9;b++){const h=.28+.14*Math.abs(Math.sin(j*8+b));
    box(shelf,[teal,gold,'#b54935','#8bb491',milk][(j*3+b)%5],-.57+b*.14,.22+h/2+j*.53,.25,.12,h,.18)}
  }
  const x=k*1.25;cyl(root,ink,x,1.23,-2.22,.033,2.46);
  cyl(root,gold,x,2.4,-2.22,.22,.4,.37);add(root,new G.PointLight('#ffb348',1.7,3),x,2.14,-2.22);
 }
 box(root,lab?ink:'#89462a',0,.815,.31,3.34,.15,1.29);
 box(root,gold,0,.802,.963,3.29,.025,.022);
 for(const k of [-1,1])box(root,'#412621',k*1.42,.4,.3,.16,.8,.85);
 return {s,root}
}
function cup(p,x,z){
 const g=group(p,x,.91,z);
 cyl(g,milk,0,0,0,.2,.028);cyl(g,milk,0,.128,0,.143,.215,.103);
 cyl(g,'#6d3014',0,.234,0,.132,.009);ring(g,teal,0,.212,0,.14,.009).rotation.x=pi/2;
 ring(g,milk,.149,.132,0,.067,.018);
 const steam=[0,1,2].map(()=>{const a=ball(g,'white',0,0,0,.018,.052,.018);a.material.transparent=true;return a});
 return (t,visible)=>{g.visible=visible;steam.forEach((a,i)=>{const u=(t*.62+i/3)%1;a.position.set(.05*Math.sin(6*u+i),.29+.32*u,0);a.material.opacity=.38*(1-u)})}
}
function board(p){
 const g=group(p,0,.917,.38);
 box(g,'#482722',0,0,0,1.11,.05,1.11);
 for(let i=0;i<8;i++)for(let j=0;j<8;j++)box(g,(i+j)%2?milk:teal,(i-3.5)*.13,.03,(j-3.5)*.13,.13,.016,.13);
 function piece(x,z,h,white,king=false){
  const a=group(g,(x-3.5)*.13,.04,(z-3.5)*.13),col=white?milk:ink;
  cyl(a,col,0,.013,0,.05,.026,.058);cyl(a,col,0,h*.46,0,.022,h*.72,.043);
  cyl(a,col,0,h*.76,0,.041,.016);ball(a,col,0,h*.92,0,.034);
  if(king){box(a,col,0,h+.041,0,.015,.068,.015);box(a,col,0,h+.05,0,.05,.015,.015)}
  return a
 }
 piece(0,0,.21,false,true);piece(2,2,.21,true,true);
 const queen=piece(1,4,.18,true);piece(7,6,.13,false);piece(5,6,.13,true);
 const salt=group(g,.325,.04,-.065);cyl(salt,milk,0,.107,0,.06,.214,.09);cyl(salt,'#758895',0,.235,0,.071,.055);
 sign(salt,'SALT',0,.115,.086,1.6,.77,'#a72e25').scale.setScalar(.1);
 return (u,k)=>{salt.visible=k==='salt';salt.position.y=.04+.22*(1-u)**4;
 const f=k==='move'?Math.min(1,u*1.6):0;
 queen.position.set(-.325,.04+.12*Math.sin(pi*f),.065-(script.part===2?.39:.13)*f);
 }
}

export function buildShots(E){
 const cam=camera(38),hall=club(E,false),lab=club(E,true),p=hall.root,q=lab.root;
 const george=cast(p,false),eng=cast(q,true),bot=rookBot(p),play=board(p);
 const tea=cup(p,-.86,.66),second=cup(p,.83,.66);
 box(p,'#673932',-.72,1.02,-.84,.89,1.24,.12);
 box(p,'#b55136',-.72,1.1,-.75,.76,.94,.12);
 box(p,'#673932',-.72,.49,-.4,.88,.12,.84);
 for(const k of [-1,1])box(p,'#643824',-.72+.34*k,.25,-.12,.085,.51,.085);
 const clock=group(p,0,2.69,-2.8);
 cyl(clock,ink,0,0,0,.48,.11).rotation.x=pi/2;cyl(clock,milk,0,0,.066,.438,.04).rotation.x=pi/2;
 for(let j=0;j<12;j++){let a=j*pi/6;box(clock,ink,.374*Math.sin(a),.374*Math.cos(a),.09,.02,.066,.012).rotation.z=-a}
 const hands=[.21,.31].map((h,i)=>{const a=group(clock,0,0,.115+i*.02);box(a,i?'#c13f27':ink,0,h/2,0,.025,h,.015);return a});
 const monitor=group(q,.38,1.49,.22);
 box(monitor,ink,0,0,0,1.43,.92,.15);box(monitor,teal,0,-.47,0,.2,.3,.08);
 const panel=document.createElement('canvas');panel.width=900;panel.height=540;
 const g=panel.getContext('2d'),tex=new G.CanvasTexture(panel);tex.colorSpace=G.SRGBColorSpace;
 add(monitor,new G.Mesh(new G.PlaneGeometry(1.31,.79),new G.MeshBasicMaterial({map:tex})),0,0,.086);
 const chip=group(q,-.45,.99,.65);
 box(chip,teal,0,0,0,.61,.05,.44);box(chip,ink,0,.05,0,.25,.05,.24);
 for(let k of [-1,1])for(let i=-3;i<=3;i++)box(chip,gold,.034*i,.048,.138*k,.014,.022,.05);
 const cpu=box(chip,gold,0,.097,0,.196,.044,.196);
 const two=script.part===2;
 const shots=T.lines.map((line,i)=>{
 const k=script.lines[i].shot,at=i?L(i)-.055:0;
 return {id:'G'+i,at,note:line.text,draw(lt,d,t,blit){
 const u=lt/d,v=u*u*(3-2*u),last=i===T.lines.length-1;
 const repair=['engineer','chip','lab','screen','mission','score'].includes(k);
 const happy=k==='george'||k==='wide'||k==='twocups';
 george.group.visible=(k!=='empty'||i===20)&&!(two&&k==='clock'&&i<8);
 george.at(-.69-(k==='leave'?v*2.8:0),0,-.39).set({mood:happy?(u<.26?'smug':'laugh'):k==='leave'?'sad':'happy',look:[.5,.2],legs:k==='leave'?'walk':'sit',phase:t*10,blink:t%3.6<.13?1:0,talk:happy?.48+.39*Math.sin(t*14):0,armL:[happy?70+60*v:21,28],armR:[40+23*Math.sin(lt*3),35],lean:3*Math.sin(t*3)});
 eng.at(-.69,0,-.26).set({mood:k==='engineer'&&u>.35?'shock':'worried',sweat:!two&&i===11,blink:t%2.9<.13?1:0,look:[.5,.22],armL:[45+u*60,45],armR:[85,40],lean:5*Math.cos(t*3),talk:k==='engineer'?.6*Math.abs(Math.sin(t*12)):0});
 bot(t,u,k==='twocups'||k==='wide',k==='robot'||k==='empty');
 play(u,k==='tea'&&!two&&i===4?'salt':k);
 tea(t,two?i<2||i>=10:last);second(t,k==='twocups');
 cpu.position.y=.096+(k==='chip'?.34*(1-v):0);
 hands[0].rotation.z=-1.15-t*.05;hands[1].rotation.z=-t*.62-(k==='clock'?v*6:0);
 const screenText=k==='mission'?['PRIMARY TASK','Keep George','company.']:k==='score'?['GEORGE WINS',i===7?'31':'32','']:k==='screen'?['SUCCESSFUL GAMES','32 / 32',i===20?'SCORE  ≠  POINTS':'']:two?['GAME ARCHIVE','DAY 01','REPLAY']:['ROOK   /   OS',i===17?'GAME LOG':'REINSTALL',''];
 g.fillStyle='#092133';g.fillRect(0,0,900,540);g.textAlign='center';
 screenText.forEach((s,j)=>{g.fillStyle=j===0?'#fbd477':'#a6ffca';g.font='900 '+[52,108,68][j]+'px Inter';g.fillText(s,450,132+j*142,810)});tex.needsUpdate=true;
 const target=new G.Vector3();
 function view(x,y,z,dist,up=.12,pan=.12){
 target.set(x,y,z);cam.position.set(x+pan*(u-.5),y+up*dist,z+dist*(1.07-.14*v));cam.lookAt(target)}
 switch(k){
 case 'engineer':view(-.69,1.55,-.26,2.84);break;
 case 'george':view(-.69,1.44,-.39,2.96,.065,.62);break;
 case 'robot':view(.72,1.5,-.44,3.37,.05,-.57);break;
 case 'clock':view(0,2.61,-2.8,3.39,0,.4);break;
 case 'tea':if(!two&&i===4)view(.325,1.09,.315,1.19,.38);else view(-.86,1.06,.66,1.68,.36,.51);break;
 case 'chip':view(-.45,1.11,.65,1.47,.69);break;
 case 'board':case 'mate':case 'move':view(-.06,1,.36,2.18,1.21,.64);break;
 case 'lab':view(-.08,1.4,0,6.73,.08,.8);break;
 case 'screen':case 'score':case 'mission':view(.38,1.49,.22,4.18,0,.3);break;
 case 'twocups':view(0,1.35,.05,6.72,.15,.39);break;
 case 'empty':view(-.12,1.26,-.24,6.98,.11,.58);break;
 default:view(0,1.29,0,7.22,.12,.85)
 }
 const stage=repair?lab:hall;
 cam.position.add(stage.root.position);target.add(stage.root.position);
 if(k==='clock') {george.group.visible=false}
 george.face(cam);eng.face(cam);
 E.render(stage.s,cam,{focus:cam.position.distanceTo(target),aperture:.0012,maxblur:.006,bloom:.16,warm:.036,t});blit();
 c.save();c.textAlign='center';c.font='900 28px Inter';c.fillStyle='#101b2adb';c.beginPath();c.roundRect(311,130,458,61,30);c.fill();c.fillStyle='#fff1ce';c.fillText('FICTION    /    PART 0'+script.part,540,171);
 if((last&&!two)||k==='clock'||k==='mate'){
 const tag=last?(two?'BEYOND ORDINARY':'THE TEACUP   /   PART 2'):k==='mate'?'MATE IN ONE':two?(i===6?'23 HOURS':'180 MINUTES'):'MINUTES';
 c.fillStyle='#12253a';c.beginPath();c.roundRect(215,350,650,88,36);c.fill();c.font='900 43px Inter';c.fillStyle='#ffdc89';c.fillText(tag,540,409,600)}
 c.restore()
 }}});
 const cues=shots.map((s,i)=>{const k=script.lines[i].shot;return {t:s.at+(k==='move'?.59*(L(i+1)-L(i)):.04),type:({tea:'plop',score:'stamp',chip:'tock',robot:'chirp',move:'tock',clock:'tock',george:'pop',mission:'ding',twocups:'ding',leave:'slide'})[k]||'whoosh',gain:k==='george'?.23:.36}});
 return {shots,cues}
}