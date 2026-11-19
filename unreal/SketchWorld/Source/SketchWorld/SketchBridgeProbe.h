#pragma once
#include "CoreMinimal.h"
#include "SceneDefinition.h"

class UWorld;

// R-20 measurement probe (read-only): samples a bridge's long axis in a built world.
// S is the signed distance from the deck center along the deck axis, in meters.
struct FSketchBridgeSample
{
    double S = 0;
    FString Hit;               // source id of the entity hit by a down trace (ECC_Visibility); "" none; "actor:<name>" non-entity
    FString HitWithoutBridge;  // same trace ignoring the bridge actor
    // Trace against the bridge actor's colliding components only (LineTraceComponent). Needed because the deck top
    // and the terrain top can be coplanar, and then the shared trace may report either actor.
    bool bBridgeOnlyHit = false;
    double BridgeOnlyZ = 0;
    FString TopOwner, SecondOwner;  // owners of the two highest rendered static-mesh top faces (different owners)
    double TopZ = 0, SecondZ = 0;   // meters; NaN-free: owners are "" when nothing is there
};

// Points c + s*(cos yaw, sin yaw) for s in [-(L/2+PadM), L/2+PadM], L = Bridge.SizeM.X.
// Rendered surfaces: every visible UStaticMeshComponent with a mesh, collision or not; the point is tested
// against the mesh's local bounds box (OBB in world space) and the top is the local max-z face.
// Owner: ASketchEntity::SourceId, else "builder:dressing" / "builder:marker", else the actor name.
TArray<FSketchBridgeSample> ProbeBridge(UWorld* W, const FSketchEntityDefinition& Bridge, double StepM=0.05, double PadM=3.0);
