#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Subsystems/WorldSubsystem.h"
#include "LootPresentation.generated.h"

class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;

/** Подача лута: предмет выпрыгивает на пол, парит, крутится и светится. Вешается сам, см. ULootPresentationSubsystem. */
UCLASS()
class RISEABOVEIT_API ULootPresentationComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	ULootPresentationComponent();

	/** Точка, где предмет будет парить (на полу, без высоты парения). */
	FVector GetLanding() const { return Landing; }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	void Setup(bool bPlacedInLevel);

private:
	bool FindFloor(const FVector& From, FVector& OutFloor) const;
	bool IsPathClear(const FVector& From, const FVector& To) const;
	bool IsSpotFree(const FVector& Spot) const;
	void ChooseLanding(bool bPlacedInLevel);

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Halo;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> Light;

	FVector Start = FVector::ZeroVector;
	FVector Landing = FVector::ZeroVector;
	FVector MeshCenter = FVector::ZeroVector;
	FQuat Tilt = FQuat::Identity;
	float Scale = 1.f;
	float HaloSize = 1.f;
	float Hover = 0.f;
	float Age = 0.f;
	float Phase = 0.f;
	float PopTime = 0.f;
	bool bBossLoot = false;
};

/** Находит любой лут (актор с ItemName и ItemCount) и включает ему подачу. Числа меняются в Config/DefaultGame.ini. */
UCLASS(Config = Game)
class RISEABOVEIT_API ULootPresentationSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** Длина обычного предмета, см. */
	UPROPERTY(Config)
	float ItemSize = 80.f;

	/** Длина предметов, разложенных на уровне заранее (лежат кучно), см. */
	UPROPERTY(Config)
	float PlacedItemSize = 55.f;

	/** Длина главного дропа босса (ДНК), см. */
	UPROPERTY(Config)
	float BossItemSize = 125.f;

	/** Высота парения центра предмета над полом, см. */
	UPROPERTY(Config)
	float HoverHeight = 75.f;

	/** Размах левитации вверх-вниз, см. */
	UPROPERTY(Config)
	float BobAmplitude = 9.f;

	/** Скорость вращения, градусов в секунду. */
	UPROPERTY(Config)
	float SpinSpeed = 75.f;

	/** Радиус подбора, см. */
	UPROPERTY(Config)
	float PickupRadius = 95.f;

	/** Яркость ореола и света, 0 — без свечения. */
	UPROPERTY(Config)
	float GlowStrength = 1.f;

	TArray<TWeakObjectPtr<ULootPresentationComponent>> Active;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void HandleSpawned(AActor* Actor);
	void Present(AActor* Actor, bool bPlacedInLevel);

	FDelegateHandle SpawnHandle;
};
