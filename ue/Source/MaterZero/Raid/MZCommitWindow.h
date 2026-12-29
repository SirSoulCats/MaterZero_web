#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"

#include "MZCommitWindow.generated.h"

// Логика Коммит-окна. Канон gp-12 (Q4), json-gameplay (commit_window):
// с момента первой успешной эвакуации (>=1 живой игрок) результат рейда фиксируется
// на Коммите (М4); повторная эвакуация чипа ОКО начисляет DATA умершему даже после
// дисконнекта хоста.
UCLASS()
class MATERZERO_API UMZCommitWindow : public UObject
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "MATERZERO|Commit")
	bool bOpened = false;

	// Вызывается авторитетной стороной при первой эвакуации живого игрока.
	void Open();

	// Повторная эвакуация чипа платит DATA только после открытия окна.
	bool ShouldPayChipOnRepeatEvac(bool bChipExtracted) const
	{
		return bOpened && bChipExtracted;
	}
};
