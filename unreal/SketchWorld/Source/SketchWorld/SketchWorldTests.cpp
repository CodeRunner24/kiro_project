#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "Misc/AutomationTest.h"
#include "Tests/AutomationEditorCommon.h"
#include "SketchWorldBuilder.h"
#include "SketchEntity.h"
#include "SketchBridgeProbe.h"
#include "SketchGhostReplay.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Engine/StaticMesh.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/LightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchRevisionTest,"SketchWorld.MVP.ImportRevisionAndPreservation",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchRevisionTest::RunTest(const FString&)
{
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto A=Builder->LoadScene(TEXT("baseline.json"));
    TestTrue(TEXT("Baseline loaded"),A.bSuccess); if (!A.bSuccess) { AddError(A.Error); return false; }
    TestEqual(TEXT("Exactly four source entities"),Builder->GetEntityCount(),4);
    TestEqual(TEXT("Four actors created"),A.Created,4);
    auto* Bridge=Builder->FindEntity(TEXT("bridge_1")); auto* House=Builder->FindEntity(TEXT("house_1"));
    auto* Terrain=Builder->FindEntity(TEXT("terrain_1"));
    if (!Bridge || !House || !Terrain) { AddError(TEXT("Missing expected actors")); return false; }
    auto* Manual=W->SpawnActor<AActor>(); Manual->Tags.Add(TEXT("ManualDecor"));
    auto* Override=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Mud.M_Mud"));
    House->GetRoof()->SetMaterial(0,Override);
    TestEqual(TEXT("Bridge baseline span in meters"),Bridge->GetBody()->GetRelativeScale3D().X,18.0);
    auto B=Builder->LoadScene(TEXT("bridge_revision.json"));
    TestTrue(TEXT("Revision loaded"),B.bSuccess); TestEqual(TEXT("Only bridge updated"),B.Updated,1);
    TestEqual(TEXT("Three entities unchanged"),B.Unchanged,3); TestEqual(TEXT("No new actor"),B.Created,0);
    TestTrue(TEXT("Bridge identity preserved"),Builder->FindEntity(TEXT("bridge_1"))==Bridge);
    TestTrue(TEXT("House identity preserved"),Builder->FindEntity(TEXT("house_1"))==House);
    TestTrue(TEXT("Terrain identity preserved"),Builder->FindEntity(TEXT("terrain_1"))==Terrain);
    TestTrue(TEXT("Unrelated roof manual material preserved"),House->GetRoof()->GetMaterial(0)==Override);
    TestTrue(TEXT("Separate manual actor preserved"),IsValid(Manual));
    TestEqual(TEXT("Bridge updated span"),Bridge->GetBody()->GetRelativeScale3D().X,24.0);
    auto Repeat=Builder->LoadScene(TEXT("bridge_revision.json"));
    TestTrue(TEXT("Identical repeat accepted"),Repeat.bSuccess); TestEqual(TEXT("Repeat is no-op"),Repeat.Unchanged,4);
    TestEqual(TEXT("Entity count stable"),Builder->GetEntityCount(),4);
    auto Stale=Builder->LoadScene(TEXT("baseline.json"));
    TestFalse(TEXT("Stale revision rejected"),Stale.bSuccess); TestEqual(TEXT("Revision remains two"),Builder->GetSceneRevision(),2);
    FString Bad; FFileHelper::LoadFileToString(Bad,*(FPaths::ProjectContentDir()/TEXT("Scenes/baseline.json")));
    Bad.ReplaceInline(TEXT("\"wood\""),TEXT("\"/Game/InventedMaterial\""));
    auto Rejected=Builder->ApplyJson(Bad); TestFalse(TEXT("Unknown material/path rejected"),Rejected.bSuccess);
    TestEqual(TEXT("Rejected scene did not change bridge"),Bridge->GetBody()->GetRelativeScale3D().X,24.0);
    // Physical geometry queries, distinct from a character walk or RL trial.
    FHitResult Hit;
    TestTrue(TEXT("Land has collision"),W->LineTraceSingleByChannel(Hit,FVector(1000,1000,1000),FVector(1000,1000,-2000),ECC_Visibility));
    TestFalse(TEXT("River has an actual gap without hidden floor"),W->LineTraceSingleByChannel(Hit,FVector(5000,1000,1000),FVector(5000,1000,-2000),ECC_Visibility));
    TestTrue(TEXT("Bridge spans collision gap"),W->LineTraceSingleByChannel(Hit,FVector(5000,3750,1000),FVector(5000,3750,-2000),ECC_Visibility));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchDryTerrainTest,"SketchWorld.MVP.DryTerrainRevision",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchDryTerrainTest::RunTest(const FString&)
{
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    const auto Baseline=Builder->LoadScene(TEXT("baseline.json"));
    if (!Baseline.bSuccess) { AddError(Baseline.Error); return false; }
    auto* Terrain=Builder->FindEntity(TEXT("terrain_1"));
    FString Input;
    TSharedPtr<FJsonObject> Doc;
    if (!FFileHelper::LoadFileToString(Input,*(FPaths::ProjectContentDir()/TEXT("Scenes/baseline.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Input),Doc))
    { AddError(TEXT("Baseline fixture could not be decoded")); return false; }
    TArray<TSharedPtr<FJsonValue>> Dry;
    for (const auto& Value:Doc->GetArrayField(TEXT("entities")))
    {
        const FString Type=Value->AsObject()->GetStringField(TEXT("type"));
        if (Type!=TEXT("river") && Type!=TEXT("bridge")) Dry.Add(Value);
    }
    Doc->SetArrayField(TEXT("entities"),Dry);
    Doc->SetNumberField(TEXT("scene_revision"),2);
    Doc->SetNumberField(TEXT("base_revision"),1);
    FString Revision;
    FJsonSerializer::Serialize(Doc.ToSharedRef(),TJsonWriterFactory<>::Create(&Revision));
    const auto Applied=Builder->ApplyJson(Revision);
    if (!Applied.bSuccess) { AddError(Applied.Error); return false; }
    TestTrue(TEXT("Terrain actor preserved"),Builder->FindEntity(TEXT("terrain_1"))==Terrain);
    TestEqual(TEXT("Terrain refreshed as one continuous slab"),Applied.Updated,1);
    TestNull(TEXT("River actor removed"),Builder->FindEntity(TEXT("river_1")));
    FHitResult Hit;
    TestTrue(TEXT("Former river gap has ground collision"),W->LineTraceSingleByChannel(
        Hit,FVector(5000,1000,1000),FVector(5000,1000,-2000),ECC_Visibility));
    TestTrue(TEXT("Ground collision belongs to the terrain"),Hit.GetActor()==Terrain);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchScaleTest,"SketchWorld.MVP.BoundsScaleAndValidation",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchScaleTest::RunTest(const FString&)
{
    FString Argument;
    FParse::Value(TEXT("-SketchBaseline=drawing_a.json"),TEXT("SketchBaseline="),Argument,false);
    TestEqual(TEXT("Command-line scene filename retains extension"),Argument,FString(TEXT("drawing_a.json")));
    TestTrue(TEXT("1024x768 image center maps to 50x37.5 meters"),FSketchSceneParser::ImageToWorldM(FVector2D(512,384),FVector2D(1024,768),FVector2D(100,75)).Equals(FVector(50,37.5,0)));
    FString Json; FFileHelper::LoadFileToString(Json,*(FPaths::ProjectContentDir()/TEXT("Scenes/baseline.json")));
    FSketchSceneDefinition S; FString Error;
    TestTrue(TEXT("Fixture valid"),FSketchSceneParser::Parse(Json,S,Error));
    TestTrue(TEXT("Explicit world size"),S.WorldSizeM.Equals(FVector2D(100,75)));
    FString Bounds=Json; Bounds.ReplaceInline(TEXT("100.0"),TEXT("20.0"));
    TestFalse(TEXT("Out-of-bounds entities rejected"),FSketchSceneParser::Parse(Bounds,S,Error));
    FString Path=Json; Path.ReplaceInline(TEXT("\"drawing_color\": \"brown\""),TEXT("\"material_path\": \"/Game/NotAllowed\""));
    TestFalse(TEXT("Explicit model asset path rejected"),FSketchSceneParser::Parse(Path,S,Error));
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto Typed=Builder->LoadScene(TEXT("drawing_user_a.json"));
    TestTrue(TEXT("Explicit user 100x60 meter choice imports"),Typed.bSuccess);
    if (!Typed.bSuccess) { AddError(Typed.Error); return false; }
    auto* River=Builder->FindEntity(TEXT("river_1"));
    auto* Bridge=Builder->FindEntity(TEXT("bridge_1"));
    auto* Terrain=Builder->FindEntity(TEXT("terrain_1"));
    if (!River || !Bridge || !Terrain) { AddError(TEXT("Missing user-scale actor")); return false; }
    TestTrue(TEXT("User scale center maps to 5000x3000 centimeters"),Bridge->GetBody()->GetComponentLocation().Equals(FVector(5000,3000,-20),0.01));
    TestEqual(TEXT("100m width scales bridge span to 18m"),Bridge->GetBody()->GetRelativeScale3D().X,18.0);
    TestEqual(TEXT("User world length 60m"),Terrain->GetBody()->GetRelativeScale3D().Y,60.0);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchDrawingTest,"SketchWorld.MVP.TwoDrawingsAndMeters",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchDrawingTest::RunTest(const FString&)
{
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto First=Builder->LoadScene(TEXT("drawing_a.json"));
    TestTrue(TEXT("Image A imported"),First.bSuccess);
    if (!First.bSuccess) { AddError(First.Error); return false; }
    auto* Bridge=Builder->FindEntity(TEXT("bridge_1"));
    auto* House=Builder->FindEntity(TEXT("house_1"));
    auto* River=Builder->FindEntity(TEXT("river_1"));
    auto* Terrain=Builder->FindEntity(TEXT("terrain_1"));
    if (!Bridge || !House || !River || !Terrain) { AddError(TEXT("Missing image-derived entity")); return false; }
    TestTrue(TEXT("Paper scale becomes 2500,1500 Unreal cm at map center"),
        Bridge->GetBody()->GetComponentLocation().Equals(FVector(2500,1500,-20),0.01));
    TestEqual(TEXT("9m bridge remains 9m"),Bridge->GetBody()->GetRelativeScale3D().X,9.0);
    TestEqual(TEXT("River initially 6m"),River->GetBody()->GetRelativeScale3D().X,6.0);
    TestEqual(TEXT("Terrain is 30m long"),Terrain->GetBody()->GetRelativeScale3D().Y,30.0);
    auto* ManualMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Mud.M_Mud"));
    House->GetRoof()->SetMaterial(0,ManualMaterial);
    FHitResult Hit;
    TestTrue(TEXT("Before revision x=20m y=5m is land"),W->LineTraceSingleByChannel(Hit,FVector(2000,500,1000),FVector(2000,500,-2000),ECC_Visibility));
    auto Second=Builder->LoadScene(TEXT("drawing_b.json"));
    TestTrue(TEXT("Image B imported"),Second.bSuccess);
    TestEqual(TEXT("River and dependent terrain updated"),Second.Updated,2);
    TestEqual(TEXT("House and bridge unchanged"),Second.Unchanged,2);
    TestEqual(TEXT("No duplicate actor"),Second.Created,0);
    TestEqual(TEXT("Count remains four"),Builder->GetEntityCount(),4);
    TestTrue(TEXT("River actor identity preserved"),Builder->FindEntity(TEXT("river_1"))==River);
    TestTrue(TEXT("Bridge actor identity preserved"),Builder->FindEntity(TEXT("bridge_1"))==Bridge);
    TestTrue(TEXT("House actor identity preserved"),Builder->FindEntity(TEXT("house_1"))==House);
    TestTrue(TEXT("Manual roof material preserved"),House->GetRoof()->GetMaterial(0)==ManualMaterial);
    TestEqual(TEXT("Image-derived river is now 14m"),River->GetBody()->GetRelativeScale3D().X,14.0);
    TestFalse(TEXT("Previously dry x=20m y=5m becomes river gap"),W->LineTraceSingleByChannel(Hit,FVector(2000,500,1000),FVector(2000,500,-2000),ECC_Visibility));
    TestFalse(TEXT("New bank to bridge entry has physical gap"),W->LineTraceSingleByChannel(Hit,FVector(1900,1500,1000),FVector(1900,1500,-2000),ECC_Visibility));
    TestTrue(TEXT("Existing bridge deck still has collision"),W->LineTraceSingleByChannel(Hit,FVector(2500,1500,1000),FVector(2500,1500,-2000),ECC_Visibility));
    auto Repeat=Builder->LoadScene(TEXT("drawing_b.json"));
    TestTrue(TEXT("Repeat revision accepted"),Repeat.bSuccess);
    TestEqual(TEXT("Repeated image B unchanged"),Repeat.Unchanged,4);
    TestTrue(TEXT("50x30 pixel mapping"),FSketchSceneParser::ImageToWorldM(FVector2D(500,300),FVector2D(1000,600),FVector2D(50,30)).Equals(FVector(25,15,0)));
    return true;
}

// R-12: schema 3 curved river. Collision must follow the centerline, not the bounding box.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchCurvedRiverTest,"SketchWorld.MVP.CurvedRiver",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchCurvedRiverTest::RunTest(const FString&)
{
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto A=Builder->LoadScene(TEXT("curved_river.json"));
    TestTrue(TEXT("Curved river scene loaded"),A.bSuccess); if (!A.bSuccess) { AddError(A.Error); return false; }
    TestEqual(TEXT("Five entities created"),A.Created,5);
    auto* Terrain=Builder->FindEntity(TEXT("terrain_1"));
    if (!Terrain) { AddError(TEXT("Missing terrain")); return false; }
    TestEqual(TEXT("40 m world -> 160 slices x 2 bank boxes"),Terrain->GetExtraCount(),320);
    auto Down=[W](double X,double Y){ FHitResult H; return W->LineTraceSingleByChannel(H,FVector(X*100,Y*100,1000),FVector(X*100,Y*100,-2000),ECC_Visibility); };
    // Bbox is x 22..39 for all y. At y=12 the channel is x 22..28 (center 25).
    TestFalse(TEXT("Channel center at y=12 (x=25) is a gap"),Down(25,12));
    TestTrue(TEXT("Bbox center line at y=12 (x=30.5) is land"),Down(30.5,12));
    TestTrue(TEXT("East bank inside bbox at y=12 (x=36) is land"),Down(36,12));
    TestFalse(TEXT("Channel at y=34 (x=35.25) is a gap"),Down(35.25,34));
    TestTrue(TEXT("West bank at y=34 (x=31) is land"),Down(31,34));
    TestTrue(TEXT("Bridge deck center has collision"),Down(36,29));
    auto Repeat=Builder->LoadScene(TEXT("curved_river.json"));
    TestTrue(TEXT("Repeat accepted"),Repeat.bSuccess);
    TestEqual(TEXT("Repeat is a no-op"),Repeat.Unchanged,5);
    TestEqual(TEXT("No new actor"),Repeat.Created,0);
    return true;
}

// R-13: schema 3 outline polygons. Trees stay inside a concave forest; a lake notch is dry land.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchOutlineTest,"SketchWorld.MVP.OutlinePolygons",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchOutlineTest::RunTest(const FString&)
{
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto A=Builder->LoadScene(TEXT("outlines_v3.json"));
    TestTrue(TEXT("Outline scene loaded"),A.bSuccess); if (!A.bSuccess) { AddError(A.Error); return false; }
    auto* Forest=Builder->FindEntity(TEXT("forest_1"));
    if (!Forest) { AddError(TEXT("Missing forest")); return false; }
    // Independent of PointInPolygon: the L outline is the union of x 4..20 / y 4..10 and x 4..10 / y 4..22.
    int32 Trunks=0, Outside=0;
    for (const auto& C:Forest->GetExtras())
    {
        if (!IsValid(C) || C->GetCollisionEnabled()==ECollisionEnabled::NoCollision) continue;
        ++Trunks;
        const FVector P=C->GetComponentLocation()/100.0;
        const bool In=(P.X>=4 && P.X<=20 && P.Y>=4 && P.Y<=10) || (P.X>=4 && P.X<=10 && P.Y>=4 && P.Y<=22);
        if (!In) { ++Outside; AddInfo(FString::Printf(TEXT("Trunk outside outline at %.2f, %.2f"),P.X,P.Y)); }
    }
    TestEqual(TEXT("Outline area 168 m2 -> 17 trunks"),Trunks,17);
    TestEqual(TEXT("Every trunk inside the L outline"),Outside,0);
    auto Shore=[W](double X,double Y){ FHitResult H; return W->LineTraceSingleByChannel(H,FVector(X*100,Y*100,300),FVector(X*100,Y*100,10),ECC_Visibility); };
    TestFalse(TEXT("Lake notch (44, 17): inside bbox, outside polygon, no collider"),Shore(44,17));
    TestTrue(TEXT("Lake body (50, 13) blocks at the shore collider"),Shore(50,13));
    TestTrue(TEXT("Lake west arm (40, 17) blocks"),Shore(40,17));
    TestTrue(TEXT("Polygon test: notch outside"),!ASketchEntity::PointInPolygon({{38,6},{54,6},{54,20},{46,20},{46,12},{42,12},{42,20},{38,20}},FVector2D(44,17)));
    auto Repeat=Builder->LoadScene(TEXT("outlines_v3.json"));
    TestTrue(TEXT("Repeat accepted"),Repeat.bSuccess);
    TestEqual(TEXT("Repeat is a no-op"),Repeat.Unchanged,5);
    return true;
}

// R-16: the drawn route becomes a start pad, checkpoints and a goal. Markers are visual only and are not entities.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchGameLayerTest,"SketchWorld.MVP.GameLayer",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchGameLayerTest::RunTest(const FString&)
{
    FString Json; FFileHelper::LoadFileToString(Json,*(FPaths::ProjectContentDir()/TEXT("Scenes/drawing_combined.json")));
    FSketchSceneDefinition S; FString Error;
    TestTrue(TEXT("Fixture with route_m parses"),FSketchSceneParser::Parse(Json,S,Error));
    if (S.RouteM.Num()<2) { AddError(TEXT("drawing_combined.json has no route_m")); return false; }
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto A=Builder->LoadScene(TEXT("drawing_combined.json"));
    TestTrue(TEXT("Scene loaded"),A.bSuccess); if (!A.bSuccess) { AddError(A.Error); return false; }
    TestEqual(TEXT("Entity count equals scene entities (markers are not entities)"),Builder->GetEntityCount(),S.Entities.Num());
    TestEqual(TEXT("Created stat counts entities only"),A.Created,S.Entities.Num());
    TestTrue(TEXT("Start pad, checkpoints and goal: more than 2 markers"),Builder->GetMarkers().Num()>2);
    int32 Colliding=0;
    for (const auto& M:Builder->GetMarkers()) if (!IsValid(M) || M->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) ++Colliding;
    TestEqual(TEXT("All markers NoCollision"),Colliding,0);
    // World look (R-16): outer ground ring + scattered CC0 dressing, water body, house details; all visual only.
    TestTrue(TEXT("Ring (4) + at least 10 dressing items"),Builder->GetDressing().Num()>=14);
    for (const auto& M:Builder->GetDressing()) if (!IsValid(M) || M->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) ++Colliding;
    TestEqual(TEXT("All dressing NoCollision"),Colliding,0);
    auto* River=Builder->FindEntity(TEXT("river_1")); auto* House=Builder->FindEntity(TEXT("house_1"));
    if (!River || !House) { AddError(TEXT("Missing river/house")); return false; }
    TestEqual(TEXT("Straight river: water body + two sand bank strips"),River->GetExtraCount(),3);
    TestEqual(TEXT("House has door, two windows, chimney"),House->GetExtraCount(),4);
    for (const auto* Part:{River,House}) for (const auto& C:Part->GetExtras()) if (!IsValid(C) || C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) ++Colliding;
    TestEqual(TEXT("Water body and house details NoCollision"),Colliding,0);
    FHitResult Hit; const double Rx=S.Entities.FindByPredicate([](const auto& E){return E.Type==TEXT("river");})->CenterM.X*100;
    TestFalse(TEXT("River gap still has no hidden floor"),W->LineTraceSingleByChannel(Hit,FVector(Rx,500,1000),FVector(Rx,500,-2000),ECC_Visibility));
    TestTrue(TEXT("Spawn at the first route point (cm, z 100)"),Builder->GetSpawnLocation().Equals(FVector(S.RouteM[0].X*100,S.RouteM[0].Y*100,100),0.01));
    const FVector2D G=S.RouteM.Last();
    TestFalse(TEXT("Far from the goal: not reached"),Builder->UpdateGoal(FVector(S.RouteM[0].X*100,S.RouteM[0].Y*100,100),10.0));
    TestTrue(TEXT("At the goal: reached"),Builder->UpdateGoal(FVector(G.X*100+50,G.Y*100,100),13.5));
    TestEqual(TEXT("Reach time measured from the first call"),Builder->GetGoalReachTimeS(),3.5);
    TestFalse(TEXT("Reported only once"),Builder->UpdateGoal(FVector(G.X*100,G.Y*100,100),14.0));
    auto Repeat=Builder->LoadScene(TEXT("drawing_combined.json"));
    TestEqual(TEXT("Repeat is a no-op"),Repeat.Unchanged,S.Entities.Num());
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchAuthoredGameplayTest,"SketchWorld.MVP.AuthoredGameplay",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchAuthoredGameplayTest::RunTest(const FString&)
{
    FString Source;
    if (!FFileHelper::LoadFileToString(Source,*(FPaths::ProjectContentDir()/TEXT("Scenes/drawing_combined.json")))) return false;
    TSharedPtr<FJsonObject> Doc;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source),Doc)) return false;
    auto Entities=Doc->GetArrayField(TEXT("entities"));
    auto Add=[&Entities](const FString& Id,const FString& Type,double X)
    {
        FString Snippet=FString::Printf(TEXT("{\"id\":\"%s\",\"type\":\"%s\",\"center_m\":[%f,7,0],\"size_m\":[0.5,0.5,0.5],\"material_type\":\"stone\"}"),*Id,*Type,X);
        TSharedPtr<FJsonObject> Object;
        if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Snippet),Object))
            Entities.Add(MakeShared<FJsonValueObject>(Object));
    };
    Add(TEXT("cp_probe"),TEXT("checkpoint"),6);
    Add(TEXT("loot_probe"),TEXT("collectible"),10);
    Doc->SetArrayField(TEXT("entities"),Entities);
    FString Json;
    FJsonSerializer::Serialize(Doc.ToSharedRef(),TJsonWriterFactory<>::Create(&Json));
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto Applied=Builder->ApplyJson(Json);
    if (!TestTrue(TEXT("Authored marks load from the world document"),Applied.bSuccess)) { AddError(Applied.Error); return false; }
    auto* Item=Builder->FindEntity(TEXT("loot_probe"));
    if (!TestNotNull(TEXT("Collectible actor"),Item)) return false;
    TestEqual(TEXT("Collectible visual has no collision"),Item->GetExtras()[0]->GetCollisionEnabled(),ECollisionEnabled::NoCollision);
    const FVector2D Goal=Builder->GetRouteM().Last()*100;
    TestFalse(TEXT("Explicit checkpoint gates the goal"),Builder->UpdateGoal(FVector(Goal.X,Goal.Y,90),1));
    Builder->UpdateGoal(FVector(600,700,90),2);
    TestEqual(TEXT("Checkpoint triggers"),Builder->GetReachedCheckpoints(),1);
    Builder->UpdateGoal(FVector(1000,700,90),3);
    Builder->UpdateGoal(FVector(1000,700,90),4);
    TestEqual(TEXT("Collectible awards progress exactly once"),Builder->GetCollectedItems(),1);
    TestTrue(TEXT("Collectible disappears when picked up"),Item->IsHidden());
    TestTrue(TEXT("Goal works after checkpoint"),Builder->UpdateGoal(FVector(Goal.X,Goal.Y,90),5));
    return true;
}

// R-19b: every variant value and every new type. Variants change the look only; props follow the per-type collision rule.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchVariantsTest,"SketchWorld.MVP.Variants",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchVariantsTest::RunTest(const FString&)
{
    FString Json; FFileHelper::LoadFileToString(Json,*(FPaths::ProjectContentDir()/TEXT("Scenes/variants_v1.json")));
    FSketchSceneDefinition S; FString Error;
    TestTrue(TEXT("variants_v1 parses"),FSketchSceneParser::Parse(Json,S,Error));
    FString Bad=Json; Bad.ReplaceInline(TEXT("\"variant\": \"brick\""),TEXT("\"variant\": \"glass\""));
    TestFalse(TEXT("Unknown house variant rejected"),FSketchSceneParser::Parse(Bad,S,Error));
    TestEqual(TEXT("Error lists the allowed values"),Error,
        FString(TEXT("variant for house must be one of: wood, stone, brick, timber_gable, stone_gable")));
    Bad=Json; Bad.ReplaceInline(TEXT("\"type\": \"well\""),TEXT("\"type\": \"well\", \"variant\": \"stone\""));
    TestFalse(TEXT("Variant on a type without variants rejected"),FSketchSceneParser::Parse(Bad,S,Error));
    FSketchSceneParser::Parse(Json,S,Error);
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto A=Builder->LoadScene(TEXT("variants_v1.json"));
    TestTrue(TEXT("Scene loaded"),A.bSuccess); if (!A.bSuccess) { AddError(A.Error); return false; }
    TestEqual(TEXT("All entities created"),A.Created,S.Entities.Num());
    auto Mat=[](const TCHAR* N){ return LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/SketchWorld/Materials/%s.%s"),N,N)); };
    auto Get=[&](const TCHAR* Id){ ASketchEntity* E=Builder->FindEntity(Id); if (!E) AddError(FString::Printf(TEXT("missing %s"),Id)); return E; };
    auto HasMesh=[](ASketchEntity* E,const TCHAR* Part){ for (const auto& C:E->GetExtras()) if (IsValid(C) && C->GetStaticMesh() && C->GetStaticMesh()->GetName().Contains(Part)) return true; return false; };
    auto FirstExtraMat=[](ASketchEntity* E){ return E->GetExtraCount()>0?E->GetExtras()[0]->GetMaterial(0):nullptr; };
    for (const TCHAR* Id:{TEXT("terrain_1"),TEXT("house_wood"),TEXT("house_stone"),TEXT("house_brick"),TEXT("bridge_wood"),TEXT("bridge_stone"),TEXT("forest_oak"),
        TEXT("forest_pine"),TEXT("forest_autumn"),TEXT("forest_mixed"),TEXT("meadow_lawn"),TEXT("meadow_flowers"),TEXT("meadow_dry"),TEXT("meadow_autumn"),TEXT("field_1"),
        TEXT("sand_1"),TEXT("road_dirt"),TEXT("road_cobble"),TEXT("tower_square"),TEXT("tower_hex"),TEXT("windmill_1"),TEXT("watermill_1"),TEXT("well_1"),
        TEXT("campfire_1"),TEXT("tent_1"),TEXT("lamp_1"),TEXT("stall_1")}) if (!Get(Id)) return false;
    // Look: each variant renders differently.
    TestTrue(TEXT("Terrain meadow_flowers -> M_Meadow"),Get(TEXT("terrain_1"))->GetBody()->GetMaterial(0)==Mat(TEXT("M_Meadow")));
    TestTrue(TEXT("House wood -> M_Wood"),Get(TEXT("house_wood"))->GetBody()->GetMaterial(0)==Mat(TEXT("M_Wood")));
    TestTrue(TEXT("House stone -> M_Stone"),Get(TEXT("house_stone"))->GetBody()->GetMaterial(0)==Mat(TEXT("M_Stone")));
    TestTrue(TEXT("House brick -> M_Brick"),Get(TEXT("house_brick"))->GetBody()->GetMaterial(0)==Mat(TEXT("M_Brick")));
    TestTrue(TEXT("Bridge wood -> M_Wood"),Get(TEXT("bridge_wood"))->GetBody()->GetMaterial(0)==Mat(TEXT("M_Wood")));
    TestTrue(TEXT("Bridge stone -> M_Stone"),Get(TEXT("bridge_stone"))->GetBody()->GetMaterial(0)==Mat(TEXT("M_Stone")));
    TestTrue(TEXT("Road dirt -> M_Mud"),FirstExtraMat(Get(TEXT("road_dirt")))==Mat(TEXT("M_Mud")));
    TestTrue(TEXT("Road cobble -> M_Cobble"),FirstExtraMat(Get(TEXT("road_cobble")))==Mat(TEXT("M_Cobble")));
    TestTrue(TEXT("Tower stone_square uses the square base"),HasMesh(Get(TEXT("tower_square")),TEXT("square-base")));
    TestTrue(TEXT("Tower hexagon uses the hexagon base"),HasMesh(Get(TEXT("tower_hex")),TEXT("hexagon-base")));
    TestTrue(TEXT("Forest oak: oaks only"),HasMesh(Get(TEXT("forest_oak")),TEXT("tree_oak")) && !HasMesh(Get(TEXT("forest_oak")),TEXT("pine")));
    TestTrue(TEXT("Forest pine: pines only"),HasMesh(Get(TEXT("forest_pine")),TEXT("pine")) && !HasMesh(Get(TEXT("forest_pine")),TEXT("tree_oak")));
    TestTrue(TEXT("Forest autumn: fall trees"),HasMesh(Get(TEXT("forest_autumn")),TEXT("_fall")) && !HasMesh(Get(TEXT("forest_autumn")),TEXT("pine")));
    TestTrue(TEXT("Forest mixed: oak and pine"),HasMesh(Get(TEXT("forest_mixed")),TEXT("tree_oak")) && HasMesh(Get(TEXT("forest_mixed")),TEXT("pine")));
    TestTrue(TEXT("Meadow lawn -> M_Lawn"),FirstExtraMat(Get(TEXT("meadow_lawn")))==Mat(TEXT("M_Lawn")));
    TestTrue(TEXT("Meadow flowers -> M_Meadow + flowers"),FirstExtraMat(Get(TEXT("meadow_flowers")))==Mat(TEXT("M_Meadow")) && HasMesh(Get(TEXT("meadow_flowers")),TEXT("flower")));
    TestFalse(TEXT("Meadow lawn has no flowers"),HasMesh(Get(TEXT("meadow_lawn")),TEXT("flower")));
    TestTrue(TEXT("Meadow dry_grass -> M_DryGrass"),FirstExtraMat(Get(TEXT("meadow_dry")))==Mat(TEXT("M_DryGrass")));
    TestTrue(TEXT("Meadow autumn -> M_Autumn"),FirstExtraMat(Get(TEXT("meadow_autumn")))==Mat(TEXT("M_Autumn")));
    TestTrue(TEXT("Field -> M_Field + wheat"),FirstExtraMat(Get(TEXT("field_1")))==Mat(TEXT("M_Field")) && HasMesh(Get(TEXT("field_1")),TEXT("wheat")));
    TestTrue(TEXT("Sand -> M_Sand"),FirstExtraMat(Get(TEXT("sand_1")))==Mat(TEXT("M_Sand")));
    for (const TCHAR* Id:{TEXT("windmill_1"),TEXT("watermill_1"),TEXT("campfire_1"),TEXT("tent_1"),TEXT("lamp_1"),TEXT("stall_1")})
        TestTrue(FString::Printf(TEXT("%s uses its CC0 model"),Id),HasMesh(Get(Id),*FString(Id).LeftChop(2).Replace(TEXT("lamp"),TEXT("lantern")).Replace(TEXT("stall"),TEXT("stall-red")).Replace(TEXT("campfire"),TEXT("campfire_stones"))));
    // Collision rule: blocking props hit at their center; small props and regions leave only the terrain.
    auto HitId=[W](double X,double Y){ FHitResult H; if (!W->LineTraceSingleByChannel(H,FVector(X*100,Y*100,1500),FVector(X*100,Y*100,-2000),ECC_Visibility)) return FString();
        const auto* E=Cast<ASketchEntity>(H.GetActor()); return E?E->SourceId:FString(TEXT("?")); };
    for (const auto& E:S.Entities)
    {
        const bool Prop=ASketchEntity::PropBlocks(E.Type) || E.Type==TEXT("campfire") || E.Type==TEXT("lamp");
        const bool Region=E.Type==TEXT("meadow") || E.Type==TEXT("field") || E.Type==TEXT("sand");
        if (!Prop && !Region) continue;
        const FString Expected=ASketchEntity::PropBlocks(E.Type)?E.Id:FString(TEXT("terrain_1"));
        TestEqual(FString::Printf(TEXT("Downward trace at %s hits %s"),*E.Id,*Expected),HitId(E.CenterM.X,E.CenterM.Y),Expected);
    }
    // The remaining terrain variants, as revisions: only the terrain is updated.
    TSharedPtr<FJsonObject> Root; FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Root);
    int32 Rev=1;
    for (const TCHAR* V:{TEXT("lawn"),TEXT("dry_grass"),TEXT("autumn")})
    {
        Root->GetArrayField(TEXT("entities"))[0]->AsObject()->SetStringField(TEXT("variant"),V);
        Root->SetNumberField(TEXT("base_revision"),Rev); Root->SetNumberField(TEXT("scene_revision"),++Rev);
        FString Doc; FJsonSerializer::Serialize(Root.ToSharedRef(),TJsonWriterFactory<>::Create(&Doc));
        const auto R=Builder->ApplyJson(Doc);
        TestTrue(FString::Printf(TEXT("Terrain %s revision applied"),V),R.bSuccess);
        TestEqual(FString::Printf(TEXT("Terrain %s: only the terrain updated"),V),R.Updated,1);
        TestTrue(FString::Printf(TEXT("Terrain %s material"),V),Get(TEXT("terrain_1"))->GetBody()->GetMaterial(0)==ASketchEntity::GroundMaterial(V));
    }
    TestEqual(TEXT("Entity count unchanged"),Builder->GetEntityCount(),S.Entities.Num());
    return true;
}

// R-15: live editor sync. Rebased apply keeps identity; generated actors are transient in an editor level.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchEditorSyncTest,"SketchWorld.MVP.EditorSync",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchEditorSyncTest::RunTest(const FString&)
{
    auto ParseObj=[](const FString& Text){ TSharedPtr<FJsonObject> O; FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),O); return O; };
    FString Baseline, Revision;
    FFileHelper::LoadFileToString(Baseline,*(FPaths::ProjectContentDir()/TEXT("Scenes/baseline.json")));
    FFileHelper::LoadFileToString(Revision,*(FPaths::ProjectContentDir()/TEXT("Scenes/bridge_revision.json")));
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    TestTrue(TEXT("Test map is an editor world"),W->WorldType==EWorldType::Editor);
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    auto R1=ParseObj(Builder->ApplySceneJsonText(Baseline));
    if (!R1.IsValid()) { AddError(TEXT("ApplySceneJsonText did not return JSON")); return false; }
    TestTrue(TEXT("First sync succeeds"),R1->GetBoolField(TEXT("success")));
    TestEqual(TEXT("First sync creates 4"),static_cast<int32>(R1->GetNumberField(TEXT("created"))),4);
    TestEqual(TEXT("First sync revision 1"),static_cast<int32>(R1->GetNumberField(TEXT("revision"))),1);
    TestEqual(TEXT("Entity count in result"),static_cast<int32>(R1->GetNumberField(TEXT("entity_count"))),4);
    auto* Bridge=Builder->FindEntity(TEXT("bridge_1"));
    if (!Bridge) { AddError(TEXT("Missing bridge_1")); return false; }
    TestTrue(TEXT("Editor-world entity is transient"),Bridge->HasAnyFlags(RF_Transient));
    TestTrue(TEXT("Editor-world entity tagged SketchEditorSync"),Bridge->Tags.Contains(TEXT("SketchEditorSync")));
    TestTrue(TEXT("Builder markers/dressing are transient"),Builder->GetDressing().Num()>0 && Builder->GetDressing()[0]->HasAnyFlags(RF_Transient));
    TestTrue(TEXT("Synced document kept for Play In Editor"),Builder->GetEditorSyncDocument().Contains(TEXT("bridge_1")));
    auto R2=ParseObj(Builder->ApplySceneJsonText(Baseline));
    TestTrue(TEXT("Same text again is not rejected as stale"),R2->GetBoolField(TEXT("success")));
    TestEqual(TEXT("Same text again: unchanged 4"),static_cast<int32>(R2->GetNumberField(TEXT("unchanged"))),4);
    TestEqual(TEXT("Same text again: updated 0"),static_cast<int32>(R2->GetNumberField(TEXT("updated"))),0);
    TestEqual(TEXT("Same text again: created 0"),static_cast<int32>(R2->GetNumberField(TEXT("created"))),0);
    TestEqual(TEXT("Revision rebased to 2"),static_cast<int32>(R2->GetNumberField(TEXT("revision"))),2);
    auto R3=ParseObj(Builder->ApplySceneJsonText(Revision));
    TestTrue(TEXT("Bridge revision succeeds"),R3->GetBoolField(TEXT("success")));
    TestEqual(TEXT("Bridge revision: updated 1"),static_cast<int32>(R3->GetNumberField(TEXT("updated"))),1);
    TestEqual(TEXT("Bridge revision: unchanged 3"),static_cast<int32>(R3->GetNumberField(TEXT("unchanged"))),3);
    TestTrue(TEXT("Bridge actor identity preserved"),Builder->FindEntity(TEXT("bridge_1"))==Bridge);
    TestEqual(TEXT("Bridge updated span"),Bridge->GetBody()->GetRelativeScale3D().X,24.0);
    auto Summary=ParseObj(Builder->GetSyncSummary());
    if (!Summary.IsValid()) { AddError(TEXT("GetSyncSummary did not return JSON")); return false; }
    TestEqual(TEXT("Summary revision 3"),static_cast<int32>(Summary->GetNumberField(TEXT("revision"))),3);
    const auto& List=Summary->GetArrayField(TEXT("entities"));
    TestEqual(TEXT("Summary lists 4 ids"),List.Num(),4);
    bool BridgeListed=false;
    for (const auto& V:List)
    {
        const auto O=V->AsObject();
        TestEqual(TEXT("Label equals id"),O->GetStringField(TEXT("label")),O->GetStringField(TEXT("id")));
        if (O->GetStringField(TEXT("id"))==TEXT("bridge_1")) BridgeListed=O->GetStringField(TEXT("actor_name"))==Bridge->GetName();
    }
    TestTrue(TEXT("bridge_1 listed with its actor name"),BridgeListed);
    auto Bad=ParseObj(Builder->ApplySceneJsonText(TEXT("not json")));
    TestFalse(TEXT("Invalid text rejected"),Bad->GetBoolField(TEXT("success")));
    TestEqual(TEXT("Invalid text error"),Bad->GetStringField(TEXT("error")),FString(TEXT("Invalid JSON object")));
    TestEqual(TEXT("Rejected text left 4 entities"),Builder->GetEntityCount(),4);
    Builder->ClearGenerated();
    TestEqual(TEXT("ClearGenerated: entity count 0"),Builder->GetEntityCount(),0);
    TestEqual(TEXT("ClearGenerated: revision 0"),Builder->GetSceneRevision(),0);
    TestFalse(TEXT("ClearGenerated destroyed the bridge actor"),IsValid(Bridge));
    TestEqual(TEXT("ClearGenerated: no dressing"),Builder->GetDressing().Num(),0);
    TestTrue(TEXT("ClearGenerated: synced document reset"),Builder->GetEditorSyncDocument().IsEmpty());
    auto R4=ParseObj(Builder->ApplySceneJsonText(Baseline));
    TestEqual(TEXT("Sync after clear creates 4"),static_cast<int32>(R4->GetNumberField(TEXT("created"))),4);
    TestEqual(TEXT("Sync after clear restarts at revision 1"),static_cast<int32>(R4->GetNumberField(TEXT("revision"))),1);
    return true;
}

namespace
{
TSharedPtr<FJsonObject> LoadSceneObject(const TCHAR* Name)
{
    FString J; FFileHelper::LoadFileToString(J,*(FPaths::ProjectContentDir()/TEXT("Scenes")/Name));
    TSharedPtr<FJsonObject> O; FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(J),O); return O;
}
FString SceneText(const TSharedPtr<FJsonObject>& O)
{ FString Out; FJsonSerializer::Serialize(O.ToSharedRef(),TJsonWriterFactory<>::Create(&Out)); return Out; }
TSharedPtr<FJsonObject> SceneEntity(const TSharedPtr<FJsonObject>& O,const TCHAR* Id)
{
    for (const auto& V:O->GetArrayField(TEXT("entities"))) if (V->AsObject()->GetStringField(TEXT("id"))==Id) return V->AsObject();
    return nullptr;
}
TArray<TSharedPtr<FJsonValue>> PointList(std::initializer_list<FVector2D> Ps)
{
    TArray<TSharedPtr<FJsonValue>> A;
    for (const auto& P:Ps) A.Add(MakeShared<FJsonValueArray>(TArray<TSharedPtr<FJsonValue>>{MakeShared<FJsonValueNumber>(P.X),MakeShared<FJsonValueNumber>(P.Y)}));
    return A;
}
void SetPoint(const TSharedPtr<FJsonObject>& O,const TCHAR* Field,int32 Index,FVector2D P)
{
    TArray<TSharedPtr<FJsonValue>> A=O->GetArrayField(Field);
    A[Index]=PointList({P})[0]; O->SetArrayField(Field,A);
}
}

// Review follow-up: C++ negative cases for the v3 path/outline/route rules, same messages as kiro_checks.validate_scene.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchContractNegativesTest,"SketchWorld.MVP.ContractNegatives",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchContractNegativesTest::RunTest(const FString&)
{
    const TCHAR* RiverMsg=TEXT("River path_m requires schema_version 3: 2..200 points from y=0 to y=world height with increasing y, width_m 0.5..200, land on both banks");
    const TCHAR* OutlineMsg=TEXT("outline_m only on forest/lake/meadow/field/sand (schema_version 3): 3..64 [x, y] points inside the world");
    const TCHAR* RouteMsg=TEXT("route_m must be 2..500 [x, y] points inside the world (or empty)");
    auto Expect=[this](const TCHAR* What,const TSharedPtr<FJsonObject>& O,const TCHAR* Msg)
    {
        FSketchSceneDefinition S; FString Error;
        TestFalse(FString(What)+TEXT(" rejected"),FSketchSceneParser::Parse(SceneText(O),S,Error));
        TestEqual(FString(What)+TEXT(" message"),Error,FString(Msg));
    };
    for (const TCHAR* Name:{TEXT("curved_river.json"),TEXT("outlines_v3.json")})
    { FSketchSceneDefinition S; FString Error; TestTrue(FString(Name)+TEXT(" parses"),FSketchSceneParser::Parse(SceneText(LoadSceneObject(Name)),S,Error)); }
    auto C=LoadSceneObject(TEXT("curved_river.json")); C->SetNumberField(TEXT("schema_version"),2);
    Expect(TEXT("river path in schema 2"),C,RiverMsg);
    C=LoadSceneObject(TEXT("curved_river.json")); SetPoint(SceneEntity(C,TEXT("river_1")),TEXT("path_m"),2,FVector2D(25,6));
    Expect(TEXT("river path not increasing"),C,RiverMsg);
    C=LoadSceneObject(TEXT("curved_river.json")); SetPoint(SceneEntity(C,TEXT("river_1")),TEXT("path_m"),1,FVector2D(3,6));
    Expect(TEXT("river path touches edge"),C,RiverMsg);
    C=LoadSceneObject(TEXT("curved_river.json")); SceneEntity(C,TEXT("house_1"))->SetArrayField(TEXT("path_m"),PointList({{1,1},{2,2}}));
    Expect(TEXT("path_m on house"),C,TEXT("path_m only on road, fence or river"));
    C=LoadSceneObject(TEXT("curved_river.json")); SceneEntity(C,TEXT("house_1"))->SetArrayField(TEXT("outline_m"),PointList({{48,8},{52,8},{50,12}}));
    Expect(TEXT("outline on house"),C,OutlineMsg);
    auto O=LoadSceneObject(TEXT("outlines_v3.json")); O->SetNumberField(TEXT("schema_version"),2);
    Expect(TEXT("outline in schema 2"),O,OutlineMsg);
    O=LoadSceneObject(TEXT("outlines_v3.json")); SceneEntity(O,TEXT("forest_1"))->SetArrayField(TEXT("outline_m"),PointList({{7,7},{13,7}}));
    Expect(TEXT("outline too short"),O,OutlineMsg);
    O=LoadSceneObject(TEXT("outlines_v3.json")); SceneEntity(O,TEXT("forest_1"))->SetArrayField(TEXT("outline_m"),PointList({{7,7},{13,7},{10,-1}}));
    Expect(TEXT("outline outside world"),O,OutlineMsg);
    C=LoadSceneObject(TEXT("curved_river.json")); SetPoint(C,TEXT("route_m"),1,FVector2D(61,29));
    Expect(TEXT("route outside world"),C,RouteMsg);
    C=LoadSceneObject(TEXT("curved_river.json")); C->SetArrayField(TEXT("route_m"),PointList({{12,29}}));
    Expect(TEXT("route single point"),C,RouteMsg);
    return true;
}

// Review follow-up (R-16): play mode spawns at the route start only when playtest start_problem would accept it.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchRouteSpawnTest,"SketchWorld.MVP.RouteStartSpawn",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchRouteSpawnTest::RunTest(const FString&)
{
    auto C=LoadSceneObject(TEXT("curved_river.json"));
    FSketchSceneDefinition S; FString Error;
    TestTrue(TEXT("curved_river parses"),FSketchSceneParser::Parse(SceneText(C),S,Error));
    TestFalse(TEXT("Route start on land is free"),ASketchWorldBuilder::IsBlockedStart(S,FVector2D(12,29)));
    TestTrue(TEXT("Curved channel is water"),ASketchWorldBuilder::IsBlockedStart(S,FVector2D(25,12)));
    TestFalse(TEXT("Inside the river bbox but off the curved channel is land"),ASketchWorldBuilder::IsBlockedStart(S,FVector2D(30,12)));
    TestFalse(TEXT("Bridge deck over water is free"),ASketchWorldBuilder::IsBlockedStart(S,FVector2D(36,29)));
    TestTrue(TEXT("House is blocked"),ASketchWorldBuilder::IsBlockedStart(S,FVector2D(50,10)));
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    const FVector Bank(22*50.0,40*50.0,100);  // LeftBank = min(x - width/2) = 22 m, at half the world height
    const struct { FVector2D Start; FVector Expected; const TCHAR* What; } Cases[]={
        {FVector2D(12,29),FVector(1200,2900,100),TEXT("land start")},
        {FVector2D(25,12),Bank,TEXT("water start falls back to the bank")},
        {FVector2D(30,12),FVector(3000,1200,100),TEXT("land start inside the river bbox")},
        {FVector2D(50,10),Bank,TEXT("house start falls back to the bank")}};
    int32 Rev=0;
    for (const auto& Case:Cases)
    {
        SetPoint(C,TEXT("route_m"),0,Case.Start);
        C->SetNumberField(TEXT("base_revision"),Rev); C->SetNumberField(TEXT("scene_revision"),++Rev);
        const auto R=Builder->ApplyJson(SceneText(C));
        TestTrue(FString(Case.What)+TEXT(": applied"),R.bSuccess);
        TestTrue(FString::Printf(TEXT("%s: spawn %s"),Case.What,*Builder->GetSpawnLocation().ToString()),Builder->GetSpawnLocation().Equals(Case.Expected,0.5));
    }
    return true;
}

// R-20: bridge deck ends rest on land and are visible there. Samples 0.25 m inside each deck end along the deck axis
// (SketchBridgeProbe). Collision: the terrain is under the end and the bridge's own collider is hit there (its top is
// coplanar with the terrain top z 0, so the scene-wide trace may report either actor; the bridge-only trace is used).
// Look: the topmost rendered surface is the bridge, >= 0.01 m above the next owner (terrain or sand strip). Route markers
// (NoCollision game layer, not part of the bridge) are hidden for the probe.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchBridgeDeckEndsTest,"SketchWorld.MVP.BridgeDeckEnds",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchBridgeDeckEndsTest::RunTest(const FString&)
{
    auto Nearest=[](const TArray<FSketchBridgeSample>& Ss,double S){ const FSketchBridgeSample* B=nullptr;
        for (const auto& X:Ss) if (!B || FMath::Abs(X.S-S)<FMath::Abs(B->S-S)) B=&X; return B; };
    auto Build=[this](const TCHAR* Name,FSketchSceneDefinition& S,UWorld*& W)
    {
        FString Json; FFileHelper::LoadFileToString(Json,*(FPaths::ProjectContentDir()/TEXT("Scenes")/Name));
        FString Error;
        if (!FSketchSceneParser::Parse(Json,S,Error)) { AddError(FString(Name)+TEXT(": ")+Error); return false; }
        W=FAutomationEditorCommonUtils::CreateNewMap();
        auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
        const auto A=Builder->LoadScene(Name);
        if (!A.bSuccess) { AddError(FString(Name)+TEXT(": ")+A.Error); return false; }
        for (const auto& M:Builder->GetMarkers()) if (IsValid(M)) M->SetVisibility(false);
        return true;
    };
    for (const TCHAR* Name:{TEXT("baseline.json"),TEXT("drawing_3.json"),TEXT("curved_river.json"),TEXT("drawing_v3_a.json")})
    {
        FSketchSceneDefinition S; UWorld* W=nullptr;
        if (!Build(Name,S,W)) return false;
        int32 Bridges=0;
        for (const auto& E:S.Entities)
        {
            if (E.Type!=TEXT("bridge")) continue;
            ++Bridges;
            const TArray<FSketchBridgeSample> Ss=ProbeBridge(W,E,0.05,0.0);
            for (const double Side:{-1.0,1.0})
            {
                const FSketchBridgeSample* P=Nearest(Ss,Side*(E.SizeM.X/2-0.25));
                if (!P) { AddError(FString::Printf(TEXT("%s %s: no samples"),Name,*E.Id)); return false; }
                const FString At=FString::Printf(TEXT("%s %s s=%.2f"),Name,*E.Id,P->S);
                TestEqual(At+TEXT(": terrain under the deck end"),P->HitWithoutBridge,FString(TEXT("terrain_1")));
                TestTrue(At+TEXT(": bridge collider at the deck end"),P->bBridgeOnlyHit && P->BridgeOnlyZ>=-0.001);
                TestEqual(At+TEXT(": bridge is the topmost rendered surface"),P->TopOwner,E.Id);
                TestTrue(FString::Printf(TEXT("%s: deck top %.3f m >= 0.01 m above %s (%.3f m)"),*At,P->TopZ,*P->SecondOwner,P->SecondZ),
                    P->TopZ-P->SecondZ>=0.01);
            }
        }
        TestTrue(FString(Name)+TEXT(" has a bridge"),Bridges>0);
    }
    FSketchSceneDefinition S; UWorld* W=nullptr;
    if (!Build(TEXT("gap_bridge.json"),S,W)) return false;
    const FSketchEntityDefinition* Gap=S.Entities.FindByPredicate([](const FSketchEntityDefinition& E){ return E.Id==TEXT("bridge_1"); });
    if (!Gap) { AddError(TEXT("gap_bridge.json: missing bridge_1")); return false; }
    const FSketchBridgeSample* P=Nearest(ProbeBridge(W,*Gap,0.05,0.0),Gap->SizeM.X/2-0.25);
    TestTrue(TEXT("gap_bridge bridge_1 east end is over the water gap (no terrain under it)"),P && P->HitWithoutBridge.IsEmpty());
    return true;
}

// R-31: ghost replay of recorded traces. Interpolation between samples, one mesh pair per ghost, all visual only.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchGhostReplayTest,"SketchWorld.MVP.GhostReplay",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchGhostReplayTest::RunTest(const FString&)
{
    const FString Json=TEXT("{\"start_delay_s\":1,\"ghosts\":["
        "{\"label\":\"run0\",\"learned\":true,\"result\":\"success\",\"samples\":[[0,2,10,0.9,1,0,0,1],[1,4,10,0.9,3,0,0,1]]},"
        "{\"label\":\"run1\",\"learned\":true,\"result\":\"fall\",\"samples\":[[0,2,11,0.9,0,0,0,1],[0.5,3,11,0.4,2,0,-4,0],[1,3.5,11,-1,1,0,-6,0]]},"
        "{\"label\":\"ref0\",\"learned\":false,\"result\":\"success\",\"samples\":[[0,5,12,0.9,0,0,0,1]]}]}");
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* G=W->SpawnActor<ASketchGhostReplay>();
    FString Error;
    TestTrue(TEXT("Ghost JSON loads"),G->LoadJsonText(Json,Error));
    TestEqual(TEXT("Ghost count = JSON count"),G->GetGhostCount(),3);
    FSketchGhostSample S;
    TestTrue(TEXT("Interpolates"),ASketchGhostReplay::Interpolate(G->GetTracks()[0].Samples,0.5,S));
    TestTrue(TEXT("Mid-sample position (m)"),S.PosM.Equals(FVector(3,10,0.9),1e-6));
    TestTrue(TEXT("Mid-sample velocity (m/s)"),S.VelMS.Equals(FVector(2,0,0),1e-6));
    TestTrue(TEXT("After the last sample: clamped to it"),ASketchGhostReplay::Interpolate(G->GetTracks()[1].Samples,9,S) && S.PosM.Equals(FVector(3.5,11,-1),1e-6) && !S.bGrounded);
    TestEqual(TEXT("One body mesh per ghost"),G->GetBodyCount(),3);
    TestTrue(TEXT("Body and head per ghost"),G->GetMeshes().Num()>=3);
    int32 Colliding=0;
    for (const auto& M:G->GetMeshes()) if (!IsValid(M) || M->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) ++Colliding;
    TestEqual(TEXT("All ghost meshes NoCollision"),Colliding,0);
    TestFalse(TEXT("Non-decreasing t is required"),G->LoadJsonText(TEXT("{\"ghosts\":[{\"samples\":[[1,0,0,0,0,0,0,1],[0,0,0,0,0,0,0,1]]}]}"),Error));
    TestFalse(TEXT("Empty ghosts rejected"),G->LoadJsonText(TEXT("{\"ghosts\":[]}"),Error));
    return true;
}

namespace
{
// Re-serialize a scene document as the next revision (R-32 tests).
FString NextRevision(const TSharedPtr<FJsonObject>& Root,int32& Rev)
{
    Root->SetNumberField(TEXT("base_revision"),Rev); Root->SetNumberField(TEXT("scene_revision"),++Rev);
    FString Doc; FJsonSerializer::Serialize(Root.ToSharedRef(),TJsonWriterFactory<>::Create(&Doc)); return Doc;
}
}

// R-32: time_of_day night dims the level's lights and thickens the fog; a day revision restores them. No collision change.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchTimeOfDayTest,"SketchWorld.MVP.TimeOfDay",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchTimeOfDayTest::RunTest(const FString&)
{
    FString Json; FFileHelper::LoadFileToString(Json,*(FPaths::ProjectContentDir()/TEXT("Scenes/baseline.json")));
    TSharedPtr<FJsonObject> Root; FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Root);
    FSketchSceneDefinition S; FString Error; int32 Rev=0;
    Root->SetStringField(TEXT("time_of_day"),TEXT("dusk"));
    TestFalse(TEXT("time_of_day dusk rejected"),FSketchSceneParser::Parse(NextRevision(Root,Rev),S,Error));
    TestEqual(TEXT("time_of_day error message"),Error,FString(TEXT("time_of_day must be day or night")));
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Fog=W->SpawnActor<AExponentialHeightFog>(); auto* Sun=W->SpawnActor<ADirectionalLight>();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    TestTrue(TEXT("Baseline (day) loaded"),Builder->LoadScene(TEXT("baseline.json")).bSuccess);
    Rev=Builder->GetSceneRevision();
    const float DayFog=Fog->GetComponent()->FogDensity, DaySun=Sun->GetLightComponent()->Intensity;
    FHitResult Hit;
    const bool DayBridgeHit=W->LineTraceSingleByChannel(Hit,FVector(5000,3750,1000),FVector(5000,3750,-2000),ECC_Visibility);
    Root->SetStringField(TEXT("time_of_day"),TEXT("night"));
    const auto N=Builder->ApplyJson(NextRevision(Root,Rev));
    TestTrue(TEXT("Night revision applied"),N.bSuccess); TestTrue(TEXT("Builder is at night"),Builder->IsNight());
    TestEqual(TEXT("Night changes no entity"),N.Updated+N.Created+N.Removed,0);
    TestTrue(TEXT("Night fog density > day"),Fog->GetComponent()->FogDensity>DayFog);
    TestTrue(TEXT("Night directional light dimmer than day"),Sun->GetLightComponent()->Intensity<DaySun);
    TestEqual(TEXT("Bridge collision unchanged at night"),W->LineTraceSingleByChannel(Hit,FVector(5000,3750,1000),FVector(5000,3750,-2000),ECC_Visibility),DayBridgeHit);
    TestFalse(TEXT("River gap unchanged at night"),W->LineTraceSingleByChannel(Hit,FVector(5000,1000,1000),FVector(5000,1000,-2000),ECC_Visibility));
    Root->RemoveField(TEXT("time_of_day"));  // absent = day
    TestTrue(TEXT("Day revision applied"),Builder->ApplyJson(NextRevision(Root,Rev)).bSuccess);
    TestFalse(TEXT("Builder is at day"),Builder->IsNight());
    TestEqual(TEXT("Day fog density restored"),Fog->GetComponent()->FogDensity,DayFog);
    TestEqual(TEXT("Day light intensity restored"),Sun->GetLightComponent()->Intensity,DaySun);
    return true;
}

// R-32: haunted forest/terrain/meadow swap models and materials only; the blocking collision stays the same.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchHauntedTest,"SketchWorld.MVP.HauntedVariant",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchHauntedTest::RunTest(const FString&)
{
    FString Json; FFileHelper::LoadFileToString(Json,*(FPaths::ProjectContentDir()/TEXT("Scenes/variants_v1.json")));
    TSharedPtr<FJsonObject> Root; FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Root);
    UWorld* W=FAutomationEditorCommonUtils::CreateNewMap();
    auto* Builder=W->SpawnActor<ASketchWorldBuilder>();
    TestTrue(TEXT("variants_v1 loaded"),Builder->LoadScene(TEXT("variants_v1.json")).bSuccess);
    int32 Rev=Builder->GetSceneRevision();
    auto Blocking=[](ASketchEntity* E){ int32 N=0; for (const auto& C:E->GetExtras()) if (IsValid(C) && C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) ++N; return N; };
    auto HasMesh=[](const TArray<TObjectPtr<UStaticMeshComponent>>& Parts,const TCHAR* Part){ for (const auto& C:Parts) if (IsValid(C) && C->GetStaticMesh() && C->GetStaticMesh()->GetName().Contains(Part)) return true; return false; };
    ASketchEntity* Forest=Builder->FindEntity(TEXT("forest_oak"));
    if (!Forest) { AddError(TEXT("missing forest_oak")); return false; }
    const int32 OakBlocking=Blocking(Forest);
    for (const auto& V:Root->GetArrayField(TEXT("entities")))
    {
        const FString Id=V->AsObject()->GetStringField(TEXT("id"));
        if (Id==TEXT("forest_oak") || Id==TEXT("terrain_1") || Id==TEXT("meadow_lawn")) V->AsObject()->SetStringField(TEXT("variant"),TEXT("haunted"));
    }
    const auto R=Builder->ApplyJson(NextRevision(Root,Rev));
    TestTrue(TEXT("Haunted revision applied"),R.bSuccess); if (!R.bSuccess) { AddError(R.Error); return false; }
    TestTrue(TEXT("Forest identity kept"),Builder->FindEntity(TEXT("forest_oak"))==Forest);
    TestEqual(TEXT("Haunted forest blocking-collision count equals the oak forest"),Blocking(Forest),OakBlocking);
    TestTrue(TEXT("Haunted forest uses crooked pines"),HasMesh(Forest->GetExtras(),TEXT("crooked")) && !HasMesh(Forest->GetExtras(),TEXT("tree_oak")));
    auto* Haunted=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/SketchWorld/Materials/M_Haunted.M_Haunted"));
    TestNotNull(TEXT("M_Haunted exists"),Haunted);
    TestTrue(TEXT("Terrain haunted -> M_Haunted"),Builder->FindEntity(TEXT("terrain_1"))->GetBody()->GetMaterial(0)==Haunted);
    ASketchEntity* Meadow=Builder->FindEntity(TEXT("meadow_lawn"));
    TestEqual(TEXT("Haunted meadow has no blocking parts"),Blocking(Meadow),0);
    TestTrue(TEXT("Haunted meadow scatters graveyard props"),HasMesh(Meadow->GetExtras(),TEXT("gravestone")) || HasMesh(Meadow->GetExtras(),TEXT("pumpkin")) || HasMesh(Meadow->GetExtras(),TEXT("lantern-candle")));
    TestTrue(TEXT("Haunted terrain dressing uses graveyard props"),HasMesh(Builder->GetDressing(),TEXT("gravestone")) && HasMesh(Builder->GetDressing(),TEXT("pumpkin")));
    int32 Colliding=0;
    for (const auto& M:Builder->GetDressing()) if (!IsValid(M) || M->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) ++Colliding;
    TestEqual(TEXT("All haunted dressing NoCollision"),Colliding,0);
    return true;
}

// R-33 race the tester: the earlier arrival wins; negative = player did not finish / ghost fell.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSketchRaceWinnerTest,"SketchWorld.MVP.RaceWinner",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSketchRaceWinnerTest::RunTest(const FString&)
{
    TestEqual(TEXT("Player first"),ASketchGhostReplay::RaceWinner(8.5,10.9),FString(TEXT("player")));
    TestEqual(TEXT("Tester first"),ASketchGhostReplay::RaceWinner(12.0,10.9),FString(TEXT("tester")));
    TestEqual(TEXT("Tie goes to the player"),ASketchGhostReplay::RaceWinner(10.9,10.9),FString(TEXT("player")));
    TestEqual(TEXT("Player dnf, ghost arrived"),ASketchGhostReplay::RaceWinner(-1,10.9),FString(TEXT("tester")));
    TestEqual(TEXT("Ghost fell, player arrived"),ASketchGhostReplay::RaceWinner(30,-1),FString(TEXT("player")));
    TestEqual(TEXT("Nobody arrived"),ASketchGhostReplay::RaceWinner(-1,-1),FString(TEXT("none")));
    return true;
}
#endif
