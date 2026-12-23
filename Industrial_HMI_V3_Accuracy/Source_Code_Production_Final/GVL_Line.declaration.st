VAR_GLOBAL

    // Operator commands
    xStart       : BOOL := FALSE;
    xStop        : BOOL := FALSE;
    xReset       : BOOL := FALSE;
    xEStopSim    : BOOL := FALSE;

    // Operating modes
    xAutoMode    : BOOL := TRUE;

    // Simulation input
    xSimFault    : BOOL := FALSE;

    // Control status
    xPermit      : BOOL := FALSE;
    xRunRequest  : BOOL := FALSE;
    xRunning     : BOOL := FALSE;
    xFault       : BOOL := FALSE;

    // Diagnostics
    iFaultCode   : INT := 0;
    iState       : INT := 0;
xAckAlarm : BOOL := FALSE;
END_VAR