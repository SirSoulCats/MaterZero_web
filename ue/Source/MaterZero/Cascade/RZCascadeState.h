#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"

#include "RZCascadeState.generated.h"

// Состояние шкалы Каскада. Канон gp-03: шкала 0-100, удар на 100, сброс до 30;
// телеграфы 70+ (гул/частицы), 85+ (HUD-глитчи), 95+ (предупреждение АИДЫ).
// Шкала общая на рейд/кооп (json-coop §state_manager) — одно реплицируемое значение
// у State Manager, не раздельное по игрокам.
// Связность после удара (М5, gp-03) — контракт проектирования локаций/спавнера,
// здесь не реализуется и не заменяет проверку связности графа.
UCLASS()
class MATERZERO_API URZCascadeState : public UObject
{
	GENERATED_BODY()

public:
	static constexpr int32 ScaleMax = 100;
	static constexpr int32 ResetValue = 30;
	static constexpr int32 Telegram70 = 70;
	static constexpr int32 Telegram85 = 85;
	static constexpr int32 Telegram95 = 95;

	UPROPERTY(BlueprintReadOnly, Category = "MATERZERO|Cascade")
	int32 Scale = 0;

	// Применить прирост шкалы. Возврат true = удар Каскада (шкала дошла до 100, сброс на 30).
	bool ApplyDelta(int32 Delta)
	{
		Scale = FMath::Clamp(Scale + Delta, 0, ScaleMax);
		if (Scale >= ScaleMax)
		{
			Scale = ResetValue;
			return true;
		}
		return false;
	}

	bool IsTelegram70() const { return Scale >= Telegram70; }
	bool IsTelegram85() const { return Scale >= Telegram85; }
	bool IsTelegram95() const { return Scale >= Telegram95; }
};
