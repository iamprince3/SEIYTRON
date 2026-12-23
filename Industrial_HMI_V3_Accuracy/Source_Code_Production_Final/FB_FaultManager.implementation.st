IF (dwActive AND NOT dwPrevious) <> DWORD#0 THEN xAcknowledged := FALSE; END_IF;
dwLatched := dwLatched OR dwActive;
IF xAck AND (dwLatched <> DWORD#0) THEN xAcknowledged := TRUE; END_IF;
IF xReset AND (dwActive = DWORD#0) THEN dwLatched := DWORD#0; xAcknowledged := FALSE; END_IF;
xFault := dwLatched <> DWORD#0;
dwPrevious := dwActive;
