FUNCTION_BLOCK FB_StartStop

VAR_INPUT
    xStart   : BOOL;
    xStop    : BOOL;
    xReset   : BOOL;
    xPermit  : BOOL;
END_VAR

VAR_OUTPUT
    xRunRequest : BOOL;
END_VAR

VAR
    rtStart : R_TRIG;
END_VAR