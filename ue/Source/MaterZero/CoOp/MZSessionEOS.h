#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"

#include "MZSessionEOS.generated.h"

// EOS-сессия Listen Server. Канон tech-01: Listen Server + EOS, сервер-авторитетно;
// кооп MVP — 2 игрока (tech-02, tech-03). Идентификаторы приложения EOS и ключи
// настраивает владелец в редакторе (DefaultEngine.ini — шаблон, PLAN_UE59_SCAFFOLD §5).
// Скаффолдинг: тела-заглушки возвращают false; реализация — после первой компиляции у владельца.
UCLASS()
class MATERZERO_API UMZSessionEOS : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	// Хост создаёт EOS-сессию Listen Server для коопа на 2 игрока.
	UFUNCTION(BlueprintCallable, Category = "MATERZERO|EOS")
	static bool HostCoopSession(UObject* WorldContext);

	// Гость подключается к EOS-сессии хоста.
	UFUNCTION(BlueprintCallable, Category = "MATERZERO|EOS")
	static bool JoinCoopSession(UObject* WorldContext);
};
