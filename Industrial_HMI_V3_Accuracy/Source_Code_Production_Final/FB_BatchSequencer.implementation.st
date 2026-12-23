xNewBatch:=FALSE; xDiscard:=FALSE;
IF xFault THEN eState:=E_BatchState.FAULT;
ELSIF xStop AND (eState<>E_BatchState.IDLE) AND (eState<>E_BatchState.COMPLETE) THEN eState:=E_BatchState.ABORTED;
ELSIF xReset AND ((eState=E_BatchState.FAULT) OR (eState=E_BatchState.ABORTED) OR (eState=E_BatchState.COMPLETE)) THEN
 xDiscard:=TRUE; eState:=E_BatchState.IDLE;
ELSIF xPause AND (eState>=E_BatchState.PRECHECK) AND (eState<=E_BatchState.CLEANING) THEN
 ePaused:=eState; rSavedStageSec:=rStageSec; eState:=E_BatchState.PAUSED;
ELSIF xResume AND (eState=E_BatchState.PAUSED) THEN
 eState:=ePaused; ePrev:=ePaused; rStageSec:=rSavedStageSec;
ELSE
 CASE eState OF
 E_BatchState.IDLE:
  IF xStart AND xRecipeValid THEN xNewBatch:=TRUE; eState:=E_BatchState.PRECHECK; END_IF;
 E_BatchState.PRECHECK: IF rStageSec>=1.0 THEN eState:=E_BatchState.CHARGE_A; END_IF;
 E_BatchState.CHARGE_A: IF rDosedA>=stRecipe.rMaterialA_L-0.00001 THEN eState:=E_BatchState.CHARGE_B; END_IF;
 E_BatchState.CHARGE_B: IF rDosedB>=stRecipe.rMaterialB_L-0.00001 THEN eState:=E_BatchState.HEATING; END_IF;
 E_BatchState.HEATING: IF (ABS(rTemp-stRecipe.rTargetTemp_C)<=0.5) AND (rRPM>=stRecipe.rAgitatorRPM-1.0) THEN eState:=E_BatchState.MIXING; END_IF;
 E_BatchState.MIXING: IF rStageSec>=5.0 THEN eState:=E_BatchState.HOLDING; END_IF;
 E_BatchState.HOLDING: IF rStageSec>=TIME_TO_REAL(stRecipe.tHoldTime)/1000.0 THEN eState:=E_BatchState.COOLING; END_IF;
 E_BatchState.COOLING: IF rTemp<=25.0 THEN eState:=E_BatchState.TRANSFER; END_IF;
 E_BatchState.TRANSFER: IF rReactor<=GVL_FillNumerics.rTransferEmpty_L THEN eState:=E_BatchState.FILLING; END_IF;
 E_BatchState.FILLING: IF rHolding<GVL_FillNumerics.rMinimumFill_L THEN eState:=E_BatchState.CLEANING; END_IF;
 E_BatchState.CLEANING: IF xCIPDone THEN eState:=E_BatchState.COMPLETE; END_IF;
 END_CASE;
END_IF;
IF eState<>ePrev THEN rStageSec:=0.0; ePrev:=eState; END_IF;
xActive:=(eState>=E_BatchState.PRECHECK) AND (eState<=E_BatchState.CLEANING);
IF xActive THEN rStageSec:=rStageSec+rDt; END_IF;
