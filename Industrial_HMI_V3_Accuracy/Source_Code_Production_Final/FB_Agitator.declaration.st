FUNCTION_BLOCK FB_Agitator
VAR_INPUT
 xCmd : BOOL;
 xFaultIn : BOOL;
 rDt : REAL;
 rSP : REAL;
 rVolume_L : REAL;
END_VAR
VAR_OUTPUT
 stStatus : ST_EquipmentStatus;
 rRPM : REAL;
END_VAR
VAR
 rTarget : REAL;
END_VAR
