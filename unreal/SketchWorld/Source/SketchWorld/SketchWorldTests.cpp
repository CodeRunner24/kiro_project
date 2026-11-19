#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "Misc/AutomationTest.h"
#include "Tests/AutomationEditorCommon.h"
#include "SketchWorldBuilder.h"
#include "SketchEntity.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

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
#endif
