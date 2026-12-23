TYPE ST_ProductionMetrics :
STRUCT
 rCycleSec : REAL;
 rRunSec : REAL;
 rDowntimeSec : REAL;
 rAvailabilityPct : REAL;
 rActualUnitsPerHour : REAL;
 rNominalUnitsPerHour : REAL;
 rShiftRatedUnits : REAL;
 rShiftProjectedUnits : REAL;
 rEnergyPerUnit_kWh : REAL;
 rLoss_L : REAL;
 iBottleneckState : INT;
 rBottleneckSec : REAL;
END_STRUCT
END_TYPE
