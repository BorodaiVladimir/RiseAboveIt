#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "RiseAboveItBalanceLibrary.generated.h"

class UPanelWidget;
class UUserWidget;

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

	// 0 — нет ресурсов, 1 — инъекция положена в InventoryMap["GrowthInjection"], 4 — уже есть
	UFUNCTION(BlueprintCallable, Category = "Inventory")
	static int32 HandleInjectionClick(AActor* Character);

	UFUNCTION(BlueprintPure, Category = "Inventory", meta = (WorldContext = "WorldContextObject"))
	static FName GetSummonItem(const UObject* WorldContextObject);

	UFUNCTION(BlueprintPure, Category = "Inventory", meta = (WorldContext = "WorldContextObject"))
	static FName GetSummonRecipe(const UObject* WorldContextObject);

	UFUNCTION(BlueprintPure, Category = "Inventory", meta = (WorldContext = "WorldContextObject"))
	static bool IsDitchArena(const UObject* WorldContextObject);

	// На Канаве показывает кнопку FrogSpawn с подписью приманки, на других уровнях ничего не меняет
	UFUNCTION(BlueprintCallable, Category = "Inventory", meta = (DefaultToSelf = "Menu"))
	static void UpdateSummonButton(UUserWidget* Menu);

	UFUNCTION(BlueprintCallable, Category = "Inventory", meta = (DefaultToSelf = "Menu"))
	static void ApplySummonInfo(UUserWidget* Menu);

	UFUNCTION(BlueprintCallable, Category = "Inventory", meta = (DefaultToSelf = "Menu"))
	static void ShowCraftAnswer(UUserWidget* Menu, FName Item, int32 Code);

	UFUNCTION(BlueprintCallable, Category = "Inventory", meta = (DefaultToSelf = "Menu"))
	static void HideCraftAnswer(UUserWidget* Menu);

	UFUNCTION(BlueprintCallable, Category = "Balance")
	static void DropMobLoot(AActor* Mob, FName MobId);
};
