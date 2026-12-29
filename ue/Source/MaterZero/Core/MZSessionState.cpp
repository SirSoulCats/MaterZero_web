#include "Core/MZSessionState.h"
#include "Net/UnrealNetwork.h"

// Скаффолдинг PLAN_UE59_SCAFFOLD §10: каркас компонента, не игровая логика рейда.

UMZSessionStateComponent::UMZSessionStateComponent()
{
	// Репликация включена на уровне компонента; конкретные поля — через ReplicatedUsing ниже/д-property.
	SetIsReplicatedByDefault(true);
}

void UMZSessionStateComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UMZSessionStateComponent, CascadeScale);
	DOREPLIFETIME(UMZSessionStateComponent, bCommitWindowOpened);
}

bool UMZSessionStateComponent::Checkpoint()
{
	if (!IsAuthority())
	{
		return false;
	}
	// TODO(spike): глубокая копия текущего состояния рейда в checkpoint-снапшот.
	// Sync реплицируемых полей в Snapshot — там. Здесь только авторитетный вход.
	Snapshot.CascadeScale = CascadeScale;
	Snapshot.bCommitWindowOpened = bCommitWindowOpened;
	return true;
}

bool UMZSessionStateComponent::RollbackToCheckpoint()
{
	if (!IsAuthority())
	{
		return false;
	}
	// TODO(spike): откат состояния к checkpoint-снапшоту (Хроноякорь, tech-01 Q4).
	CascadeScale = Snapshot.CascadeScale;
	bCommitWindowOpened = Snapshot.bCommitWindowOpened;
	return true;
}

void UMZSessionStateComponent::OpenCommitWindow()
{
	if (!IsAuthority() || bCommitWindowOpened)
	{
		return;
	}
	bCommitWindowOpened = true;
	Snapshot.bCommitWindowOpened = true;
}

void UMZSessionStateComponent::OnRep_CascadeScale()
{
	// TODO(spike): телеграфы 70/85/95 (gp-03) — HUD/звук у владельца клиента.
}

void UMZSessionStateComponent::OnRep_CommitWindowOpened()
{
	// TODO(spike): разблокировать выплаты по чипу после Коммита (gp-12).
}
