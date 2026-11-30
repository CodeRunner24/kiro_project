#include "SketchEntity.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

ASketchEntity::ASketchEntity()
{
    SceneRoot=CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(SceneRoot);
    auto Make=[this](const TCHAR* Name)
    {
        auto* C=CreateDefaultSubobject<UStaticMeshComponent>(Name);
        C->SetupAttachment(SceneRoot); C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        return C;
    };
    Body=Make(TEXT("Body")); Secondary=Make(TEXT("Secondary")); Roof=Make(TEXT("Roof"));
    Tags.Add(TEXT("SketchGenerated"));
}

void ASketchEntity::Box(UStaticMeshComponent* C,FVector Center,FVector Size,bool Collision,UMaterialInterface* Material)
{
    C->SetVisibility(true); C->SetRelativeLocation(Center*100.0);
    // Engine cube is 100 cm across, so one scale unit is one meter.
    C->SetRelativeScale3D(Size);
    C->SetCollisionEnabled(Collision?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);
    C->SetCollisionResponseToAllChannels(ECR_Block); C->SetMaterial(0,Material);
}

namespace
{
// Application-owned catalog of CC0 Kenney models (imported by Scripts/import_assets.py). Models never come from scene data.
const TMap<FString,FString>& AssetCatalog()
{
    static const TMap<FString,FString> C={
        {TEXT("tree"),TEXT("/Game/SketchWorld/Kenney/tree_oak/StaticMeshes/tree_oak.tree_oak")},
        {TEXT("tree_alt"),TEXT("/Game/SketchWorld/Kenney/tree_pineDefaultA/StaticMeshes/tree_pineDefaultA.tree_pineDefaultA")},
        {TEXT("rock"),TEXT("/Game/SketchWorld/Kenney/rock_largeA/StaticMeshes/rock_largeA.rock_largeA")},
        {TEXT("fence"),TEXT("/Game/SketchWorld/Kenney/fence_simple/StaticMeshes/fence_simple.fence_simple")},
        {TEXT("tower"),TEXT("/Game/SketchWorld/Kenney/tower-square-base/StaticMeshes/tower-square-base.tower-square-base")},
        {TEXT("tower_roof"),TEXT("/Game/SketchWorld/Kenney/tower-hexagon-roof/StaticMeshes/tower-hexagon-roof.tower-hexagon-roof")},
        {TEXT("bush"),TEXT("/Game/SketchWorld/Kenney/plant_bush/StaticMeshes/plant_bush.plant_bush")},
        {TEXT("flower"),TEXT("/Game/SketchWorld/Kenney/flower_redA/StaticMeshes/flower_redA.flower_redA")},
        {TEXT("rock_small"),TEXT("/Game/SketchWorld/Kenney/rock_smallA/StaticMeshes/rock_smallA.rock_smallA")},
        // R-19b variants and props (Scripts/import_variants.py, staged CC0 mirror)
        {TEXT("tree_fall"),TEXT("/Game/SketchWorld/Kenney/tree_oak_fall/StaticMeshes/tree_oak_fall.tree_oak_fall")},
        {TEXT("tree_fall_alt"),TEXT("/Game/SketchWorld/Kenney/tree_default_fall/StaticMeshes/tree_default_fall.tree_default_fall")},
        {TEXT("flower_yellow"),TEXT("/Game/SketchWorld/Kenney/flower_yellowA/StaticMeshes/flower_yellowA.flower_yellowA")},
        {TEXT("flower_purple"),TEXT("/Game/SketchWorld/Kenney/flower_purpleA/StaticMeshes/flower_purpleA.flower_purpleA")},
        {TEXT("wheat"),TEXT("/Game/SketchWorld/Kenney/crops_wheatStageB/StaticMeshes/crops_wheatStageB.crops_wheatStageB")},
        {TEXT("tower_hex"),TEXT("/Game/SketchWorld/Kenney/tower-hexagon-base/StaticMeshes/tower-hexagon-base.tower-hexagon-base")},
        {TEXT("windmill"),TEXT("/Game/SketchWorld/Kenney/windmill/StaticMeshes/windmill.windmill")},
        {TEXT("watermill"),TEXT("/Game/SketchWorld/Kenney/watermill/StaticMeshes/watermill.watermill")},
        {TEXT("campfire"),TEXT("/Game/SketchWorld/Kenney/campfire_stones/StaticMeshes/campfire_stones.campfire_stones")},
        {TEXT("tent"),TEXT("/Game/SketchWorld/Kenney/tent_detailedClosed/StaticMeshes/tent_detailedClosed.tent_detailedClosed")},
        {TEXT("lamp"),TEXT("/Game/SketchWorld/Kenney/lantern/StaticMeshes/lantern.lantern")},
        {TEXT("stall"),TEXT("/Game/SketchWorld/Kenney/stall-red/StaticMeshes/stall-red.stall-red")},
        {TEXT("stall_green"),TEXT("/Game/SketchWorld/Kenney/stall-green/StaticMeshes/stall-green.stall-green")},
        {TEXT("stall_plain"),TEXT("/Game/SketchWorld/Kenney/stall/StaticMeshes/stall.stall")},
        {TEXT("market_bench"),TEXT("/Game/SketchWorld/Kenney/stall-bench/StaticMeshes/stall-bench.stall-bench")},
        {TEXT("market_cart"),TEXT("/Game/SketchWorld/Kenney/cart/StaticMeshes/cart.cart")},
        {TEXT("well_stone"),TEXT("/Game/SketchWorld/Kenney/fountain-round/StaticMeshes/fountain-round.fountain-round")},
        {TEXT("tent_open"),TEXT("/Game/SketchWorld/Kenney/tent_detailedOpen/StaticMeshes/tent_detailedOpen.tent_detailedOpen")},
        {TEXT("tent_small"),TEXT("/Game/SketchWorld/Kenney/tent_smallClosed/StaticMeshes/tent_smallClosed.tent_smallClosed")},
        {TEXT("river_grass"),TEXT("/Game/SketchWorld/Kenney/grass_leafsLarge/StaticMeshes/grass_leafsLarge.grass_leafsLarge")},
        {TEXT("pine_wide"),TEXT("/Game/SketchWorld/Kenney/tree_pineDefaultB/StaticMeshes/tree_pineDefaultB.tree_pineDefaultB")},
        {TEXT("oak_dark"),TEXT("/Game/SketchWorld/Kenney/tree_oak_dark/StaticMeshes/tree_oak_dark.tree_oak_dark")},
        {TEXT("rock_round"),TEXT("/Game/SketchWorld/Kenney/rock_largeB/StaticMeshes/rock_largeB.rock_largeB")},
        {TEXT("rock_slab"),TEXT("/Game/SketchWorld/Kenney/rock_largeD/StaticMeshes/rock_largeD.rock_largeD")},
        {TEXT("camp_log"),TEXT("/Game/SketchWorld/Kenney/log_large/StaticMeshes/log_large.log_large")},
        // R-32 haunted variant (Graveyard Kit; import_variants.py with SKETCH_IMPORT_SET=graveyard)
        {TEXT("tree_haunted"),TEXT("/Game/SketchWorld/Kenney/pine-crooked/StaticMeshes/pine-crooked.pine-crooked")},
        {TEXT("tree_haunted_alt"),TEXT("/Game/SketchWorld/Kenney/pine-fall-crooked/StaticMeshes/pine-fall-crooked.pine-fall-crooked")},
        {TEXT("pumpkin"),TEXT("/Game/SketchWorld/Kenney/pumpkin/StaticMeshes/pumpkin.pumpkin")},
        {TEXT("pumpkin_carved"),TEXT("/Game/SketchWorld/Kenney/pumpkin-carved/StaticMeshes/pumpkin-carved.pumpkin-carved")},
        {TEXT("gravestone"),TEXT("/Game/SketchWorld/Kenney/gravestone-round/StaticMeshes/gravestone-round.gravestone-round")},
        {TEXT("gravestone_cross"),TEXT("/Game/SketchWorld/Kenney/gravestone-cross/StaticMeshes/gravestone-cross.gravestone-cross")},
        {TEXT("lantern_candle"),TEXT("/Game/SketchWorld/Kenney/lantern-candle/StaticMeshes/lantern-candle.lantern-candle")}};
    return C;
}

UMaterialInterface* NamedMaterial(const TCHAR* Name)
{
    return LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/SketchWorld/Materials/%s.%s"),Name,Name));
}

// Horizontal scanline slices of a polygon: one rectangle per x-interval per slice (even-odd rule).
TArray<FBox2D> ScanSlices(const TArray<FVector2D>& P,double MaxStep)
{
    TArray<FBox2D> Out; const FBox2D B(P); const double H=B.Max.Y-B.Min.Y; if (H<=0) return Out;
    const int32 N=FMath::Max(1,FMath::CeilToInt(H/FMath::Clamp(H/80.0,0.25,MaxStep))); const double Step=H/N;
    for (int32 I=0;I<N;++I)
    {
        const double Y=B.Min.Y+(I+0.5)*Step; TArray<double> Xs;
        for (int32 K=0;K<P.Num();++K) { const FVector2D A=P[K], C=P[(K+1)%P.Num()]; if ((A.Y>Y)!=(C.Y>Y)) Xs.Add(A.X+(Y-A.Y)*(C.X-A.X)/(C.Y-A.Y)); }
        Xs.Sort();
        for (int32 K=0;K+1<Xs.Num();K+=2) Out.Add(FBox2D(FVector2D(Xs[K],Y-Step*0.51),FVector2D(Xs[K+1],Y+Step*0.51)));
    }
    return Out;
}
}

UMaterialInterface* ASketchEntity::GroundMaterial(const FString& Variant)
{
    if (Variant==TEXT("lawn")) return NamedMaterial(TEXT("M_Lawn"));
    if (Variant==TEXT("meadow_flowers")) return NamedMaterial(TEXT("M_Meadow"));
    if (Variant==TEXT("dry_grass")) return NamedMaterial(TEXT("M_DryGrass"));
    if (Variant==TEXT("autumn")) return NamedMaterial(TEXT("M_Autumn"));
    if (Variant==TEXT("haunted")) return NamedMaterial(TEXT("M_Haunted"));  // R-32
    return nullptr;
}

const TCHAR* ASketchEntity::HauntedPropKey(int32 Kind,int32 Index)
{
    // R-32 haunted dressing (visual only): 0 gravestone, 1 candle lantern, 2 pumpkin; odd indices take the alternative model.
    if (Kind==0) return Index%2?TEXT("gravestone_cross"):TEXT("gravestone");
    if (Kind==1) return TEXT("lantern_candle");
    return Index%2?TEXT("pumpkin_carved"):TEXT("pumpkin");
}

bool ASketchEntity::PropBlocks(const FString& Type)
{
    // R-19b collision rule: building-size props block walking with a simple box; small props are visual only.
    return Type==TEXT("windmill") || Type==TEXT("watermill") || Type==TEXT("well") || Type==TEXT("tent") || Type==TEXT("stall");
}

UStaticMeshComponent* ASketchEntity::AddAssetFit(const TCHAR* Key,FVector Base,FVector MaxSize,double Yaw,bool Collision)
{
    UStaticMesh* Mesh=CatalogMesh(Key); if (!Mesh) return nullptr;
    const FVector Ext=Mesh->GetBoundingBox().GetSize();
    const double S=FMath::Min3(MaxSize.X*100/FMath::Max(Ext.X,1.),MaxSize.Y*100/FMath::Max(Ext.Y,1.),MaxSize.Z*100/FMath::Max(Ext.Z,1.));
    return AddAsset(Key,Base,Ext/100.0*S,Yaw,Collision);  // uniform scale: keeps the model's proportions inside the box
}

namespace
{

// River center x at height y by linear interpolation along a centerline with increasing y.
double RiverXAt(const TArray<FVector2D>& P,double Y)
{
    if (Y<=P[0].Y) return P[0].X;
    for (int32 I=0;I+1<P.Num();++I)
        if (Y<=P[I+1].Y) return FMath::Lerp(P[I].X,P[I+1].X,(Y-P[I].Y)/FMath::Max(P[I+1].Y-P[I].Y,1e-9));
    return P.Last().X;
}

// Shoelace formula (absolute area in m^2).
double PolygonArea(const TArray<FVector2D>& P)
{
    double A=0;
    for (int32 I=0;I<P.Num();++I) { const FVector2D& U=P[I]; const FVector2D& V=P[(I+1)%P.Num()]; A+=U.X*V.Y-V.X*U.Y; }
    return FMath::Abs(A)/2;
}
}

bool ASketchEntity::PointInPolygon(const TArray<FVector2D>& P,FVector2D Q)
{
    bool In=false;
    for (int32 I=0,J=P.Num()-1;I<P.Num();J=I++)
        if ((P[I].Y>Q.Y)!=(P[J].Y>Q.Y) && Q.X<(P[J].X-P[I].X)*(Q.Y-P[I].Y)/(P[J].Y-P[I].Y)+P[I].X) In=!In;
    return In;
}

UStaticMesh* ASketchEntity::CatalogMesh(const TCHAR* Key)
{
    const FString* Path=AssetCatalog().Find(Key);
    return Path?LoadObject<UStaticMesh>(nullptr,**Path):nullptr;
}

UStaticMeshComponent* ASketchEntity::AddAsset(const TCHAR* Key,FVector Base,FVector Size,double Yaw,bool Collision)
{
    UStaticMesh* Mesh=CatalogMesh(Key);
    if (!Mesh) return nullptr;  // caller falls back to a primitive
    const FBox B=Mesh->GetBoundingBox(); const FVector Ext=B.GetSize();
    const FVector Scale(Size.X*100/FMath::Max(Ext.X,1.),Size.Y*100/FMath::Max(Ext.Y,1.),Size.Z*100/FMath::Max(Ext.Z,1.));
    auto* C=NewObject<UStaticMeshComponent>(this);
    C->SetStaticMesh(Mesh); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(SceneRoot); C->RegisterComponent();
    const FRotator R(0,Yaw,0);
    // Put the mesh bottom-center on Base regardless of the model pivot.
    const FVector MeshOffset=R.RotateVector(FVector(-(B.Min.X+B.Max.X)/2*Scale.X,-(B.Min.Y+B.Max.Y)/2*Scale.Y,-B.Min.Z*Scale.Z));
    C->SetRelativeLocation(Base*100.0+MeshOffset); C->SetRelativeRotation(R); C->SetRelativeScale3D(Scale);
    C->SetCollisionEnabled(Collision?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);
    Extra.Add(C); return C;
}

void ASketchEntity::AddStrip(const TArray<FVector2D>& Line,FVector2D OffsetM,bool bClosed)
{
    auto* Sand=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Sand.M_Sand"));  // Scripts/setup_visuals.py
    if (!Sand) Sand=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Mud.M_Mud"));
    const int32 N=Line.Num(); if (N<2) return;
    // Lake strips sit just above the water surface (top z 0.06); river strips just above the terrain top (z 0).
    const double Z=bClosed?0.068:0.006, Thick=0.012, Width=0.8;
    for (int32 I=0;I<(bClosed?N:N-1);++I)
    {
        const FVector2D A=Line[I]+OffsetM, B=Line[(I+1)%N]+OffsetM, D=B-A; const double L=D.Size(); if (L<0.01) continue;
        AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector((A.X+B.X)/2,(A.Y+B.Y)/2,Z),FVector(L+Width,Width,Thick),
            FRotator(0,FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X)),0),false,Sand);
    }
}

UStaticMeshComponent* ASketchEntity::AddPart(const TCHAR* Mesh,FVector Center,FVector Scale,FRotator Rotation,bool Collision,UMaterialInterface* Material)
{
    auto* C=NewObject<UStaticMeshComponent>(this);
    C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
    C->SetMobility(EComponentMobility::Movable);
    C->SetupAttachment(SceneRoot); C->RegisterComponent();
    C->SetRelativeLocation(Center*100.0); C->SetRelativeRotation(Rotation); C->SetRelativeScale3D(Scale);
    C->SetCollisionEnabled(Collision?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);
    C->SetCollisionResponseToAllChannels(ECR_Block); if (Material) C->SetMaterial(0,Material);
    Extra.Add(C); return C;
}

void ASketchEntity::AddWarmLight(double HeightM, float Lumens, float RadiusM, FVector OffsetM)
{
    LocalLight=NewObject<UPointLightComponent>(this);
    LocalLight->SetMobility(EComponentMobility::Movable);
    LocalLight->SetupAttachment(SceneRoot);
    LocalLight->SetRelativeLocation((OffsetM+FVector(0,0,HeightM))*100);
    LocalLight->SetIntensityUnits(ELightUnits::Lumens);
    LocalLight->SetIntensity(Lumens);
    LocalLight->SetAttenuationRadius(RadiusM*100);
    LocalLight->SetLightColor(FLinearColor(1.0f,0.46f,0.18f));
    LocalLight->SetCastShadows(false);
    LocalLight->RegisterComponent();
}

void ASketchEntity::Configure(const FSketchEntityDefinition& E,const FSketchSceneDefinition& S,UMaterialInterface* Material,UMaterialInterface* RoofMaterial,UMaterialInterface* TrunkMaterial,UMaterialInterface* LeavesMaterial)
{
    SourceId=E.Id; Tags.AddUnique(FName(*FString::Printf(TEXT("sourceId:%s"),*E.Id)));
#if WITH_EDITOR
    SetActorLabel(E.Id);
#endif
    SetActorLocation(FVector::ZeroVector); SetActorRotation(FRotator::ZeroRotator); SetActorScale3D(FVector::OneVector);
    // R-19b variants that only swap a material; geometry and collision are unchanged.
    if (UMaterialInterface* G=E.Type==TEXT("terrain")?GroundMaterial(E.Variant):nullptr) Material=G;
    if ((E.Type==TEXT("house") || E.Type==TEXT("bridge")) && !E.Variant.IsEmpty())
        if (UMaterialInterface* V=NamedMaterial(E.Variant==TEXT("wood") || E.Variant==TEXT("timber_gable")?TEXT("M_Wood"):
            E.Variant==TEXT("stone") || E.Variant==TEXT("stone_gable")?TEXT("M_Stone"):TEXT("M_Brick"))) Material=V;
    if (E.Type==TEXT("bridge") && E.Variant==TEXT("stone")) TrunkMaterial=Material;  // stone railings
    if (E.Type==TEXT("road") && !E.Variant.IsEmpty())
        if (UMaterialInterface* V=NamedMaterial(E.Variant==TEXT("cobble")?TEXT("M_Cobble"):TEXT("M_Mud"))) Material=V;
    for (auto* C:{Body.Get(),Secondary.Get(),Roof.Get()}) { C->SetVisibility(false); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
    for (auto& C:Extra) if (IsValid(C)) C->DestroyComponent();
    Extra.Reset();
    if (IsValid(LocalLight)) LocalLight->DestroyComponent();
    LocalLight=nullptr;
    if (E.Type==TEXT("terrain"))
    {
        const auto* R=S.Entities.FindByPredicate([](const auto& V){return V.Type==TEXT("river");});
        if (!R)
        {
            Box(Body,FVector(E.CenterM.X,E.CenterM.Y,-E.SizeM.Z/2),E.SizeM,true,Material);
        }
        else if (R->PathM.Num()>=2)
        {
            // Curved river (R-12): horizontal slices of collision boxes whose gap follows the centerline.
            const double W=S.WorldSizeM.X, H=S.WorldSizeM.Y, Hw=R->WidthM/2;
            const int32 N=FMath::Max(1,FMath::CeilToInt(H/FMath::Clamp(H/160.0,0.25,2.0)));
            const double Step=H/N;
            for (int32 I=0;I<N;++I)
            {
                const double Mid=(I+0.5)*Step, X=RiverXAt(R->PathM,Mid), SliceY=Step*1.02;  // 2% overlap avoids seams
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector((X-Hw)/2,Mid,-E.SizeM.Z/2),FVector(X-Hw,SliceY,E.SizeM.Z),FRotator::ZeroRotator,true,Material);
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector((X+Hw+W)/2,Mid,-E.SizeM.Z/2),FVector(W-(X+Hw),SliceY,E.SizeM.Z),FRotator::ZeroRotator,true,Material);
            }
        }
        else
        {
            const double Left=R->CenterM.X-R->SizeM.X/2, Right=R->CenterM.X+R->SizeM.X/2;
            Box(Body,FVector(Left/2,S.WorldSizeM.Y/2,-E.SizeM.Z/2),FVector(Left,S.WorldSizeM.Y,E.SizeM.Z),true,Material);
            Box(Secondary,FVector((Right+S.WorldSizeM.X)/2,S.WorldSizeM.Y/2,-E.SizeM.Z/2),FVector(S.WorldSizeM.X-Right,S.WorldSizeM.Y,E.SizeM.Z),true,Material);
        }
    }
    else if (E.Type==TEXT("river"))
    {
        // Water body below the surface (R-16): fills the gap from z -0.5 to -6 m so a fall reads as falling into water.
        // NoCollision, so traces still find the gap and the RL fall rule (z < -0.5 m) is unchanged.
        if (E.PathM.Num()>=2)
            for (int32 I=0;I+1<E.PathM.Num();++I)
            {
                const FVector2D A=E.PathM[I], B=E.PathM[I+1], D=B-A; const double L=D.Size();
                const FRotator R(0,FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X)),0);
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector((A.X+B.X)/2,(A.Y+B.Y)/2,-0.4),FVector(L+E.WidthM*0.5,E.WidthM,0.2),R,false,Material);
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector((A.X+B.X)/2,(A.Y+B.Y)/2,-3.25),FVector(L+E.WidthM*0.5,E.WidthM,5.5),R,false,Material);
            }
        else
        {
            Box(Body,FVector(E.CenterM.X,E.CenterM.Y,-0.4),FVector(E.SizeM.X,E.SizeM.Y,0.2),false,Material);
            AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(E.CenterM.X,E.CenterM.Y,-3.25),FVector(E.SizeM.X,E.SizeM.Y,5.5),FRotator::ZeroRotator,false,Material);
        }
        // Sand bank strips (visual, NoCollision) centered on both bank lines; they also hide the stair-stepped
        // edges of the curved-river terrain slices.
        const TArray<FVector2D> Line=E.PathM.Num()>=2?E.PathM:TArray<FVector2D>{FVector2D(E.CenterM.X,0),FVector2D(E.CenterM.X,S.WorldSizeM.Y)};
        const double Hw=E.PathM.Num()>=2?E.WidthM/2:E.SizeM.X/2;
        for (const double Side:{-1.0,1.0}) AddStrip(Line,FVector2D(Side*Hw,0),false);
        const bool ReedBanks=E.PathM.Num()>=2 || S.Entities.ContainsByPredicate([](const auto& P)
        { return P.Type==TEXT("tent") || P.Type==TEXT("campfire"); });
        FRandomStream Reeds(static_cast<int32>(GetTypeHash(E.Id)));
        for (const double Side:{-1.0,1.0})
            for (double Y=1.0;ReedBanks && Y<S.WorldSizeM.Y-1.0;Y+=Reeds.FRandRange(1.4,3.0))
            {
                const double X=RiverXAt(Line,Y)+Side*(Hw+Reeds.FRandRange(0.4,0.9));
                const bool NearDeck=S.Entities.ContainsByPredicate([X,Y](const auto& B)
                {
                    if (B.Type!=TEXT("bridge")) return false;
                    const FVector2D Local=FVector2D(X-B.CenterM.X,Y-B.CenterM.Y).GetRotated(-B.YawDeg);
                    return FMath::Abs(Local.X)<B.SizeM.X/2+1.3 && FMath::Abs(Local.Y)<B.SizeM.Y/2+1.0;
                });
                if (!NearDeck && X>0.1 && X<S.WorldSizeM.X-0.1)
                    AddAsset(TEXT("river_grass"),FVector(X,Y,0),FVector(0.65,0.6,Reeds.FRandRange(0.25,0.55)),
                        Reeds.FRandRange(0,360),false);
            }
    }
    else if (E.Type==TEXT("house"))
    {
        // Actor at the footprint center so yaw rotates the whole house.
        SetActorLocation(FVector(E.CenterM.X,E.CenterM.Y,0)*100.0); SetActorRotation(FRotator(0,E.YawDeg,0));
        Box(Body,FVector(0,0,E.CenterM.Z+E.SizeM.Z/2),E.SizeM,true,Material);
        Box(Roof,FVector(0,0,E.CenterM.Z+E.SizeM.Z+0.25),FVector(E.SizeM.X+0.8,E.SizeM.Y+0.8,0.5),true,RoofMaterial);
        // Visual details only (R-16), NoCollision: a door and two windows on the +Y face, a chimney on the roof.
        // Body and Roof stay unchanged, so roof overrides (R-04) and walking collision are as before.
        auto* Stone=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Stone.M_Stone"));
        const double Face=E.SizeM.Y/2+0.05, Z0=E.CenterM.Z, DoorH=FMath::Min(2.1,E.SizeM.Z*0.7);
        AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(0,Face,Z0+DoorH/2),FVector(FMath::Min(1.1,E.SizeM.X*0.3),0.1,DoorH),FRotator::ZeroRotator,false,TrunkMaterial?TrunkMaterial:Material);
        const double WinZ=Z0+FMath::Min(E.SizeM.Z*0.6,DoorH*0.8), WinS=FMath::Min(1.0,E.SizeM.Z*0.3);
        for (const double Side:{-1.0,1.0})
            AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(Side*E.SizeM.X*0.3,Face,WinZ),FVector(FMath::Min(WinS,E.SizeM.X*0.2),0.1,WinS),FRotator::ZeroRotator,false,Stone?Stone:Material);
        if (E.Variant==TEXT("timber_gable") || E.Variant==TEXT("stone_gable"))
        {
            Roof->SetVisibility(false);
            const double Run=E.SizeM.Y/2+0.38, Tilt=E.Variant==TEXT("timber_gable")?28:38;
            const double Rise=Run*FMath::Tan(FMath::DegreesToRadians(Tilt));
            for (const double Side:{-1.0,1.0})
            {
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(0,Side*Run/2,Z0+E.SizeM.Z+Rise/2),
                    FVector(E.SizeM.X+0.75,FMath::Sqrt(Run*Run+Rise*Rise)+0.12,0.17),FRotator(0,0,Side*Tilt),false,RoofMaterial);
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(Side*E.SizeM.X*0.46,Face,Z0+E.SizeM.Z*0.5),
                    FVector(0.15,0.14,E.SizeM.Z),FRotator::ZeroRotator,false,TrunkMaterial?TrunkMaterial:Material);
            }
        }
        AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(E.SizeM.X*0.25,-E.SizeM.Y*0.2,Z0+E.SizeM.Z+0.5+0.6),FVector(0.7,0.7,1.2),FRotator::ZeroRotator,false,Material);
    }
    else if (E.Type==TEXT("bridge"))
    {
        SetActorLocation(FVector(E.CenterM.X,E.CenterM.Y,0)*100.0); SetActorRotation(FRotator(0,E.YawDeg,0));
        Box(Body,FVector(0,0,E.CenterM.Z-E.SizeM.Z/2),E.SizeM,true,Material);
        // R-20: visual deck top over the full deck length, 0.03 m above the collision top (above the terrain top z 0 and the
        // river's 0.012 m sand strips), NoCollision. Before, the deck over land was coplanar with the terrain and hidden
        // (experiments/bridge_length_r20). Collision is unchanged, so walking physics and RL sensors see the same deck.
        AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(0,0,E.CenterM.Z+0.015),FVector(E.SizeM.X,E.SizeM.Y,0.03),FRotator::ZeroRotator,false,Material);
        const bool StoneDeck=E.Variant==TEXT("stone") || E.Material==TEXT("stone");
        const int32 Boards=FMath::Clamp(FMath::RoundToInt(E.SizeM.X/(StoneDeck?0.70:0.38)),1,96);
        const double Board=E.SizeM.X/Boards;
        auto* Accents=NamedMaterial(StoneDeck?TEXT("M_Cobble"):TEXT("M_Wood"));
        for (int32 I=0;I<Boards;++I)
            AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(-E.SizeM.X/2+(I+0.5)*Board,0,E.CenterM.Z+0.036),
                FVector(Board*0.92,E.SizeM.Y,0.025),FRotator::ZeroRotator,false,I%5==0 && Accents?Accents:Material);
        // Visual railings only (no collision): the RL sensors and walking physics see the same deck as before.
        for (const double Side:{-1.0,1.0})
        {
            AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(0,Side*(E.SizeM.Y/2-0.08),0.55),FVector(E.SizeM.X,0.12,0.1),FRotator::ZeroRotator,false,TrunkMaterial?TrunkMaterial:Material);
            for (double P=-E.SizeM.X/2+0.3;P<=E.SizeM.X/2-0.29;P+=1.5)
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(P,Side*(E.SizeM.Y/2-0.08),0.28),FVector(0.12,0.12,0.56),FRotator::ZeroRotator,false,TrunkMaterial?TrunkMaterial:Material);
        }
    }
    else if (E.Type==TEXT("forest"))
    {
        // Deterministic per-entity seed: unrelated revisions never reshuffle the trees.
        FRandomStream R(static_cast<int32>(GetTypeHash(E.Id)));
        const bool Drawn=E.TreePointsM.Num()>0;  // drawn trees are placed exactly where they were drawn
        const bool Outline=!Drawn && E.OutlineM.Num()>=3;  // schema 3 polygon footprint (R-13)
        FBox2D OB(E.OutlineM);
        int32 Count=Drawn?E.TreePointsM.Num():FMath::Clamp(FMath::RoundToInt(E.SizeM.X*E.SizeM.Y/10.0),3,80);
        if (Outline) Count=FMath::Clamp(FMath::RoundToInt(PolygonArea(E.OutlineM)/10.0),3,80);
        for (int32 I=0,Tries=0;I<Count && Tries<Count*(Outline?60:20);++Tries)
        {
            const double U=R.FRandRange(-1,1), V=R.FRandRange(-1,1);
            if (!Drawn && !Outline && U*U+V*V>1) continue;  // stay inside the footprint ellipse
            FVector P=Drawn?FVector(E.TreePointsM[I].X,E.TreePointsM[I].Y,0):FVector(E.CenterM.X+U*(E.SizeM.X/2-0.8),E.CenterM.Y+V*(E.SizeM.Y/2-0.8),0);
            if (Outline)
            {
                // Uniform in the outline bbox shrunk by 0.8 m; keep only points inside the polygon.
                const FVector2D C=OB.GetCenter(), Half=OB.GetExtent()-FVector2D(0.8,0.8);
                P=FVector(C.X+U*FMath::Max(Half.X,0.0),C.Y+V*FMath::Max(Half.Y,0.0),0);
                if (!PointInPolygon(E.OutlineM,FVector2D(P.X,P.Y))) continue;
            }
            const double H=R.FRandRange(3.0,5.5), Crown=R.FRandRange(2.0,3.4);
            // Collision stays a simple trunk cylinder (RL sensors see the same obstacle); the visual is a CC0 model if imported.
            auto* Trunk=AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),P+FVector(0,0,H/2),FVector(0.35,0.35,H),FRotator::ZeroRotator,true,TrunkMaterial?TrunkMaterial:Material);
            const bool Pick=R.FRand()<0.5;  // drawn once per tree, so the default (mixed) look keeps its old random sequence
            const TCHAR* Key=E.Variant==TEXT("oak")?(Pick?TEXT("tree"):TEXT("oak_dark")):
                E.Variant==TEXT("pine")?(Pick?TEXT("tree_alt"):TEXT("pine_wide")):
                E.Variant==TEXT("autumn")?(Pick?TEXT("tree_fall"):TEXT("tree_fall_alt")):
                E.Variant==TEXT("haunted")?(Pick?TEXT("tree_haunted"):TEXT("tree_haunted_alt")):(Pick?TEXT("tree"):TEXT("tree_alt"));  // R-32
            if (AddAsset(Key,P,FVector(Crown*1.25,Crown*1.25,H+Crown),R.FRandRange(0,360),false)) Trunk->SetVisibility(false);
            else AddPart(TEXT("/Engine/BasicShapes/Sphere.Sphere"),P+FVector(0,0,H+Crown*0.3),FVector(Crown,Crown,Crown*0.9),FRotator::ZeroRotator,false,LeavesMaterial?LeavesMaterial:Material);
            ++I;
        }
    }
    else if (E.Type==TEXT("rock") || E.Type==TEXT("tower"))
    {
        SetActorLocation(FVector(E.CenterM.X,E.CenterM.Y,0)*100.0); SetActorRotation(FRotator(0,E.YawDeg,0));
        Box(Body,FVector(0,0,E.SizeM.Z/2),E.SizeM,true,Material); // collision + fallback look
        const bool IsTower=E.Type==TEXT("tower");
        const double BaseH=IsTower?E.SizeM.Z*0.8:E.SizeM.Z;
        const TCHAR* Key=IsTower?(E.Variant==TEXT("hexagon")?TEXT("tower_hex"):TEXT("tower")):
            E.Variant==TEXT("round")?TEXT("rock_round"):E.Variant==TEXT("slab")?TEXT("rock_slab"):TEXT("rock");
        if (auto* Model=AddAsset(Key,FVector::ZeroVector,FVector(E.SizeM.X,E.SizeM.Y,BaseH),0,false))
        {
            Body->SetVisibility(false);
            // The tower body takes the catalog material (M_Stone is a mid grey since setup_visuals.py; the kit colormap's
            // light beige read as white). The roof keeps the Castle Kit colormap (bound by setup_visuals.py).
            if (IsTower) for (int32 M=0;M<Model->GetNumMaterials();++M) Model->SetMaterial(M,Material);
            if (IsTower) AddAsset(TEXT("tower_roof"),FVector(0,0,BaseH),FVector(E.SizeM.X*1.1,E.SizeM.Y*1.1,E.SizeM.Z*0.35),0,false);
        }
    }
    else if (E.Type==TEXT("lake") && E.OutlineM.Num()>=3)
    {
        // Outline lake (R-13): horizontal slices; per polygon x-interval a water box and an inset invisible shore collider.
        const FBox2D OB(E.OutlineM); const double BH=OB.Max.Y-OB.Min.Y;
        const int32 N=FMath::Max(1,FMath::CeilToInt(BH/FMath::Clamp(BH/80.0,0.25,1.0)));
        const double Step=BH/N;
        for (int32 I=0;I<N;++I)
        {
            const double Y=OB.Min.Y+(I+0.5)*Step;
            TArray<double> Xs;
            for (int32 K=0;K<E.OutlineM.Num();++K)
            {
                const FVector2D A=E.OutlineM[K], B=E.OutlineM[(K+1)%E.OutlineM.Num()];
                if ((A.Y>Y)!=(B.Y>Y)) Xs.Add(A.X+(Y-A.Y)*(B.X-A.X)/(B.Y-A.Y));
            }
            Xs.Sort();
            for (int32 K=0;K+1<Xs.Num();K+=2)
            {
                const double X0=Xs[K], X1=Xs[K+1];
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector((X0+X1)/2,Y,0.03),FVector(X1-X0,Step*1.02,0.06),FRotator::ZeroRotator,false,Material);
                if (X1-X0>0.8)
                    AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector((X0+X1)/2,Y,0.75),FVector(X1-X0-0.8,Step*1.02,1.5),FRotator::ZeroRotator,true,Material)->SetVisibility(false);
            }
        }
        AddStrip(E.OutlineM,FVector2D::ZeroVector,true);  // sand shore along the outline hides the slice steps (visual only)
    }
    else if (E.Type==TEXT("lake"))
    {
        // Lakes block walking at the shore (invisible collider) and show a water disc; terrain stays continuous.
        AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),FVector(E.CenterM.X,E.CenterM.Y,0.03),FVector(E.SizeM.X,E.SizeM.Y,0.06),FRotator::ZeroRotator,false,Material);
        auto* Shore=AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),FVector(E.CenterM.X,E.CenterM.Y,0.75),FVector(E.SizeM.X*0.92,E.SizeM.Y*0.92,1.5),FRotator::ZeroRotator,true,Material);
        Shore->SetVisibility(false);
    }
    else if (E.Type==TEXT("meadow") || E.Type==TEXT("field") || E.Type==TEXT("sand"))
    {
        // R-19b ground region: a thin NoCollision layer on the terrain (walking collision stays the terrain), plus scatter.
        TArray<FVector2D> Poly=E.OutlineM;
        if (Poly.Num()<3)
        {
            const double X0=E.CenterM.X-E.SizeM.X/2, X1=E.CenterM.X+E.SizeM.X/2, Y0=E.CenterM.Y-E.SizeM.Y/2, Y1=E.CenterM.Y+E.SizeM.Y/2;
            Poly={FVector2D(X0,Y0),FVector2D(X1,Y0),FVector2D(X1,Y1),FVector2D(X0,Y1)};
        }
        UMaterialInterface* RM=E.Type==TEXT("sand")?NamedMaterial(TEXT("M_Sand")):E.Type==TEXT("field")?NamedMaterial(TEXT("M_Field")):
            GroundMaterial(E.Variant.IsEmpty()?FString(TEXT("meadow_flowers")):E.Variant);
        for (const FBox2D& B:ScanSlices(Poly,0.5))
            AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(B.GetCenter().X,B.GetCenter().Y,0.01),FVector(B.GetSize().X,B.GetSize().Y,0.02),
                FRotator::ZeroRotator,false,RM?RM:Material);
        FRandomStream R(static_cast<int32>(GetTypeHash(E.Id)));
        const FBox2D OB(Poly); const double Area=PolygonArea(Poly);
        const bool Flowers=E.Type==TEXT("meadow") && (E.Variant.IsEmpty() || E.Variant==TEXT("meadow_flowers"));
        const bool Wheat=E.Type==TEXT("field");
        if (Wheat)
        {
            // Low visual edging follows the actual drawn outline; the field stays walkable.
            auto* Edge=NamedMaterial(TEXT("M_Wood"));
            for (int32 I=0;I<Poly.Num();++I)
            {
                const FVector2D A=Poly[I], B=Poly[(I+1)%Poly.Num()], D=B-A, Mid=(A+B)/2;
                if (D.Size()<0.1) continue;
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(Mid.X,Mid.Y,0.045),FVector(D.Size(),0.18,0.08),
                    FRotator(0,FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X)),0),false,Edge?Edge:Material);
            }
        }
        const bool Haunted=E.Type==TEXT("meadow") && E.Variant==TEXT("haunted");  // R-32: gravestones, candles, pumpkins
        const int32 Count=Wheat?FMath::Clamp(FMath::RoundToInt(Area/1.2),6,200):Flowers?FMath::Clamp(FMath::RoundToInt(Area/2.5),6,150):
            Haunted?FMath::Clamp(FMath::RoundToInt(Area/6.0),4,60):0;
        const TCHAR* FlowerKeys[]={TEXT("flower"),TEXT("flower_yellow"),TEXT("flower_purple")};
        for (int32 I=0,Tries=0;I<Count && Tries<Count*20;++Tries)
        {
            const FVector2D Q(R.FRandRange(OB.Min.X,OB.Max.X),R.FRandRange(OB.Min.Y,OB.Max.Y));
            const int32 K=R.RandRange(0,2); const double Yaw=R.FRandRange(0,360);
            if (!PointInPolygon(Poly,Q)) continue;
            ++I;
            if (Wheat) AddAssetFit(TEXT("wheat"),FVector(Q.X,Q.Y,0.02),FVector(1.2,1.2,0.9),Yaw,false);
            else if (Haunted) AddAssetFit(HauntedPropKey(K,I),FVector(Q.X,Q.Y,0.02),FVector(1.2,1.2,K==0?1.1:K==1?0.5:0.6),Yaw,false);
            else AddAssetFit(FlowerKeys[K],FVector(Q.X,Q.Y,0.02),FVector(1,1,R.FRandRange(0.35,0.55)),Yaw,false);
        }
    }
    else if (E.Type==TEXT("windmill") || E.Type==TEXT("watermill") || E.Type==TEXT("well") || E.Type==TEXT("campfire") ||
             E.Type==TEXT("tent") || E.Type==TEXT("lamp") || E.Type==TEXT("stall"))
    {
        // R-19b point props. Collision rule (spec R-19b.7): PropBlocks types get the footprint box, the rest is visual only.
        SetActorLocation(E.CenterM*100.0);
        SetActorRotation(FRotator(0,E.YawDeg,0));
        const bool Blocks=PropBlocks(E.Type);
        Box(Body,FVector(0,0,E.SizeM.Z/2),E.SizeM,Blocks,Material);  // collision (blocking props) and fallback look
        if (E.Type==TEXT("well"))
        {
            // Use a stone basin and build a roof and well hardware around it.
            auto* Stone=NamedMaterial(TEXT("M_Stone")); auto* Water=NamedMaterial(TEXT("M_Water"));
            const double D=FMath::Min(E.SizeM.X,E.SizeM.Y), Hs=FMath::Min(0.9,E.SizeM.Z*0.4);
            if (!AddAsset(TEXT("well_stone"),FVector::ZeroVector,FVector(D,D,Hs),0,false))
                AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),FVector(0,0,Hs/2),FVector(D,D,Hs),FRotator::ZeroRotator,false,Stone?Stone:Material);
            AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),FVector(0,0,Hs+0.01),FVector(D*0.75,D*0.75,0.02),FRotator::ZeroRotator,false,Water?Water:Material);
            for (const double Side:{-1.0,1.0})
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(Side*D*0.42,0,E.SizeM.Z*0.5),FVector(0.12,0.12,E.SizeM.Z),FRotator::ZeroRotator,false,TrunkMaterial?TrunkMaterial:Material);
            auto* Wood=TrunkMaterial?TrunkMaterial:Material;
            AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),FVector(0,0,E.SizeM.Z*0.7),FVector(0.13,0.13,D*0.86),
                FRotator(90,0,0),false,Wood);
            AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),FVector(0,0,Hs+0.17),FVector(0.22,0.22,0.22),
                FRotator::ZeroRotator,false,Wood);
            for (const double Side:{-1.0,1.0})
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(0,Side*D*0.21,E.SizeM.Z+0.12),
                    FVector(D*1.05,D*0.49,0.12),FRotator(0,0,Side*25),false,RoofMaterial);
            Body->SetVisibility(false);
        }
        else if (E.Type==TEXT("windmill") || E.Type==TEXT("watermill"))
        {
            // The Fantasy Town models are only the rotor / water wheel (they mount on kit walls): add a primitive building.
            const double D=FMath::Min(E.SizeM.X,E.SizeM.Y), Z=E.SizeM.Z;
            if (E.Type==TEXT("windmill"))
            {
                AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),FVector(0,0,Z*0.35),FVector(D*0.7,D*0.7,Z*0.7),FRotator::ZeroRotator,false,Material);
                AddPart(TEXT("/Engine/BasicShapes/Cone.Cone"),FVector(0,0,Z*0.82),FVector(D*0.85,D*0.85,Z*0.25),FRotator::ZeroRotator,false,RoofMaterial);
                const double Bd=FMath::Min(D*1.6,Z*1.2);  // rotor diameter; its hub sits at 72% of the height, facing +Y
                AddAssetFit(TEXT("windmill"),FVector(0,D*0.4,Z*0.72-Bd/2),FVector(10,Bd,Bd),90,false);
            }
            else
            {
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(-D*0.1,0,Z*0.3),FVector(D*0.7,D,Z*0.6),FRotator::ZeroRotator,false,Material);
                AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(-D*0.1,0,Z*0.65),FVector(D*0.8,D*1.1,Z*0.1),FRotator::ZeroRotator,false,RoofMaterial);
                AddAssetFit(TEXT("watermill"),FVector(D*0.3+0.2,0,0),FVector(10,Z*0.8,Z*0.8),0,false);  // wheel on the +X wall
            }
            Body->SetVisibility(false);
        }
        else if (E.Type==TEXT("lamp"))
        {
            auto* Wood=TrunkMaterial?TrunkMaterial:Material;
            AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector(0,0,E.SizeM.Z*0.45),FVector(0.14,0.14,E.SizeM.Z*0.9),
                FRotator::ZeroRotator,false,Wood);
            AddAssetFit(TEXT("lamp"),FVector(0,0.13,E.SizeM.Z*0.78),FVector(0.55,0.55,0.45),0,false);
            Body->SetVisibility(false);
            AddWarmLight(E.SizeM.Z*0.9,850,7);
        }
        else
        {
            const TCHAR* Key=*E.Type;
            if (E.Type==TEXT("tent"))
                Key=E.Variant==TEXT("open")?TEXT("tent_open"):E.Variant==TEXT("compact")?TEXT("tent_small"):TEXT("tent");
            if (E.Type==TEXT("stall"))
                Key=E.Variant==TEXT("green_awning")?TEXT("stall_green"):E.Variant==TEXT("open_counter")?TEXT("stall_plain"):TEXT("stall");
            if (AddAssetFit(Key,FVector::ZeroVector,E.SizeM,0,false)) Body->SetVisibility(false);
            if (E.Type==TEXT("stall") && !E.Variant.IsEmpty())
            {
                AddAssetFit(TEXT("market_bench"),FVector(E.SizeM.X*0.27,E.SizeM.Y*0.25,0),FVector(0.53,1.05,0.65),0,false);
                if (E.Variant==TEXT("green_awning"))
                    AddAssetFit(TEXT("market_cart"),FVector(-E.SizeM.X*0.35,-E.SizeM.Y*0.21,0),FVector(0.85,1.4,0.7),0,false);
                auto* Wood=NamedMaterial(TEXT("M_Wood"));
                auto* Produce=NamedMaterial(TEXT("M_Field"));
                const double Crate=FMath::Min(0.48,FMath::Min(E.SizeM.X,E.SizeM.Y)*0.19);
                for (int32 I=0;I<3;++I)
                {
                    const FVector Base(E.SizeM.X*(0.04+0.12*I),-E.SizeM.Y*0.28,Crate*0.38);
                    AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),Base,FVector(Crate,Crate,Crate*0.76),FRotator(0,11*I,0),false,Wood);
                    AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),Base+FVector(0,0,Crate*0.38),
                        FVector(Crate*0.72,Crate*0.72,Crate*0.20),FRotator(0,11*I,0),false,Produce);
                }
            }
            if (E.Type==TEXT("tent") && S.TimeOfDay==TEXT("night"))
            {
                const FVector Entrance(0,E.SizeM.Y*0.46,0);
                const double LanternHeight=FMath::Min(0.8,E.SizeM.Z*0.58);
                AddAssetFit(TEXT("lamp"),Entrance,FVector(0.25,0.25,LanternHeight),0,false);
                AddWarmLight(LanternHeight,360,5.5f,Entrance);
            }
        }
        if (E.Type==TEXT("campfire"))
        {
            AddPart(TEXT("/Engine/BasicShapes/Cone.Cone"),FVector(0,0,0.3),FVector(0.35,0.35,0.6)*FMath::Min(1.0,FMath::Min(E.SizeM.X,E.SizeM.Y)),FRotator::ZeroRotator,false,NamedMaterial(TEXT("M_Flame")));
            for (const double Side:{-1.0,1.0})
                AddAssetFit(TEXT("camp_log"),FVector(Side*1.5,0,0),FVector(0.5,1.8,0.45),0,false);
            AddWarmLight(0.9,1900,14);
        }
    }
    else if (E.Type==TEXT("checkpoint") || E.Type==TEXT("collectible"))
    {
        const bool bCheckpoint=E.Type==TEXT("checkpoint");
        SetActorLocation(E.CenterM*100.0);
        SetActorHiddenInGame(false);
        AddPart(bCheckpoint?TEXT("/Engine/BasicShapes/Cylinder.Cylinder"):TEXT("/Engine/BasicShapes/Sphere.Sphere"),
            FVector(0,0,bCheckpoint?0.45:0.8),E.SizeM,FRotator::ZeroRotator,false,
            NamedMaterial(bCheckpoint?TEXT("M_Roof"):TEXT("M_Flame")));
    }
    else if (E.Type==TEXT("hill"))
        AddPart(TEXT("/Engine/BasicShapes/Sphere.Sphere"),FVector(E.CenterM.X,E.CenterM.Y,0),FVector(E.SizeM.X,E.SizeM.Y,E.SizeM.Z*2),FRotator::ZeroRotator,true,Material);
    else if (E.Type==TEXT("fence"))
    {
        for (int32 I=0;I+1<E.PathM.Num();++I)
        {
            const FVector2D A=E.PathM[I], B=E.PathM[I+1], D=B-A; const double L=D.Size(); if (L<0.05) continue;
            const double Yaw=FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X));
            auto* Col=AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),FVector((A.X+B.X)/2,(A.Y+B.Y)/2,0.5),FVector(L,0.2,1.0),FRotator(0,Yaw,0),true,Material);
            bool Model=false;
            for (double S=0;S<L-0.01;S+=1.0)
            {
                const double Seg=FMath::Min(1.0,L-S); const FVector2D P=A+D/L*(S+Seg/2);
                Model|=AddAsset(TEXT("fence"),FVector(P.X,P.Y,0),FVector(Seg,0.15,1.0),Yaw,false)!=nullptr;
            }
            Col->SetVisibility(!Model);
        }
    }
    else if (E.Type==TEXT("road"))
    {
        // Flat visual strip on the terrain; walking collision stays on the terrain itself.
        for (int32 I=0;I+1<E.PathM.Num();++I)
        {
            const FVector2D A=E.PathM[I], B=E.PathM[I+1], D=B-A; const double L=D.Size();
            if (L<0.01) continue;
            const FVector Mid((A.X+B.X)/2,(A.Y+B.Y)/2,0.02);
            AddPart(TEXT("/Engine/BasicShapes/Cube.Cube"),Mid,FVector(L+E.WidthM*0.5,E.WidthM,0.04),FRotator(0,FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X)),0),false,Material);
        }
    }
}
