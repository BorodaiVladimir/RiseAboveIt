#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "RiseAboveItBalanceRows.generated.h"

USTRUCT(BlueprintType)
struct FWeaponLevelRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	float Damage = 0.f;
};

USTRUCT(BlueprintType)
struct FCraftRecipeRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 Chitin = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 MosquitoNeedle = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 Bandage = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 BearingBall = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 Capacitor = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 CopperWire = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 Gear = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 GlassBead = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 Hair = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 RazorShard = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 Tape = 0;
};
