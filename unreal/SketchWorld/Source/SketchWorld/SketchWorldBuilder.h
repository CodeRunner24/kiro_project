#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SceneDefinition.h"
#include "SketchWorldBuilder.generated.h"

class ASketchEntity;
class UBoxComponent;
UCLASS()
class SKETCHWORLD_API ASketchWorldBuilder : public AActor
{
    GENERATED_BODY()
public:
    ASketchWorldBuilder();
    FSketchApplyResult ApplyJson(const FString& Json);
    FSketchApplyResult LoadScene(const FString& Filename);
    UFUNCTION(BlueprintCallable,CallInEditor) void ApplyBaseline();
    UFUNCTION(BlueprintCallable,CallInEditor) void ApplyRevision();
    UFUNCTION(BlueprintCallable,CallInEditor) void ResetToBaseline();
    ASketchEntity* FindEntity(const FString& Id) const;
    int32 GetEntityCount() const { return Entities.Num(); }
    int32 GetSceneRevision() const { return SceneRevision; }
    FVector GetSpawnLocation() const { return SpawnLocation; }
protected:
    virtual void BeginPlay() override;
private:
    UPROPERTY() TMap<FString,TObjectPtr<ASketchEntity>> Entities;
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> Boundaries;
    int32 SceneRevision=0;
    FString LastDocument;
    FVector SpawnLocation = FVector(1000,3750,100);
    bool bPerspectiveView = false;   // -SketchCaptureView=perspective: angled 3D view instead of top-down ortho
    void ConfigureCamera(const FVector2D& WorldSizeM);
};
