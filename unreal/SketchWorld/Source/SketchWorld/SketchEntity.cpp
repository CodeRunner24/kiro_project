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

void ASketchEntity::Configure(const FSketchEntityDefinition& E,const FSketchSceneDefinition& S,UMaterialInterface* Material,UMaterialInterface* RoofMaterial)
{
    SourceId=E.Id; Tags.AddUnique(FName(*FString::Printf(TEXT("sourceId:%s"),*E.Id)));
#if WITH_EDITOR
    SetActorLabel(E.Id);
#endif
    SetActorLocation(FVector::ZeroVector); SetActorRotation(FRotator::ZeroRotator); SetActorScale3D(FVector::OneVector);
    for (auto* C:{Body.Get(),Secondary.Get(),Roof.Get()}) { C->SetVisibility(false); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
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
        Box(Body,E.CenterM+FVector(0,0,E.SizeM.Z/2),E.SizeM,true,Material);
        Box(Roof,E.CenterM+FVector(0,0,E.SizeM.Z+0.25),FVector(E.SizeM.X+0.8,E.SizeM.Y+0.8,0.5),true,RoofMaterial);
    }
    else if (E.Type==TEXT("bridge"))
        Box(Body,E.CenterM-FVector(0,0,E.SizeM.Z/2),E.SizeM,true,Material);
}
