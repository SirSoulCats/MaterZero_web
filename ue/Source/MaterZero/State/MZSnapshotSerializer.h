#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "State/MZPersistentSnapshot.h"

#include "MZSnapshotSerializer.generated.h"

// Сериализация PersistentSnapshot. Канон tech-01/hub-01 (Q4): диск-сейв —
// ТОЛЬКО сериализация снапшота в Рубеже; внутри рейда сохранений нет.
// Реализация тела — после первой компиляции у владельца (скаффолдинг, не работающий код).
UCLASS()
class MATERZERO_API UMZSnapshotSerializer : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	// Сохранить снапшот игрока (вызывается только из Рубежа).
	UFUNCTION(BlueprintCallable, Category = "MATERZERO|Snapshot")
	static bool SaveSnapshotInRubesh(const FMZPersistentSnapshot& Snapshot, const FString& PlayerId);

	// Хроноякорь: откат авторитетного состояния к сохранённому снапшоту (tech-01, Q4).
	UFUNCTION(BlueprintCallable, Category = "MATERZERO|Snapshot")
	static bool RollbackToSnapshot(FMZPersistentSnapshot& Snapshot);
};
