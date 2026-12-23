FUNCTION_BLOCK FB_FillingMachine
VAR_INPUT
 xEnable : BOOL;
 xReset : BOOL;
 rDt : REAL;
 rAvailable_L : REAL;
END_VAR
VAR_OUTPUT
 rDispensed_L : REAL;
 udiCount : UDINT;
END_VAR
VAR
 rElapsed : REAL;
END_VAR
