{attribute 'qualified_only'}
VAR_GLOBAL
    // Read-only copy of existing native model tags. No actuator or setpoint writes.
    udiSeq : UDINT;
    xValid : BOOL;
    iState : INT;
    udiBatchID : UDINT;
    iRecipeID : INT;
    udiSourceHeartbeat : UDINT;
    rSimClockSec : REAL;
    rBatchSec : REAL;
    udiFilledUnits : UDINT;
    rInput_L : REAL;
    rFilled_L : REAL;
    rReactor_L : REAL;
    rHolding_L : REAL;
    rWaste_L : REAL;
    rMassError_L : REAL;
    rEnergy_kWh : REAL;
    rTemperature_C : REAL;
    rAgitatorRPM : REAL;
    dwActive : DWORD;
    dwLatched : DWORD;
    xRecipeLocked : BOOL;
    xBatchComplete : BOOL;
    xPermit : BOOL;
    xAck : BOOL;
END_VAR
