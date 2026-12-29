#include "CoOp/MZGuestBody.h"
#include "Net/UnrealNetwork.h"

AMZGuestBody::AMZGuestBody()
{
	// Тело остаётся в мире до конца рейда (json-coop Q4); Tick на этапе скаффолдинга не нужен.
	PrimaryActorTick.bCanEverTick = false;
	SetReplicates(true);
}

void AMZGuestBody::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AMZGuestBody, GuestPlayerId);
	DOREPLIFETIME(AMZGuestBody, BodyState);
}
