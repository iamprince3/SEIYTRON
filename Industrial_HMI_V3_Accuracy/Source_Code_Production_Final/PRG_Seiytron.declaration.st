PROGRAM PRG_Seiytron
VAR
 fbPlant : FB_VirtualPlant;
 fbA : FB_Valve; fbB : FB_Valve; fbPump : FB_Pump; fbAgitator : FB_Agitator;
 fbPID : FB_TemperatureControl; fbRecipe : FB_RecipeManager; fbFault : FB_FaultManager;
 fbSeq : FB_BatchSequencer; fbPermit : FB_Interlock; fbCIP : FB_CIPSequence;
 fbMetrics : FB_ProductionMetrics; fbRecorder : FB_BatchRecorder; fbDev : FB_DeviationMonitor;
 stCandidate : ST_BatchRecipe; stRecord : ST_BatchRecord;
 eLastState : E_BatchState := E_BatchState.IDLE;
 xStart : BOOL; xStop : BOOL; xReset : BOOL; xPause : BOOL; xResume : BOOL; xAck : BOOL;
 xTracking : BOOL; xFinal : BOOL;
 rDt : REAL; rStartSec : REAL; rLastDosedA : REAL; rLastDosedB : REAL;
 dwActive : DWORD;
 iHmiGraphIndex : INT;
 uiHmiTick : UINT;
 uiOpsScans : UINT;

 xOpsPreviousValid : BOOL;
 udiOpsPreviousBatch : UDINT;
 rOpsPreviousSim : REAL;
 rOpsPreviousRawA : REAL;
 rOpsPreviousRawB : REAL;
 rOpsPreviousReactor : REAL;
 rOpsPreviousFilled : REAL;
 rOpsElapsed : REAL;
 sOpsPacketScratch : STRING(255);
END_VAR
