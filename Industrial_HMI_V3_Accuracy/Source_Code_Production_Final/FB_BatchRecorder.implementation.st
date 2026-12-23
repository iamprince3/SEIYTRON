IF xStore THEN
 IF iRecordCount<20 THEN iRecordCount:=iRecordCount+1;
 ELSE FOR i:=1 TO 19 DO aRecords[i]:=aRecords[i+1]; END_FOR;
 END_IF;
 aRecords[iRecordCount]:=stRecord;
END_IF;
