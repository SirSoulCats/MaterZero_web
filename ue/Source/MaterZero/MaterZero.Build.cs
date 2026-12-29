// Скаффолдинг по PLAN_UE59_SCAFFOLD §3/§10. Имена модулей сверить при первой компиляции
// в UE5.9 у владельца (в песочнице автора редактора нет, сборка не выполнялась).
using UnrealBuildTool;

public class MaterZero : ModuleRules
{
	public MaterZero(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = ModuleRules.PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(
			new string[]
			{
				"Core",
				"CoreUObject",
				"Engine",
				"NetCore",
				"OnlineSubsystem",
				"OnlineSubsystemEOS"
			}
		);

		PrivateDependencyModuleNames.AddRange(new string[] { });
	}
}
