#pragma once

#include "CoreMinimal.h"

#include "MZPlayerSnapshot.generated.h"

// Состояние тела игрока внутри рейда.
// DisconnectedBody: тело+груз+чип остаются на локации до конца рейда
// (json-coop §state_manager, решение Q4) — такой актор не уничтожается при дисконнекте.
UENUM(BlueprintType)
enum class EMZBodyState : uint8
{
	Alive UMETA(DisplayName = "Alive"),
	Downed UMETA(DisplayName = "Downed"),
	DisconnectedBody UMETA(DisplayName = "Disconnected (body remains)")
};

// Персональная часть PersistentSnapshot (PLAN_UE59_SCAFFOLD §4.2).
// Канон: hub-01/json-coop — у каждого игрока свой счётчик тиков «сон/день» и свой Рубеж;
// tech-01 (Q4) — чип ОКО = реплицируемый флаг снапшота; iz-01 (Q5) — рассудок персональный.
USTRUCT(BlueprintType)
struct FMZPlayerSnapshot
{
	GENERATED_BODY()

	UPROPERTY()
	FString PlayerId;

	UPROPERTY()
	int32 LootTickCounter = 0;

	UPROPERTY()
	bool bChipExtracted = false;

	UPROPERTY()
	EMZBodyState BodyState = EMZBodyState::Alive;

	UPROPERTY()
	float Sanity = 100.f;
};
