FUNCTION_BLOCK FB_FaultManager
VAR_INPUT
 dwActive : DWORD;
 xAck : BOOL;
 xReset : BOOL;
END_VAR
VAR_OUTPUT
 dwLatched : DWORD;
 xFault : BOOL;
 xAcknowledged : BOOL;
END_VAR
VAR
 dwPrevious : DWORD;
END_VAR
