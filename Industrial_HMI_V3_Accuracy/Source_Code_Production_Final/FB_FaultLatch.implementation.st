// Reset command rising edge

rtReset(CLK := xReset);


// Latch the first detected fault

IF NOT xFault THEN

    IF xEStopSim THEN

        xFault := TRUE;
        iFaultCode := 1;

    ELSIF xFaultInput THEN

        xFault := TRUE;
        iFaultCode := 2;

    END_IF;

END_IF;


// Reset only when fault conditions are removed

IF rtReset.Q
   AND xCanReset
   AND NOT xEStopSim
   AND NOT xFaultInput THEN

    xFault := FALSE;
    iFaultCode := 0;

END_IF;