// Detect start command rising edge

rtStart(CLK := xStart);


// Stop and fault conditions have priority

IF xStop OR NOT xPermit OR xReset THEN

    xRunRequest := FALSE;

ELSIF rtStart.Q THEN

    xRunRequest := TRUE;

END_IF;