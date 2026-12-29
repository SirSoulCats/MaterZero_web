#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "State/MZPlayerSnapshot.h"

#include "MZGuestBody.generated.h"

// Тело дисконнектнувшегося гостя. Канон json-coop §state_manager (Q4):
// при дисконнекте гостя (в т.ч. downed, с квестовым грузом или чипом ОКО)
// тело + груз + чип остаются на локации до конца рейда (эвакуация или Коммит);
// такой актор НЕ уничтожается при обрыве соединения, контракт живёт по М4.
// Визуал/лут тела — спайк VS; здесь только маркер состояния.
UCLASS()
class MATERZERO_API AMZGuestBody : public AActor
{
	GENERATED_BODY()

public:
	AMZGuestBody();

	UPROPERTY(Replicated, BlueprintReadOnly, Category = "MATERZERO|CoOp")
	FString GuestPlayerId;

	UPROPERTY(Replicated, BlueprintReadOnly, Category = "MATERZERO|CoOp")
	EMZBodyState BodyState = EMZBodyState::DisconnectedBody;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};
