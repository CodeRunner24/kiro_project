#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SceneDefinition.h"
#include "SketchEntity.generated.h"

class UStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;
class UPointLightComponent;
UCLASS()
class SKETCHWORLD_API ASketchEntity : public AActor
{
    GENERATED_BODY()
public:
    ASketchEntity();
    void Configure(const FSketchEntityDefinition& Definition, const FSketchSceneDefinition& Scene,
        UMaterialInterface* Material, UMaterialInterface* RoofMaterial, UMaterialInterface* TrunkMaterial=nullptr, UMaterialInterface* LeavesMaterial=nullptr);
    FString SourceId;
    FString Signature;
    UStaticMeshComponent* GetBody() const { return Body; }
    UStaticMeshComponent* GetRoof() const { return Roof; }
    int32 GetExtraCount() const { return Extra.Num(); }
    const TArray<TObjectPtr<UStaticMeshComponent>>& GetExtras() const { return Extra; }
    static bool PointInPolygon(const TArray<FVector2D>& Polygon, FVector2D Point);  // even-odd rule
    static UStaticMesh* CatalogMesh(const TCHAR* Key);  // application-owned CC0 catalog; nullptr if not imported
    static UMaterialInterface* GroundMaterial(const FString& Variant);  // R-19b lawn/meadow_flowers/dry_grass/autumn, R-32 haunted; nullptr otherwise
    static bool PropBlocks(const FString& Type);         // R-19b: windmill/watermill/well/tent/stall have box collision
    static const TCHAR* HauntedPropKey(int32 Kind, int32 Index);  // R-32: 0 gravestone, 1 candle lantern, 2 pumpkin (catalog key)
private:
    UPROPERTY() TObjectPtr<USceneComponent> SceneRoot;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Secondary;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Roof;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Extra;
    UPROPERTY() TObjectPtr<UPointLightComponent> LocalLight;
    void Box(UStaticMeshComponent* Component, FVector CenterM, FVector SizeM, bool bCollision, UMaterialInterface* Material);
    UStaticMeshComponent* AddAsset(const TCHAR* Key, FVector BaseCenterM, FVector SizeM, double YawDeg, bool bCollision);
    UStaticMeshComponent* AddAssetFit(const TCHAR* Key, FVector BaseCenterM, FVector MaxSizeM, double YawDeg, bool bCollision);
    void AddStrip(const TArray<FVector2D>& LineM, FVector2D OffsetM, bool bClosed);  // NoCollision sand strip along a polyline
    void AddWarmLight(double HeightM, float Lumens, float RadiusM, FVector OffsetM=FVector::ZeroVector);
    UStaticMeshComponent* AddPart(const TCHAR* Mesh, FVector CenterM, FVector ScaleM, FRotator Rotation, bool bCollision, UMaterialInterface* Material);
};
