#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "State/MZPersistentSnapshot.h"

#include "MZSessionState.generated.h"

// State Manager сессии (PLAN_UE59_SCAFFOLD §4.3, структура утверждена владельцем 2026-12-29).
// Канон tech-01/hub-01/json-coop (Q4): единый авторитетный владелец состояния рейда,
// контракта и Каскада на Listen Server; гость не авторитетен.
// Скаффолдинг: реплицируются только ключевые значения; полная логика рейда — на спайке VS.
UCLASS(ClassGroup = (MATERZERO), meta = (BlueprintSpawnableComponent))
class MATERZERO_API UMZSessionStateComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UMZSessionStateComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// Авторитетный снапшот рейда (на хосте). Целиком не реплицируется: реплицируются
	// отдельные поля ниже; персональные части уходят владельцам по логике спайка.
	UPROPERTY()
	FMZPersistentSnapshot Snapshot;

	UPROPERTY(Replicated, BlueprintReadOnly, Category = "MATERZERO|Cascade")
	int32 CascadeScale = 0;

	UPROPERTY(Replicated, BlueprintReadOnly, Category = "MATERZERO|Commit")
	bool bCommitWindowOpened = false;

	// Checkpoint: авторитетно зафиксировать текущий снапшот (tech-01, Q4).
	bool Checkpoint();

	// Хроноякорь: откат к checkpoint-снапшоту (tech-01, Q4).
	bool RollbackToCheckpoint();

	// Открыть Коммит-окно (первая эвакуация живого игрока, gp-12). Только авторитет.
	void OpenCommitWindow();

	bool IsAuthority() const { return GetOwnerRole() == ROLE_Authority; }

protected:
	UFUNCTION()
	void OnRep_CascadeScale();

	UFUNCTION()
	void OnRep_CommitWindowOpened();
};
