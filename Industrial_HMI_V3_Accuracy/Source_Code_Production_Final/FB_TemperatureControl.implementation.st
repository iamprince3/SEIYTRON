rHeating := 0.0; rCooling := 0.0;
IF NOT xEnable OR rDt <= 0.0 THEN
 rIntegral := 0.0; xWasEnabled := FALSE;
ELSE
 rErr := rSP - rPV;
 IF NOT xWasEnabled THEN rLastErr := rErr; END_IF;
 rDerivative := (rErr-rLastErr)/rDt;
 rCandidate := LIMIT(-100.0,rIntegral+0.1*rErr*rDt,100.0);
 rSignal := 15.0*rErr+rCandidate+0.05*rDerivative;
 IF ((rSignal < 100.0) AND (rSignal > -100.0)) OR ((rSignal >= 100.0) AND (rErr < 0.0)) OR ((rSignal <= -100.0) AND (rErr > 0.0)) THEN rIntegral := rCandidate; END_IF;
 rSignal := LIMIT(-100.0,15.0*rErr+rIntegral+0.05*rDerivative,100.0);
 rHeating := MAX(0.0,rSignal); rCooling := MAX(0.0,-rSignal);
 rLastErr := rErr; xWasEnabled := TRUE;
END_IF;
