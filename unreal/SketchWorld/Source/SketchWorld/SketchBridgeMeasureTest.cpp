#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "Misc/AutomationTest.h"
#include "Tests/AutomationEditorCommon.h"
#include "SketchBridgeProbe.h"
#include "SketchWorldBuilder.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

// R-20 measurement (not part of the SketchWorld.MVP filter): builds every scene JSON in
// -SketchBridgeMeasureDir=<abs dir> in a new map and writes <name>.unreal.json with the bridge probe samples.
// It changes no runtime behaviour; without the parameter it only logs and passes.
namespace
{
double R4(double V) { return FMath::RoundToDouble(V*10000.0)/10000.0; }

TArray<TSharedPtr<FJsonValue>> Nums(std::initializer_list<double> Vs)
{
    TArray<TSharedPtr<FJsonValue>> A;
    for (double V:Vs) A.Add(MakeShared<FJsonValueNumber>(R4(V)));
    return A;
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchBridgeMeasureTest,"SketchWorld.R20.BridgeMeasure",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchBridgeMeasureTest::RunTest(const FString&)
{
    FString Dir;
    if (!FParse::Value(FCommandLine::Get(),TEXT("SketchBridgeMeasureDir="),Dir) || Dir.IsEmpty())
    { AddInfo(TEXT("No -SketchBridgeMeasureDir given; nothing measured")); return true; }
    const double StepM=0.05, PadM=3.0;
    TArray<FString> Files; IFileManager::Get().FindFiles(Files,*(Dir/TEXT("*.json")),true,false);
    Files.Sort();
    int32 Written=0;
    for (const FString& Name:Files)
    {
        if (Name.EndsWith(TEXT(".unreal.json"))) continue;
        FString Text;
        auto Root=MakeShared<FJsonObject>();
        Root->SetStringField(TEXT("scene"),Name);
        Root->SetStringField(TEXT("engine"),TEXT("UE 5.8.4 NullRHI automation"));
        Root->SetNumberField(TEXT("step_m"),StepM); Root->SetNumberField(TEXT("pad_m"),PadM);
        TArray<TSharedPtr<FJsonValue>> Bridges;
        FSketchSceneDefinition S; FString ParseError;
        if (!FFileHelper::LoadFileToString(Text,*(Dir/Name)))
        { Root->SetBoolField(TEXT("apply_success"),false); Root->SetStringField(TEXT("apply_error"),TEXT("file not readable")); }
        else if (!FSketchSceneParser::Parse(Text,S,ParseError))
        { Root->SetBoolField(TEXT("apply_success"),false); Root->SetStringField(TEXT("apply_error"),TEXT("parse: ")+ParseError); }
        else
        {
            UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
            auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
            const FSketchApplyResult A=Builder->ApplyJson(Text);
            Root->SetBoolField(TEXT("apply_success"),A.bSuccess); Root->SetStringField(TEXT("apply_error"),A.Error);
            if (A.bSuccess)
                for (const auto& E:S.Entities)
                {
                    if (E.Type!=TEXT("bridge")) continue;
                    auto B=MakeShared<FJsonObject>();
                    B->SetStringField(TEXT("id"),E.Id);
                    B->SetArrayField(TEXT("center_m"),Nums({E.CenterM.X,E.CenterM.Y,E.CenterM.Z}));
                    B->SetArrayField(TEXT("size_m"),Nums({E.SizeM.X,E.SizeM.Y,E.SizeM.Z}));
                    B->SetNumberField(TEXT("yaw_deg"),E.YawDeg);
                    TArray<TSharedPtr<FJsonValue>> Samples;
                    for (const FSketchBridgeSample& Sm:ProbeBridge(W,E,StepM,PadM))
                    {
                        auto O=MakeShared<FJsonObject>();
                        O->SetNumberField(TEXT("s"),R4(Sm.S));
                        O->SetStringField(TEXT("hit"),Sm.Hit); O->SetStringField(TEXT("hit_without_bridge"),Sm.HitWithoutBridge);
                        O->SetBoolField(TEXT("bridge_only_hit"),Sm.bBridgeOnlyHit); O->SetNumberField(TEXT("bridge_only_z"),R4(Sm.BridgeOnlyZ));
                        O->SetStringField(TEXT("top_owner"),Sm.TopOwner); O->SetNumberField(TEXT("top_z"),R4(Sm.TopZ));
                        O->SetStringField(TEXT("second_owner"),Sm.SecondOwner); O->SetNumberField(TEXT("second_z"),R4(Sm.SecondZ));
                        Samples.Add(MakeShared<FJsonValueObject>(O));
                    }
                    B->SetArrayField(TEXT("samples"),Samples);
                    Bridges.Add(MakeShared<FJsonValueObject>(B));
                }
            Builder->ClearGenerated();
        }
        Root->SetArrayField(TEXT("bridges"),Bridges);
        FString Out; auto Writer=TJsonWriterFactory<>::Create(&Out);
        FJsonSerializer::Serialize(Root,Writer);
        const FString OutPath=Dir/(FPaths::GetBaseFilename(Name)+TEXT(".unreal.json"));
        TestTrue(FString::Printf(TEXT("Wrote %s"),*OutPath),FFileHelper::SaveStringToFile(Out,*OutPath,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
        AddInfo(FString::Printf(TEXT("SketchBridgeMeasure %s: %d bridge(s), apply_success=%d"),*Name,Bridges.Num(),Root->GetBoolField(TEXT("apply_success"))?1:0));
        ++Written;
    }
    AddInfo(FString::Printf(TEXT("SketchBridgeMeasure wrote %d file(s) in %s"),Written,*Dir));
    return true;
}
#endif
