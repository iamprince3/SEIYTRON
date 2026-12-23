rDt := LIMIT(0.0,rDtSec,1.0);
IF xNewBatch THEN
 rReactor_L:=0.0; rHolding_L:=0.0; rTemp_C:=22.0; rTotalIn_L:=0.0;
 rTotalFilled_L:=0.0; rDosedA_L:=0.0; rDosedB_L:=0.0; rWaste_L:=0.0; rEnergy_kWh:=0.0;
END_IF;
IF xDiscard THEN
 rWaste_L := rWaste_L+rReactor_L+rHolding_L; rReactor_L:=0.0; rHolding_L:=0.0;
END_IF;
rOldVolume := rReactor_L; rFreeSpace := MAX(0.0,800.0-rReactor_L);
rAddA:=0.0; rAddB:=0.0; rTransfer_L:=0.0;
IF xValveA THEN rAddA:=MIN(MIN(4.0*rDt,rFreeSpace),MAX(0.0,rLimitA_L-rDosedA_L)); END_IF;
rFreeSpace:=rFreeSpace-rAddA;
IF xValveB THEN rAddB:=MIN(MIN(4.0*rDt,rFreeSpace),MAX(0.0,rLimitB_L-rDosedB_L)); END_IF;
rReactor_L:=rReactor_L+rAddA+rAddB; rDosedA_L:=rDosedA_L+rAddA; rDosedB_L:=rDosedB_L+rAddB;
rTotalIn_L:=rDosedA_L+rDosedB_L;
rHeatKW:=0.0; rCoolKW:=0.0;
IF rReactor_L > 0.001 THEN
 rTemp_C:=(rOldVolume*rTemp_C+(rAddA+rAddB)*22.0)/rReactor_L;
 IF rReactor_L>=5.0 THEN
  rHeatKW:=50.0*LIMIT(0.0,rHeatPct,100.0)/100.0;
  rCoolKW:=70.0*LIMIT(0.0,rCoolPct,100.0)/100.0;
  rHeatLossKW:=0.18*(rTemp_C-22.0);
  rTemp_C:=MAX(22.0,rTemp_C+(rHeatKW-rCoolKW-rHeatLossKW)*rDt/(rReactor_L*4.18));
 END_IF;
ELSE rTemp_C:=22.0;
END_IF;
IF xTransfer THEN
 rTransfer_L:=MIN(MIN(5.0*rDt,rReactor_L),MAX(0.0,1000.0-rHolding_L));
 rReactor_L:=rReactor_L-rTransfer_L; rHolding_L:=rHolding_L+rTransfer_L;
END_IF;
fbFill(xEnable:=xFill,xReset:=xNewBatch,rDt:=rDt,rAvailable_L:=rHolding_L);
rHolding_L:=MAX(0.0,rHolding_L-fbFill.rDispensed_L);
rTotalFilled_L:=rTotalFilled_L+fbFill.rDispensed_L; udiFilled:=fbFill.udiCount;
// Residual product is accounted as waste at cleaning; CIP water is not modelled.
IF xCIP AND (rHolding_L<GVL_FillNumerics.rMinimumFill_L) THEN rWaste_L:=rWaste_L+rHolding_L; rHolding_L:=0.0; END_IF;
rPowerKW:=rHeatKW+rCoolKW/3.0 + 2.2*LIMIT(0.0,rAgitatorRPM/600.0,1.0);
IF xTransfer THEN rPowerKW:=rPowerKW+3.0; END_IF;
IF xFill THEN rPowerKW:=rPowerKW+1.5; END_IF;
IF xCIP THEN rPowerKW:=rPowerKW+2.0; END_IF;
IF xValveA THEN rPowerKW:=rPowerKW+0.05; END_IF;
IF xValveB THEN rPowerKW:=rPowerKW+0.05; END_IF;
rEnergy_kWh:=rEnergy_kWh+rPowerKW*rDt/3600.0;
rMassError_L:=rTotalIn_L-(rReactor_L+rHolding_L+rTotalFilled_L+rWaste_L);
