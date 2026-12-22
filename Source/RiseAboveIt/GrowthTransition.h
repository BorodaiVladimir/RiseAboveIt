#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GrowthTransition.generated.h"

class ACharacter;
class APlayerController;
class UAudioComponent;
class UCameraComponent;
class UMaterialInstanceDynamic;
class UPostProcessComponent;
class USoundBase;

/** Состояние роста, которое переживает смену уровня: картинка продолжается с того же кадра. */
UCLASS()
class RISEABOVEIT_API UGrowthTransitionSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Во сколько раз герой вырос, в удвоениях. Растёт без остановки, по нему движется вся картинка. */
	float Octaves = 0.f;

	/** Первое поколение травинок, которое видно (раньше роста их нет). */
	float FirstLayer = 0.f;

	/** Поворот картинки относительно мира, градусы. */
	float YawOffset = 0.f;

	float ViewYaw = 0.f;
	float ViewPitch = 0.f;
	float ViewFov = 90.f;

	/** Уровень открыт из роста, персонаж нового уровня должен продолжить. */
	bool bArriving = false;

	/** Держит заранее загруженный уровень в памяти до приземления. */
	UPROPERTY()
	TObjectPtr<UObject> Preloaded;

	UPROPERTY()
	TObjectPtr<UAudioComponent> Loop;

private:
	void HandleMapLoaded(UWorld* World);

	FDelegateHandle MapHandle;
};

/** Рост после инъекции: подъём над ареной, полёт на время загрузки и появление на следующей локации. */
UCLASS(Config = Game)
class RISEABOVEIT_API AGrowthTransition : public AActor
{
	GENERATED_BODY()

public:
	AGrowthTransition();

	/** Начать рост. Земля → Канава; Канава и Подвал → экран победы. */
	UFUNCTION(BlueprintCallable, Category = "Rise|Growth")
	static void StartGrowth(AActor* Character);

	/** Продолжить рост на новом уровне (зовётся из BeginPlay персонажа). */
	UFUNCTION(BlueprintCallable, Category = "Rise|Growth")
	static void ArriveFromGrowth(AActor* Character);

	/** Клавиша 5: вколоть инъекцию из инвентаря. Зовётся из Tick персонажа. */
	UFUNCTION(BlueprintCallable, Category = "Rise|Growth")
	static void TickInjectionKey(AActor* Character);

	/** Вколоть инъекцию, если она есть и персонаж свободен. */
	UFUNCTION(BlueprintCallable, Category = "Rise|Growth")
	static bool UseInjection(AActor* Character);

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Подъём над ареной до того, как растущая трава закроет её, сек. */
	UPROPERTY(Config)
	float RiseTime = 4.f;

	/** Сколько минимум длится полёт, даже если уровень уже загружен, сек. */
	UPROPERTY(Config)
	float MinFlightTime = 1.6f;

	/** Появление на новой локации, сек. */
	UPROPERTY(Config)
	float ArriveTime = 2.6f;

	/** Скорость роста в полёте, удвоений в секунду. */
	UPROPERTY(Config)
	float GrowthSpeed = 1.9f;

	/** Через сколько после укола появляется экран победы, сек. */
	UPROPERTY(Config)
	float VictoryDelay = 4.6f;

private:
	enum class EStage : uint8 { Rise, Travel, Arrive, Victory };

	bool Setup(ACharacter* InCharacter);
	void FindClearColumn();
	void BeginPreload();
	void ShowVictory();
	void Finish();
	void PushView(float Pitch, float Fov);
	void PushMaterial(float Cover, float Blades, float LastLayer);
	void SetHudVisible(bool bVisible) const;
	UGrowthTransitionSubsystem* State() const;

	UPROPERTY()
	TObjectPtr<UPostProcessComponent> PostProcess;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> Material;

	UPROPERTY()
	TObjectPtr<ACharacter> Hero;

	UPROPERTY()
	TObjectPtr<APlayerController> Controller;

	UPROPERTY()
	TObjectPtr<UCameraComponent> Camera;

	EStage Stage = EStage::Rise;
	FName Destination;
	FVector Origin = FVector::ZeroVector;
	FVector Drift = FVector::ZeroVector;
	FVector CameraRest = FVector::ZeroVector;
	float Clock = 0.f;
	float StartPitch = 0.f;
	float StartFov = 90.f;
	float StopLayer = 0.f;
	bool bLoaded = false;
	bool bVictoryShown = false;
};
