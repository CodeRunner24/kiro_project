#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SketchTesterVisual.generated.h"

class ACharacter;
class USkeletalMesh;
class USkeletalMeshComponent;
class UAnimSequence;

// The CC0 Kenney mini-character assets: body/head meshes, the six animations and the scale from their bounds.
USTRUCT()
struct FSketchTesterAssets
{
    GENERATED_BODY()
    UPROPERTY() TObjectPtr<USkeletalMesh> Body;
    UPROPERTY() TObjectPtr<USkeletalMesh> Head;
    UPROPERTY() TMap<FName,TObjectPtr<UAnimSequence>> Anims;
    double Scale=1;  // unscaled model height -> target height
    double MinZ=0;   // lowest bound of the unscaled model (cm); the feet are at -MinZ*Scale
};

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
    // Loads the mini-character assets for any actor (R-31 ghosts use it too). False if the body mesh is not imported.
    static bool LoadAssets(FSketchTesterAssets& Out);
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
    // idle | walk | sprint | jump | fall | die, picked from velocity and floor state.
    static FName PickState(bool bGrounded, const FVector& VelocityCmS, double ZCm);
    static constexpr float MeshYawOffset=-90;  // the imported glTF faces +Y; rotate so it faces +X (the movement direction at yaw 0)
private:
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Head;
    UPROPERTY() TMap<FName,TObjectPtr<UAnimSequence>> Anims;
    FName State;
    float Yaw = 0;
};
