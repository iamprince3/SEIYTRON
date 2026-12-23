FUNCTION_BLOCK FB_VirtualPlant
VAR_INPUT
 rDtSec : REAL := 0.1;
 xValveA : BOOL;
 xValveB : BOOL;
 xTransfer : BOOL;
 xFill : BOOL;
 rHeatPct : REAL;
 rCoolPct : REAL;
 rLimitA_L : REAL;
 rLimitB_L : REAL;
 rAgitatorRPM : REAL;
 xCIP : BOOL;
 xNewBatch : BOOL;
 xDiscard : BOOL;
END_VAR
VAR_OUTPUT
 rReactor_L : REAL;
 rHolding_L : REAL;
 rTemp_C : REAL := 22.0;
 rTotalIn_L : REAL;
 rTotalFilled_L : REAL;
 rMassError_L : REAL;
 udiFilled : UDINT;
 rEnergy_kWh : REAL;
 rDosedA_L : REAL;
 rDosedB_L : REAL;
 rWaste_L : REAL;
END_VAR
VAR
 rDt : REAL;
 rOldVolume : REAL;
 rAddA : REAL;
 rAddB : REAL;
 rTransfer_L : REAL;
 rFreeSpace : REAL;
 rHeatKW : REAL;
 rCoolKW : REAL;
 rHeatLossKW : REAL;
 rPowerKW : REAL;
 fbFill : FB_FillingMachine;
END_VAR
