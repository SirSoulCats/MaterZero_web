#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"

#include "MZGameState.generated.h"

class UMZSessionStateComponent;

// GameState-хост State Manager (решение владельца по PLAN_UE59_SCAFFOLD §4.3):
// GameState уже реплицируется всем участникам сессии, компонент живёт на Listen-хосте авторитетно.
UCLASS()
class MATERZERO_API AMZGameState : public AGameStateBase
{
	GENERATED_BODY()

public:
	AMZGameState();

	UFUNCTION(BlueprintPure, Category = "MATERZERO|Session")
	UMZSessionStateComponent* GetSessionState() const { return SessionState; }

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MATERZERO|Session")
	UMZSessionStateComponent* SessionState;
};
