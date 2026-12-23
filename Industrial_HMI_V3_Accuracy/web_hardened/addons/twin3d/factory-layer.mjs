import { createObservationStore, STATIONS, MAX_GAP_MS } from './telemetry.mjs';

// Optional layer mounted inside existing V2 scene; no renderer, timer, network or PLC writes.
export const CAMERA_VIEWS=Object.freeze({
  OVERVIEW:Object.freeze({position:[15,20,28],target:[1,1,0]}),
  PROCESS:Object.freeze({position:[-6,10,14],target:[-4,2,0]}),
  FILLING:Object.freeze({position:[8,8,11],target:[5,1.5,0]}),
  LOGISTICS:Object.freeze({position:[15,9,13],target:[11,1.2,1]})
});
const PALETTE=Object.freeze({floor:0xe2e9ed,metal:0xaabac5,graphite:0x3b4d5e,teal:0x0b948a,steel:0x7a8c9b,amber:0xb37425,blue:0x437ba5,red:0xb73d37,white:0xf5f8f9,inactive:0x9eafb9,yellow:0xd6ad52});
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const makeLabel=(doc,text,tag='span')=>{const n=doc.createElement(tag);n.textContent=text;return n;};

export function mountFactoryLayer({THREE,scene,expectedRunId,expectedSource='PLC_BRIDGE',
    origin=[0,0,0],clock=Date.now,camera=null,controls=null,overlayHost=null,showRoles=true}={}){
  if(!THREE||!scene||typeof scene.add!=='function')throw new TypeError('Existing THREE and scene are required');
  if(!Array.isArray(origin)||origin.length!==3||origin.some(x=>typeof x!=='number'||!Number.isFinite(x)))throw new TypeError('Invalid scene origin');
  if(overlayHost!==null&&typeof overlayHost.appendChild!=='function')throw new TypeError('Invalid overlay host');
  const store=createObservationStore({expectedRunId,expectedSource,clock});
  const group=new THREE.Group();
  group.name='SEIYTRON_V3_Optional_Schematic';
  group.position.set(...origin);
  scene.add(group);
  const geoms=[],mats=[];
  let disposed=false;
  const geom=g=>{geoms.push(g);return g;};
  const mat=(color,o={})=>{const m=new THREE.MeshStandardMaterial({color,roughness:.72,metalness:.08,...o});mats.push(m);return m;};
  const cube=geom(new THREE.BoxGeometry(1,1,1));
  const cyl=geom(new THREE.CylinderGeometry(1,1,1,16,1));
  const cone=geom(new THREE.ConeGeometry(1,1,12));
  const floorMat=mat(PALETTE.floor),metal=mat(PALETTE.metal),graphite=mat(PALETTE.graphite),
    steel=mat(PALETTE.steel),shell=mat(PALETTE.white,{transparent:true,opacity:.22,depthWrite:false}),
    liquid=mat(PALETTE.teal,{transparent:true,opacity:.76}),yellow=mat(PALETTE.yellow),
    bottleMat=mat(PALETTE.teal),stockMat=mat(PALETTE.blue),dispatchMat=mat(PALETTE.amber),
    roleA=mat(PALETTE.teal),roleB=mat(PALETTE.blue),roleC=mat(PALETTE.amber),helmetMat=mat(PALETTE.white),
    unknown=mat(PALETTE.inactive);
  const mesh=(g,m,position,size,parent=group)=>{
    const o=new THREE.Mesh(g,m);o.position.set(...position);o.scale.set(...size);
    // Do not add shadow-map cost to the host renderer.
    o.castShadow=false;o.receiveShadow=false;parent.add(o);return o;
  };
  const box=(pos,size,m=metal,p=group)=>mesh(cube,m,pos,size,p);
  const column=(pos,size,m=metal,p=group)=>mesh(cyl,m,pos,size,p);
  const station=(id,pos)=>{
    const st=new THREE.Group();st.name=id;st.position.set(...pos);
    st.userData={...STATIONS.find(x=>x.id===id),schematic:true};
    group.add(st);return st;
  };
  const floor=box([1,-.16,0],[28,.3,10],floorMat);floor.name='Optional schematic floor';
  // Separate layout footprint. No mesh/asset modification of the existing V2 factory.
  for(const z of [-4.7,4.7])box([1,.015,z],[27,.02,.08],yellow);
  for(const x of [-12.5,-7,-1.5,3.5,8.5,13.5])box([x,.018,3.7],[.06,.02,1.6],yellow);
  const rawA=station('RAW-A',[-11,0,-2]),rawB=station('RAW-B',[-11,0,2]);
  for(const st of [rawA,rawB]){
    box([0,.13,0],[2.4,.25,2.4],steel,st);
    column([0,1.25,0],[.88,2.1,.88],metal,st);
    column([0,2.4,0],[.96,.22,.96],graphite,st);
    // Supply vessels are illustrative. The current snapshot does not contain raw inventories.
  }
  function tank(id,pos,radius,height,agitator=false){
    const st=station(id,pos);const base=.35;
    for(const x of [-radius*.65,radius*.65])for(const z of [-radius*.65,radius*.65])
      box([x,.2,z],[.14,.4,.14],graphite,st);
    column([0,base-.05,0],[radius,.21,radius],metal,st);
    const body=column([0,base+height/2,0],[radius,height,radius],shell,st);
    body.name='Transparent schematic shell';
    const fluid=column([0,base,0],[radius*.86,0.001,radius*.86],liquid,st);fluid.visible=false;
    for(const y of [base+.05,base+height])column([0,y,0],[radius*1.03,.13,radius*1.03],steel,st);
    const cap=mesh(cone,metal,[0,base+height+.33,0],[radius*.97,.66,radius*.97],st);
    cap.name='Vessel top';
    let agitatorGroup=null;
    if(agitator){
      box([0,base+height+.83,0],[.7,.45,.75],graphite,st);
      agitatorGroup=new THREE.Group();agitatorGroup.position.set(0,base+height*.42,0);
      st.add(agitatorGroup);
      column([0,height*.33,0],[.07,height*.74,.07],steel,agitatorGroup);
      box([0,0,0],[1.25,.065,.19],graphite,agitatorGroup);
      box([0,0,0],[.19,.065,1.25],graphite,agitatorGroup);
    }
    const applyFraction=f=>{
      fluid.visible=typeof f==='number'&&f>0;
      // Recipe-relative graphic height. Numerical nominal capacity percentages are separately shown.
      const h=fluid.visible?height*clamp(f,0,1):.001;
      fluid.scale.y=h;fluid.position.y=base+h/2;
    };
    return {st,fluid,applyFraction,agitatorGroup};
  }
  const reactor=tank('R-101',[-5,0,0],1.7,3.5,true);
  const holding=tank('H-102',[.4,0,0],1.45,3.1);
  const fill=station('F-201',[5,0,0]);
  box([0,.35,0],[3.9,.28,1.75],steel,fill);
  box([0,.6,0],[3.9,.17,1.5],graphite,fill);
  box([0,2.3,-.65],[2.8,.52,.55],metal,fill);
  for(const x of [-1.1,-.35,.35,1.1]){
    box([x,1.5,-.65],[.14,1.44,.14],steel,fill);
    column([x,1.44,.02],[.09,.58,.09],graphite,fill);
  }
  const control=box([-1.52,1.1,1.03],[.7,1.2,.4],steel,fill);
  control.name='Fictional local HMI panel (noninteractive)';
  // No bottle motion except a marker count changing in response to observed container counts.
  const bottles=[];
  for(let i=0;i<12;i++){
    const o=column([-1.8+(i%6)*.7,.96,-.3+Math.floor(i/6)*.64],[.16,.5,.16],bottleMat,fill);o.visible=false;bottles.push(o);
  }
  const qa=station('QA-301',[8.7,0,-2.7]);
  box([0,.85,0],[2.2,.18,1.15],metal,qa);for(const x of [-.89,.89])box([x,.43,0],[.13,.84,.95],graphite,qa);
  box([0,1.14,-.28],[.74,.48,.18],graphite,qa);
  const qaLamp=box([.77,1.09,-.32],[.16,.25,.16],mat(PALETTE.inactive),qa);
  const wh=station('WH-401',[10.7,0,1.7]);
  for(const y of [.3,1.65])box([0,y,0],[3.1,.14,1.4],steel,wh);
  for(const x of [-1.5,1.5])for(const z of [-.65,.65])box([x,1, z],[.09,2.3,.09],graphite,wh);
  const stock=[];
  for(let i=0;i<12;i++){
    const o=box([-1.18+(i%6)*.47,.56+Math.floor(i/6)*1.34,0],[.4,.37,.85],stockMat,wh);o.visible=false;stock.push(o);
  }
  const ds=station('DS-501',[12,0,-2.8]);
  box([0,.08,0],[2.45,.16,1.65],steel,ds);
  const dispatched=[];
  for(let i=0;i<12;i++){
    const o=box([-.85+(i%4)*.57,.26+Math.floor(i/8)*.35,-.38+(Math.floor(i/4)%2)*.76],[.48,.32,.68],dispatchMat,ds);o.visible=false;dispatched.push(o);
  }
  // Static fictional role stations. No personnel tracking, staffing or occupancy claim.
  const roleMeshes=[];
  if(showRoles){
    for(const [pos,m,role] of [[[-8,0,3.2],roleA,'Fictional operator'],[[8,0,3.5],roleB,'Fictional QA role'],[[10.8,0,3.6],roleC,'Fictional warehouse role']]){
      const r=new THREE.Group();r.position.set(...pos);r.name=role;r.userData={schematic:true,fictional:true};group.add(r);roleMeshes.push(r);
      box([0,.93,0],[.34,.6,.2],m,r);
      column([0,1.4,0],[.15,.27,.15],helmetMat,r);
      for(const x of [-.09,.09])box([x,.34,0],[.14,.67,.15],graphite,r);
      for(const x of [-.22,.22])box([x,.92,0],[.1,.45,.12],m,r);
    }
  }
  // Each path is a stage indication (NOT direct valve/pump feedback). No traveling particles,
  // invented velocity, or animated transfer trajectory.
  const pathNodes={};
  function addPipe(id,points){
    const colorMat=mat(PALETTE.inactive);
    const nodes=[];
    for(let i=0;i+1<points.length;i++){
      const a=new THREE.Vector3(...points[i]),b=new THREE.Vector3(...points[i+1]);
      const dir=new THREE.Vector3().subVectors(b,a);const length=dir.length();
      if(length<.001)continue;
      const mid=new THREE.Vector3().addVectors(a,b).multiplyScalar(.5);
      const o=column([mid.x,mid.y,mid.z],[.075,length,.075],colorMat);
      o.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),dir.normalize());nodes.push(o);
    }
    pathNodes[id]={material:colorMat,nodes,active:false};
  }
  addPipe('rawA',[[-10.5,2.1,-2],[-8,2.1,-2],[-8,3.0,-2],[-5,3.0,-2],[-5,3.0,-1.35]]);
  addPipe('rawB',[[-10.5,2.1,2],[-8,2.1,2],[-8,3.15,2],[-5,3.15,2],[-5,3.15,1.35]]);
  addPipe('transfer',[[-3.4,1.0,0],[-1.25,1.0,0],[-1.25,2.65,0],[-.85,2.65,0]]);
  addPipe('fill',[[1.7,.9,0],[2.8,.9,0],[2.8,2.1,0],[4.6,2.1,0]]);
  addPipe('clean',[[-5,3.8,1.2],[-5,4.45,1.2],[.4,4.45,1.2],[.4,3.4,1.2]]);
  // Keep stale last-observed geometry, but mute path signals and explicitly mark FROZEN.
  const qualityLamp=box([-12,.4,4],[.35,.7,.35],mat(PALETTE.inactive));qualityLamp.name='Observation format status (not validated PLC provenance)';
  const doc=overlayHost?.ownerDocument??null;
  let panel=null,body=null,warehouseLine=null,sourceLine=null,legendLine=null;
  if(doc&&overlayHost){
    panel=doc.createElement('section');panel.className='seiytron-schematic-overlay';
    panel.setAttribute('aria-label','SEIYTRON optional read-only schematic');
    panel.style.cssText='box-sizing:border-box;max-width:720px;padding:12px 16px;border:1px solid #9aafb8;border-radius:8px;background:#f6fafb;color:#263849;font:14px/1.45 system-ui,sans-serif;margin:8px;';
    const title=makeLabel(doc,'SEIYTRON · schematic V3','strong');panel.appendChild(title);
    sourceLine=makeLabel(doc,'Awaiting observation','div');sourceLine.style.cssText='font-weight:700;margin-top:5px;';panel.appendChild(sourceLine);
    body=makeLabel(doc,'No process values received','div');body.style.cssText='margin:6px 0;white-space:pre-line;';panel.appendChild(body);
    warehouseLine=makeLabel(doc,'Demo QA / stock: UNKNOWN (ledger not connected)','div');panel.appendChild(warehouseLine);
    legendLine=makeLabel(doc,'Tank graphics: recipe-relative illustration. Pipes: indicated phase + permit, not actual valve/pump feedback. Marker block = up to 10 units. Workers and stations fictional.','small');panel.appendChild(legendLine);
    overlayHost.appendChild(panel);
  }
  let appliedFrame=null,lastAppliedWarehouse=null;
  const applyResult=result=>{
    if(disposed)return result;
    const fresh=result.status==='FRESH_FORMAT',v=result.view;
    qualityLamp.material.color.setHex(fresh?PALETTE.teal:result.status==='WAITING'?PALETTE.inactive:PALETTE.amber);
    for(const [key,path] of Object.entries(pathNodes)){
      path.active=!!(fresh&&v?.flow[key]);path.material.color.setHex(path.active?PALETTE.teal:PALETTE.inactive);
    }
    if(fresh&&result.frame!==appliedFrame&&v){
      reactor.applyFraction(v.reactorGraphicFraction);holding.applyFraction(v.holdingGraphicFraction);
      if(reactor.agitatorGroup)reactor.agitatorGroup.rotation.y=v.agitatorPose;
      bottles.forEach((o,i)=>{o.visible=i<v.filledMarkerCount;});
      appliedFrame=result.frame;
    }
    const w=result.warehouse;
    if(fresh&&w!==lastAppliedWarehouse){
      stock.forEach((o,i)=>{o.visible=!!w&&i<w.stockMarkers;});
      dispatched.forEach((o,i)=>{o.visible=!!w&&i<w.dispatchMarkers;});
      qaLamp.material.color.setHex(w?.disposition==='RELEASED'?PALETTE.teal:w?PALETTE.amber:PALETTE.inactive);
      lastAppliedWarehouse=w;
    }
    if(!fresh)qaLamp.material.color.setHex(PALETTE.inactive);
    else if(w)qaLamp.material.color.setHex(w.disposition==='RELEASED'?PALETTE.teal:PALETTE.amber);
    if(sourceLine){
      sourceLine.textContent=result.sourceLabel+' · '+(fresh?'FORMAT FRESH':result.frozen?'FROZEN / '+result.status:result.status)+' · '+result.reason;
      sourceLine.style.color=fresh?'#08715d':'#98601e';
      const s=result.frame;
      body.textContent=s?[
        'Runtime '+s.run_id+' | batch '+s.batch_id+' | '+v.stateName+' | heartbeat '+s.heartbeat,
        'Observed '+new Date(s.captured_ms).toISOString()+(fresh?'':' (last observed)'),
        'Reactor '+s.reactor_L.toFixed(2)+' L ('+(v.reactorFractionNominal*100).toFixed(2)+'% of nominal 800 L)',
        'Holding '+s.holding_L.toFixed(2)+' L ('+(v.holdingFractionNominal*100).toFixed(2)+'% of nominal 1,000 L)',
        'Graphic scale '+(v.graphicScaleL===null?'unknown':v.graphicScaleL+' L')+' | Temp '+s.temp_C.toFixed(1)+' °C | Agitator '+s.rpm.toFixed(1)+' rpm',
        'Filled '+s.filled_units+' demonstration units | '+s.energy_kWh.toFixed(4)+' model kWh | permit '+(s.permit?'TRUE':'FALSE'),
        'Fault active '+s.fault_active+' | latched '+s.fault_latched+' | batch complete '+(s.batch_complete?'TRUE':'FALSE')
      ].join('\n'):'No accepted process values received';
      warehouseLine.textContent=w?'Training ledger '+(fresh?'':'(last observed; frozen) ')+'· QA '+w.disposition+' | available '+w.available+' | dispatched '+w.dispatched+' | released '+w.released:'Demo QA / stock: UNKNOWN (no current matching training ledger report)';
    }
    return result;
  };
  function selectView(name,selectedCamera=camera,selectedControls=controls){
    if(disposed)return false;
    const view=CAMERA_VIEWS[name];
    if(!view||!selectedCamera||!selectedCamera.position?.set)return false;
    const offset=v=>v.map((n,i)=>n+origin[i]);
    const pos=offset(view.position),target=offset(view.target);
    selectedCamera.position.set(...pos);
    if(selectedControls?.target?.set){
      selectedControls.target.set(...target);selectedControls.update?.();
    }else selectedCamera.lookAt?.(...target);
    return true;
  }
  function dispose(){
    if(disposed)return;disposed=true;
    scene.remove(group);
    panel?.remove();
    for(const g of geoms)g.dispose();
    for(const m of mats)m.dispose();
  }
  // Apply initial UNKNOWN, no telemetry or inferred data on startup.
  applyResult(store.get());
  return Object.freeze({
    group,
    update(input,options={}){if(disposed)throw new Error('Layer disposed');return applyResult(store.accept(input,options));},
    tick(nowMs=clock()){return applyResult(store.tick(nowMs));},
    updateWarehouse(report,options={}){if(disposed)throw new Error('Layer disposed');return applyResult(store.setWarehouse(report,options));},
    getStatus(){return store.get();},selectView,dispose,
    // Diagnostics/reportable resource counts, no host scene traversal or renderer creation.
    getResourceBudget(){
      let meshCount=0;group.traverse(o=>{if(o.isMesh)meshCount++;});
      return {ownedMeshes:meshCount,ownedGeometries:geoms.length,ownedMaterials:mats.length,
        ownedTextures:0,ownedLights:0,ownedRenderers:0,markerCount:36,pipeSegments:Object.values(pathNodes).reduce((n,p)=>n+p.nodes.length,0),
        maxAgeMs:MAX_GAP_MS,notes:'Actual GPU performance requires Windows V2 runtime profiling'};
    }
  });
}
