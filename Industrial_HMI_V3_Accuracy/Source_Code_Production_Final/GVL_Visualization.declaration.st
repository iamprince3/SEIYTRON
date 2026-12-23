{attribute 'qualified_only'}
VAR_GLOBAL
 iState : INT;
 sState : STRING(40);
 eMode : E_OperatingMode;
 rSimClockSec : REAL;
 rTimeScale : REAL := 1.0;
 rStageSec : REAL;
 rBatchSec : REAL;
 rDosedA_L : REAL;
 rDosedB_L : REAL;
 rWaste_L : REAL;
 rRawA_L : REAL := 2000.0;
 rRawB_L : REAL := 2000.0;
 rShiftHours : REAL := 8.0;
 stProduction : ST_ProductionMetrics;
 aRecords : ARRAY[1..20] OF ST_BatchRecord;
 iRecordCount : INT;
 udiTotalContainers : UDINT;
 stValveA : ST_EquipmentStatus;
 stValveB : ST_EquipmentStatus;
 stPump : ST_EquipmentStatus;
 stAgitator : ST_EquipmentStatus;
 xCIP : BOOL;
 xConveyor : BOOL;
 xFillingFeedback : BOOL;
 xValveAFeedback : BOOL;
 xValveBFeedback : BOOL;
 xPumpFeedback : BOOL;
 xResetInhibited : BOOL;
 aHmiTemp : ARRAY[1..24] OF INT;
 aHmiVolume : ARRAY[1..24] OF INT;
 iHmiSamples : INT;
END_VAR
