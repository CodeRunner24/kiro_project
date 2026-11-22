#include "SketchCharacter.h"
#include "SketchWorldBuilder.h"
#include "SketchEntity.h"
#include "SketchRLComponent.h"
#include "SketchTesterVisual.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Misc/App.h"
#include "Components/InputComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"

ASketchGameMode::ASketchGameMode() { DefaultPawnClass=ASketchCharacter::StaticClass(); }
ASketchCharacter::ASketchCharacter()
{
    GetCapsuleComponent()->InitCapsuleSize(34,88);
    Camera=CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(GetCapsuleComponent()); Camera->SetRelativeLocation(FVector(0,0,64)); Camera->bUsePawnControlRotation=true;
    GetCharacterMovement()->MaxWalkSpeed=500; GetCharacterMovement()->JumpZVelocity=420;
    CreateDefaultSubobject<USketchRLComponent>(TEXT("OptionalRLBridge"));
}
void ASketchCharacter::NoteInput(float V) { if (V!=0 && FirstInputS<0 && GetWorld()) FirstInputS=GetWorld()->GetTimeSeconds(); }
void ASketchCharacter::Forward(float V) { NoteInput(V); AddMovementInput(FRotationMatrix(FRotator(0,GetControlRotation().Yaw,0)).GetUnitAxis(EAxis::X),V); }
void ASketchCharacter::Right(float V) { NoteInput(V); AddMovementInput(FRotationMatrix(FRotator(0,GetControlRotation().Yaw,0)).GetUnitAxis(EAxis::Y),V); }
void ASketchCharacter::Revision() { for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It) It->ApplyRevision(); }
void ASketchCharacter::Baseline() { for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It) It->ResetToBaseline(); Respawn(); }
void ASketchCharacter::BeginPlay()
{
    Super::BeginPlay();
    bWalkProbe=FParse::Param(FCommandLine::Get(),TEXT("SketchWalkProbe"));
    bRace=FParse::Param(FCommandLine::Get(),TEXT("SketchRace"));
    GetWorldTimerManager().SetTimerForNextTick(this,&ASketchCharacter::Respawn);
    // Play mode (no RL bridge, rendering on): the animated mini-character with a third-person camera (R-16).
    // RL runs (-SketchRLPort) keep the plain capsule; record mode attaches the visual in SketchRLComponent.
    int32 Port=0; FParse::Value(FCommandLine::Get(),TEXT("SketchRLPort="),Port);
    if (Port<=0 && FApp::CanEverRender() && USketchTesterVisual::Attach(this))
    {
        auto* Arm=NewObject<USpringArmComponent>(this); Arm->SetupAttachment(GetCapsuleComponent()); Arm->RegisterComponent();
        Arm->TargetArmLength=520; Arm->SocketOffset=FVector(0,0,160); Arm->bUsePawnControlRotation=true; Arm->bDoCollisionTest=false;
        Camera->AttachToComponent(Arm,FAttachmentTransformRules::SnapToTargetNotIncludingScale,USpringArmComponent::SocketName);
        Camera->bUsePawnControlRotation=false; Camera->SetRelativeRotation(FRotator(-12,0,0));
    }
}
void ASketchCharacter::Tick(float Delta)
{
    Super::Tick(Delta);
    if (!bWalkProbe || bProbeDone) return;
    ProbeElapsed+=Delta;
    if (ProbeElapsed<2) return;
    const FVector P=GetActorLocation();
    const bool Grounded=GetCharacterMovement()->IsMovingOnGround();
    bProbeAirborne|=!Grounded;
    if (const auto* Entity=Cast<ASketchEntity>(GetCharacterMovement()->CurrentFloor.HitResult.GetActor()))
        bTouchedBridge|=Entity->SourceId==TEXT("bridge_1");
    SampleElapsed+=Delta;
    if (SampleElapsed>=0.5f)
    {
        SampleElapsed=0;
        if (!ProbeSamples.IsEmpty()) ProbeSamples+=TEXT(",\n");
        ProbeSamples+=FString::Printf(TEXT("{\"elapsed_s\":%.3f,\"position_cm\":[%.3f,%.3f,%.3f],\"grounded\":%s}"),
            ProbeElapsed,P.X,P.Y,P.Z,Grounded?TEXT("true"):TEXT("false"));
    }
    if (P.X>=7000 || ProbeElapsed>20 || P.Z < -200)
    {
        bProbeDone=true;
        const bool Success=P.X>=7000 && bTouchedBridge && !bProbeAirborne;
        FString Dir;
        if (!FParse::Value(FCommandLine::Get(),TEXT("SketchCaptureDir="),Dir)) Dir=FPaths::ProjectSavedDir();
        IFileManager::Get().MakeDirectory(*Dir,true);
        const FString Report=FString::Printf(TEXT("{\"success\":%s,\"controller\":\"scripted AddMovementInput, not RL\",\"touched_bridge\":%s,\"airborne_during_probe\":%s,\"elapsed_s\":%.3f,\"final_position_cm\":[%.3f,%.3f,%.3f],\"samples\":[%s]}"),
            Success?TEXT("true"):TEXT("false"),bTouchedBridge?TEXT("true"):TEXT("false"),bProbeAirborne?TEXT("true"):TEXT("false"),ProbeElapsed,P.X,P.Y,P.Z,*ProbeSamples);
        FFileHelper::SaveStringToFile(Report,*(Dir/TEXT("walk_probe.json")));
        UE_LOG(LogTemp,Display,TEXT("SketchWorld WALK_PROBE %s bridge=%d airborne=%d final=%s elapsed=%.2f"),
            Success?TEXT("PASS"):TEXT("FAIL"),bTouchedBridge,bProbeAirborne,*P.ToString(),ProbeElapsed);
        return;
    }
    FVector Dir=FVector::ForwardVector;
    if (bRace)
    {
        // R-33 smoke: a scripted stand-in for the player (not a person, not RL) walks the drawn route point by point.
        const ASketchWorldBuilder* B=nullptr;
        for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It) { B=*It; break; }
        if (!B || B->GetRouteM().Num()<2) return;
        const TArray<FVector2D>& R=B->GetRouteM();
        FVector2D To=R[FMath::Min(ProbeTarget,R.Num()-1)]*100-FVector2D(P.X,P.Y);
        while (ProbeTarget<R.Num()-1 && To.Size()<100) { ++ProbeTarget; To=R[ProbeTarget]*100-FVector2D(P.X,P.Y); }
        if (To.Size()<50) return;
        Dir=FVector(To.GetSafeNormal(),0);
    }
    NoteInput(1);
    AddMovementInput(Dir,1);
}
void ASketchCharacter::Respawn()
{
    for (TActorIterator<ASketchWorldBuilder> It(GetWorld());It;++It)
        TeleportTo(It->GetSpawnLocation(),FRotator::ZeroRotator);
    GetCharacterMovement()->StopMovementImmediately();
}
void ASketchCharacter::SetupPlayerInputComponent(UInputComponent* I)
{
    Super::SetupPlayerInputComponent(I);
    I->BindAxis(TEXT("Forward"),this,&ASketchCharacter::Forward); I->BindAxis(TEXT("Right"),this,&ASketchCharacter::Right);
    I->BindAxis(TEXT("Turn"),this,&APawn::AddControllerYawInput); I->BindAxis(TEXT("Look"),this,&APawn::AddControllerPitchInput);
    I->BindAction(TEXT("Jump"),IE_Pressed,this,&ACharacter::Jump); I->BindAction(TEXT("Jump"),IE_Released,this,&ACharacter::StopJumping);
    I->BindAction(TEXT("ApplyRevision"),IE_Pressed,this,&ASketchCharacter::Revision);
    I->BindAction(TEXT("ApplyBaseline"),IE_Pressed,this,&ASketchCharacter::Baseline);
    I->BindAction(TEXT("Respawn"),IE_Pressed,this,&ASketchCharacter::Respawn);
}
