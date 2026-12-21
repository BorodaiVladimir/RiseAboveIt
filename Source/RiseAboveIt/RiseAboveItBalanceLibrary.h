#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "RiseAboveItBalanceLibrary.generated.h"

class UPanelWidget;

UCLASS()
class RISEABOVEIT_API URiseAboveItBalanceLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Balance")
	static float GetWeaponDamage(FName Weapon, int32 Level);

	UFUNCTION(BlueprintPure, Category = "Balance")
	static int32 GetCraftChitin(FName Recipe);

	UFUNCTION(BlueprintPure, Category = "Balance")
	static int32 GetCraftNeedles(FName Recipe);

	UFUNCTION(BlueprintPure, Category = "Balance")
	static int32 GetCraftCost(FName Recipe, FName Resource);

	UFUNCTION(BlueprintPure, Category = "Balance")
	static bool CanAffordCraft(const TMap<FName, int32>& Inventory, FName Recipe);

	UFUNCTION(BlueprintCallable, Category = "Balance")
	static void SpendCraft(UPARAM(ref) TMap<FName, int32>& Inventory, FName Recipe);

	UFUNCTION(BlueprintCallable, Category = "Balance", meta = (WorldContext = "WorldContextObject"))
	static void ShowCraftCosts(UObject* WorldContextObject, UPanelWidget* Panel, FName Recipe);

	UFUNCTION(BlueprintPure, Category = "Balance")
	static bool CanAffordCraftActor(AActor* Character, FName Recipe);

	UFUNCTION(BlueprintCallable, Category = "Balance")
	static void SpendCraftActor(AActor* Character, FName Recipe);

	UFUNCTION(BlueprintCallable, Category = "Inventory", meta = (WorldContext = "WorldContextObject"))
	static void RefreshInventory(UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "Inventory")
	static int32 HandleFrogSummonClick(AActor* Character);

	UFUNCTION(BlueprintCallable, Category = "Balance")
	static void DropMobLoot(AActor* Mob, FName MobId);
};
