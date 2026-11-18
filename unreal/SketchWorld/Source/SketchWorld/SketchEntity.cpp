#include "SketchEntity.h"
#include "Components/StaticMeshComponent.h"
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

void ASketchEntity::Configure(const FSketchEntityDefinition& E,const FSketchSceneDefinition& S,UMaterialInterface* Material,UMaterialInterface* RoofMaterial,UMaterialInterface* TrunkMaterial,UMaterialInterface* LeavesMaterial)
{
    SourceId=E.Id; Tags.AddUnique(FName(*FString::Printf(TEXT("sourceId:%s"),*E.Id)));
#if WITH_EDITOR
    SetActorLabel(E.Id);
#endif
    SetActorLocation(FVector::ZeroVector); SetActorRotation(FRotator::ZeroRotator); SetActorScale3D(FVector::OneVector);
    for (auto* C:{Body.Get(),Secondary.Get(),Roof.Get()}) { C->SetVisibility(false); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
    for (auto& C:Extra) if (IsValid(C)) C->DestroyComponent();
    Extra.Reset();
    if (E.Type==TEXT("terrain"))
    {
        const auto* R=S.Entities.FindByPredicate([](const auto& V){return V.Type==TEXT("river");});
        const double Left=R->CenterM.X-R->SizeM.X/2, Right=R->CenterM.X+R->SizeM.X/2;
        Box(Body,FVector(Left/2,S.WorldSizeM.Y/2,-E.SizeM.Z/2),FVector(Left,S.WorldSizeM.Y,E.SizeM.Z),true,Material);
        Box(Secondary,FVector((Right+S.WorldSizeM.X)/2,S.WorldSizeM.Y/2,-E.SizeM.Z/2),FVector(S.WorldSizeM.X-Right,S.WorldSizeM.Y,E.SizeM.Z),true,Material);
    }
    else if (E.Type==TEXT("river"))
        Box(Body,FVector(E.CenterM.X,E.CenterM.Y,-0.4),FVector(E.SizeM.X,E.SizeM.Y,0.2),false,Material);
    else if (E.Type==TEXT("house"))
    {
        // Actor at the footprint center so yaw rotates the whole house.
        SetActorLocation(FVector(E.CenterM.X,E.CenterM.Y,0)*100.0); SetActorRotation(FRotator(0,E.YawDeg,0));
        Box(Body,FVector(0,0,E.CenterM.Z+E.SizeM.Z/2),E.SizeM,true,Material);
        Box(Roof,FVector(0,0,E.CenterM.Z+E.SizeM.Z+0.25),FVector(E.SizeM.X+0.8,E.SizeM.Y+0.8,0.5),true,RoofMaterial);
    }
    else if (E.Type==TEXT("bridge"))
    {
        SetActorLocation(FVector(E.CenterM.X,E.CenterM.Y,0)*100.0); SetActorRotation(FRotator(0,E.YawDeg,0));
        Box(Body,FVector(0,0,E.CenterM.Z-E.SizeM.Z/2),E.SizeM,true,Material);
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
        const int32 Count=Drawn?E.TreePointsM.Num():FMath::Clamp(FMath::RoundToInt(E.SizeM.X*E.SizeM.Y/10.0),3,80);
        for (int32 I=0,Tries=0;I<Count && Tries<Count*20;++Tries)
        {
            const double U=R.FRandRange(-1,1), V=R.FRandRange(-1,1);
            if (!Drawn && U*U+V*V>1) continue;  // stay inside the footprint ellipse
            const FVector P=Drawn?FVector(E.TreePointsM[I].X,E.TreePointsM[I].Y,0):FVector(E.CenterM.X+U*(E.SizeM.X/2-0.8),E.CenterM.Y+V*(E.SizeM.Y/2-0.8),0);
            const double H=R.FRandRange(3.0,5.5), Crown=R.FRandRange(2.0,3.4);
            AddPart(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),P+FVector(0,0,H/2),FVector(0.35,0.35,H),FRotator::ZeroRotator,true,TrunkMaterial?TrunkMaterial:Material);
            AddPart(TEXT("/Engine/BasicShapes/Sphere.Sphere"),P+FVector(0,0,H+Crown*0.3),FVector(Crown,Crown,Crown*0.9),FRotator::ZeroRotator,false,LeavesMaterial?LeavesMaterial:Material);
            ++I;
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