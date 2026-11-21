#pragma once
#include "CoreMinimal.h"

// All positions and dimensions in this contract are meters, never image pixels.
struct FSketchEntityDefinition
{
    FString Id, Type, Material, Description, DrawingColor;
    FString Variant;              // R-19b: per-type look variant (empty = default look)
    FVector CenterM = FVector::ZeroVector;
    FVector SizeM = FVector::OneVector;
    double YawDeg = 0;            // house, bridge: rotation about Z (degrees, X toward Y)
    TArray<FVector2D> PathM;      // road/fence: ordered centerline in meters; river (schema 3): centerline with increasing y
    double WidthM = 0;            // road width / curved river width in meters
    TArray<FVector2D> TreePointsM;// forest: drawn tree positions (optional)
    TArray<FVector2D> OutlineM;   // forest/lake (schema 3): footprint polygon in meters (optional)
    FString Signature() const;    // geometry/material identity for revision diffs
};

struct FSketchSceneDefinition
{
    int32 Revision = 0;
    int32 BaseRevision = 0;
    FVector2D WorldSizeM = FVector2D::ZeroVector;
    FString OriginalPrompt, Description;
    TArray<FSketchEntityDefinition> Entities;
    TArray<FVector2D> RouteM;     // optional drawn route (R-16): start pad, checkpoints, goal; empty = no game layer
    FString TimeOfDay;            // R-32: "day" | "night"; empty = day
};

struct FSketchApplyResult
{
    int32 Created = 0, Updated = 0, Removed = 0, Unchanged = 0;
    FString Error;
    bool bSuccess = false;
};

class FSketchSceneParser
{
public:
    static bool Parse(const FString& Json, FSketchSceneDefinition& Out, FString& Error);
    static FVector ImageToWorldM(FVector2D Point, FVector2D ImageSize, FVector2D WorldSizeM);
};
