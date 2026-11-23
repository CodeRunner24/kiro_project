#include "SceneDefinition.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
bool ReadVector(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Key, int32 Count, FVector& Out)
{
    const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
    if (!Obj->TryGetArrayField(Key, Values) || Values->Num() != Count) return false;
    Out = FVector::ZeroVector;
    for (int32 I=0; I<Count; ++I)
    {
        double V;
        if (!(*Values)[I]->TryGetNumber(V) || !FMath::IsFinite(V)) return false;
        Out[I] = V;
    }
    return true;
}
}

FString FSketchEntityDefinition::Signature() const
{
    FString S=Type+TEXT("|")+Material+TEXT("|")+Variant+TEXT("|")+CenterM.ToString()+TEXT("|")+SizeM.ToString()+FString::Printf(TEXT("|%.4f|%.3f"),YawDeg,WidthM);
    for (const auto& P:PathM) S+=P.ToString();
    for (const auto& P:TreePointsM) S+=TEXT("t")+P.ToString();
    for (const auto& P:OutlineM) S+=TEXT("o")+P.ToString();
    return S;
}

FVector FSketchSceneParser::ImageToWorldM(FVector2D P, FVector2D Image, FVector2D World)
{
    return FVector(P.X / Image.X * World.X, P.Y / Image.Y * World.Y, 0);
}

bool FSketchSceneParser::Parse(const FString& Json, FSketchSceneDefinition& Out, FString& Error)
{
    FSketchSceneDefinition S;
    TSharedPtr<FJsonObject> Root;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid())
    { Error=TEXT("Invalid JSON object"); return false; }
    double Version, Revision, Base;
    FString Units;
    if (!Root->TryGetNumberField(TEXT("schema_version"), Version) || (Version!=1 && Version!=2 && Version!=3) ||
        !Root->TryGetStringField(TEXT("units"), Units) || Units!=TEXT("meters") ||
        !Root->TryGetNumberField(TEXT("scene_revision"), Revision) || !FMath::IsFinite(Revision) || Revision<1 || Revision>1000000 || Revision!=FMath::FloorToDouble(Revision) ||
        !Root->TryGetNumberField(TEXT("base_revision"), Base) || !FMath::IsFinite(Base) || Base<0 || Base>1000000 || Base!=FMath::FloorToDouble(Base))
    { Error=TEXT("Require schema_version 1, 2 or 3, units=meters, bounded integer revision/base_revision"); return false; }
    S.Revision=static_cast<int32>(Revision); S.BaseRevision=static_cast<int32>(Base);
    FVector World;
    if (!ReadVector(Root,TEXT("world_size_m"),2,World) || World.X<10 || World.Y<10 || World.X>1000 || World.Y>1000)
    { Error=TEXT("MVP world_size_m must be 10..1000 meters per axis"); return false; }
    S.WorldSizeM=FVector2D(World.X,World.Y);
    Root->TryGetStringField(TEXT("original_prompt"),S.OriginalPrompt);
    Root->TryGetStringField(TEXT("description"),S.Description);
    const TArray<TSharedPtr<FJsonValue>>* Entities=nullptr;
    if (!Root->TryGetArrayField(TEXT("entities"),Entities) || Entities->Num()>100)
    { Error=TEXT("Require entities array with at most 100 entities"); return false; }
    const TSet<FString> Types={TEXT("terrain"),TEXT("river"),TEXT("house"),TEXT("bridge"),TEXT("forest"),TEXT("road"),TEXT("rock"),TEXT("fence"),TEXT("lake"),TEXT("tower"),TEXT("hill"),
        // R-19b: ground regions (visual layer on the terrain) and point props
        TEXT("meadow"),TEXT("field"),TEXT("sand"),TEXT("windmill"),TEXT("watermill"),TEXT("well"),TEXT("campfire"),TEXT("tent"),TEXT("lamp"),TEXT("stall"),
        TEXT("checkpoint"),TEXT("collectible")};
    // R-19b: fixed per-type look variants. Absent = default look.
    // R-32: 'haunted' (Kiroween) on terrain/meadow and forest.
    const TArray<FString> Ground={TEXT("lawn"),TEXT("meadow_flowers"),TEXT("dry_grass"),TEXT("autumn"),TEXT("haunted")};
    const TMap<FString,TArray<FString>> Variants={{TEXT("terrain"),Ground},{TEXT("meadow"),Ground},
        {TEXT("forest"),{TEXT("oak"),TEXT("pine"),TEXT("autumn"),TEXT("mixed"),TEXT("haunted")}},
        {TEXT("house"),{TEXT("wood"),TEXT("stone"),TEXT("brick"),TEXT("timber_gable"),TEXT("stone_gable")}},
        {TEXT("bridge"),{TEXT("wood"),TEXT("stone")}},{TEXT("road"),{TEXT("dirt"),TEXT("cobble")}},
        {TEXT("tower"),{TEXT("stone_square"),TEXT("hexagon")}},{TEXT("rock"),{TEXT("round"),TEXT("slab")}},
        {TEXT("stall"),{TEXT("red_awning"),TEXT("green_awning"),TEXT("open_counter")}},
        {TEXT("tent"),{TEXT("closed"),TEXT("open"),TEXT("compact")}}};
    const TSet<FString> YawTypes={TEXT("house"),TEXT("bridge"),TEXT("tower"),TEXT("rock"),TEXT("stall"),TEXT("tent"),
        TEXT("well"),TEXT("campfire"),TEXT("lamp"),TEXT("windmill"),TEXT("watermill")};
    const TSet<FString> Materials={TEXT("grass"),TEXT("water"),TEXT("brick"),TEXT("wood"),TEXT("mud"),TEXT("stone")};
    TSet<FString> Ids;
    int32 Terrains=0, Rivers=0;
    for (const auto& Value:*Entities)
    {
        const TSharedPtr<FJsonObject>* ObjPtr=nullptr;
        if (!Value->TryGetObject(ObjPtr)) { Error=TEXT("Entity must be object"); return false; }
        const auto& Obj=*ObjPtr;
        FSketchEntityDefinition E;
        if (!Obj->TryGetStringField(TEXT("id"),E.Id) || E.Id.IsEmpty() || E.Id.Len()>64 || Ids.Contains(E.Id) ||
            !Obj->TryGetStringField(TEXT("type"),E.Type) || !Types.Contains(E.Type) ||
            !Obj->TryGetStringField(TEXT("material_type"),E.Material) || !Materials.Contains(E.Material) ||
            !ReadVector(Obj,TEXT("center_m"),3,E.CenterM) || !ReadVector(Obj,TEXT("size_m"),3,E.SizeM))
        { Error=TEXT("Invalid/duplicate entity ID, type, material key, or numeric geometry"); return false; }
        double Yaw=0;
        if (Obj->TryGetNumberField(TEXT("yaw_deg"),Yaw))
        {
            if (!FMath::IsFinite(Yaw) || FMath::Abs(Yaw)>180 || !YawTypes.Contains(E.Type))
            { Error=TEXT("yaw_deg must be -180..180 and belong to a rotatable entity"); return false; }
            E.YawDeg=Yaw;
        }
        // Rotated footprint half extents for the world-bounds check.
        const double C=FMath::Abs(FMath::Cos(FMath::DegreesToRadians(E.YawDeg))), Sn=FMath::Abs(FMath::Sin(FMath::DegreesToRadians(E.YawDeg)));
        const double Hx=(E.SizeM.X*C+E.SizeM.Y*Sn)/2, Hy=(E.SizeM.X*Sn+E.SizeM.Y*C)/2;
        if (E.SizeM.GetMin()<=0 || E.SizeM.GetMax()>1000 || FMath::Abs(E.CenterM.Z)>100 ||
            E.CenterM.X-Hx < -0.001 || E.CenterM.Y-Hy < -0.001 ||
            E.CenterM.X+Hx > World.X+0.001 || E.CenterM.Y+Hy > World.Y+0.001)
        { Error=TEXT("Entity dimensions invalid or footprint outside declared world"); return false; }
        const TArray<TSharedPtr<FJsonValue>>* Trees=nullptr;
        if (Obj->TryGetArrayField(TEXT("tree_points_m"),Trees))
        {
            if (E.Type!=TEXT("forest") || Trees->Num()>200) { Error=TEXT("tree_points_m only on forest: up to 200 [x, y] points inside the world"); return false; }
            for (const auto& PV:*Trees)
            {
                const TArray<TSharedPtr<FJsonValue>>* Pt=nullptr; double X,Y;
                if (!PV->TryGetArray(Pt) || Pt->Num()!=2 || !(*Pt)[0]->TryGetNumber(X) || !(*Pt)[1]->TryGetNumber(Y) ||
                    !FMath::IsFinite(X) || !FMath::IsFinite(Y) || X<0 || Y<0 || X>World.X || Y>World.Y)
                { Error=TEXT("tree_points_m only on forest: up to 200 [x, y] points inside the world"); return false; }
                E.TreePointsM.Add(FVector2D(X,Y));
            }
        }
        if (E.Type==TEXT("hill") && E.SizeM.Z>0.35*FMath::Min(E.SizeM.X,E.SizeM.Y))
        { Error=TEXT("Hill height must be at most 0.35 x its footprint so it stays walkable"); return false; }
        if (E.Type==TEXT("road") || E.Type==TEXT("fence"))
        {
            const TArray<TSharedPtr<FJsonValue>>* Path=nullptr;
            if (E.Type==TEXT("fence")) E.WidthM=0.2;
            if (!Obj->TryGetArrayField(TEXT("path_m"),Path) || Path->Num()<2 || Path->Num()>200 ||
                (E.Type==TEXT("road") && (!Obj->TryGetNumberField(TEXT("width_m"),E.WidthM) || !FMath::IsFinite(E.WidthM) || E.WidthM<0.5 || E.WidthM>20)))
            { Error=TEXT("Road/fence requires path_m (2..200 points); road also width_m 0.5..20"); return false; }
            for (const auto& PV:*Path)
            {
                const TArray<TSharedPtr<FJsonValue>>* Pt=nullptr; double X,Y;
                if (!PV->TryGetArray(Pt) || Pt->Num()!=2 || !(*Pt)[0]->TryGetNumber(X) || !(*Pt)[1]->TryGetNumber(Y) ||
                    !FMath::IsFinite(X) || !FMath::IsFinite(Y) || X<0 || Y<0 || X>World.X || Y>World.Y)
                { Error=TEXT("Road path_m points must be finite meters inside the world"); return false; }
                E.PathM.Add(FVector2D(X,Y));
            }
        }
        if (Obj->HasField(TEXT("path_m")) && !(E.Type==TEXT("road") || E.Type==TEXT("fence") || E.Type==TEXT("river")))
        { Error=TEXT("path_m only on road, fence or river"); return false; }
        if (E.Type==TEXT("river") && Obj->HasField(TEXT("path_m")))
        {
            // Schema 3 curved river (R-12): centerline from y=0 to y=H with increasing y, one width, land on both banks.
            const TCHAR* Msg=TEXT("River path_m requires schema_version 3: 2..200 points from y=0 to y=world height with increasing y, width_m 0.5..200, land on both banks");
            const TArray<TSharedPtr<FJsonValue>>* Path=nullptr; double Wd=0;
            if (Version!=3 || !Obj->TryGetArrayField(TEXT("path_m"),Path) || Path->Num()<2 || Path->Num()>200 ||
                !Obj->TryGetNumberField(TEXT("width_m"),Wd) || !FMath::IsFinite(Wd) || Wd<0.5 || Wd>200)
            { Error=Msg; return false; }
            double MinX=TNumericLimits<double>::Max(), MaxX=-TNumericLimits<double>::Max();
            TArray<FVector2D> Pts;
            for (const auto& PV:*Path)
            {
                const TArray<TSharedPtr<FJsonValue>>* Pt=nullptr; double X,Y;
                if (!PV->TryGetArray(Pt) || Pt->Num()!=2 || !(*Pt)[0]->TryGetNumber(X) || !(*Pt)[1]->TryGetNumber(Y) ||
                    !FMath::IsFinite(X) || !FMath::IsFinite(Y) || X<0 || Y<0 || X>World.X || Y>World.Y ||
                    X-Wd/2<=0 || X+Wd/2>=World.X || (Pts.Num()>0 && Y<=Pts.Last().Y))
                { Error=Msg; return false; }
                MinX=FMath::Min(MinX,X); MaxX=FMath::Max(MaxX,X); Pts.Add(FVector2D(X,Y));
            }
            if (Pts[0].Y>0.001 || Pts.Last().Y<World.Y-0.001 || E.SizeM.X<(MaxX-MinX)+Wd-0.01)
            { Error=Msg; return false; }
            E.PathM=MoveTemp(Pts); E.WidthM=Wd;
        }
        if (Obj->HasField(TEXT("outline_m")))
        {
            // Schema 3 outline polygon (R-13) for forest and lake footprints.
            const TCHAR* Msg=TEXT("outline_m only on forest/lake/meadow/field/sand (schema_version 3): 3..64 [x, y] points inside the world");
            const TArray<TSharedPtr<FJsonValue>>* Outline=nullptr;
            if (!(E.Type==TEXT("forest") || E.Type==TEXT("lake") || E.Type==TEXT("meadow") || E.Type==TEXT("field") || E.Type==TEXT("sand")) || Version!=3 ||
                !Obj->TryGetArrayField(TEXT("outline_m"),Outline) || Outline->Num()<3 || Outline->Num()>64)
            { Error=Msg; return false; }
            for (const auto& PV:*Outline)
            {
                const TArray<TSharedPtr<FJsonValue>>* Pt=nullptr; double X,Y;
                if (!PV->TryGetArray(Pt) || Pt->Num()!=2 || !(*Pt)[0]->TryGetNumber(X) || !(*Pt)[1]->TryGetNumber(Y) ||
                    !FMath::IsFinite(X) || !FMath::IsFinite(Y) || X<0 || Y<0 || X>World.X || Y>World.Y)
                { Error=Msg; return false; }
                E.OutlineM.Add(FVector2D(X,Y));
            }
        }
        if (Obj->HasField(TEXT("variant")))
        {
            const TArray<FString>* Allowed=Variants.Find(E.Type);
            const TSharedPtr<FJsonValue> V=Obj->TryGetField(TEXT("variant"));
            if (!Allowed || !V.IsValid() || V->Type!=EJson::String || !Allowed->Contains(V->AsString()))
            { Error=FString::Printf(TEXT("variant for %s must be one of: %s"),*E.Type,Allowed?*FString::Join(*Allowed,TEXT(", ")):TEXT("none")); return false; }
            E.Variant=V->AsString();
        }
        // The model cannot introduce filesystem paths or engine object references.
        if (Obj->HasField(TEXT("asset_path")) || Obj->HasField(TEXT("material_path")))
        { Error=TEXT("Asset paths are forbidden; use catalog material_type keys"); return false; }
        Obj->TryGetStringField(TEXT("description"),E.Description);
        Obj->TryGetStringField(TEXT("drawing_color"),E.DrawingColor);
        Ids.Add(E.Id);
        Terrains+=E.Type==TEXT("terrain"); Rivers+=E.Type==TEXT("river");
        S.Entities.Add(E);
    }
    if (Root->HasField(TEXT("route_m")))
    {
        // Optional drawn route (R-16). Empty is valid: Studio scenes may carry route_m: [].
        const TCHAR* Msg=TEXT("route_m must be 2..500 [x, y] points inside the world (or empty)");
        const TArray<TSharedPtr<FJsonValue>>* Route=nullptr;
        if (!Root->TryGetArrayField(TEXT("route_m"),Route) || Route->Num()==1 || Route->Num()>500)
        { Error=Msg; return false; }
        for (const auto& PV:*Route)
        {
            const TArray<TSharedPtr<FJsonValue>>* Pt=nullptr; double X,Y;
            if (!PV->TryGetArray(Pt) || Pt->Num()!=2 || !(*Pt)[0]->TryGetNumber(X) || !(*Pt)[1]->TryGetNumber(Y) ||
                !FMath::IsFinite(X) || !FMath::IsFinite(Y) || X<0 || Y<0 || X>World.X || Y>World.Y)
            { Error=Msg; return false; }
            S.RouteM.Add(FVector2D(X,Y));
        }
    }
    if (Root->HasField(TEXT("time_of_day")))
    {
        // Optional top-level time of day (R-32): absent = day. Lighting only, never collision.
        const TSharedPtr<FJsonValue> T=Root->TryGetField(TEXT("time_of_day"));
        if (!T.IsValid() || T->Type!=EJson::String || !(T->AsString()==TEXT("day") || T->AsString()==TEXT("night")))
        { Error=TEXT("time_of_day must be day or night"); return false; }
        S.TimeOfDay=T->AsString();
    }
    if (Terrains!=1 || Rivers>1) { Error=TEXT("Require exactly one terrain and at most one river"); return false; }
    const auto& Terrain=*S.Entities.FindByPredicate([](const auto& E){return E.Type==TEXT("terrain");});
    if (!FMath::IsNearlyEqual(Terrain.SizeM.X,World.X) || !FMath::IsNearlyEqual(Terrain.SizeM.Y,World.Y) ||
        !FMath::IsNearlyEqual(Terrain.CenterM.X,World.X/2) || !FMath::IsNearlyEqual(Terrain.CenterM.Y,World.Y/2) ||
        !FMath::IsNearlyZero(Terrain.CenterM.Z))
    { Error=TEXT("Terrain must match world bounds at z=0"); return false; }
    if (const auto* River=S.Entities.FindByPredicate([](const auto& E){return E.Type==TEXT("river");}))
    {
        if (!FMath::IsNearlyZero(River->CenterM.Z) || !FMath::IsNearlyEqual(River->SizeM.Y,World.Y) ||
            !FMath::IsNearlyEqual(River->CenterM.Y,World.Y/2) ||
            River->CenterM.X-River->SizeM.X/2<=0 || River->CenterM.X+River->SizeM.X/2>=World.X)
        { Error=TEXT("River must cross full Y extent at z=0 with two land banks"); return false; }
    }
    Out=MoveTemp(S); Error.Reset(); return true;
}
