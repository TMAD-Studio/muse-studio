// Place one copy in Assets/Editor of a VRChat Avatars SDK project.
using System;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEditor;
using VRC.SDK3.Avatars.Components;
using VRC.SDK3.Dynamics.PhysBone.Components;
using VRC.SDKBase;

public static class MuseAvatar {
    static readonly string[] Visemes = "sil PP FF TH DD kk CH SS nn RR aa E ih oh ou".Split(' ');

    static void SetupFace(VRCAvatarDescriptor descriptor, SkinnedMeshRenderer face, string[] keys, string[] speech) {
        var keyType=typeof(VRCAvatarDescriptor).GetNestedType("FaceTrackingKey");
        VRC_AvatarDescriptor.LipSyncStyle mode;
        if(keyType==null || !Enum.TryParse("VisemeBlendShapeFaceTracking",out mode)) return;
        var so=new SerializedObject(descriptor);
        var meshes=so.FindProperty("faceTrackingMeshes");
        var sets=so.FindProperty("faceTrackingBlendshapesSetList");
        if(meshes==null || sets==null) return;
        meshes.arraySize=1;
        meshes.GetArrayElementAtIndex(0).objectReferenceValue=face;
        so.FindProperty("enableFaceTracking").boolValue=true;
        so.FindProperty("useAllTrackingKeys").boolValue=true;
        sets.arraySize=1;
        var set=sets.GetArrayElementAtIndex(0);
        set.boxedValue=Activator.CreateInstance(typeof(VRCAvatarDescriptor).GetNestedType("FaceTrackingBlendshapesSet"));
        set.FindPropertyRelative("setName").stringValue="Muse";
        set.FindPropertyRelative("setWeight").floatValue=1f;
        var channels=new Dictionary<string,string> {
            {"EyeClosedLeft","eyeBlinkLeft"},{"EyeClosedRight","eyeBlinkRight"},{"JawOpen","jawOpen"},
            {"BrowLowererLeft","Brow stern left"},{"BrowLowererRight","Brow stern right"},
            {"BrowInnerUpLeft","Brows sad"},{"BrowOuterUpLeft","Brow up left"},{"BrowOuterUpRight","Brow up right"},
            {"EyeWideLeft","Eye wide left"},{"EyeWideRight","Eye wide right"},
            {"MouthFrownLeft","Frown left"},{"MouthFrownRight","Frown right"},
            {"MouthStretchLeft","Stretch left"},{"MouthStretchRight","Stretch right"},
            {"MouthCornerPullLeft","Smile"},{"LipFunnelUpperRight","mouthFunnel"},
            {"LipPuckerUpperRight","mouthPucker"},{"CheekPuffRight","cheekPuff"}
        };
        var shapes=new string[Convert.ToInt32(Enum.Parse(keyType,"Max"))];
        foreach(var entry in channels) {
            if(!Enum.IsDefined(keyType,entry.Key)) continue;
            shapes[Convert.ToInt32(Enum.Parse(keyType,entry.Key))]=keys.FirstOrDefault(k=>k==entry.Value || k.EndsWith("."+entry.Value,StringComparison.Ordinal));
        }
        Bind(set,"faceTrackingBlendshape",shapes);
        Bind(set,"visemeBlendshape",speech);
        so.ApplyModifiedPropertiesWithoutUndo();
        descriptor.lipSync=mode;
    }

    static void Bind(SerializedProperty set,string prefix,string[] shapes) {
        var names=set.FindPropertyRelative(prefix+"Names");
        var gains=set.FindPropertyRelative(prefix+"Multipliers");
        names.arraySize=gains.arraySize=shapes.Length;
        for(int i=0;i<shapes.Length;i++) {
            names.GetArrayElementAtIndex(i).stringValue=shapes[i]??"";
            gains.GetArrayElementAtIndex(i).floatValue=1f;
        }
    }

    [MenuItem("Tools/Muse/Create VRChat avatar from selected FBX")]
    public static void Create() {
        var path = AssetDatabase.GetAssetPath(Selection.activeObject);
        var importer = AssetImporter.GetAtPath(path) as ModelImporter;
        if (importer == null || !path.EndsWith(".fbx",StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Select a Muse FBX in the Project panel.");
        var available=new HashSet<string>(AssetDatabase.LoadAssetAtPath<GameObject>(path)
            .GetComponentsInChildren<Transform>(true).Select(t=>t.name));
        var bones = new Dictionary<string,string> {
            {"Hips","hips"},{"Spine","spine"},{"Chest","chest"},{"Neck","neck"},{"Head","head"}
        };
        foreach(var side in new[]{"Left","Right"}) {
            var suffix = side=="Left" ? ".L" : ".R";
            var names = "UpperArm LowerArm Hand UpperLeg LowerLeg Foot".Split(' ');
            var ids = "upperarm forearm hand thigh shin foot".Split(' ');
            for(int i=0;i<names.Length;i++) bones[side+names[i]]=ids[i]+suffix;
            foreach(var digit in new[]{"Thumb","Index","Middle","Ring","Little"}) {
                int i=0;
                foreach(var segment in new[]{"Proximal","Intermediate","Distal"}) {
                    string bone=digit.ToLowerInvariant()+suffix+"."+(++i)+suffix;
                    if(!available.Contains(bone)) continue;
                    var key=(HumanBodyBones)Enum.Parse(typeof(HumanBodyBones),side+digit+segment);
                    bones[HumanTrait.BoneName[(int)key]]=bone;
                }
            }
        }
        importer.importBlendShapes=true;
        importer.animationType=ModelImporterAnimationType.Human;
        importer.avatarSetup=ModelImporterAvatarSetup.CreateFromThisModel;
        var description=importer.humanDescription;
        description.human=bones.Select(p=>new HumanBone {
            humanName=p.Key,boneName=p.Value,limit=new HumanLimit {useDefaultValues=true}
        }).ToArray();
        importer.humanDescription=description;
        importer.SaveAndReimport();
        var source=AssetDatabase.LoadAssetAtPath<GameObject>(path);
        var root=(GameObject)PrefabUtility.InstantiatePrefab(source);
        try {
            var animator=root.GetComponent<Animator>();
            if (!animator || !animator.isHuman || !animator.avatar.isValid)
                throw new InvalidOperationException("Inspect the Humanoid mapping in Rig > Configure.");
            var head=animator.GetBoneTransform(HumanBodyBones.Head);
            var height=root.transform.InverseTransformPoint(head.position).y;
            if(height<=0) throw new InvalidOperationException("Check model orientation.");
            root.transform.localScale=Vector3.one*(1.53f/height);
            var descriptor=root.AddComponent<VRCAvatarDescriptor>();
            descriptor.ViewPosition=root.transform.InverseTransformPoint(head.position)+new Vector3(0,.05f,.065f)*height;
            foreach(var r in root.GetComponentsInChildren<SkinnedMeshRenderer>()) {
                var mesh=r.sharedMesh;
                var keys=Enumerable.Range(0,mesh.blendShapeCount).Select(mesh.GetBlendShapeName).ToArray();
                var matches=Visemes.Select(v=>keys.FirstOrDefault(k=>k.EndsWith("vrc.v_"+v,StringComparison.Ordinal))).ToArray();
                if(matches.Any(k=>k==null)) continue;
                descriptor.lipSync=VRC_AvatarDescriptor.LipSyncStyle.VisemeBlendShape;
                descriptor.VisemeSkinnedMesh=r;
                descriptor.VisemeBlendShapes=matches;
                SetupFace(descriptor,r,keys,matches);
                break;
            }
            if(!descriptor.VisemeSkinnedMesh) Debug.LogWarning("Missing complete viseme set. Check lip sync before upload.");
            var contacts = new List<VRCPhysBoneCollider>();
            foreach(var bone in new[]{HumanBodyBones.Head,HumanBodyBones.Chest,HumanBodyBones.Hips,HumanBodyBones.LeftUpperLeg,HumanBodyBones.RightUpperLeg}) {
                var anchor=animator.GetBoneTransform(bone);
                if(!anchor) continue;
                var sphere=anchor.gameObject.AddComponent<VRCPhysBoneCollider>();
                sphere.rootTransform=anchor;
                sphere.radius=height*(contacts.Count < 3 ? .044f : .026f);
                float center=bone==HumanBodyBones.Head ? .06f :
                    bone==HumanBodyBones.Chest ? .04f : bone==HumanBodyBones.Hips ? 0f : -.12f;
                sphere.position=anchor.InverseTransformVector(root.transform.TransformVector(Vector3.up*height*center));
                contacts.Add(sphere);
            }
            foreach(var t in root.GetComponentsInChildren<Transform>()) {
                if(!Regex.IsMatch(t.name,@"^(hair|tail|skirt|cape)\d+\.\d+\.1$")) continue;
                var p=t.gameObject.AddComponent<VRCPhysBone>();
                p.rootTransform=t;
                p.pull=.35f;
                p.spring=.2f;
                p.radius=.005f*height;
                if(p.colliders==null) p.colliders=new();
                for(int j=0;j<contacts.Count;j++)
                    if(t.name.StartsWith("skirt") ? j>=2 : j<2) p.colliders.Add(contacts[j]);
            }
            var output=AssetDatabase.GenerateUniqueAssetPath(path.Substring(0,path.Length-4)+"-VRChat.prefab");
            if(!PrefabUtility.SaveAsPrefabAsset(root,output)) throw new InvalidOperationException("Could not save prefab.");
            Selection.activeObject=AssetDatabase.LoadAssetAtPath<GameObject>(output);
            Debug.Log("Muse prefab created. Inspect viewpoint, materials, physics and SDK validation before publishing.");
        } finally { UnityEngine.Object.DestroyImmediate(root); }
    }
}
