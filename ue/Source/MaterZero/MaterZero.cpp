#include "MaterZero.h"

#include "Modules/ModuleManager.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FMaterZeroModule, MaterZero, "MaterZero");

void FMaterZeroModule::StartupModule()
{
	// Намеренно пусто на этапе скаффолдинга: регистрация подсистем — после первой компиляции у владельца.
}

void FMaterZeroModule::ShutdownModule()
{
}
