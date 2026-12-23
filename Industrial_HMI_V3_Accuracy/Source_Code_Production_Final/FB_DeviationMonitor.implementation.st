IF xNew THEN
 rMaxTemp:=0.0;
 FOR j:=1 TO 10 DO aTempSum[j]:=0.0; aCount[j]:=0; END_FOR;
END_IF;
rMaxTemp:=MAX(rMaxTemp,rTemp);
xMassDeviation:=ABS(rMassError)>0.05;
xTempDeviation:=((iState=50) OR (iState=60)) AND ABS(rTemp-rSP)>2.0;
i:=iState/10; rGoldenDelta:=0.0; xGoldenAvailable:=FALSE;
IF (iRecipe>=1) AND (iRecipe<=3) THEN
 xGoldenAvailable:=aValid[iRecipe];
 IF (i>=1) AND (i<=10) THEN
  aTempSum[i]:=aTempSum[i]+rTemp; aCount[i]:=aCount[i]+1;
  IF xGoldenAvailable THEN rGoldenDelta:=rTemp-aReference[iRecipe,i]; END_IF;
 END_IF;
 // First completed batch of each recipe serves as simulated reference.
 IF xComplete AND NOT aValid[iRecipe] THEN
  FOR j:=1 TO 10 DO IF aCount[j]>0 THEN aReference[iRecipe,j]:=aTempSum[j]/DINT_TO_REAL(aCount[j]); END_IF; END_FOR;
  aValid[iRecipe]:=TRUE;
 END_IF;
END_IF;
