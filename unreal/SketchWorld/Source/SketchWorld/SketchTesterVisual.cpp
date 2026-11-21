#include "SketchTesterVisual.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
const TCHAR* MiniCharacterDir=TEXT("/Game/SketchWorld/Kenney/mini_character/character-male-a/SkeletalMeshes/");  // Scripts/import_character.py
constexpr double TargetHeightCm=150;  // capsule is 176 cm tall; the chibi model reads better slightly smaller
}

bool USketchTesterVisual::LoadAssets(FSketchTesterAssets& Out)
{
    auto Load=[](const FString& Name){ return LoadObject<USkeletalMesh>(nullptr,*(FString(MiniCharacterDir)+Name+TEXT(".")+Name)); };
    Out.Body=Load(TEXT("body-mesh")); Out.Head=Load(TEXT("head-mesh"));
    if (!Out.Body) return false;
    Out.Anims.Reset();
    for (const TCHAR* N:{TEXT("idle"),TEXT("walk"),TEXT("sprint"),TEXT("jump"),TEXT("fall"),TEXT("die")})
    {
        const FString A=FString(TEXT("character-male-a"))+N;
        if (auto* Seq=LoadObject<UAnimSequence>(nullptr,*(FString(MiniCharacterDir)+A+TEXT(".")+A))) Out.Anims.Add(FName(N),Seq);
    }
    // Whole-model height from the body and head bounds (both share one skeleton, origin at the feet).
    FBox B=Out.Body->GetBounds().GetBox(); if (Out.Head) B+=Out.Head->GetBounds().GetBox();
    Out.Scale=TargetHeightCm/FMath::Max(B.Max.Z-B.Min.Z,1.0); Out.MinZ=B.Min.Z;
    return true;
}

USketchTesterVisual::USketchTesterVisual()
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.TickGroup=TG_PostPhysics;
}

USketchTesterVisual* USketchTesterVisual::Attach(ACharacter* C)
{
    if (!C) return nullptr;
    FSketchTesterAssets Assets;
    if (!LoadAssets(Assets)) { UE_LOG(LogTemp,Warning,TEXT("SketchTester: mini-character not imported; keeping the capsule body")); return nullptr; }
    USkeletalMesh* BodyMesh=Assets.Body; USkeletalMesh* HeadMesh=Assets.Head;
    auto* V=NewObject<USketchTesterVisual>(C); V->RegisterComponent();
    V->Anims=Assets.Anims;
    const double Scale=Assets.Scale, MinZ=Assets.MinZ;
    const double HalfHeight=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
    auto Make=[&](USkeletalMesh* Mesh)
    {
        auto* S=NewObject<USkeletalMeshComponent>(C); S->SetSkeletalMesh(Mesh);
        S->SetupAttachment(C->GetRootComponent()); S->RegisterComponent();
        S->SetCollisionEnabled(ECollisionEnabled::NoCollision); S->SetGenerateOverlapEvents(false);
        S->SetUsingAbsoluteRotation(true);  // facing follows the velocity, not the (fixed) capsule rotation
        S->SetRelativeLocation(FVector(0,0,-HalfHeight-MinZ*Scale)); S->SetRelativeScale3D(FVector(Scale));
        S->SetWorldRotation(FRotator(0,MeshYawOffset,0));
        return S;
    };
    V->Body=Make(BodyMesh);
    if (HeadMesh) { V->Head=Make(HeadMesh); V->Head->SetLeaderPoseComponent(V->Body); }
    UE_LOG(LogTemp,Display,TEXT("SketchTester: mini-character attached (%d animations, scale %.3f)"),V->Anims.Num(),Scale);
    return V;
}

FName USketchTesterVisual::PickState(bool bGrounded,const FVector& V,double ZCm)
{
    if (ZCm<-50) return TEXT("die");  // same fall rule as the RL env (z < -0.5 m)
    if (!bGrounded) return V.Z>0?TEXT("jump"):TEXT("fall");
    const double Speed=FVector(V.X,V.Y,0).Size()/100.0;
    if (Speed<0.3) return TEXT("idle");
    return Speed<4.0?TEXT("walk"):TEXT("sprint");
}

void USketchTesterVisual::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn)
{
    Super::TickComponent(Dt,Type,Fn);
    auto* C=Cast<ACharacter>(GetOwner());
    if (!C || !Body) return;
    const FVector V=C->GetVelocity();
    if (FVector(V.X,V.Y,0).Size()>30) Yaw=FMath::RadiansToDegrees(FMath::Atan2(V.Y,V.X));
    const FRotator R(0,Yaw+MeshYawOffset,0);
    Body->SetWorldRotation(FMath::RInterpTo(Body->GetComponentRotation(),R,Dt,10.f));
    if (Head) Head->SetWorldRotation(Body->GetComponentRotation());
    const FName Next=PickState(C->GetCharacterMovement()->IsMovingOnGround(),V,C->GetActorLocation().Z);
    if (Next==State) return;
    State=Next;
    if (auto* A=Anims.Find(Next)) Body->PlayAnimation(*A,Next!=TEXT("die") && Next!=TEXT("jump"));
}
