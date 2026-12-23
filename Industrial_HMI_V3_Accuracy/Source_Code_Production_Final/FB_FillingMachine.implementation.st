rDispensed_L := 0.0;
IF xReset THEN rElapsed := 0.0; udiCount := 0; END_IF;
IF xEnable AND (rAvailable_L >= GVL_FillNumerics.rMinimumFill_L) THEN
 rElapsed := rElapsed + rDt;
 IF rElapsed >= 2.0 THEN
  rDispensed_L := MIN(GVL_FillNumerics.rNominalContainer_L,rAvailable_L); udiCount := udiCount + 1; rElapsed := rElapsed - 2.0;
 END_IF;
ELSE
 rElapsed := 0.0;
END_IF;
