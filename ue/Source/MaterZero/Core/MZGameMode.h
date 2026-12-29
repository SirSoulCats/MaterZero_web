#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"

#include "MZGameMode.generated.h"

// Авторитарная сессия на Listen Server (канон tech-01: Listen + EOS, сервер-авторитетно).
// Dedicated Server — post-MVP (tech-01), здесь не настраивается.
// На этапе скаффолдинга — только класс и регистрация GameState; правила сессии — спайк VS.
UCLASS()
class MATERZERO_API AMZGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AMZGameMode();
};
