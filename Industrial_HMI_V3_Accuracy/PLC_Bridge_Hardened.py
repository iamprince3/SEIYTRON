from __future__ import print_function
import os, time, json, traceback, math
from System.IO import File
root=r"D:\Project\Seiytron\Industrial_HMI_V3_Accuracy"
ipc=os.path.join(root,"ipc")
log=open(os.path.join(root,"Hardened_Native_Bridge.log"),"w")
def logline(x):
    log.write(str(x)+"\n"); log.flush()
def atomic(path,data):
    tmp=path+".tmp"
    with open(tmp,"w") as f: json.dump(data,f)
    for attempt in range(12):
        try:
            if File.Exists(path): File.Replace(tmp,path,None)
            else: File.Move(tmp,path)
            return
        except (IOError,OSError):
            if attempt==11: raise
            time.sleep(.025)
def value(x,kind):
    s=str(x).strip().split("#")[-1].strip()
    if kind=="b":
        if s.upper() not in ("TRUE","FALSE"): raise ValueError("Unexpected BOOL")
        return s.upper()=="TRUE"
    if kind=="i":
        if "16#" in str(x).upper():return int(s,16)
        n=float(s)
        if math.isnan(n) or math.isinf(n) or n!=int(n):raise ValueError("Invalid integer")
        return int(n)
    if kind=="f":
        n=float(s)
        if math.isnan(n) or math.isinf(n):raise ValueError("Invalid finite real")
        return n
    return s.strip("'")
tags = [('op_state', 'GVL_OperationsSnapshot.iState', 'i'), ('op_batch_id', 'GVL_OperationsSnapshot.udiBatchID', 'i'), ('op_recipe', 'GVL_OperationsSnapshot.iRecipeID', 'i'), ('op_heartbeat', 'GVL_OperationsSnapshot.udiSourceHeartbeat', 'i'), ('op_sim_sec', 'GVL_OperationsSnapshot.rSimClockSec', 'f'), ('op_batch_sec', 'GVL_OperationsSnapshot.rBatchSec', 'f'), ('op_filled_units', 'GVL_OperationsSnapshot.udiFilledUnits', 'i'), ('op_input_L', 'GVL_OperationsSnapshot.rInput_L', 'f'), ('op_filled_L', 'GVL_OperationsSnapshot.rFilled_L', 'f'), ('op_reactor_L', 'GVL_OperationsSnapshot.rReactor_L', 'f'), ('op_holding_L', 'GVL_OperationsSnapshot.rHolding_L', 'f'), ('op_waste_L', 'GVL_OperationsSnapshot.rWaste_L', 'f'), ('op_mass_error_L', 'GVL_OperationsSnapshot.rMassError_L', 'f'), ('op_energy_kWh', 'GVL_OperationsSnapshot.rEnergy_kWh', 'f'), ('op_temp_C', 'GVL_OperationsSnapshot.rTemperature_C', 'f'), ('op_rpm', 'GVL_OperationsSnapshot.rAgitatorRPM', 'f'), ('op_fault_active', 'GVL_OperationsSnapshot.dwActive', 'i'), ('op_fault_latched', 'GVL_OperationsSnapshot.dwLatched', 'i'), ('op_recipe_locked', 'GVL_OperationsSnapshot.xRecipeLocked', 'b'), ('op_batch_complete', 'GVL_OperationsSnapshot.xBatchComplete', 'b'), ('op_permit', 'GVL_OperationsSnapshot.xPermit', 'b'), ('op_ack', 'GVL_OperationsSnapshot.xAck', 'b'), ('op_seq', 'GVL_OperationsSnapshot.udiSeq', 'i'), ('op_valid', 'GVL_OperationsSnapshot.xValid', 'b')]
tags += [('vis_raw_a', 'GVL_OperationsSnapshot.rRawA_L', 'f'), ('vis_raw_b', 'GVL_OperationsSnapshot.rRawB_L', 'f'), ('vis_valve_a', 'GVL_OperationsSnapshot.xValveA', 'b'), ('vis_valve_b', 'GVL_OperationsSnapshot.xValveB', 'b'), ('vis_pump', 'GVL_OperationsSnapshot.xPump', 'b'), ('vis_filling', 'GVL_OperationsSnapshot.xFilling', 'b'), ('vis_cip', 'GVL_OperationsSnapshot.xCIP', 'b'), ('vis_conveyor', 'GVL_OperationsSnapshot.xConveyor', 'b'), ('vis_completed_batches', 'GVL_OperationsSnapshot.udiCompleted', 'i'), ('vis_selected_recipe', 'GVL_OperationsSnapshot.iSelected', 'i'), ('vis_speed', 'GVL_OperationsSnapshot.rSpeed', 'f'), ('vis_fault', 'GVL_OperationsSnapshot.xFault', 'b'), ('vis_heat', 'GVL_OperationsSnapshot.rHeat', 'f'), ('vis_cool', 'GVL_OperationsSnapshot.rCool', 'f'), ('vis_throughput', 'GVL_OperationsSnapshot.rThroughput', 'f')]
tags += [("vis_flow_a","GVL_OperationsSnapshot.rFlowA_LMin","f"),("vis_flow_b","GVL_OperationsSnapshot.rFlowB_LMin","f"),("vis_flow_transfer","GVL_OperationsSnapshot.rFlowTransfer_LMin","f"),("vis_flow_filling","GVL_OperationsSnapshot.rFlowFilling_LMin","f"),("vis_flow_valid","GVL_OperationsSnapshot.xFlowValid","b")]
tags += [('vis_plan_locked', 'GVL_OperationsSnapshot.xPlanLocked', 'b'), ('vis_plan_target_units', 'GVL_OperationsSnapshot.udiPlanTarget', 'i'), ('vis_plan_completed_units', 'GVL_OperationsSnapshot.udiPlanCompleted', 'i'), ('vis_plan_remaining_units', 'GVL_OperationsSnapshot.udiPlanRemaining', 'i'), ('vis_plan_next_recipe', 'GVL_OperationsSnapshot.iPlanNextRecipe', 'i'), ('vis_plan_hold', 'GVL_OperationsSnapshot.xPlanHold', 'b'), ('vis_plan_reason', 'GVL_OperationsSnapshot.iPlanReason', 'i'), ('vis_stock_result', 'GVL_OperationsSnapshot.iStockResult', 'i')]
pulse={"start":"xStart","stop":"xStop","reset":"xReset","pause":"xPause","resume":"xResume","ack":"xAckAlarm"}
faults={"valve_a":"xSimValveAFault","valve_b":"xSimValveBFault","motor":"xSimMotorFault","sensor":"xSimSensorFault","pump":"xSimPumpFault"}
def write_value(app,tag,v):
    app.set_prepared_value(tag,v); app.write_prepared_values()
def dispatch(app,cmd):
    action=cmd.get("action"); arg=cmd.get("value")
    if action in pulse:
        write_value(app,"GVL_Seiytron."+pulse[action],"TRUE")
    elif action=="recipe" and type(arg)==int and arg in (1,2,3):
        write_value(app,"GVL_Seiytron.iRecipeSelect",str(arg))
    elif action=="speed" and type(arg)==int and arg in (1,10):
        write_value(app,"GVL_Visualization.rTimeScale",str(float(arg)))
    elif action=="fault" and isinstance(arg,dict) and arg.get("equipment") in faults and type(arg.get("enabled"))==bool:
        write_value(app,"GVL_Seiytron."+faults[arg["equipment"]],"TRUE" if arg["enabled"] else "FALSE")
    elif action=="plan_lock" and type(arg)==int and 40<=arg<=12000 and arg%40==0:
        app.set_prepared_value("GVL_ProductionPlan.udiRequestedUnits",str(arg))
        app.set_prepared_value("GVL_ProductionPlan.xLockRequest","TRUE")
        app.write_prepared_values()
    elif action=="plan_unlock" and arg is None:
        write_value(app,"GVL_ProductionPlan.xUnlockRequest","TRUE")
    elif action=="restock" and isinstance(arg,dict) and set(arg)=={"raw_a_L","raw_b_L"} and all(type(arg[k]) in (int,float) and 0<=arg[k]<=2000 for k in arg):
        app.set_prepared_value("GVL_ProductionPlan.rRequestedRawA_L",str(float(arg["raw_a_L"])))
        app.set_prepared_value("GVL_ProductionPlan.rRequestedRawB_L",str(float(arg["raw_b_L"])))
        app.set_prepared_value("GVL_ProductionPlan.xStockSetRequest","TRUE")
        app.write_prepared_values()
    else: raise Exception("Disallowed command")
p=None; best_hb=None; web_hb=None; last_coherent_at=None; close_reason="NORMAL_END"; session=open(os.path.join(ipc,"session.txt")).read().strip(); last=None; sequence=0
try:
    p=projects.open(os.path.join(root,"SEIYTRON_Industrial_HMI_V3_Production_Final.project"))
    app=p.active_application
    try:
        out=os.path.join(root,"Source_Code_Production_Final")
        if not os.path.isdir(out): os.mkdir(out)
        files=[]
        for obj in app.get_children(True):
            name="".join(c if c.isalnum() or c in "_-" else "_" for c in obj.get_name())
            for prop,suffix in [("textual_declaration","declaration"),("textual_implementation","implementation")]:
                try:
                    code=str(getattr(obj,prop).text)
                    if not code.strip():continue
                    fn=name+"."+suffix+".st"
                    if os.path.exists(os.path.join(out,fn)):
                        with open(os.path.join(out,fn),"r") as rf: prior=rf.read()
                        if prior!=code:fn=name+"_"+str(obj.guid)+"."+suffix+".st"
                    destination=os.path.join(out,fn)
                    if not os.path.exists(destination):
                        with open(destination,"w") as wf:wf.write(code)
                    files.append({"name":obj.get_name(),"kind":suffix,"file":fn})
                except (AttributeError,TypeError):pass
                except Exception as ex:logline("Source export skipped "+name+" "+str(ex))
        vis=[o for o in app.get_children(False) if o.get_name()=="VISU_Main"][0]
        manifest={"project":p.path,"actual_text_files":files,"native_visual_elements":len(vis.visual_element_list)}
        atomic(os.path.join(out,"source_manifest.json"),manifest)
        logline("Actual native source exports: "+str(len(files))+"; native VISU_Main elements: "+str(manifest["native_visual_elements"]))
    except Exception as ex:logline("Source export limitation: "+str(ex))
    ds=[d for d in p.get_children(False) if hasattr(d,"get_simulation_mode")]
    assert len(ds)==1
    ds[0].set_simulation_mode(True)
    assert ds[0].get_simulation_mode()
    logline("Confirmed native IDE simulation; no external PLC target")
    with online.create_online_application(app) as a:
        a.login(OnlineChangeOption.Never,False)
        a.start()
        logline("Native simulator state: "+str(a.application_state))
        pending=os.path.join(ipc,"command.json")
        deadline=time.time()+7200
        while time.time()<deadline and not File.Exists(os.path.join(ipc,"stop.flag")):
            if File.Exists(pending):
                processing=os.path.join(ipc,"processing.json")
                if File.Exists(processing): File.Delete(processing)
                File.Move(pending,processing)
                request=None
                try:
                    with open(processing) as rf: request=json.load(rf)
                    if request.get("session")!=session or abs(time.time()-float(request["ts"]))>10:
                        raise Exception("Stale or wrong session")
                    if last_coherent_at is None or not 0<=time.time()-last_coherent_at<3:
                        raise Exception("No fresh coherent native observation; command rejected")
                    dispatch(a,request)
                    last={"id":request["id"],"ok":True,"action":request["action"]}
                    logline("Accepted PLC command "+request["action"]+" "+request["id"])
                except Exception as ex:
                    last={"id":request.get("id","unknown") if request else "unknown","ok":False,"error":str(ex)}
                finally: File.Delete(processing)
            if File.Exists(os.path.join(ipc,"pause_reader.flag")):
                if not File.Exists(os.path.join(ipc,"paused_ack.json")):
                    atomic(os.path.join(ipc,"paused_ack.json"),{"session":session,"last_heartbeat":best_hb,"ts":time.time()})
                system.delay(250)
                continue
            elif File.Exists(os.path.join(ipc,"paused_ack.json")):
                File.Delete(os.path.join(ipc,"paused_ack.json"))
            start_read=time.time()
            vals=a.read_values(tuple("GVL_OperationsSnapshot.sPacket%d"%i for i in range(1,8+1)))
            read_ms=int((time.time()-start_read)*1000)
            coherent=False;before=-1;after=-1;data={}
            try:
                if len(vals)!=8: raise ValueError("Packet count mismatch")
                numbers=[]
                for n,packed in enumerate(vals):
                    raw=str(packed).strip()
                    if raw.startswith("STRING#"):raw=raw[7:]
                    if len(raw)>=2 and raw[0] in (chr(39),chr(34)) and raw[-1]==raw[0]:raw=raw[1:-1]
                    split=raw.split("|")
                    group=tags[n*7:(n+1)*7]
                    if len(split)!=len(group)+1:raise ValueError("Packet field count mismatch")
                    numbers.append(int(split[0]))
                    data.update((tag[0],value(v,tag[2])) for tag,v in zip(group,split[1:]))
                before,after=numbers[0],numbers[-1]
                coherent=(all(n==before for n in numbers) and before==data["op_seq"] and before%2==0 and data["op_valid"] and 0<=read_ms<=800)
            except (ValueError,KeyError,TypeError):coherent=False
            if coherent and best_hb!=data["op_heartbeat"]:
                canonical=dict((k[3:],data[k]) for k in ['op_state', 'op_batch_id', 'op_recipe', 'op_heartbeat', 'op_sim_sec', 'op_batch_sec', 'op_filled_units', 'op_input_L', 'op_filled_L', 'op_reactor_L', 'op_holding_L', 'op_waste_L', 'op_mass_error_L', 'op_energy_kWh', 'op_temp_C', 'op_rpm', 'op_fault_active', 'op_fault_latched', 'op_recipe_locked', 'op_batch_complete', 'op_permit', 'op_ack'])
                canonical.update({"run_id":session,"captured_ms":int(time.time()*1000),"quality":"GOOD","source":"PLC_BRIDGE"})
                atomic(os.path.join(ipc,"operations_snapshot.json"),canonical)
                if last_coherent_at is not None and time.time()-last_coherent_at>3:
                    logline("Native observation gap seconds: "+str(round(time.time()-last_coherent_at,3))+"; heartbeat "+str(data["op_heartbeat"]))
                last_coherent_at=time.time()
                best_hb=data["op_heartbeat"]
            if not coherent:
                logline("Native latch sequence changed or latency exceeded; no canonical evidence published: "+str((before,after,read_ms)))
            if coherent and web_hb!=data["op_heartbeat"]:
                web_hb=data["op_heartbeat"]; sequence+=1
                web=dict((k,data[v]) for k,v in {'heartbeat': 'op_heartbeat', 'state': 'op_state', 'batch_id': 'op_batch_id', 'active_recipe': 'op_recipe', 'bottles': 'op_filled_units', 'reactor': 'op_reactor_L', 'holding': 'op_holding_L', 'temperature': 'op_temp_C', 'rpm': 'op_rpm', 'energy': 'op_energy_kWh', 'mass_error': 'op_mass_error_L', 'recipe_locked': 'op_recipe_locked', 'fault_active': 'op_fault_active', 'fault_latched': 'op_fault_latched', 'input': 'op_input_L', 'product': 'op_filled_L', 'waste': 'op_waste_L', 'cycle': 'op_batch_sec', 'sim_sec': 'op_sim_sec', 'permit': 'op_permit', 'batch_complete': 'op_batch_complete', 'alarm_ack': 'op_ack', 'raw_a': 'vis_raw_a', 'raw_b': 'vis_raw_b', 'valve_a': 'vis_valve_a', 'valve_b': 'vis_valve_b', 'pump': 'vis_pump', 'filling': 'vis_filling', 'cip': 'vis_cip', 'conveyor': 'vis_conveyor', 'completed_batches': 'vis_completed_batches', 'selected_recipe': 'vis_selected_recipe', 'speed': 'vis_speed', 'fault': 'vis_fault', 'heat': 'vis_heat', 'cool': 'vis_cool', 'throughput': 'vis_throughput', 'flow_a': 'vis_flow_a', 'flow_b': 'vis_flow_b', 'flow_transfer': 'vis_flow_transfer', 'flow_filling': 'vis_flow_filling', 'flow_valid': 'vis_flow_valid'}.items())
                web.update(dict((k,data["vis_"+k]) for k in ['plan_locked', 'plan_target_units', 'plan_completed_units', 'plan_remaining_units', 'plan_next_recipe', 'plan_hold', 'plan_reason', 'stock_result']))
                web["state_name"]={0:"IDLE",10:"PRECHECK",20:"CHARGE_A",30:"CHARGE_B",40:"HEATING",50:"MIXING",60:"HOLDING",70:"COOLING",80:"TRANSFER",90:"FILLING",100:"CLEANING",110:"COMPLETE",120:"PAUSED",900:"ABORTED",990:"FAULT"}.get(web["state"],"UNKNOWN")
                atomic(os.path.join(ipc,"snapshot.json"),{"source":"CODESYS IDE built-in simulator","session":session,"ts":canonical["captured_ms"]/1000.0,"sequence":sequence,"running":str(a.application_state),"values":web,"ack":last,"native_latch_sequence":before,"native_read_ms":read_ms,"coherent":canonical})
            system.delay(100 if coherent else 5)
        a.stop(); a.logout()
        logline("Simulator session ended normally")
except Exception:
    close_reason="NATIVE_READ_OR_SESSION_FAILURE"
    logline(traceback.format_exc())
finally:
    try:
        atomic(os.path.join(ipc,"bridge-exit.json"),{"session":session,"ts":time.time(),"reason":close_reason,"last_heartbeat":best_hb})
    except Exception:
        logline("Could not write exit marker; stale deadline remains enforced")
    try:
        if p: p.close()
    finally:log.close()





