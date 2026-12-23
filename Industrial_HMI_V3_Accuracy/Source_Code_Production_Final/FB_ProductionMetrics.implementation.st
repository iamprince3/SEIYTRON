IF xNew THEN
 stMetrics.rCycleSec:=0.0; stMetrics.rRunSec:=0.0; stMetrics.rDowntimeSec:=0.0;
 FOR j:=1 TO 11 DO aStageSec[j]:=0.0; END_FOR;
END_IF;
IF xTracking THEN
 stMetrics.rCycleSec:=stMetrics.rCycleSec+rDt;
 IF xActive THEN
  stMetrics.rRunSec:=stMetrics.rRunSec+rDt;
  i:=iState/10;
  IF (i>=1) AND (i<=10) THEN aStageSec[i]:=aStageSec[i]+rDt; END_IF;
 ELSIF xPaused THEN stMetrics.rDowntimeSec:=stMetrics.rDowntimeSec+rDt;
 END_IF;
END_IF;
stMetrics.rAvailabilityPct:=0.0; stMetrics.rActualUnitsPerHour:=0.0; stMetrics.rEnergyPerUnit_kWh:=0.0;
IF stMetrics.rCycleSec>0.0 THEN
 stMetrics.rAvailabilityPct:=100.0*stMetrics.rRunSec/stMetrics.rCycleSec;
 stMetrics.rActualUnitsPerHour:=UDINT_TO_REAL(udiUnits)*3600.0/stMetrics.rCycleSec;
END_IF;
IF udiUnits>0 THEN stMetrics.rEnergyPerUnit_kWh:=rEnergy/UDINT_TO_REAL(udiUnits); END_IF;
stMetrics.rNominalUnitsPerHour:=1800.0;
stMetrics.rShiftRatedUnits:=1800.0*LIMIT(1.0,rShiftHours,24.0);
stMetrics.rShiftProjectedUnits:=stMetrics.rActualUnitsPerHour*LIMIT(1.0,rShiftHours,24.0);
stMetrics.rLoss_L:=rWaste; stMetrics.rBottleneckSec:=0.0; stMetrics.iBottleneckState:=0;
FOR j:=1 TO 10 DO
 IF aStageSec[j]>stMetrics.rBottleneckSec THEN stMetrics.rBottleneckSec:=aStageSec[j]; stMetrics.iBottleneckState:=j*10; END_IF;
END_FOR;
