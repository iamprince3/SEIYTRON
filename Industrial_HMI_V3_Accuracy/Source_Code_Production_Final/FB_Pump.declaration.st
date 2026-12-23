FUNCTION_BLOCK FB_Pump
VAR_INPUT
 xCmd : BOOL;
 xFaultIn : BOOL;
 rDt : REAL;
 rSource_L : REAL;
 rDest_L : REAL;
END_VAR
VAR_OUTPUT
 stStatus : ST_EquipmentStatus;
END_VAR
VAR
 rDelay : REAL;
END_VAR
