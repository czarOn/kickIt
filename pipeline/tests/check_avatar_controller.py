"""Compare both playback controllers using real Babylon animation groups in NullEngine."""
import argparse
import json
from pathlib import Path

import numpy as np

from check_export import load_glb
from check_javascript import run


def check(directory, library):
    root = Path(__file__).parents[2]
    document, accessor = load_glb(Path(directory) / "avatar.glb")
    animation = json.loads((Path(directory) / "bone-animation.json").read_text())
    channels = []
    for clip in document["animations"]:
        values = []
        for channel in clip["channels"]:
            kind = channel["target"]["path"]
            name = document["nodes"][channel["target"]["node"]]["name"]
            if name not in animation["rigNodes"] or kind not in ("rotation", "translation"):
                continue
            sampler = clip["samplers"][channel["sampler"]]
            values.append({"name": name, "kind": kind, "times": accessor(sampler["input"]).flatten().tolist(),
                           "values": accessor(sampler["output"]).tolist()})
        channels.append(values)
    nodes = {node["name"]: node for node in document["nodes"] if node.get("name") in animation["rigNodes"]}
    times = []
    for clip in animation["clips"]:
        times.extend(np.linspace(clip["startTimeSeconds"], clip["endTimeSeconds"], 5).tolist())
    source = f"""
      globalThis.window=globalThis; globalThis.console={{log:print,warn:print,error:print}};
      globalThis.addEventListener=()=>{{}}; globalThis.removeEventListener=()=>{{}};
      globalThis.performance={{now:()=>0}};
      load({json.dumps(str(Path(library).resolve()))});
      load({json.dumps(str(root / 'rigged-playback.js'))});
      const engine=new BABYLON.NullEngine();
      const scene=new BABYLON.Scene(engine);
      scene.useRightHandedSystem=true;
      const data={json.dumps(animation)}, inputNodes={json.dumps(nodes)}, inputChannels={json.dumps(channels)};
      const nodes=new Map();
      for(const name of data.rigNodes){{
        const node=new BABYLON.TransformNode(name,scene), value=inputNodes[name];
        node.position=BABYLON.Vector3.FromArray(value.translation||[0,0,0]);
        node.rotationQuaternion=BABYLON.Quaternion.FromArray(value.rotation||[0,0,0,1]);
        nodes.set(name,node);
      }}
      for(const name of data.rigNodes){{
        const parent=data.restTransforms[name].parent;
        if(parent) nodes.get(name).parent=nodes.get(parent);
      }}
      const groups=inputChannels.map((channels,index)=>{{
        const group=new BABYLON.AnimationGroup("clip-"+index,scene);
        channels.forEach(channel=>{{
          const rotation=channel.kind==="rotation";
          const track=new BABYLON.Animation(channel.name,rotation?"rotationQuaternion":"position",30,
            rotation?BABYLON.Animation.ANIMATIONTYPE_QUATERNION:BABYLON.Animation.ANIMATIONTYPE_VECTOR3,
            BABYLON.Animation.ANIMATIONLOOPMODE_CONSTANT);
          track.setKeys(channel.times.map((time,index)=>({{frame:time*30,value:rotation?
            BABYLON.Quaternion.FromArray(channel.values[index]):BABYLON.Vector3.FromArray(channel.values[index])}})));
          group.addTargetedAnimation(track,nodes.get(channel.name));
        }});
        group.start(false); group.pause(); return group;
      }});
      const avatar=new KickitRigged.Avatar(scene);
      avatar.container={{animationGroups:groups,rootNodes:[...nodes.values()].filter(n=>!n.parent),
        skeletons:[{{bones:[...nodes.values()].map(node=>({{getTransformNode:()=>node}}))}}]}};
      avatar.setAnimation(data);
      let maximum=0;
      for(const time of {json.dumps(times)}){{
        avatar.mode="baked";
        if(!avatar.render(time)) throw Error("Baked pose unexpectedly missing: "+time);
        const reference=new Map([...nodes].map(([name,node])=>[name,{{
          rotation:node.rotationQuaternion.clone(),position:node.position.clone()}}]));
        avatar.mode="quaternion";
        if(!avatar.render(time)) throw Error("Quaternion pose unexpectedly missing: "+time);
        for(const [name,node] of nodes){{
          const previous=reference.get(name);
          const angle=1-Math.abs(BABYLON.Quaternion.Dot(previous.rotation,node.rotationQuaternion));
          const translation=BABYLON.Vector3.Distance(previous.position,node.position);
          maximum=Math.max(maximum,Math.abs(angle),translation);
          if(Math.abs(angle)>1e-5||translation>.001) throw Error("Playback mismatch "+name+" at "+time+": "+angle+", "+translation);
        }}
      }}
      for(const frame of data.frames.filter(frame=>!frame.valid)){{
        for(const mode of ["baked","quaternion"]){{
          avatar.mode=mode;
          if(avatar.render(frame.timeSeconds)) throw Error("Controller bridged missing frame");
        }}
      }}
      print("Actual Babylon baked/quaternion controller comparison: PASS; max error "+maximum);
      scene.dispose(); engine.dispose();
    """
    print(run(source))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory")
    parser.add_argument("--babylon", required=True)
    args = parser.parse_args()
    check(args.directory, args.babylon)
