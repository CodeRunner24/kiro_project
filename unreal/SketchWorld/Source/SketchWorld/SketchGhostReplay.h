#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SketchTesterVisual.h"
#include "SketchGhostReplay.generated.h"

class USkeletalMeshComponent;

// One recorded trace sample: time since the run start (s), position (m, capsule center), velocity (m/s), floor contact.
struct FSketchGhostSample
{
    double T=0;
    FVector PosM=FVector::ZeroVector;
    FVector VelMS=FVector::ZeroVector;
    bool bGrounded=true;
};

struct FSketchGhostTrack
{
    FString Label, Result;
    bool bLearned=false;
    TArray<FSketchGhostSample> Samples;
    bool bEndLogged=false;
    FName State;
    float Yaw=0;
};

// R-31 ghost runners: replays N recorded playtest runs at once as translucent Kenney testers.
// A replay of recorded traces, not a new run: no physics and no controller; every mesh is NoCollision.
UCLASS()
class SKETCHWORLD_API ASketchGhostReplay : public AActor
{
    GENERATED_BODY()
public:
    ASketchGhostReplay();
    // {ghosts:[{label, learned, result, samples:[[t,x,y,z,vx,vy,vz,grounded],...]}], start_delay_s, record_dir (optional),
    //  camera (optional {eye_m:[x,y,z], target_m:[x,y,z]})}. Creates one body/head mesh pair per ghost.
    bool LoadJsonText(const FString& Json, FString& Error);
    // Spawned by ASketchWorldBuilder::BeginPlay for -SketchGhosts=<abs json path>.
    static ASketchGhostReplay* SpawnFromFile(UWorld* World, const FString& Path);
    // Linear interpolation between the samples around T, clamped to the first/last sample. False without samples.
    static bool Interpolate(const TArray<FSketchGhostSample>& Samples, double T, FSketchGhostSample& Out);
    int32 GetGhostCount() const { return Tracks.Num(); }
    const TArray<FSketchGhostTrack>& GetTracks() const { return Tracks; }
    const TArray<TObjectPtr<USkeletalMeshComponent>>& GetMeshes() const { return Meshes; }
    int32 GetBodyCount() const { return Bodies.Num(); }
    // R-33 race: arrival times in s since the race start, negative = did not arrive. "player", "tester" or "none"; a tie goes to the player.
    static FString RaceWinner(double PlayerS, double GhostS);
    virtual void Tick(float DeltaSeconds) override;
private:
    void Pose(int32 Index, double T, float DeltaSeconds);
    // -SketchRace: ghost 0 waits at its first sample until the player's first movement input, then both clocks start.
    void TickRace(float DeltaSeconds);
    bool bRace=false, bRaceDone=false;
    double RaceStartS=-1, RaceDoneS=-1;
    TArray<FSketchGhostTrack> Tracks;
    UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Meshes;  // every body and head mesh
    UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Bodies;  // one per ghost (heads are attached to their body)
    UPROPERTY() FSketchTesterAssets Assets;
    double StartDelayS=2, StartTimeS=-1, EndS=0;
    FString RecordDir;
    int32 Frame=0, RecordIndex=0;
    bool bHasCamera=false, bExitRequested=false;
    FVector CameraEyeCm=FVector::ZeroVector, CameraTargetCm=FVector::ZeroVector;
};
