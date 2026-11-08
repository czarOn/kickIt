"""Run repository browser contracts and capture invariants in macOS JavaScriptCore."""
import re
import subprocess
from pathlib import Path


def run(source):
    runtime = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
    if not runtime.is_file():
        raise RuntimeError("This check requires macOS JavaScriptCore; run the HTML tests in a browser otherwise")
    result = subprocess.run([str(runtime), "-e", source], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout.strip()


if __name__ == "__main__":
    root = Path(__file__).parents[2]
    for name, dependencies in (
        ("rigged-playback", ["rigged-playback.js"]),
        ("motion-tracker", ["motion-tracker.js"]),
        ("multiview", ["motion-tracker.js", "multiview.js"]),
        ("trainer", ["motion-tracker.js", "trainer-core.js"]),
    ):
        html = (root / f"tests/{name}.test.html").read_text()
        scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, flags=re.S)
        harness = """globalThis.window = globalThis;
          globalThis.console = { log: print, error: print };
          const elements = new Map();
          globalThis.document = {
            getElementById: id => { if (!elements.has(id)) elements.set(id, {textContent:""}); return elements.get(id); },
            querySelector: selector => document.getElementById(selector.replace("#",""))
          };"""
        source = harness + "\n".join((root / dependency).read_text() for dependency in dependencies) + "\n".join(scripts)
        output = run(source + "\nprint(document.getElementById('result').textContent);")
        if "FAIL" in output or "PASS" not in output:
            raise RuntimeError(f"{name}: {output}")
        print(f"{name}: {output}")
    pose = (root / "pose.html").read_text()
    selected = []
    for name in ("beginSkeleton", "sampleSkeleton", "skeletonData"):
        match = re.search(r"    function " + name + r"\(.*?(?=\n    (?:function|async function|document\.|\$\())", pose, re.S)
        if not match:
            raise RuntimeError(f"Could not locate {name}")
        selected.append(match.group(0))
    source = """
      const skeleton = {frames:[]}, video = {videoWidth:1280,videoHeight:720,currentTime:0};
      const stream = null, performance = {now:()=>0}, console = {error:()=>{}};
      let localStatus, localFilename, stopped;
      const MAX_SKELETON_SECONDS=120, MAX_SKELETON_FRAMES=3600, SKELETON_SAMPLE_INTERVAL=.05;
      function renderSkeleton(){}
      function finishSkeleton(reason){stopped=reason;skeleton.recording=false;}
    """ + "\n".join(selected) + """
      beginSkeleton();
      const landmarks=Array.from({length:33},()=>({x:.5,y:.5,z:0,visibility:1}));
      sampleSkeleton({landmarks:[landmarks],worldLandmarks:[landmarks]},.1);
      video.videoWidth=640;
      if(skeletonData().capture.image_size[0]!==1280) throw Error("Export did not retain capture profile");
      sampleSkeleton({landmarks:[landmarks],worldLandmarks:[landmarks]},.2);
      if(stopped!=="skeletonProfileChanged"||skeleton.frames.length!==1) throw Error("Profile change lost/mixed points");
      print("Capture profile freezing: PASS");
    """
    print(run(source))
    clap_functions = []
    for name in ("markSequence", "armClap"):
        match = re.search(r"    async function " + name + r"\(.*?(?=\n    (?:function|async function))", pose, re.S)
        if not match:
            raise RuntimeError(f"Could not locate {name}")
        clap_functions.append(match.group(0))
    source = """
      const skeleton={recording:true,frames:[{}],start:0,capture:{},sequenceEvents:[]};
      const stream={}, video={paused:false}, landmarker={};
      const clap={phase:"idle",generation:0,microphone:null,context:null,raf:0,pending:null};
      let sequenceMarkerStatus="", amplitude=0, listen;
      const synchronization={joined:false};
      const track={stop:()=>{},addEventListener:()=>{}};
      const navigator={mediaDevices:{getUserMedia:async request=>{
        if(request.video!==false||!request.audio)throw Error("Marker requested video instead of audio");
        return {getAudioTracks:()=>[track],getTracks:()=>[track]};}}};
      class AudioContext {
        async resume(){} createMediaStreamSource(){return {connect:()=>{}};}
        createAnalyser(){return {fftSize:1024,getFloatTimeDomainData:array=>array.fill(amplitude)};}
      }
      const window={AudioContext,confirm:()=>{throw Error("Marker replaced existing capture");}};
      const console={error:print};
      function renderSkeleton(){}
      function requestAnimationFrame(callback){listen=callback;return 1;}
      function releaseMicrophone(){}
      function stopClap(){clap.generation++;clap.phase="idle";}
      function resetTrackingAndBegin(){throw Error("Marker restarted tracking");}
    """ + "\n".join(clap_functions) + """
      (async()=>{
        await armClap("mark");
        amplitude=.2;listen(1000);amplitude=0;listen(1200);amplitude=.2;listen(1500);
        await clap.pending;
        if(!skeleton.recording||skeleton.frames.length!==1||skeleton.sequenceEvents[0].timeSeconds!==1.5)
          throw Error("Standalone clap marker lost points or used wrong timeline");
        skeleton.sequenceEvents=[];synchronization.joined=true;
        synchronization.markSequenceClap=async(first,second)=>{
          if(first!==2000||second!==2500)throw Error("Shared marker changed local detection times");
          skeleton.synchronization={sequenceEvents:[{timeSeconds:2.5}]};
        };
        await armClap("mark");
        amplitude=.2;listen(2000);amplitude=0;listen(2200);amplitude=.2;listen(2500);
        await clap.pending;
        if(!skeleton.recording||skeleton.frames.length!==1||sequenceMarkerStatus!=="clapMarked")
          throw Error("Shared marking interrupted capture");
        print("Post-start double-clap marking: PASS");
      })();
    """
    output = run(source)
    if "PASS" not in output:
        raise RuntimeError(output or "Clap marking did not complete")
    print(output)
    viewer = (root / "poomsae.js").read_text()
    controls = re.search(r"  function updateControls\(\) \{.*?\n  \}", viewer, re.S)
    if not controls:
        raise RuntimeError("Could not locate viewer controls")
    source = """
      const elements=new Map();
      const $=id=>{if(!elements.has(id))elements.set(id,{value:"",checked:false,
        querySelector:selector=>$(`${id}:${selector}`)});return elements.get(id);};
      const slots=[], t=key=>key, totalDuration=()=>.55;
      let rigged=null, loading=false, playing=false, fusion=null, position=0;
    """ + controls.group(0) + """
      updateControls();
      if(!$("rigFile").disabled||!$("boneFile").disabled||!$("rigMode").disabled)
        throw Error("Unavailable rig helper not gated");
      rigged={container:null,animation:null};updateControls();
      if($("rigFile").disabled||!$("boneFile").disabled||!$("rigMode").disabled)
        throw Error("Initial import gating incorrect");
      rigged.container={animationGroups:[{}]};$("view").value="viewRigged";updateControls();
      if($("boneFile").disabled||$("rigMode").disabled||
        !$("rigMode").querySelector('[value="quaternion"]').disabled)
        throw Error("GLB-only controls incorrect");
      rigged.animation={};$("avatarDemo").checked=true;updateControls();
      if($("rigMode").querySelector('[value="quaternion"]').disabled||
        $("rigAvailability").textContent!=="rigDemoReady")
        throw Error("Demo controls incorrect");
      $("view").value="viewFused";updateControls();
      if(!$("rigMode").disabled)throw Error("Rig mode enabled for point view");
      $("view").value="viewRigged";rigged.container.animationGroups=[];updateControls();
      if(!$("rigMode").querySelector('[value="baked"]').disabled||$("rigMode").disabled)
        throw Error("JSON-only animation gating incorrect");
      loading=true;updateControls();
      if(!$("rigFile").disabled||!$("boneFile").disabled||!$("rigMode").disabled)
        throw Error("Loading controls not gated");
      print("Avatar import and playback availability: PASS");
    """
    print(run(source))
    startup = re.search(r"    async function startCamera\(\) \{.*?(?=\n    \$\(\"cam\"\))", pose, re.S)
    if not startup:
        raise RuntimeError("Could not locate camera startup")
    source = """
      let startingCamera=false,localAvailable=false,stream=null;
      const skeleton={recording:false,frames:[]}, window={confirm:()=>true,alert:()=>{}};
      const elements=new Map();
      const $=id=>{if(!elements.has(id))elements.set(id,{value:id==="cameraFacing"?"user":"",hidden:false,textContent:""});
        return elements.get(id);};
      const video={removeAttribute:()=>{},play:async()=>{}};
      const t=key=>key;
      let requested;
      const track={getCapabilities:()=>({zoom:{min:.5,max:2,step:.1}}),
        getSettings:()=>({zoom:.5}),addEventListener:()=>{}};
      const navigator={mediaDevices:{getUserMedia:async constraints=>{
        requested=constraints;return {getVideoTracks:()=>[track]};}}};
      function renderSkeleton(){}
      function stopStream(){stream=null;}
      function resetAnalysis(){}
      function setStatus(key){throw Error(key);}
    """ + startup.group(0) + """
      (async()=>{
        if(!await startCamera())throw Error("Camera failed");
        if(requested.video.facingMode.ideal!=="user")throw Error("Selfie constraint absent");
        if($("cameraZoomPanel").hidden||Number($("cameraZoom").value)!==.5)throw Error("Wide supported zoom not exposed");
        track.getCapabilities=()=>({});
        stream=null;
        if(!await startCamera())throw Error("Unsupported-zoom camera failed");
        if(!$("cameraZoomPanel").hidden||$("cameraLensStatus").textContent!=="cameraZoomUnavailable")
          throw Error("Unsupported zoom not reported");
        print("Selfie and supported/unsupported zoom: PASS");
      })();
    """
    result = run(source)
    if "PASS" not in result:
        raise RuntimeError(result or "Camera startup verification did not finish")
    print(result)
    viewpoint = re.search(r"  function setViewpoint\(alpha\) \{.*?\n  \}", viewer, re.S)
    if not viewpoint:
        raise RuntimeError("Could not locate viewing-camera preset")
    source = """
      const camera={alpha:0,beta:1.1,radius:8,target:{x:0,y:1,z:0},
        inertialAlphaOffset:.2,inertialBetaOffset:.1,inertialRadiusOffset:.3};
      const target=camera.target;
    """ + viewpoint.group(0) + """
      setViewpoint(Math.PI/2);
      if(camera.alpha!==Math.PI/2) throw Error("Front angle incorrect");
      setViewpoint(-Math.PI/2);
      if(camera.alpha!==-Math.PI/2) throw Error("Back angle incorrect");
      if(camera.beta!==1.1||camera.radius!==8||camera.target!==target) throw Error("Preset changed framing");
      if(camera.inertialAlphaOffset||camera.inertialBetaOffset||camera.inertialRadiusOffset) throw Error("Orbit inertia not cleared");
      print("Front/back viewing camera: PASS");
    """
    print(run(source))
