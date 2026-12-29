#pragma once

#include "CoreMinimal.h"

// Канон: iz-01 (решение Q5), json-izanka.
// Шкала рассудка 0-100; decay/мин = base x sanity_mult(мир); фильтр x0.5; окно = 100/decay.
// Без фильтра: 10 x sanity_mult (json-izanka); с фильтром на базе B = 5/мин (iz-01).
namespace MZSanity
{
	inline constexpr float ScaleMax = 100.f;
	inline constexpr float BaseNoFilterPerMin = 10.f;

	inline float DecayPerMin(float Base, float SanityMult, bool bFiltered)
	{
		return Base * SanityMult * (bFiltered ? 0.5f : 1.f);
	}

	inline float WindowMinutes(float DecayPerMinute)
	{
		return DecayPerMinute > 0.f ? ScaleMax / DecayPerMinute : 0.f;
	}
}
