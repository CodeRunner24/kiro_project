using UnrealBuildTool;
public class SketchWorldEditorTarget : TargetRules
{
    public SketchWorldEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V7;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
        ExtraModuleNames.Add("SketchWorld");
    }
}
