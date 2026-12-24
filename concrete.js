import * as G from 'three';
import {camera,lightRig} from './core/engine.js';
import {T,L} from './core/timing.js';
import {ctx as c} from './core/lib.js';
const script=await (await fetch('script.json')).json();
const pi=Math.PI,ink=0x192637,yellow=0xffae12,white=0xfff4db,red=0xe54823;
function add(p,a,x=0,y=0,z=0){p.add(a);a.position.set(x,y,z);return a}
const group=(p,...a)=>add(p,new G.Group(),...a);
function mesh(p,g,color,...a){
 let m=add(p,new G.Mesh(g,new G.MeshStandardMaterial({color})),...a);
 m.castShadow=m.receiveShadow=true;return m
}
const box=(p,k,x,y,z,a,b,d)=>mesh(p,new G.BoxGeometry(a,b,d),k,x,y,z);
const cyl=(p,k,x,y,z,r,h,b=r)=>mesh(p,new G.CylinderGeometry(r,b,h,32),k,x,y,z);
function ball(p,k,x,y,z,a,b=a,d=a){let m=mesh(p,new G.SphereGeometry(1,24,16),k,x,y,z);m.scale.set(a,b,d);return m}
function person(p,jr){
 const root=group(p),head=group(root,0,1.51,0),skin=jr?0xffb27c:0xb96439,cap=jr?yellow:white;
 ball(head,skin,0,0,0,.38,.39,.35);
 ball(head,cap,0,.23,0,.415,.285,.4);cyl(head,cap,0,.181,.055,.451,.047);
 box(head,cap,0,.46,0,.085,.113,.34);
 ball(head,skin,0,-.055,.34,.067,.068,.072);
 const mouth=ball(head,ink,0,-.16,.318,.084,.021,.02);
 if(!jr)ball(head,0x442c24,0,-.103,.339,.149,.039,.039);
 cyl(root,jr?0x137f91:red,0,.826,0,.264,.57,.244);
 cyl(root,white,0,.736,0,.266,.067);
 const parts=[-1,1].map(k=>{
  box(root,yellow,k*.13,.93,.215,.058,.352,.04);
  const leg=group(root,k*.131,.574,0);
  cyl(leg,ink,0,-.219,0,.112,.44);ball(leg,0x452e2d,0,-.477,.06,.126,.099,.18);
  const arm=group(root,k*.275,1.042,0);
  cyl(arm,ink,0,-.219,0,.088,.439);ball(arm,yellow,0,-.471,0,.098);
  const eye=ball(head,white,k*.14,.002,.323,.084,.102,.041);
  const iris=ball(head,ink,k*.14,0,.36,.045,.064,.02);
  const brow=box(head,ink,k*.14,.119,.339,.146,.03,.03);
  ball(head,ink,k*.377,.01,0,.062,.124,.1);
  return {leg,arm,eye,iris,brow,k}
 });
 return {root,pose(t,walk,talk,shock){
  head.rotation.set(.09*Math.sin(t*4),.25*Math.sin(t*2),shock?.18:.04*Math.sin(t*3));
  mouth.scale.y=talk?.045+.034*Math.sin(t*27):shock?.082:.015;
  for(const {leg,arm,eye,iris,brow,k} of parts){
   eye.scale.y=t%3.19<.09?.008:.099;iris.visible=eye.scale.y>.01;
   brow.rotation.z=shock?k*.34:-k*.15;leg.rotation.x=walk?k*.44*Math.sin(t*10):0;
   arm.rotation.x=jr?(shock?-.65:-1.32):-1.48;arm.rotation.z=jr&&shock?k*.87:0;
  }
 }}
}
function fracture(parent,points,w){
 let path=new G.CurvePath();
 for(let j=1;j<points.length;j++)path.add(new G.LineCurve3(new G.Vector3(...points[j-1]),new G.Vector3(...points[j])));
 let tube=mesh(parent,new G.TubeGeometry(path,120,w,6),0x17151d);
 return u=>tube.geometry.setDrawRange(0,36*Math.floor(120*Math.max(0,Math.min(1,u))))
}
export function buildShots(E){
 const s=new G.Scene(),cam=camera(39),site=group(s),cut=group(s);
 s.environment=E.envMap;s.fog=new G.FogExp2(0xace2f4,.035);
 lightRig(s,{shadowBox:5,keyPos:[-3,6,3]});
 box(site,0x7da54d,0,-.39,0,80,.4,80);
 const slab=box(site,0xb6bbc0,0,-.1,0,4.6,.2,38);
 const tex=document.createElement('canvas');tex.width=tex.height=512;let g=tex.getContext('2d');
 g.fillStyle='#eeeeee';g.fillRect(0,0,512,512);
 for(let j=0;j<26000;j++){g.fillStyle='rgba(35,40,47,'+(.05+.12*Math.random())+')';g.fillRect(Math.random()*512,Math.random()*512,2,2)}
 let map=new G.CanvasTexture(tex);map.wrapS=map.wrapT=G.RepeatWrapping;map.repeat.set(2,16);slab.material.map=map;
 for(let k of [-1,1])for(let j=-3;j<12;j++){
  let z=2*j;
  box(site,0x354351,k*2.14,.025,z,.31,.05,.31);
  cyl(site,red,k*2.14,.22,z,.03,.38,.145);cyl(site,white,k*2.14,.229,z,.072,.067,.098);
  cyl(site,0x754024,k*4,.64,z,.114,1.65);
  ball(site,j%2?0x388263:0x53964d,k*4,1.8,z,.94,1.1,.95);
  let h=3+3*Math.sin(j*8)**2;
  box(site,0x6385a1,j*2.4-7,h/2,-14+k*2,2,h,2);
  for(let n=1;n<h;n++)box(site,0xb7deeb,j*2.4-7,n,-12.99+k*2,1.74,.37,.02)
 }
 const op=person(site,false),kid=person(site,true),saw=group(site);
 box(saw,red,0,.377,0,.63,.45,.57);box(saw,ink,0,.62,0,.47,.13,.46);
 for(let k of [-1,1]){
  cyl(saw,ink,k*.317,.147,-.12,.147,.101).rotation.z=pi/2;
  box(saw,ink,k*.264,.766,-.395,.045,.69,.05).rotation.x=-.67;
  for(let j=0;j<5;j++)box(saw,ink,k*.317,.31+j*.047,0,.01,.021,.33)
 }
 box(saw,ink,0,1.036,-.607,.75,.06,.06);
 let blade=group(saw,.2,.23,.4);
 cyl(blade,0x8d9bad,0,0,0,.302,.043).rotation.z=pi/2;
 for(let j=0;j<12;j++){let a=j*pi/6;box(blade,ink,0,.266*Math.cos(a),.266*Math.sin(a),.046,.056,.017).rotation.x=a}
 cyl(blade,yellow,0,0,0,.082,.09).rotation.z=pi/2;
 mesh(saw,new G.CylinderGeometry(.323,.323,.104,32,1,false,0,pi),yellow,.2,.23,.4).rotation.z=pi/2;
 let groove=box(site,ink,0,.004,0,.038,.009,4);
 const float=group(site);
 box(float,ink,0,.023,0,1.17,.046,.21);
 box(float,yellow,0,.54,-.42,.057,1.38,.053).rotation.x=-.68;
 const lunch=group(site);
 [yellow,0x5d9c26,red,white,yellow].forEach((k,i)=>box(lunch,k,0,i*.034,0,.36,.037,.28));
 const damage=fracture(site,Array.from({length:35},(_,j)=>[-2.27+j*.133,.009,.17*Math.sin(j*2.8)+.61*Math.sin(j*.33)]),.022);
 const core=group(cut);
 for(let k of [-1,1]){
  box(core,0xbac1cc,k*.772,.367,0,1.46,.266,1.8);
  box(core,0xbac1cc,k*.752,-.133,0,1.504,.734,1.8)
 }
 let fill=box(core,0xbac1cc,0,.367,0,.09,.266,1.8);
 box(cut,0x995d3d,0,-.736,0,3.18,.47,1.96);
 for(let j=0;j<115;j++){
  let x=1.44*Math.sin(j*732),y=.436*Math.cos(j*167);
  if(Math.abs(x)>.1)ball(core,j%3?0x868e99:0xd2dbe1,x,y,.899,.032,.023,.005)
 }
 let split=fracture(core,Array.from({length:18},(_,j)=>[.037*Math.sin(j*2),.24-j*.044,.91]),.017);
 const drops=Array.from({length:14},(_,j)=>ball(cut,0x34ceff,1.34*Math.sin(j*3.5),0,.5*Math.cos(j),.04,.069,.04));
 let arrows=[-1,1].map(k=>{let a=group(cut);box(a,yellow,k*.53,.06,1,.75,.07,.048);cyl(a,yellow,k*.99,.06,1,0,.26,.142).rotation.z=-k*pi/2;return a});
 const crackAt=L(10)-.68;
 let shots=T.lines.map((ln,i)=>({id:'C'+i,at:i?L(i)-.035:0,note:ln.text,draw(lt,d,t,blit){
  let u=lt/d,v=u*u*(3-2*u),diagram=[6,7,8,9,13,14,16].includes(i)&&t<crackAt||[13,14,16].includes(i);
  site.visible=!diagram;cut.visible=diagram;s.background=new G.Color(diagram?0x16324b:0x91d3f5);
  float.visible=i===0;
  float.position.set(-.52,0,.3+.32*Math.cos(t*3));
  let moving=i===1||i===12,shock=i===2||i===3&&u<.6;
  let z=moving?-1.45+2.95*u:0;
  saw.visible=moving;saw.position.set(-.2,0,z);blade.rotation.x=t*45;
  op.root.visible=moving||i===0||i===4||i===17;op.root.position.set(moving?-.2:-.52,0,z-1.07);
  op.pose(t,moving,false,false);
  kid.root.visible=[0,2,3,4,17].includes(i);kid.root.position.set([2,3].includes(i)?0:.54,0,-.91);kid.pose(t,false,i===3,shock);
  lunch.visible=kid.root.visible;lunch.position.set(kid.root.position.x,i>=2&&i<17?Math.max(.028,.94-4.9*(t-8.75)**2):.925,-.42);lunch.rotation.z=shock?.12:0;
  damage(i>11||t<crackAt?0:i===11?1-v:(t-crackAt)*2.6);
  groove.visible=moving||i>=15;groove.scale.z=moving?(z+2.4)/4:1.15;groove.position.z=moving?(z-1.6)/2:0;
  fill.visible=i<13;split(i===14?u*1.4:i===16?1:0);
  core.scale.x=i===6?1-.07*v:1;
  arrows.forEach(a=>{a.visible=i>=7&&i<=9;a.scale.x=.96+.12*Math.sin(t*8)});
  drops.forEach((a,j)=>{a.visible=i===6;a.position.y=.58+(t+j*.29)%1.12});
  let target=new G.Vector3();
  function view(x,y,b,r,pitch,yaw){
   target.set(x,y,b);r*=1-.065*v;
   cam.position.set(x+r*Math.cos(pitch)*Math.sin(yaw),y+r*Math.sin(pitch),b+r*Math.cos(pitch)*Math.cos(yaw));cam.lookAt(target)
  }
  if(diagram)view(0,i===8?-.44:0,.57,i===16?3.5:i===13?4.65:8.94,i===13?.63-.51*v:.26-.17*v,.4-.58*v);
  else if(moving&&u>.4)view(.06,.24,z+.42,2.32,.24,1.08-.37*v);
  else if(moving)view(-.15,.92,z-.3,4.29,.18,.47);
  else if(i===2||i===3)view(0,1.36,-.84,i===2?5.2:2.78,.03,-.27+.32*v);
  else if(i===0||i===4||i===17)view(0,.86,-.74,i===17?6.6+6*v:6.92,i===17?.16+.94*v:.24,.37-.68*v);
  else view(0,.01,0,i===15?7.33:i===5?11-4*v:9.84,i===15?1.49:.69+.51*v,i===15?1.57:.43-.47*v);
  E.render(s,cam,{focus:cam.position.distanceTo(target),aperture:.0008,maxblur:.005,bloom:.11,t});blit();
  const label=diagram?({6:'MOISTURE LOSS',7:'TENSION',8:'RESTRAINT',9:'TENSION',13:'CONTROL JOINT',14:'PLANNED CRACK',16:'BELOW THE CUT'})[i]:i===5?"INSIDE THE SLAB":i===10?'NO JOINT':i===15?'TOP VIEW':script.brand;
  if(label){c.save();c.font='900 35px Inter';c.textAlign='center';let w=Math.min(800,c.measureText(label).width+76);c.fillStyle='#0d2235e8';c.beginPath();c.roundRect(540-w/2,207,w,79,36);c.fill();c.fillStyle=diagram?'#ffda54':'white';c.fillText(label,540,259,724);c.restore()}
 }}));
 return {shots,cues:[]}
}
