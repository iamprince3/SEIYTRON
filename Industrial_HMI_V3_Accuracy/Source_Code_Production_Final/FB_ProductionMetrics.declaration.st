FUNCTION_BLOCK FB_ProductionMetrics
VAR_INPUT
 xNew : BOOL; xActive : BOOL; xPaused : BOOL; xTracking : BOOL;
 rDt : REAL;
 iState : INT;
 rEnergy : REAL; rWaste : REAL; rShiftHours : REAL; udiUnits : UDINT;
END_VAR
VAR_OUTPUT
 stMetrics : ST_ProductionMetrics;
 aStageSec : ARRAY[1..11] OF REAL;
END_VAR
VAR
 i : INT;
 j : INT;
END_VAR
