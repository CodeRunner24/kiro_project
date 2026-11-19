#include "SketchWorldBuilder.h"
#include "SketchEntity.h"
#include "Components/BoxComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "HighResScreenshot.h"
#include "UnrealClient.h"
#include "Misc/CommandLine.h"
#include "HAL/FileManager.h"
#include "TimerManager.h"

ASketchWorldBuilder::ASketchWorldBuilder()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
    for (int32 I=0;I<4;++I)
    {
        auto* B=CreateDefaultSubobject<UBoxComponent>(*FString::Printf(TEXT("Boundary%d"),I));
        B->SetupAttachment(GetRootComponent()); B->SetCollisionProfileName(TEXT("BlockAll"));
        B->SetCollisionEnabled(ECollisionEnabled::NoCollision); Boundaries.Add(B);
    }
}

void ASketchWorldBuilder::BeginPlay()
{
    FString View; bPerspectiveView=FParse::Value(FCommandLine::Get(),TEXT("SketchCaptureView="),View) && View==TEXT("perspective");
    Super::BeginPlay(); ApplyBaseline();
    FString CaptureDir;
    if (FParse::Value(FCommandLine::Get(),TEXT("SketchCaptureDir="),CaptureDir))
    {
        IFileManager::Get().MakeDirectory(*CaptureDir,true);
        FTimerHandle ViewTimer, BeforeTimer, RevisionTimer, AfterTimer, ExitTimer;
        GetWorldTimerManager().SetTimer(ViewTimer,[this]()
        {
            for (TActorIterator<ACameraActor> It(GetWorld());It;++It)
                if (auto* PC=UGameplayStatics::GetPlayerController(this,0)) { PC->SetViewTarget(*It); break; }
        },2.0f,false);
        GetWorldTimerManager().SetTimer(BeforeTimer,[CaptureDir]()
        { FScreenshotRequest::RequestScreenshot(CaptureDir/TEXT("baseline_unreal.png"),false,false); },7.0f,false);
        GetWorldTimerManager().SetTimer(RevisionTimer,[this](){ ApplyRevision(); },9.0f,false);
        GetWorldTimerManager().SetTimer(AfterTimer,[CaptureDir]()
        { FScreenshotRequest::RequestScreenshot(CaptureDir/TEXT("revision_unreal.png"),false,false); },12.0f,false);
        GetWorldTimerManager().SetTimer(ExitTimer,[](){ FPlatformMisc::RequestExit(false); },15.0f,false);
    }
}
ASketchEntity* ASketchWorldBuilder::FindEntity(const FString& Id) const
{ const auto* P=Entities.Find(Id); return P?P->Get():nullptr; }

FSketchApplyResult ASketchWorldBuilder::LoadScene(const FString& Name)
{
    FString Json;
    const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir()/TEXT("Scenes")/Name);
    if (!FFileHelper::LoadFileToString(Json,*Path))
    { FSketchApplyResult R; R.Error=TEXT("Cannot read scene fixture: ")+Path; UE_LOG(LogTemp,Warning,TEXT("%s"),*R.Error); return R; }
    return ApplyJson(Json);
}
void ASketchWorldBuilder::ApplyBaseline()
{
    FString Filename=TEXT("baseline.json");
    FParse::Value(FCommandLine::Get(),TEXT("SketchBaseline="),Filename,false);
    if (FPaths::GetExtension(Filename).IsEmpty()) Filename+=TEXT(".json");
    UE_LOG(LogTemp,Display,TEXT("SketchWorld baseline input: [%s]"),*Filename);
    if (Filename==FPaths::GetCleanFilename(Filename)) LoadScene(Filename);
}
void ASketchWorldBuilder::ApplyRevision()
{
    FString Filename=TEXT("bridge_revision.json");
    FParse::Value(FCommandLine::Get(),TEXT("SketchRevision="),Filename,false);
    if (FPaths::GetExtension(Filename).IsEmpty()) Filename+=TEXT(".json");
    UE_LOG(LogTemp,Display,TEXT("SketchWorld revision input: [%s]"),*Filename);
    if (Filename==FPaths::GetCleanFilename(Filename)) LoadScene(Filename);
}
void ASketchWorldBuilder::ResetToBaseline()
{
    for (auto& Pair:Entities) if (IsValid(Pair.Value)) Pair.Value->Destroy();
    Entities.Empty(); SceneRevision=0; LastDocument.Reset(); ApplyBaseline();
}

FSketchApplyResult ASketchWorldBuilder::ApplyJson(const FString& Json)
{
    FSketchApplyResult R; FSketchSceneDefinition S;
    if (!FSketchSceneParser::Parse(Json,S,R.Error))
    { UE_LOG(LogTemp,Warning,TEXT("SketchWorld rejected: %s"),*R.Error); return R; }
    if (S.Revision==SceneRevision && Json==LastDocument)
    { R.bSuccess=true; R.Unchanged=Entities.Num(); return R; }
    if (S.BaseRevision!=SceneRevision || S.Revision<=SceneRevision)
    { R.Error=TEXT("Stale scene revision. Reset explicitly to restart baseline."); return R; }
    // Fixed application-owned catalog. No model-provided paths are loaded.
    const TMap<FString,FString> Catalog={
        {TEXT("grass"),TEXT("M_Grass")},{TEXT("water"),TEXT("M_Water")},
        {TEXT("brick"),TEXT("M_Brick")},{TEXT("wood"),TEXT("M_Wood")},
        {TEXT("mud"),TEXT("M_Mud")},{TEXT("stone"),TEXT("M_Stone")}};
    TMap<FString,UMaterialInterface*> Loaded;
    for (const auto& E:S.Entities)
    {
        const FString& Key=Catalog.FindChecked(E.Material);
        UMaterialInterface* M=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/SketchWorld/Materials/%s.%s"),*Key,*Key));
        if (!M) { R.Error=TEXT("Catalog asset missing; run setup_demo.py"); return R; }
        Loaded.Add(E.Material,M);
    }
    auto* LeavesMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Leaves.M_Leaves"));  // optional (Setup)
    auto* TrunkMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Wood.M_Wood"));
    auto* RoofMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Roof.M_Roof"));
    if (!RoofMaterial) { R.Error=TEXT("Roof catalog asset missing"); return R; }
    const auto* River=S.Entities.FindByPredicate([](const auto& E){return E.Type==TEXT("river");});
    TMap<FString,FString> Signatures;
    // Pre-spawn new actors before changing existing ones. Failure only discards new actors.
    TMap<FString,ASketchEntity*> NewActors;
    for (const auto& E:S.Entities)
    {
        const FString Sig=E.Signature()+(E.Type==TEXT("terrain")?River->Signature():TEXT(""));  // banks follow the river
        Signatures.Add(E.Id,Sig);
        if (!IsValid(FindEntity(E.Id)))
        {
            auto* A=GetWorld()->SpawnActor<ASketchEntity>();
            if (!A)
            {
                for (auto& Pair:NewActors) Pair.Value->Destroy();
                R.Error=TEXT("Actor creation failed; no existing actor changed"); return R;
            }
            NewActors.Add(E.Id,A);
        }
    }
    TSet<FString> Wanted;
    for (const auto& E:S.Entities)
    {
        Wanted.Add(E.Id);
        ASketchEntity* A=FindEntity(E.Id);
        if (auto** New=NewActors.Find(E.Id)) { A=*New; Entities.Add(E.Id,A); ++R.Created; }
        else if (A->Signature==Signatures[E.Id]) { ++R.Unchanged; continue; }
        else ++R.Updated;
        A->Configure(E,S,Loaded[E.Material],RoofMaterial,TrunkMaterial,LeavesMaterial); A->Signature=Signatures[E.Id];
    }
    for (auto It=Entities.CreateIterator();It;++It)
        if (!Wanted.Contains(It.Key())) { if (IsValid(It.Value())) It.Value()->Destroy(); It.RemoveCurrent(); ++R.Removed; }
    const double X=S.WorldSizeM.X*100,Y=S.WorldSizeM.Y*100;
    double LeftBank=River->CenterM.X-River->SizeM.X/2;
    if (River->PathM.Num()>=2) { LeftBank=TNumericLimits<double>::Max(); for (const auto& P:River->PathM) LeftBank=FMath::Min(LeftBank,P.X-River->WidthM/2); }
    SpawnLocation=FVector(LeftBank*50.0,Y/2,100);
    ConfigureCamera(S.WorldSizeM);
    const FVector Centers[]={FVector(-50,Y/2,250),FVector(X+50,Y/2,250),FVector(X/2,-50,250),FVector(X/2,Y+50,250)};
    for (int32 I=0;I<4;++I)
    {
        Boundaries[I]->SetRelativeLocation(Centers[I]);
        Boundaries[I]->SetBoxExtent(I<2?FVector(50,Y/2+100,500):FVector(X/2+100,50,500));
        Boundaries[I]->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    }
    SceneRevision=S.Revision; LastDocument=Json; R.bSuccess=true;
    const FString Summary=FString::Printf(TEXT("Scene r%d | %gx%g m | created %d updated %d unchanged %d removed %d"),
        SceneRevision,S.WorldSizeM.X,S.WorldSizeM.Y,R.Created,R.Updated,R.Unchanged,R.Removed);
    UE_LOG(LogTemp,Display,TEXT("SketchWorld %s"),*Summary);
    if (GEngine) GEngine->AddOnScreenDebugMessage(-1,12,FColor::Green,Summary);
    return R;
}

void ASketchWorldBuilder::ConfigureCamera(const FVector2D& WorldSizeM)
{
    const double X=WorldSizeM.X*100, Y=WorldSizeM.Y*100;
    for (TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        UCameraComponent* Cam=It->GetCameraComponent();
        Cam->SetAspectRatio(4.0f/3.0f);
        if (bPerspectiveView)
        {
            // Angled view from the south side, looking at the map center: reads as a 3D level, not a map.
            const FVector Target(X*0.5,Y*0.45,0), Eye(X*0.5,Y*1.55,FMath::Max(X,Y)*0.62);
            Cam->SetProjectionMode(ECameraProjectionMode::Perspective); Cam->SetFieldOfView(72.f);
            It->SetActorLocation(Eye); It->SetActorRotation((Target-Eye).Rotation());
        }
        else
        {
            Cam->SetProjectionMode(ECameraProjectionMode::Orthographic);
            It->SetActorLocation(FVector(X/2,Y/2,FMath::Max(X,Y))); It->SetActorRotation(FRotator(-90,-90,0));
            Cam->SetOrthoWidth(FMath::Max(X,Y*4.0/3.0)*1.1);
        }
    }
}