FUNCTION_BLOCK FB_BatchRecorder
VAR_INPUT
 xStore : BOOL;
 stRecord : ST_BatchRecord;
END_VAR
VAR_OUTPUT
 aRecords : ARRAY[1..20] OF ST_BatchRecord;
 iRecordCount : INT;
END_VAR
VAR
 i : INT;
END_VAR
