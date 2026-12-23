TYPE ST_BatchRecipe :
STRUCT
 sRecipeName : STRING(40);
 rMaterialA_L : REAL;
 rMaterialB_L : REAL;
 rTargetTemp_C : REAL;
 rAgitatorRPM : REAL;
 tHoldTime : TIME;
 rContainer_L : REAL;
END_STRUCT
END_TYPE
