IF xReset THEN rElapsed := 0.0; xComplete := FALSE; END_IF;
xActive := xEnable AND NOT xComplete;
IF xActive THEN
 rElapsed := rElapsed + rDt;
 IF rElapsed >= 15.0 THEN xComplete := TRUE; xActive := FALSE; END_IF;
END_IF;
