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

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 SnakeFang = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 SnakeSkin = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 LizardPlate = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 ToadGland = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 FrogWeb = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 Spring = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 CircuitBoard = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 CoinBattery = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft")
	int32 LED = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft", meta = (ToolTip = "ДНК лягушки: падает с босса Земли, нужна для инъекции роста."))
	int32 FrogDNA = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Craft", meta = (ToolTip = "ДНК крысы: падает с босса Канавы, нужна для инъекции роста."))
	int32 RatDNA = 0;
};

USTRUCT(BlueprintType)
struct FMobDropRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drop", meta = (ToolTip = "Кто роняет: Tick, Mosquito или FrogBoss. Несколько строк с одним Mob — несколько независимых дропов."))
	FName Mob;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drop", meta = (ToolTip = "Что выпадает: Chitin, Gear, MosquitoNeedle, Tape и другие предметы лута."))
	FName Item;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drop", meta = (ToolTip = "Сколько штук даёт этот выпавший предмет."))
	int32 Count = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drop", meta = (ToolTip = "Шанс этого предмета в процентах, от 0 до 100. Каждая строка бросается отдельно."))
	float Chance = 0.f;
};
