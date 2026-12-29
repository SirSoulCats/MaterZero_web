#include "Raid/MZCommitWindow.h"

void UMZCommitWindow::Open()
{
	bOpened = true;
	// Фиксация результата на Коммите (М4) — авторитетная логика рейда на спайке VS;
	// скаффолдинг только открывает окно (gp-12).
}
