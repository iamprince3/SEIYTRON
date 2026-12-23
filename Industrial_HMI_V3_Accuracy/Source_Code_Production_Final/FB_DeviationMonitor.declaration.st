FUNCTION_BLOCK FB_DeviationMonitor
VAR_INPUT
 xNew : BOOL; xComplete : BOOL;
 iState : INT; iRecipe : INT;
 rTemp : REAL; rSP : REAL; rMassError : REAL;
END_VAR
VAR_OUTPUT
 xMassDeviation : BOOL; xTempDeviation : BOOL; xGoldenAvailable : BOOL;
 rGoldenDelta : REAL; rMaxTemp : REAL;
END_VAR
VAR
 aTempSum : ARRAY[1..10] OF REAL;
 aCount : ARRAY[1..10] OF DINT;
 aReference : ARRAY[1..3,1..10] OF REAL;
 aValid : ARRAY[1..3] OF BOOL;
 i : INT; j : INT;
END_VAR
