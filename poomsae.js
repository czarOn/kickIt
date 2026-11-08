(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const translations = {
    en: {
      title: "Poomsae playback", language: "Language", game: "← Sparring game", analyzer: "Camera analyzer",
      intro: "Load a pose-landmarks JSON file exported from the camera analyzer. Files remain on your device.",
      file: "Camera A points JSON:", file2: "Camera B points JSON (optional):", file3: "Camera C points JSON (optional):", serverCode: "Local server access code:", loadLatest: "Load latest three recordings", canvas: "3D Poomsae avatar", play: "Play", pause: "Pause", restart: "Restart", exportFused: "Export fused points JSON", seek: "Position", speed: "Speed",
      limitations: "Experimental reconstruction, not technique recognition or assessment. Turn the view by dragging. Hidden or uncertain joints and long gaps are not reconstructed. Screen movement is approximate; camera depth and exact foot contact cannot be recovered from these recordings.",
      formats: "The kick CSV and kicks JSON do not contain arm or full-body points and cannot reproduce choreography. In the analyzer, stop point capture and choose “Export points JSON”.",
      idle: "Choose an exported pose-points JSON file.", loading: "Loading pose points…", ready: "Recording loaded. Press Play.", playing: "Playing recorded pose points.", paused: "Playback paused.", ended: "Playback finished.", gap: "No reliable pose in this recording gap.", low: "Some body points are not visible; the avatar is incomplete.",
      invalid: "Cannot use this file. Select a valid pose-landmarks JSON with image and world points; kick JSON and CSV are not full-body recordings.",
      view: "View", viewFused: "Fused cameras", viewBoth: "Cameras side by side", viewA: "Camera A only", viewB: "Camera B only", viewC: "Camera C only",
      synced: "Cameras synchronised and fused. Press Play.", noSync: "These two recordings could not be matched in time, so they are not fused.", noYaw: "The camera angle could not be estimated, so the recordings are not fused.",
      sharedSync: "Shared-session timing aligned. Missing frames remain gaps; the avatars are not fused.", separate: "Recordings have no matching shared-session timing; each starts at its first frame.", framesLabel: "frames", latestLoading: "Loading the latest three recordings…", latestReady: "Three recordings loaded:", latestFailed: "Could not load matching recordings. Check the access code and that the latest three pose files belong to the same session.",
      sharedFused: "Shared timing aligned. Fusion is experimental, not calibrated 3D.", fusionUnavailable: "Shared timing aligned, but fusion could not be calculated; camera views remain available.", fusedCoverage: "Timeline by contributing cameras", currentCameras: "Cameras contributing at this point", captureWarning: "A camera reported a hidden page or interrupted timing; fusion may be less reliable.",
      tooLarge: "File exceeds the 50 MiB limit.", readError: "Could not read the file.", engineError: "Could not load the 3D engine. Check your connection and reload.", storageError: "Language preference could not be saved."
    },
    pl: {
      title: "Odtwarzanie Poomsae", language: "Język", game: "← Gra sparingowa", analyzer: "Analizator kamery",
      intro: "Wczytaj plik JSON pose-landmarks wyeksportowany z analizatora. Pliki pozostają na Twoim urządzeniu.",
      file: "Kamera A, punkty pozy JSON:", file2: "Kamera B, punkty pozy JSON (opcjonalnie):", file3: "Kamera C, punkty pozy JSON (opcjonalnie):", serverCode: "Kod dostępu do serwera:", loadLatest: "Wczytaj trzy ostatnie nagrania", canvas: "Awatar Poomsae 3D", play: "Odtwórz", pause: "Pauza", restart: "Od początku", exportFused: "Eksport połączonych punktów JSON", seek: "Pozycja", speed: "Prędkość",
      limitations: "Eksperymentalna rekonstrukcja, nie rozpoznawanie ani ocena techniki. Obróć widok przeciągając. Ukryte lub niepewne punkty i długie przerwy nie są rekonstruowane. Przemieszczenie jest przybliżone; głębi i dokładnego kontaktu stóp z podłożem nie da się odzyskać z tych danych.",
      formats: "CSV i JSON kopnięć nie zawierają punktów rąk ani całej sylwetki i nie odtworzą choreografii. W analizatorze zatrzymaj przechwytywanie punktów i wybierz „Eksport punktów JSON”.",
      idle: "Wybierz wyeksportowany plik punktów pozy JSON.", loading: "Wczytywanie punktów pozy…", ready: "Wczytano nagranie. Naciśnij Odtwórz.", playing: "Odtwarzanie punktów pozy.", paused: "Odtwarzanie wstrzymane.", ended: "Koniec nagrania.", gap: "Brak wiarygodnej pozy w tej przerwie nagrania.", low: "Niektóre punkty są niewidoczne; awatar jest niekompletny.",
      invalid: "Nie można użyć tego pliku. Wybierz poprawny JSON punktów obrazu i świata; JSON kopnięć i CSV nie zawierają pełnej sylwetki.",
      view: "Widok", viewFused: "Połączone kamery", viewBoth: "Kamery obok siebie", viewA: "Tylko kamera A", viewB: "Tylko kamera B", viewC: "Tylko kamera C",
      synced: "Kamery zsynchronizowane i połączone. Naciśnij Odtwórz.", noSync: "Nie udało się dopasować tych nagrań w czasie, więc nie są połączone.", noYaw: "Nie udało się oszacować kąta kamer, więc nagrania nie są połączone.",
      sharedSync: "Dopasowano czas wspólnej sesji. Brakujące klatki pozostają przerwami; awatary nie są łączone.", separate: "Brak zgodnych danych czasu wspólnej sesji; każde nagranie zaczyna się od pierwszej klatki.", framesLabel: "klatek", latestLoading: "Wczytywanie trzech ostatnich nagrań…", latestReady: "Wczytano trzy nagrania:", latestFailed: "Nie udało się wczytać pasujących nagrań. Sprawdź kod i czy trzy ostatnie pliki pozy pochodzą z tej samej sesji.",
      sharedFused: "Dopasowano czas wspólnej sesji. Połączenie jest eksperymentalne i nie stanowi skalibrowanego obrazu 3D.", fusionUnavailable: "Dopasowano czas, ale nie udało się połączyć kamer; osobne widoki są dostępne.", fusedCoverage: "Udział kamer na osi czasu", currentCameras: "Kamery uczestniczące w tej chwili", captureWarning: "Kamera zgłosiła ukrytą stronę lub przerwę w synchronizacji; połączenie może być mniej wiarygodne.",
      tooLarge: "Plik przekracza limit 50 MiB.", readError: "Nie udało się odczytać pliku.", engineError: "Nie udało się wczytać silnika 3D. Sprawdź połączenie i odśwież.", storageError: "Nie udało się zapisać języka."
    },
    ko: {
      title: "품새 재생", language: "언어", game: "← 겨루기 게임", analyzer: "카메라 분석기",
      intro: "카메라 분석기에서 내보낸 pose-landmarks JSON 파일을 불러오세요. 파일은 기기에 남습니다.",
      file: "카메라 A 자세 점 JSON:", file2: "카메라 B 자세 점 JSON (선택):", file3: "카메라 C 자세 점 JSON (선택):", serverCode: "로컬 서버 접근 코드:", loadLatest: "최근 세 기록 불러오기", canvas: "3D 품새 아바타", play: "재생", pause: "일시정지", restart: "처음부터", exportFused: "융합된 점 JSON 내보내기", seek: "위치", speed: "속도",
      limitations: "실험적인 재구성이며 기술 인식이나 평가가 아닙니다. 드래그하여 시점을 돌리세요. 보이지 않거나 불확실한 관절과 긴 공백은 재구성하지 않습니다. 이동은 대략적이며 카메라 깊이와 정확한 발 접지는 복원할 수 없습니다.",
      formats: "발차기 CSV 및 JSON에는 팔이나 전신 점이 없어 동작을 재생할 수 없습니다. 분석기에서 점 기록을 중지하고 '점 JSON 내보내기'를 선택하세요.",
      idle: "내보낸 자세 점 JSON 파일을 선택하세요.", loading: "자세 점을 불러오는 중…", ready: "기록을 불러왔습니다. 재생을 누르세요.", playing: "기록된 자세 점을 재생 중입니다.", paused: "재생이 일시정지되었습니다.", ended: "재생이 끝났습니다.", gap: "이 구간에는 신뢰할 수 있는 자세가 없습니다.", low: "일부 신체 점이 보이지 않아 아바타가 불완전합니다.",
      invalid: "이 파일은 사용할 수 없습니다. 이미지 및 월드 점이 있는 자세 JSON을 선택하세요. 발차기 JSON과 CSV는 전신 기록이 아닙니다.",
      view: "보기", viewFused: "카메라 융합", viewBoth: "카메라 나란히", viewA: "카메라 A만", viewB: "카메라 B만", viewC: "카메라 C만",
      synced: "카메라를 동기화하고 융합했습니다. 재생을 누르세요.", noSync: "두 기록의 시간을 맞출 수 없어 융합하지 않았습니다.", noYaw: "카메라 각도를 추정할 수 없어 융합하지 않았습니다.",
      sharedSync: "공유 세션 시간에 맞췄습니다. 빠진 프레임은 공백으로 남으며 아바타는 융합되지 않습니다.", separate: "일치하는 공유 세션 시간이 없어 각 기록은 첫 프레임부터 시작합니다.", framesLabel: "프레임", latestLoading: "최근 세 기록을 불러오는 중…", latestReady: "세 기록을 불러왔습니다:", latestFailed: "일치하는 기록을 불러오지 못했습니다. 접근 코드와 최근 세 자세 파일의 세션을 확인하세요.",
      sharedFused: "공유 시간을 맞췄습니다. 융합은 실험적이며 보정된 3D가 아닙니다.", fusionUnavailable: "공유 시간을 맞췄지만 융합하지 못했습니다. 개별 카메라 보기는 사용할 수 있습니다.", fusedCoverage: "시간대별 기여 카메라 수", currentCameras: "현재 기여하는 카메라", captureWarning: "카메라가 숨겨진 페이지 또는 타이밍 중단을 보고하여 융합의 신뢰도가 낮을 수 있습니다.",
      tooLarge: "파일이 50 MiB 제한을 초과합니다.", readError: "파일을 읽지 못했습니다.", engineError: "3D 엔진을 불러오지 못했습니다. 연결을 확인하고 새로고침하세요.", storageError: "언어 설정을 저장하지 못했습니다."
    }
  };
  Object.assign(translations.en, { rigFile: "Rigged avatar GLB:", boneFile: "Bone animation JSON (optional):",
    avatarDemo: "Load synthetic avatar demo (0.55 s, not your recording)",
    trainer: "Interactive Poomsae coach",
    demoHelp: "The demo includes its model and animation. No recording or file selection is needed. It does not animate your camera recordings.",
    customRig: "Advanced: load your own avatar and animation",
    rigImportHelp: "GLB is the 3D model with a skeleton; it may include animation. Bone JSON supplies rotations for that exact skeleton, not raw camera points. Load GLB first. Both are optional when using the demo.",
    rigModeHelp: "For the rigged-avatar view only: play animation embedded in GLB or use loaded bone JSON. With the demo, both reproduce the same test.",
    viewHelp: "View chooses what to display: individual camera points, side-by-side comparison, approximate camera fusion, or the loaded rig/demo. Front/Back below changes the viewing angle, not the data source.",
    rigLoading: "Loading avatar…", rigNoModel: "No rig loaded. Enable the demo or select a GLB; bone JSON and rig playback are disabled until then.",
    rigDemoReady: "Demo model and bone animation are ready. You do not need to select either file.",
    rigModelReady: "Avatar loaded. Matching bone JSON can now be selected; quaternion playback requires it.",
    rigAnimationReady: "Avatar and matching bone animation loaded. Available playback methods are enabled in the rigged-avatar view.",
    viewpoint: "Viewing angle:", cameraFront: "Front", cameraBack: "Back",
    viewpointNote: "Opposite fixed viewpoints, not mirroring. Drag to rotate freely; the athlete may turn during the form.",
    viewRigged: "Rigged avatar", rigMode: "Rig playback", rigBaked: "Baked GLB", rigQuaternion: "Bone quaternions",
    rigError: "Could not load/play the rigged avatar. Check the model, bone names and animation format." });
  Object.assign(translations.pl, { rigFile: "Awatar ze szkieletem GLB:", boneFile: "Animacja kości JSON (opcjonalnie):",
    avatarDemo: "Wczytaj syntetyczne demo awatara (0,55 s, nie Twoje nagranie)",
    trainer: "Interaktywny trener poomsae",
    demoHelp: "Demo zawiera model i animację. Nie wymaga nagrania ani wybierania plików. Nie odtwarza ruchu z Twoich kamer.",
    customRig: "Zaawansowane: wczytaj własny awatar i animację",
    rigImportHelp: "GLB to model 3D ze szkieletem; może zawierać animację. JSON kości zawiera obroty dla tego konkretnego szkieletu, nie surowe punkty kamer. Najpierw wczytaj GLB. Przy demo oba pliki są zbędne.",
    rigModeHelp: "Tylko dla widoku awatara ze szkieletem: odtwarzaj animację zapisaną w GLB albo wczytany JSON kości. W demo oba tryby pokazują ten sam test.",
    viewHelp: "Widok wybiera źródło: punkty jednej kamery, porównanie obok siebie, przybliżone połączenie kamer albo wczytany awatar/demo. Przód/Tył poniżej zmienia kąt patrzenia, nie źródło danych.",
    rigLoading: "Wczytywanie awatara…", rigNoModel: "Brak szkieletu. Włącz demo lub wybierz GLB; do tego czasu JSON kości i odtwarzanie szkieletu są wyłączone.",
    rigDemoReady: "Model i animacja kości demo są gotowe. Nie musisz wybierać żadnego z tych plików.",
    rigModelReady: "Awatar wczytany. Możesz wybrać pasujący JSON kości; wymaga go tryb kwaternionów.",
    rigAnimationReady: "Awatar i pasująca animacja kości wczytane. Dostępne tryby odtwarzania są aktywne w widoku awatara ze szkieletem.",
    viewpoint: "Kąt widzenia:", cameraFront: "Przód", cameraBack: "Tył",
    viewpointNote: "Przeciwne stałe widoki, bez odbicia lustrzanego. Obracaj przeciągając; zawodnik może obracać się podczas formy.",
    viewRigged: "Awatar ze szkieletem", rigMode: "Odtwarzanie szkieletu", rigBaked: "Animacja GLB", rigQuaternion: "Kwaterniony kości",
    rigError: "Nie udało się wczytać awatara. Sprawdź model, nazwy kości i format animacji." });
  Object.assign(translations.ko, { rigFile: "리깅 아바타 GLB:", boneFile: "본 애니메이션 JSON (선택):",
    avatarDemo: "합성 아바타 데모 불러오기 (0.55초, 내 기록 아님)",
    trainer: "대화형 품새 코치",
    demoHelp: "데모에는 모델과 애니메이션이 포함되어 있습니다. 기록이나 파일 선택이 필요하지 않으며 내 카메라 기록을 재생하지 않습니다.",
    customRig: "고급: 내 아바타와 애니메이션 불러오기",
    rigImportHelp: "GLB는 스켈레톤이 있는 3D 모델이며 애니메이션을 포함할 수 있습니다. 본 JSON은 해당 스켈레톤의 회전이며 카메라 점이 아닙니다. GLB를 먼저 불러오세요. 데모에서는 파일 선택이 필요 없습니다.",
    rigModeHelp: "리깅 아바타 시점에서만 사용합니다. GLB 애니메이션이나 본 JSON을 재생합니다. 데모에서는 두 방식이 같은 테스트를 재생합니다.",
    viewHelp: "시점은 개별 카메라 점, 나란히 비교, 대략적인 융합 또는 아바타/데모를 선택합니다. 앞/뒤는 데이터가 아닌 보는 각도를 바꿉니다.",
    rigLoading: "아바타를 불러오는 중…", rigNoModel: "리그가 없습니다. 데모를 켜거나 GLB를 선택하세요. 그전에는 본 JSON과 리그 재생을 사용할 수 없습니다.",
    rigDemoReady: "데모 모델과 본 애니메이션이 준비되었습니다. 파일을 선택할 필요가 없습니다.",
    rigModelReady: "아바타를 불러왔습니다. 호환되는 본 JSON을 선택할 수 있으며 쿼터니언 재생에는 필요합니다.",
    rigAnimationReady: "아바타와 본 애니메이션을 불러왔습니다. 리깅 아바타 시점에서 가능한 재생 방식이 활성화됩니다.",
    viewpoint: "시점:", cameraFront: "앞", cameraBack: "뒤",
    viewpointNote: "좌우 반전이 아닌 반대쪽 고정 시점입니다. 드래그하여 회전하세요. 품새 중 수련자가 돌아설 수 있습니다.",
    viewRigged: "리깅 아바타", rigMode: "리그 재생", rigBaked: "GLB 애니메이션", rigQuaternion: "본 쿼터니언",
    rigError: "아바타를 불러오지 못했습니다. 모델, 본 이름과 애니메이션 형식을 확인하세요." });
  let language = "en", status = "idle", storageFailed = false, syncInfoKey = "", fusionInfo = "", slots = [];
  let fusion = null, fusionCameras = [], sharedTimeline = false;
  try { language = localStorage.getItem("kickit-language") || "en"; }
  catch (error) { console.error("Could not read language preference.", error); storageFailed = true; }
  if (!translations[language]) language = "en";
  const t = (key) => translations[language][key];
  function renderLanguage() {
    document.documentElement.lang = language;
    document.title = `${t("title")} — KickIt`;
    $("language").value = language;
    document.querySelectorAll("[data-i18n]").forEach((element) => { element.textContent = t(element.dataset.i18n); });
    document.querySelectorAll("[data-i18n-aria]").forEach((element) => { element.setAttribute("aria-label", t(element.dataset.i18nAria)); });
    $("status").textContent = t(status) + (storageFailed ? ` ${t("storageError")}` : "");
    const coverage = fusion && fusion.counts ? `${t("fusedCoverage")}: ${fusion.counts.map((count, i) =>
      `${i}: ${(count * 100 / fusion.frames.length).toFixed(0)}%`).join(" · ")}.` : "";
    const warning = fusionCameras.some((slot) => slot.recording.synchronization?.timingConnectionInterrupted ||
      slot.recording.synchronization?.pageHidden) ? t("captureWarning") : "";
    $("syncInfo").textContent = [syncInfoKey ? t(syncInfoKey) : "", fusionInfo, coverage, warning].filter(Boolean).join(" ");
  }
  function setStatus(key) { if (status !== key) { status = key; renderLanguage(); } }
  $("language").addEventListener("change", () => {
    language = $("language").value;
    try { localStorage.setItem("kickit-language", language); storageFailed = false; }
    catch (error) { console.error("Could not save language preference.", error); storageFailed = true; }
    renderLanguage();
    renderRecordingInfo();
    updateControls();
  });
  renderLanguage();
  if (typeof BABYLON === "undefined" || !window.KickitMotion) {
    $("file").disabled = $("file2").disabled = $("file3").disabled = true;
    setStatus("engineError");
    return;
  }

  const canvas = $("canvas");
  let engine;
  try { engine = new BABYLON.Engine(canvas, true); }
  catch (error) { console.error("Could not create 3D engine.", error); $("file").disabled = $("file2").disabled = $("file3").disabled = true; setStatus("engineError"); return; }
  const scene = new BABYLON.Scene(engine);
  const rigged = window.KickitRigged ? new KickitRigged.Avatar(scene) : null;
  scene.clearColor = BABYLON.Color4.FromHexString("#b6c1caff");
  const camera = new BABYLON.ArcRotateCamera("camera", -Math.PI / 2, 1.35, 6, new BABYLON.Vector3(0, 0.95, 0), scene);
  camera.lowerRadiusLimit = 2.2;
  camera.upperRadiusLimit = 12;
  camera.attachControl(canvas, true);
  function setViewpoint(alpha) {
    camera.inertialAlphaOffset = 0;
    camera.inertialBetaOffset = 0;
    camera.inertialRadiusOffset = 0;
    camera.alpha = alpha;
  }
  $("cameraFront").disabled = $("cameraBack").disabled = false;
  $("cameraFront").addEventListener("click", () => setViewpoint(Math.PI / 2));
  $("cameraBack").addEventListener("click", () => setViewpoint(-Math.PI / 2));
  const light = new BABYLON.HemisphericLight("light", new BABYLON.Vector3(0, 1, 0), scene);
  light.intensity = 0.9;
  function material(name, color) {
    const result = new BABYLON.StandardMaterial(name, scene);
    result.diffuseColor = BABYLON.Color3.FromHexString(color);
    return result;
  }
  const dobok = material("dobok", "#f0eee7"), belt = material("belt", "#20252b");
  const skin = material("skin", "#c9906b"), mat = material("mat", "#67849b");
  const floor = BABYLON.MeshBuilder.CreateGround("floor", { width: 12, height: 12 }, scene);
  floor.material = mat;
  const tintB = material("dobok-b", "#bcd7f2");
  function createAvatar(name, cloth) {
    const segments = [
      [11, 12, .17, cloth], [11, 23, .16, cloth], [12, 24, .16, cloth], [23, 24, .11, belt],
      [11, 13, .12, cloth], [13, 15, .10, cloth], [12, 14, .12, cloth], [14, 16, .10, cloth],
      [23, 25, .16, cloth], [25, 27, .12, cloth], [24, 26, .16, cloth], [26, 28, .12, cloth],
      [27, 31, .09, cloth], [28, 32, .09, cloth]
    ].map(([a, b, diameter, color], index) => {
      const mesh = BABYLON.MeshBuilder.CreateCylinder(`${name}-limb-${index}`, { height: 1, diameter, tessellation: 12 }, scene);
      mesh.material = color;
      mesh.setEnabled(false);
      return { a, b, mesh };
    });
    const joints = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28].map((index) => {
      const mesh = BABYLON.MeshBuilder.CreateSphere(`${name}-joint-${index}`, { diameter: index === 15 || index === 16 ? .12 : .14, segments: 8 }, scene);
      mesh.material = index === 15 || index === 16 ? skin : cloth;
      mesh.setEnabled(false);
      return { index, mesh };
    });
    const head = BABYLON.MeshBuilder.CreateSphere(`${name}-head`, { diameter: .24, segments: 12 }, scene);
    head.material = skin;
    head.setEnabled(false);
    const torso = BABYLON.MeshBuilder.CreateCylinder(`${name}-torso`, { height: 1, diameterTop: .38, diameterBottom: .30, tessellation: 12 }, scene);
    torso.material = cloth;
    torso.scaling.z = .7;
    torso.setEnabled(false);
    return { segments, joints, head, torso };
  }
  const tintC = material("dobok-c", "#f0d2b5");
  const tintF = material("dobok-f", "#cfe9d4");
  slots = [
    { name: "a", recording: null, origin: null, avatar: createAvatar("a", dobok), offset: -.9, input: "file", shift: 0 },
    { name: "b", recording: null, origin: null, avatar: createAvatar("b", tintB), offset: .9, input: "file2", shift: 0 },
    { name: "c", recording: null, origin: null, avatar: createAvatar("c", tintC), offset: 1.8, input: "file3", shift: 0 },
    { name: "fused", recording: null, origin: null, avatar: createAvatar("fused", tintF), offset: 0, input: null, shift: 0 }
  ];
  function activeSlots() {
    const [a, b, c, fused] = slots;
    const mode = $("view").value;
    const chosen = mode === "viewFused" && fusion ? [fused] : mode === "viewA" ? [a] :
      mode === "viewB" ? [b] : mode === "viewC" ? [c] : [a, b, c].filter((slot) => slot.recording);
    chosen.forEach((slot, index) => { slot.offset = (index - (chosen.length - 1) / 2) * 2.4; });
    return chosen;
  }
  const durationOf = (slot) => slot.recording ? slot.shift + slot.recording.frames[slot.recording.frames.length - 1].timeSeconds - slot.recording.frames[0].timeSeconds : 0;
  const totalDuration = () => $("view").value === "viewRigged" ? (rigged?.duration || 0) :
    Math.max(0, ...(sharedTimeline ? slots.slice(0, 3) : activeSlots()).map(durationOf));
  let position = 0, playing = false, loading = false, previousTime = null, generation = 0;
  const visible = (p) => p && (p.visibility === undefined || p.visibility >= .4);
  const mid = (a, b, axis) => (a[axis] + b[axis]) / 2;
  function hideAvatar({ segments, joints, head, torso }) {
    segments.forEach(({ mesh }) => mesh.setEnabled(false));
    joints.forEach(({ mesh }) => mesh.setEnabled(false));
    head.setEnabled(false);
    torso.setEnabled(false);
  }
  function updateControls() {
    const has = (slots.some((slot) => slot.recording) || rigged?.container) && !loading;
    slots.filter((slot) => slot.input).forEach((slot) => { $(slot.input).disabled = loading; });
    $("loadLatest").disabled = loading;
    $("rigFile").disabled = loading || !rigged;
    $("avatarDemo").disabled = loading || !rigged;
    $("boneFile").disabled = loading || !rigged?.container;
    $("rigMode").querySelector('[value="quaternion"]').disabled = !rigged?.animation;
    $("rigMode").querySelector('[value="baked"]').disabled = !rigged?.container?.animationGroups.length;
    $("rigMode").disabled = loading || !rigged?.container || $("view").value !== "viewRigged" ||
      (!rigged.animation && !rigged.container.animationGroups.length);
    $("rigAvailability").textContent = t(loading ? "rigLoading" : !rigged?.container ? "rigNoModel" :
      $("avatarDemo").checked ? "rigDemoReady" : rigged.animation ? "rigAnimationReady" : "rigModelReady");
    $("play").disabled = !has || playing;
    $("pause").disabled = !has || !playing;
    $("restart").disabled = !has;
    $("exportFused").disabled = !has || !fusion?.counts;
    $("seek").disabled = !has;
    const duration = has ? totalDuration() : 0;
    $("seek").max = duration;
    $("seek").value = position;
    $("time").textContent = `${position.toFixed(1)} / ${duration.toFixed(1)} s`;
  }
  function renderSlot(slot, motionScale) {
    const { recording, origin, avatar } = slot;
    const { segments, joints, head, torso } = avatar;
    if (!recording || position < slot.shift || position > durationOf(slot)) { hideAvatar(avatar); return "off"; }
    const frames = recording.frames;
    const result = KickitMotion.sample(frames, frames[0].timeSeconds + position - slot.shift);
    if (result.gap) { hideAvatar(avatar); return "gap"; }
    const image = result.frame.landmarks, world = result.frame.worldLandmarks;
    if (![23, 24].every((i) => visible(image[i]) && visible(world[i]))) { hideAvatar(avatar); return "low"; }
    const hip = { x: mid(world[23], world[24], "x"), y: mid(world[23], world[24], "y"), z: mid(world[23], world[24], "z") };
    const x = slot.offset + (mid(image[23], image[24], "x") - origin.x) * motionScale;
    const y = 1 - (mid(image[23], image[24], "y") - origin.y) * 2;
    const point = (index) => new BABYLON.Vector3(x + world[index].x - hip.x, y - world[index].y + hip.y, hip.z - world[index].z);
    const valid = (index) => visible(image[index]) && visible(world[index]);
    function placeSegment(mesh, from, to) {
      const direction = to.subtract(from);
      const length = direction.length();
      if (length < 0.001) { mesh.setEnabled(false); return; }
      mesh.setEnabled(true);
      mesh.position.copyFrom(from.add(to).scale(.5));
      mesh.scaling.y = length;
      const axis = BABYLON.Vector3.Cross(BABYLON.Axis.Y, direction.normalize());
      const dot = BABYLON.Vector3.Dot(BABYLON.Axis.Y, direction);
      mesh.rotationQuaternion = axis.lengthSquared() < 1e-10
        ? BABYLON.Quaternion.RotationAxis(BABYLON.Axis.X, dot < 0 ? Math.PI : 0)
        : BABYLON.Quaternion.RotationAxis(axis.normalize(), Math.acos(Math.max(-1, Math.min(1, dot))));
    }
    segments.forEach(({ a, b, mesh }) => {
      if (!valid(a) || !valid(b)) { mesh.setEnabled(false); return; }
      placeSegment(mesh, point(a), point(b));
    });
    if ([11, 12, 23, 24].every(valid)) {
      placeSegment(torso, point(23).add(point(24)).scale(.5), point(11).add(point(12)).scale(.5));
    } else torso.setEnabled(false);
    joints.forEach(({ index, mesh }) => {
      mesh.setEnabled(valid(index));
      if (valid(index)) mesh.position.copyFrom(point(index));
    });
    head.setEnabled(valid(0));
    if (valid(0)) head.position.copyFrom(point(0));
    return [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28].every(valid) ? "ok" : "low";
  }
  function renderPose() {
    if ($("view").value === "viewRigged") {
      slots.forEach(slot => hideAvatar(slot.avatar));
      $("currentCoverage").textContent = "";
      if (rigged) setStatus(rigged.render(position) ? (playing ? "playing" : "paused") : "gap");
      return;
    }
    rigged?.setVisible(false);
    const active = activeSlots();
    slots.filter((slot) => !active.includes(slot)).forEach((slot) => hideAvatar(slot.avatar));
    const states = active.filter((slot) => slot.recording).map((slot) => renderSlot(slot, active.length === 3 ? 1.2 : 3));
    active.filter((slot) => !slot.recording).forEach((slot) => hideAvatar(slot.avatar));
    if ($("view").value === "viewFused" && fusion?.counts) {
      const frames = fusion.frames;
      const index = KickitMotion.frameIndex(frames, position);
      const count = position <= durationOf(slots[3]) ? frames[index].sourceCount : 0;
      $("currentCoverage").textContent = `${t("currentCameras")}: ${count}/${fusionCameras.length}`;
    } else $("currentCoverage").textContent = "";
    if (!states.length) return;
    if (states.includes("ok")) setStatus(playing ? "playing" : "paused");
    else setStatus(states.includes("gap") ? "gap" : states.includes("low") ? "low" : status);
  }
  function recordingOrigin(data) {
    if (!KickitMotion.validate(data, { requireWorld: true })) return null;
    const hips = data.frames.find((frame) => [23, 24].every((i) => visible(frame.landmarks[i]) && visible(frame.worldLandmarks[i])));
    return hips ? { x: mid(hips.landmarks[23], hips.landmarks[24], "x"), y: mid(hips.landmarks[23], hips.landmarks[24], "y") } : null;
  }
  function renderRecordingInfo() {
    $("recordingInfo").textContent = slots.slice(0, 3).filter((slot) => slot.recording).map((slot) => {
      const frames = slot.recording.frames;
      return `${slot.name.toUpperCase()}: ${slot.label} — ${frames.length} ${t("framesLabel")} (${frames[0].timeSeconds.toFixed(2)}–${frames[frames.length - 1].timeSeconds.toFixed(2)} s)`;
    }).join(" · ");
  }
  function refreshRecordings() {
    const [a, b, c, fused] = slots;
    const cameras = [a, b, c].filter((slot) => slot.recording);
    const offsets = KickitMotion.synchronizedOffsets(cameras.map((slot) => slot.recording));
    fusion = null; fusionCameras = []; sharedTimeline = Boolean(offsets); fused.recording = null; fused.origin = null;
    slots.forEach((slot) => { slot.shift = 0; });
    let readyKey = "ready";
    syncInfoKey = ""; fusionInfo = "";
    if (offsets) {
      cameras.forEach((slot, index) => { slot.shift = offsets[index]; });
      if (window.KickitFusion?.fuseShared) {
        const result = KickitFusion.fuseShared(cameras.map((slot) => slot.recording));
        if (result.frames) {
          const origin = recordingOrigin({ format: "kickit-pose-landmarks", version: 1, frames: result.frames });
          if (origin) {
            fusion = result; fusionCameras = cameras;
            fused.recording = { frames: result.frames }; fused.origin = origin;
            fused.shift = result.frames[0].timeSeconds;
          }
        } else console.error("Could not fuse shared camera recordings:", result.reason);
      } else console.error("The camera fusion module is unavailable.");
      syncInfoKey = fusion ? "sharedFused" : "fusionUnavailable";
      readyKey = syncInfoKey;
    } else if (cameras.length === 2 && a.recording && b.recording &&
               !a.recording.synchronization && !b.recording.synchronization && window.KickitFusion) {
      const result = KickitFusion.fuse(a.recording, b.recording);
      if (result.frames && result.frames.length > 1) {
        const hips = result.frames.find((frame) => [23, 24].every((i) => visible(frame.landmarks[i]) && visible(frame.worldLandmarks[i])));
        if (hips) {
          fusion = result;
          fused.recording = { frames: result.frames };
          fused.origin = { x: mid(hips.landmarks[23], hips.landmarks[24], "x"), y: mid(hips.landmarks[23], hips.landmarks[24], "y") };
          a.shift = Math.max(0, -result.lag / result.fps);
          b.shift = a.shift + result.lag / result.fps;
          readyKey = "synced";
          fusionInfo = `Δt = ${result.lag >= 0 ? "+" : ""}${(result.lag / result.fps).toFixed(2)} s · z = ${result.sync.zScore.toFixed(1)} · ${(result.bothFraction * 100).toFixed(0)}%`;
        }
      } else readyKey = result.reason === "no-yaw" ? "noYaw" : "noSync";
    } else if (cameras.length > 1) {
      syncInfoKey = "separate";
      readyKey = "separate";
    }
    const fusedOption = $("view").querySelector('[value="viewFused"]');
    fusedOption.hidden = fusedOption.disabled = !fusion;
    for (const [slot, mode] of [[a, "viewA"], [b, "viewB"], [c, "viewC"]]) {
      const option = $("view").querySelector(`[value="${mode}"]`);
      option.hidden = option.disabled = !slot.recording;
    }
    $("viewRow").hidden = cameras.length < 2 && !rigged?.container;
    $("view").value = fusion && !sharedTimeline ? "viewFused" : "viewBoth";
    position = 0; playing = false; previousTime = null;
    renderPose();
    setStatus(readyKey);
    renderLanguage();
    renderRecordingInfo();
    updateControls();
  }
  async function loadSlot(slot, event) {
    const file = event.target.files[0];
    event.target.value = "";
    if (!file) return;
    playing = false; loading = true; previousTime = null;
    updateControls();
    const request = ++generation;
    if (file.size > KickitMotion.MAX_FILE_BYTES) { loading = false; updateControls(); setStatus("tooLarge"); return; }
    setStatus("loading");
    try {
      const data = JSON.parse(await file.text());
      if (request !== generation) return;
      const origin = recordingOrigin(data);
      if (!origin) { setStatus("invalid"); return; }
      slot.origin = origin; slot.recording = data; slot.label = file.name;
      refreshRecordings();
    } catch (error) {
      console.error("Could not read pose recording.", error);
      if (request === generation) setStatus(error instanceof SyntaxError ? "invalid" : "readError");
    } finally {
      if (request === generation) { loading = false; updateControls(); }
    }
  }
  if (location.protocol === "https:") {
    fetch("/api/local-server", { cache: "no-store" }).then(async (response) => {
      if (!response.ok || !(await response.json()).available) throw new Error("Unrecognized local server.");
      $("serverLoad").hidden = false;
    }).catch((error) => console.error("Could not check the local recording server.", error));
  }
  $("loadLatest").addEventListener("click", async () => {
    const code = $("serverCode").value.trim();
    const request = ++generation;
    playing = false; loading = true; previousTime = null;
    updateControls();
    $("serverStatus").textContent = t("latestLoading");
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 45000);
    try {
      if (!/^\d{6}$/.test(code)) throw new Error("Enter the six-digit access code.");
      const headers = { "X-KickIt-Code": code };
      const get = async (url) => {
        const response = await fetch(url, { headers, signal: controller.signal, cache: "no-store" });
        if (!response.ok) throw new Error(`Local server returned HTTP ${response.status}.`);
        return response.json();
      };
      const catalog = await get("/api/manage/");
      if (!Array.isArray(catalog.uploads)) throw new Error("Invalid recording list.");
      const uploads = catalog.uploads.filter((entry) => typeof entry.file === "string" &&
        /^pose-landmarks-[a-zA-Z0-9-]+\.json$/.test(entry.file) &&
        typeof entry.uploadedAt === "string")
        .sort((a, b) => b.uploadedAt.localeCompare(a.uploadedAt)).slice(0, 3);
      if (uploads.length !== 3) throw new Error("Fewer than three pose recordings are available.");
      if (uploads.some((entry) => !Number.isFinite(entry.bytes) || entry.bytes > KickitMotion.MAX_FILE_BYTES))
        throw new Error("A recording exceeds the playback size limit.");
      const recordings = await Promise.all(uploads.map((entry) => get(`/api/manage/files/${encodeURIComponent(entry.file)}`)));
      const origins = recordings.map(recordingOrigin);
      if (origins.some((origin) => !origin) || !KickitMotion.synchronizedOffsets(recordings))
        throw new Error("The latest three recordings are invalid or do not share a timing session.");
      if (request !== generation) return;
      recordings.forEach((recording, index) => {
        slots[index].recording = recording; slots[index].origin = origins[index]; slots[index].label = uploads[index].deviceName || uploads[index].file;
      });
      refreshRecordings();
      $("serverStatus").textContent = `${t("latestReady")} ${uploads.map((entry, index) => `${"ABC"[index]}: ${entry.deviceName || entry.file}`).join(" · ")}`;
    } catch (error) {
      console.error("Could not load the latest three pose recordings.", error);
      if (request === generation) $("serverStatus").textContent = t("latestFailed");
    } finally {
      clearTimeout(timer);
      if (request === generation) { loading = false; updateControls(); }
    }
  });
  slots.filter((slot) => slot.input).forEach((slot) => $(slot.input).addEventListener("change", (event) => loadSlot(slot, event)));
  async function loadRig(file, boneAnimation) {
    if (!file || !rigged) { if (!rigged) setStatus("rigError"); return; }
    if (file.size > KickitMotion.MAX_FILE_BYTES) { setStatus("tooLarge"); return; }
    playing = false; loading = true; previousTime = null; updateControls();
    try {
      if (boneAnimation) rigged.setAnimation(JSON.parse(await file.text()));
      else await rigged.load(file);
      $("avatarDemo").checked = false;
      $("view").querySelector('[value="viewRigged"]').disabled = false;
      $("view").value = "viewRigged";
      $("viewRow").hidden = false;
      const mode = boneAnimation ? "quaternion" : "baked";
      $("rigMode").value = mode;
      rigged.mode = mode;
      position = 0;
      renderPose();
    } catch (error) {
      console.error("Rigged avatar load failed.", error);
      setStatus("rigError");
    } finally { loading = false; updateControls(); }
  }
  $("rigFile").addEventListener("change", event => void loadRig(event.target.files[0], false));
  $("boneFile").addEventListener("change", event => void loadRig(event.target.files[0], true));
  $("rigMode").addEventListener("change", () => {
    if (rigged) { rigged.mode = $("rigMode").value; renderPose(); }
  });
  async function loadDemo() {
    if (!rigged || loading) return;
    playing = false; previousTime = null;
    if (!$("avatarDemo").checked) {
      rigged.clear();
      $("rigFile").value = $("boneFile").value = "";
      $("view").querySelector('[value="viewRigged"]').disabled = true;
      $("rigMode").value = "baked";
      if ($("view").value === "viewRigged") $("view").value = fusion ? "viewFused" : "viewBoth";
      position = 0; renderPose(); updateControls();
      if (!slots.some(slot => slot.recording)) setStatus("idle");
      return;
    }
    loading = true; updateControls(); $("avatarDemo").disabled = true;
    try {
      if (!window.KickitAvatarDemo) throw new Error("Bundled avatar demo is unavailable.");
      const bytes = Uint8Array.from(atob(KickitAvatarDemo.glb), character => character.charCodeAt(0));
      await rigged.load(new File([bytes], "synthetic-avatar.glb", { type: "model/gltf-binary" }));
      rigged.setAnimation(KickitAvatarDemo.animation);
      rigged.mode = "quaternion";
      $("rigMode").value = "quaternion";
      $("view").querySelector('[value="viewRigged"]').disabled = false;
      $("view").value = "viewRigged"; $("viewRow").hidden = false;
      position = 0; setViewpoint(Math.PI / 2); renderPose();
    } catch (error) {
      console.error("Could not load bundled avatar demo.", error);
      rigged.clear(); $("avatarDemo").checked = false; setStatus("rigError");
    } finally {
      loading = false; $("avatarDemo").disabled = false; updateControls();
    }
  }
  $("avatarDemo").addEventListener("change", () => void loadDemo());
  $("view").addEventListener("change", () => { previousTime = null; position = Math.min(position, totalDuration()); renderPose(); updateControls(); });
  $("exportFused").addEventListener("click", () => {
    if (!fusion?.counts) return;
    const recordings = fusionCameras.map((slot) => slot.recording);
    const data = KickitFusion.sharedRecording(recordings, fusion);
    const url = URL.createObjectURL(new Blob([JSON.stringify(data)], { type: "application/json" }));
    const link = document.createElement("a");
    link.href = url; link.download = `pose-landmarks-fused-${new Date().toISOString().replace(/[-:.]/g, "")}.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  });
  $("play").addEventListener("click", () => {
    if (position >= totalDuration()) position = 0;
    playing = true; previousTime = null; updateControls(); renderPose();
  });
  $("pause").addEventListener("click", () => { playing = false; previousTime = null; updateControls(); renderPose(); });
  $("restart").addEventListener("click", () => { position = 0; previousTime = null; renderPose(); updateControls(); });
  $("seek").addEventListener("input", () => { position = Number($("seek").value); previousTime = null; renderPose(); updateControls(); });
  engine.runRenderLoop(() => {
    const now = performance.now();
    if (playing && (slots.some((slot) => slot.recording) || rigged?.container)) {
      if (previousTime !== null) position += (now - previousTime) / 1000 * Number($("speed").value);
      previousTime = now;
      const duration = totalDuration();
      if (position >= duration) { position = duration; playing = false; previousTime = null; }
      renderPose(); updateControls();
      if (!playing && status !== "gap" && status !== "low") setStatus("ended");
    }
    scene.render();
  });
  window.addEventListener("resize", () => engine.resize());
  void loadDemo();
})();
