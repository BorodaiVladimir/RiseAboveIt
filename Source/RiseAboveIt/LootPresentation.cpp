#include "LootPresentation.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/MovementComponent.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TimerManager.h"
#include "UObject/UnrealType.h"

namespace
{
	const FName ItemNameProperty(TEXT("ItemName"));
	const FName ItemCountProperty(TEXT("ItemCount"));

	bool IsLoot(const AActor* Actor)
	{
		return Actor
			&& FindFProperty<FNameProperty>(Actor->GetClass(), ItemNameProperty)
			&& FindFProperty<FIntProperty>(Actor->GetClass(), ItemCountProperty)
			&& Actor->FindComponentByClass<UStaticMeshComponent>()
			&& Actor->FindComponentByClass<USphereComponent>();
	}

	FName LootItem(const AActor* Actor)
	{
		const FNameProperty* Property = FindFProperty<FNameProperty>(Actor->GetClass(), ItemNameProperty);
		return Property ? Property->GetPropertyValue_InContainer(Actor) : NAME_None;
	}

	/** Высота поверхности воды (меш с M_Water) в этой точке; у воды нет простой коллизии, трасса её не видит. */
	float WaterLevel(UWorld* World, const FVector& Spot)
	{
		float Level = -MAX_flt;
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			const UStaticMeshComponent* Component = It->GetStaticMeshComponent();
			const UMaterialInterface* Material = Component && Component->GetNumMaterials() > 0 ? Component->GetMaterial(0) : nullptr;
			if (!Material || !Material->GetName().Contains(TEXT("M_Water")))
			{
				continue;
			}
			const FBox Box = Component->Bounds.GetBox();
			if (Spot.X >= Box.Min.X && Spot.X <= Box.Max.X && Spot.Y >= Box.Min.Y && Spot.Y <= Box.Max.Y && Box.Max.Z - Spot.Z < 250.f)
			{
				Level = FMath::Max<float>(Level, Box.Max.Z);
			}
		}
		return Level;
	}
}

// ---------------------------------------------------------------- компонент

ULootPresentationComponent::ULootPresentationComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

bool ULootPresentationComponent::FindFloor(const FVector& From, FVector& OutFloor) const
{
	// Канал Pawn: считаем полом то, по чему ходит игрок. Живые и подвижные объекты пропускаем.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(LootFloor), false, GetOwner());
	for (int32 Try = 0; Try < 12; ++Try)
	{
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, From, From - FVector(0.f, 0.f, 6000.f), ECC_Pawn, Params))
		{
			return false;
		}
		const UPrimitiveComponent* Component = Hit.GetComponent();
		if (Component && Component->GetCollisionObjectType() == ECC_WorldStatic && !Cast<APawn>(Hit.GetActor()) && !Hit.bStartPenetrating)
		{
			OutFloor = Hit.ImpactPoint;
			return true;
		}
		if (!Component)
		{
			return false;
		}
		Params.AddIgnoredComponent(Component);
	}
	return false;
}

bool ULootPresentationComponent::IsPathClear(const FVector& From, const FVector& To) const
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(LootPath), false, GetOwner());
	for (int32 Try = 0; Try < 8; ++Try)
	{
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Pawn, Params))
		{
			return true;
		}
		const UPrimitiveComponent* Component = Hit.GetComponent();
		if (!Component || (Component->GetCollisionObjectType() == ECC_WorldStatic && !Cast<APawn>(Hit.GetActor())))
		{
			return false;
		}
		Params.AddIgnoredComponent(Component);
	}
	return true;
}

bool ULootPresentationComponent::IsSpotFree(const FVector& Spot) const
{
	const ULootPresentationSubsystem* Subsystem = GetWorld()->GetSubsystem<ULootPresentationSubsystem>();
	const float Spacing = bBossLoot ? 150.f : 105.f;
	for (const TWeakObjectPtr<ULootPresentationComponent>& Other : Subsystem->Active)
	{
		if (Other.IsValid() && Other.Get() != this && FVector::DistSquared(Other->GetLanding(), Spot) < FMath::Square(Spacing))
		{
			return false;
		}
	}
	return true;
}

void ULootPresentationComponent::ChooseLanding(bool bPlacedInLevel)
{
	const FVector Above = Start + FVector(0.f, 0.f, 60.f);
	FVector Base;
	const bool bHasBase = FindFloor(Above, Base);
	if (bPlacedInLevel)
	{
		Landing = bHasBase ? Base : Start;
		return;
	}

	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	FVector ToPlayer = Player ? (Player->GetActorLocation() - Start).GetSafeNormal2D() : FVector::ForwardVector;
	if (ToPlayer.IsNearlyZero())
	{
		ToPlayer = FVector::ForwardVector;
	}

	if (bHasBase)
	{
		// Босс большой: ДНК летит ближе к игроку. Предметы не ложатся друг в друга.
		const float FirstRadius = bBossLoot ? 200.f : 60.f;
		for (int32 Ring = 0; Ring < 3; ++Ring)
		{
			const float Radius = FirstRadius + Ring * 110.f;
			for (int32 Step = 0; Step < 8; ++Step)
			{
				const float Angle = 45.f * ((Step + 1) / 2) * (Step % 2 ? 1.f : -1.f);
				const FVector Target = Above + ToPlayer.RotateAngleAxis(Angle, FVector::UpVector) * Radius;
				FVector Floor;
				if (IsPathClear(Above, Target) && FindFloor(Target, Floor) && FMath::Abs(Floor.Z - Base.Z) < 150.f && IsSpotFree(Floor))
				{
					Landing = Floor;
					return;
				}
			}
		}
		Landing = Base;
		return;
	}

	// Под местом смерти нет пола (край карты, дыра): отдаём предмет к ногам игрока, чтобы он не потерялся.
	FVector PlayerFloor;
	if (Player && FindFloor(Player->GetActorLocation(), PlayerFloor))
	{
		Landing = PlayerFloor;
		return;
	}
	Landing = Start;
}

void ULootPresentationComponent::Setup(bool bPlacedInLevel)
{
	AActor* Owner = GetOwner();
	const ULootPresentationSubsystem* Settings = GetWorld()->GetSubsystem<ULootPresentationSubsystem>();
	Mesh = Owner->FindComponentByClass<UStaticMeshComponent>();
	USphereComponent* Pickup = Owner->FindComponentByClass<USphereComponent>();
	if (!Mesh || !Mesh->GetStaticMesh() || !Pickup || !Settings)
	{
		DestroyComponent();
		return;
	}

	const FName Item = LootItem(Owner);
	bBossLoot = Item == FName(TEXT("FrogDNA")) || Item == FName(TEXT("RatDNA"));
	FLinearColor Color(1.f, 0.72f, 0.25f);
	if (Item == FName(TEXT("FrogDNA"))) Color = FLinearColor(0.3f, 1.f, 0.25f);
	if (Item == FName(TEXT("RatDNA"))) Color = FLinearColor(1.f, 0.25f, 0.4f);

	// Старая логика в BP (физика и свой поворот) больше не нужна: из-за физики предмет проваливался сквозь пол.
	Owner->SetActorTickEnabled(false);
	TInlineComponentArray<UMovementComponent*> Movements(Owner);
	for (UMovementComponent* Movement : Movements)
	{
		Movement->Deactivate();
		Movement->SetComponentTickEnabled(false);
	}
	Mesh->SetSimulatePhysics(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetMobility(EComponentMobility::Movable);

	Start = Mesh->GetComponentLocation();
	const FBoxSphereBounds Bounds = Mesh->GetStaticMesh()->GetBounds();
	MeshCenter = Bounds.Origin;
	const FVector Extent = Bounds.BoxExtent;
	const float Longest = FMath::Max(2.f * Extent.GetMax(), 1.f);
	const float Size = bBossLoot ? Settings->BossItemSize : (bPlacedInLevel ? Settings->PlacedItemSize : Settings->ItemSize);
	Scale = Size / Longest;
	if (Extent.Z < 0.45f * Extent.GetMax())
	{
		// Плоские и длинные предметы ставим под углом, чтобы их было видно сбоку.
		Tilt = Extent.X > Extent.Y ? FQuat(FVector::RightVector, FMath::DegreesToRadians(-50.f)) : FQuat(FVector::ForwardVector, FMath::DegreesToRadians(50.f));
	}
	Mesh->SetWorldScale3D(FVector(Scale));

	Phase = FMath::FRandRange(0.f, 2.f * PI);
	Hover = Settings->HoverHeight + (bBossLoot ? 15.f : 0.f);
	PopTime = bPlacedInLevel ? 0.f : (bBossLoot ? 0.7f : 0.45f);
	ChooseLanding(bPlacedInLevel);
	Landing.Z = FMath::Max(Landing.Z, WaterLevel(GetWorld(), Landing));   // над водой, а не под ней

	if (Settings->GlowStrength > 0.f)
	{
		const float Strength = Settings->GlowStrength * (bBossLoot ? 1.3f : (bPlacedInLevel ? 0.45f : 1.f));
		HaloSize = Size * 1.9f / 100.f;

		static const TCHAR* PlanePath = TEXT("/Game/RiseAboveIt/Loot/SM_Loot_Halo.SM_Loot_Halo");
		static const TCHAR* GlowPath = TEXT("/Game/RiseAboveIt/Loot/M_Loot_Glow.M_Loot_Glow");
		UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, PlanePath);
		UMaterialInterface* Glow = LoadObject<UMaterialInterface>(nullptr, GlowPath);
		if (Plane && Glow)
		{
			Halo = NewObject<UStaticMeshComponent>(Owner, TEXT("LootHalo"));
			Halo->SetStaticMesh(Plane);
			Halo->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Halo->SetGenerateOverlapEvents(false);
			Halo->SetCastShadow(false);
			Halo->SetMobility(EComponentMobility::Movable);
			Halo->SetUsingAbsoluteLocation(true);
			Halo->SetUsingAbsoluteRotation(true);
			Halo->SetUsingAbsoluteScale(true);
			Halo->SetupAttachment(Owner->GetRootComponent());
			Halo->RegisterComponent();
			UMaterialInstanceDynamic* Material = Halo->CreateDynamicMaterialInstance(0, Glow);
			Material->SetVectorParameterValue(TEXT("Color"), Color);
			Material->SetScalarParameterValue(TEXT("Strength"), Strength);
		}

		Light = NewObject<UPointLightComponent>(Owner, TEXT("LootLight"));
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetUsingAbsoluteLocation(true);
		Light->SetUsingAbsoluteScale(true);
		Light->SetupAttachment(Owner->GetRootComponent());
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(0.7f * Strength);
		Light->SetLightColor(Color);
		Light->SetAttenuationRadius(bBossLoot ? 420.f : 230.f);
		Light->SetCastShadows(false);
		Light->MaxDrawDistance = 4000.f;
		Light->MaxDistanceFadeRange = 800.f;
		Light->RegisterComponent();
	}

	// Радиус в мировых см: зона подбора может быть дочерней к увеличенной модели.
	Pickup->SetSphereRadius(Settings->PickupRadius / FMath::Max(Pickup->GetShapeScale(), 0.01f), true);
	TickComponent(0.f, LEVELTICK_All, nullptr);
}

void ULootPresentationComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	if (ThisTickFunction)
	{
		Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	}
	const ULootPresentationSubsystem* Settings = GetWorld()->GetSubsystem<ULootPresentationSubsystem>();
	if (!Mesh || !Settings)
	{
		return;
	}

	Age += DeltaTime;
	const float Pop = PopTime > 0.f ? FMath::Clamp(Age / PopTime, 0.f, 1.f) : 1.f;
	const FVector Rest = Landing + FVector(0.f, 0.f, Hover);
	FVector Center = FMath::Lerp(Start, Rest, Pop);
	Center.Z += FMath::Sin(Pop * PI) * (bBossLoot ? 220.f : 90.f);
	Center.Z += FMath::Sin(Age * 2.2f + Phase) * Settings->BobAmplitude * Pop;

	const float Grow = FMath::InterpEaseOut(0.35f, 1.f, Pop, 2.f);
	const float Spin = FMath::DegreesToRadians(Settings->SpinSpeed) * Age + Phase + (1.f - Pop) * 6.f;
	const FQuat Rotation = FQuat(FVector::UpVector, Spin) * Tilt;
	const FVector Offset = Rotation.RotateVector(MeshCenter * Scale * Grow);
	Mesh->SetWorldTransform(FTransform(Rotation, Center - Offset, FVector(Scale * Grow)));
	if (Mesh != GetOwner()->GetRootComponent())
	{
		if (USceneComponent* Root = GetOwner()->GetRootComponent())
		{
			Root->SetWorldLocation(Center);
			Mesh->SetWorldTransform(FTransform(Rotation, Center - Offset, FVector(Scale * Grow)));
		}
	}

	if (Halo)
	{
		if (const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0))
		{
			const FVector ToCamera = (Camera->GetCameraLocation() - Center).GetSafeNormal();
			const float Pulse = 1.f + 0.06f * FMath::Sin(Age * 3.f + Phase);
			Halo->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(ToCamera).ToQuat(), Center - ToCamera * 20.f, FVector(HaloSize * Grow * Pulse)));
		}
	}
	if (Light)
	{
		Light->SetWorldLocation(Center);
	}
}

// ---------------------------------------------------------------- подсистема

bool ULootPresentationSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void ULootPresentationSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	SpawnHandle = InWorld.AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateUObject(this, &ULootPresentationSubsystem::HandleSpawned));

	TWeakObjectPtr<ULootPresentationSubsystem> WeakThis(this);
	InWorld.GetTimerManager().SetTimerForNextTick([WeakThis]()
	{
		if (!WeakThis.IsValid())
		{
			return;
		}
		TArray<AActor*> Placed;
		for (TActorIterator<AActor> It(WeakThis->GetWorld()); It; ++It)
		{
			if (IsLoot(*It))
			{
				Placed.Add(*It);
			}
		}
		for (AActor* Actor : Placed)
		{
			WeakThis->Present(Actor, true);
		}
	});
}

void ULootPresentationSubsystem::Deinitialize()
{
	if (GetWorld())
	{
		GetWorld()->RemoveOnActorSpawnedHandler(SpawnHandle);
	}
	Active.Reset();
	Super::Deinitialize();
}

void ULootPresentationSubsystem::HandleSpawned(AActor* Actor)
{
	if (!Actor || !FindFProperty<FNameProperty>(Actor->GetClass(), ItemNameProperty))
	{
		return;
	}
	// Следующий кадр: у предмета уже есть компоненты, отработал BeginPlay и заполнены имя и количество.
	TWeakObjectPtr<ULootPresentationSubsystem> WeakThis(this);
	TWeakObjectPtr<AActor> WeakActor(Actor);
	GetWorld()->GetTimerManager().SetTimerForNextTick([WeakThis, WeakActor]()
	{
		if (WeakThis.IsValid() && WeakActor.IsValid())
		{
			WeakThis->Present(WeakActor.Get(), false);
		}
	});
}

void ULootPresentationSubsystem::Present(AActor* Actor, bool bPlacedInLevel)
{
	if (!IsLoot(Actor) || Actor->IsActorBeingDestroyed() || Actor->FindComponentByClass<ULootPresentationComponent>())
	{
		return;
	}
	Active.RemoveAll([](const TWeakObjectPtr<ULootPresentationComponent>& Item) { return !Item.IsValid(); });
	ULootPresentationComponent* Component = NewObject<ULootPresentationComponent>(Actor, TEXT("LootPresentation"));
	Component->RegisterComponent();
	Component->Setup(bPlacedInLevel);
	Active.Add(Component);
}
