stStatus.xCommand := xCmd;
stStatus.xFault := xFaultIn;
IF xCmd AND NOT xFaultIn AND (rSource_L > GVL_FillNumerics.rTransferEmpty_L) AND (rDest_L < 999.99) THEN
 rDelay := rDelay + rDt;
 stStatus.xFeedback := rDelay >= 0.5;
ELSE
 rDelay := 0.0;
 stStatus.xFeedback := FALSE;
END_IF;
IF stStatus.xFeedback THEN stStatus.rRunSec := stStatus.rRunSec + rDt; END_IF;
