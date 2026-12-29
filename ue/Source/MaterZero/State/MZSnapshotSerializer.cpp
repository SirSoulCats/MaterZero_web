#include "State/MZSnapshotSerializer.h"

// Скаффолдинг: тела-заглушки. Реальная сериализация (SaveGame/JSON по факту выбора формата
// владельцем) пишется после первой успешной компиляции проекта в UE5.9 — НЕ утверждаем,
// что сейв работает. Возврат false = «не реализовано», а не тихий успех.

bool UMZSnapshotSerializer::SaveSnapshotInRubesh(const FMZPersistentSnapshot& Snapshot, const FString& PlayerId)
{
	// TODO(owner-approved format): серилизовать персональную часть Snapshot для PlayerId.
	// Вызов разрешён только из Рубежа (tech-01, Q4); отсюда — проверка вызывающего контекста на спайке VS.
	return false;
}

bool UMZSnapshotSerializer::RollbackToSnapshot(FMZPersistentSnapshot& Snapshot)
{
	// TODO: откат к checkpoint-снапшоту на авторитетной стороне (tech-01, Хроноякорь = откат к снапшоту).
	return false;
}
