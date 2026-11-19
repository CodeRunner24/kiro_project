#include "SketchBridgeProbe.h"
#include "SketchEntity.h"
#include "SketchWorldBuilder.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace
{
FString EntityOf(const FHitResult& Hit)
{
    const AActor* A=Hit.GetActor();
    if (!A) return FString();
    if (const auto* E=Cast<ASketchEntity>(A)) return E->SourceId;
    return TEXT("actor:")+A->GetName();
}

FString OwnerOf(const UStaticMeshComponent* C)
{
    const AActor* A=C->GetOwner();
    if (const auto* E=Cast<ASketchEntity>(A)) return E->SourceId;
    if (const auto* B=Cast<ASketchWorldBuilder>(A))
    {
        for (const auto& D:B->GetDressing()) if (D==C) return TEXT("builder:dressing");
        for (const auto& M:B->GetMarkers()) if (M==C) return TEXT("builder:marker");
        return TEXT("builder:")+C->GetName();
    }
    return A?A->GetName():FString();
}
}

TArray<FSketchBridgeSample> ProbeBridge(UWorld* W,const FSketchEntityDefinition& Bridge,double StepM,double PadM)
{
    TArray<FSketchBridgeSample> Out;
    if (!W || StepM<=0) return Out;
    AActor* BridgeActor=nullptr;
    for (TActorIterator<ASketchEntity> It(W);It;++It) if (It->SourceId==Bridge.Id) { BridgeActor=*It; break; }
    // Rendered static meshes, collected once: component, owner label, local bounds.
    struct FPart { const UStaticMeshComponent* C; FString Owner; FBox Local; };
    TArray<FPart> Parts;
    for (TActorIterator<AActor> It(W);It;++It)
    {
        TArray<UStaticMeshComponent*> Cs; It->GetComponents<UStaticMeshComponent>(Cs);
        for (const auto* C:Cs)
            if (C && C->IsRegistered() && C->IsVisible() && C->GetStaticMesh())
                Parts.Add({C,OwnerOf(C),C->GetStaticMesh()->GetBoundingBox()});
    }
    const double Yaw=FMath::DegreesToRadians(Bridge.YawDeg), Half=Bridge.SizeM.X/2+PadM;
    const FVector2D Dir(FMath::Cos(Yaw),FMath::Sin(Yaw)), C0(Bridge.CenterM.X,Bridge.CenterM.Y);
    FCollisionQueryParams Ignore(TEXT("SketchBridgeProbe"),false);
    if (BridgeActor) Ignore.AddIgnoredActor(BridgeActor);
    TArray<UPrimitiveComponent*> BridgeColliders;
    if (BridgeActor)
    {
        TArray<UPrimitiveComponent*> All; BridgeActor->GetComponents<UPrimitiveComponent>(All);
        for (auto* C:All) if (C && C->IsRegistered() && C->IsCollisionEnabled()) BridgeColliders.Add(C);
    }
    const int32 N=FMath::FloorToInt(2*Half/StepM+1e-6);
    for (int32 I=0;I<=N;++I)
    {
        FSketchBridgeSample Sm; Sm.S=-Half+I*StepM;
        const FVector2D P=C0+Sm.S*Dir;
        const FVector Top(P.X*100,P.Y*100,1000), Bottom(P.X*100,P.Y*100,-2000);
        FHitResult Hit;
        if (W->LineTraceSingleByChannel(Hit,Top,Bottom,ECC_Visibility)) Sm.Hit=EntityOf(Hit);
        FHitResult Hit2;
        if (W->LineTraceSingleByChannel(Hit2,Top,Bottom,ECC_Visibility,Ignore)) Sm.HitWithoutBridge=EntityOf(Hit2);
        for (const UPrimitiveComponent* C:BridgeColliders)
        {
            FHitResult H3;
            if (const_cast<UPrimitiveComponent*>(C)->LineTraceComponent(H3,Top,Bottom,FCollisionQueryParams(TEXT("SketchBridgeOnly"),false)))
                if (!Sm.bBridgeOnlyHit || H3.ImpactPoint.Z/100.0>Sm.BridgeOnlyZ) { Sm.bBridgeOnlyHit=true; Sm.BridgeOnlyZ=H3.ImpactPoint.Z/100.0; }
        }
        // Highest top face per owner at this point.
        TMap<FString,double> Best;
        for (const FPart& Part:Parts)
        {
            const FTransform& T=Part.C->GetComponentTransform();
            const FVector L=T.InverseTransformPosition(FVector(P.X*100,P.Y*100,0));
            if (L.X<Part.Local.Min.X || L.X>Part.Local.Max.X || L.Y<Part.Local.Min.Y || L.Y>Part.Local.Max.Y) continue;
            const double Z=T.TransformPosition(FVector(L.X,L.Y,Part.Local.Max.Z)).Z/100.0;
            double& B=Best.FindOrAdd(Part.Owner,-TNumericLimits<double>::Max());
            B=FMath::Max(B,Z);
        }
        TArray<TPair<FString,double>> Sorted;
        for (const auto& KV:Best) Sorted.Add(TPair<FString,double>(KV.Key,KV.Value));
        Sorted.Sort([](const auto& A,const auto& B){ return A.Value>B.Value || (A.Value==B.Value && A.Key<B.Key); });
        if (Sorted.Num()>0) { Sm.TopOwner=Sorted[0].Key; Sm.TopZ=Sorted[0].Value; }
        if (Sorted.Num()>1) { Sm.SecondOwner=Sorted[1].Key; Sm.SecondZ=Sorted[1].Value; }
        Out.Add(Sm);
    }
    return Out;
}
