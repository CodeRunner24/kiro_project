#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SketchRLComponent.generated.h"

class ASketchWorldBuilder;

// Opt-in loopback experiment. Ordinary play is unchanged without -SketchRLPort.
UCLASS()
class SKETCHWORLD_API USketchRLComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    USketchRLComponent();
protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;
private:
    class FSocket* Socket=nullptr;
    int32 Port=0, Remaining=15;
    int64 Frame=0;
    double SimulationTime=0;
    FVector2D Action=FVector2D::ZeroVector;
    FString Scene=TEXT("baseline.json");
    FString RecordDir;                 // -SketchRecordDir=: chase-camera frames for video (rendering builds only)
    int32 RecordIndex=0;
    int32 RecordEvery=2, ActionTickScale=1;
    bool bRecordStarted=false;
    struct FFilmShot
    {
        FString Name;
        FVector EyeStart, EyeEnd, LookStart, LookEnd;
        double Seconds=0;
        double Fov=65, FovEnd=-1;          // fov_end: zoom over the shot (negative = keep fov)
        bool bTrackTester=false;
        bool bFollowHeading=false;         // follow_heading: tracking offsets turn with the tester's direction
        TArray<FVector> EyePath, LookPath; // eye_path / look_path: Catmull-Rom curves instead of start/end
        bool bOrbit=false;                 // orbit: circle around a centre with changing radius and height
        FVector OrbitCenter=FVector::ZeroVector;
        double RadiusStart=0, RadiusEnd=0, HeightStart=0, HeightEnd=0, AngleStart=0, AngleEnd=0;
        int32 Ease=1;                      // 0 linear, 1 smoothstep, 2 cubic in-out
    };
    static FVector CurvePoint(const TArray<FVector>& P, double T);
    TArray<FFilmShot> FilmShots;
    double FilmStart=0;
    int32 LastFilmShot=INDEX_NONE;
    void LoadFilmShots(const FString& Path);
    bool ApplyFilmShot(class UCameraComponent& Cam, const FVector& TesterLocation);
    FDelegateHandle ScreenshotHandle;
    TWeakObjectPtr<ASketchWorldBuilder> SceneBuilder;
    FVector ChaseDir=FVector(1,0,0);
    bool bChaseReady=false;           // recording body + camera set up once
    void UpdateChase(class ACharacter* C, float Dt);
    void SaveCaptureBitmap(int32 Width, int32 Height, const TArray<FColor>& Pixels);
    bool Exchange();
    void Fail(const TCHAR* Message);
};
