// Original procedural illustrations. A line selects an orbit, a network or a signal.
import {ctx as c} from './core/lib.js';
import {T} from './core/timing.js';

function dot(x,y,r,color) {
  c.beginPath(); c.arc(x,y,r,0,2*Math.PI); c.fillStyle=color; c.fill();
}
function orbit(t,accent) {
  for(let i=0;i<6;i++){
    c.rotate(.51);
    c.beginPath(); c.ellipse(0,0,370,125,0,0,Math.PI*2);
    c.strokeStyle=accent+'88'; c.lineWidth=3; c.stroke();
    dot(370*Math.cos(t+i),125*Math.sin(t+i),12,accent);
  }
  const g=c.createRadialGradient(-50,-70,2,0,0,150);
  g.addColorStop(0,'white');g.addColorStop(.32,accent);g.addColorStop(1,'#102036');
  dot(0,0,150,g);
}
function network(t,accent) {
  for(let i=0;i<14;i++){
    c.rotate(Math.PI/7);
    const r=303+62*Math.sin(i*2+t);
    c.strokeStyle=accent+'80';c.lineWidth=4;
    c.beginPath(); c.moveTo(0,0);c.lineTo(r,0);c.stroke();
    dot(r,0,18,accent);dot(r*((i/14+t*.48)%1),0,8,'white');
  }
  dot(0,0,94,'#101825');dot(0,0,71,accent);
}
function signal(t,accent) {
  for(let i=-22;i<=22;i++){
    const h=22+280*Math.abs(Math.cos(.16*i+t)*Math.sin(.42*i+t*3));
    c.fillStyle=i%3 ? accent : '#fff';
    c.fillRect(i*18-5,-h,10,h*2);
  }
}
export function buildShots(){
  const shots=T.lines.map(({text,start},i)=>{
    const kind=/planet|sun|space|earth|moon|orbit/i.test(text)?0:
      /robot|computer|network|brain|internet|machine/i.test(text)?1:i%3;
    const accent=['#cfff82','#79dfff','#baa5ff'][kind];
    return {id:'orbit'+i,at:i?start-.05:0,note:text,draw(lt,d,t){
      c.fillStyle='#080e1b'; c.fillRect(0,0,1080,1920);
      for(let j=1;j<145;j++)
        dot((j*277+t*9)%1080,(j*j*23+t*15)%1920,j%4*.85,'#ffffff66');
      c.textAlign='center';c.fillStyle=accent;c.font='900 32px Inter';
      c.fillText('BEYOND  /  ORDINARY',540,245);
      c.save();c.translate(540,780);c.rotate(kind===2?0:t*.18);
      [orbit,network,signal][kind](t,accent);c.restore();
      c.fillStyle=accent;c.fillRect(120,1630,840*t/T.dur,7);
    }};
  });
  return {shots,cues:shots.slice(1).map(s=>({t:s.at,type:'pop',gain:.2}))};
}
