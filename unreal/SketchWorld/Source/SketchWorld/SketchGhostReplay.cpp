#include "SketchGhostReplay.h"
#include "SketchCharacter.h"
#include "SketchWorldBuilder.h"
#include "Misc/CommandLine.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

namespace
{
constexpr double CapsuleHalfHeightCm=88;  // ASketchCharacter capsule (34, 88): trace positions are the capsule center
constexpr int32 MaxGhosts=64, MaxSamples=2000;
constexpr double RaceLimitS=60;  // R-33: the race ends 60 s after the start when the player has not reached the goal

bool ReadVec3(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, FVector& Out)
{
    const TArray<TSharedPtr<FJsonValue>>* V=nullptr;
    if (!O->TryGetArrayField(Key,V) || V->Num()!=3) return false;
    for (int32 I=0;I<3;++I) { double D; if (!(*V)[I]->TryGetNumber(D) || !FMath::IsFinite(D)) return false; Out[I]=D; }
    return true;
}
}

ASketchGhostReplay::ASketchGhostReplay()
{
    PrimaryActorTick.bCanEverTick=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

ASketchGhostReplay* ASketchGhostReplay::SpawnFromFile(UWorld* World, const FString& Path)
{
    FString Json, Error;
    if (!World || !FFileHelper::LoadFileToString(Json,*Path))
    { UE_LOG(LogTemp,Warning,TEXT("SketchGhost cannot read %s"),*Path); return nullptr; }
    auto* G=World->SpawnActor<ASketchGhostReplay>();
    if (!G) return nullptr;
    G->bRace=FParse::Param(FCommandLine::Get(),TEXT("SketchRace"));
    if (!G->LoadJsonText(Json,Error))
    { UE_LOG(LogTemp,Warning,TEXT("SketchGhost rejected %s: %s"),*Path,*Error); G->Destroy(); return nullptr; }
    UE_LOG(LogTemp,Display,TEXT("SketchGhost replay: %d ghosts, %d meshes, last sample %.2f s, from %s"),G->Tracks.Num(),G->Meshes.Num(),G->EndS,*Path);
    return G;
}

bool ASketchGhostReplay::LoadJsonText(const FString& Json, FString& Error)
{
    TSharedPtr<FJsonObject> Root;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Root) || !Root.IsValid()) { Error=TEXT("Invalid JSON object"); return false; }
    const TArray<TSharedPtr<FJsonValue>>* Ghosts=nullptr;
    if (!Root->TryGetArrayField(TEXT("ghosts"),Ghosts) || Ghosts->Num()<1 || Ghosts->Num()>MaxGhosts)
    { Error=FString::Printf(TEXT("ghosts must be 1..%d objects"),MaxGhosts); return false; }
    TArray<FSketchGhostTrack> Parsed;
    for (const auto& GV:*Ghosts)
    {
        const TSharedPtr<FJsonObject>* GO=nullptr;
        if (!GV->TryGetObject(GO)) { Error=TEXT("ghost must be an object"); return false; }
        FSketchGhostTrack Tr;
        (*GO)->TryGetStringField(TEXT("label"),Tr.Label); (*GO)->TryGetStringField(TEXT("result"),Tr.Result);
        (*GO)->TryGetBoolField(TEXT("learned"),Tr.bLearned);
        const TArray<TSharedPtr<FJsonValue>>* Samples=nullptr;
        if (!(*GO)->TryGetArrayField(TEXT("samples"),Samples) || Samples->Num()<1 || Samples->Num()>MaxSamples)
        { Error=FString::Printf(TEXT("ghost %s: samples must be 1..%d rows"),*Tr.Label,MaxSamples); return false; }
        for (const auto& SV:*Samples)
        {
            const TArray<TSharedPtr<FJsonValue>>* Row=nullptr; double D[8];
            bool bOk=SV->TryGetArray(Row) && Row->Num()==8;
            for (int32 I=0;bOk && I<8;++I) bOk=(*Row)[I]->TryGetNumber(D[I]) && FMath::IsFinite(D[I]);
            if (!bOk || (Tr.Samples.Num()>0 && D[0]<Tr.Samples.Last().T))
            { Error=FString::Printf(TEXT("ghost %s: each sample is [t,x,y,z,vx,vy,vz,grounded] with non-decreasing t"),*Tr.Label); return false; }
            FSketchGhostSample S; S.T=D[0]; S.PosM=FVector(D[1],D[2],D[3]); S.VelMS=FVector(D[4],D[5],D[6]); S.bGrounded=D[7]>0.5;
            Tr.Samples.Add(S);
        }
        Parsed.Add(MoveTemp(Tr));
    }
    Root->TryGetNumberField(TEXT("start_delay_s"),StartDelayS); StartDelayS=FMath::Clamp(StartDelayS,0.0,30.0);
    Root->TryGetStringField(TEXT("record_dir"),RecordDir);
    const TSharedPtr<FJsonObject>* Cam=nullptr;
    if (Root->TryGetObjectField(TEXT("camera"),Cam))
    {
        FVector Eye, Target;
        if (!ReadVec3(*Cam,TEXT("eye_m"),Eye) || !ReadVec3(*Cam,TEXT("target_m"),Target)) { Error=TEXT("camera needs eye_m and target_m [x, y, z]"); return false; }
        bHasCamera=true; CameraEyeCm=Eye*100; CameraTargetCm=Target*100;
    }
    Tracks=MoveTemp(Parsed); EndS=0;
    for (const auto& Tr:Tracks) EndS=FMath::Max(EndS,Tr.Samples.Last().T);
    if (!RecordDir.IsEmpty())
    {
        IFileManager::Get().MakeDirectory(*RecordDir,true);
        if (GEngine && !bRace) GEngine->bEnableOnScreenDebugMessages=false;  // recorded frames show the world (a race keeps its result text)
    }
    // Visual only: the Kenney mini-character per ghost, translucent tinted M_Ghost when imported (Scripts/make_ghost_material.py).
    for (auto& M:Meshes) if (IsValid(M)) M->DestroyComponent();
    Meshes.Reset(); Bodies.Reset();
    if (!USketchTesterVisual::LoadAssets(Assets)) { UE_LOG(LogTemp,Warning,TEXT("SketchGhost: mini-character not imported; no ghost meshes")); return true; }
    UMaterialInterface* Ghost=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Ghost.M_Ghost"));
    if (!Ghost) UE_LOG(LogTemp,Warning,TEXT("SketchGhost: M_Ghost missing (mvp.ps1 GhostMaterial); using the normal character material"));
    for (int32 I=0;I<Tracks.Num();++I)
    {
        UMaterialInstanceDynamic* Mid=nullptr;
        if (Ghost)
        {
            // Learned ghosts in cyan..violet, others in orange; one hue per ghost so single runs can be followed.
            const float F=Tracks.Num()>1?float(I)/(Tracks.Num()-1):0.f;
            const uint8 Hue=Tracks[I].bLearned?uint8(120+F*70):uint8(12+F*25);
            Mid=UMaterialInstanceDynamic::Create(Ghost,this);
            Mid->SetVectorParameterValue(TEXT("Tint"),FLinearColor::MakeFromHSV8(Hue,110,255));
        }
        auto Make=[&](USkeletalMesh* Mesh, USceneComponent* Parent)
        {
            auto* S=NewObject<USkeletalMeshComponent>(this); S->SetSkeletalMesh(Mesh);
            S->SetupAttachment(Parent); S->RegisterComponent();
            S->SetCollisionEnabled(ECollisionEnabled::NoCollision); S->SetGenerateOverlapEvents(false);
            S->SetCastShadow(false);
            if (Mid) for (int32 K=0;K<S->GetNumMaterials();++K) S->SetMaterial(K,Mid);
            Meshes.Add(S);
            return S;
        };
        USkeletalMeshComponent* Body=Make(Assets.Body,GetRootComponent());
        Body->SetUsingAbsoluteLocation(true); Body->SetUsingAbsoluteRotation(true); Body->SetWorldScale3D(FVector(Assets.Scale));
        if (Assets.Head) Make(Assets.Head,Body)->SetLeaderPoseComponent(Body);
        Bodies.Add(Body);
        Pose(I,0,0);
    }
    return true;
}

bool ASketchGhostReplay::Interpolate(const TArray<FSketchGhostSample>& S, double T, FSketchGhostSample& Out)
{
    if (S.Num()==0) return false;
    if (T<=S[0].T) { Out=S[0]; return true; }
    if (T>=S.Last().T) { Out=S.Last(); return true; }
    int32 Lo=0, Hi=S.Num()-1;
    while (Hi-Lo>1) { const int32 M=(Lo+Hi)/2; if (S[M].T<=T) Lo=M; else Hi=M; }
    const double A=(T-S[Lo].T)/FMath::Max(S[Hi].T-S[Lo].T,1e-9);
    Out.T=T; Out.PosM=FMath::Lerp(S[Lo].PosM,S[Hi].PosM,A); Out.VelMS=FMath::Lerp(S[Lo].VelMS,S[Hi].VelMS,A);
    Out.bGrounded=A<0.5?S[Lo].bGrounded:S[Hi].bGrounded;
    return true;
}

void ASketchGhostReplay::Pose(int32 I, double T, float Dt)
{
    FSketchGhostTrack& G=Tracks[I];
    FSketchGhostSample S;
    if (!Interpolate(G.Samples,T,S)) return;
    const double LastT=G.Samples.Last().T;
    if (!G.bEndLogged && Dt>0 && T>=LastT)
    { G.bEndLogged=true; UE_LOG(LogTemp,Display,TEXT("SketchGhost %s %s %.2f"),*G.Label,*G.Result,LastT); }
    USkeletalMeshComponent* Body=Bodies.IsValidIndex(I)?Bodies[I].Get():nullptr;
    if (!Body) return;
    const FVector V=S.VelMS*100;
    if (FVector(V.X,V.Y,0).Size()>30) G.Yaw=FMath::RadiansToDegrees(FMath::Atan2(V.Y,V.X));
    const FRotator R(0,G.Yaw+USketchTesterVisual::MeshYawOffset,0);
    const FVector Feet=S.PosM*100+FVector(0,0,-CapsuleHalfHeightCm-Assets.MinZ*Assets.Scale);
    Body->SetWorldLocationAndRotation(Feet,Dt>0?FMath::RInterpTo(Body->GetComponentRotation(),R,Dt,10.f):R);
    // After the last sample a successful ghost stands idle at the goal; a fallen one stays where its trace ended.
    const FName Next=(T>=LastT && G.Result==TEXT("success"))?FName(TEXT("idle")):USketchTesterVisual::PickState(S.bGrounded,V,S.PosM.Z*100);
    if (Next==G.State) return;
    G.State=Next;
    if (auto* A=Assets.Anims.Find(Next)) Body->PlayAnimation(*A,Next!=TEXT("die") && Next!=TEXT("jump"));
}

FString ASketchGhostReplay::RaceWinner(double PlayerS, double GhostS)
{
    if (PlayerS<0 && GhostS<0) return TEXT("none");
    if (GhostS<0) return TEXT("player");
    if (PlayerS<0) return TEXT("tester");
    return PlayerS<=GhostS?TEXT("player"):TEXT("tester");
}

void ASketchGhostReplay::TickRace(float Dt)
{
    // R-33: the player plays with their own camera next to ghost 0 (a replay of a recorded run, not a new run).
    const double Now=GetWorld()->GetTimeSeconds();
    const auto* Player=Cast<ASketchCharacter>(UGameplayStatics::GetPlayerPawn(this,0));
    if (RaceStartS<0 && Player && Player->GetFirstInputTimeS()>=0)
    {
        RaceStartS=Player->GetFirstInputTimeS();
        UE_LOG(LogTemp,Display,TEXT("SketchRace start at %.2f s (first player input)"),RaceStartS);
    }
    const double T=RaceStartS<0?0.0:FMath::Max(Now-RaceStartS,0.0);
    for (int32 I=0;I<Tracks.Num();++I) Pose(I,T,Dt);
    if (RaceStartS>=0 && !bRaceDone && Tracks.Num()>0)
    {
        double PlayerS=-1;
        for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It)
            if (It->GetGoalReachWorldS()>=0) PlayerS=FMath::Max(It->GetGoalReachWorldS()-RaceStartS,0.0);
        if (PlayerS>=0 || T>=RaceLimitS)
        {
            bRaceDone=true; RaceDoneS=Now;
            const FSketchGhostTrack& G=Tracks[0];
            const double GhostS=G.Result==TEXT("success")?G.Samples.Last().T:-1;
            const FString Winner=RaceWinner(PlayerS,GhostS);
            const FString P=PlayerS>=0?FString::Printf(TEXT("%.2f"),PlayerS):FString(TEXT("dnf"));
            const FString Gs=GhostS>=0?FString::Printf(TEXT("%.2f"),GhostS):FString(TEXT("fell"));
            UE_LOG(LogTemp,Display,TEXT("SketchRace player=%s ghost=%s winner=%s"),*P,*Gs,*Winner);
            const FString Msg=Winner==TEXT("player")?FString::Printf(TEXT("You win! You %s s, tester %s"),*P,*Gs)
                :Winner==TEXT("tester")?FString::Printf(TEXT("The tester wins: tester %s s, you %s"),*Gs,*P)
                :FString(TEXT("Nobody reached the goal"));
            if (GEngine) GEngine->AddOnScreenDebugMessage(-1,30,FColor::Cyan,Msg,true,FVector2D(2.f,2.f));
        }
    }
    if (RecordDir.IsEmpty()) return;
    if (RaceStartS>=0 && Frame++%2==0)
        FScreenshotRequest::RequestScreenshot(RecordDir/FString::Printf(TEXT("frame_%05d.png"),RecordIndex++),false,false);
    if (!bExitRequested && bRaceDone && Now-RaceDoneS>2)
    { bExitRequested=true; UE_LOG(LogTemp,Display,TEXT("SketchRace done: %d frames"),RecordIndex); FPlatformMisc::RequestExit(false); }
}

void ASketchGhostReplay::Tick(float Dt)
{
    Super::Tick(Dt);
    if (bRace) { TickRace(Dt); return; }
    const double Now=GetWorld()->GetTimeSeconds();
    if (StartTimeS<0) StartTimeS=Now;
    const double T=Now-StartTimeS-StartDelayS;
    for (int32 I=0;I<Tracks.Num();++I) Pose(I,FMath::Max(T,0.0),Dt);
    if (auto* PC=UGameplayStatics::GetPlayerController(this,0))
    {
        if (APawn* P=PC->GetPawn()) if (!P->IsHidden()) P->SetActorHiddenInGame(true);  // only the ghosts are shown
        for (TActorIterator<ACameraActor> It(GetWorld());It;++It)
        {
            if (bHasCamera) { It->SetActorLocation(CameraEyeCm); It->SetActorRotation((CameraTargetCm-CameraEyeCm).Rotation()); }
            if (PC->GetViewTarget()!=*It) { PC->bAutoManageActiveCameraTarget=false; PC->SetViewTarget(*It); }
            break;
        }
    }
    if (RecordDir.IsEmpty()) return;
    if (T>=0 && Frame++%2==0)  // 15 frames per simulated second at -fps=30 (same as SketchRLComponent::UpdateChase)
        FScreenshotRequest::RequestScreenshot(RecordDir/FString::Printf(TEXT("frame_%05d.png"),RecordIndex++),false,false);
    if (!bExitRequested && T>EndS+2) { bExitRequested=true; UE_LOG(LogTemp,Display,TEXT("SketchGhost done: %d frames"),RecordIndex); FPlatformMisc::RequestExit(false); }
}
