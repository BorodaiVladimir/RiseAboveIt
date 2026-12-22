#include "GrowthTransition.h"

#include "Blueprint/UserWidget.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PostProcessComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "UObject/UnrealType.h"

namespace
{
	const FName InjectionId(TEXT("GrowthInjection"));
	const TCHAR* MapRoot = TEXT("/Game/RiseAboveIt/Maps/");
	const TCHAR* MaterialPath = TEXT("/Game/RiseAboveIt/LevelUp/M_PP_Growth.M_PP_Growth");
	const TCHAR* VictoryPath = TEXT("/Game/UI/WBP_Victory.WBP_Victory_C");

	/** Расстояние между поколениями травинок, в удвоениях. Должно совпадать с шейдером. */
	constexpr float LayerStep = 0.7f;
	constexpr float FlightPitch = 24.f;
	constexpr float FlightFov = 104.f;

	bool ReadFlag(const UObject* Object, const TCHAR* Name)
	{
		const FBoolProperty* Property = Object ? FindFProperty<FBoolProperty>(Object->GetClass(), Name) : nullptr;
		return Property && Property->GetPropertyValue_InContainer(Object);
	}

	void WriteFlag(UObject* Object, const TCHAR* Name, bool bValue)
	{
		if (const FBoolProperty* Property = Object ? FindFProperty<FBoolProperty>(Object->GetClass(), Name) : nullptr)
		{
			Property->SetPropertyValue_InContainer(Object, bValue);
		}
	}

	void CallEvent(UObject* Object, const TCHAR* Name)
	{
		if (UFunction* Function = Object ? Object->FindFunction(Name) : nullptr)
		{
			if (Function->ParmsSize == 0)
			{
				Object->ProcessEvent(Function, nullptr);
			}
		}
	}

	/** Забирает одну инъекцию из InventoryMap персонажа. */
	bool TakeInjection(AActor* Character)
	{
		FMapProperty* Map = FindFProperty<FMapProperty>(Character->GetClass(), TEXT("InventoryMap"));
		FIntProperty* Count = Map ? CastField<FIntProperty>(Map->ValueProp) : nullptr;
		if (!Count || !CastField<FNameProperty>(Map->KeyProp))
		{
			return false;
		}
		FScriptMapHelper Helper(Map, Map->ContainerPtrToValuePtr<void>(Character));
		uint8* Value = Helper.FindValueFromHash(&InjectionId);
		const int32 Amount = Value ? Count->GetPropertyValue(Value) : 0;
		if (Amount <= 0)
		{
			return false;
		}
		Count->SetPropertyValue(Value, Amount - 1);
		return true;
	}

	USoundBase* LoadSound(const TCHAR* Name)
	{
		return LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/RiseAboveIt/Audio/LevelUp/%s.%s"), Name, Name));
	}

	float Ease(float From, float To, float Time)
	{
		return FMath::SmoothStep(From, To, Time);
	}
}

AGrowthTransition::AGrowthTransition()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	PostProcess = CreateDefaultSubobject<UPostProcessComponent>(TEXT("PostProcess"));
	RootComponent = PostProcess;
	PostProcess->bUnbound = true;
	PostProcess->Priority = 200.f;
}

void UGrowthTransitionSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	MapHandle = FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &UGrowthTransitionSubsystem::HandleMapLoaded);
}

void UGrowthTransitionSubsystem::Deinitialize()
{
	FCoreUObjectDelegates::PostLoadMapWithWorld.Remove(MapHandle);
	Super::Deinitialize();
}

/** Главное меню — новая игра с нуля: прошлые кулаки и инвентарь не переносятся. */
void UGrowthTransitionSubsystem::HandleMapLoaded(UWorld* World)
{
	if (World && World->GetGameInstance() == GetGameInstance() && UGameplayStatics::GetCurrentLevelName(World, true) == TEXT("Menu"))
	{
		WriteFlag(GetGameInstance(), TEXT("HasCarry"), false);
	}
}

UGrowthTransitionSubsystem* AGrowthTransition::State() const
{
	const UGameInstance* Instance = GetGameInstance();
	return Instance ? Instance->GetSubsystem<UGrowthTransitionSubsystem>() : nullptr;
}

void AGrowthTransition::TickInjectionKey(AActor* Character)
{
	const ACharacter* Hero = Cast<ACharacter>(Character);
	const APlayerController* Controller = Hero ? Cast<APlayerController>(Hero->GetController()) : nullptr;
	if (Controller && Controller->WasInputKeyJustPressed(EKeys::Five))
	{
		UseInjection(Character);
	}
}

bool AGrowthTransition::UseInjection(AActor* Character)
{
	if (!Character)
	{
		return false;
	}
	for (const TCHAR* Busy : { TEXT("bInjecting"), TEXT("bIsBusy"), TEXT("IsMenuOpen"), TEXT("bRatchetUsing"), TEXT("bIsSwitching"), TEXT("bDeathRespawning"), TEXT("bDevPanelOpen") })
	{
		if (ReadFlag(Character, Busy))
		{
			return false;
		}
	}
	if (ReadFlag(Character, TEXT("HasGrowthInjection")))
	{
		WriteFlag(Character, TEXT("HasGrowthInjection"), false);
	}
	else if (!TakeInjection(Character))
	{
		return false;
	}
	if (ReadFlag(Character, TEXT("bRatchetEquipped")))
	{
		CallEvent(Character, TEXT("PutAwayFrogRatchet"));
		CallEvent(Character, TEXT("PutAwayMouseLure"));
	}
	CallEvent(Character, TEXT("PlayInjectThenTransition"));
	return true;
}

bool AGrowthTransition::Setup(ACharacter* InCharacter)
{
	Hero = InCharacter;
	Controller = Hero ? Cast<APlayerController>(Hero->GetController()) : nullptr;
	if (!Controller)
	{
		// В BeginPlay нового уровня персонаж ещё может быть не занят контроллером.
		Controller = UGameplayStatics::GetPlayerController(this, 0);
	}
	Camera = Hero ? Hero->FindComponentByClass<UCameraComponent>() : nullptr;
	UMaterialInterface* Parent = LoadObject<UMaterialInterface>(nullptr, MaterialPath);
	if (!Controller || !Camera || !Parent || !State())
	{
		UE_LOG(LogTemp, Error, TEXT("GrowthTransition: нет контроллера, камеры или материала"));
		return false;
	}
	Material = UMaterialInstanceDynamic::Create(Parent, this);
	PostProcess->AddOrUpdateBlendable(Material, 1.f);
	Hero->SetCanBeDamaged(false);
	Hero->DisableInput(Controller);
	Controller->SetIgnoreMoveInput(true);
	Controller->SetIgnoreLookInput(true);
	CameraRest = Camera->GetRelativeLocation();
	StartFov = Camera->FieldOfView;
	SetHudVisible(false);
	return true;
}

void AGrowthTransition::StartGrowth(AActor* Character)
{
	ACharacter* InHero = Cast<ACharacter>(Character);
	UWorld* World = InHero ? InHero->GetWorld() : nullptr;
	if (!World || UGameplayStatics::GetActorOfClass(World, StaticClass()))
	{
		return;
	}
	const FString Level = UGameplayStatics::GetCurrentLevelName(World, true);
	if (Level.Contains(TEXT("Ditch")) || Level.Contains(TEXT("Basement")))
	{
		// Вторая локация — конец игры: укол сразу возвращает в главное меню.
		UGameplayStatics::OpenLevel(World, TEXT("/Game/UI/Menu"));
		return;
	}
	AGrowthTransition* Self = World->SpawnActor<AGrowthTransition>();
	if (!Self || !Self->Setup(InHero))
	{
		if (Self)
		{
			Self->Destroy();
		}
		return;
	}

	Self->Destination = FName(TEXT("L_Arena_Ditch"));

	InHero->GetCharacterMovement()->StopMovementImmediately();
	InHero->GetCharacterMovement()->DisableMovement();
	InHero->SetActorEnableCollision(false);
	Self->Origin = InHero->GetActorLocation();
	Self->StartPitch = FRotator::NormalizeAxis(Self->Controller->GetControlRotation().Pitch);
	Self->FindClearColumn();

	UGrowthTransitionSubsystem* Shared = Self->State();
	Shared->Octaves = 0.f;
	Shared->YawOffset = 0.f;
	Shared->bArriving = false;
	Self->StopLayer = 1.e6f;
	// Первые травинки рождаются, когда герой уже заметно вырос.
	Shared->FirstLayer = 1.e6f;

	UGameplayStatics::PlaySound2D(World, LoadSound(TEXT("S_LevelUp_Rush")), 0.9f);
	Shared->Loop = UGameplayStatics::SpawnSound2D(World, LoadSound(TEXT("S_LevelUp_FlightLoop")), 0.8f, 1.f, 0.f, nullptr, true, false);
	if (Shared->Loop)
	{
		Shared->Loop->FadeIn(2.5f, 0.8f);
	}
	if (!Self->Destination.IsNone())
	{
		Self->BeginPreload();
	}
}

void AGrowthTransition::ArriveFromGrowth(AActor* Character)
{
	ACharacter* InHero = Cast<ACharacter>(Character);
	UWorld* World = InHero ? InHero->GetWorld() : nullptr;
	const UGameInstance* Instance = World ? World->GetGameInstance() : nullptr;
	UGrowthTransitionSubsystem* Shared = Instance ? Instance->GetSubsystem<UGrowthTransitionSubsystem>() : nullptr;
	if (!Shared || !Shared->bArriving)
	{
		return;
	}
	Shared->bArriving = false;
	AGrowthTransition* Self = World->SpawnActor<AGrowthTransition>();
	if (!Self || !Self->Setup(InHero))
	{
		if (Self)
		{
			Self->Finish();
		}
		return;
	}
	Self->Stage = EStage::Arrive;
	const float NewYaw = Self->Controller->GetControlRotation().Yaw;
	Shared->YawOffset += Shared->ViewYaw - NewYaw;
	Shared->ViewYaw = NewYaw;
	Self->StopLayer = Shared->Octaves / LayerStep + 0.6f / LayerStep;
	Self->PushView(FlightPitch, FlightFov);
	Self->PushMaterial(1.f, 1.f, Self->StopLayer);
}

/** Ищет рядом с героем место, над которым нет балок и веток: расти сквозь них некрасиво. */
void AGrowthTransition::FindClearColumn()
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrowthColumn), false, Hero);
	const auto IsClear = [&](const FVector& Offset)
	{
		const FVector Foot = Origin + Offset;
		FHitResult Hit;
		const FCollisionShape Shape = FCollisionShape::MakeSphere(45.f);
		if (!Offset.IsNearlyZero() && GetWorld()->SweepSingleByChannel(Hit, Origin + FVector(0, 0, 60), Foot + FVector(0, 0, 60), FQuat::Identity, ECC_Camera, Shape, Params))
		{
			return false;
		}
		return !GetWorld()->SweepSingleByChannel(Hit, Foot + FVector(0, 0, 70), Foot + FVector(0, 0, 3500), FQuat::Identity, ECC_Camera, Shape, Params);
	};
	if (IsClear(FVector::ZeroVector))
	{
		return;
	}
	// Сначала назад и в стороны: арена остаётся перед глазами.
	const float Yaw = Controller->GetControlRotation().Yaw;
	for (const float Radius : { 180.f, 320.f, 500.f, 750.f })
	{
		for (const float Angle : { 180.f, 135.f, -135.f, 90.f, -90.f, 45.f, -45.f, 0.f })
		{
			const FVector Offset = FRotator(0.f, Yaw + Angle, 0.f).Vector() * Radius;
			if (IsClear(Offset))
			{
				Drift = Offset;
				return;
			}
		}
	}
}

void AGrowthTransition::BeginPreload()
{
	TWeakObjectPtr<AGrowthTransition> Weak(this);
	LoadPackageAsync(MapRoot + Destination.ToString(), FLoadPackageAsyncDelegate::CreateLambda(
		[Weak](const FName&, UPackage* Package, EAsyncLoadingResult::Type)
		{
			if (AGrowthTransition* Self = Weak.Get())
			{
				Self->bLoaded = true;
				if (UGrowthTransitionSubsystem* Shared = Self->State())
				{
					Shared->Preloaded = Package ? UWorld::FindWorldInPackage(Package) : nullptr;
				}
			}
		}));
}

void AGrowthTransition::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UGrowthTransitionSubsystem* Shared = State();
	if (!Shared || !Hero || !Controller || !Camera)
	{
		return;
	}
	// После рывка загрузки картинка продолжается с того же места, а не перескакивает.
	const float Step = FMath::Min(DeltaSeconds, 1.f / 24.f);
	Clock += Step;

	if (Stage == EStage::Arrive)
	{
		// Рост замедляется, трава расступается, глаза поднимаются от земли до роста героя.
		const float Slow = 1.f - Ease(0.5f, ArriveTime, Clock);
		Shared->Octaves += Step * FMath::Lerp(0.55f, GrowthSpeed, Slow);
		const float Reveal = Ease(0.45f, ArriveTime * 0.62f, Clock);
		const float Settle = Ease(0.55f, ArriveTime, Clock);
		const float EyeHeight = CameraRest.Z + Hero->GetSimpleCollisionHalfHeight();
		Camera->SetRelativeLocation(CameraRest - FVector(0, 0, FMath::Max(0.f, EyeHeight - 25.f) * (1.f - Settle)));
		PushView(FlightPitch * (1.f - Settle), FMath::Lerp(FlightFov, StartFov, Settle));
		PushMaterial(1.f - Reveal, 1.f - Ease(ArriveTime * 0.6f, ArriveTime, Clock), StopLayer);
		if (Clock >= ArriveTime)
		{
			Finish();
		}
		return;
	}

	// Подъём: рост показательный, поэтому мир вокруг уменьшается ровно, без рывка.
	const float Grow = FMath::Max(0.f, Clock - 0.25f);
	const float Height = FMath::Min(55.f * (FMath::Exp(1.2f * Grow) - 1.f), 60000.f);
	const float Side = Ease(0.1f, 1.3f, Clock);
	if (Stage == EStage::Rise)
	{
		Hero->SetActorLocation(Origin + Drift * Side + FVector(0, 0, Height), false, nullptr, ETeleportType::TeleportPhysics);
	}
	Shared->Octaves += Step * GrowthSpeed * Ease(0.f, 2.6f, Clock);

	// Сначала взгляд чуть вниз — видно, как арена уменьшается; потом вверх, навстречу росту.
	const float LookDown = FMath::Lerp(StartPitch, -14.f, Ease(0.2f, 1.2f, Clock));
	const float Pitch = FMath::Lerp(LookDown, FlightPitch, Ease(1.7f, 3.4f, Clock));
	PushView(Pitch, FMath::Lerp(StartFov, FlightFov, Ease(0.8f, 3.4f, Clock)));

	const float CoverStart = RiseTime * 0.6f;
	if (Clock >= CoverStart - 0.5f && Shared->FirstLayer > 1.e5f)
	{
		Shared->FirstLayer = FMath::FloorToFloat(Shared->Octaves / LayerStep);
	}
	PushMaterial(Ease(CoverStart, RiseTime, Clock), 1.f, StopLayer);

	if (Destination.IsNone())
	{
		if (!bVictoryShown && Clock >= VictoryDelay)
		{
			bVictoryShown = true;
			Stage = EStage::Victory;
			ShowVictory();
		}
		return;
	}
	if (Stage == EStage::Rise && bLoaded && Clock >= RiseTime + MinFlightTime)
	{
		Stage = EStage::Travel;
		Shared->bArriving = true;
		UGameplayStatics::OpenLevel(this, FName(*(MapRoot + Destination.ToString())), true, TEXT("LevelUp=1"));
	}
}

void AGrowthTransition::PushView(float Pitch, float Fov)
{
	UGrowthTransitionSubsystem* Shared = State();
	const FRotator Rotation(Pitch, Controller->GetControlRotation().Yaw, 0.f);
	Controller->SetControlRotation(Rotation);
	Camera->SetFieldOfView(Fov);
	Shared->ViewYaw = Rotation.Yaw;
	Shared->ViewPitch = Pitch;
	Shared->ViewFov = Fov;
}

void AGrowthTransition::PushMaterial(float Cover, float Blades, float LastLayer)
{
	const UGrowthTransitionSubsystem* Shared = State();
	const FRotator View(Shared->ViewPitch, Shared->ViewYaw + Shared->YawOffset, 0.f);
	const FRotationMatrix Axes(View);
	Material->SetVectorParameterValue(TEXT("Forward"), FLinearColor(Axes.GetUnitAxis(EAxis::X)));
	Material->SetVectorParameterValue(TEXT("Right"), FLinearColor(Axes.GetUnitAxis(EAxis::Y)));
	Material->SetVectorParameterValue(TEXT("Up"), FLinearColor(Axes.GetUnitAxis(EAxis::Z)));
	Material->SetScalarParameterValue(TEXT("TanHalfFov"), FMath::Tan(FMath::DegreesToRadians(Shared->ViewFov * 0.5f)));
	Material->SetScalarParameterValue(TEXT("Octaves"), Shared->Octaves);
	Material->SetScalarParameterValue(TEXT("FirstLayer"), Shared->FirstLayer);
	Material->SetScalarParameterValue(TEXT("LastLayer"), LastLayer);
	Material->SetScalarParameterValue(TEXT("Cover"), Cover);
	Material->SetScalarParameterValue(TEXT("Blades"), Blades);
}

void AGrowthTransition::SetHudVisible(bool bVisible) const
{
	const FObjectProperty* Property = FindFProperty<FObjectProperty>(Hero->GetClass(), TEXT("HUD"));
	if (UUserWidget* Widget = Property ? Cast<UUserWidget>(Property->GetObjectPropertyValue_InContainer(Hero)) : nullptr)
	{
		Widget->SetVisibility(bVisible ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed);
	}
}

void AGrowthTransition::ShowVictory()
{
	WriteFlag(Hero, TEXT("bVictoryShown"), true);
	UClass* WidgetClass = LoadClass<UUserWidget>(nullptr, VictoryPath);
	UUserWidget* Widget = WidgetClass ? CreateWidget<UUserWidget>(Controller, WidgetClass) : nullptr;
	if (!Widget)
	{
		UGameplayStatics::OpenLevel(this, TEXT("/Game/UI/Menu"));
		return;
	}
	Widget->AddToViewport(50);
	Controller->bShowMouseCursor = true;
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Widget->TakeWidget());
	Controller->SetInputMode(Mode);
}

void AGrowthTransition::Finish()
{
	UGrowthTransitionSubsystem* Shared = State();
	if (Shared)
	{
		Shared->Preloaded = nullptr;
		if (Shared->Loop)
		{
			Shared->Loop->FadeOut(0.8f, 0.f);
			Shared->Loop = nullptr;
		}
	}
	if (Hero)
	{
		Hero->SetCanBeDamaged(true);
		if (Camera)
		{
			Camera->SetRelativeLocation(CameraRest);
			Camera->SetFieldOfView(StartFov);
		}
		SetHudVisible(true);
		if (Controller)
		{
			Controller->SetIgnoreMoveInput(false);
			Controller->SetIgnoreLookInput(false);
			Hero->EnableInput(Controller);
		}
	}
	Destroy();
}

void AGrowthTransition::EndPlay(const EEndPlayReason::Type Reason)
{
	// Выход в меню с экрана победы или остановка игры: звук полёта не должен остаться.
	UGrowthTransitionSubsystem* Shared = State();
	if (Shared && !Shared->bArriving && Shared->Loop)
	{
		Shared->Loop->Stop();
		Shared->Loop = nullptr;
	}
	Super::EndPlay(Reason);
}
