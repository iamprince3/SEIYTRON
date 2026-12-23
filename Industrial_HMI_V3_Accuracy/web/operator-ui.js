/* SEIYTRON operator controls: progressive enhancement, no PLC command generation. */
export const activeState=s=>Number.isInteger(s)&&s>=10&&s<=100&&s%10===0;
export function isNativeFresh(s,now=Date.now()){
  const c=s?.coherent,v=s?.values;
  return !!(s?.connected===true && s?.running==='run' && s.source==='CODESYS IDE built-in simulator' &&
    typeof s.session==='string' && s.session && c?.run_id===s.session &&
    c.quality==='GOOD' && c.source==='PLC_BRIDGE' &&
    Number.isInteger(s.native_latch_sequence)&&s.native_latch_sequence>0&&s.native_latch_sequence%2===0&&
    Number.isFinite(s.native_read_ms)&&s.native_read_ms>=0&&s.native_read_ms<=800&&
    Number.isFinite(c.captured_ms)&&Number.isFinite(s.ts)&&Math.abs(s.ts*1000-c.captured_ms)<=1&&
    now-c.captured_ms>=-1000&&now-c.captured_ms<=3000&&
    Number.isInteger(v?.state)&&c.state===v.state&&Number.isInteger(v.heartbeat)&&v.heartbeat>=0&&c.heartbeat===v.heartbeat);
}
export function createSignalTracker(){
  let previous=null;
  return {
    reset(){previous=null;},
    sample(s,now=Date.now()){
      if(!isNativeFresh(s,now)){previous=null;return ['silence'];}
      const v=s.values,c=s.coherent;
      if(!Number.isInteger(c.fault_active)||c.fault_active<0||!Number.isInteger(c.fault_latched)||c.fault_latched<0 ||
          v.fault_active!==c.fault_active||v.fault_latched!==c.fault_latched){previous=null;return ['silence'];}
      const fault=(c.fault_active|c.fault_latched)>>>0;
      const current={session:s.session,state:v.state,heartbeat:v.heartbeat,fault,ack:c.ack===true||v.alarm_ack===true};
      const p=previous;
      previous=current;
      if(!p||p.session!==current.session||current.heartbeat<p.heartbeat)return ['silence'];
      if(current.heartbeat===p.heartbeat)return [];
      const events=[];
      if((p.fault&&!current.fault)||(!p.ack&&current.ack))events.push('silence');
      if(!current.ack&&(((fault & ~p.fault)>>>0)!==0 || (current.state===990&&p.state!==990)))events.push('fault');
      if(p.state===0&&activeState(current.state)&&!fault)events.push('start');
      if((activeState(p.state)||p.state===120)&&(current.state===900||current.state===0)&&!fault)events.push('stop');
      return events;
    }
  };
}
export function validTarget(n){return Number.isInteger(n)&&n>=40&&n<=12000&&n%40===0;}
export function makeAudioController(windowObject=globalThis){
  let context=null, generation=0, enabled=false, nodes=[];
  function silence(){
    generation++;
    for(const n of nodes){try{n.stop();}catch{}}
    nodes=[];
  }
  return {get enabled(){return enabled;},silence,
    async toggle(){
      if(enabled){enabled=false;silence();return false;}
      const Ctx=windowObject.AudioContext||windowObject.webkitAudioContext;
      if(!Ctx)throw new Error('Sound unavailable on this browser');
      context ||= new Ctx();
      await context.resume();
      if(context.state!=='running')throw new Error('Sound not permitted');
      enabled=true;return true;
    },
    play(event){
      if(event==='silence'){silence();return;}
      if(!enabled||context?.state!=='running')return;
      silence();
      const myGeneration=generation;
      const profiles={start:[[440,.11],[660,.12]],stop:[[410,.12],[290,.15]],fault:[[880,.16],[880,.16],[650,.24],[880,.16],[880,.16],[650,.24]]};
      const notes=profiles[event];if(!notes)return;
      let t=context.currentTime+.012;
      for(const [frequency,duration] of notes){
        const o=context.createOscillator(),g=context.createGain();
        o.type=event==='fault'?'triangle':'sine';
        o.frequency.value=frequency;
        g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(event==='fault'?.065:.045,t+.015);
        g.gain.linearRampToValueAtTime(0,t+duration);
        o.connect(g);g.connect(context.destination);nodes.push(o);
        o.onended=()=>{if(myGeneration===generation)nodes=nodes.filter(n=>n!==o);o.disconnect();g.disconnect();};
        o.start(t);o.stop(t+duration+.01);t+=duration+.12;
      }
    }
  };
}
const el=(tag,props={},...children)=>{
  const e=document.createElement(tag);
  for(const [k,v] of Object.entries(props)){
    if(k==='class')e.className=v;
    else if(k==='text')e.textContent=v;
    else if(k==='disabled')e.disabled=v;
    else e.setAttribute(k,v);
  }
  e.append(...children);return e;
};
const fmt=(n,d=1)=>Number.isFinite(n)?n.toLocaleString(undefined,{maximumFractionDigits:d}):'—';
function chartEnhancement(){
  const specs=[['chart-vol','Tank volumes','Liquid volume (L)'],['chart-temp','Temperature','Temperature (°C)'],['chart-rpm','Mixer speed','Speed (rpm)'],['chart-count','Filled units','Output (bottles)']];
  const charts=[];
  for(const [id,name,axis] of specs){
    const canvas=document.getElementById(id);if(!canvas||canvas.dataset.opsEnhanced)continue;
    canvas.dataset.opsEnhanced='true';canvas.setAttribute('role','img');canvas.setAttribute('aria-label',name+' by elapsed seconds');
    const wrapper=canvas.parentElement;
    if(wrapper&&wrapper.querySelectorAll('canvas').length===1){
      wrapper.classList.add('ops-trend-panel');
      if(!wrapper.querySelector('h2,h3,h4,.chart-title'))wrapper.prepend(el('h3',{text:name}));
      wrapper.append(el('div',{class:'ops-axis',text:axis+' · local observation time'}));
      charts.push(wrapper);
    }else{
      const panel=el('section',{class:'ops-trend-panel'},el('h3',{text:name}));canvas.before(panel);panel.append(canvas,el('div',{class:'ops-axis',text:axis+' · local observation time'}));charts.push(panel);
    }
  }
  if(charts.length===4&&charts.every(c=>c.parentElement===charts[0].parentElement))
    charts[0].parentElement.classList.add('ops-trend-grid');
}
export function mountOperatorUI({csrfHeader='X-SEIYTRON-Key',fetcher=globalThis.fetch.bind(globalThis),mount=null}={}){
  const tracker=createSignalTracker(),audio=makeAudioController();
  let latest=null, plan=null,preview=null,catalog=[],busy=false,loading=false,lastRefresh=-Infinity,refreshSequence=0,lastError='';
  const status=el('div',{class:'ops-status',role:'status','aria-live':'polite',text:'Loading plan status…'});
  const sku=el('select',{id:'ops-sku','aria-label':'Inert training product'},el('option',{text:'Loading catalog…',value:''}));
  const target=el('input',{id:'ops-target',type:'number',min:'40',max:'12000',step:'40',value:'40',inputmode:'numeric','aria-describedby':'ops-target-help'});
  const metrics=el('div',{class:'ops-material-grid'});
  const planText=el('div',{class:'ops-progress','aria-live':'polite'});
  const previewBtn=el('button',{type:'button',class:'ops-action',text:'Check materials'});
  const lockBtn=el('button',{type:'button',class:'ops-action ops-lock',text:'🔒 Lock plan',disabled:true});
  const unlockBtn=el('button',{type:'button',class:'ops-action',text:'Unlock',disabled:true,hidden:''});
  const sound=el('button',{type:'button',class:'ops-sound','aria-pressed':'false',text:'Sound: OFF'});
  const help=el('p',{class:'ops-hint',id:'ops-target-help',text:'Inert A/B training products · 40-unit increments · no real formulations.'});
  const pane=el('section',{id:'ops-production',class:'ops-plan-panel','aria-labelledby':'ops-plan-heading'},
    el('div',{class:'ops-panel-head'},el('h2',{id:'ops-plan-heading',text:'Production plan'}),el('span',{class:'ops-chip',text:'SIMULATION'}),sound),
    el('div',{class:'ops-plan-grid'},el('label',{for:'ops-sku'},'Product',sku),el('label',{for:'ops-target'},'Target (units)',target)),
    help,metrics,planText,el('div',{class:'ops-actions'},previewBtn,lockBtn,unlockBtn),status);
  const stockA=el('input',{type:'number',min:'0',max:'2000',step:'0.001','aria-label':'Simulated raw A litres',id:'ops-stock-a'});
    const stockB=el('input',{type:'number',min:'0',max:'2000',step:'0.001','aria-label':'Simulated raw B litres',id:'ops-stock-b'});
    const setStock=el('button',{type:'button',class:'ops-action',text:'Set simulated stock'});
    pane.append(el('div',{class:'ops-plan-grid'},el('label',{for:'ops-stock-a'},'Raw A (L)',stockA),el('label',{for:'ops-stock-b'},'Raw B (L)',stockB)),setStock,el('p',{class:'ops-hint',text:'Inventory setpoints only while idle and unlocked. Inert model, not real medicine materials.'}));
    setStock.onclick=async()=>{if(busy)return;const a=Number(stockA.value),b=Number(stockB.value);if(!stockA.value||!stockB.value||!Number.isFinite(a)||!Number.isFinite(b)||a<0||b<0||a>2000||b>2000){message('Enter both quantities between 0 and 2000 L.','bad');return;}busy=true;render();try{const r=await request('restock',{raw_a_L:a,raw_b_L:b});message('PLC inventory readback: '+r.raw_a_L+' / '+r.raw_b_L+' L','good');preview=null;}catch(e){message(e.message,'bad');}finally{busy=false;render();await refresh();}};
  const abandonReason=el('input',{type:'text',maxlength:'180',placeholder:'Reason for abandoning held plan','aria-label':'Held plan reason'});
  const abandonBtn=el('button',{type:'button',class:'ops-action',text:'Archive held plan (no credit)',disabled:true});
  const abandonPanel=el('div',{class:'ops-held-panel',hidden:''},el('p',{class:'ops-hint',text:'Held plans cannot be credited. Reset PLC to idle, give a reason, then archive the evidence and unlock.'}),abandonReason,abandonBtn);
  pane.append(abandonPanel);
  abandonBtn.onclick=async()=>{if(busy||abandonBtn.disabled)return;const reason=abandonReason.value.trim();if(reason.length<5){message('Enter an explicit reason (at least 5 characters).','bad');return;}busy=true;render();try{const a=await request('abandon',{reason});plan=a;abandonReason.value='';preview=null;message('Held plan archived; unverified units were not credited.','good');}catch(e){message(e.message,'bad');}finally{busy=false;render();await refresh();}};
    const controls=document.querySelector('.buttons');
  if(mount) mount.append(pane);
  else if(controls)controls.after(pane);
  else (document.querySelector('main')||document.body).prepend(pane);
  chartEnhancement();
  const metric=(name,need,stock)=>el('div',{class:'ops-material-tile'},el('strong',{text:name}),el('div',{class:'ops-material-number',text:fmt(need)+' L'}),el('small',{text:'Required / '+fmt(stock)+' L in stock'}));
  function message(text,kind=''){status.textContent=text;status.dataset.kind=kind;}
  function render(){
    const live=isNativeFresh(latest),locked=plan?.locked===true,disabled=busy||!live||latest?.test_locked===true;
      abandonPanel.hidden=!(locked&&(plan?.hold_reason||!plan?.synchronized));abandonBtn.disabled=disabled||abandonPanel.hidden||latest?.values?.state!==0;setStock.disabled=disabled||locked||latest?.values?.state!==0||!plan?.synchronized;stockA.disabled=setStock.disabled;stockB.disabled=setStock.disabled;
      sku.disabled=busy||locked||!catalog.length;target.disabled=busy||locked;
    previewBtn.disabled=disabled||locked||!catalog.length;
    lockBtn.hidden=locked;unlockBtn.hidden=!locked;
    lockBtn.disabled=disabled||!preview?.can_lock||!catalog.some(p=>p.sku===sku.value)||preview.target_units!==Number(target.value)||preview.sku!==sku.value;
    unlockBtn.disabled=disabled||!plan?.can_unlock;
    const p=locked?plan.plan:preview;
    const a=live?latest.values.raw_a:null,b=live?latest.values.raw_b:null;
    metrics.replaceChildren(metric('Material A',p?.required_a_L,a),metric('Material B',p?.required_b_L,b));
    if(locked){
      planText.textContent=fmt(plan.completed_units,0)+' / '+fmt(plan.plan.target_units,0)+' completed · '+fmt(plan.remaining_units,0)+' remaining'+(plan.next_recipe?' · next native recipe '+plan.next_recipe:'');
      planText.dataset.kind=plan.hold_reason?'bad':'good';
      if(!busy)message(!live?'PLC unavailable · plan frozen':plan.hold_reason||'Locked: use native recipe and START for each batch.',plan.hold_reason?'bad':'good');
    }else if(preview){
      planText.textContent=(preview.batches?.length||0)+' native batches · '+fmt(preview.target_units,0)+' units';
      if(!busy)message(preview.reason||(!live?'PLC unavailable · plan frozen':'Materials checked. Revalidated when locking.'),preview.reason?'bad':'');
    }else{
      planText.textContent='Choose a product and target, then check materials.';
      if(!busy&&!live)message('Waiting for coherent native PLC state','bad');
    }
    if(!busy&&lastError)message(lastError,'bad');
  }
  async function request(endpoint,payload){
    const opt={cache:'no-store',credentials:'same-origin',redirect:'error',signal:AbortSignal.timeout(payload===undefined?5000:13000)};
    if(payload!==undefined){
      if(!isNativeFresh(latest)||!latest.csrf||latest.test_locked)throw new Error('PLC state unavailable or locked for tests');
      opt.method='POST';opt.headers={'Content-Type':'application/json',[csrfHeader]:latest.csrf};opt.body=JSON.stringify(payload);
    }
    const res=await fetcher('/api/production/'+endpoint,opt);let data;
    try{data=await res.json();}catch{throw new Error('Production API returned invalid data');}
    if(!res.ok)throw new Error(String(data.error||data.reason||data.message||'Production request rejected').slice(0,220));
    return data;
  }
  async function refresh(){
    if(loading||busy)return;
    loading=true;const seq=++refreshSequence;
    try{
      if(!catalog.length){
        const result=await request('catalog');
        if(!Array.isArray(result.products)||result.products.length!==50)throw new Error('Invalid training catalog');
        catalog=result.products.filter(p=>/^SIM-[0-9]{3}$/.test(p.sku)&&typeof p.name==='string');
        if(catalog.length!==50)throw new Error('Invalid training catalog');
        sku.replaceChildren(...catalog.map(p=>el('option',{value:p.sku,text:p.sku+' · '+p.name})));
      }
      const result=await request('plan');
      if(seq!==refreshSequence)return;
      if(typeof result.locked!=='boolean'||(result.locked&&!result.plan))throw new Error('Invalid plan status');
      plan=result;
      if(plan.locked){sku.value=plan.plan.sku;target.value=plan.plan.target_units;preview=null;}
      if(!plan.locked&&!preview)message('Ready for production planning');
    }catch(e){plan=null;preview=null;message(e.message,'bad');}
    finally{loading=false;render();}
  }
  function invalidate(){preview=null;lastError='';render();}
  target.addEventListener('input',invalidate);sku.addEventListener('change',invalidate);
  async function operate(action){
    if(busy)return;
    const n=Number(target.value);
    if(action!=='unlock'&&(!validTarget(n)||!catalog.some(p=>p.sku===sku.value))){message('Target must be 40–12,000 units in increments of 40.','bad');return;}
    busy=true;lastError='';refreshSequence++;render();
    try{
      const result=await request(action,action==='unlock'?{}:{sku:sku.value,target_units:n});
      if(action==='preview')preview=result;
      else{
        if(typeof result.locked!=='boolean'||(result.locked&&!result.plan))throw new Error('Invalid plan status');
        plan=result;preview=null;
        message(plan.locked?'Plan locked':'Plan unlocked','good');
      }
    }catch(e){preview=null;lastError=e.message;message(e.message,'bad');}
    finally{busy=false;render();await refresh();}
  }
  previewBtn.addEventListener('click',()=>operate('preview'));lockBtn.addEventListener('click',()=>operate('lock'));unlockBtn.addEventListener('click',()=>operate('unlock'));
  sound.addEventListener('click',async()=>{
    try{
      const on=await audio.toggle();sound.textContent='Sound: '+(on?'ON':'OFF');sound.setAttribute('aria-pressed',String(on));tracker.reset();
    }catch(e){sound.textContent='Sound unavailable';message(e.message,'bad');}
  });
  return {update(snapshot){
    latest=snapshot;
    for(const event of tracker.sample(snapshot))audio.play(event);
    // Freshness comes only from native sample. No optimistic command events.
    render();
    if(performance.now()-lastRefresh>=2000){lastRefresh=performance.now();void refresh();}
  },destroy(){audio.silence();pane.remove();}};
}
