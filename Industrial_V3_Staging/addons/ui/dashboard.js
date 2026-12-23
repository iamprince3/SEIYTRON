/* SEIYTRON V3 operations view. Read-only; never issues PLC or QA commands.
 * No network requests, timers that synthesize a plant, or external dependencies.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.SeiytronOpsUI = api;
})(typeof globalThis === "undefined" ? this : globalThis, function () {
  "use strict";
  const STATES = Object.freeze({0:"IDLE",10:"PRECHECK",20:"CHARGE_A",30:"CHARGE_B",40:"HEATING",50:"MIXING",60:"HOLDING",70:"COOLING",80:"TRANSFER",90:"FILLING",100:"CLEANING",110:"COMPLETE",120:"PAUSED",900:"ABORTED",990:"FAULT"});
  const SOURCES = new Set(["PLC_BRIDGE","SYNTHETIC_FIXTURE"]);
  const num = x => typeof x === "number" && Number.isFinite(x);
  const isInt = x => Number.isSafeInteger(x) && x >= 0;
  const isId = x => typeof x === "string" && /^[A-Za-z0-9_-]{1,64}$/.test(x);
  const text = x => x === null || x === undefined ? "—" : String(x);
  const nf = (n,d=2) => num(n) ? n.toFixed(d) : "—";
  const time = t => isInt(t) && t <= 8640000000000000 ? new Date(t).toISOString().replace("T"," ").replace("Z"," UTC") : "—";
  const bit = mask => isInt(mask) && mask <= 0xffffffff ? "0x"+mask.toString(16).toUpperCase() : "—";
  const same = (s,r,b) => !!s && s.run_id === r && s.batch_id === b;
  const formatBool = v => v === true ? "YES" : v === false ? "NO" : "—";
  const isObj = o => !!o && typeof o === "object" && !Array.isArray(o);

  function sampleValid(s, source, run, batch) {
    if (!isObj(s) || !same(s,run,batch) || s.source !== source || !isInt(s.heartbeat) || !isInt(s.captured_ms)) return false;
    if (!["GOOD","STALE","INVALID"].includes(s.quality) || !Object.hasOwn(STATES,s.state) || ![0,1,2,3].includes(s.recipe)) return false;
    const nonnegative = ["sim_sec","batch_sec","filled_units","input_L","filled_L","reactor_L","holding_L","waste_L","energy_kWh","rpm"];
    if (nonnegative.some(k => !num(s[k]) || s[k]<0) || !isInt(s.filled_units) || s.filled_units>120 || !num(s.temp_C) || !num(s.mass_error_L)) return false;
    if (["fault_active","fault_latched"].some(k=>!isInt(s[k]) || s[k]>0xffffffff)) return false;
    return ["permit","ack","recipe_locked","batch_complete"].every(k=>typeof s[k]==="boolean");
  }
  function recordValid(r) {
    return isObj(r) && SOURCES.has(r.source_mode) && r.training_only === true && isObj(r.batch) &&
      isId(r.batch.run_id) && isInt(r.batch.batch_id) && r.batch.batch_id>0 &&
      typeof r.report_sha256==="string" && /^[0-9a-f]{64}$/.test(r.report_sha256) &&
      Array.isArray(r.events) && Array.isArray(r.labels) && Array.isArray(r.shipments) && isObj(r.metrics);
  }
  function stateName(s) { return Object.hasOwn(STATES,s) ? STATES[s] : "UNKNOWN"; }
  function trendData(samples, source, run, batch) {
    const seen=new Set(); const sorted=[];
    for (const s of Array.isArray(samples)?samples:[]) {
      if (!sampleValid(s,source,run,batch) || seen.has(s.heartbeat)) continue;
      seen.add(s.heartbeat); sorted.push(s);
    }
    sorted.sort((a,b)=>a.captured_ms-b.captured_ms);
    // Bounded rendering avoids long-session UI stalls. Preserve gap markers.
    const kept=sorted.slice(-360);
    return kept.map((s,i)=>({t:s.captured_ms, sim:s.sim_sec,
      gap: s.quality!=="GOOD" || (i>0 && (kept[i-1].quality!=="GOOD" || s.captured_ms-kept[i-1].captured_ms>3000)),
      quality:s.quality, temp:s.temp_C, reactor:s.reactor_L, holding:s.holding_L,
      rpm:s.rpm, count:s.filled_units, energy:s.energy_kWh}));
  }
  function fromOverview(api) {
    if (!isObj(api) || !SOURCES.has(api.mode)) return null;
    const selected=recordValid(api.selected)&&api.selected.source_mode===api.mode ? api.selected : null;
    const s=api.latest;
    let current=null;
    if (isObj(s) && (!selected || same(s,selected.batch.run_id,selected.batch.batch_id))) {
      const c=isObj(api.connection)?api.connection:null;
      current={...s};
      if (!c || c.quality!=="GOOD" || c.run_id!==s.run_id || c.heartbeat!==s.heartbeat) {
        current.quality=c&&c.quality==="INVALID"?"INVALID":"STALE";
      }
    }
    return {schema_version:1,report:selected,current,diagnosis:api.diagnostic,
      samples:api.history,context:api.context,reference:api.analytics, mode:api.mode};
  }
  function buildView(envelope, now=Date.now()) {
    const unknown={status:"NO DATA",tone:"unknown",notice:"No evidence loaded. No operational state can be inferred.",source:"—",current:null,report:null,diagnosis:null,trend:[],context:null,problems:[]};
    if (!isObj(envelope) || envelope.schema_version!==1) return unknown;
    const r=envelope.report;
    if (!recordValid(r)) {
      // The loopback API can supply a verified idle observation without any batch yet.
      const x=envelope.current, source=envelope.mode, fixture=source==="SYNTHETIC_FIXTURE";
      if (!SOURCES.has(source) || !isObj(x) || !sampleValid(x,source,x.run_id,x.batch_id) ||
          !isId(x.run_id) || !isInt(x.batch_id) || x.captured_ms>now+500) return {...unknown,notice:"No validated batch record or process observation supplied."};
      const fresh=x.quality==="GOOD"&&now-x.captured_ms<=3000;
      return {...unknown,source,fixture,current:x,tone:fixture?"fixture":fresh?"good":"warn",
       status:fixture?"SYNTHETIC FIXTURE":fresh?"RECENT BRIDGE EVIDENCE":"STALE / INVALID",
       notice:fixture?"SYNTHETIC TEST DATA — no batch selected.":fresh?"Recent sample labeled PLC_BRIDGE; no batch selected. Native runtime proof remains required.":"Last observed values only; no batch selected."};
    }
    const run=r.batch.run_id,batch=r.batch.batch_id,source=r.source_mode,fixture=source==="SYNTHETIC_FIXTURE";
    const problems=[];
    const selected=envelope.current;
    let current=null;
    let status=fixture?"SYNTHETIC FIXTURE":"HISTORICAL RECORD",tone=fixture?"fixture":"unknown";
    let notice=fixture?"SYNTHETIC TEST DATA — not actual PLC evidence or production.":"Stored batch evidence only; no current observation supplied.";
    if (selected!==null && selected!==undefined) {
      if (!sampleValid(selected,source,run,batch)) problems.push("Current sample rejected: incomplete, invalid, or mismatched runtime/batch.");
      else if (!num(now) || selected.captured_ms>now+500) problems.push("Current sample rejected: future-dated or invalid clock.");
      else {
        current=selected;
        const fresh=selected.quality==="GOOD" && now-selected.captured_ms<=3000;
        if (fixture) notice="SYNTHETIC TEST DATA — values are fixtures, never live.";
        else if (!fresh) {status="STALE / INVALID";tone="warn";notice="Last observed values only. Live status unavailable; no control permitted.";}
        else {status="RECENT BRIDGE EVIDENCE";tone="good";notice="Fresh sample labeled PLC_BRIDGE; native runtime origin must be verified in V2. Not independent live proof.";}
      }
    }
    if (problems.length && !fixture) {status="EVIDENCE REJECTED";tone="warn";notice=problems[0];}
    const trend=trendData(envelope.samples,source,run,batch);
    let diagnosis=null;
    const d=envelope.diagnosis;
    // Server diagnosis is advisory and must refer to exact selected record.
    if (isObj(d) && isInt(d.heartbeat) && isInt(d.captured_ms) && Array.isArray(d.reasons) &&
        d.reasons.every(x=>typeof x==="string")) {
      const matches = current && d.heartbeat===current.heartbeat && d.captured_ms===current.captured_ms;
      if (matches) {
        const recent=!fixture && current.quality==="GOOD" && now-current.captured_ms<=3000 && current.captured_ms<=now+500 && d.status==="OBSERVED_RULE";
        diagnosis={...d,fresh:recent};
      } else problems.push("Diagnosis ignored: not tied to displayed observation.");
    }
    const m=r.metrics;
    const counts=["released_units","dispatched","available"].every(k=>isInt(m[k]));
    const conserved=counts && m.released_units===m.dispatched+m.available;
    if (!conserved) problems.push("Stock total cannot be reconciled from supplied record.");
    const rec={...r,stockConserved:conserved};
    let ctx=null;
    const c=envelope.context;
    if (isObj(c) && c.run_id===run && c.batch_id===batch && c.training_only===true && c.source===source) ctx=c;
    let reference=null;
    const a=envelope.reference;
    if(isObj(a)&&isObj(current)&&current.quality==="GOOD"&&now-current.captured_ms<=3000&&current.captured_ms<=now+500&&a.source_mode===source&&a.run_id===run&&a.batch_id===batch&&a.heartbeat===current.heartbeat&&a.captured_ms===current.captured_ms&&a.status==="DESCRIPTIVE_COMPARISON"&&isObj(a.comparison)) {
      reference=Object.entries(a.comparison).filter(([k,v])=>["temp_C","reactor_L","holding_L","filled_units","energy_kWh","input_L","mass_error_L"].includes(k)&&isObj(v)&&[v.observed,v.reference_min,v.reference_max].every(num)).map(([k,v])=>[k,v]);
    }
    return {status,tone,notice,source,fixture,current,report:rec,diagnosis,trend,context:ctx,reference,problems};
  }
  function createEl(doc,tag,cls,value) {
    const el=doc.createElement(tag);
    if (cls) el.className=cls;
    if (value!==undefined) el.textContent=text(value);
    return el;
  }
  function replaceChildren(el,...children) { el.replaceChildren(...children); }
  function pairs(doc,items) {
    const dl=createEl(doc,"dl","syo-pairs");
    for (const [k,v] of items) {dl.append(createEl(doc,"dt","",k),createEl(doc,"dd","",v));}
    return dl;
  }
  function table(doc,columns,rows,empty) {
    if (!rows.length) return createEl(doc,"p","syo-muted",empty);
    const wrap=createEl(doc,"div","syo-table-wrap"), tbl=createEl(doc,"table"), head=createEl(doc,"thead"), tr=createEl(doc,"tr");
    for (const [name] of columns){const th=createEl(doc,"th","",name);th.scope="col";tr.append(th);}
    head.append(tr);tbl.append(head);
    const tb=createEl(doc,"tbody");
    for (const r of rows) {const line=createEl(doc,"tr");for (const [,f] of columns) line.append(createEl(doc,"td","",f(r)));tb.append(line);}
    tbl.append(tb);wrap.append(tbl);return wrap;
  }
  function chartSeries(points,key) {
    const segments=[];let segment=[];
    for (const p of points) {
      if (p.gap || p.quality!=="GOOD") {
        if (segment.length) segments.push(segment);
        segment=[];
        if (p.quality!=="GOOD") continue;
      }
      if (num(p[key])) segment.push([p.t,p[key]]);
    }
    if(segment.length) segments.push(segment);return segments;
  }
  function trendChart(doc,points,title,unit,series) {
    const card=createEl(doc,"div","syo-chart");card.append(createEl(doc,"h4","",title));
    const valid=points.filter(p=>p.quality==="GOOD"), vals=valid.flatMap(p=>series.map(s=>p[s.key]).filter(num));
    if (!valid.length||!vals.length){card.append(createEl(doc,"p","syo-muted","No GOOD samples"));return card;}
    const yMin=Math.min(0,...vals), yMax=Math.max(yMin+1,...vals), t0=points[0].t,t1=points[points.length-1].t;
    const dx=Math.max(1,t1-t0),plotX=44,W=310,H=122,plotY=10,D=H-34;
    const svg=doc.createElementNS("http://www.w3.org/2000/svg","svg");svg.setAttribute("viewBox","0 0 370 130");svg.setAttribute("role","img");svg.setAttribute("aria-label",title+" recorded samples "+unit);
    const svgEl=(tag,atts,content)=>{const e=doc.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(atts))e.setAttribute(k,v);if(content!==undefined)e.textContent=content;return e;};
    for(const frac of [0,0.5,1]) {
      const y=plotY+D*(1-frac); svg.append(svgEl("line",{x1:plotX,y1:y,x2:plotX+W,y2:y,stroke:"#425b61","stroke-width":".6"}),svgEl("text",{x:2,y:y+4,fill:"#afc7c7","font-size":"10"},nf(yMin+(yMax-yMin)*frac,1)));
    }
    for (const s of series) {
      for(const seg of chartSeries(points,s.key)) {
        const xy=seg.map(([t,v])=>[plotX+W*(t-t0)/dx,plotY+D*(1-(v-yMin)/(yMax-yMin))]);
        if(xy.length>1)svg.append(svgEl("polyline",{points:xy.map(p=>p.join(",")).join(" "),fill:"none",stroke:s.color,"stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round"}));
        // Show every segment's last observation even if it has only one sample.
        const [cx,cy]=xy[xy.length-1];svg.append(svgEl("circle",{cx,cy,r:"2.5",fill:s.color}));
      }
    }
    svg.append(svgEl("text",{x:plotX,y:122,fill:"#afc7c7","font-size":"10"},"0 s"),svgEl("text",{x:plotX+W,y:122,"text-anchor":"end",fill:"#afc7c7","font-size":"10"},nf((t1-t0)/1000,1)+" s"));
    card.append(svg);
    const legend=createEl(doc,"div","syo-chart-legend");
    for(const s of series) {const v=createEl(doc,"span","",s.label);v.style.color=s.color;legend.append(v);}
    card.append(legend);return card;
  }
  const PANELS=[
    ["process","Process snapshot","Actual captured values; no local simulation"],
    ["qa","Batch & simulated QA disposition","Stored disposition only; review actions stay in authorized workflow"],
    ["metrics","Production & inventory metrics","No real business or pharma release"],
    ["trends","Observed process trends","Last 360 captured records, gaps retained"],
    ["diagnostics","Alarm observations & rule diagnosis","Read-only advisory"],
    ["work","Work order & simulated workforce","Optional separately verified MES module"],
    ["labels","Training labels & genealogy","No GTIN, patient, or real product"],
    ["shipments","Fictional warehouse dispatch","No commercial transactions"],
    ["events","Batch event ledger","Observed evidence and simulated business actions"],
  ];
  function mount(container) {
    if (!container || !container.ownerDocument) throw new TypeError("Container element required");
    const doc=container.ownerDocument;
    container.classList.add("syo-root");
    const header=createEl(doc,"header","syo-header");
    const title=createEl(doc,"div");title.append(createEl(doc,"p","syo-eyebrow","SEIYTRON / V3"),createEl(doc,"h2","syo-title","Operations command center"),createEl(doc,"p","syo-subtitle","Training use only · inert-liquid software simulation"));
    const badge=createEl(doc,"span","syo-badge","NO DATA");header.append(title,badge);
    const notice=createEl(doc,"p","syo-notice");notice.setAttribute("role","status");notice.setAttribute("aria-live","polite");
    const grid=createEl(doc,"div","syo-grid"), regions={};
    for(const [id,name,sub] of PANELS) {
      const article=createEl(doc,"article","syo-panel syo-"+id);
      article.append(createEl(doc,"h3","",name),createEl(doc,"p","syo-panel-sub",sub));
      const region=createEl(doc,"div","syo-panel-body");regions[id]=region;article.append(region);grid.append(article);
    }
    replaceChildren(container,header,notice,grid);
    let latest=null,lastStatus=null;
    function render(now=Date.now()) {
      const v=buildView(latest,now),r=v.report,s=v.current,d=v.diagnosis;
      badge.textContent=v.status;badge.dataset.tone=v.tone;lastStatus=v.status;
      notice.textContent=v.notice+(v.problems.length?" "+v.problems.join(" "):"");
      if (!r) {
        for(const k of Object.keys(regions))replaceChildren(regions[k],createEl(doc,"p","syo-muted","No validated record available."));
        if(s)replaceChildren(regions.process,pairs(doc,[["State",stateName(s.state)],["Source",v.source],["Captured",time(s.captured_ms)],["Quality",s.quality],["Heartbeat",s.heartbeat],["Temperature (°C)",nf(s.temp_C)],["Reactor / holding (L)",nf(s.reactor_L)+" / "+nf(s.holding_L)],["Agitator (rpm)",nf(s.rpm,0)],["Filled units",s.filled_units],["Permit at capture",formatBool(s.permit)]]));
        return;
      }
      const b=r.batch,m=r.metrics,t=b.terminal;
      const renderPairs=(id,items)=>replaceChildren(regions[id],pairs(doc,items));
      if(s)renderPairs("process",[["State",stateName(s.state)],["Source",v.source],["Captured",time(s.captured_ms)],["Quality",s.quality],["Heartbeat",s.heartbeat],["Temperature (°C)",nf(s.temp_C)],["Reactor / holding (L)",nf(s.reactor_L)+" / "+nf(s.holding_L)],["Agitator (rpm)",nf(s.rpm,0)],["Input / filled (L)",nf(s.input_L)+" / "+nf(s.filled_L)],["Filled units",s.filled_units],["Sim time / batch sec",nf(s.sim_sec,1)+" / "+nf(s.batch_sec,1)],["Permit at capture",formatBool(s.permit)]]);
      else replaceChildren(regions.process,createEl(doc,"p","syo-muted","No current observation for this batch. Stored record and history remain available."));
      renderPairs("qa",[["Runtime",b.run_id],["Batch",b.batch_id],["Recipe",b.recipe],["Disposition",b.disposition],["Release eligibility (recorded)",b.eligible===1||b.eligible===true?"YES — review only":"NO / UNKNOWN"],["Hold reason",b.hold_reason||"—"],["Terminal",b.terminal_state===null?"Not observed":stateName(b.terminal_state)],["Start",time(b.first_ms)],["Last observation",time(b.last_ms)],["Fault ever observed",b.fault_seen===1?"YES":b.fault_seen===0?"NO":"—"],["Evidence gap",b.gap===1?"YES":b.gap===0?"NO":"—"],["Report SHA-256",r.report_sha256]]);
      renderPairs("metrics",[["Recorded observations",text(m.observed_samples)],["Terminal units",t&&isInt(t.filled_units)?t.filled_units:"—"],["Model energy (kWh)",t?nf(t.energy_kWh,4):"—"],["Model mass error (L)",t?nf(t.mass_error_L,4):"—"],["Units / simulation hour",nf(m.units_per_sim_hour,1)],["Model kWh / unit",nf(m.model_kWh_per_unit,5)],["Released units",text(m.released_units)],["Dispatched",text(m.dispatched)],["Available",text(m.available)],["Stock conservation",r.stockConserved?"RECONCILED":"UNKNOWN / MISMATCH"]]);
      const trendGrid=createEl(doc,"div","syo-trend-grid");
      const series=[["Temperature","°C",[{key:"temp",label:"Temperature",color:"#ffbb55"}]],["Tank volumes","L",[{key:"reactor",label:"Reactor",color:"#4fd8ab"},{key:"holding",label:"Holding",color:"#7ca9ff"}]],["Agitator","RPM",[{key:"rpm",label:"RPM",color:"#dcc1ff"}]],["Filled units","count",[{key:"count",label:"Units",color:"#4fd8ab"}]],["Model energy","kWh",[{key:"energy",label:"Energy",color:"#ffbb55"}]]];
      if(v.trend.length)for(const [name,unit,keys] of series)trendGrid.append(trendChart(doc,v.trend,name+" · "+unit,unit,keys));
      else trendGrid.append(createEl(doc,"p","syo-muted","No matching process observations supplied."));
      replaceChildren(regions.trends,trendGrid);
      const dp=createEl(doc,"div");
      dp.append(pairs(doc,[["ACTIVE mask",s?bit(s.fault_active):"—"],["LATCHED mask",s?bit(s.fault_latched):"—"],["Ack at capture",s?formatBool(s.ack):"—"],["Diagnosis status",d?(d.fresh?"OBSERVED RULE (RECENT)":"HISTORICAL / FIXTURE RULE"):"NO MATCHING EVIDENCE"],["Unknown fault bits",d?bit(d.unknown_bits):"—"]]));
      if(d&&d.reasons.length) {const ul=createEl(doc,"ul","syo-list");for(const item of d.reasons)ul.append(createEl(doc,"li","",item));dp.append(ul);}
      else dp.append(createEl(doc,"p","syo-muted",d?"No known fault reason in captured mask; not proof of a safe plant.":"No matching diagnostic result."));
      dp.append(createEl(doc,"p","syo-muted",d?d.note:"Rule diagnosis never authorizes control."));
      dp.append(createEl(doc,"h4","","Descriptive historical reference"));
      if(v.reference&&v.reference.length) {
        dp.append(createEl(doc,"p","syo-muted","One historic native run per recipe/phase. Not statistical limits or QA evidence."));
        dp.append(table(doc,[["Tag",x=>x[0]],["Observed",x=>nf(x[1].observed,3)],["Reference min–max",x=>nf(x[1].reference_min,3)+" – "+nf(x[1].reference_max,3)]],v.reference,"No phase reference"));
      } else dp.append(createEl(doc,"p","syo-muted","No current matching reference observation."));
      replaceChildren(regions.diagnostics,dp);
      const ctx=v.context;
      if(ctx) renderPairs("work",[["Work-order ID",text(ctx.work_order_id)],["Training shift",text(ctx.shift_id)],["Role assignments",Array.isArray(ctx.roles)?ctx.roles.map(x=>typeof x==="string"?x:"Unspecified").join(", "):"—"],["Source",ctx.source],["Scope","Training only"]]);
      else replaceChildren(regions.work,createEl(doc,"p","syo-muted","No linked MES work order / fictional workforce record supplied. Optional module must bind to this exact run and batch."));
      const labels=r.labels.filter(isObj).slice(0,120),shipments=r.shipments.filter(isObj).slice(0,120),events=r.events.filter(isObj).slice(-150).reverse();
      replaceChildren(regions.labels,table(doc,[["Demo serial",x=>text(x.serial)],["Shipment",x=>text(x.shipment_id||"Not allocated")]],labels,"No released training labels recorded."));
      replaceChildren(regions.shipments,table(doc,[["Mock shipment",x=>text(x.shipment_id)],["Fictional dealer",x=>text(x.dealer)],["Units",x=>text(x.qty)],["Recorded",x=>time(x.at_ms)]],shipments,"No simulated dispatch recorded."));
      replaceChildren(regions.events,table(doc,[["ID",x=>text(x.id)],["UTC",x=>time(x.at_ms)],["Kind",x=>text(x.kind)],["Recorded detail",x=>isObj(x.detail)?JSON.stringify(x.detail):text(x.detail)]],events,"No recorded batch events."));
    }
    function applyEvidence(e,now=Date.now()) {latest=e;render(now);}
    function clear(){latest=null;render();}
    clear();
    // Refresh only freshness classification, never process data; dispose on unmount.
    const timer=typeof setInterval==="function"?setInterval(()=>{if(latest&&buildView(latest,Date.now()).status!==lastStatus)render(Date.now());},1000):null;
    return {applyEvidence,clear,dispose(){if(timer!==null)clearInterval(timer);}};
  }
  return Object.freeze({mount,fromOverview,buildView,trendData,chartSeries,sampleValid,recordValid,stateName});
});
