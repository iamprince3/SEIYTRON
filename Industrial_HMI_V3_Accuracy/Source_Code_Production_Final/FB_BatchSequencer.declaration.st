FUNCTION_BLOCK FB_BatchSequencer
VAR_INPUT
 xStart : BOOL; xStop : BOOL; xReset : BOOL;
 xPause : BOOL; xResume : BOOL; xFault : BOOL; xRecipeValid : BOOL;
 rDt : REAL;
 stRecipe : ST_BatchRecipe;
 rDosedA : REAL; rDosedB : REAL; rReactor : REAL; rHolding : REAL; rTemp : REAL; rRPM : REAL;
 xCIPDone : BOOL;
END_VAR
VAR_OUTPUT
 eState : E_BatchState := E_BatchState.IDLE;
 rStageSec : REAL;
 xNewBatch : BOOL;
 xDiscard : BOOL;
 xActive : BOOL;
END_VAR
VAR
 ePrev : E_BatchState := E_BatchState.IDLE;
 ePaused : E_BatchState;
 rSavedStageSec : REAL;
END_VAR
