#pragma once
#include "CoreMinimal.h"

// All positions and dimensions in this contract are meters, never image pixels.
struct FSketchEntityDefinition
{
    FString Id, Type, Material, Description, DrawingColor;
    FVector CenterM = FVector::ZeroVector;
    FVector SizeM = FVector::OneVector;
};

struct FSketchSceneDefinition
{
    int32 Revision = 0;
    int32 BaseRevision = 0;
    FVector2D WorldSizeM = FVector2D::ZeroVector;
    FString OriginalPrompt, Description;
    TArray<FSketchEntityDefinition> Entities;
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
