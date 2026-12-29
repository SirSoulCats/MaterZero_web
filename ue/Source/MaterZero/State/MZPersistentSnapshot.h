#pragma once

#include "CoreMinimal.h"
#include "State/MZPlayerSnapshot.h"

#include "MZPersistentSnapshot.generated.h"

// PersistentSnapshot рейда (PLAN_UE59_SCAFFOLD §4.2). Канон tech-01 (Q4):
// checkpoint пишет снапшот; Хроноякорь = откат к снапшоту; save = сериализация
// снапшота только в Рубеже; внутри рейда сохранений нет.
// Владелец на авторитетной стороне — State Manager (Listen Server, tech-01).
USTRUCT(BlueprintType)
struct FMZPersistentSnapshot
{
	GENERATED_BODY()

	// Контракт живёт по М4 до истечения таймера миссии, а не до дисконнекта (json-coop, gp-12).
	UPROPERTY()
	FString ContractId;

	UPROPERTY()
	float MissionTimerSeconds = 0.f;

	// Коммит-окно с первой эвакуации >=1 живого игрока (gp-12; json-gameplay commit_window).
	UPROPERTY()
	bool bCommitWindowOpened = false;

	UPROPERTY()
	bool bCommitted = false;

	// Каскад: шкала 0-100 общая на рейд/кооп (json-coop); удар на 100, сброс до 30 (gp-03).
	UPROPERTY()
	int32 CascadeScale = 0;

	UPROPERTY()
	TArray<FMZPlayerSnapshot> Players;
};
