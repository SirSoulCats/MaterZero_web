#include "Core/MZGameState.h"
#include "Core/MZSessionState.h"

AMZGameState::AMZGameState()
{
	SessionState = CreateDefaultSubobject<UMZSessionStateComponent>(TEXT("SessionState"));
}
