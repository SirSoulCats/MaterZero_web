#pragma once

#include "CoreMinimal.h"
#include "Modules/ModuleManager.h"

// Единственный рантайм-модуль первого этапа (решение владельца по PLAN_UE59_SCAFFOLD, п.3).
class FMaterZeroModule : public IModuleInterface
{
public:
	virtual void StartupModule() override;
	virtual void ShutdownModule() override;
};
