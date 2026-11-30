#include "SketchRLComponent.h"
#include "SketchWorldBuilder.h"
#include "SketchEntity.h"
#include "SketchTesterVisual.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EngineUtils.h"
#include "Sockets.h"
#include "SocketSubsystem.h"
#include "IPAddress.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "UnrealClient.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/GameViewportClient.h"
#include "Materials/MaterialInterface.h"
#include "Serialization/JsonWriter.h"

USketchRLComponent::USketchRLComponent()
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.TickGroup=TG_PostPhysics;
}
void USketchRLComponent::BeginPlay()
{
    Super::BeginPlay();
    FParse::Value(FCommandLine::Get(),TEXT("SketchRLPort="),Port);
    SetComponentTickEnabled(Port>0 && Port<=65535);
    FParse::Value(FCommandLine::Get(),TEXT("SketchRecordDir="),RecordDir);
    FString FilmPath;
    if (FParse::Value(FCommandLine::Get(),TEXT("SketchFilmPlan="),FilmPath)) LoadFilmShots(FilmPath);
    const bool bHighFrameRateCapture=!RecordDir.IsEmpty() && FParse::Param(FCommandLine::Get(),TEXT("SketchRecord60"));
    if (bHighFrameRateCapture)
    {
        // The recorder runs the engine at 60 Hz. Keep the original wall-clock duration of policy actions.
        RecordEvery=1;
        ActionTickScale=2;
        Remaining*=ActionTickScale;
        ScreenshotHandle=UGameViewportClient::OnScreenshotCaptured().AddUObject(this,&USketchRLComponent::SaveCaptureBitmap);
    }
    if (Port>0) UE_LOG(LogTemp,Display,TEXT("SketchRL enabled: loopback:%d, %d physics frames per action"),Port,4*ActionTickScale);
}
void USketchRLComponent::EndPlay(const EEndPlayReason::Type Reason)
{
    if (ScreenshotHandle.IsValid()) UGameViewportClient::OnScreenshotCaptured().Remove(ScreenshotHandle);
    if (Socket) { Socket->Close(); ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)->DestroySocket(Socket); Socket=nullptr; }
    Super::EndPlay(Reason);
}
void USketchRLComponent::Fail(const TCHAR* Message)
{
    UE_LOG(LogTemp,Error,TEXT("SketchRL: %s"),Message);
    SetComponentTickEnabled(false);
    FPlatformMisc::RequestExit(false);
}
void USketchRLComponent::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn)
{
    Super::TickComponent(Dt,Type,Fn); ++Frame; SimulationTime+=Dt;
    if (!RecordDir.IsEmpty()) if (auto* Ch=Cast<ACharacter>(GetOwner())) UpdateChase(Ch,Dt);
    if (--Remaining<=0 && !Exchange()) return;
    if (auto* C=Cast<ACharacter>(GetOwner()))
        C->AddMovementInput(FVector(Action.X,Action.Y,0),1.0f);
}
bool USketchRLComponent::Exchange()
{
    auto* C=Cast<ACharacter>(GetOwner());
    if (!C) { Fail(TEXT("Owner must be a Character")); return false; }
    if (!Socket)
    {
        auto* SS=ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
        Socket=SS->CreateSocket(NAME_Stream,TEXT("SketchRL loopback"),false);
        auto Addr=SS->CreateInternetAddr(); bool Valid=false;
        Addr->SetIp(TEXT("127.0.0.1"),Valid); Addr->SetPort(Port);
        if (!Socket || !Valid || !Socket->Connect(*Addr)) { Fail(TEXT("Cannot connect to local trainer")); return false; }
        Socket->SetNoDelay(true);
        Socket->SetNonBlocking(true);
    }
    const FVector P=C->GetActorLocation()/100.0,V=C->GetVelocity()/100.0;
    FString Supports;
    FCollisionQueryParams Query; Query.AddIgnoredActor(C);
    for (int32 I=0;I<8;++I)
    {
        const float A=I*PI/4;
        const FVector Q=C->GetActorLocation()+FVector(FMath::Cos(A)*200,FMath::Sin(A)*200,0);
        FHitResult Hit;
        const bool Ground=GetWorld()->LineTraceSingleByChannel(Hit,FVector(Q.X,Q.Y,100),FVector(Q.X,Q.Y,-150),ECC_Visibility,Query);
        Supports+=(I?TEXT(","):TEXT(""))+FString(Ground?TEXT("1"):TEXT("0"));
    }
    // World-axis radial wall distances. Zero angle is +X; increasing angle
    // rotates toward +Y. Old policies continue to use their original fields.
    FString Walls;
    for (int32 I=0;I<16;++I)
    {
        const double A=I*PI/8;
        FHitResult Hit;
        const bool Blocked=GetWorld()->LineTraceSingleByChannel(Hit,C->GetActorLocation(),
            C->GetActorLocation()+FVector(FMath::Cos(A)*600,FMath::Sin(A)*600,0),ECC_Visibility,Query);
        Walls+=(I?TEXT(","):TEXT(""))+FString::Printf(TEXT("%.6f"),Blocked?Hit.Distance/100.:6.);
    }
    // Diagnostics only: none of these fields changes the 15-value PPO input.
    const auto* Floor=Cast<ASketchEntity>(C->GetCharacterMovement()->CurrentFloor.HitResult.GetActor());
    FHitResult ForwardHit;
    const bool bForwardHit=GetWorld()->LineTraceSingleByChannel(ForwardHit,C->GetActorLocation(),
        C->GetActorLocation()+FVector(300,0,0),ECC_Visibility,Query);
    const auto* Obstacle=bForwardHit?Cast<ASketchEntity>(ForwardHit.GetActor()):nullptr;
    const FVector MoveDirection=FVector(Action.X,Action.Y,0).GetSafeNormal();
    FHitResult MovementHit;
    const bool bMovementHit=!MoveDirection.IsNearlyZero() && GetWorld()->SweepSingleByChannel(MovementHit,
        C->GetActorLocation(),C->GetActorLocation()+MoveDirection*125, FQuat::Identity, ECC_Visibility,
        FCollisionShape::MakeSphere(20),Query);
    const auto* MovementObstacle=bMovementHit?Cast<ASketchEntity>(MovementHit.GetActor()):nullptr;
    const auto* Builder=SceneBuilder.Get();
    const FString State=FString::Printf(TEXT("{\"position\":[%.6f,%.6f,%.6f],\"velocity\":[%.6f,%.6f,%.6f],\"grounded\":%s,\"supports\":[%s],\"frame\":%lld,\"simulation_time_s\":%.8f,\"scene\":\"%s\",\"floor_source_id\":\"%s\",\"forward_obstacle_id\":\"%s\",\"forward_obstacle_distance_m\":%.6f,\"wall_distances_m\":[%s],\"movement_obstacle_id\":\"%s\",\"authored_checkpoints\":%d,\"collected_items\":%d}\n"),
        P.X,P.Y,P.Z,V.X,V.Y,V.Z,C->GetCharacterMovement()->IsMovingOnGround()?TEXT("true"):TEXT("false"),*Supports,Frame,
        SimulationTime,*Scene,Floor?*Floor->SourceId:TEXT(""),Obstacle?*Obstacle->SourceId:TEXT(""),bForwardHit?ForwardHit.Distance/100.:3.,*Walls,
        MovementObstacle?*MovementObstacle->SourceId:TEXT(""),Builder?Builder->GetReachedCheckpoints():0,Builder?Builder->GetCollectedItems():0);
    FTCHARToUTF8 Encoded(*State); int32 Sent=0;
    while (Sent<Encoded.Length())
    {
        int32 Count=0;
        if (!Socket->Wait(ESocketWaitConditions::WaitForWrite,FTimespan::FromSeconds(60)) ||
            !Socket->Send(reinterpret_cast<const uint8*>(Encoded.Get())+Sent,Encoded.Length()-Sent,Count) || Count<=0)
        { Fail(TEXT("Trainer send failed")); return false; }
        Sent+=Count;
    }
    // A bounded newline protocol; only one request is allowed in flight.
    TArray<uint8> Bytes;
    for (;;)
    {
        uint8 B=0; int32 Read=0;
        if (!Socket->Wait(ESocketWaitConditions::WaitForRead,FTimespan::FromSeconds(60)) || !Socket->Recv(&B,1,Read) || Read!=1)
        { Fail(TEXT("Trainer disconnected or timed out")); return false; }
        if (B=='\n') break;
        Bytes.Add(B);
        if (Bytes.Num()>131072) { Fail(TEXT("Oversized trainer command")); return false; }
    }
    Bytes.Add(0);
    TSharedPtr<FJsonObject> Cmd;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(UTF8_TO_TCHAR(Bytes.GetData())),Cmd) || !Cmd.IsValid())
    { Fail(TEXT("Invalid trainer JSON")); return false; }
    const FString Op=Cmd->GetStringField(TEXT("op"));
    if (Op==TEXT("close")) { SetComponentTickEnabled(false); FPlatformMisc::RequestExit(false); return false; }
    if (Op==TEXT("reset"))
    {
        FString Requested, InlineJson;
        if (!Cmd->TryGetStringField(TEXT("scene"),Requested)) { Fail(TEXT("Reset requires scene")); return false; }
        if (Requested==TEXT("inline"))
        {
            // MCP playtests: a full scene document from the caller. It goes through the same
            // FSketchSceneParser as fixtures; only its revision numbers are rebased onto this session.
            TSharedPtr<FJsonObject> Root;
            if (!Cmd->TryGetStringField(TEXT("scene_json"),InlineJson) ||
                !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(InlineJson),Root) || !Root.IsValid())
            { Fail(TEXT("Inline scene requires scene_json object text")); return false; }
            const FString Key=TEXT("inline:")+FMD5::HashAnsiString(*InlineJson);
            if (Key!=Scene)
                for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It)
                {
                    It->ResetToBaseline();
                    Root->SetNumberField(TEXT("base_revision"),It->GetSceneRevision());
                    Root->SetNumberField(TEXT("scene_revision"),It->GetSceneRevision()+1);
                    FString Json;
                    FJsonSerializer::Serialize(Root.ToSharedRef(),TJsonWriterFactory<>::Create(&Json));
                    const FSketchApplyResult Applied=It->ApplyJson(Json);
                    if (!Applied.bSuccess) { Fail(*(TEXT("Inline scene rejected: ")+Applied.Error)); return false; }
                }
            Requested=Key;
        }
        else
        {
            if (!(Requested==TEXT("baseline.json") || Requested==TEXT("rl_broken.json") || Requested==TEXT("rl_narrow.json") ||
                  Requested==TEXT("rl_obstacle_off.json") || Requested==TEXT("rl_obstacle_on.json") || Requested==TEXT("rl_obstacle_wide.json") || Requested==TEXT("rl_sensor.json")))
            { Fail(TEXT("Scene outside RL fixture whitelist")); return false; }
            for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It)
                if (Requested!=Scene)
                {
                    It->ResetToBaseline();
                    if (Requested!=TEXT("baseline.json") && !It->LoadScene(Requested).bSuccess)
                    { Fail(TEXT("RL fixture load failed")); return false; }
                }
        }
        Scene=Requested;
        const TSharedPtr<FJsonObject>* ObstacleSpec=nullptr;
        if (Cmd->TryGetObjectField(TEXT("obstacle"),ObstacleSpec))
        {
            double Ox,Oy,Width,Depth;
            if (Scene!=TEXT("rl_sensor.json") ||
                !(*ObstacleSpec)->TryGetNumberField(TEXT("x"),Ox) || !FMath::IsFinite(Ox) || Ox<25 || Ox>40 ||
                !(*ObstacleSpec)->TryGetNumberField(TEXT("y"),Oy) || !FMath::IsFinite(Oy) || Oy<25 || Oy>45 ||
                !(*ObstacleSpec)->TryGetNumberField(TEXT("width"),Width) || !FMath::IsFinite(Width) || Width<0.8 || Width>6 ||
                !(*ObstacleSpec)->TryGetNumberField(TEXT("depth"),Depth) || !FMath::IsFinite(Depth) || Depth<0.6 || Depth>1.8)
            { Fail(TEXT("Invalid bounded sensor-training obstacle")); return false; }
            FString Template;
            TSharedPtr<FJsonObject> Root;
            if (!FFileHelper::LoadFileToString(Template,*(FPaths::ProjectContentDir()/TEXT("Scenes/rl_sensor.json"))) ||
                !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Template),Root) || !Root.IsValid())
            { Fail(TEXT("Cannot read sensor-training fixture")); return false; }
            bool Found=false;
            for (auto& Entry:Root->GetArrayField(TEXT("entities")))
            {
                const auto Entity=Entry->AsObject();
                if (Entity->GetStringField(TEXT("id"))!=TEXT("obstacle_1")) continue;
                Entity->SetArrayField(TEXT("center_m"),{MakeShared<FJsonValueNumber>(Ox),MakeShared<FJsonValueNumber>(Oy),MakeShared<FJsonValueNumber>(0.)});
                Entity->SetArrayField(TEXT("size_m"),{MakeShared<FJsonValueNumber>(Depth),MakeShared<FJsonValueNumber>(Width),MakeShared<FJsonValueNumber>(2.)});
                Found=true;
            }
            if (!Found) { Fail(TEXT("Training obstacle missing from fixture")); return false; }
            for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It)
            {
                Root->SetNumberField(TEXT("base_revision"),It->GetSceneRevision());
                Root->SetNumberField(TEXT("scene_revision"),It->GetSceneRevision()+1);
                FString Json;
                FJsonSerializer::Serialize(Root.ToSharedRef(),TJsonWriterFactory<>::Create(&Json));
                if (!It->ApplyJson(Json).bSuccess) { Fail(TEXT("Dynamic obstacle revision rejected")); return false; }
            }
        }
        const double X=Cmd->GetNumberField(TEXT("x")),Y=Cmd->GetNumberField(TEXT("y"));
        if (!FMath::IsFinite(X) || !FMath::IsFinite(Y) || X<1 || X>99 || Y<1 || Y>74)
        { Fail(TEXT("Invalid reset position")); return false; }
        C->GetCharacterMovement()->StopMovementImmediately();
        C->SetActorLocation(FVector(X*100,Y*100,100),false,nullptr,ETeleportType::TeleportPhysics);
        C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
        for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It)
        {
            SceneBuilder=*It;
            It->ResetPlayProgress();
        }
        bRecordStarted=true;
        FilmStart=SimulationTime;
        LastFilmShot=INDEX_NONE;
        Action=FVector2D::ZeroVector; Remaining=12*ActionTickScale;
    }
    else if (Op==TEXT("action"))
    {
        const double X=Cmd->GetNumberField(TEXT("x")),Y=Cmd->GetNumberField(TEXT("y"));
        if (!FMath::IsFinite(X) || !FMath::IsFinite(Y)) { Fail(TEXT("Nonfinite action")); return false; }
        Action=FVector2D(FMath::Clamp(X,-1.0,1.0),FMath::Clamp(Y,-1.0,1.0));
        if (Action.Size()>1) Action.Normalize();
        // Optional jump (older policies never send it). Same CharacterMovement jump as the player (JumpZ 420 cm/s).
        double Jump=0;
        if (Cmd->TryGetNumberField(TEXT("jump"),Jump) && FMath::IsFinite(Jump) && Jump>0.5) C->Jump(); else C->StopJumping();
        Remaining=4*ActionTickScale;
    }
    else { Fail(TEXT("Unknown trainer command")); return false; }
    return true;
}

void USketchRLComponent::UpdateChase(ACharacter* C,float Dt)
{
    auto* Cam=C->FindComponentByClass<UCameraComponent>();
    if (!Cam) return;
    if (!bChaseReady)
    {
        bChaseReady=true;
        Cam->bUsePawnControlRotation=false; Cam->SetUsingAbsoluteLocation(true); Cam->SetUsingAbsoluteRotation(true); Cam->SetFieldOfView(75.f);
        // Visible tester body for recordings only (collision stays the character capsule): the animated CC0
        // mini-character (R-16); the old capsule-shaped body only if the character assets are not imported.
        if (!USketchTesterVisual::Attach(C))
        {
            auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Roof.M_Roof"));
            auto Part=[&](const TCHAR* Mesh,FVector Loc,FVector Scale)
            {
                auto* P=NewObject<UStaticMeshComponent>(C); P->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
                P->SetupAttachment(C->GetRootComponent()); P->RegisterComponent(); P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                P->SetRelativeLocation(Loc); P->SetRelativeScale3D(Scale); if (Mat) P->SetMaterial(0,Mat);
            };
            Part(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),FVector(0,0,-15),FVector(.55,.55,1.2));
            Part(TEXT("/Engine/BasicShapes/Sphere.Sphere"),FVector(0,0,70),FVector(.42,.42,.42));
        }
        Cam->SetWorldLocation(C->GetActorLocation()+FVector(-650,0,330));
    }
    if (auto* PC=UGameplayStatics::GetPlayerController(this,0))
    {
        if (PC->GetViewTarget()!=C) { PC->bAutoManageActiveCameraTarget=false; PC->SetViewTarget(C); }
        if (RecordIndex%60==0) UE_LOG(LogTemp,Display,TEXT("SketchRecord PC=%s pawn=%s view=%s owner=%s cam=%s"),*PC->GetName(),PC->GetPawn()?*PC->GetPawn()->GetName():TEXT("none"),
            PC->GetViewTarget()?*PC->GetViewTarget()->GetName():TEXT("none"),*C->GetName(),*Cam->GetComponentLocation().ToString());
    }
    else if (RecordIndex%60==0) UE_LOG(LogTemp,Display,TEXT("SketchRecord no player controller"));
    const FVector V=C->GetVelocity()*FVector(1,1,0);
    if (V.Size()>50) ChaseDir=FMath::Lerp(ChaseDir,V.GetSafeNormal(),FMath::Clamp(Dt*2.5f,0.f,1.f)).GetSafeNormal();
    // Visual only: when the tester falls into the river the camera stays above the bank and looks at the water
    // surface where it went in, instead of following it below the terrain.
    FVector Target=C->GetActorLocation()+FVector(0,0,60); Target.Z=FMath::Max(Target.Z,0.0);
    FVector Eye=Target-ChaseDir*650+FVector(0,0,330); Eye.Z=FMath::Max(Eye.Z,330.0);
    bool bFilmCapturing=false;
    if (FilmShots.IsEmpty())
    {
        Cam->SetWorldLocation(FMath::Lerp(Cam->GetComponentLocation(),Eye,FMath::Clamp(Dt*4.f,0.f,1.f)));
        Cam->SetWorldRotation((Target-Cam->GetComponentLocation()).Rotation());
    }
    else if (bRecordStarted) bFilmCapturing=ApplyFilmShot(*Cam,C->GetActorLocation());
    if (Frame%RecordEvery==0 && (FilmShots.IsEmpty()?(!ScreenshotHandle.IsValid() || bRecordStarted):bFilmCapturing))
        FScreenshotRequest::RequestScreenshot(RecordDir/FString::Printf(TEXT("frame_%05d.png"),RecordIndex++),false,false);
}

void USketchRLComponent::LoadFilmShots(const FString& Path)
{
    FString Text;
    TArray<TSharedPtr<FJsonValue>> Rows;
    if (!FFileHelper::LoadFileToString(Text,*Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Rows))
    {
        Fail(TEXT("Could not read the film plan"));
        return;
    }
    auto ReadPoint=[](const FJsonObject& Row,const TCHAR* Key)
    {
        const auto& XYZ=Row.GetArrayField(Key);
        check(XYZ.Num()==3);
        return FVector(XYZ[0]->AsNumber(),XYZ[1]->AsNumber(),XYZ[2]->AsNumber())*100.0;
    };
    for (const auto& Value : Rows)
    {
        const auto& Row=*Value->AsObject();
        FFilmShot Shot;
        Shot.Name=Row.GetStringField(TEXT("name"));
        Shot.EyeStart=ReadPoint(Row,TEXT("eye_start")); Shot.EyeEnd=ReadPoint(Row,TEXT("eye_end"));
        Shot.LookStart=ReadPoint(Row,TEXT("look_start")); Shot.LookEnd=ReadPoint(Row,TEXT("look_end"));
        Shot.Seconds=Row.GetNumberField(TEXT("seconds")); Shot.Fov=Row.GetNumberField(TEXT("fov"));
        Row.TryGetBoolField(TEXT("track_tester"),Shot.bTrackTester);
        Row.TryGetBoolField(TEXT("follow_heading"),Shot.bFollowHeading);
        Row.TryGetNumberField(TEXT("fov_end"),Shot.FovEnd);
        FString Ease;
        if (Row.TryGetStringField(TEXT("ease"),Ease)) Shot.Ease=Ease==TEXT("linear")?0:Ease==TEXT("cubic")?2:1;
        auto ReadPath=[&Row](const TCHAR* Key,TArray<FVector>& Out)
        {
            const TArray<TSharedPtr<FJsonValue>>* Points=nullptr;
            if (!Row.TryGetArrayField(Key,Points)) return;
            for (const auto& P:*Points)
            {
                const auto& XYZ=P->AsArray();
                if (XYZ.Num()==3) Out.Add(FVector(XYZ[0]->AsNumber(),XYZ[1]->AsNumber(),XYZ[2]->AsNumber())*100.0);
            }
        };
        ReadPath(TEXT("eye_path"),Shot.EyePath); ReadPath(TEXT("look_path"),Shot.LookPath);
        const TSharedPtr<FJsonObject>* Orbit=nullptr;
        if (Row.TryGetObjectField(TEXT("orbit"),Orbit))
        {
            Shot.bOrbit=true;
            Shot.OrbitCenter=ReadPoint(**Orbit,TEXT("center"));
            Shot.RadiusStart=(*Orbit)->GetNumberField(TEXT("radius_start"))*100; Shot.RadiusEnd=(*Orbit)->GetNumberField(TEXT("radius_end"))*100;
            Shot.HeightStart=(*Orbit)->GetNumberField(TEXT("height_start"))*100; Shot.HeightEnd=(*Orbit)->GetNumberField(TEXT("height_end"))*100;
            Shot.AngleStart=(*Orbit)->GetNumberField(TEXT("angle_start")); Shot.AngleEnd=(*Orbit)->GetNumberField(TEXT("angle_end"));
        }
        FilmShots.Add(MoveTemp(Shot));
    }
    UE_LOG(LogTemp,Display,TEXT("SketchFilm loaded %d camera shots"),FilmShots.Num());
}

bool USketchRLComponent::ApplyFilmShot(UCameraComponent& Cam,const FVector& TesterLocation)
{
    const double Elapsed=SimulationTime-FilmStart;
    double Start=0;
    for (int32 I=0;I<FilmShots.Num();++I)
    {
        const auto& Shot=FilmShots[I];
        if (Elapsed<Start+Shot.Seconds)
        {
            const double T=FMath::Clamp((Elapsed-Start)/Shot.Seconds,0.0,1.0);
            const double Move=Shot.Ease==0?T:Shot.Ease==2?(T<.5?4*T*T*T:1-FMath::Pow(-2*T+2,3)/2):T*T*(3-2*T);
            const FVector Origin=Shot.bTrackTester?TesterLocation:FVector::ZeroVector;
            // follow_heading: offsets are authored behind the tester along +X; turn them with its walking direction.
            const FRotator Heading=Shot.bFollowHeading?FRotator(0,ChaseDir.Rotation().Yaw,0):FRotator::ZeroRotator;
            FVector Eye, Aim;
            if (Shot.bOrbit)
            {
                const double A=FMath::DegreesToRadians(FMath::Lerp(Shot.AngleStart,Shot.AngleEnd,Move));
                const double Rad=FMath::Lerp(Shot.RadiusStart,Shot.RadiusEnd,Move);
                Eye=Origin+Shot.OrbitCenter+FVector(FMath::Cos(A)*Rad,FMath::Sin(A)*Rad,FMath::Lerp(Shot.HeightStart,Shot.HeightEnd,Move));
                Aim=Origin+Shot.OrbitCenter;
            }
            else
            {
                const FVector E=Shot.EyePath.Num()>=2?CurvePoint(Shot.EyePath,Move):FMath::Lerp(Shot.EyeStart,Shot.EyeEnd,Move);
                const FVector L=Shot.LookPath.Num()>=2?CurvePoint(Shot.LookPath,Move):FMath::Lerp(Shot.LookStart,Shot.LookEnd,Move);
                Eye=Origin+Heading.RotateVector(E);
                Aim=Origin+Heading.RotateVector(L);
            }
            if (I!=LastFilmShot)
            {
                UE_LOG(LogTemp,Display,TEXT("SketchFilm %s starts at capture frame %d"),*Shot.Name,RecordIndex);
                LastFilmShot=I;
                if (auto* PC=UGameplayStatics::GetPlayerController(this,0))
                    if (PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
            }
            Cam.bConstrainAspectRatio=false;
            Cam.SetFieldOfView(Shot.FovEnd>0?FMath::Lerp(Shot.Fov,Shot.FovEnd,Move):Shot.Fov);
            Cam.SetWorldLocationAndRotation(Eye,(Aim-Eye).Rotation());
            return true;
        }
        Start+=Shot.Seconds;
    }
    return false;
}

FVector USketchRLComponent::CurvePoint(const TArray<FVector>& P,double T)
{
    // Uniform Catmull-Rom through every control point; the ends are clamped so the curve starts and stops on them.
    const int32 Segments=P.Num()-1;
    const double X=FMath::Clamp(T,0.0,1.0)*Segments;
    const int32 I=FMath::Min(FMath::FloorToInt(X),Segments-1);
    const double U=X-I;
    const FVector& P0=P[FMath::Max(I-1,0)]; const FVector& P1=P[I]; const FVector& P2=P[I+1]; const FVector& P3=P[FMath::Min(I+2,Segments)];
    return 0.5*((2*P1)+(-P0+P2)*U+(2*P0-5*P1+4*P2-P3)*U*U+(-P0+3*P1-3*P2+P3)*U*U*U);
}

void USketchRLComponent::SaveCaptureBitmap(int32 Width,int32 Height,const TArray<FColor>& Pixels)
{
    const FString Path=FPaths::ChangeExtension(FScreenshotRequest::GetFilename(),TEXT("bmp"));
    if (!FFileHelper::CreateBitmap(*Path,Width,Height,Pixels.GetData()))
        Fail(TEXT("Cannot write the capture frame"));
}
