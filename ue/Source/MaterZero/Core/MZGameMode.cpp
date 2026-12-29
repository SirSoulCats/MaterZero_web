#include "Core/MZGameMode.h"
#include "Core/MZGameState.h"

AMZGameMode::AMZGameMode()
{
	GameStateClass = AMZGameState::StaticClass();
	// TODO(spike): правила сессии Listen Server (хост/гость, переход в рейд) — по tech-02/tech-03 VS must.
}
