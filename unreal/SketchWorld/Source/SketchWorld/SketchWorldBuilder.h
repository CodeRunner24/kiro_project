#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SceneDefinition.h"
#include "SketchWorldBuilder.generated.h"

class ASketchEntity;
class UBoxComponent;
class UStaticMeshComponent;
class UMaterialInterface;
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
    // Game layer (R-16): builder-owned, NoCollision route markers; not entities.
    const TArray<TObjectPtr<UStaticMeshComponent>>& GetMarkers() const { return Markers; }
    // True exactly once, when the pawn is within 1.5 m (XY) of the route goal; stores the time since the first call.
    bool UpdateGoal(const FVector& PawnLocationCm, double NowS);
    double GetGoalReachTimeS() const { return GoalReachTimeS; }
    virtual void Tick(float DeltaSeconds) override;
protected:
    virtual void BeginPlay() override;
private:
    UPROPERTY() TMap<FString,TObjectPtr<ASketchEntity>> Entities;
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> Boundaries;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Markers;
    TArray<FVector2D> RouteM;
    double GoalStartS=-1, GoalReachTimeS=-1;
    bool bGoalReached=false;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Dressing;  // outer ground ring + CC0 scatter (R-16), all NoCollision
    UStaticMeshComponent* AddMarker(const TCHAR* Mesh, FVector CenterM, FVector ScaleM, UMaterialInterface* Material);
    void BuildGameLayer(const FSketchSceneDefinition& Scene);
    void BuildSurroundings(const FSketchSceneDefinition& Scene);
public:
    const TArray<TObjectPtr<UStaticMeshComponent>>& GetDressing() const { return Dressing; }
    int32 SceneRevision=0;
    FString LastDocument;
    FVector SpawnLocation = FVector(1000,3750,100);
    bool bPerspectiveView = false;   // -SketchCaptureView=perspective: angled 3D view instead of top-down ortho
    void ConfigureCamera(const FVector2D& WorldSizeM);
};
