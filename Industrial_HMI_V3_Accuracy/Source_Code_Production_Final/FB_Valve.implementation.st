stStatus.xCommand := xCmd;
stStatus.xFault := xFaultIn;
IF xCmd AND NOT xFaultIn THEN
 rDelay := rDelay + rDt;
 stStatus.xFeedback := rDelay >= 0.3;
ELSE
 rDelay := 0.0;
 stStatus.xFeedback := FALSE;
END_IF;
IF stStatus.xFeedback THEN stStatus.rRunSec := stStatus.rRunSec + rDt; END_IF;
