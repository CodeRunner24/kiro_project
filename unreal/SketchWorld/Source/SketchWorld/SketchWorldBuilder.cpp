#include "SketchWorldBuilder.h"
#include "SketchEntity.h"
#include "SketchGhostReplay.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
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
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/LightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"

ASketchWorldBuilder::ASketchWorldBuilder()
{
    PrimaryActorTick.bCanEverTick=true;  // goal check of the game layer (R-16)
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
    FString View, GhostPath;
    const bool bGhosts=FParse::Value(FCommandLine::Get(),TEXT("SketchGhosts="),GhostPath);  // R-31: ghost replays use the perspective view
    bPerspectiveView=bGhosts || (FParse::Value(FCommandLine::Get(),TEXT("SketchCaptureView="),View) && View==TEXT("perspective"));
    Super::BeginPlay();
    const FString SyncedDoc=GetWorld()->WorldType==EWorldType::PIE?GetEditorSyncDocument():FString();
    if (!SyncedDoc.IsEmpty())
    {
        // PIE copy of an editor-synced builder (R-15): play the synced world. Duplicated entities keep their ids.
        UE_LOG(LogTemp,Display,TEXT("SketchWorld PIE: applying the editor-synced scene"));
        ApplySceneJsonText(SyncedDoc);
    }
    else ApplyBaseline();
    if (bGhosts) ASketchGhostReplay::SpawnFromFile(GetWorld(),GhostPath);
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

namespace
{
// R-15: editor-synced documents per builder (key: path without PIE prefix). Process memory only.
TMap<FString,FString>& SyncDocs() { static TMap<FString,FString> Docs; return Docs; }

FString CondensedJson(const TSharedRef<FJsonObject>& O)
{
    FString Out;
    FJsonSerializer::Serialize(O,TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out));
    return Out;
}
}

FString ASketchWorldBuilder::ApplySceneJsonText(const FString& Json)
{
    FSketchApplyResult R;
    TSharedPtr<FJsonObject> Root;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Root) || !Root.IsValid())
        R.Error=TEXT("Invalid JSON object");
    else
    {
        // Rebase onto the current revision (same as the RL inline reset), so a repeated sync is never stale.
        Root->SetNumberField(TEXT("base_revision"),SceneRevision);
        Root->SetNumberField(TEXT("scene_revision"),SceneRevision+1);
        FString Doc;
        FJsonSerializer::Serialize(Root.ToSharedRef(),TJsonWriterFactory<>::Create(&Doc));
        R=ApplyJson(Doc);
        if (R.bSuccess && bTransientSpawn) SyncDocs().Add(SyncKey(),Doc);
    }
    auto O=MakeShared<FJsonObject>();
    O->SetBoolField(TEXT("success"),R.bSuccess); O->SetStringField(TEXT("error"),R.Error);
    O->SetNumberField(TEXT("created"),R.Created); O->SetNumberField(TEXT("updated"),R.Updated);
    O->SetNumberField(TEXT("unchanged"),R.Unchanged); O->SetNumberField(TEXT("removed"),R.Removed);
    O->SetNumberField(TEXT("revision"),SceneRevision); O->SetNumberField(TEXT("entity_count"),Entities.Num());
    return CondensedJson(O);
}

FString ASketchWorldBuilder::GetSyncSummary() const
{
    TArray<FString> Ids; Entities.GetKeys(Ids); Ids.Sort();
    TArray<TSharedPtr<FJsonValue>> List;
    for (const FString& Id:Ids)
    {
        const ASketchEntity* A=FindEntity(Id);
        if (!IsValid(A)) continue;
        auto E=MakeShared<FJsonObject>();
        E->SetStringField(TEXT("id"),Id); E->SetStringField(TEXT("actor_name"),A->GetName());
#if WITH_EDITOR
        E->SetStringField(TEXT("label"),A->GetActorLabel());
#else
        E->SetStringField(TEXT("label"),Id);
#endif
        List.Add(MakeShared<FJsonValueObject>(E));
    }
    auto O=MakeShared<FJsonObject>();
    O->SetNumberField(TEXT("revision"),SceneRevision); O->SetArrayField(TEXT("entities"),List);
    return CondensedJson(O);
}

void ASketchWorldBuilder::ClearGenerated()
{
    for (auto& Pair:Entities) if (IsValid(Pair.Value)) Pair.Value->Destroy();
    Entities.Empty();
    for (auto& C:Markers) if (IsValid(C)) C->DestroyComponent();
    for (auto& C:Dressing) if (IsValid(C)) C->DestroyComponent();
    Markers.Reset(); Dressing.Reset(); RouteM.Reset(); GameplayMarkers.Reset();
    RequiredCheckpoints=ReachedCheckpoints=CollectedItems=0;
    SceneRevision=0; LastDocument.Reset();
    ApplyTimeOfDay(false);  // R-32: never leave the level's lights at night
    if (GetWorld() && GetWorld()->WorldType==EWorldType::Editor) SyncDocs().Remove(SyncKey());
}

void ASketchWorldBuilder::ApplyTimeOfDay(bool bNightMode)
{
    // R-32: lights and fog only (no collision). The level's day values are stored at the first switch to night and
    // restored on a day scene, so day stays exactly as the level was set up (Scripts/setup_demo.py).
    UWorld* W=GetWorld();
    if (!W || bNightMode==bNight) return;
    if (bNightMode)
    {
        DayLights.Reset(); DaySkies.Reset(); DayFogs.Reset();
        for (TActorIterator<ADirectionalLight> It(W);It;++It) if (ULightComponent* C=It->GetLightComponent())
        {
            DayLights.Add({C,C->Intensity,C->GetLightColor()});
            C->SetIntensity(C->Intensity*0.3f); C->SetLightColor(FLinearColor(0.6f,0.72f,1.0f));  // cold moonlight, bright enough to read the scene
        }
        for (TActorIterator<ASkyLight> It(W);It;++It) if (USkyLightComponent* C=It->GetLightComponent())
        {
            DaySkies.Add({C,C->Intensity});
            C->SetIntensity(C->Intensity*0.5f); C->RecaptureSky();
        }
        for (TActorIterator<AExponentialHeightFog> It(W);It;++It) if (UExponentialHeightFogComponent* C=It->GetComponent())
        {
            DayFogs.Add({C,C->FogDensity,C->FogInscatteringLuminance});
            C->SetFogDensity(FMath::Max(C->FogDensity*2.2f,0.03f)); C->SetFogInscatteringColor(FLinearColor(0.05f,0.08f,0.16f));
        }
    }
    else
    {
        for (const auto& L:DayLights) if (L.Light.IsValid()) { L.Light->SetIntensity(L.Intensity); L.Light->SetLightColor(L.Color); }
        for (const auto& S:DaySkies) if (S.Sky.IsValid()) { S.Sky->SetIntensity(S.Intensity); S.Sky->RecaptureSky(); }
        for (const auto& F:DayFogs) if (F.Fog.IsValid()) { F.Fog->SetFogDensity(F.Density); F.Fog->SetFogInscatteringColor(F.Inscattering); }
    }
    bNight=bNightMode;
    UE_LOG(LogTemp,Display,TEXT("SketchWorld time_of_day %s (%d directional, %d sky, %d fog)"),bNight?TEXT("night"):TEXT("day"),DayLights.Num(),DaySkies.Num(),DayFogs.Num());
}

bool ASketchWorldBuilder::IsBlockedStart(const FSketchSceneDefinition& S, const FVector2D& P)
{
    // Mirror of apps/world_mcp/playtest.py start_problem (water and house rules; bboxes ignore yaw there too).
    auto Inside=[&P](const FSketchEntityDefinition& E,double Margin)
    { return FMath::Abs(P.X-E.CenterM.X)<=E.SizeM.X/2+Margin && FMath::Abs(P.Y-E.CenterM.Y)<=E.SizeM.Y/2+Margin; };
    auto OnWater=[&](const FSketchEntityDefinition& R)
    {
        if (R.PathM.Num()<2) return Inside(R,0.4);
        double Cx=R.PathM.Last().X;
        if (P.Y<=R.PathM[0].Y) Cx=R.PathM[0].X;
        else for (int32 I=1;I<R.PathM.Num();++I)
            if (P.Y<=R.PathM[I].Y)
            { const FVector2D& A=R.PathM[I-1]; const FVector2D& B=R.PathM[I]; Cx=A.X+(B.X-A.X)*(P.Y-A.Y)/FMath::Max(B.Y-A.Y,1e-9); break; }
        return FMath::Abs(P.X-Cx)<=R.WidthM/2+0.4;
    };
    bool bWater=false, bBridge=false;
    for (const auto& E:S.Entities)
    {
        if (E.Type==TEXT("river") && OnWater(E)) bWater=true;
        if (E.Type==TEXT("bridge") && Inside(E,-0.4)) bBridge=true;
        if (E.Type==TEXT("house") && Inside(E,0.4)) return true;
    }
    return bWater && !bBridge;
}

FString ASketchWorldBuilder::SyncKey() const { return UWorld::RemovePIEPrefix(GetPathName()); }
FString ASketchWorldBuilder::GetEditorSyncDocument() const { return SyncDocs().FindRef(SyncKey()); }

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
    // R-15: in an editor level, generated content is transient (never saved into the map).
    bTransientSpawn=GetWorld()->WorldType==EWorldType::Editor;
    FActorSpawnParameters SpawnParams; SpawnParams.ObjectFlags|=PartFlags();
    const auto* River=S.Entities.FindByPredicate([](const auto& E){return E.Type==TEXT("river");});
    TMap<FString,FString> Signatures;
    // Pre-spawn new actors before changing existing ones. Failure only discards new actors.
    TMap<FString,ASketchEntity*> NewActors;
    for (const auto& E:S.Entities)
    {
        FString Sig=E.Signature()+((River && E.Type==TEXT("terrain"))?River->Signature():TEXT(""));
        if (E.Type==TEXT("tent") && S.TimeOfDay==TEXT("night")) Sig+=TEXT("|night lantern");
        Signatures.Add(E.Id,Sig);
        if (!IsValid(FindEntity(E.Id)))
        {
            auto* A=GetWorld()->SpawnActor<ASketchEntity>(ASketchEntity::StaticClass(),FTransform::Identity,SpawnParams);
            if (!A)
            {
                for (auto& Pair:NewActors) Pair.Value->Destroy();
                R.Error=TEXT("Actor creation failed; no existing actor changed"); return R;
            }
            if (bTransientSpawn) { A->SetFlags(RF_Transient); A->Tags.AddUnique(TEXT("SketchEditorSync")); }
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
    double SpawnX=S.WorldSizeM.X/4;
    if (River)
    {
        double LeftBank=River->CenterM.X-River->SizeM.X/2;
        if (River->PathM.Num()>=2)
        {
            LeftBank=TNumericLimits<double>::Max();
            for (const auto& P:River->PathM) LeftBank=FMath::Min(LeftBank,P.X-River->WidthM/2);
        }
        SpawnX=LeftBank/2;
    }
    // Play mode / PIE spawn at the route start, unless it is on water or in a house (same rule as playtest
    // start_problem); then the bank spawn. RL resets pass their own validated start.
    const bool bRouteSpawn=S.RouteM.Num()>0 && !IsBlockedStart(S,S.RouteM[0]);
    if (S.RouteM.Num()>0 && !bRouteSpawn)
        UE_LOG(LogTemp,Display,TEXT("SketchWorld route start (%.2f, %.2f) m is on water or in a house; spawning %s"),
            S.RouteM[0].X,S.RouteM[0].Y,River?TEXT("on the bank"):TEXT("on default ground"));
    SpawnLocation=bRouteSpawn?FVector(S.RouteM[0].X*100,S.RouteM[0].Y*100,100):FVector(SpawnX*100.0,Y/2,100);
    BuildGameLayer(S);
    BuildSurroundings(S);
    ApplyTimeOfDay(S.TimeOfDay==TEXT("night"));  // R-32
    ApplyCinematicLook(S.TimeOfDay==TEXT("night"));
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

UStaticMeshComponent* ASketchWorldBuilder::AddMarker(const TCHAR* Mesh,FVector CenterM,FVector ScaleM,UMaterialInterface* Material)
{
    auto* C=NewObject<UStaticMeshComponent>(this,NAME_None,PartFlags());
    C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh)); C->SetMobility(EComponentMobility::Movable);
    C->SetCollisionEnabled(ECollisionEnabled::NoCollision);  // visual only: RL sensors and walking physics are unchanged
    C->SetupAttachment(GetRootComponent()); C->RegisterComponent();
    C->SetRelativeLocation(CenterM*100.0); C->SetRelativeScale3D(ScaleM); if (Material) C->SetMaterial(0,Material);
    Markers.Add(C); return C;
}

void ASketchWorldBuilder::BuildGameLayer(const FSketchSceneDefinition& S)
{
    for (auto& C:Markers) if (IsValid(C)) C->DestroyComponent();
    Markers.Reset(); RouteM=S.RouteM; bGoalReached=false; GoalStartS=-1; GoalReachTimeS=-1;
    GameplayMarkers.Reset(); RequiredCheckpoints=ReachedCheckpoints=CollectedItems=0;
    for (const auto& E:S.Entities)
    {
        if (E.Type!=TEXT("checkpoint") && E.Type!=TEXT("collectible")) continue;
        auto* Marker=FindEntity(E.Id);
        if (!Marker) continue;
        const bool bCheckpoint=E.Type==TEXT("checkpoint");
        Marker->SetActorHiddenInGame(false);
        GameplayMarkers.Add({Marker,bCheckpoint,false});
        if (bCheckpoint) ++RequiredCheckpoints;
    }
    if (RouteM.Num()<2) return;
    const auto Mat=[](const TCHAR* Name){ return LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/SketchWorld/Materials/%s.%s"),Name,Name)); };
    const TCHAR* Cyl=TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
    const FVector2D Start=RouteM[0], Goal=RouteM.Last();
    AddMarker(Cyl,FVector(Start.X,Start.Y,0.05),FVector(2,2,0.1),Mat(TEXT("M_Stone")));  // start pad, 2 m (stone: a grass pad was invisible on grass)
    // Checkpoint posts every 8 m of route length (1.2 m tall).
    auto* Wood=Mat(TEXT("M_Wood")); double Along=0, Next=8;
    for (int32 I=0;I+1<RouteM.Num();++I)
    {
        const FVector2D A=RouteM[I], B=RouteM[I+1]; const double L=FVector2D::Distance(A,B);
        while (L>0 && Next<=Along+L)
        {
            const FVector2D P=A+(B-A)*((Next-Along)/L);
            if (FVector2D::Distance(P,Goal)>2) AddMarker(Cyl,FVector(P.X,P.Y,0.6),FVector(0.2,0.2,1.2),Wood);
            Next+=8;
        }
        Along+=L;
    }
    auto* Beacon=Mat(TEXT("M_Roof"));
    AddMarker(Cyl,FVector(Goal.X,Goal.Y,2),FVector(0.3,0.3,4),Beacon);
    AddMarker(TEXT("/Engine/BasicShapes/Sphere.Sphere"),FVector(Goal.X,Goal.Y,4.3),FVector(0.8,0.8,0.8),Beacon);
}

void ASketchWorldBuilder::BuildSurroundings(const FSketchSceneDefinition& S)
{
    for (auto& C:Dressing) if (IsValid(C)) C->DestroyComponent();
    Dressing.Reset();
    const double W=S.WorldSizeM.X, H=S.WorldSizeM.Y, Ring=1500, Top=-0.02, Depth=6.5;
    auto* Grass=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Grass.M_Grass"));
    const auto* Terrain=S.Entities.FindByPredicate([](const auto& E){return E.Type==TEXT("terrain");});
    if (UMaterialInterface* G=ASketchEntity::GroundMaterial(Terrain->Variant)) Grass=G;  // R-19b: the ring matches the terrain variant
    const bool FlowerTerrain=Terrain->Variant==TEXT("meadow_flowers");
    const bool HauntedTerrain=Terrain->Variant==TEXT("haunted");  // R-32: gravestones, candles, pumpkins instead of bushes/flowers/rocks
    // Outer ground (R-16): a 200 m NoCollision ring just below the terrain top, so the map does not float in a void.
    const FVector Ctr[]={FVector(-Ring/2,H/2,0),FVector(W+Ring/2,H/2,0),FVector(W/2,-Ring/2,0),FVector(W/2,H+Ring/2,0)};
    const FVector Siz[]={FVector(Ring,H+2*Ring,Depth),FVector(Ring,H+2*Ring,Depth),FVector(W,Ring,Depth),FVector(W,Ring,Depth)};
    for (int32 I=0;I<4;++I)
    {
        auto* C=NewObject<UStaticMeshComponent>(this,NAME_None,PartFlags());
        C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"))); C->SetMobility(EComponentMobility::Movable);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(GetRootComponent()); C->RegisterComponent();
        C->SetRelativeLocation(FVector(Ctr[I].X,Ctr[I].Y,Top-Depth/2)*100.0); C->SetRelativeScale3D(Siz[I]); if (Grass) C->SetMaterial(0,Grass);
        Dressing.Add(C);
    }
    // CC0 dressing scattered on free land, seeded from the world size so the same world always looks the same.
    const auto* River=S.Entities.FindByPredicate([](const auto& E){return E.Type==TEXT("river");});
    FBox2D Plaza(ForceInit);
    int32 StallCount=0;
    for (const auto& E:S.Entities)
    {
        if (E.Type!=TEXT("stall")) continue;
        ++StallCount;
        const FVector2D Center(E.CenterM.X,E.CenterM.Y);
        const FVector2D Pad(E.SizeM.X/2+1.8,E.SizeM.Y/2+2.4);
        Plaza+=Center-Pad;
        Plaza+=Center+Pad;
    }
    if (!River && StallCount>=2 && Plaza.GetSize().X<=W*0.65 && Plaza.GetSize().Y<=H*0.65)
    {
        const FVector2D Min(FMath::Max(Plaza.Min.X,0.0),FMath::Max(Plaza.Min.Y,0.0));
        const FVector2D Max(FMath::Min(Plaza.Max.X,W),FMath::Min(Plaza.Max.Y,H));
        const FVector2D Center=(Min+Max)*0.5, Size=Max-Min;
        auto* Ground=NewObject<UStaticMeshComponent>(this,NAME_None,PartFlags());
        Ground->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        Ground->SetMobility(EComponentMobility::Movable);
        Ground->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Ground->SetupAttachment(GetRootComponent());
        Ground->RegisterComponent();
        Ground->SetRelativeLocation(FVector(Center.X*100,Center.Y*100,-0.4));
        Ground->SetRelativeScale3D(FVector(Size.X,Size.Y,0.025));
        Ground->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Mud.M_Mud")));
        Dressing.Add(Ground);
    }
    auto RiverX=[River](double Y)
    {
        const auto& P=River->PathM;
        if (P.Num()<2) return River->CenterM.X;
        if (Y<=P[0].Y) return P[0].X;
        for (int32 I=0;I+1<P.Num();++I) if (Y<=P[I+1].Y) return FMath::Lerp(P[I].X,P[I+1].X,(Y-P[I].Y)/FMath::Max(P[I+1].Y-P[I].Y,1e-9));
        return P.Last().X;
    };
    const double RiverHalf=River?(River->PathM.Num()>=2?River->WidthM/2:River->SizeM.X/2):0.0;
    auto Free=[&](const FVector2D& Q)
    {
        if (River && FMath::Abs(Q.X-RiverX(Q.Y))<RiverHalf+1.5) return false;
        for (const auto& E:S.Entities)
        {
            if (E.Type==TEXT("terrain") || E.Type==TEXT("river")) continue;
            // Distance to the yawed footprint rectangle in its local frame.
            const FVector2D L=(Q-FVector2D(E.CenterM.X,E.CenterM.Y)).GetRotated(-E.YawDeg);
            const double Dx=FMath::Max(FMath::Abs(L.X)-E.SizeM.X/2,0.0), Dy=FMath::Max(FMath::Abs(L.Y)-E.SizeM.Y/2,0.0);
            if (Dx*Dx+Dy*Dy<1.5*1.5) return false;
        }
        for (int32 I=0;I+1<S.RouteM.Num();++I)
        {
            const FVector2D A=S.RouteM[I], B=S.RouteM[I+1], D=B-A;
            const double T=FMath::Clamp(FVector2D::DotProduct(Q-A,D)/FMath::Max(D.SizeSquared(),1e-9),0.0,1.0);
            if (FVector2D::Distance(Q,A+D*T)<2.0) return false;
        }
        return true;
    };
    FRandomStream R(static_cast<int32>(FMath::RoundToInt(W*1000+H)));
    const int32 Count=FMath::Clamp(FMath::RoundToInt(W*H/40.0),10,150);
    const TCHAR* Keys[]={TEXT("bush"),TEXT("flower"),TEXT("rock_small")};
    const double Heights[][2]={{0.6,1.2},{0.3,0.5},{0.3,0.7}};
    for (int32 I=0,Tries=0;I<Count && Tries<Count*20;++Tries)
    {
        const FVector2D Q(R.FRandRange(0.5,W-0.5),R.FRandRange(0.5,H-0.5));
        const int32 K=R.RandRange(0,2); const double Yaw=R.FRandRange(0,360), Hgt=R.FRandRange(Heights[K][0],Heights[K][1]);
        if (!Free(Q)) continue;
        ++I;
        const TCHAR* FlowerKeys[]={TEXT("flower"),TEXT("flower_yellow"),TEXT("flower_purple")};
        UStaticMesh* Mesh=ASketchEntity::CatalogMesh(HauntedTerrain?ASketchEntity::HauntedPropKey(K,I):FlowerTerrain?FlowerKeys[K]:Keys[K]);
        if (!Mesh) continue;  // not imported: no dressing, the world stays valid
        const FBox B=Mesh->GetBoundingBox(); const double Sc=Hgt*100/FMath::Max(B.GetSize().Z,1.);
        const FRotator Rot(0,Yaw,0);
        auto* C=NewObject<UStaticMeshComponent>(this,NAME_None,PartFlags());
        C->SetStaticMesh(Mesh); C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetupAttachment(GetRootComponent()); C->RegisterComponent();
        const FVector Offset=Rot.RotateVector(FVector(-(B.Min.X+B.Max.X)/2,-(B.Min.Y+B.Max.Y)/2,-B.Min.Z)*Sc);
        C->SetRelativeLocation(FVector(Q.X*100,Q.Y*100,0)+Offset); C->SetRelativeRotation(Rot); C->SetRelativeScale3D(FVector(Sc));
        Dressing.Add(C);
    }
    BuildBackdrop(S,Grass,HauntedTerrain);
}

void ASketchWorldBuilder::BuildBackdrop(const FSketchSceneDefinition& S, UMaterialInterface* Grass, bool bHaunted)
{
    const double W=S.WorldSizeM.X, H=S.WorldSizeM.Y;
    const bool bPine=S.Entities.ContainsByPredicate([](const auto& E)
        { return E.Type==TEXT("tent") || E.Type==TEXT("campfire") || (E.Type==TEXT("forest") && E.Variant==TEXT("pine")); });
    FRandomStream R(static_cast<int32>(FMath::RoundToInt(W*7919+H*104729)));
    auto Part=[this](UStaticMesh* Mesh)
    {
        auto* C=NewObject<UStaticMeshComponent>(this,NAME_None,PartFlags());
        C->SetStaticMesh(Mesh); C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetupAttachment(GetRootComponent()); C->RegisterComponent();
        Dressing.Add(C);
        return C;
    };
    // Tree line in a 5-45 m band around the map, taller further out, so every edge reads as a clearing in a forest.
    const int32 Count=FMath::Clamp(FMath::RoundToInt((W+H)*2*1.1),120,420);
    for (int32 I=0;I<Count;++I)
    {
        const double D=FMath::Lerp(5.0,45.0,FMath::Pow(R.FRand(),0.7)), T=R.FRand()*2*(W+H);
        FVector2D Q=T<W?FVector2D(T,-D):T<W+H?FVector2D(W+D,T-W):T<2*W+H?FVector2D(2*W+H-T,H+D):FVector2D(-D,2*(W+H)-T);
        Q+=FVector2D(R.FRandRange(-2,2),R.FRandRange(-2,2));
        const double Roll=R.FRand();
        const TCHAR* Key=bHaunted?(Roll<.5?TEXT("tree_haunted"):TEXT("tree_haunted_alt")):
            bPine?(Roll<.6?TEXT("tree_alt"):TEXT("pine_wide")):(Roll<.35?TEXT("tree"):Roll<.65?TEXT("oak_dark"):TEXT("tree_alt"));
        UStaticMesh* Mesh=ASketchEntity::CatalogMesh(Key);
        if (!Mesh) continue;
        const FBox B=Mesh->GetBoundingBox();
        const double HeightM=R.FRandRange(5.5,10.5)*(1+D/90), Sc=HeightM*100/FMath::Max(B.GetSize().Z,1.);
        const FRotator Rot(0,R.FRandRange(0,360),0);
        auto* C=Part(Mesh);
        const FVector Offset=Rot.RotateVector(FVector(-(B.Min.X+B.Max.X)/2,-(B.Min.Y+B.Max.Y)/2,-B.Min.Z)*Sc);
        C->SetRelativeLocation(FVector(Q.X*100,Q.Y*100,-2)+Offset); C->SetRelativeRotation(Rot); C->SetRelativeScale3D(FVector(Sc));
    }
    // Rolling hills on the horizon, softened by the height fog.
    if (UStaticMesh* Sphere=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")))
        for (int32 I=0;I<18;++I)
        {
            const double A=I*2*PI/18+R.FRandRange(-.12,.12), Dist=R.FRandRange(170,420);
            const FVector2D Q(W/2+FMath::Cos(A)*(Dist+W/2),H/2+FMath::Sin(A)*(Dist+H/2));
            const double Wd=R.FRandRange(150,330), Ht=R.FRandRange(24,64);
            auto* C=Part(Sphere);
            C->SetCastShadow(false);
            C->SetRelativeLocation(FVector(Q.X*100,Q.Y*100,0)); C->SetRelativeScale3D(FVector(Wd,Wd*R.FRandRange(.6,1.),Ht));
            C->SetRelativeRotation(FRotator(0,FMath::RadiansToDegrees(A),0));
            if (Grass) C->SetMaterial(0,Grass);
        }
}

void ASketchWorldBuilder::ApplyCinematicLook(bool bNightMode)
{
    UWorld* World=GetWorld();
    if (!World) return;
    if (!Look)
    {
        Look=NewObject<UPostProcessComponent>(this,NAME_None,PartFlags());
        Look->SetupAttachment(GetRootComponent()); Look->RegisterComponent();
        Look->bUnbound=true; Look->Priority=1.f;
    }
    FPostProcessSettings& P=Look->Settings;
    P.bOverride_BloomIntensity=true; P.BloomIntensity=bNightMode?1.1f:0.5f;
    P.bOverride_VignetteIntensity=true; P.VignetteIntensity=0.36f;
    P.bOverride_ColorSaturation=true; P.ColorSaturation=FVector4(1.08,1.08,1.08,1.);
    P.bOverride_ColorContrast=true; P.ColorContrast=FVector4(1.05,1.05,1.05,1.);
    P.bOverride_AmbientOcclusionIntensity=true; P.AmbientOcclusionIntensity=0.65f;
    P.bOverride_AutoExposureBias=bNightMode; P.AutoExposureBias=1.4f;
    if (!bNightMode)  // day haze: the far hills and the end of the ground fade into the sky colour
        for (TActorIterator<AExponentialHeightFog> It(World);It;++It) if (UExponentialHeightFogComponent* C=It->GetComponent())
        {
            C->SetFogDensity(0.02f); C->SetFogHeightFalloff(0.05f); C->SetStartDistance(4000.f);
            C->SetFogInscatteringColor(FLinearColor(0.42f,0.56f,0.74f));
        }
}

bool ASketchWorldBuilder::UpdateGoal(const FVector& PawnLocationCm,double NowS)
{
    for (auto& Marker:GameplayMarkers)
    {
        auto* Actor=Marker.Actor.Get();
        if (Marker.bTriggered || !Actor) continue;
        const FVector Delta=PawnLocationCm-Actor->GetActorLocation();
        if (Delta.SizeSquared2D()>FMath::Square(125.) || FMath::Abs(Delta.Z-90.)>145.) continue;
        Marker.bTriggered=true;
        if (Marker.bCheckpoint) ++ReachedCheckpoints;
        else { ++CollectedItems; Actor->SetActorHiddenInGame(true); }
        const FString Message=Marker.bCheckpoint?FString::Printf(TEXT("Checkpoint %d / %d"),ReachedCheckpoints,RequiredCheckpoints):
            FString::Printf(TEXT("Collected items: %d"),CollectedItems);
        UE_LOG(LogTemp,Display,TEXT("SketchGameplay %s"),*Message);
        if (GEngine) GEngine->AddOnScreenDebugMessage(-1,3,FColor::Yellow,Message);
    }
    if (RouteM.Num()<2 || bGoalReached) return false;
    if (GoalStartS<0) GoalStartS=NowS;
    if (ReachedCheckpoints<RequiredCheckpoints) return false;
    if (FVector2D::Distance(FVector2D(PawnLocationCm.X,PawnLocationCm.Y)/100.0,RouteM.Last())>1.5) return false;
    bGoalReached=true; GoalReachTimeS=NowS-GoalStartS; return true;
}

void ASketchWorldBuilder::ResetPlayProgress()
{
    bGoalReached=false; GoalStartS=-1; GoalReachTimeS=-1;
    ReachedCheckpoints=CollectedItems=0;
    for (auto& Marker:GameplayMarkers)
    {
        Marker.bTriggered=false;
        if (auto* Actor=Marker.Actor.Get()) Actor->SetActorHiddenInGame(false);
    }
}

void ASketchWorldBuilder::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (RouteM.Num()<2 && GameplayMarkers.IsEmpty()) return;
    if (const APawn* Pawn=UGameplayStatics::GetPlayerPawn(this,0))
        if (UpdateGoal(Pawn->GetActorLocation(),GetWorld()->GetTimeSeconds()))
        {
            UE_LOG(LogTemp,Display,TEXT("SketchGoal reached %.2f s"),GoalReachTimeS);
            if (GEngine) GEngine->AddOnScreenDebugMessage(-1,10,FColor::Yellow,FString::Printf(TEXT("Goal reached in %.2f s"),GoalReachTimeS));
        }
}

void ASketchWorldBuilder::ConfigureCamera(const FVector2D& WorldSizeM)
{
    const double X=WorldSizeM.X*100, Y=WorldSizeM.Y*100;
    FString PoseText, CaptureDir;
    TArray<FString> Values;
    double Pose[5]={};
    if (FParse::Value(FCommandLine::Get(),TEXT("SketchCaptureDir="),CaptureDir) &&
        FParse::Value(FCommandLine::Get(),TEXT("SketchCapturePose="),PoseText,false))
        PoseText.ParseIntoArray(Values,TEXT(","),false);
    bool bHasPose=Values.Num()==5;
    for (int32 I=0;bHasPose && I<5;++I)
        bHasPose=LexTryParseString(Pose[I],*Values[I]) && FMath::IsFinite(Pose[I]);
    for (TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        UCameraComponent* Cam=It->GetCameraComponent();
        Cam->SetAspectRatio(4.0f/3.0f);
        if (bHasPose)
        {
            Cam->SetProjectionMode(ECameraProjectionMode::Perspective);
            Cam->SetFieldOfView(75.f);
            It->SetActorLocation(FVector(Pose[0],Pose[1],Pose[2])*100.0);
            It->SetActorRotation(FRotator(Pose[3],Pose[4],0));
            UE_LOG(LogTemp,Display,TEXT("SketchWorld capture position %s, rotation %s"),
                *It->GetActorLocation().ToString(),*It->GetActorRotation().ToString());
        }
        else if (bPerspectiveView)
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
