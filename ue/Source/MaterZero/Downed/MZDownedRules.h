#pragma once

#include "CoreMinimal.h"

// Канон: gp-02 (строка «Downed КООП»). Значения — только оттуда, не менять без правки канона.
// Downed: bleedout 25с; стабилизация 4с -> заморозка 20с; revive 6с -> 25 HP + контузия 10с.
// Diminishing-ряд: 20/10/0.
namespace MZDowned
{
	inline constexpr float BleedoutSeconds = 25.f;
	inline constexpr float StabilizeSeconds = 4.f;
	inline constexpr float FreezeSeconds = 20.f;
	inline constexpr float ReviveSeconds = 6.f;
	inline constexpr float ReviveHp = 25.f;
	inline constexpr float ConcussionSeconds = 10.f;
	inline constexpr int32 DiminishingSeconds[3] = { 20, 10, 0 };
}
