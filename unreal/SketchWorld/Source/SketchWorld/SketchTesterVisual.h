#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SketchTesterVisual.generated.h"

class ACharacter;
class USkeletalMeshComponent;
class UAnimSequence;

// Visible tester body (R-16): the CC0 Kenney mini-character, attached only in record and play modes.
// Visual only: NoCollision skeletal meshes on top of the unchanged capsule and CharacterMovement.
UCLASS()
class SKETCHWORLD_API USketchTesterVisual : public UActorComponent
{
    GENERATED_BODY()
public:
    USketchTesterVisual();
    // Creates the meshes on the owning character. False (and nothing attached) if the assets are not imported.
    static USketchTesterVisual* Attach(ACharacter* Character);
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
    // idle | walk | sprint | jump | fall | die, picked from velocity and floor state.
    static FName PickState(bool bGrounded, const FVector& VelocityCmS, double ZCm);
private:
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Head;
    UPROPERTY() TMap<FName,TObjectPtr<UAnimSequence>> Anims;
    FName State;
    float Yaw = 0;
};
