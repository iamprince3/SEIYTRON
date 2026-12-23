// 1. Fault Management

fbFault(
    xFaultInput := GVL_Line.xSimFault,
    xEStopSim := GVL_Line.xEStopSim,
    xReset := GVL_Line.xReset,
    xCanReset := TRUE
);

GVL_Line.xFault := fbFault.xFault;
GVL_Line.iFaultCode := fbFault.iFaultCode;


// 2. Ladder Logic Permissive

fbPermissive();


// 3. Start/Stop Control

fbControl(
    xStart := GVL_Line.xStart,
    xStop := GVL_Line.xStop,
    xReset := GVL_Line.xReset,
    xPermit := GVL_Line.xPermit
);

GVL_Line.xRunRequest := fbControl.xRunRequest;


// 4. Simulated Running Status

GVL_Line.xRunning := GVL_Line.xRunRequest;


// 5. System State

IF GVL_Line.xFault THEN

    GVL_Line.iState := 90;

ELSIF GVL_Line.xRunning THEN

    GVL_Line.iState := 40;

ELSE

    GVL_Line.iState := 0;

END_IF;