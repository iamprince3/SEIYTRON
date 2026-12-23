stStatus.xCommand := xCmd;
stStatus.xFault := xFaultIn;
rTarget := 0.0;
IF xCmd AND NOT xFaultIn AND (rVolume_L >= 5.0) THEN rTarget := LIMIT(0.0,rSP,600.0); END_IF;
IF rRPM < rTarget THEN rRPM := MIN(rTarget,rRPM + 100.0*rDt); ELSE rRPM := MAX(rTarget,rRPM - 100.0*rDt); END_IF;
IF xFaultIn OR NOT xCmd THEN rRPM := 0.0; END_IF;
stStatus.xFeedback := (rRPM > 0.01);
IF stStatus.xFeedback THEN stStatus.rRunSec := stStatus.rRunSec + rDt; END_IF;
