#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"

#include "MZDataTables.generated.h"

// Список таблиц — канон tech-01 §«DataTables (для реализации)».
// Поля строк на этапе скаффолдинга НЕ заполняются выдумкой: каждая структура ниже
// наполняется из своего канонического документа на спайке VS (указатель в комментарии).
// .uasset-таблицы создаются импортом в редакторе у владельца (PLAN_UE59_SCAFFOLD §6).

// tech-01: AmmoTypes ← bal-01/cat-01
USTRUCT(BlueprintType)
struct FMZAmmoTypeRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: ArmorMaterials ← cat-01
USTRUCT(BlueprintType)
struct FMZArmorMaterialRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: PlateSKUs ← cat-01
USTRUCT(BlueprintType)
struct FMZPlateSKURow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: Weapons ← cat-01, bal-01
USTRUCT(BlueprintType)
struct FMZWeaponRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: Attachments ← cat-01
USTRUCT(BlueprintType)
struct FMZAttachmentRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: Anomalies ← gp-03, iz-01
USTRUCT(BlueprintType)
struct FMZAnomalyRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: CascadeParams ← gp-03 (шкала 0-100, удар на 100, сброс до 30, телеграфы 70/85/95)
USTRUCT(BlueprintType)
struct FMZCascadeParamsRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: ZenitPerks ← cat-01
USTRUCT(BlueprintType)
struct FMZZenitPerkRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: SZ
USTRUCT(BlueprintType)
struct FMZSZRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: CityItems ← hub-01/cat-01
USTRUCT(BlueprintType)
struct FMZCityItemRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: TraderRotations ← hub-документы экономики
USTRUCT(BlueprintType)
struct FMZTraderRotationRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: PriceMultipliers ← баланс
USTRUCT(BlueprintType)
struct FMZPriceMultiplierRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: LootTables ← gp-06 (периоды в тиках «сон/день»: 2/3/5)
USTRUCT(BlueprintType)
struct FMZLootTableRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: LootByBiome ← gp-06, loc-*
USTRUCT(BlueprintType)
struct FMZLootByBiomeRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: ContainerSpawns ← экспорт 2D-планировщика (PLAN_2D_PLANNER §7)
USTRUCT(BlueprintType)
struct FMZContainerSpawnRow : public FTableRowBase
{
	GENERATED_BODY()
};

// tech-01: MissionConfigs ← nar-04 (Акт 1А — MVP по tech-03; 1Б — Early Access)
USTRUCT(BlueprintType)
struct FMZMissionConfigRow : public FTableRowBase
{
	GENERATED_BODY()
};
