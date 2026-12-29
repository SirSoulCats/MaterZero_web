#pragma once

#include "CoreMinimal.h"

#include "MZContractState.generated.h"

// Состояние контракта рейда. Канон: контракт живёт по М4 до истечения таймера миссии,
// а не до дисконнекта гостя (json-coop §state_manager; M4 — hub-04, ссылка из gp-12).
USTRUCT(BlueprintType)
struct FMZContractState
{
	GENERATED_BODY()

	UPROPERTY()
	FString ContractId;

	UPROPERTY()
	bool bActive = false;

	UPROPERTY()
	float MissionTimerSeconds = 0.f;

	// Результат фиксируется на Коммите (М4) с момента открытия Коммит-окна (gp-12).
	UPROPERTY()
	bool bCommitted = false;
};
