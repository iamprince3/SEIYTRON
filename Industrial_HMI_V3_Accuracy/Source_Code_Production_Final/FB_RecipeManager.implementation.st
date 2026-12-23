IF xRelease THEN xLocked := FALSE; END_IF;
xValid := (iSelection >= 1) AND (iSelection <= 3)
 AND (stCandidate.rMaterialA_L > 0.0) AND (stCandidate.rMaterialB_L > 0.0)
 AND ((stCandidate.rMaterialA_L+stCandidate.rMaterialB_L) <= 800.0)
 AND (stCandidate.rTargetTemp_C >= 25.0) AND (stCandidate.rTargetTemp_C <= 65.0)
 AND (stCandidate.rAgitatorRPM >= 50.0) AND (stCandidate.rAgitatorRPM <= 600.0)
 AND (stCandidate.tHoldTime >= T#1s) AND (stCandidate.tHoldTime <= T#30m)
 AND (ABS(stCandidate.rContainer_L-0.5)<0.0001);
IF xLock AND NOT xLocked AND xValid THEN
 stRecipe := stCandidate; iActive := iSelection; xLocked := TRUE;
END_IF;
