FUNCTION_BLOCK FB_RecipeManager
VAR_INPUT
 iSelection : INT;
 xLock : BOOL;
 xRelease : BOOL;
 stCandidate : ST_BatchRecipe;
END_VAR
VAR_OUTPUT
 xValid : BOOL;
 xLocked : BOOL;
 iActive : INT;
 stRecipe : ST_BatchRecipe;
END_VAR
