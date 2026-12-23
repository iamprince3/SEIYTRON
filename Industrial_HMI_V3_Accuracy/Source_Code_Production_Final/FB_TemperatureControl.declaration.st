FUNCTION_BLOCK FB_TemperatureControl
VAR_INPUT
 xEnable : BOOL;
 rSP : REAL;
 rPV : REAL;
 rDt : REAL;
END_VAR
VAR_OUTPUT
 rHeating : REAL;
 rCooling : REAL;
END_VAR
VAR
 rErr : REAL;
 rLastErr : REAL;
 rIntegral : REAL;
 rCandidate : REAL;
 rDerivative : REAL;
 rSignal : REAL;
 xWasEnabled : BOOL;
END_VAR
