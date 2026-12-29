#include "CoOp/MZSessionEOS.h"

// Скаффолдинг: НЕ реализовано. Возврат false = «настройка EOS не выполнена»
// (ключи приложения задаёт владелец в редакторе), а не тихий успех.
bool UMZSessionEOS::HostCoopSession(UObject* WorldContext)
{
	return false;
}

bool UMZSessionEOS::JoinCoopSession(UObject* WorldContext)
{
	return false;
}
