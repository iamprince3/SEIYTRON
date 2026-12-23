FUNCTION_BLOCK FB_FaultLatch

VAR_INPUT
    xFaultInput  : BOOL;
    xEStopSim    : BOOL;
    xReset       : BOOL;
    xCanReset    : BOOL;
END_VAR

VAR_OUTPUT
    xFault       : BOOL;
    iFaultCode   : INT;
END_VAR

VAR
    rtReset      : R_TRIG;
END_VAR