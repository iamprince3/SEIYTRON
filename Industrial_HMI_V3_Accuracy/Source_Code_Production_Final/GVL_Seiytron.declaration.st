{attribute 'qualified_only'}
VAR_GLOBAL
 // Operator commands
 xStart : BOOL;
 xStop : BOOL;
 xReset : BOOL;
 xPause : BOOL;
 xResume : BOOL;
 xAckAlarm : BOOL;
 // Master state
 eState : E_BatchState := E_BatchState.IDLE;
 xRunning : BOOL;
 xFault : BOOL;
 xPermit : BOOL;
 xBatchComplete : BOOL;
 // Recipe management
 aRecipes : ARRAY[1..3] OF ST_BatchRecipe;
 stActiveRecipe : ST_BatchRecipe;
 iRecipeSelect : INT := 1;
 // Equipment commands
 xInletValveA : BOOL;
 xInletValveB : BOOL;
 xAgitatorCmd : BOOL;
 xTransferCmd : BOOL;
 xFillingCmd : BOOL;
 rHeatingCmd : REAL;
 rCoolingCmd : REAL;
 rAgitatorSP : REAL;
 // Process feedback
 rReactorVolume_L : REAL;
 rHoldingVolume_L : REAL;
 rTemperature_C : REAL := 22.0;
 rAgitatorRPM : REAL;
 // Production data
 udiBatchID : UDINT;
 udiBatchCount : UDINT;
 udiFilledUnits : UDINT;
 rTotalInput_L : REAL;
 rTotalFilled_L : REAL;
 rMassError_L : REAL;
 rEnergy_kWh : REAL;
 // Fault simulation
 xSimValveAFault : BOOL;
 xSimValveBFault : BOOL;
 xSimMotorFault : BOOL;
 xSimSensorFault : BOOL;
 xSimPumpFault : BOOL;
 // Communication diagnostic
 udiHeartbeat : UDINT;
END_VAR
