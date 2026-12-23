TYPE ST_BatchRecord :
STRUCT
 udiBatchID : UDINT;
 iRecipeID : INT;
 rStartSimSec : REAL;
 rEndSimSec : REAL;
 rInput_L : REAL;
 rFilled_L : REAL;
 rWaste_L : REAL;
 rMaxTemp_C : REAL;
 rEnergy_kWh : REAL;
 rMassError_L : REAL;
 udiContainers : UDINT;
 dwFaultMask : DWORD;
 xCompleted : BOOL;
END_STRUCT
END_TYPE
