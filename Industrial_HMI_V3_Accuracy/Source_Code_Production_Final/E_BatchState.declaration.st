{attribute 'qualified_only'}
{attribute 'strict'}
TYPE E_BatchState :
(
 IDLE := 0,
 PRECHECK := 10,
 CHARGE_A := 20,
 CHARGE_B := 30,
 HEATING := 40,
 MIXING := 50,
 HOLDING := 60,
 COOLING := 70,
 TRANSFER := 80,
 FILLING := 90,
 CLEANING := 100,
 COMPLETE := 110,
 PAUSED := 120,
 ABORTED := 900,
 FAULT := 990
);
END_TYPE
