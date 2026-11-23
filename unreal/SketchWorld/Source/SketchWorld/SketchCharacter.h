#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "SketchCharacter.generated.h"

UCLASS()
class SKETCHWORLD_API ASketchCharacter : public ACharacter
{
    GENERATED_BODY()
public:
    ASketchCharacter();
    // R-33 race: world time (s) of the first non-zero movement input (keyboard or walk probe), -1 before.
    double GetFirstInputTimeS() const { return FirstInputS; }
protected:
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
private:
    UPROPERTY() TObjectPtr<class UCameraComponent> Camera;
    void Forward(float V); void Right(float V);
    void Revision(); void Baseline(); void Respawn();
    bool bWalkProbe=false, bProbeDone=false, bTouchedBridge=false, bProbeAirborne=false;
    float ProbeElapsed=0, SampleElapsed=0;
    double FirstInputS=-1;
    void NoteInput(float V);
    bool bRace=false;
    int32 ProbeTarget=1;  // -SketchRace walk probe: next route point to walk to
    FString ProbeSamples;
};

UCLASS()
class SKETCHWORLD_API ASketchGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ASketchGameMode();
};
