#include "RiseAboveItBalanceLibrary.h"

#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetBlueprintLibrary.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/HorizontalBox.h"
#include "Components/Image.h"
#include "Components/PanelWidget.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SizeBox.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/Widget.h"
#include "Engine/DataTable.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "RiseAboveItBalanceRows.h"
#include "Styling/SlateBrush.h"
#include "UObject/UnrealType.h"

namespace
{
	const TCHAR* WeaponTablePath = TEXT("/Game/RiseAboveIt/Data/DT_WeaponLevels.DT_WeaponLevels");
	const TCHAR* RecipeTablePath = TEXT("/Game/RiseAboveIt/Data/DT_CraftRecipes.DT_CraftRecipes");
	const TCHAR* MobDropTablePath = TEXT("/Game/RiseAboveIt/Data/DT_MobDrops.DT_MobDrops");
	const TCHAR* CostWidgetPath = TEXT("/Game/UI/WBP_ResourceCost.WBP_ResourceCost_C");
	const TCHAR* InventorySlotPath = TEXT("/Game/UI/WBP_InventorySlot.WBP_InventorySlot_C");
	const FName FrogRatchetId(TEXT("FrogRatchet"));
	const FName MouseLureId(TEXT("MouseLure"));
	const FName GrowthInjectionId(TEXT("GrowthInjection"));

	struct FInventoryItemInfo
	{
		FName Id;
		const TCHAR* Label;
		const TCHAR* IconName;
	};

	const FInventoryItemInfo InventoryItems[] = {
		{ FName(TEXT("MosquitoNeedle")), TEXT("Игла комара"), TEXT("MosquitoNeedle") },
		{ FName(TEXT("Chitin")), TEXT("Хитин клеща"), TEXT("TickChitin") },
		{ FName(TEXT("Bandage")), TEXT("Бинт"), TEXT("Bandage") },
		{ FName(TEXT("BearingBall")), TEXT("Шарик подшипника"), TEXT("BearingBall") },
		{ FName(TEXT("Capacitor")), TEXT("Конденсатор"), TEXT("Capacitor") },
		{ FName(TEXT("CopperWire")), TEXT("Медная проволока"), TEXT("CopperWire") },
		{ FName(TEXT("Gear")), TEXT("Шестерёнка"), TEXT("Gear") },
		{ FName(TEXT("GlassBead")), TEXT("Стеклянная бусина"), TEXT("GlassBead") },
		{ FName(TEXT("Hair")), TEXT("Волос"), TEXT("Hair") },
		{ FName(TEXT("RazorShard")), TEXT("Осколок лезвия"), TEXT("RazorShard") },
		{ FName(TEXT("Tape")), TEXT("Скотч"), TEXT("Tape") },
		{ FName(TEXT("SnakeFang")), TEXT("Клык змеи"), TEXT("SnakeFang") },
		{ FName(TEXT("SnakeSkin")), TEXT("Сброшенная шкура"), TEXT("SnakeSkin") },
		{ FName(TEXT("LizardPlate")), TEXT("Костяная бляшка"), TEXT("LizardPlate") },
		{ FName(TEXT("ToadGland")), TEXT("Ядовитая железа"), TEXT("ToadGland") },
		{ FName(TEXT("FrogWeb")), TEXT("Перепонка с лапы"), TEXT("FrogWeb") },
		{ FName(TEXT("Spring")), TEXT("Пружина из ручки"), TEXT("Spring") },
		{ FName(TEXT("CircuitBoard")), TEXT("Обломок платы"), TEXT("CircuitBoard") },
		{ FName(TEXT("CoinBattery")), TEXT("Батарейка-таблетка"), TEXT("CoinBattery") },
		{ FName(TEXT("LED")), TEXT("Светодиод"), TEXT("LED") },
		{ FName(TEXT("FrogRatchet")), TEXT("Трещотка"), TEXT("FrogRatchet") },
		{ FName(TEXT("FrogDNA")), TEXT("ДНК лягушки"), TEXT("FrogDNA") },
		{ FName(TEXT("RatDNA")), TEXT("ДНК крысы"), TEXT("RatDNA") },
		{ FName(TEXT("MouseLure")), TEXT("Приманка для крысы"), TEXT("MouseLure") },
		{ FName(TEXT("GrowthInjection")), TEXT("Инъекция роста"), TEXT("GrowthInjection") },
	};

	const FName CraftResources[] = {
		FName(TEXT("MosquitoNeedle")),
		FName(TEXT("Chitin")),
		FName(TEXT("Bandage")),
		FName(TEXT("BearingBall")),
		FName(TEXT("Capacitor")),
		FName(TEXT("CopperWire")),
		FName(TEXT("Gear")),
		FName(TEXT("GlassBead")),
		FName(TEXT("Hair")),
		FName(TEXT("RazorShard")),
		FName(TEXT("Tape")),
		FName(TEXT("SnakeFang")),
		FName(TEXT("SnakeSkin")),
		FName(TEXT("LizardPlate")),
		FName(TEXT("ToadGland")),
		FName(TEXT("FrogWeb")),
		FName(TEXT("Spring")),
		FName(TEXT("CircuitBoard")),
		FName(TEXT("CoinBattery")),
		FName(TEXT("LED")),
		FName(TEXT("FrogDNA")),
		FName(TEXT("RatDNA")),
	};

	UDataTable* LoadBalanceTable(const TCHAR* Path)
	{
		return LoadObject<UDataTable>(nullptr, Path);
	}

	const FCraftRecipeRow* FindRecipe(FName Recipe)
	{
		UDataTable* Table = LoadBalanceTable(RecipeTablePath);
		if (!Table)
		{
			return nullptr;
		}
		return Table->FindRow<FCraftRecipeRow>(Recipe, TEXT("FindRecipe"));
	}

	FName CanonicalResource(FName Resource)
	{
		if (Resource == FName(TEXT("TickChitin")))
		{
			return FName(TEXT("Chitin"));
		}
		if (Resource == FName(TEXT("Mosquito")))
		{
			return FName(TEXT("MosquitoNeedle"));
		}
		return Resource;
	}

	const TCHAR* LootClassPath(FName Item)
	{
		const FName Key = CanonicalResource(Item);
		if (Key == FName(TEXT("MosquitoNeedle"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_Mosquito.BP_Loot_Mosquito_C");
		if (Key == FName(TEXT("Chitin"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_Chitin.BP_Loot_Chitin_C");
		if (Key == FName(TEXT("Bandage"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_Bandage.BP_Loot_Bandage_C");
		if (Key == FName(TEXT("BearingBall"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_BearingBall.BP_Loot_BearingBall_C");
		if (Key == FName(TEXT("Capacitor"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_Capacitor.BP_Loot_Capacitor_C");
		if (Key == FName(TEXT("CopperWire"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_CopperWire.BP_Loot_CopperWire_C");
		if (Key == FName(TEXT("Gear"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_Gear.BP_Loot_Gear_C");
		if (Key == FName(TEXT("GlassBead"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_GlassBead.BP_Loot_GlassBead_C");
		if (Key == FName(TEXT("Hair"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_Hair.BP_Loot_Hair_C");
		if (Key == FName(TEXT("RazorShard"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_RazorShard.BP_Loot_RazorShard_C");
		if (Key == FName(TEXT("Tape"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_Tape.BP_Loot_Tape_C");
		if (Key == FName(TEXT("SnakeFang"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_SnakeFang.BP_Loot_SnakeFang_C");
		if (Key == FName(TEXT("SnakeSkin"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_SnakeSkin.BP_Loot_SnakeSkin_C");
		if (Key == FName(TEXT("LizardPlate"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_LizardPlate.BP_Loot_LizardPlate_C");
		if (Key == FName(TEXT("ToadGland"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_ToadGland.BP_Loot_ToadGland_C");
		if (Key == FName(TEXT("FrogWeb"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_FrogWeb.BP_Loot_FrogWeb_C");
		if (Key == FName(TEXT("Spring"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_Spring.BP_Loot_Spring_C");
		if (Key == FName(TEXT("CircuitBoard"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_CircuitBoard.BP_Loot_CircuitBoard_C");
		if (Key == FName(TEXT("CoinBattery"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_CoinBattery.BP_Loot_CoinBattery_C");
		if (Key == FName(TEXT("LED"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_LED.BP_Loot_LED_C");
		if (Key == FName(TEXT("FrogDNA"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_FrogDNA.BP_Loot_FrogDNA_C");
		if (Key == FName(TEXT("RatDNA"))) return TEXT("/Game/FirstPerson/Loot_BPs/BP_Loot_RatDNA.BP_Loot_RatDNA_C");
		return nullptr;
	}

	bool RollDropChance(float Chance)
	{
		if (Chance <= 0.f)
		{
			return false;
		}
		if (Chance >= 100.f)
		{
			return true;
		}
		return FMath::FRandRange(0.f, 100.f) < Chance;
	}

	void SpawnDropLoot(AActor* Mob, FName Item, int32 Count, int32 SpreadIndex)
	{
		const TCHAR* ClassPath = LootClassPath(Item);
		UWorld* World = Mob ? Mob->GetWorld() : nullptr;
		if (!ClassPath || !World || Count <= 0)
		{
			return;
		}

		UClass* LootClass = LoadClass<AActor>(nullptr, ClassPath);
		if (!LootClass)
		{
			return;
		}

		FVector Location = Mob->GetActorLocation();
		if (USkeletalMeshComponent* Mesh = Mob->FindComponentByClass<USkeletalMeshComponent>())
		{
			Location = Mesh->GetComponentLocation();
		}
		if (SpreadIndex > 0)
		{
			const float Angle = SpreadIndex * 1.256637f;
			Location.X += FMath::Cos(Angle) * 45.f;
			Location.Y += FMath::Sin(Angle) * 45.f;
			Location.Z += 12.f;
		}

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AActor* Loot = World->SpawnActor<AActor>(LootClass, Location, FRotator::ZeroRotator, Params);
		if (!Loot)
		{
			return;
		}

		const FName ItemId = CanonicalResource(Item);
		if (FNameProperty* NameProperty = FindFProperty<FNameProperty>(Loot->GetClass(), TEXT("ItemName")))
		{
			NameProperty->SetPropertyValue_InContainer(Loot, ItemId);
		}
		if (FIntProperty* CountProperty = FindFProperty<FIntProperty>(Loot->GetClass(), TEXT("ItemCount")))
		{
			CountProperty->SetPropertyValue_InContainer(Loot, Count);
		}
		if (UStaticMeshComponent* Mesh = Loot->FindComponentByClass<UStaticMeshComponent>())
		{
			Mesh->AddImpulse(FVector(100.f, 100.f, 200.f));
		}
		else if (UPrimitiveComponent* Primitive = Loot->FindComponentByClass<UPrimitiveComponent>())
		{
			Primitive->AddImpulse(FVector(100.f, 100.f, 200.f));
		}
	}

	int32 CostFromRow(const FCraftRecipeRow& Row, FName Resource)
	{
		const FName Key = CanonicalResource(Resource);
		if (Key == FName(TEXT("Chitin"))) return Row.Chitin;
		if (Key == FName(TEXT("MosquitoNeedle"))) return Row.MosquitoNeedle;
		if (Key == FName(TEXT("Bandage"))) return Row.Bandage;
		if (Key == FName(TEXT("BearingBall"))) return Row.BearingBall;
		if (Key == FName(TEXT("Capacitor"))) return Row.Capacitor;
		if (Key == FName(TEXT("CopperWire"))) return Row.CopperWire;
		if (Key == FName(TEXT("Gear"))) return Row.Gear;
		if (Key == FName(TEXT("GlassBead"))) return Row.GlassBead;
		if (Key == FName(TEXT("Hair"))) return Row.Hair;
		if (Key == FName(TEXT("RazorShard"))) return Row.RazorShard;
		if (Key == FName(TEXT("Tape"))) return Row.Tape;
		if (Key == FName(TEXT("SnakeFang"))) return Row.SnakeFang;
		if (Key == FName(TEXT("SnakeSkin"))) return Row.SnakeSkin;
		if (Key == FName(TEXT("LizardPlate"))) return Row.LizardPlate;
		if (Key == FName(TEXT("ToadGland"))) return Row.ToadGland;
		if (Key == FName(TEXT("FrogWeb"))) return Row.FrogWeb;
		if (Key == FName(TEXT("Spring"))) return Row.Spring;
		if (Key == FName(TEXT("CircuitBoard"))) return Row.CircuitBoard;
		if (Key == FName(TEXT("CoinBattery"))) return Row.CoinBattery;
		if (Key == FName(TEXT("LED"))) return Row.LED;
		if (Key == FName(TEXT("FrogDNA"))) return Row.FrogDNA;
		if (Key == FName(TEXT("RatDNA"))) return Row.RatDNA;
		return 0;
	}

	UTexture2D* LoadIconByName(const FString& IconName)
	{
		if (IconName == TEXT("GrowthInjection"))
		{
			return LoadObject<UTexture2D>(nullptr, TEXT("/Game/UI/Images/Icons/Injectors/T_Icon_Injector_Frog.T_Icon_Injector_Frog"));
		}
		const FString Path = FString::Printf(
			TEXT("/Game/UI/Images/Icons/Loot/T_UI_Loot_%s.T_UI_Loot_%s"),
			*IconName,
			*IconName);
		return LoadObject<UTexture2D>(nullptr, *Path);
	}

	UTexture2D* LoadResourceIcon(FName Resource)
	{
		const FName Key = CanonicalResource(Resource);
		for (const FInventoryItemInfo& Item : InventoryItems)
		{
			if (Item.Id == Key)
			{
				return LoadIconByName(Item.IconName);
			}
		}
		const FString IconName = Key == FName(TEXT("Chitin"))
			? FString(TEXT("TickChitin"))
			: Key.ToString();
		return LoadIconByName(IconName);
	}

	FText InventoryLabel(FName Resource)
	{
		const FName Key = CanonicalResource(Resource);
		for (const FInventoryItemInfo& Item : InventoryItems)
		{
			if (Item.Id == Key)
			{
				return FText::FromString(Item.Label);
			}
		}
		return FText::FromName(Key);
	}

	int32 InventoryCount(const TMap<FName, int32>& Inventory, FName Resource)
	{
		const int32* Value = Inventory.Find(CanonicalResource(Resource));
		return Value ? *Value : 0;
	}

	void SetNamedInt(UObject* Object, const TCHAR* Name, int32 Value)
	{
		if (FIntProperty* Property = FindFProperty<FIntProperty>(Object->GetClass(), Name))
		{
			Property->SetPropertyValue_InContainer(Object, Value);
		}
	}

	void SetNamedName(UObject* Object, const TCHAR* Name, FName Value)
	{
		if (FNameProperty* Property = FindFProperty<FNameProperty>(Object->GetClass(), Name))
		{
			Property->SetPropertyValue_InContainer(Object, Value);
		}
	}

	void SetNamedObject(UObject* Object, const TCHAR* Name, UObject* Value)
	{
		if (FObjectProperty* Property = FindFProperty<FObjectProperty>(Object->GetClass(), Name))
		{
			Property->SetObjectPropertyValue_InContainer(Object, Value);
		}
	}

	void StyleText(UTextBlock* Block, int32 Size, const TCHAR* Typeface, const FLinearColor& Color)
	{
		if (!Block)
		{
			return;
		}
		FSlateFontInfo Font = Block->GetFont();
		Font.Size = Size;
		Font.TypefaceFontName = Typeface;
		Font.LetterSpacing = 0;
		Font.SkewAmount = 0.f;
		Block->SetFont(Font);
		Block->SetColorAndOpacity(FSlateColor(Color));
	}

	UUserWidget* FindInventoryWidget(UObject* WorldContextObject)
	{
		if (UUserWidget* AsWidget = Cast<UUserWidget>(WorldContextObject))
		{
			if (AsWidget->GetClass()->GetName().Contains(TEXT("WBP_Inventory")))
			{
				return AsWidget;
			}
		}

		APawn* Pawn = UGameplayStatics::GetPlayerPawn(WorldContextObject, 0);
		if (!Pawn)
		{
			return nullptr;
		}
		if (FObjectProperty* Property = FindFProperty<FObjectProperty>(Pawn->GetClass(), TEXT("InventoryWidget")))
		{
			return Cast<UUserWidget>(Property->GetObjectPropertyValue_InContainer(Pawn));
		}
		return nullptr;
	}

	void StyleInventoryChrome(UUserWidget* InventoryWidget)
	{
		if (!InventoryWidget)
		{
			return;
		}

		const FLinearColor Panel(0.047f, 0.051f, 0.043f, 0.94f);
		const FLinearColor Header(0.086f, 0.094f, 0.082f, 0.98f);
		const FLinearColor Cream(0.910f, 0.902f, 0.871f, 1.f);
		const FLinearColor Lime(0.710f, 0.949f, 0.239f, 1.f);

		if (UBorder* Body = Cast<UBorder>(InventoryWidget->GetWidgetFromName(TEXT("Border_0"))))
		{
			Body->SetBrushColor(Panel);
			Body->SetPadding(FMargin(16.f, 14.f));
		}
		if (UBorder* TitleBar = Cast<UBorder>(InventoryWidget->GetWidgetFromName(TEXT("Border_1"))))
		{
			TitleBar->SetBrushColor(Header);
			TitleBar->SetPadding(FMargin(16.f, 10.f));
		}
		if (UTextBlock* Title = Cast<UTextBlock>(InventoryWidget->GetWidgetFromName(TEXT("TextBlock_115"))))
		{
			Title->SetText(FText::FromString(TEXT("Инвентарь")));
			Title->SetJustification(ETextJustify::Center);
			StyleText(Title, 22, TEXT("Bold"), Lime);
		}
		if (USizeBox* BodyBox = Cast<USizeBox>(InventoryWidget->GetWidgetFromName(TEXT("SizeBox_0"))))
		{
			BodyBox->SetWidthOverride(420.f);
			BodyBox->SetMinDesiredHeight(280.f);
		}
		if (USizeBox* TitleBox = Cast<USizeBox>(InventoryWidget->GetWidgetFromName(TEXT("SizeBox_1"))))
		{
			TitleBox->SetWidthOverride(420.f);
		}

		UVerticalBox* RootColumn = Cast<UVerticalBox>(InventoryWidget->GetWidgetFromName(TEXT("VerticalBox_64")));
		if (RootColumn && !InventoryWidget->GetWidgetFromName(TEXT("InventoryHint")))
		{
			UTextBlock* Hint = InventoryWidget->WidgetTree
				? InventoryWidget->WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("InventoryHint"))
				: nullptr;
			if (Hint)
			{
				Hint->SetText(FText::FromString(TEXT("Tab — закрыть")));
				Hint->SetJustification(ETextJustify::Center);
				StyleText(Hint, 13, TEXT("Regular"), FLinearColor(0.557f, 0.553f, 0.518f, 1.f));
				RootColumn->AddChild(Hint);
			}
		}
	}

	void StyleInventorySlot(UUserWidget* SlotWidget, UTexture2D* Icon, const FText& Label, int32 Amount)
	{
		if (!SlotWidget)
		{
			return;
		}

		const FLinearColor Cream(0.910f, 0.902f, 0.871f, 1.f);
		const FLinearColor Lime(0.710f, 0.949f, 0.239f, 1.f);

		if (USizeBox* Root = Cast<USizeBox>(SlotWidget->GetWidgetFromName(TEXT("SizeBox_81"))))
		{
			Root->SetMinDesiredHeight(56.f);
			Root->SetWidthOverride(380.f);
		}
		if (USizeBox* IconBox = Cast<USizeBox>(SlotWidget->GetWidgetFromName(TEXT("SizeBox_161"))))
		{
			IconBox->SetWidthOverride(48.f);
			IconBox->SetHeightOverride(48.f);
		}
		if (UImage* Image = Cast<UImage>(SlotWidget->GetWidgetFromName(TEXT("Image_173"))))
		{
			if (Icon)
			{
				Image->SetBrushFromTexture(Icon, true);
			}
			Image->SetDesiredSizeOverride(FVector2D(48.f, 48.f));
		}
		if (UTextBlock* Name = Cast<UTextBlock>(SlotWidget->GetWidgetFromName(TEXT("Name"))))
		{
			Name->SetText(Label);
			StyleText(Name, 16, TEXT("Bold"), Cream);
		}
		if (UTextBlock* AmountText = Cast<UTextBlock>(SlotWidget->GetWidgetFromName(TEXT("Amount"))))
		{
			AmountText->SetText(FText::FromString(FString::Printf(TEXT("× %d"), Amount)));
			AmountText->SetJustification(ETextJustify::Right);
			StyleText(AmountText, 16, TEXT("Bold"), Lime);
		}
		if (UHorizontalBox* Row = Cast<UHorizontalBox>(SlotWidget->GetWidgetFromName(TEXT("HorizontalBox_310"))))
		{
			Row->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		}
	}

	// Канава определяется так же, как в WBP_CraftingMenu: по имени уровня.
	bool IsDitchLevel(const UObject* WorldContextObject)
	{
		return WorldContextObject
			&& UGameplayStatics::GetCurrentLevelName(WorldContextObject, true).Contains(TEXT("L_Arena_Ditch"));
	}

	AActor* FindBoss(const UObject* WorldContextObject, bool bRat)
	{
		UClass* BossClass = LoadClass<AActor>(nullptr, bRat
			? TEXT("/Game/RiseAboveIt/Mobs/RatBoss/BP_RatBoss.BP_RatBoss_C")
			: TEXT("/Game/RiseAboveIt/Mobs/FrogBoss/BP_FrogBoss_new.BP_FrogBoss_new_C"));
		return BossClass ? UGameplayStatics::GetActorOfClass(WorldContextObject, BossClass) : nullptr;
	}

	bool BossIntroDone(const UObject* WorldContextObject, bool bRat)
	{
		AActor* Boss = FindBoss(WorldContextObject, bRat);
		if (!Boss)
		{
			// Крыса стоит на уровне с начала: если её нет, она уже убита.
			return bRat;
		}
		const FBoolProperty* Property = FindFProperty<FBoolProperty>(Boss->GetClass(), TEXT("bIntroDone"));
		return Property && Property->GetPropertyValue_InContainer(Boss);
	}

	UTextBlock* MenuText(UUserWidget* Menu, const TCHAR* Name)
	{
		return Menu ? Cast<UTextBlock>(Menu->GetWidgetFromName(Name)) : nullptr;
	}

	void SetMenuText(UUserWidget* Menu, const TCHAR* Name, const FString& Text)
	{
		if (UTextBlock* Block = MenuText(Menu, Name))
		{
			Block->SetText(FText::FromString(Text));
		}
	}

	bool ReadInventory(AActor* Character, TMap<FName, int32>& OutInventory)
	{
		OutInventory.Reset();
		if (!Character)
		{
			return false;
		}
		FMapProperty* MapProperty = FindFProperty<FMapProperty>(Character->GetClass(), TEXT("InventoryMap"));
		if (!MapProperty)
		{
			return false;
		}
		FScriptMapHelper Helper(MapProperty, MapProperty->ContainerPtrToValuePtr<void>(Character));
		FNameProperty* KeyProperty = CastField<FNameProperty>(MapProperty->KeyProp);
		FIntProperty* ValueProperty = CastField<FIntProperty>(MapProperty->ValueProp);
		if (!KeyProperty || !ValueProperty)
		{
			return false;
		}
		for (int32 Index = 0; Index < Helper.GetMaxIndex(); ++Index)
		{
			if (!Helper.IsValidIndex(Index))
			{
				continue;
			}
			const FName Key = KeyProperty->GetPropertyValue(Helper.GetKeyPtr(Index));
			const int32 Value = ValueProperty->GetPropertyValue(Helper.GetValuePtr(Index));
			OutInventory.Add(Key, Value);
		}
		return true;
	}

	bool WriteInventoryValue(AActor* Character, FName Resource, int32 Value)
	{
		if (!Character)
		{
			return false;
		}
		FMapProperty* MapProperty = FindFProperty<FMapProperty>(Character->GetClass(), TEXT("InventoryMap"));
		if (!MapProperty)
		{
			return false;
		}
		FScriptMapHelper Helper(MapProperty, MapProperty->ContainerPtrToValuePtr<void>(Character));
		FNameProperty* KeyProperty = CastField<FNameProperty>(MapProperty->KeyProp);
		FIntProperty* ValueProperty = CastField<FIntProperty>(MapProperty->ValueProp);
		if (!KeyProperty || !ValueProperty)
		{
			return false;
		}
		for (int32 Index = 0; Index < Helper.GetMaxIndex(); ++Index)
		{
			if (!Helper.IsValidIndex(Index))
			{
				continue;
			}
			if (KeyProperty->GetPropertyValue(Helper.GetKeyPtr(Index)) == Resource)
			{
				ValueProperty->SetPropertyValue(Helper.GetValuePtr(Index), Value);
				return true;
			}
		}
		const int32 NewIndex = Helper.AddDefaultValue_Invalid_NeedsRehash();
		KeyProperty->SetPropertyValue(Helper.GetKeyPtr(NewIndex), Resource);
		ValueProperty->SetPropertyValue(Helper.GetValuePtr(NewIndex), Value);
		Helper.Rehash();
		return true;
	}

	void SetCostWidget(UUserWidget* Widget, int32 Amount, UTexture2D* Icon)
	{
		if (!Widget)
		{
			return;
		}
		if (FIntProperty* AmountProperty = FindFProperty<FIntProperty>(Widget->GetClass(), TEXT("ResAmount")))
		{
			AmountProperty->SetPropertyValue_InContainer(Widget, Amount);
		}
		if (FObjectProperty* IconProperty = FindFProperty<FObjectProperty>(Widget->GetClass(), TEXT("ResIcon")))
		{
			IconProperty->SetObjectPropertyValue_InContainer(Widget, Icon);
		}
	}
}

float URiseAboveItBalanceLibrary::GetWeaponDamage(FName Weapon, int32 Level)
{
	UDataTable* Table = LoadBalanceTable(WeaponTablePath);
	if (!Table)
	{
		return 0.f;
	}

	const FName RowName(*FString::Printf(TEXT("%s_%d"), *Weapon.ToString(), Level));
	if (const FWeaponLevelRow* Row = Table->FindRow<FWeaponLevelRow>(RowName, TEXT("GetWeaponDamage")))
	{
		return Row->Damage;
	}
	return 0.f;
}

int32 URiseAboveItBalanceLibrary::GetCraftCost(FName Recipe, FName Resource)
{
	if (const FCraftRecipeRow* Row = FindRecipe(Recipe))
	{
		return CostFromRow(*Row, Resource);
	}
	return 0;
}

int32 URiseAboveItBalanceLibrary::GetCraftChitin(FName Recipe)
{
	return GetCraftCost(Recipe, FName(TEXT("Chitin")));
}

int32 URiseAboveItBalanceLibrary::GetCraftNeedles(FName Recipe)
{
	return GetCraftCost(Recipe, FName(TEXT("MosquitoNeedle")));
}

bool URiseAboveItBalanceLibrary::CanAffordCraft(const TMap<FName, int32>& Inventory, FName Recipe)
{
	const FCraftRecipeRow* Row = FindRecipe(Recipe);
	if (!Row)
	{
		return false;
	}

	for (const FName Resource : CraftResources)
	{
		const int32 Cost = CostFromRow(*Row, Resource);
		if (Cost <= 0)
		{
			continue;
		}
		const int32* Have = Inventory.Find(Resource);
		if (!Have || *Have < Cost)
		{
			return false;
		}
	}
	return true;
}

void URiseAboveItBalanceLibrary::SpendCraft(TMap<FName, int32>& Inventory, FName Recipe)
{
	const FCraftRecipeRow* Row = FindRecipe(Recipe);
	if (!Row)
	{
		return;
	}

	for (const FName Resource : CraftResources)
	{
		const int32 Cost = CostFromRow(*Row, Resource);
		if (Cost <= 0)
		{
			continue;
		}
		const int32 Have = Inventory.FindRef(Resource);
		Inventory.Add(Resource, Have - Cost);
	}
}

void URiseAboveItBalanceLibrary::ShowCraftCosts(UObject* WorldContextObject, UPanelWidget* Panel, FName Recipe)
{
	if (!Panel)
	{
		return;
	}

	Panel->ClearChildren();

	const FCraftRecipeRow* Row = FindRecipe(Recipe);
	if (!Row || !WorldContextObject)
	{
		return;
	}

	UClass* CostClass = LoadClass<UUserWidget>(nullptr, CostWidgetPath);
	if (!CostClass)
	{
		return;
	}

	for (const FName Resource : CraftResources)
	{
		const int32 Cost = CostFromRow(*Row, Resource);
		if (Cost <= 0)
		{
			continue;
		}

		UUserWidget* CostWidget = UWidgetBlueprintLibrary::Create(WorldContextObject, CostClass, nullptr);
		if (!CostWidget)
		{
			continue;
		}
		SetCostWidget(CostWidget, Cost, LoadResourceIcon(Resource));
		Panel->AddChild(CostWidget);
	}
}

bool URiseAboveItBalanceLibrary::CanAffordCraftActor(AActor* Character, FName Recipe)
{
	TMap<FName, int32> Inventory;
	if (!ReadInventory(Character, Inventory))
	{
		return false;
	}
	return CanAffordCraft(Inventory, Recipe);
}

void URiseAboveItBalanceLibrary::SpendCraftActor(AActor* Character, FName Recipe)
{
	TMap<FName, int32> Inventory;
	if (!ReadInventory(Character, Inventory))
	{
		return;
	}
	SpendCraft(Inventory, Recipe);
	for (const FName Resource : CraftResources)
	{
		const int32* Value = Inventory.Find(Resource);
		if (Value)
		{
			WriteInventoryValue(Character, Resource, *Value);
		}
	}
}

void URiseAboveItBalanceLibrary::RefreshInventory(UObject* WorldContextObject)
{
	UUserWidget* InventoryWidget = FindInventoryWidget(WorldContextObject);
	if (!InventoryWidget)
	{
		return;
	}

	StyleInventoryChrome(InventoryWidget);

	UVerticalBox* List = Cast<UVerticalBox>(InventoryWidget->GetWidgetFromName(TEXT("VerticalBox_156")));
	if (!List)
	{
		return;
	}
	List->ClearChildren();

	APawn* Pawn = InventoryWidget->GetOwningPlayerPawn();
	if (!Pawn)
	{
		Pawn = UGameplayStatics::GetPlayerPawn(WorldContextObject, 0);
	}

	TMap<FName, int32> Inventory;
	ReadInventory(Pawn, Inventory);

	UClass* SlotClass = LoadClass<UUserWidget>(nullptr, InventorySlotPath);
	APlayerController* Owner = InventoryWidget->GetOwningPlayer();
	if (!Owner)
	{
		Owner = UGameplayStatics::GetPlayerController(WorldContextObject, 0);
	}

	int32 Shown = 0;
	TSet<FName> Drawn;
	auto AddRow = [&](FName Id, int32 Amount)
	{
		// Предметы призыва не ресурсы: их показывают подсказка внизу и плашка «4» в HUD.
		if (Amount <= 0 || Drawn.Contains(Id) || !SlotClass || Id == FrogRatchetId || Id == MouseLureId)
		{
			return;
		}
		Drawn.Add(Id);
		UUserWidget* SlotWidget = CreateWidget<UUserWidget>(Owner, SlotClass);
		if (!SlotWidget)
		{
			return;
		}
		UTexture2D* Icon = LoadResourceIcon(Id);
		if (Id == GrowthInjectionId && IsDitchLevel(InventoryWidget))
		{
			Icon = LoadObject<UTexture2D>(nullptr, TEXT("/Game/UI/Images/Icons/Injectors/T_Icon_Injector_Rat.T_Icon_Injector_Rat"));
		}
		const FText Label = InventoryLabel(Id);
		SetNamedName(SlotWidget, TEXT("SlotItemName"), FName(*Label.ToString()));
		SetNamedInt(SlotWidget, TEXT("SlotItemAmount"), Amount);
		SetNamedObject(SlotWidget, TEXT("IconTexture"), Icon);
		StyleInventorySlot(SlotWidget, Icon, Label, Amount);
		List->AddChild(SlotWidget);
		++Shown;
	};

	for (const FInventoryItemInfo& Item : InventoryItems)
	{
		AddRow(Item.Id, InventoryCount(Inventory, Item.Id));
	}
	for (const TPair<FName, int32>& Pair : Inventory)
	{
		AddRow(CanonicalResource(Pair.Key), Pair.Value);
	}

	if (Shown == 0 && InventoryWidget->WidgetTree)
	{
		UTextBlock* Empty = InventoryWidget->WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("InventoryEmpty"));
		if (Empty)
		{
			Empty->SetText(FText::FromString(TEXT("Пока пусто")));
			Empty->SetJustification(ETextJustify::Center);
			StyleText(Empty, 15, TEXT("Regular"), FLinearColor(0.557f, 0.553f, 0.518f, 1.f));
			List->AddChild(Empty);
		}
	}

	if (UTextBlock* Hint = Cast<UTextBlock>(InventoryWidget->GetWidgetFromName(TEXT("InventoryHint"))))
	{
		const bool bDitch = IsDitchLevel(InventoryWidget);
		FString HintText;
		if (InventoryCount(Inventory, bDitch ? MouseLureId : FrogRatchetId) > 0)
		{
			HintText += bDitch
				? TEXT("4 — взять приманку, ЛКМ — призвать\n")
				: TEXT("4 — взять трещотку, ЛКМ — призвать\n");
		}
		if (InventoryCount(Inventory, GrowthInjectionId) > 0)
		{
			HintText += TEXT("5 — вколоть инъекцию\n");
		}
		HintText += TEXT("Tab — закрыть");
		Hint->SetText(FText::FromString(HintText));
	}
}

FName URiseAboveItBalanceLibrary::GetSummonItem(const UObject* WorldContextObject)
{
	return IsDitchLevel(WorldContextObject) ? MouseLureId : FrogRatchetId;
}

FName URiseAboveItBalanceLibrary::GetSummonRecipe(const UObject* WorldContextObject)
{
	return IsDitchLevel(WorldContextObject) ? FName(TEXT("RatCraft")) : FName(TEXT("FrogCraft"));
}

bool URiseAboveItBalanceLibrary::IsDitchArena(const UObject* WorldContextObject)
{
	return IsDitchLevel(WorldContextObject);
}

// 0 — нет ресурсов, 1 — готово, 3 — босс уже призван, 4 — предмет уже есть
int32 URiseAboveItBalanceLibrary::HandleFrogSummonClick(AActor* Character)
{
	TMap<FName, int32> Inventory;
	if (!ReadInventory(Character, Inventory))
	{
		return 0;
	}
	if (BossIntroDone(Character, IsDitchLevel(Character)))
	{
		return 3;
	}
	const FName Item = GetSummonItem(Character);
	if (InventoryCount(Inventory, Item) > 0)
	{
		return 4;
	}
	const FName Recipe = GetSummonRecipe(Character);
	if (!CanAffordCraft(Inventory, Recipe))
	{
		return 0;
	}
	SpendCraftActor(Character, Recipe);
	WriteInventoryValue(Character, Item, 1);
	RefreshInventory(Character);
	return 1;
}

int32 URiseAboveItBalanceLibrary::HandleInjectionClick(AActor* Character)
{
	TMap<FName, int32> Inventory;
	if (!ReadInventory(Character, Inventory))
	{
		return 0;
	}
	if (InventoryCount(Inventory, GrowthInjectionId) > 0)
	{
		return 4;
	}
	const FName Recipe = IsDitchLevel(Character) ? FName(TEXT("GrowthInjectionSewer")) : FName(TEXT("GrowthInjection"));
	if (!CanAffordCraft(Inventory, Recipe))
	{
		return 0;
	}
	SpendCraftActor(Character, Recipe);
	WriteInventoryValue(Character, GrowthInjectionId, 1);
	RefreshInventory(Character);
	return 1;
}

void URiseAboveItBalanceLibrary::UpdateSummonButton(UUserWidget* Menu)
{
	UButton* Button = Menu && IsDitchLevel(Menu) ? Cast<UButton>(Menu->GetWidgetFromName(TEXT("FrogSpawn"))) : nullptr;
	if (!Button)
	{
		return;
	}
	if (Button->GetVisibility() != ESlateVisibility::Visible)
	{
		Button->SetVisibility(ESlateVisibility::Visible);
	}
	const FText Label = InventoryLabel(MouseLureId);
	UTextBlock* Text = Cast<UTextBlock>(Button->GetContent());
	if (Text && !Text->GetText().EqualTo(Label))
	{
		Text->SetText(Label);
	}
}

void URiseAboveItBalanceLibrary::ApplySummonInfo(UUserWidget* Menu)
{
	if (!Menu || !IsDitchLevel(Menu))
	{
		return;
	}
	int32 Health = 900;
	if (AActor* Rat = FindBoss(Menu, true))
	{
		if (const FNumericProperty* Property = FindFProperty<FNumericProperty>(Rat->GetClass(), TEXT("MaxHealth")))
		{
			Health = FMath::RoundToInt32(Property->GetFloatingPointPropertyValue(Property->ContainerPtrToValuePtr<void>(Rat)));
		}
	}
	SetMenuText(Menu, TEXT("Title"), TEXT("Призыв Крысы"));
	SetMenuText(Menu, TEXT("Description"), TEXT("Прибежит на запах сыра!"));
	SetMenuText(Menu, TEXT("Damage"), FString::Printf(TEXT("Здоровье: %d"), Health));
}

void URiseAboveItBalanceLibrary::ShowCraftAnswer(UUserWidget* Menu, FName Item, int32 Code)
{
	HideCraftAnswer(Menu);
	if (Code == 0)
	{
		if (UTextBlock* Warning = MenuText(Menu, TEXT("CraftWarning")))
		{
			Warning->SetVisibility(ESlateVisibility::Visible);
		}
		return;
	}
	const bool bInjection = Item == GrowthInjectionId;
	FString Text = TEXT("Крыса уже приходила");
	if (Code == 1)
	{
		Text = bInjection ? TEXT("Инъекция готова. Закрой меню и нажми 5") : TEXT("Приманка готова. Закрой меню и нажми 4");
	}
	else if (Code == 4)
	{
		Text = bInjection ? TEXT("Инъекция уже есть. Закрой меню и нажми 5") : TEXT("Приманка уже есть. Закрой меню и нажми 4");
	}
	if (UTextBlock* Result = MenuText(Menu, TEXT("CraftResult")))
	{
		Result->SetText(FText::FromString(Text));
		Result->SetColorAndOpacity(FSlateColor(Code == 1
			? FLinearColor(0.710f, 0.949f, 0.239f, 1.f)
			: FLinearColor(0.910f, 0.902f, 0.871f, 1.f)));
		Result->SetVisibility(ESlateVisibility::Visible);
	}
}

void URiseAboveItBalanceLibrary::HideCraftAnswer(UUserWidget* Menu)
{
	for (const TCHAR* Name : { TEXT("CraftWarning"), TEXT("CraftResult") })
	{
		if (UTextBlock* Block = MenuText(Menu, Name))
		{
			Block->SetVisibility(ESlateVisibility::Collapsed);
		}
	}
}

void URiseAboveItBalanceLibrary::DropMobLoot(AActor* Mob, FName MobId)
{
	if (!Mob || MobId.IsNone())
	{
		return;
	}

	UDataTable* Table = LoadBalanceTable(MobDropTablePath);
	if (!Table)
	{
		return;
	}

	TArray<FMobDropRow*> Rows;
	Table->GetAllRows<FMobDropRow>(TEXT("DropMobLoot"), Rows);
	int32 SpreadIndex = 0;
	for (const FMobDropRow* Row : Rows)
	{
		if (!Row || Row->Mob != MobId || Row->Item.IsNone())
		{
			continue;
		}
		if (!RollDropChance(Row->Chance))
		{
			continue;
		}
		SpawnDropLoot(Mob, Row->Item, Row->Count, SpreadIndex);
		++SpreadIndex;
	}
}
