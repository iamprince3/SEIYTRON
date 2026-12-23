// Call *after* existing PRG_Seiytron in the same verified cyclic task.
// Native task in original project: 100 ms; every 5 scans nominally 500 ms.
uiScans := uiScans + 1;
IF (uiScans >= 5) OR NOT GVL_OperationsSnapshot.xValid THEN
    uiScans := 0;
    // odd sequence = update in progress; even = completed snapshot.
    GVL_OperationsSnapshot.udiSeq := GVL_OperationsSnapshot.udiSeq + UDINT#1;
    GVL_OperationsSnapshot.xValid := FALSE;
    GVL_OperationsSnapshot.iState := GVL_Visualization.iState;
    GVL_OperationsSnapshot.udiBatchID := GVL_Seiytron.udiBatchID;
    GVL_OperationsSnapshot.iRecipeID := GVL_Recipes.iActiveID;
    GVL_OperationsSnapshot.udiSourceHeartbeat := GVL_Seiytron.udiHeartbeat;
    GVL_OperationsSnapshot.rSimClockSec := GVL_Visualization.rSimClockSec;
    GVL_OperationsSnapshot.rBatchSec := GVL_Visualization.rBatchSec;
    GVL_OperationsSnapshot.udiFilledUnits := GVL_Seiytron.udiFilledUnits;
    GVL_OperationsSnapshot.rInput_L := GVL_Seiytron.rTotalInput_L;
    GVL_OperationsSnapshot.rFilled_L := GVL_Seiytron.rTotalFilled_L;
    GVL_OperationsSnapshot.rReactor_L := GVL_Seiytron.rReactorVolume_L;
    GVL_OperationsSnapshot.rHolding_L := GVL_Seiytron.rHoldingVolume_L;
    GVL_OperationsSnapshot.rWaste_L := GVL_Visualization.rWaste_L;
    GVL_OperationsSnapshot.rMassError_L := GVL_Seiytron.rMassError_L;
    GVL_OperationsSnapshot.rEnergy_kWh := GVL_Seiytron.rEnergy_kWh;
    GVL_OperationsSnapshot.rTemperature_C := GVL_Seiytron.rTemperature_C;
    GVL_OperationsSnapshot.rAgitatorRPM := GVL_Seiytron.rAgitatorRPM;
    GVL_OperationsSnapshot.dwActive := GVL_Diagnostics.dwActive;
    GVL_OperationsSnapshot.dwLatched := GVL_Diagnostics.dwLatched;
    GVL_OperationsSnapshot.xRecipeLocked := GVL_Recipes.xLocked;
    GVL_OperationsSnapshot.xBatchComplete := GVL_Seiytron.xBatchComplete;
    GVL_OperationsSnapshot.xPermit := GVL_Seiytron.xPermit;
    GVL_OperationsSnapshot.xAck := GVL_Diagnostics.xAcknowledged;
    GVL_OperationsSnapshot.xValid := TRUE;
    GVL_OperationsSnapshot.udiSeq := GVL_OperationsSnapshot.udiSeq + UDINT#1;
END_IF;
