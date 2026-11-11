#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SceneDefinition.h"
#include "SketchEntity.generated.h"

class UStaticMeshComponent;
class UMaterialInterface;
UCLASS()
class SKETCHWORLD_API ASketchEntity : public AActor
{
    GENERATED_BODY()
public:
    ASketchEntity();
    void Configure(const FSketchEntityDefinition& Definition, const FSketchSceneDefinition& Scene,
        UMaterialInterface* Material, UMaterialInterface* RoofMaterial);
    FString SourceId;
    FString Signature;
    UStaticMeshComponent* GetBody() const { return Body; }
    UStaticMeshComponent* GetRoof() const { return Roof; }
private:
    UPROPERTY() TObjectPtr<USceneComponent> SceneRoot;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Secondary;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Roof;
    void Box(UStaticMeshComponent* Component, FVector CenterM, FVector SizeM, bool bCollision, UMaterialInterface* Material);
};
