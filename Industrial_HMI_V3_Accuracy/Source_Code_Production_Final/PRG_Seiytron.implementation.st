// Single cyclic controller. Only the local virtual plant is controlled.
IF NOT GVL_Recipes.xInitialized THEN
 GVL_Seiytron.aRecipes[1].sRecipeName:='DEMO 20 L'; GVL_Seiytron.aRecipes[1].rMaterialA_L:=12.0; GVL_Seiytron.aRecipes[1].rMaterialB_L:=8.0;
 GVL_Seiytron.aRecipes[1].rTargetTemp_C:=30.0; GVL_Seiytron.aRecipes[1].rAgitatorRPM:=200.0; GVL_Seiytron.aRecipes[1].tHoldTime:=T#5s; GVL_Seiytron.aRecipes[1].rContainer_L:=0.5;
 GVL_Seiytron.aRecipes[2].sRecipeName:='DEMO 40 L'; GVL_Seiytron.aRecipes[2].rMaterialA_L:=24.0; GVL_Seiytron.aRecipes[2].rMaterialB_L:=16.0;
 GVL_Seiytron.aRecipes[2].rTargetTemp_C:=32.0; GVL_Seiytron.aRecipes[2].rAgitatorRPM:=250.0; GVL_Seiytron.aRecipes[2].tHoldTime:=T#8s; GVL_Seiytron.aRecipes[2].rContainer_L:=0.5;
 GVL_Seiytron.aRecipes[3].sRecipeName:='DEMO 60 L'; GVL_Seiytron.aRecipes[3].rMaterialA_L:=36.0; GVL_Seiytron.aRecipes[3].rMaterialB_L:=24.0;
 GVL_Seiytron.aRecipes[3].rTargetTemp_C:=34.0; GVL_Seiytron.aRecipes[3].rAgitatorRPM:=300.0; GVL_Seiytron.aRecipes[3].tHoldTime:=T#10s; GVL_Seiytron.aRecipes[3].rContainer_L:=0.5;
 GVL_Recipes.xInitialized:=TRUE;
END_IF;
// Explicit time acceleration is a simulation-only feature; fixed task interval 100 ms.
rDt:=0.1*LIMIT(1.0,GVL_Visualization.rTimeScale,10.0);
GVL_Visualization.rSimClockSec:=GVL_Visualization.rSimClockSec+rDt;
GVL_Seiytron.udiHeartbeat:=GVL_Seiytron.udiHeartbeat+1;
xStart:=GVL_Seiytron.xStart; xStop:=GVL_Seiytron.xStop; xReset:=GVL_Seiytron.xReset;
xPause:=GVL_Seiytron.xPause; xResume:=GVL_Seiytron.xResume; xAck:=GVL_Seiytron.xAckAlarm;
GVL_Seiytron.xStart:=FALSE; GVL_Seiytron.xStop:=FALSE; GVL_Seiytron.xReset:=FALSE;
GVL_Seiytron.xPause:=FALSE; GVL_Seiytron.xResume:=FALSE; GVL_Seiytron.xAckAlarm:=FALSE;

// Academic inert-liquid supervisory target. Native PLC enforces the same guard for HMI and bridge START.
IF GVL_ProductionPlan.xUnlockRequest THEN
 GVL_ProductionPlan.xUnlockRequest:=FALSE;
 IF (fbSeq.eState=E_BatchState.IDLE) AND NOT fbRecipe.xLocked THEN
  GVL_ProductionPlan.xLocked:=FALSE; GVL_ProductionPlan.xHold:=FALSE;
  GVL_ProductionPlan.udiTargetUnits:=0; GVL_ProductionPlan.udiCompletedUnits:=0;
  GVL_ProductionPlan.udiRemainingUnits:=0; GVL_ProductionPlan.iNextRecipe:=0; GVL_ProductionPlan.iReason:=0;
 ELSE GVL_ProductionPlan.iReason:=1;
 END_IF;
END_IF;
IF GVL_ProductionPlan.xStockSetRequest THEN
 GVL_ProductionPlan.xStockSetRequest:=FALSE;
 IF (fbSeq.eState<>E_BatchState.IDLE) OR fbRecipe.xLocked OR GVL_ProductionPlan.xLocked THEN
  GVL_ProductionPlan.iStockResult:=1;
 ELSIF NOT ((GVL_ProductionPlan.rRequestedRawA_L>=0.0) AND (GVL_ProductionPlan.rRequestedRawA_L<=2000.0) AND (GVL_ProductionPlan.rRequestedRawB_L>=0.0) AND (GVL_ProductionPlan.rRequestedRawB_L<=2000.0)) THEN
  GVL_ProductionPlan.iStockResult:=2;
 ELSE
  GVL_Visualization.rRawA_L:=GVL_ProductionPlan.rRequestedRawA_L;
  GVL_Visualization.rRawB_L:=GVL_ProductionPlan.rRequestedRawB_L;
  GVL_ProductionPlan.iStockResult:=0;
 END_IF;
END_IF;
IF GVL_ProductionPlan.xLockRequest THEN
 GVL_ProductionPlan.xLockRequest:=FALSE;
 IF GVL_ProductionPlan.xLocked THEN GVL_ProductionPlan.iReason:=7;
 ELSIF (fbSeq.eState<>E_BatchState.IDLE) OR fbRecipe.xLocked THEN GVL_ProductionPlan.iReason:=1;
 ELSIF (GVL_ProductionPlan.udiRequestedUnits<UDINT#40) OR (GVL_ProductionPlan.udiRequestedUnits>UDINT#12000) OR ((GVL_ProductionPlan.udiRequestedUnits MOD UDINT#40)<>UDINT#0) THEN GVL_ProductionPlan.iReason:=2;
 ELSIF (GVL_Visualization.rRawA_L<UDINT_TO_REAL(GVL_ProductionPlan.udiRequestedUnits)*0.3) OR (GVL_Visualization.rRawB_L<UDINT_TO_REAL(GVL_ProductionPlan.udiRequestedUnits)*0.2) THEN GVL_ProductionPlan.iReason:=3;
 ELSE
  GVL_ProductionPlan.xLocked:=TRUE; GVL_ProductionPlan.udiTargetUnits:=GVL_ProductionPlan.udiRequestedUnits;
  GVL_ProductionPlan.udiCompletedUnits:=0; GVL_ProductionPlan.xHold:=FALSE; GVL_ProductionPlan.iReason:=0;
 END_IF;
END_IF;
IF GVL_ProductionPlan.xLocked THEN
 IF GVL_ProductionPlan.udiCompletedUnits<=GVL_ProductionPlan.udiTargetUnits THEN
  GVL_ProductionPlan.udiRemainingUnits:=GVL_ProductionPlan.udiTargetUnits-GVL_ProductionPlan.udiCompletedUnits;
 ELSE GVL_ProductionPlan.udiRemainingUnits:=0; GVL_ProductionPlan.xHold:=TRUE; GVL_ProductionPlan.iReason:=6;
 END_IF;
 IF GVL_ProductionPlan.udiRemainingUnits>=UDINT#120 THEN GVL_ProductionPlan.iNextRecipe:=3;
 ELSIF GVL_ProductionPlan.udiRemainingUnits>=UDINT#80 THEN GVL_ProductionPlan.iNextRecipe:=2;
 ELSIF GVL_ProductionPlan.udiRemainingUnits>=UDINT#40 THEN GVL_ProductionPlan.iNextRecipe:=1;
 ELSE GVL_ProductionPlan.iNextRecipe:=0;
 END_IF;
 IF (fbSeq.eState=E_BatchState.IDLE) AND NOT fbRecipe.xLocked THEN
  IF NOT GVL_ProductionPlan.xHold AND (GVL_ProductionPlan.iNextRecipe>0) THEN GVL_Seiytron.iRecipeSelect:=GVL_ProductionPlan.iNextRecipe; END_IF;
  IF xStart THEN
   IF GVL_ProductionPlan.xHold THEN xStart:=FALSE; GVL_ProductionPlan.iReason:=6;
   ELSIF GVL_ProductionPlan.iNextRecipe=0 THEN xStart:=FALSE; GVL_ProductionPlan.iReason:=5;
   ELSIF GVL_Seiytron.iRecipeSelect<>GVL_ProductionPlan.iNextRecipe THEN xStart:=FALSE; GVL_ProductionPlan.iReason:=4;
   ELSIF (GVL_Visualization.rRawA_L<INT_TO_REAL(GVL_ProductionPlan.iNextRecipe)*12.0) OR (GVL_Visualization.rRawB_L<INT_TO_REAL(GVL_ProductionPlan.iNextRecipe)*8.0) THEN xStart:=FALSE; GVL_ProductionPlan.iReason:=3;
   ELSE GVL_ProductionPlan.iReason:=0;
   END_IF;
  END_IF;
 END_IF;
END_IF;

IF (GVL_Seiytron.iRecipeSelect>=1) AND (GVL_Seiytron.iRecipeSelect<=3) THEN stCandidate:=GVL_Seiytron.aRecipes[GVL_Seiytron.iRecipeSelect]; END_IF;
fbRecipe(iSelection:=GVL_Seiytron.iRecipeSelect,xLock:=xStart AND (fbSeq.eState=E_BatchState.IDLE) AND NOT xStop AND NOT xReset,xRelease:=xReset AND ((fbSeq.eState=E_BatchState.IDLE) OR (fbSeq.eState=E_BatchState.FAULT) OR (fbSeq.eState=E_BatchState.ABORTED) OR (fbSeq.eState=E_BatchState.COMPLETE)),stCandidate:=stCandidate);
GVL_Recipes.xValid:=fbRecipe.xValid; GVL_Recipes.xLocked:=fbRecipe.xLocked; GVL_Recipes.iActiveID:=fbRecipe.iActive;
GVL_Seiytron.stActiveRecipe:=fbRecipe.stRecipe;
dwActive:=DWORD#0;
IF GVL_Seiytron.xSimValveAFault THEN dwActive:=dwActive OR DWORD#1; END_IF;
IF GVL_Seiytron.xSimValveBFault THEN dwActive:=dwActive OR DWORD#2; END_IF;
IF GVL_Seiytron.xSimMotorFault THEN dwActive:=dwActive OR DWORD#4; END_IF;
IF GVL_Seiytron.xSimSensorFault THEN dwActive:=dwActive OR DWORD#8; END_IF;
IF GVL_Seiytron.xSimPumpFault THEN dwActive:=dwActive OR DWORD#16; END_IF;
GVL_Diagnostics.xInvalidRecipe:=NOT fbRecipe.xValid;
IF xStart AND (fbSeq.eState=E_BatchState.IDLE) AND NOT fbRecipe.xValid THEN dwActive:=dwActive OR DWORD#32; END_IF;
IF fbPlant.rTemp_C>70.0 THEN dwActive:=dwActive OR DWORD#64; END_IF;
IF ABS(fbPlant.rMassError_L)>0.05 THEN dwActive:=dwActive OR DWORD#128; END_IF;
IF (fbSeq.eState=E_BatchState.IDLE) AND xStart AND ((stCandidate.rMaterialA_L>GVL_Visualization.rRawA_L) OR (stCandidate.rMaterialB_L>GVL_Visualization.rRawB_L)) THEN dwActive:=dwActive OR DWORD#256; END_IF;
fbFault(dwActive:=dwActive,xAck:=xAck,xReset:=xReset);
GVL_Diagnostics.dwActive:=dwActive; GVL_Diagnostics.dwLatched:=fbFault.dwLatched; GVL_Diagnostics.xAcknowledged:=fbFault.xAcknowledged;
fbSeq(xStart:=xStart AND NOT xReset,xStop:=xStop,xReset:=xReset,xPause:=xPause,xResume:=xResume,xFault:=fbFault.xFault,
 xRecipeValid:=fbRecipe.xValid AND fbRecipe.xLocked,rDt:=rDt,stRecipe:=fbRecipe.stRecipe,
 rDosedA:=fbPlant.rDosedA_L,rDosedB:=fbPlant.rDosedB_L,rReactor:=fbPlant.rReactor_L,rHolding:=fbPlant.rHolding_L,rTemp:=fbPlant.rTemp_C,rRPM:=fbAgitator.rRPM,xCIPDone:=fbCIP.xComplete);
IF fbSeq.xNewBatch THEN
 GVL_Seiytron.udiBatchID:=GVL_Seiytron.udiBatchID+1; rStartSec:=GVL_Visualization.rSimClockSec;
 xTracking:=TRUE; rLastDosedA:=0.0; rLastDosedB:=0.0;
END_IF;
fbPermit(xFault:=fbFault.xFault,xStop:=xStop,xPaused:=NOT fbSeq.xActive,xRecipeLocked:=fbRecipe.xLocked);
GVL_Seiytron.xPermit:=fbPermit.xPermit; GVL_Seiytron.xRunning:=fbSeq.xActive; GVL_Seiytron.xFault:=fbFault.xFault;
GVL_Seiytron.eState:=fbSeq.eState; GVL_Seiytron.xBatchComplete:=fbSeq.eState=E_BatchState.COMPLETE;
GVL_Visualization.iState:=TO_INT(fbSeq.eState);
GVL_Visualization.sState:=TO_STRING(fbSeq.eState);
GVL_Visualization.rStageSec:=fbSeq.rStageSec;
GVL_Visualization.eMode:=E_OperatingMode.STOPPED;
IF fbSeq.xActive THEN GVL_Visualization.eMode:=E_OperatingMode.AUTO; END_IF;
IF fbSeq.eState=E_BatchState.PAUSED THEN GVL_Visualization.eMode:=E_OperatingMode.PAUSED; END_IF;
IF fbFault.xFault THEN GVL_Visualization.eMode:=E_OperatingMode.FAULTED; END_IF;
GVL_Seiytron.xInletValveA:=fbPermit.xPermit AND (fbSeq.eState=E_BatchState.CHARGE_A);
GVL_Seiytron.xInletValveB:=fbPermit.xPermit AND (fbSeq.eState=E_BatchState.CHARGE_B);
GVL_Seiytron.xAgitatorCmd:=fbPermit.xPermit AND (fbSeq.eState>=E_BatchState.HEATING) AND (fbSeq.eState<=E_BatchState.COOLING);
GVL_Seiytron.xTransferCmd:=fbPermit.xPermit AND (fbSeq.eState=E_BatchState.TRANSFER);
GVL_Seiytron.xFillingCmd:=fbPermit.xPermit AND (fbSeq.eState=E_BatchState.FILLING);
GVL_Seiytron.rAgitatorSP:=fbRecipe.stRecipe.rAgitatorRPM;
fbA(xCmd:=GVL_Seiytron.xInletValveA,xFaultIn:=GVL_Seiytron.xSimValveAFault,rDt:=rDt);
fbB(xCmd:=GVL_Seiytron.xInletValveB,xFaultIn:=GVL_Seiytron.xSimValveBFault,rDt:=rDt);
fbPump(xCmd:=GVL_Seiytron.xTransferCmd,xFaultIn:=GVL_Seiytron.xSimPumpFault,rDt:=rDt,rSource_L:=fbPlant.rReactor_L,rDest_L:=fbPlant.rHolding_L);
fbAgitator(xCmd:=GVL_Seiytron.xAgitatorCmd,xFaultIn:=GVL_Seiytron.xSimMotorFault,rDt:=rDt,rSP:=GVL_Seiytron.rAgitatorSP,rVolume_L:=fbPlant.rReactor_L);
fbPID(xEnable:=GVL_Seiytron.xAgitatorCmd AND NOT GVL_Seiytron.xSimSensorFault,rSP:=fbRecipe.stRecipe.rTargetTemp_C,rPV:=fbPlant.rTemp_C,rDt:=rDt);
GVL_Seiytron.rHeatingCmd:=fbPID.rHeating; GVL_Seiytron.rCoolingCmd:=fbPID.rCooling;
IF fbSeq.eState=E_BatchState.COOLING THEN GVL_Seiytron.rHeatingCmd:=0.0; GVL_Seiytron.rCoolingCmd:=100.0; END_IF;
IF NOT fbPermit.xPermit THEN GVL_Seiytron.rHeatingCmd:=0.0; GVL_Seiytron.rCoolingCmd:=0.0; END_IF;
fbCIP(xEnable:=fbPermit.xPermit AND (fbSeq.eState=E_BatchState.CLEANING),xReset:=fbSeq.xNewBatch,rDt:=rDt);
fbPlant(rDtSec:=rDt,xValveA:=fbA.stStatus.xFeedback,xValveB:=fbB.stStatus.xFeedback,xTransfer:=fbPump.stStatus.xFeedback,
 xFill:=GVL_Seiytron.xFillingCmd,rHeatPct:=GVL_Seiytron.rHeatingCmd,rCoolPct:=GVL_Seiytron.rCoolingCmd,rLimitA_L:=fbRecipe.stRecipe.rMaterialA_L,rLimitB_L:=fbRecipe.stRecipe.rMaterialB_L,
 rAgitatorRPM:=fbAgitator.rRPM,xCIP:=fbCIP.xActive,xNewBatch:=fbSeq.xNewBatch,xDiscard:=fbSeq.xDiscard);
GVL_Visualization.rRawA_L:=MAX(0.0,GVL_Visualization.rRawA_L-MAX(0.0,fbPlant.rDosedA_L-rLastDosedA));
GVL_Visualization.rRawB_L:=MAX(0.0,GVL_Visualization.rRawB_L-MAX(0.0,fbPlant.rDosedB_L-rLastDosedB));
rLastDosedA:=fbPlant.rDosedA_L; rLastDosedB:=fbPlant.rDosedB_L;
GVL_Seiytron.rReactorVolume_L:=fbPlant.rReactor_L; GVL_Seiytron.rHoldingVolume_L:=fbPlant.rHolding_L;
GVL_Seiytron.rTemperature_C:=fbPlant.rTemp_C; GVL_Seiytron.rAgitatorRPM:=fbAgitator.rRPM;
GVL_Seiytron.udiFilledUnits:=fbPlant.udiFilled; GVL_Seiytron.rTotalInput_L:=fbPlant.rTotalIn_L;
GVL_Seiytron.rTotalFilled_L:=fbPlant.rTotalFilled_L; GVL_Seiytron.rEnergy_kWh:=fbPlant.rEnergy_kWh; GVL_Seiytron.rMassError_L:=fbPlant.rMassError_L;
GVL_Visualization.rDosedA_L:=fbPlant.rDosedA_L; GVL_Visualization.rDosedB_L:=fbPlant.rDosedB_L; GVL_Visualization.rWaste_L:=fbPlant.rWaste_L;
GVL_Visualization.stValveA:=fbA.stStatus; GVL_Visualization.stValveB:=fbB.stStatus; GVL_Visualization.stPump:=fbPump.stStatus; GVL_Visualization.stAgitator:=fbAgitator.stStatus;
GVL_Visualization.xValveAFeedback:=fbA.stStatus.xFeedback; GVL_Visualization.xValveBFeedback:=fbB.stStatus.xFeedback; GVL_Visualization.xPumpFeedback:=fbPump.stStatus.xFeedback;
GVL_Visualization.xCIP:=fbCIP.xActive; GVL_Visualization.xConveyor:=GVL_Seiytron.xFillingCmd; GVL_Visualization.xFillingFeedback:=GVL_Seiytron.xFillingCmd AND fbPlant.rHolding_L>=GVL_FillNumerics.rMinimumFill_L;
xFinal:=xTracking AND (fbSeq.eState=E_BatchState.COMPLETE OR fbSeq.eState=E_BatchState.FAULT OR fbSeq.eState=E_BatchState.ABORTED);
fbMetrics(xNew:=fbSeq.xNewBatch,xActive:=fbSeq.xActive,xPaused:=fbSeq.eState=E_BatchState.PAUSED,xTracking:=xTracking,rDt:=rDt,iState:=GVL_Visualization.iState,
 rEnergy:=fbPlant.rEnergy_kWh,rWaste:=fbPlant.rWaste_L,rShiftHours:=GVL_Visualization.rShiftHours,udiUnits:=fbPlant.udiFilled);
GVL_Visualization.stProduction:=fbMetrics.stMetrics; GVL_Visualization.rBatchSec:=fbMetrics.stMetrics.rCycleSec;
fbDev(xNew:=fbSeq.xNewBatch,xComplete:=xFinal AND (fbSeq.eState=E_BatchState.COMPLETE),iState:=GVL_Visualization.iState,iRecipe:=fbRecipe.iActive,rTemp:=fbPlant.rTemp_C,rSP:=fbRecipe.stRecipe.rTargetTemp_C,rMassError:=fbPlant.rMassError_L);
GVL_Diagnostics.xMassDeviation:=fbDev.xMassDeviation; GVL_Diagnostics.xTempDeviation:=fbDev.xTempDeviation;
GVL_Diagnostics.rGoldenTempDelta:=fbDev.rGoldenDelta; GVL_Diagnostics.xGoldenAvailable:=fbDev.xGoldenAvailable;
IF xFinal THEN

 IF GVL_ProductionPlan.xLocked THEN
  IF (fbSeq.eState=E_BatchState.COMPLETE) AND (fbFault.dwLatched=DWORD#0) AND (fbRecipe.iActive=GVL_ProductionPlan.iNextRecipe)
   AND (fbPlant.udiFilled=INT_TO_UDINT(fbRecipe.iActive)*UDINT#40)
   AND (fbPlant.udiFilled<=GVL_ProductionPlan.udiRemainingUnits)
   AND (ABS(fbPlant.rTotalIn_L-INT_TO_REAL(fbRecipe.iActive)*20.0)<=0.001)
   AND (ABS(fbPlant.rTotalFilled_L-INT_TO_REAL(fbRecipe.iActive)*20.0)<=0.001)
   AND (ABS(fbPlant.rMassError_L)<=0.001) AND (fbPlant.rWaste_L<=0.001)
   AND (fbPlant.rReactor_L<=0.001) AND (fbPlant.rHolding_L<=0.001) THEN
    GVL_ProductionPlan.udiCompletedUnits:=GVL_ProductionPlan.udiCompletedUnits+fbPlant.udiFilled;
    GVL_ProductionPlan.udiRemainingUnits:=GVL_ProductionPlan.udiTargetUnits-GVL_ProductionPlan.udiCompletedUnits;
   ELSE GVL_ProductionPlan.xHold:=TRUE; GVL_ProductionPlan.iReason:=6;
  END_IF;
 END_IF;
 stRecord.udiBatchID:=GVL_Seiytron.udiBatchID; stRecord.iRecipeID:=fbRecipe.iActive; stRecord.rStartSimSec:=rStartSec; stRecord.rEndSimSec:=GVL_Visualization.rSimClockSec;
 stRecord.rInput_L:=fbPlant.rTotalIn_L; stRecord.rFilled_L:=fbPlant.rTotalFilled_L; stRecord.rWaste_L:=fbPlant.rWaste_L; stRecord.rMaxTemp_C:=fbDev.rMaxTemp;
 stRecord.rEnergy_kWh:=fbPlant.rEnergy_kWh; stRecord.rMassError_L:=fbPlant.rMassError_L; stRecord.udiContainers:=fbPlant.udiFilled;
 stRecord.dwFaultMask:=fbFault.dwLatched; stRecord.xCompleted:=fbSeq.eState=E_BatchState.COMPLETE;
 IF stRecord.xCompleted THEN GVL_Seiytron.udiBatchCount:=GVL_Seiytron.udiBatchCount+1; END_IF;
 GVL_Visualization.udiTotalContainers:=GVL_Visualization.udiTotalContainers+fbPlant.udiFilled;
 xTracking:=FALSE;
END_IF;
fbRecorder(xStore:=xFinal,stRecord:=stRecord);
GVL_Visualization.aRecords:=fbRecorder.aRecords; GVL_Visualization.iRecordCount:=fbRecorder.iRecordCount;
// Templates remain in the project, but MainTask calls only PRG_Seiytron.
eLastState:=fbSeq.eState;


// Bridge aggregate SEIYTRON fault to Master Template native alarm tag.
GVL_Line.xFault:=GVL_Seiytron.xFault;
GVL_Line.xAckAlarm:=xAck;
GVL_Line.iState:=GVL_Visualization.iState;

GVL_Visualization.xResetInhibited:=fbFault.xFault AND (dwActive<>DWORD#0);
GVL_Recipes.sStatus:='READY'; IF fbRecipe.xLocked THEN GVL_Recipes.sStatus:='LOCKED'; ELSIF NOT fbRecipe.xValid THEN GVL_Recipes.sStatus:='INVALID'; END_IF;
GVL_Diagnostics.sStatus:='NORMAL'; IF fbFault.xFault THEN GVL_Diagnostics.sStatus:='FAULT LATCHED'; ELSIF fbDev.xTempDeviation THEN GVL_Diagnostics.sStatus:='TEMPERATURE DEVIATION'; END_IF;

// Native HMI chart: one actual process sample every 5 MainTask scans (~0.5 s wall time).
uiHmiTick:=uiHmiTick+1; IF uiHmiTick>=5 THEN
 uiHmiTick:=0;
 FOR iHmiGraphIndex:=1 TO 23 DO
  GVL_Visualization.aHmiTemp[iHmiGraphIndex]:=GVL_Visualization.aHmiTemp[iHmiGraphIndex+1];
  GVL_Visualization.aHmiVolume[iHmiGraphIndex]:=GVL_Visualization.aHmiVolume[iHmiGraphIndex+1];
 END_FOR;
 GVL_Visualization.aHmiTemp[24]:=REAL_TO_INT(LIMIT(0.0,GVL_Seiytron.rTemperature_C,70.0)*100.0/70.0);
 GVL_Visualization.aHmiVolume[24]:=REAL_TO_INT(LIMIT(0.0,GVL_Seiytron.rReactorVolume_L,60.0)*100.0/60.0);
 GVL_Visualization.iHmiSamples:=MIN(24,GVL_Visualization.iHmiSamples+1);
END_IF;

// Call *after* existing PRG_Seiytron in the same verified cyclic task.
// Native task in original project: 100 ms; every 5 scans nominally 1.2 s.
uiOpsScans := uiOpsScans + 1;
IF (uiOpsScans >= 12) OR NOT GVL_OperationsSnapshot.xValid THEN
    uiOpsScans := 0;
    // odd sequence = update in progress; even = completed snapshot.
    GVL_OperationsSnapshot.udiSeq := GVL_OperationsSnapshot.udiSeq + UDINT#1;
    GVL_OperationsSnapshot.xValid := FALSE;
    GVL_OperationsSnapshot.iState := GVL_Visualization.iState;
    GVL_OperationsSnapshot.udiBatchID := GVL_Seiytron.udiBatchID;
    GVL_OperationsSnapshot.iRecipeID := GVL_Recipes.iActiveID;
    GVL_OperationsSnapshot.udiSourceHeartbeat := GVL_Seiytron.udiHeartbeat;
    GVL_OperationsSnapshot.rSimClockSec := GVL_Visualization.rSimClockSec;
    GVL_OperationsSnapshot.rBatchSec := GVL_Visualization.rBatchSec;
    GVL_OperationsSnapshot.udiFilledUnits := GVL_Seiytron.udiFilledUnits;
    GVL_OperationsSnapshot.rInput_L := GVL_Seiytron.rTotalInput_L;
    GVL_OperationsSnapshot.rFilled_L := GVL_Seiytron.rTotalFilled_L;
    GVL_OperationsSnapshot.rReactor_L := GVL_Seiytron.rReactorVolume_L;
    GVL_OperationsSnapshot.rHolding_L := GVL_Seiytron.rHoldingVolume_L;
    GVL_OperationsSnapshot.rWaste_L := GVL_Visualization.rWaste_L;
    GVL_OperationsSnapshot.rMassError_L := GVL_Seiytron.rMassError_L;
    GVL_OperationsSnapshot.rEnergy_kWh := GVL_Seiytron.rEnergy_kWh;
    GVL_OperationsSnapshot.rTemperature_C := GVL_Seiytron.rTemperature_C;
    GVL_OperationsSnapshot.rAgitatorRPM := GVL_Seiytron.rAgitatorRPM;
    GVL_OperationsSnapshot.dwActive := GVL_Diagnostics.dwActive;
    GVL_OperationsSnapshot.dwLatched := GVL_Diagnostics.dwLatched;
    GVL_OperationsSnapshot.xRecipeLocked := GVL_Recipes.xLocked;
    GVL_OperationsSnapshot.xBatchComplete := GVL_Seiytron.xBatchComplete;
    GVL_OperationsSnapshot.xPermit := GVL_Seiytron.xPermit;
    GVL_OperationsSnapshot.xAck := GVL_Diagnostics.xAcknowledged;
    GVL_OperationsSnapshot.rRawA_L := GVL_Visualization.rRawA_L;
GVL_OperationsSnapshot.rRawB_L := GVL_Visualization.rRawB_L;
GVL_OperationsSnapshot.xValveA := GVL_Visualization.xValveAFeedback;
GVL_OperationsSnapshot.xValveB := GVL_Visualization.xValveBFeedback;
GVL_OperationsSnapshot.xPump := GVL_Visualization.xPumpFeedback;
GVL_OperationsSnapshot.xFilling := GVL_Visualization.xFillingFeedback;
GVL_OperationsSnapshot.xCIP := GVL_Visualization.xCIP;
GVL_OperationsSnapshot.xConveyor := GVL_Visualization.xConveyor;
GVL_OperationsSnapshot.udiCompleted := GVL_Seiytron.udiBatchCount;
GVL_OperationsSnapshot.iSelected := GVL_Seiytron.iRecipeSelect;
GVL_OperationsSnapshot.rSpeed := GVL_Visualization.rTimeScale;
GVL_OperationsSnapshot.xFault := GVL_Seiytron.xFault;
GVL_OperationsSnapshot.rHeat := GVL_Seiytron.rHeatingCmd;
GVL_OperationsSnapshot.rCool := GVL_Seiytron.rCoolingCmd;
GVL_OperationsSnapshot.rThroughput := GVL_Visualization.stProduction.rActualUnitsPerHour;

 rOpsElapsed := GVL_OperationsSnapshot.rSimClockSec-rOpsPreviousSim;
 GVL_OperationsSnapshot.xFlowValid := xOpsPreviousValid AND (udiOpsPreviousBatch=GVL_OperationsSnapshot.udiBatchID) AND (rOpsElapsed>0.0) AND (rOpsElapsed<=60.0);
 GVL_OperationsSnapshot.rFlowA_LMin := 0.0; GVL_OperationsSnapshot.rFlowB_LMin := 0.0;
 GVL_OperationsSnapshot.rFlowTransfer_LMin := 0.0; GVL_OperationsSnapshot.rFlowFilling_LMin := 0.0;
 IF GVL_OperationsSnapshot.xFlowValid THEN
    IF (GVL_OperationsSnapshot.iState>=20) AND (GVL_OperationsSnapshot.iState<=40) THEN
      GVL_OperationsSnapshot.rFlowA_LMin := 60.0*MAX(0.0,rOpsPreviousRawA-GVL_OperationsSnapshot.rRawA_L)/rOpsElapsed;
      GVL_OperationsSnapshot.rFlowB_LMin := 60.0*MAX(0.0,rOpsPreviousRawB-GVL_OperationsSnapshot.rRawB_L)/rOpsElapsed;
    END_IF;
    IF GVL_OperationsSnapshot.xPump THEN
      GVL_OperationsSnapshot.rFlowTransfer_LMin := 60.0*MAX(0.0,rOpsPreviousReactor-GVL_OperationsSnapshot.rReactor_L)/rOpsElapsed;
    END_IF;
    GVL_OperationsSnapshot.rFlowFilling_LMin := 60.0*MAX(0.0,GVL_OperationsSnapshot.rFilled_L-rOpsPreviousFilled)/rOpsElapsed;
 END_IF;
 rOpsPreviousSim := GVL_OperationsSnapshot.rSimClockSec;
 rOpsPreviousRawA := GVL_OperationsSnapshot.rRawA_L; rOpsPreviousRawB := GVL_OperationsSnapshot.rRawB_L;
 rOpsPreviousReactor := GVL_OperationsSnapshot.rReactor_L; rOpsPreviousFilled := GVL_OperationsSnapshot.rFilled_L;
 udiOpsPreviousBatch := GVL_OperationsSnapshot.udiBatchID; xOpsPreviousValid := TRUE;

GVL_OperationsSnapshot.xPlanLocked := GVL_ProductionPlan.xLocked;
GVL_OperationsSnapshot.udiPlanTarget := GVL_ProductionPlan.udiTargetUnits;
GVL_OperationsSnapshot.udiPlanCompleted := GVL_ProductionPlan.udiCompletedUnits;
GVL_OperationsSnapshot.udiPlanRemaining := GVL_ProductionPlan.udiRemainingUnits;
GVL_OperationsSnapshot.iPlanNextRecipe := GVL_ProductionPlan.iNextRecipe;
GVL_OperationsSnapshot.xPlanHold := GVL_ProductionPlan.xHold;
GVL_OperationsSnapshot.iPlanReason := GVL_ProductionPlan.iReason;
GVL_OperationsSnapshot.iStockResult := GVL_ProductionPlan.iStockResult;
GVL_OperationsSnapshot.xValid := TRUE;
    GVL_OperationsSnapshot.udiSeq := GVL_OperationsSnapshot.udiSeq + UDINT#1;
// Native packed observation groups; each packet starts with one matching even latch sequence.
// Each group is built into scratch and published as a whole. No control changes.
sOpsPacketScratch := UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq);
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',INT_TO_STRING(GVL_OperationsSnapshot.iState)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',UDINT_TO_STRING(GVL_OperationsSnapshot.udiBatchID)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',INT_TO_STRING(GVL_OperationsSnapshot.iRecipeID)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',UDINT_TO_STRING(GVL_OperationsSnapshot.udiSourceHeartbeat)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rSimClockSec)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rBatchSec)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',UDINT_TO_STRING(GVL_OperationsSnapshot.udiFilledUnits)));
GVL_OperationsSnapshot.sPacket1 := sOpsPacketScratch;
sOpsPacketScratch := UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq);
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rInput_L)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rFilled_L)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rReactor_L)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rHolding_L)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rWaste_L)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rMassError_L)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rEnergy_kWh)));
GVL_OperationsSnapshot.sPacket2 := sOpsPacketScratch;
sOpsPacketScratch := UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq);
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rTemperature_C)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rAgitatorRPM)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',DWORD_TO_STRING(GVL_OperationsSnapshot.dwActive)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',DWORD_TO_STRING(GVL_OperationsSnapshot.dwLatched)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xRecipeLocked)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xBatchComplete)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xPermit)));
GVL_OperationsSnapshot.sPacket3 := sOpsPacketScratch;
sOpsPacketScratch := UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq);
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xAck)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xValid)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rRawA_L)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rRawB_L)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xValveA)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xValveB)));
GVL_OperationsSnapshot.sPacket4 := sOpsPacketScratch;
sOpsPacketScratch := UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq);
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xPump)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xFilling)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xCIP)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xConveyor)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',UDINT_TO_STRING(GVL_OperationsSnapshot.udiCompleted)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',INT_TO_STRING(GVL_OperationsSnapshot.iSelected)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rSpeed)));
GVL_OperationsSnapshot.sPacket5 := sOpsPacketScratch;
sOpsPacketScratch := UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq);
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xFault)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rHeat)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rCool)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rThroughput)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rFlowA_LMin)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rFlowB_LMin)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rFlowTransfer_LMin)));
GVL_OperationsSnapshot.sPacket6 := sOpsPacketScratch;
sOpsPacketScratch := UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq);
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',REAL_TO_STRING(GVL_OperationsSnapshot.rFlowFilling_LMin)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xFlowValid)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xPlanLocked)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',UDINT_TO_STRING(GVL_OperationsSnapshot.udiPlanTarget)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',UDINT_TO_STRING(GVL_OperationsSnapshot.udiPlanCompleted)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',UDINT_TO_STRING(GVL_OperationsSnapshot.udiPlanRemaining)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',INT_TO_STRING(GVL_OperationsSnapshot.iPlanNextRecipe)));
GVL_OperationsSnapshot.sPacket7 := sOpsPacketScratch;
sOpsPacketScratch := UDINT_TO_STRING(GVL_OperationsSnapshot.udiSeq);
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',BOOL_TO_STRING(GVL_OperationsSnapshot.xPlanHold)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',INT_TO_STRING(GVL_OperationsSnapshot.iPlanReason)));
sOpsPacketScratch := CONCAT(sOpsPacketScratch,CONCAT('|',INT_TO_STRING(GVL_OperationsSnapshot.iStockResult)));
GVL_OperationsSnapshot.sPacket8 := sOpsPacketScratch;
END_IF;
