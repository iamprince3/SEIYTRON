import {mountOperatorUI,isNativeFresh} from '/operator-ui.js';
import * as THREE from 'three';
import {mountFactoryLayer} from '/addons/twin3d/factory-layer.mjs';
import {OrbitControls} from '/vendor/OrbitControls.js';
const $=id=>document.getElementById(id), viewport=$('viewport');
let overviewFraming=true;let demoScale=true;let previousMotionSample=null,observedRates={}; let snapshot=null, live=false, token='', pending=null, selected=null, commandAt=0;
const scene=new THREE.Scene();scene.background=new THREE.Color(0xe4eae4);scene.fog=new THREE.Fog(0xe4eae4,90,180);
const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;viewport.insertBefore(renderer.domElement,viewport.firstChild);
// Procedural studio illumination makes the steel surfaces legible without downloaded textures.
const envCanvas=document.createElement('canvas');envCanvas.width=512;envCanvas.height=256;
const envCtx=envCanvas.getContext('2d'),envGrad=envCtx.createLinearGradient(0,0,0,256);
envGrad.addColorStop(0,'#f5faf8');envGrad.addColorStop(.42,'#abc4bc');envGrad.addColorStop(.7,'#4b6862');envGrad.addColorStop(1,'#e2ebe5');envCtx.fillStyle=envGrad;envCtx.fillRect(0,0,512,256);
for(const x of [30,210,410]){envCtx.fillStyle='#f8fffc';envCtx.fillRect(x,12,45,100);}
const envTex=new THREE.CanvasTexture(envCanvas);envTex.mapping=THREE.EquirectangularReflectionMapping;envTex.colorSpace=THREE.SRGBColorSpace;
const pmrem=new THREE.PMREMGenerator(renderer);const envTarget=pmrem.fromEquirectangular(envTex);scene.environment=envTarget.texture;envTex.dispose();pmrem.dispose();
const camera=new THREE.PerspectiveCamera(47,1,.1,240); camera.position.set(32,39,68);
const orbit=new OrbitControls(camera,renderer.domElement);orbit.target.set(7,1.7,0);orbit.enableDamping=true;orbit.maxPolarAngle=Math.PI*.48;orbit.minDistance=7;orbit.maxDistance=110;
scene.add(new THREE.HemisphereLight(0xffffff,0x6f827d,2.2));const sun=new THREE.DirectionalLight(0xfff4e5,3);sun.position.set(6,38,18);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);Object.assign(sun.shadow.camera,{left:-45,right:45,top:45,bottom:-45,far:100});scene.add(sun);
const mat=(c,metal=.1,rough=.55)=>new THREE.MeshStandardMaterial({color:c,metalness:metal,roughness:rough});
const steel=mat(0xc4d0d0,.80,.26),dark=mat(0x294744,.45,.46),floor=mat(0xbfcac2,.05,.87),teal=mat(0x389d8c,.25,.38),brass=mat(0xc8aa68,.5,.35),black=mat(0x253735,.3,.65),glass=new THREE.MeshStandardMaterial({color:0xc3dfdf,metalness:.15,roughness:.24,transparent:true,opacity:.27,depthWrite:false,side:THREE.DoubleSide});
function mesh(g,m,x,y,z,parent=scene){const o=new THREE.Mesh(g,m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;parent.add(o);return o}
function box(x,y,z,w,h,d,m,parent=scene){return mesh(new THREE.BoxGeometry(w,h,d),m,x,y,z,parent)}
function cyl(x,y,z,r,h,m,parent=scene,r2=r){return mesh(new THREE.CylinderGeometry(r,r2,h,40),m,x,y,z,parent)}
const choices=[],equipment={},meters={};
function createMeter(key,title,x,y,z,width=2.35){
 const canvas=document.createElement('canvas');canvas.width=640;canvas.height=256;
 const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;
 // Fixed-panel instrument plates; no screen-space sprites or depth bypass.
 const sprite=new THREE.Mesh(new THREE.PlaneGeometry(width,width*.4),new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:true}));
 sprite.position.set(x,y,z); scene.add(sprite);
 box(x,y,z-.095,width+.07,width*.4+.07,.08,dark);
 if(y<2.5){box(x,y*.48,z-.095,.09,y-.25,.09,steel);box(x,.06,z-.095,.22,.12,.22,dark);}
 meters[key]={canvas,texture,title,sprite,last:''};return sprite;
}
function meter(key,reading,sub,quality){
 const q=meters[key];if(!q)return;
 const signature=[reading,sub,quality].join('|');if(q.last===signature)return;q.last=signature;
 const c=q.canvas,g=c.getContext('2d');g.clearRect(0,0,c.width,c.height);
 g.fillStyle='#142f2d';g.strokeStyle=quality==='LIVE'?'#49cbb0':'#d2a264';g.lineWidth=7;
 g.beginPath();g.roundRect(10,10,620,236,19);g.fill();g.stroke();
 g.fillStyle='#bcd9cf';g.textAlign='left';g.font='bold 35px system-ui';g.fillText(q.title,29,55);
 g.fillStyle='#fff';g.font='bold 65px system-ui';g.fillText(reading,29,137);
 g.font='30px system-ui';g.fillStyle='#c9dfd9';g.fillText(sub.slice(0,33),29,192);
 g.font='24px system-ui';g.fillStyle=quality==='LIVE'?'#73edcd':'#ffcc86';g.fillText(quality,29,229);
 q.texture.needsUpdate=true;
}
function visualCap(key,e,v){return demoScale&&(key==='reactor'||key==='holding')&&[1,2,3].includes(v.active_recipe)?[0,20,40,60][v.active_recipe]:e.capacity}
function rates(v){
 if(!live||!v.flow_valid){observedRates={valve_a:null,valve_b:null,pump:null,filling:null};return;}
 const f=n=>typeof n==='number'&&Number.isFinite(n)&&n>=0?n:null;
 observedRates={valve_a:f(v.flow_a),valve_b:f(v.flow_b),pump:f(v.flow_transfer),filling:f(v.flow_filling)};
}
function label(text,x,y,z){const c=document.createElement('canvas');c.width=512;c.height=128;const g=c.getContext('2d');g.fillStyle='#153a36';g.fillRect(0,0,512,128);g.strokeStyle='#d3ddda';g.lineWidth=7;g.strokeRect(7,7,498,114);g.fillStyle='#fff';g.font='600 42px system-ui';g.textAlign='center';g.textBaseline='middle';g.fillText(text,256,63);const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;const plate=new THREE.Mesh(new THREE.PlaneGeometry(2.2,.55),new THREE.MeshBasicMaterial({map:tex}));plate.position.set(x,y,z);scene.add(plate);box(x,y,z-.07,2.28,.63,.08,steel);}
function postLabel(text,x,y,z){label(text,x,y,z);box(x-.90,y/2,z-.07,.08,y,.08,dark);box(x+.90,y/2,z-.07,.08,y,.08,dark);}

function tag(o,key){o.userData.key=key;choices.push(o);return o}
box(8,-.15,0,68,.3,26,floor);
const grid=new THREE.GridHelper(68,68,0x9eaca4,0xbfcac2);grid.position.set(8,-.001,0);grid.scale.z=26/68;scene.add(grid);
for(let i=-24;i<=40;i++)box(i,.025,10,.55,.018,.10,brass);

function tank(key,x,z,r,height,capacity,title){const g=new THREE.Group();g.position.set(x,0,z);scene.add(g);const base=0.65;
 for(let a=0;a<4;a++){const theta=Math.PI/4+a*Math.PI/2;cyl(Math.cos(theta)*r*.85,.32,Math.sin(theta)*r*.85,.08,.64,dark,g)}
 tag(cyl(0,base+height/2,0,r,height,glass,g),key);cyl(0,base+.04,0,r,.16,steel,g);cyl(0,base+height+.075,0,r,.18,steel,g);cyl(0,base+height+.26,0,r*.72,.2,steel,g);
 const capTop=mesh(new THREE.SphereGeometry(r*.97,36,16,0,Math.PI*2,0,Math.PI/2),steel,0,base+height+.10,0,g);capTop.scale.y=.20;const capBottom=mesh(new THREE.SphereGeometry(r*.97,36,16,0,Math.PI*2,Math.PI/2,Math.PI/2),steel,0,base+.03,0,g);capBottom.scale.y=.20;
 for(let j=0;j<3;j++){const ring=mesh(new THREE.TorusGeometry(r+.015,.038,8,48),steel,0,base+height*j/3+.05,0,g);ring.rotation.x=Math.PI/2;}
 // Clear engineering cutaway and front sight glass; no real material dimensions inferred.
 const sf=mat(0x5e7473,.78,.26);
 for(let i=0;i<12;i++){const a=i*Math.PI/6;cyl(Math.cos(a)*r*.92,base+height+.18,Math.sin(a)*r*.92,.055,.09,sf,g);}
 for(const y of [base+.12,base+height-.12]){let flange=mesh(new THREE.TorusGeometry(r+.045,.065,8,48),steel,0,y,0,g);flange.rotation.x=Math.PI/2;}
 const sightX=r*.77,sightZ=r*.8;
 const sightTube=cyl(sightX,base+height/2,sightZ,.11,height,glass,g);
 for(const y of [base+.05,base+height-.05])cyl(sightX,y,sightZ,.16,.16,steel,g);
 for(let i=0;i<=10;i++){box(sightX+.18,base+height*i/10,sightZ,.13,i%5===0?.025:.014,.045,dark,g);}
 const sightFill=cyl(sightX,base,sightZ,.075,1,teal.clone(),g);sightFill.visible=false;
 const fluid=cyl(0,base,0,r*.93,1,teal.clone(),g);fluid.material.color.set(key==='raw_a'?0x65a9ce:key==='raw_b'?0x83bf82:0x3cbaa8);fluid.visible=false;sightFill.material.color.copy(fluid.material.color);
 label(title,x,base+height-.48,z+r+.04);createMeter(key,title+' LEVEL',x-.48,1.25,z+r+.16,1.6);equipment[key]={kind:'tank',fluid,sightFill,base,height,capacity,name:title};return g}
tank('raw_a',-21,-7,1.05,3.35,2000,'RAW TANK A');tank('raw_b',-21,7,1.05,3.35,2000,'RAW TANK B');tank('reactor',-7,0,1.6,4.2,800,'MIXING REACTOR');tank('holding',8,0,1.3,3.35,1000,'HOLDING TANK');
const agitator=new THREE.Group();agitator.position.set(-7,5.30,0);scene.add(agitator);tag(cyl(0,.24,0,.46,.65,dark,agitator),'rpm');const rotor=new THREE.Group();agitator.add(rotor);cyl(0,-2.0,0,.08,3.7,steel,rotor);box(0,-3.55,0,1.75,.16,.18,brass,rotor);box(0,-3.55,0,.18,.16,1.75,brass,rotor);equipment.rpm={name:'Agitator',kind:'motor'};
function pipe(points,key,color=0x93a6a7){const v=points.map(p=>new THREE.Vector3(...p));const curve=new THREE.CatmullRomCurve3(v);const pipeGlass=new THREE.MeshStandardMaterial({color:0xabcaca,metalness:.12,roughness:.26,transparent:true,opacity:.40,depthWrite:false,side:THREE.DoubleSide});const tube=mesh(new THREE.TubeGeometry(curve,120,.14,12,false),pipeGlass,0,0,0);tube.castShadow=false;tag(tube,key);for(const at of [0,1]){let ring=mesh(new THREE.TorusGeometry(.17,.045,8,20),steel,0,0,0);ring.position.copy(curve.getPoint(at));ring.quaternion.setFromUnitVectors(new THREE.Vector3(0,0,1),curve.getTangent(at).normalize());}const dots=[];for(let i=0;i<4;i++){const dot=mesh(new THREE.SphereGeometry(.11,10,8),new THREE.MeshBasicMaterial({color:0x29bca0}),0,0,0);dot.visible=false;dots.push(dot)} return {curve,dots,key,flowPhase:0}}
// Actual flow feedback drives the translucent routes. Geometry units are schematic.
const pipes=[pipe([[-19.95,1,-7],[-17,1,-7],[-13,1,-7],[-10.3,1,-4],[-8.6,1,0]],'valve_a'),pipe([[-19.95,1,7],[-17,1,7],[-13,1,7],[-10.3,1,4],[-8.5,1,.5]],'valve_b'),pipe([[-5.4,1,0],[-1,1,0],[2,1,0],[6.7,1,0]],'pump'),pipe([[9.3,1,0],[13,1,0],[18,1,0],[21.8,1,0],[23,2.5,0]],'filling')];
// Industrial shell, overhead service rack, access corridor and guarding.
const wall=mat(0xe2e9e4,.02,.9),frame=mat(0x8ca39a,.4,.55),walk=mat(0x879a89,.1,.8),yellow=mat(0xc9a557,.1,.6);
// Bay boundaries, inspection walkway, elevated utility rack and machine guards.
box(8,1.55,-12.5,68,3.1,.16,wall);box(-25.8,1.55,0,.16,3.1,25.1,wall);
for(let x=-23;x<=39;x+=6){box(x,2.2,-12.4,.15,4.4,.20,frame);box(x,4.35,-12.4,5.6,.12,.18,frame);}
for(let x=-22;x<=39;x+=6){box(x,2.3,-10,.12,4.6,.17,frame);box(x,4.5,-10,5.8,.12,.19,steel);}
for(const y of [4.05,4.26,4.47]){const m=y===4.26?teal:steel;const o=cyl(8,y,-10,.045,62,m);o.rotation.z=Math.PI/2;}
box(8,.035,10,65,.045,1.7,walk);
for(let x=-22;x<=40;x+=5)box(x,.07,10,.42,.015,1.5,yellow);
for(const x of [-16,0,15]){box(x,.035,0,.12,.045,17,yellow);box(x,.035,-.5,.28,.045,17,dark);}
for(const [name,x,z] of [['MATERIAL BAY',-21,9],['MIXING BAY',-7,8],['TRANSFER BAY',8,8],['FILL & PACK',29,8]])postLabel(name,x,1.3,z);
for(let x=21;x<=40;x+=3){for(const z of [-1.06,1.06])box(x,.55,z,.10,1.1,.10,yellow);}
for(const z of [-1.06,1.06])box(30.5,1.06,z,19,.12,.1,yellow);
for(const [x,z] of [[-17,-7],[-13,-7],[-17,7],[-13,7],[-4,0],[2,0],[5,0],[13,0],[18,0]]){box(x,.4,z,.10,.8,.42,steel);box(x,.81,z,.28,.08,.52,steel);}

const indicators={};function valve(key,x,y,z,name){
 const m=mat(0x9bafaa,.35,.4);
 const body=cyl(x,y,z,key==='pump'?.26:.25,.54,steel);body.rotation.z=Math.PI/2;tag(body,key);
 for(const dx of [-.24,.24]){const flange=cyl(x+dx,y,z,.26,.055,steel);flange.rotation.z=Math.PI/2;}
 if(key==='pump'){box(x,y-.35,z,.86,.12,.52,dark);const motor=cyl(x,y,z-.32,.22,.55,dark);motor.rotation.x=Math.PI/2;tag(motor,key);for(let j=0;j<6;j++)box(x,y+.20,z-.55+j*.07,.40,.035,.025,steel);tag(cyl(x,y+.28,z,.22,.16,m),key);}
 else{cyl(x,y+.32,z,.095,.33,steel);tag(cyl(x,y+.49,z,.20,.23,m),key);box(x,y+.64,z,.44,.06,.12,brass);}
 indicators[key]=m;equipment[key]={name,kind:'bool'};
}
valve('valve_a',-17,1,-7,'Material A valve');valve('valve_b',-17,1,7,'Material B valve');valve('pump',2,1,0,'Transfer pump');
box(30,.52,0,20,.18,1.45,black);const rollerGeometry=new THREE.CylinderGeometry(.083,.083,1.3,16);
for(let i=0;i<50;i++){const roll=mesh(rollerGeometry,steel,20.2+i*.39,.65,0);roll.rotation.x=Math.PI/2;}
for(let x=21;x<=40;x+=3){box(x,.26,-.58,.13,.52,.13,dark);box(x,.26,.58,.13,.52,.13,dark);}
box(23,2.5,-.72,2.1,.18,.22,steel);box(22.1,1.54,-.72,.14,1.9,.18,steel);box(23.9,1.54,-.72,.14,1.9,.18,steel);tag(cyl(23,1.96,0,.095,1.05,brass),'filling');label('FILL STATION',23,2.5,-.58); equipment.filling={name:'Filling station',kind:'bool'};

const bottles=[];for(let i=0;i<5;i++){const g=new THREE.Group();scene.add(g);cyl(0,.86,0,.115,.34,glass,g);cyl(0,1.08,0,.065,.16,steel,g);cyl(0,1.19,0,.08,.055,teal,g);g.position.set(21+i*3.1,0,0);bottles.push(g)}equipment.conveyor={name:'Conveyor feedback',kind:'bool'};
createMeter('reactor_temp','TT-101 REACTOR',-7,3.45,1.83,1.65);
createMeter('agitator_meter','M-101 AGITATOR',-8.95,4.25,1.05,1.55);
box(-8.35,4.25,1.0,1.1,.09,.09,steel);
createMeter('valve_a','XV-101 FEED A',-17,2.05,-6.45,1.55);createMeter('valve_b','XV-102 FEED B',-17,2.05,7.55,1.55);createMeter('pump','P-101 TRANSFER',2,2.1,.7,1.55);createMeter('filling','F-201 FILLING',23,1.5,1.38,1.6);
const cip=tag(cyl(-3,1.2,-7,.55,1.7,steel),'cip');postLabel('CIP SEQUENCE',-3,2.4,-6.4);createMeter('cip','CIP SEQUENCE',-3,1.2,-6.1,1.55);equipment.cip={name:'CIP sequence',kind:'bool'};

const stageNames=['IDLE','PRECHECK','CHARGE A','CHARGE B','HEATING','MIXING','HOLDING','COOLING','TRANSFER','FILLING','CLEANING','COMPLETE','PAUSED','FAULT','ABORTED'];
for(const name of stageNames){const t=document.createElement('span');t.className='stage';t.textContent=name;$('stages').appendChild(t)}
function pretty(v,n=1){return typeof v==='number'&&Number.isFinite(v)?v.toFixed(n):'—'}
function set(id,value){$(id).textContent=value}
function display(){const v=snapshot?.values||{};const connected=live;const status=$('connection');status.classList.toggle('offline',!connected);status.querySelector('span').textContent=connected?'LIVE · CODESYS simulator':'DISCONNECTED / STALE';$('no-data').hidden=connected;
 document.querySelectorAll('[data-command]').forEach(e=>e.disabled=!connected||!!pending||!!snapshot?.readonly_preview||!!snapshot?.test_locked||(e.dataset.action==='start'&&(v.state!==0||snapshot?.historian_ready!==true)));
 const list={reactor:[v.reactor,2],holding:[v.holding,2],temperature:[v.temperature,2],rpm:[v.rpm,1],bottles:[v.bottles,0],energy:[v.energy,3],input:[v.input,2],product:[v.product,2],waste:[v.waste,3],'mass-error':[v.mass_error,4],'batch-id':[v.batch_id,0],completed:[v.completed_batches,0],cycle:[v.cycle,1],throughput:[v.throughput,1],heartbeat:[v.heartbeat,0],'fault-active':[v.fault_active,0],'fault-latched':[v.fault_latched,0]};
 for(const [id,[val,n]] of Object.entries(list))set(id,pretty(val,n));
 set('state-name',v.state_name||'Waiting for PLC');set('state-code',v.state!==undefined?'STATE '+v.state:'—');
 const norm=String(v.state_name||'').toUpperCase().replace(/_/g,' ').replace(/^E BATCHSTATE\./,'');
 document.querySelectorAll('.stage').forEach(e=>e.classList.toggle('active',e.textContent===norm));
 set('fault-title',v.fault===undefined?'Waiting for PLC':v.fault?'FAULT LATCHED':'No active fault');$('fault-title').classList.toggle('fault-on',!!v.fault);
 const ar=v.active_recipe;set("active-recipe",ar?`Active / last locked recipe: ${ar} · ${[0,20,40,60][ar]} L · ${v.recipe_locked?"LOCKED":"UNLOCKED"}`:"Active recipe: awaiting selected batch");
 if(v.selected_recipe&&document.activeElement!==$('recipe'))$('recipe').value=String(v.selected_recipe);
 if(v.speed&&document.activeElement!==$('speed'))$('speed').value=String(v.speed);
 ['valve_a','valve_b','motor','sensor','pump'].forEach((k,i)=>{const e=document.querySelector('[data-fault="'+k+'"]');if(typeof v.fault_active==='number'&&document.activeElement!==e)e.checked=!!(v.fault_active&(1<<i))});
 rates(v);const quality=connected?'LIVE':'STALE / NO DATA';
 for(const [k,e] of Object.entries(equipment)){if(e.kind==='tank'){
  const val=v[k], cap=visualCap(k,e,v), rate=typeof val==='number'?Math.max(0,Math.min(1,val/cap)):0;
  e.fluid.visible=rate>0;e.fluid.scale.y=e.height*rate;e.fluid.position.y=e.base+e.height*rate/2;
  e.sightFill.visible=rate>0;e.sightFill.scale.y=e.height*rate;e.sightFill.position.y=e.base+e.height*rate/2;
  meter(k,pretty(val,1)+' L',pretty(typeof val==='number'?100*val/e.capacity:null,1)+'% nominal / view '+cap+' L',quality);
 }}
 meter('reactor_temp',pretty(v.temperature,1)+' C','heat '+pretty(v.heat,0)+'% / cool '+pretty(v.cool,0)+'%',quality);
 meter('agitator_meter',pretty(v.rpm,0)+' RPM','actual motor feedback',quality);
 for(const k of ['valve_a','valve_b','pump'])meter(k,typeof v[k]==='boolean'?(v[k]?'ACTIVE':'OFF'):'—',observedRates[k]===null||observedRates[k]===undefined?'flow interval unknown':pretty(observedRates[k],1)+' L/min · derived',quality);
 meter('cip',typeof v.cip==='boolean'?(v.cip?'ACTIVE':'OFF'):'—','sequence feedback',quality);
 meter('filling',pretty(v.bottles,0)+' units',observedRates.filling==null?'observed counter':pretty(observedRates.filling,1)+' L/min · derived',quality);
 window.SEIYTRON_RENDER_EVIDENCE=Object.freeze({runtime:snapshot?.session,heartbeat:v.heartbeat,latch:snapshot?.native_latch_sequence,read_ms:snapshot?.native_read_ms,connected:live,tanks:Object.fromEntries(Object.entries(equipment).filter(([k,e])=>e.kind==='tank').map(([k,e])=>[k,{value:v[k],nominal:e.capacity,viewScale:visualCap(k,e,v),levelFraction:e.fluid.scale.y/e.height}])),rpm:v.rpm,temperature:v.temperature,bottles:v.bottles,valves:{a:v.valve_a,b:v.valve_b,pump:v.pump,filling:v.filling,conveyor:v.conveyor},rates:{...observedRates}});
 for(const [k,m] of Object.entries(indicators))m.color.set(v[k]&&connected?0x28b68d:0x9bafaa);
 if(snapshot?.test_locked)set('cmd-status','Native acceptance tests in progress; controls temporarily locked.');else if(connected&&(['Waiting for PLC connection.','Native acceptance tests in progress; controls temporarily locked.'].includes($('cmd-status').textContent)))set('cmd-status','Native PLC connected · operator controls ready.');
 const faultBanner=$('control-fault-banner');if(faultBanner){faultBanner.hidden=!(live&&(v.fault||v.fault_latched));faultBanner.textContent=faultBanner.hidden?'':'PLC fault latched · mask '+v.fault_latched+' · review Live Analytics / Diagnostics';}
 if($('analytics-connection'))$('analytics-connection').textContent=live?'Native session LIVE · '+pretty(snapshot.age_sec,2)+' s':'Telemetry stale · charts frozen';
 if(selected)inspect(selected);drawCharts(v);
 if(pending){if(snapshot?.ack?.id===pending){set('cmd-status',snapshot.ack.ok?'PLC command accepted: '+snapshot.ack.action:'PLC rejected: '+snapshot.ack.error);pending=null;}else if(Date.now()-commandAt>12000){pending=null;set('cmd-status','Command receipt not observed; check current PLC state before retrying.');}}
}
let activeWorkspace="control";
const history=[],events=[];let trendRange=180;let historySession='',lastSequence=0,lastFault=null;
function appendTelemetry(v){
 if(!live||!snapshot||snapshot.sequence===lastSequence)return;
 if(historySession!==snapshot.session){historySession=snapshot.session;history.length=0;events.length=0;lastFault=null;lastSequence=0;}
 if(snapshot.sequence===lastSequence)return;
 lastSequence=snapshot.sequence;history.push({t:snapshot.ts,sim:v.sim_sec,heartbeat:v.heartbeat,batch:v.batch_id,state:v.state,reactor:v.reactor,holding:v.holding,temp:v.temperature,rpm:v.rpm,bottles:v.bottles,energy:v.energy,flow_a:v.flow_valid?v.flow_a:null,flow_b:v.flow_valid?v.flow_b:null,flow_transfer:v.flow_valid?v.flow_transfer:null,flow_filling:v.flow_valid?v.flow_filling:null,mass_error:v.mass_error,raw_a:v.raw_a,raw_b:v.raw_b});
 if(history.length>600)history.shift();
 if(lastFault!==null&&v.fault_latched!==lastFault){events.unshift(new Date(snapshot.ts*1000).toLocaleTimeString()+' — '+(v.fault_latched?'Latched mask '+v.fault_latched:'Fault latch cleared'));if(events.length>20)events.pop()}
 lastFault=v.fault_latched;const list=$('fault-events');list.replaceChildren(...(events.length?events:['No observed transitions']).map(e=>{const li=document.createElement('li');li.textContent=e;return li}));
}
function drawTrend(id,series,minimum,limit){
 const c=$(id);if(!c)return;const w=c.clientWidth||240,h=c.clientHeight||104,ratio=Math.min(window.devicePixelRatio,2);c.width=w*ratio;c.height=h*ratio;const g=c.getContext('2d');g.scale(ratio,ratio);
 const left=33,top=8,right=w-7,bottom=h-18;const visibleHistory=history.slice(-trendRange);const vals=visibleHistory.flatMap(r=>series.map(s=>r[s[0]])).filter(Number.isFinite);
 const max=Math.max(limit,Math.ceil(Math.max(...vals,minimum+1)*1.08));
 g.fillStyle='#62746a';g.font='10px system-ui';g.strokeStyle='#d8e3d9';g.lineWidth=1;
 for(let i=0;i<=3;i++){const yy=top+(bottom-top)*i/3;g.beginPath();g.moveTo(left,yy);g.lineTo(right,yy);g.stroke();g.fillText((max-(max-minimum)*i/3).toFixed(0),1,yy+4)}
 if(visibleHistory.length<2){g.fillText('Collecting actual PLC samples…',left+5,top+24);return}
 const t0=visibleHistory[0].t,t1=visibleHistory[visibleHistory.length-1].t,span=Math.max(.001,t1-t0);
 for(const [key,color] of series){g.strokeStyle=color;g.lineWidth=2;g.beginPath();let started=false;for(const row of visibleHistory){if(!Number.isFinite(row[key])){started=false;continue;}const x=left+(right-left)*(row.t-t0)/span,y=bottom-(bottom-top)*Math.max(0,Math.min(1,(row[key]-minimum)/(max-minimum)));if(started)g.lineTo(x,y);else{g.moveTo(x,y);started=true}}g.stroke()}
 g.fillStyle='#62746a';g.fillText(new Date(t0*1000).toLocaleTimeString(),left,bottom+13);g.textAlign='right';g.fillText(new Date(t1*1000).toLocaleTimeString(),right,bottom+13);
}
function drawCharts(v){
 appendTelemetry(v);set('trend-count',Math.min(history.length,trendRange)+' of '+history.length+' observed samples');set('compact-state',String(v.state_name||'—').replace(/_/g,' '));set('compact-reactor',pretty(v.reactor,1)+' L');set('compact-temp',pretty(v.temperature,1)+' °C');set('compact-rpm',pretty(v.rpm,0)+' rpm');set('compact-bottles',pretty(v.bottles,0));set('compact-energy',pretty(v.energy,3)+' kWh');set('runtime-age',snapshot?.age_sec==null?'Telemetry unavailable':'Telemetry age '+pretty(snapshot.age_sec,2)+' s');set('batch-mode',live?'CODESYS built-in simulator · LIVE':'Disconnected or stale');
 if(activeWorkspace!=='analytics')return;
 drawTrend('chart-vol',[['reactor','#108e78'],['holding','#317db6']],0,60);drawTrend('chart-temp',[['temp','#c68027']],0,40);drawTrend('chart-rpm',[['rpm','#429349']],0,300);drawTrend('chart-count',[['bottles','#7754b5']],0,120);if(document.querySelector('.advanced-trends')?.open){drawTrend('chart-flow',[['flow_a','#108e78'],['flow_b','#317db6'],['flow_transfer','#c68027'],['flow_filling','#7754b5']],0,300);drawTrend('chart-energy',[['energy','#108e78']],0,2)}
}
function inspect(key){selected=key;const d=equipment[key];const v=snapshot?.values||{};let value=v[key];if(d?.kind==='tank')value=pretty(value,2)+' L / '+d.capacity+' L';else if(d?.kind==='motor')value=pretty(value,1)+' RPM';else if(typeof value==='boolean')value=value?'ACTIVE':'OFF';else value='—';set('selected',(d?.name||key)+' · '+value+' · '+(live?'Native PLC data':'Last value / unavailable'))}
const ray=new THREE.Raycaster(),pointer=new THREE.Vector2();let down=[0,0];renderer.domElement.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY]);renderer.domElement.addEventListener('pointerup',e=>{if(Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;const r=renderer.domElement.getBoundingClientRect();pointer.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);ray.setFromCamera(pointer,camera);const hits=ray.intersectObjects(choices);if(hits.length&&originalPlant.visible)inspect(hits[0].object.userData.key)});
$('view-reset').onclick=()=>{overviewFraming=true;fitFraming();camera.position.set(32,39,68);orbit.target.set(7,1.7,0)};$('view-top').onclick=()=>{overviewFraming=true;fitFraming();camera.position.set(7,78,.5);orbit.target.set(7,0,0)};$('view-reactor').onclick=()=>{overviewFraming=false;fitFraming();camera.position.set(-2,6.8,8);orbit.target.set(-7,2,0)};$('view-filling').onclick=()=>{overviewFraming=false;fitFraming();camera.position.set(39,8,13);orbit.target.set(29,1.5,0)};
function fitFraming(){const aspect=viewport.clientWidth/Math.max(1,viewport.clientHeight);camera.zoom=overviewFraming?Math.max(.70,Math.min(1.48,aspect*.80)):1;camera.updateProjectionMatrix()}function resize(){const w=viewport.clientWidth,h=viewport.clientHeight;if(w<2||h<2)return;renderer.setSize(w,h,false);camera.aspect=w/h;fitFraming()}new ResizeObserver(resize).observe(viewport);resize();
let lastTime=performance.now(),lastDraw=0,phase=0;for(const b of bottles)b.visible=false;function draw(t){requestAnimationFrame(draw);if(activeWorkspace!=='control'||t-lastDraw<33)return;lastDraw=t;const dt=Math.min(.05,(t-lastTime)/1000);lastTime=t;const v=snapshot?.values||{};if(live){if(v.conveyor)phase=(phase+dt*.25)%1;rotor.rotation.y+=dt*(v.rpm||0)*Math.PI/30;}
 for(const pipe of pipes){const rate=observedRates[pipe.key];if(live&&typeof rate==="number"&&rate>0)pipe.flowPhase=(pipe.flowPhase+dt*Math.min(1.5,rate/180))%1;for(let i=0;i<pipe.dots.length;i++){const d=pipe.dots[i];d.visible=live&&!!v[pipe.key]&&typeof observedRates[pipe.key]==='number'&&observedRates[pipe.key]>0;if(d.visible)d.position.copy(pipe.curve.getPoint((pipe.flowPhase+i*.25)%1))}}
 for(let i=0;i<bottles.length;i++){if(live){bottles[i].visible=!!(v.conveyor||v.filling);bottles[i].position.x=21+(i*3.1+phase*3.1)%18.5;}}
 orbit.update();renderer.render(scene,camera);}requestAnimationFrame(draw);
const originalPlant=new THREE.Group(); originalPlant.name="Original native-tagged plant"; for(const o of [...scene.children])if(!o.isLight)originalPlant.add(o); scene.add(originalPlant); let factoryLayer=null, factoryRun=null, factoryBusy=false, lastWarehouse=0;
const factoryToggle=document.createElement('button');
factoryToggle.type='button';factoryToggle.textContent='V3 process & logistics view';
const factoryStatus=document.createElement('div');
factoryStatus.style.cssText='padding:6px 8px;color:#30564d;font-size:12px;';
const factoryNav=document.createElement('div');const factoryViewButtons=[];
factoryNav.style.cssText='display:flex;flex-wrap:wrap;gap:6px;padding:8px;';
factoryNav.append(factoryToggle);
const scaleToggle=document.createElement("button");scaleToggle.type="button";scaleToggle.textContent="Tank graphic: recipe scale (actual L unchanged)";scaleToggle.onclick=()=>{demoScale=!demoScale;scaleToggle.textContent=demoScale?"Tank graphic: recipe scale (actual L unchanged)":"Tank graphic: nominal vessel scale";display();};factoryNav.append(scaleToggle);const meterToggle=document.createElement('button');meterToggle.type='button';meterToggle.textContent='Hide 3D meters';let showMeters=true;meterToggle.onclick=()=>{showMeters=!showMeters;for(const m of Object.values(meters))m.sprite.visible=showMeters;meterToggle.textContent=showMeters?'Hide 3D meters':'Show 3D meters';};factoryNav.append(meterToggle);
for(const name of ['PROCESS','FILLING','LOGISTICS']){
 const b=document.createElement('button');b.type='button';b.textContent=name;
 b.onclick=()=>{if(factoryLayer)factoryLayer.selectView(name);};b.hidden=true;factoryViewButtons.push(b);
 factoryNav.append(b);
}
const layoutNote=document.createElement('p');layoutNote.textContent='Schematic expanded plant: illustrative geometry, not engineered lengths, transit time or regulatory clearances. Native PLC values and flow feedback unchanged; conveyor markers are not a quantity measure.';layoutNote.style.cssText='margin:8px 12px;color:#65736f;font-size:12px;line-height:1.45';
const notes=document.createElement('details');notes.className='plant-notes';const noteHeader=document.createElement('summary');noteHeader.textContent='Model & scale notes';notes.append(noteHeader,layoutNote);viewport.parentElement.append(factoryNav,notes,factoryStatus);
function disposeFactory(){for(const b of factoryViewButtons)b.hidden=true;if(factoryLayer){factoryLayer.dispose();factoryLayer=null;factoryRun=null;}originalPlant.visible=true;factoryStatus.replaceChildren();factoryToggle.textContent='V3 process & logistics view';}
let factoryRequestedAt=0;
function tryFactoryStart(){
 if(!factoryRequestedAt||factoryLayer)return;
 if(Date.now()-factoryRequestedAt>10000){factoryRequestedAt=0;factoryStatus.textContent='No fresh coherent native sample. Retry after LIVE.';factoryToggle.textContent='V3 process & logistics view';return;}
 const c=snapshot?.coherent;if(!live||!c)return;
 factoryRequestedAt=0;factoryRun=c.run_id;originalPlant.visible=false;overviewFraming=false;fitFraming();
 try{
  factoryLayer=mountFactoryLayer({THREE,scene,camera,controls:orbit,expectedRunId:factoryRun,expectedSource:'PLC_BRIDGE',origin:[100,0,0],overlayHost:factoryStatus,showRoles:true});
  factoryLayer.update(c);factoryLayer.selectView('OVERVIEW');for(const b of factoryViewButtons)b.hidden=false;factoryToggle.textContent='Return to plant view';
 }catch(e){originalPlant.visible=true;factoryStatus.textContent='Schematic unavailable: '+e.message;factoryToggle.textContent='V3 process & logistics view';}
}
factoryToggle.onclick=()=>{
 if(factoryLayer){disposeFactory();overviewFraming=true;fitFraming();camera.position.set(32,39,68);orbit.target.set(7,1.7,0);return;}
 if(factoryRequestedAt){factoryRequestedAt=0;factoryStatus.textContent='';factoryToggle.textContent='V3 process & logistics view';return;}
 factoryRequestedAt=Date.now();factoryToggle.textContent='Waiting for coherent PLC sample…';factoryStatus.textContent='Requesting verified native data.';tryFactoryStart();
};
async function updateFactory(){
 tryFactoryStart();if(!factoryLayer)return;
 if(snapshot?.coherent&&snapshot.coherent.run_id===factoryRun){factoryLayer.update(snapshot.coherent);}
 factoryLayer.tick();
 if(live&&snapshot?.coherent?.batch_id>0&&!factoryBusy&&Date.now()-lastWarehouse>1500){
  factoryBusy=true;lastWarehouse=Date.now();
  try{const response=await fetch('/api/warehouse',{cache:'no-store'});if(response.ok&&factoryLayer){const w=await response.json();if(w.available!==false)factoryLayer.updateWarehouse(w,{receiptMs:Date.now()});}}catch{}finally{factoryBusy=false;}
 }
}
addEventListener('pagehide',disposeFactory);

function selectWorkspace(name,{focus=false}={}){
 if(!['control','analytics'].includes(name))return;
 activeWorkspace=name;
 for(const id of ['control','analytics']){
  const selected=id===name;const tab=$('tab-'+id);const panel=$('workspace-'+id);
  tab.setAttribute('aria-selected',String(selected));tab.tabIndex=selected?0:-1;panel.hidden=!selected;
 }
 if(focus)$('tab-'+name).focus();
 try{window.history.replaceState(null,'','#'+name)}catch{}
 requestAnimationFrame(()=>{if(name==='control')resize();if(snapshot?.values)drawCharts(snapshot.values)});
}
for(const id of ['control','analytics']){
 const t=$('tab-'+id);t.onclick=()=>selectWorkspace(id);
 t.onkeydown=e=>{if(['ArrowRight','ArrowLeft','Home','End'].includes(e.key)){e.preventDefault();selectWorkspace(e.key==='Home'?'control':e.key==='End'?'analytics':id==='control'?'analytics':'control',{focus:true})}};
}
selectWorkspace(location.hash==='#analytics'?'analytics':'control');
$('trend-range').onchange=e=>{trendRange=Number(e.target.value);if(snapshot?.values)drawCharts(snapshot.values)};
$('trend-export').onclick=()=>{
 if(!history.length||!historySession)return;
 const keys=['t','sim','heartbeat','batch','state','reactor','holding','temp','rpm','bottles','energy','flow_a','flow_b','flow_transfer','flow_filling','mass_error','raw_a','raw_b'];
 const rows=[['runtime','observed_utc','sim_seconds','heartbeat','batch_id','state','reactor_L','holding_L','temp_C','rpm','filled_units','model_kWh','flow_a_Lmin','flow_b_Lmin','flow_transfer_Lmin','flow_filling_Lmin','mass_error_L','raw_a_L','raw_b_L'].join(',')];
 for(const row of history){rows.push([historySession,...keys.map(k=>k==='t'?new Date(row.t*1000).toISOString():Number.isFinite(row[k])?row[k]:'')].join(','))}
 const url=URL.createObjectURL(new Blob([rows.join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='SEIYTRON_native_samples_'+historySession.slice(0,8)+'.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
document.querySelector('.advanced-trends').addEventListener('toggle',()=>{if(snapshot?.values)drawCharts(snapshot.values)});
async function loadPlanAudit(){
 const host=$('plan-audit-list');
 try{const q=await fetch('/api/production/history',{cache:'no-store'});if(!q.ok)throw Error('Archive is not available');const data=await q.json();if(!Array.isArray(data.entries))throw Error('Invalid archive data');
 host.replaceChildren(...(data.entries.length?data.entries.map(x=>{const row=document.createElement('article');row.className='audit-record';const title=document.createElement('strong');title.textContent=x.sku+' · '+x.status.replace(/_/g,' ');const count=document.createElement('span');count.textContent=x.credited_units+' / '+x.target_units+' units credited';const detail=document.createElement('small');detail.textContent=new Date(x.archived_ms).toLocaleString()+' · '+x.reason;row.append(title,count,detail);return row}):[document.createTextNode('No archived plans yet.')]));
 }catch(e){host.textContent=e.message;}
}
$('plan-audit-refresh').onclick=loadPlanAudit;document.querySelector('.plan-audit').addEventListener('toggle',e=>{if(e.target.open)void loadPlanAudit()});


const opsUI=mountOperatorUI({csrfHeader:'X-SEIYTRON-Key'});
// Explicit reconnect confirms the existing native simulator; it never launches a second PLC.
async function verifyConnection(){
 const button=$('connect-plc'),status=$('connect-feedback');button.disabled=true;button.textContent='Checking…';status.textContent='Verifying same native runtime';status.dataset.kind='pending';
 let first=null;const end=performance.now()+10000;
 try{
  while(performance.now()<end){
   try{
    const response=await fetch('/api/state',{cache:'no-store',signal:AbortSignal.timeout(2200)});
    if(!response.ok)throw Error('Local backend unavailable');
    const s=await response.json();
    if(isNativeFresh(s)){
      if(first&&first.session===s.session&&s.values.heartbeat>first.values.heartbeat){
       status.textContent='PLC verified · advancing heartbeat';status.dataset.kind='good';button.textContent='Reconnect PLC';return;
      }
      if(!first||first.session!==s.session)first=s;
    }else first=null;
   }catch{first=null}
   await new Promise(resolve=>setTimeout(resolve,450));
  }
  status.textContent='No fresh PLC. Run START_SEIYTRON.cmd and reconnect.';status.dataset.kind='bad';button.textContent='Connect PLC';
 }finally{button.disabled=false;}
}
$('connect-plc').onclick=verifyConnection;

function showRuntimeHealth(s){
 const code=s?.runtime_health?.code||"BACKEND_UNAVAILABLE";
 const setv=(id,v)=>{const x=$(id);if(x)x.textContent=v};
 setv("health-code",code.replaceAll("_"," "));
 setv("health-latch",Number.isInteger(s?.native_latch_sequence)?String(s.native_latch_sequence):"—");
 setv("health-read-ms",Number.isFinite(s?.native_read_ms)?s.native_read_ms+" ms":"—");
 setv("health-age",Number.isFinite(s?.age_sec)?s.age_sec.toFixed(2)+" s":"—");
 setv("health-historian",s?.values?.state===0?(s.historian_ready?"READY":"WAITING"):"IDLE ONLY"); setv("health-detail",s?.runtime_health?.detail||"Local backend unavailable; no live control.");
}
async function poll(){try{const response=await fetch('/api/state',{cache:'no-store',signal:AbortSignal.timeout(2200)});if(!response.ok)throw Error("Backend unavailable");snapshot=await response.json();token=snapshot.csrf;live=!!snapshot.connected&&snapshot.coherent?.quality==="GOOD"&&snapshot.coherent?.run_id===snapshot.session&&snapshot.coherent?.heartbeat===snapshot.values?.heartbeat;display();opsUI.update(snapshot);showRuntimeHealth(snapshot);if(!live&&$("connect-feedback").dataset.kind!=="pending"){$("connect-feedback").textContent=snapshot?.runtime_health?.detail||"Connection lost; reconnect PLC";$("connect-feedback").dataset.kind="bad"}}catch{live=false;display();opsUI.update(null);showRuntimeHealth(null);if($("connect-feedback").dataset.kind!=="pending"){$("connect-feedback").textContent=snapshot?.runtime_health?.detail||"Connection lost; reconnect PLC";$("connect-feedback").dataset.kind="bad"}}finally{updateFactory().catch(()=>{});setTimeout(poll,300)}}poll();
async function send(action,value=null){if(!live||pending||snapshot?.readonly_preview||snapshot?.test_locked||(action==='start'&&(snapshot?.values?.state!==0||snapshot?.historian_ready!==true)))return;commandAt=Date.now();set('cmd-status','Sending '+action+' to native PLC…');try{const r=await fetch('/api/command',{method:'POST',headers:{'Content-Type':'application/json','X-SEIYTRON-Key':token},body:JSON.stringify({action,value})});const j=await r.json();if(!r.ok)throw Error(j.error);pending=j.command_id;display()}catch(e){set('cmd-status',e.message);pending=null}}
document.querySelectorAll('[data-action]').forEach(e=>e.onclick=()=>send(e.dataset.action));$('recipe').onchange=e=>send('recipe',Number(e.target.value));$('speed').onchange=e=>send('speed',Number(e.target.value));document.querySelectorAll('[data-fault]').forEach(e=>e.onchange=()=>send('fault',{equipment:e.dataset.fault,enabled:e.checked}));





