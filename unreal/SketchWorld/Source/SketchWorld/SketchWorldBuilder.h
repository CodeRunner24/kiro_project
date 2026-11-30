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
    // Live editor sync (R-15): applies a scene document rebased onto the current revision
    // (base_revision=SceneRevision, scene_revision=SceneRevision+1), like the RL inline reset.
    // Returns compact JSON {success,error,created,updated,unchanged,removed,revision,entity_count}.
    UFUNCTION(BlueprintCallable) FString ApplySceneJsonText(const FString& Json);
    // JSON {revision, entities:[{id, actor_name, label}]}, ids sorted.
    UFUNCTION(BlueprintCallable) FString GetSyncSummary() const;
    // Destroys generated entities, markers and dressing; revision 0; no baseline load.
    UFUNCTION(BlueprintCallable,CallInEditor) void ClearGenerated();
    ASketchEntity* FindEntity(const FString& Id) const;
    int32 GetEntityCount() const { return Entities.Num(); }
    int32 GetSceneRevision() const { return SceneRevision; }
    // Last document applied by ApplySceneJsonText in an editor level (Play In Editor plays it).
    // Also read by capture_editor_view to check which world the editor shows (R-15).
    UFUNCTION(BlueprintCallable) FString GetEditorSyncDocument() const;
    FVector GetSpawnLocation() const { return SpawnLocation; }
    // True when a start point is on water (not on a bridge) or in a house: playtest start_problem's rule.
    static bool IsBlockedStart(const FSketchSceneDefinition& S, const FVector2D& P);
    // Game layer (R-16): builder-owned, NoCollision route markers; not entities.
    const TArray<TObjectPtr<UStaticMeshComponent>>& GetMarkers() const { return Markers; }
    // True exactly once, when the pawn is within 1.5 m (XY) of the route goal; stores the time since the first call.
    bool UpdateGoal(const FVector& PawnLocationCm, double NowS);
    double GetGoalReachTimeS() const { return GoalReachTimeS; }
    // R-33 race: world time (s) when the goal was reached, -1 before.
    double GetGoalReachWorldS() const { return bGoalReached?GoalStartS+GoalReachTimeS:-1; }
    const TArray<FVector2D>& GetRouteM() const { return RouteM; }
    int32 GetReachedCheckpoints() const { return ReachedCheckpoints; }
    int32 GetCollectedItems() const { return CollectedItems; }
    void ResetPlayProgress();
    // R-32: night = dim cold moonlight, low sky light, denser fog on the level's lights; day restores the stored values.
    void ApplyTimeOfDay(bool bNightMode);
    bool IsNight() const { return bNight; }
    virtual void Tick(float DeltaSeconds) override;
protected:
    virtual void BeginPlay() override;
private:
    UPROPERTY() TMap<FString,TObjectPtr<ASketchEntity>> Entities;
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> Boundaries;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Markers;
    TArray<FVector2D> RouteM;
    struct FGameplayMarker { TWeakObjectPtr<ASketchEntity> Actor; bool bCheckpoint; bool bTriggered=false; };
    TArray<FGameplayMarker> GameplayMarkers;
    int32 RequiredCheckpoints=0, ReachedCheckpoints=0, CollectedItems=0;
    double GoalStartS=-1, GoalReachTimeS=-1;
    bool bGoalReached=false;
    // R-32 day values of the level's lights, stored at the first switch to night.
    bool bNight=false;
    struct FDayLight { TWeakObjectPtr<class ULightComponent> Light; float Intensity; FLinearColor Color; };
    struct FDaySky { TWeakObjectPtr<class USkyLightComponent> Sky; float Intensity; };
    struct FDayFog { TWeakObjectPtr<class UExponentialHeightFogComponent> Fog; float Density; FLinearColor Inscattering; };
    TArray<FDayLight> DayLights; TArray<FDaySky> DaySkies; TArray<FDayFog> DayFogs;
    // R-15: true while ApplyJson runs in an editor world; spawned entities and builder parts get RF_Transient,
    // so saving the map never bakes generated content.
    bool bTransientSpawn=false;
    // R-15: key of this builder in the per-process map of editor-synced documents (path without the PIE prefix,
    // so the PIE copy finds the document of its editor builder). Never saved; empty in -game/RL processes.
    FString SyncKey() const;
    EObjectFlags PartFlags() const { return bTransientSpawn?RF_Transient:RF_NoFlags; }
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Dressing;  // outer ground ring + CC0 scatter (R-16), all NoCollision
    UStaticMeshComponent* AddMarker(const TCHAR* Mesh, FVector CenterM, FVector ScaleM, UMaterialInterface* Material);
    void BuildGameLayer(const FSketchSceneDefinition& Scene);
    void BuildSurroundings(const FSketchSceneDefinition& Scene);
    // Backdrop beyond the map (tree line, far hills, long ground) and a mild cinematic grade, so captures do not end
    // at a blue void. Visual only: every part is NoCollision and lies outside the playable area.
    void BuildBackdrop(const FSketchSceneDefinition& Scene, UMaterialInterface* Grass, bool bHaunted);
    void ApplyCinematicLook(bool bNightMode);
    UPROPERTY() TObjectPtr<class UPostProcessComponent> Look;
public:
    const TArray<TObjectPtr<UStaticMeshComponent>>& GetDressing() const { return Dressing; }
    int32 SceneRevision=0;
    FString LastDocument;
    FVector SpawnLocation = FVector(1000,3750,100);
    bool bPerspectiveView = false;   // -SketchCaptureView=perspective: angled 3D view instead of top-down ortho
    void ConfigureCamera(const FVector2D& WorldSizeM);
};
