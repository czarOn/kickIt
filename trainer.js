const $ = id => document.getElementById(id);
const core = globalThis.KickitTrainer;
const translations = {
  pl: {
    title: "Trener poomsae — prototyp", playback: "Odtwarzanie nagrań", capture: "Nagrywanie",
    avatarView: "Widok trenera", fixedRig: "Awatar GLB — stałe kości", rawPoints: "Oryginalne punkty",
    rigHelp: "Model ma stałe proporcje, a Twoje nagranie steruje obrotami kości. To nie ruch syntetycznego demo ani skalibrowane 3D. Błędy kierunku z kamery mogą pozostać.",
    rigLoading: "Wczytywanie awatara GLB…", rigError: "Nie udało się uruchomić awatara GLB. Sprawdź WebGL i internet lub wybierz oryginalne punkty.",
    intro: "Bez głosu. Trener pokazuje fragment, czeka na Twoją pozę i przechodzi dalej po 0,9 s podobnej pozy. Ćwicz jak przed lustrem.",
    limits: "To porównanie przybliżonej pozy, nie ocena techniki. Obrót ciała jest usuwany z porównania: kierunek formy, siła, równowaga i cały przebieg ruchu nie są oceniane. Przy zasłoniętych punktach trener czeka. Ćwicz w wolnej przestrzeni; nie wymuszaj pozy mimo bólu.",
    camera: "Włącz kamerę selfie", stopCamera: "Wyłącz kamerę", teacher: "Trener — Twoje nagranie", student: "Uczeń — kamera lustrzana",
    start: "Pokaż krok", pause: "Pauza", repeat: "Powtórz wolniej", skip: "Pomiń krok", step: "Krok",
    tolerance: "Tolerancja pozy", strict: "Ścisła (20°)", normal: "Zwykła (30°)", easy: "Łagodna (45°)",
    options: "Korekty wizualne — wybierz", colors: "Kolory kończyn", text: "Wskazówki tekstowe",
    overlay: "Docelowa poza na kamerze", slow: "Proponuj powtórkę po 6 s", edit: "Sprawdź i popraw automatyczny podział",
    editHelp: "Granice są wykrywane na podstawie zatrzymań punktów, nie nazw technik. Fragmenty bez wykrytego zatrzymania oznaczono „sprawdź”. Czasy są sekundami oryginalnej sesji. Edycja zatrzymuje lekcję. Zmiany znikają po odświeżeniu strony lub zmianie nagrań.",
    from: "Od", to: "Do / poza docelowa", apply: "Zapisz granice kroku", split: "Podziel w połowie",
    import: "Zmień nagrania trenera", importHelp: "Wybierz 1–3 pliki pose-landmarks z tej samej sesji. Trzy kamery są łączone przybliżenie. Pliki ucznia i obraz kamery nie są zapisywane ani wysyłane.",
    ready: "Gotowe. Włącz kamerę i naciśnij „Pokaż krok”.", show: "Trener pokazuje — obserwuj.",
    wait: "Twoja kolej. Powtórz pozę i utrzymaj ją przez 0,9 s.", paused: "Lekcja wstrzymana. „Pokaż krok” zaczyna bieżący fragment od nowa.",
    done: "Koniec lekcji. Możesz wybrać krok i powtórzyć.", missing: "Pokaż całe ciało, ręce i stopy. Bez wiarygodnych punktów trener czeka.",
    noCamera: "Włącz kamerę, aby trener mógł poczekać na Twoją pozę.", loading: "Wczytywanie modelu i kamery…",
    cameraError: "Nie udało się uruchomić śledzenia. Sprawdź zgodę na kamerę, zaufanie HTTPS i połączenie internetowe.",
    loadError: "Nie udało się wczytać trenera. Wybierz poprawne pliki z jednej sesji.", review: "sprawdź",
    leftArm: "Lewa ręka ucznia: dopasuj kierunek ramienia i przedramienia do trenera.",
    rightArm: "Prawa ręka ucznia: dopasuj kierunek ramienia i przedramienia do trenera.",
    leftLeg: "Lewa noga ucznia: dopasuj ustawienie uda i podudzia do trenera.",
    rightLeg: "Prawa noga ucznia: dopasuj ustawienie uda i podudzia do trenera.",
    matched: "Podobna poza — utrzymaj.", offerSlow: "Możesz nacisnąć „Powtórz wolniej”.",
    raise: "Przesuń zaznaczony punkt wyżej.", lower: "Przesuń zaznaczony punkt niżej.",
    side: "Przesuń zaznaczony punkt w bok, w stronę wzorca trenera.", depth: "Sprawdź ustawienie kończyny przód–tył; kamera szacuje głębię niedokładnie.",
    storageError: "Nie udało się odczytać lub zapisać preferencji języka.",
    sequenceTitle: "Przytnij sekwencję: klaśnięcia → junbi → poomsae → junbi",
    sequenceHelp: "Analiza proponuje granice dla podstawowego junbi. Sprawdź podgląd: klaśnięcia i zbędny materiał poza sekwencją usuwamy dopiero po Twoim potwierdzeniu. Oryginały pozostają nietknięte. Początkowe junbi i końcowy powrót zachowujemy.",
    previewFrom: "Podgląd początku", previewTo: "Podgląd końca", confirmSequence: "Potwierdź przycięcie dla trenera",
    resetSequence: "Przywróć pełne nagranie", exportSequence: "Eksport przyciętych punktów JSON",
    noClap: "Brak zapisanego znacznika klaśnięć — stare punkty nie zawierają dźwięku. Możesz ustawić granice ręcznie.",
    clapOutside: "Znacznik klaśnięć jest poza zakresem widocznych punktów.",
    noOpening: "Nie znaleziono stabilnego początkowego junbi po klaśnięciach. Ustaw granice ręcznie.",
    noRelease: "Nie znaleziono wyraźnego końca klaśnięć. Wybierz początek ręcznie.",
    noClosing: "Nie znaleziono stabilnego końcowego junbi po ruchach poomsae. Nie przycinamy końca automatycznie.",
    multipleClosing: "Kilka możliwych powrotów do junbi. Zaproponowano ostatni; sprawdź, czy to faktyczny koniec.",
    missingPoints: "W sekwencji występują niewiarygodne punkty lub przerwy. Sprawdź granice.",
    reviewRequired: "Granice są hipotezą z punktów, nie rozpoznaniem techniki. Sprawdź i potwierdź.",
    sequenceApplied: "Przycięcie zatwierdzone dla tej lekcji; oryginalne nagrania zachowane. Wyeksportuj JSON, aby zachować wynik.",
    sequenceError: "Niepoprawny zakres lub niewystarczające punkty. Sprawdź granice i podgląd.",
    sequenceScrub: "Przejrzyj całe nagranie przed przycięciem",
    partialMarker: "Nie wszystkie pliki kamer zawierają znacznik. Użyto zgodnego znacznika z pozostałych plików; sprawdź czas.",
    beginner: "Łatwy — kształt pozy, mniejsza waga głębi",
    matchingHelp: "Drobne drgania do 0,3 s nie zerują postępu, ale nie liczą się do wymaganych 0,9 s. Tryb łatwy nie ocenia dokładnej głębi ani techniki.",
    diagnostics: "Dopasowane kończyny", holdLabel: "Zebrany czas dopasowania", meanError: "Średnia różnica",
    editError: "Niepoprawne granice: wybierz ciągły fragment z widoczną sylwetką, minimum 0,3 s.",
    sources: "Trener z nagrań", approximate: "Przybliżone połączenie kamer; nie jest to skalibrowany model 3D."
  },
  en: {
    title: "Poomsae coach — prototype", playback: "Recording playback", capture: "Capture",
    avatarView: "Coach view", fixedRig: "GLB avatar — fixed bones", rawPoints: "Original landmarks",
    rigHelp: "The model has fixed proportions; your recording drives bone rotations. This is not synthetic demo motion or calibrated 3D. Camera direction errors may remain.",
    rigLoading: "Loading GLB avatar…", rigError: "Could not start the GLB avatar. Check WebGL and internet or select original landmarks.",
    intro: "No speech. The coach demonstrates a segment, waits for your pose, then advances after a 0.9-second similar-pose hold. Follow as in a mirror.",
    limits: "Approximate pose comparison, not technique assessment. Body facing is removed: form direction, power, balance and the full movement are not assessed. Hidden points make the coach wait. Practice in clear space; never force a painful pose.",
    camera: "Enable selfie camera", stopCamera: "Stop camera", teacher: "Coach — your recording", student: "Student — mirrored camera",
    start: "Show step", pause: "Pause", repeat: "Repeat slowly", skip: "Skip step", step: "Step",
    tolerance: "Pose tolerance", strict: "Strict (20°)", normal: "Normal (30°)", easy: "Relaxed (45°)",
    options: "Visual corrections — choose", colors: "Limb colors", text: "Text hints", overlay: "Target pose on camera",
    slow: "Offer slow repeat after 6 s", edit: "Review and edit automatic segments",
    editHelp: "Boundaries use landmark pauses, not technique names. Segments without a detected stop say “review”. Times are original-session seconds. Editing pauses the lesson. Edits reset on reload or changing recordings.",
    from: "From", to: "To / target pose", apply: "Save step boundaries", split: "Split at midpoint",
    import: "Change coach recordings", importHelp: "Choose 1–3 pose-landmarks files from the same session. Multiple cameras are approximately fused. Student images and points are neither saved nor uploaded.",
    ready: "Ready. Enable the camera and press “Show step”.", show: "Coach demonstrating — watch.",
    wait: "Your turn. Copy the pose and hold for 0.9 seconds.", paused: "Lesson paused. “Show step” restarts the current segment.",
    done: "Lesson complete. Select a step to repeat.", missing: "Show your whole body, hands and feet. The coach waits without reliable points.",
    noCamera: "Enable the camera for interactive pose matching.", loading: "Loading model and camera…",
    cameraError: "Tracking could not start. Check camera permission, HTTPS trust and internet connection.",
    loadError: "Could not load coach. Choose valid recordings from one session.", review: "review",
    leftArm: "Student's left arm: match upper-arm and forearm directions to the coach.",
    rightArm: "Student's right arm: match upper-arm and forearm directions to the coach.",
    leftLeg: "Student's left leg: match thigh and shin directions to the coach.",
    rightLeg: "Student's right leg: match thigh and shin directions to the coach.",
    matched: "Similar pose — hold.", offerSlow: "You can press “Repeat slowly”.",
    raise: "Move the highlighted point higher.", lower: "Move the highlighted point lower.",
    side: "Move the highlighted point sideways toward the coach's target.", depth: "Check the limb's forward/back position; camera depth is approximate.",
    storageError: "The language preference could not be read or saved.",
    sequenceTitle: "Trim sequence: claps → junbi → poomsae → junbi",
    sequenceHelp: "Analysis proposes boundaries for basic junbi. Preview them: claps and unrelated material are excluded only after your confirmation. Originals stay untouched. Opening junbi and the closing return are retained.",
    previewFrom: "Preview start", previewTo: "Preview end", confirmSequence: "Confirm coach trim",
    resetSequence: "Restore full recording", exportSequence: "Export trimmed points JSON",
    noClap: "No saved clap marker — old point recordings contain no audio. You can set boundaries manually.",
    clapOutside: "Clap marker is outside the visible point timeline.",
    noOpening: "No stable opening junbi found after the claps. Set boundaries manually.",
    noRelease: "No clear release from clapping found. Select the start manually.",
    noClosing: "No stable closing junbi found after the performance. The end is not automatically cut.",
    multipleClosing: "Several possible junbi returns. The last is proposed; check that it is the true ending.",
    missingPoints: "The sequence has unreliable points or gaps. Review the boundaries.",
    reviewRequired: "Boundaries are landmark-based hypotheses, not technique recognition. Review and confirm.",
    sequenceApplied: "Trim confirmed for this lesson; originals preserved. Export JSON to retain the result.",
    sequenceError: "Invalid interval or insufficient points. Check boundaries and preview.",
    sequenceScrub: "Review the full recording before trimming",
    partialMarker: "Some camera files lack the marker. The agreeing marker from the other files is used; review its time.",
    beginner: "Easy — pose shape, reduced depth weight",
    matchingHelp: "Tracking glitches up to 0.3 s preserve progress but do not count toward the required 0.9 s. Easy mode does not assess exact depth or technique.",
    diagnostics: "Matching limbs", holdLabel: "Accumulated matching time", meanError: "Mean difference",
    editError: "Invalid boundaries: choose a continuous visible-body segment, at least 0.3 seconds.",
    sources: "Coach recordings", approximate: "Approximate camera fusion; not calibrated 3D."
  },
  ko: {
    title: "품새 코치 — 프로토타입", playback: "기록 재생", capture: "기록",
    avatarView: "코치 보기", fixedRig: "GLB 아바타 — 고정 뼈", rawPoints: "원래 점",
    rigHelp: "모델 비율은 고정되며 내 기록으로 뼈를 회전합니다. 합성 시범 동작이나 보정된 3D가 아닙니다. 카메라 방향 오류는 남을 수 있습니다.",
    rigLoading: "GLB 아바타 로딩…", rigError: "GLB 아바타를 시작하지 못했습니다. WebGL과 인터넷을 확인하거나 원래 점을 선택하세요.",
    intro: "음성 없이 코치가 구간을 보여주고 학생을 기다립니다. 비슷한 자세를 0.9초 유지하면 진행합니다. 거울처럼 따라 하세요.",
    limits: "대략적인 자세 비교이며 기술 평가가 아닙니다. 몸 방향을 제거하므로 품새 방향, 힘, 균형과 전체 동작은 평가하지 않습니다. 점이 가려지면 기다립니다. 안전한 공간에서 연습하고 통증이 있는 자세는 강요하지 마세요.",
    camera: "셀카 카메라 켜기", stopCamera: "카메라 끄기", teacher: "코치 — 내 기록", student: "학생 — 거울 카메라",
    start: "단계 보기", pause: "일시정지", repeat: "천천히 반복", skip: "단계 건너뛰기", step: "단계",
    tolerance: "자세 허용 오차", strict: "엄격 (20°)", normal: "보통 (30°)", easy: "완화 (45°)",
    options: "시각 교정 선택", colors: "팔다리 색상", text: "텍스트 안내", overlay: "카메라 위 목표 자세", slow: "6초 후 느린 반복 제안",
    edit: "자동 구간 검토 및 편집", editHelp: "기술 이름이 아닌 점의 정지로 구간을 나눕니다. 정지가 없으면 검토로 표시합니다. 시간은 원래 세션의 초입니다. 편집하면 일시정지됩니다. 새로고침하거나 기록을 바꾸면 편집이 초기화됩니다.",
    from: "시작", to: "끝 / 목표 자세", apply: "구간 저장", split: "중간에서 나누기",
    import: "코치 기록 변경", importHelp: "같은 세션의 pose-landmarks 파일 1–3개를 선택하세요. 여러 카메라는 대략적으로 융합됩니다. 학생 영상과 점은 저장하거나 업로드하지 않습니다.",
    ready: "준비되었습니다. 카메라를 켜고 단계 보기를 누르세요.", show: "코치 시범을 보세요.", wait: "학생 차례입니다. 자세를 따라 하고 0.9초 유지하세요.",
    paused: "일시정지되었습니다. 단계 보기로 현재 구간을 다시 시작합니다.", done: "수업 완료. 반복할 단계를 선택하세요.",
    missing: "손과 발을 포함한 전신을 보여주세요. 신뢰할 수 있는 점이 없으면 기다립니다.", noCamera: "자세 비교를 위해 카메라를 켜세요.",
    loading: "모델과 카메라를 불러오는 중…", cameraError: "추적을 시작하지 못했습니다. 카메라 권한, HTTPS 신뢰와 인터넷을 확인하세요.",
    loadError: "코치를 불러오지 못했습니다. 같은 세션의 유효한 기록을 선택하세요.", review: "검토",
    leftArm: "학생 왼팔: 위팔과 아래팔 방향을 코치에 맞추세요.", rightArm: "학생 오른팔: 위팔과 아래팔 방향을 코치에 맞추세요.",
    leftLeg: "학생 왼다리: 허벅지와 종아리 방향을 코치에 맞추세요.", rightLeg: "학생 오른다리: 허벅지와 종아리 방향을 코치에 맞추세요.",
    matched: "비슷한 자세입니다. 유지하세요.", offerSlow: "천천히 반복을 누를 수 있습니다.",
    raise: "강조된 점을 더 높이 이동하세요.", lower: "강조된 점을 더 낮게 이동하세요.",
    side: "강조된 점을 코치 목표 방향으로 옆으로 이동하세요.", depth: "팔다리 앞뒤 위치를 확인하세요. 카메라 깊이 추정은 부정확할 수 있습니다.",
    storageError: "언어 설정을 읽거나 저장하지 못했습니다.",
    sequenceTitle: "구간 편집: 박수 → 준비 → 품새 → 준비",
    sequenceHelp: "기본 준비 자세의 경계를 제안합니다. 미리 확인하고 승인한 후에만 박수와 관련 없는 구간을 제외합니다. 원본과 시작 준비 및 마무리 복귀는 유지합니다.",
    previewFrom: "시작 미리보기", previewTo: "끝 미리보기", confirmSequence: "코치 구간 승인",
    resetSequence: "전체 기록 복원", exportSequence: "편집된 점 JSON 내보내기",
    noClap: "저장된 박수 표시가 없습니다. 기존 점 기록에는 소리가 없으므로 직접 경계를 설정하세요.",
    clapOutside: "박수 표시가 보이는 점 시간 범위 밖에 있습니다.",
    noOpening: "박수 후 안정된 시작 준비를 찾지 못했습니다. 경계를 직접 설정하세요.",
    noRelease: "박수가 끝나는 지점을 찾지 못했습니다. 시작을 직접 선택하세요.",
    noClosing: "수행 후 안정된 마무리 준비를 찾지 못했습니다. 끝을 자동으로 자르지 않습니다.",
    multipleClosing: "준비 복귀 후보가 여러 개입니다. 마지막 후보가 실제 끝인지 확인하세요.",
    missingPoints: "구간에 불확실한 점이나 공백이 있습니다. 경계를 확인하세요.",
    reviewRequired: "점 기반 추정이며 기술 인식이 아닙니다. 검토하고 승인하세요.",
    sequenceApplied: "수업 구간을 승인했습니다. 원본은 유지됩니다. 결과를 저장하려면 JSON을 내보내세요.",
    sequenceError: "잘못된 구간이거나 점이 부족합니다. 경계와 미리보기를 확인하세요.",
    sequenceScrub: "편집 전 전체 기록 검토",
    partialMarker: "일부 카메라 파일에 표시가 없습니다. 나머지 파일의 일치하는 표시를 사용합니다. 시간을 확인하세요.",
    beginner: "쉬움 — 자세 모양, 깊이 비중 감소",
    matchingHelp: "0.3초 이내 추적 오류는 진행을 유지하지만 필요한 0.9초에 포함되지 않습니다. 쉬움 모드는 정확한 깊이나 기술을 평가하지 않습니다.",
    diagnostics: "일치하는 팔다리", holdLabel: "누적 일치 시간", meanError: "평균 차이",
    editError: "잘못된 구간입니다. 전신이 보이는 연속 구간을 0.3초 이상 선택하세요.",
    sources: "코치 기록", approximate: "대략적인 카메라 융합이며 보정된 3D가 아닙니다."
  }
};
let language = "pl", lesson = null, model = null, stream = null, busy = false;
let storageFailed = false;
let rig = null, rigEngine = null, rigScene = null, rigState = "rigLoading";
async function loadTeacherRig() {
  try {
    if (!globalThis.BABYLON || !globalThis.KickitAvatarDemo || !globalThis.KickitRigged)
      throw new Error("Rig dependencies unavailable.");
    rigEngine = new BABYLON.Engine($("teacherRig"), true);
    rigScene = new BABYLON.Scene(rigEngine);
    rigScene.useRightHandedSystem = true;
    rigScene.clearColor = BABYLON.Color4.FromHexString("#1b2937ff");
    new BABYLON.ArcRotateCamera("coach", Math.PI / 2, Math.PI / 2, 3.5, new BABYLON.Vector3(0, .95, 0), rigScene);
    new BABYLON.HemisphericLight("coachLight", new BABYLON.Vector3(0, 1, 1), rigScene);
    const avatar = new KickitRigged.Avatar(rigScene);
    const bytes = Uint8Array.from(atob(KickitAvatarDemo.glb), c => c.charCodeAt(0));
    await avatar.load(new File([bytes], "coach.glb", { type: "model/gltf-binary" }));
    rig = avatar;
    rigState = "";
  } catch (failure) {
    console.error("Coach rig:", failure);
    rigState = "rigError";
    rigEngine?.dispose(); rigEngine = null; rigScene = null;
  }
  render(performance.now());
}
try {
  const saved = localStorage.getItem("kickit-language");
  if (saved && translations[saved]) language = saved;
} catch (failure) {
  console.warn("Could not read language preference.", failure); storageFailed = true;
}
$("language").value = language;
let lastVideoTime = -1, lastDetection = 0, observation = null, comparison = null, waitSince = null, message = null;
let sourceNames = [];
let originalRecording = null, sequenceProposal = null, sequenceApplied = false, preview = null;
const t = key => translations[language][key];
function renderLanguage() {
  document.documentElement.lang = language;
  document.title = `KickIt — ${t("title")}`;
  $("preferenceStatus").textContent = storageFailed ? t("storageError") : "";
  document.querySelectorAll("[data-text]").forEach(element => { element.textContent = t(element.dataset.text); });
  renderSteps(); renderSource(); renderSequence();
}
function renderSource() {
  $("source").textContent = `${t("sources")}: ${sourceNames.join(", ")}. ${lesson?.recording.fusion ? t("approximate") : ""}`;
}
function renderSteps() {
  $("step").replaceChildren();
  lesson?.segments.forEach((segment, index) => {
    const option = document.createElement("option");
    option.value = index;
    option.textContent = `${index + 1}: ${segment.start.toFixed(1)}–${segment.end.toFixed(1)} s${segment.automaticStop ? "" : ` (${t("review")})`}`;
    $("step").append(option);
  });
  if (lesson) {
    $("step").value = lesson.index;
    $("from").value = lesson.segments[lesson.index].start.toFixed(2);
    $("to").value = lesson.segments[lesson.index].end.toFixed(2);
  }
}
function resetFeedback() { observation = comparison = null; waitSince = null; message = null; }
function install(recording, names, original = recording) {
  const next = new core.Lesson(recording);
  const proposal = core.analyzeSequence(original);
  lesson = next; sourceNames = names; originalRecording = original;
  sequenceProposal = proposal; sequenceApplied = recording.sequenceTrim?.confirmed === true; preview = null;
  const start = sequenceApplied ? recording.sequenceTrim.startTimeSeconds : proposal.start;
  const end = sequenceApplied ? recording.sequenceTrim.endTimeSeconds : proposal.end;
  $("sequenceFrom").value = start === null ? "" : start.toFixed(2);
  $("sequenceTo").value = end === null ? "" : end.toFixed(2);
  $("sequenceReview").open = KickitMotion.sequenceEvents(recording).length > 0;
  $("sequenceSeek").min = original.frames[0].timeSeconds;
  $("sequenceSeek").max = original.frames.at(-1).timeSeconds;
  $("sequenceSeek").value = recording.frames[0].timeSeconds;
  resetFeedback(); renderSteps(); renderSource(); renderSequence();
}
function renderSequence() {
  $("sequenceStatus").textContent = sequenceApplied ? t("sequenceApplied") :
    sequenceProposal?.warnings.map(t).join(" ") || "";
  for (const id of ["previewFrom", "previewTo", "applySequence", "resetSequence", "sequenceSeek"])
    $(id).disabled = !originalRecording || busy;
  $("exportSequence").disabled = !sequenceApplied || busy;
  $("sequenceTime").textContent = `${Number($("sequenceSeek").value).toFixed(2)} s`;
}
function error(key, detail) {
  console.error(t(key), detail);
  message = key;
}

// The instructor is an articulated landmark avatar, not the synthetic GLB demo.
function drawAvatar(context, points, map, comparisonResult, target = false) {
  if (!points) return;
  for (const [a, b] of core.edges) {
    const limb = core.limbs.find(item => item.edges.some(edge => edge[0] === a && edge[1] === b));
    const mismatch = limb && comparisonResult?.errors.find(item => item.key === limb.key)?.degrees > Number($("tolerance").value);
    context.strokeStyle = target ? "#ffd37a" : $("colors").checked && mismatch ? "#ff6b78" : "#63dfbf";
    context.lineWidth = target ? 4 : 10;
    const from = map(points[a]), to = map(points[b]);
    context.beginPath(); context.moveTo(from.x, from.y); context.lineTo(to.x, to.y); context.stroke();
  }
  context.fillStyle = target ? "#ffd37a" : "#eef3f8";
  for (const i of core.joints) {
    const p = map(points[i]);
    context.beginPath(); context.arc(p.x, p.y, target ? 4 : 7, 0, Math.PI * 2); context.fill();
  }
  if (!target) {
    const a = map(points[11]), b = map(points[12]);
    context.beginPath(); context.arc((a.x + b.x) / 2, (a.y + b.y) / 2 - 30, 18, 0, Math.PI * 2); context.fill();
  }
}
function render(now) {
  const teacher = $("teacher"), student = $("student");
  const tc = teacher.getContext("2d"), sc = student.getContext("2d");
  tc.clearRect(0, 0, teacher.width, teacher.height); sc.clearRect(0, 0, student.width, student.height);
  const useRig = $("avatarView").value === "rig";
  teacher.hidden = useRig;
  $("teacherRig").hidden = !useRig;
  $("rigStatus").textContent = useRig && rigState ? translations[language][rigState] : "";
  if (lesson) {
    const before = lesson.index;
    lesson.tick(now);
    if (before !== lesson.index) renderSteps();
    const pose = preview === null ? core.sample(lesson.recording, lesson.position) : core.sample(originalRecording, preview);
    if (useRig && rig) {
      try { rig.renderPose(pose); }
      catch (failure) {
        console.error("Coach retargeting:", failure);
        rig.setVisible(false); rig = null; rigState = "rigError";
      }
    } else if (!useRig) drawAvatar(tc, pose, p => ({ x: 320 - p.x * 90, y: 210 + p.y * 90 }), null);
    if (lesson.state === "wait" && waitSince === null) waitSince = now;
    if (lesson.state !== "wait") waitSince = null;
    if (observation && now - lastDetection <= 250) {
      // Red/green limb names are mapped back to the student's anatomical sides.
      const imageComparison = comparison && { ...comparison, errors: comparison.errors.map(item => ({
        ...item, key: item.key.startsWith("left") ? item.key.replace("left", "right") : item.key.replace("right", "left")
      })) };
      const map = p => ({ x: (1 - p.x) * student.width, y: p.y * student.height });
      const validImage = core.canonical(observation, false, Number($("tolerance").value) === 60 ? .35 : .5);
      if (validImage) drawAvatar(sc, observation.landmarks, map, lesson.state === "wait" ? imageComparison : null);
      if ($("overlay").checked && lesson.state === "wait" && validImage) {
        const p = observation.landmarks;
        const cx = (p[23].x + p[24].x) / 2, cy = (p[23].y + p[24].y) / 2;
        const size = Math.hypot(((p[11].x + p[12].x) / 2 - cx) * student.width,
          ((p[11].y + p[12].y) / 2 - cy) * student.height);
        const target = core.sample(lesson.recording, lesson.segments[lesson.index].end);
        drawAvatar(sc, target, point => ({ x: (1 - cx) * student.width - point.x * size,
          y: cy * student.height + point.y * size }), null, true);
      }
    }
  }
  if (useRig && rigScene) rigScene.render();
  for (const id of ["start", "pause", "repeat", "skip", "step", "apply", "split"]) $(id).disabled = !lesson || busy;
  $("camera").disabled = busy || Boolean(stream);
  $("stopCamera").disabled = !stream || busy;
  $("files").disabled = busy;
  renderSequence();
  const hold = lesson?.state === "wait" && lesson.lastMatch !== null && now - lesson.lastMatch <= 300 ? lesson.holdMs || 0 : 0;
  $("hold").value = hold;
  $("matchDiagnostics").textContent = lesson?.state === "wait" ?
    `${t("diagnostics")}: ${now - lastDetection <= 250 && comparison?.visible ?
      comparison.errors.filter(item => item.degrees <= Number($("tolerance").value) &&
        (Number($("tolerance").value) !== 60 || item.worstDegrees <= 90)).length : "?"}/4 · ${t("holdLabel")}: ${(hold / 1000).toFixed(1)} / 0.9 s` : "";
  if (lesson?.state === "wait" && now - lastDetection <= 250 && comparison?.visible &&
      Number($("tolerance").value) === 60)
    $("matchDiagnostics").textContent += ` · ${t("meanError")}: ${comparison.average.toFixed(0)}° / 40°`;
  const state = lesson?.state || "loadError";
  const suffix = lesson ? ` ${lesson.index + 1}/${lesson.segments.length}` : "";
  $("status").textContent = t(message || state) + suffix;
  let hint = "";
  if (lesson?.state === "wait") {
    if (!stream) hint = t("noCamera");
    else if (now - lastDetection > 250 || !comparison?.visible) hint = t("missing");
    else if ($("text").checked) {
      const worst = comparison.errors.reduce((a, b) => a.degrees > b.degrees ? a : b);
      const studentKey = worst.key.startsWith("left") ? worst.key.replace("left", "right") : worst.key.replace("right", "left");
      hint = comparison.matched ? t("matched") : `${t(studentKey)} ${t(worst.hint)}`;
    }
    if ($("slow").checked && waitSince !== null && now - waitSince > 6000) hint += ` ${t("offerSlow")}`;
  }
  $("feedback").textContent = hint;
}
async function startCamera() {
  if (busy || stream) return;
  busy = true; message = "loading";
  try {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error("A trusted secure context with camera access is required.");
    if (!model) {
      const { FilesetResolver, PoseLandmarker } = await import("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/+esm");
      const fileset = await FilesetResolver.forVisionTasks("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm");
      const options = delegate => ({
        baseOptions: { modelAssetPath: "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task", delegate },
        runningMode: "VIDEO", numPoses: 1, minPoseDetectionConfidence: .5, minPosePresenceConfidence: .5, minTrackingConfidence: .5
      });
      try { model = await PoseLandmarker.createFromOptions(fileset, options("GPU")); }
      catch (failure) {
        console.warn("GPU tracking unavailable; trying CPU.", failure);
        model = await PoseLandmarker.createFromOptions(fileset, options("CPU"));
      }
    }
    stream = await navigator.mediaDevices.getUserMedia({ audio: false,
      video: { facingMode: { ideal: "user" }, width: { ideal: 1280 }, height: { ideal: 720 } } });
    $("video").srcObject = stream;
    await $("video").play();
    stream.getVideoTracks()[0].addEventListener("ended", () => {
      stopCamera(); error("cameraError", new Error("Camera track ended."));
    });
    lastVideoTime = -1; message = null;
  } catch (failure) { stopCamera(); error("cameraError", failure); }
  finally { busy = false; }
}
function stopCamera() {
  stream?.getTracks().forEach(track => track.stop());
  stream = null; $("video").srcObject = null;
  lesson?.pause(); resetFeedback();
}
function loop(now) {
  if (document.hidden) { lesson?.pause(); resetFeedback(); }
  if (stream && model && !document.hidden && $("video").readyState >= 2 &&
      $("video").currentTime !== lastVideoTime && now - lastDetection >= 65) {
    lastVideoTime = $("video").currentTime;
    try {
      const result = model.detectForVideo($("video"), now);
      lastDetection = now;
      observation = { landmarks: result.landmarks[0], worldLandmarks: result.worldLandmarks[0] };
      const before = lesson?.index;
      comparison = lesson?.observe(observation, now, Number($("tolerance").value)) || null;
      if (before !== lesson?.index) { resetFeedback(); renderSteps(); }
    } catch (failure) { stopCamera(); error("cameraError", failure); }
  }
  render(now); requestAnimationFrame(loop);
}
$("language").addEventListener("change", () => {
  language = $("language").value;
  try { localStorage.setItem("kickit-language", language); storageFailed = false; }
  catch (failure) { console.warn("Could not save language preference.", failure); storageFailed = true; }
  renderLanguage();
  render(performance.now());
});
$("camera").addEventListener("click", () => void startCamera());
$("stopCamera").addEventListener("click", stopCamera);
$("start").addEventListener("click", () => { preview = null; resetFeedback(); lesson.demonstrate(); });
$("repeat").addEventListener("click", () => { preview = null; resetFeedback(); lesson.demonstrate(.5); });
$("pause").addEventListener("click", () => { lesson.pause(); resetFeedback(); });
$("skip").addEventListener("click", () => { preview = null; resetFeedback(); lesson.next(); renderSteps(); });
$("step").addEventListener("change", () => {
  lesson.index = Number($("step").value); lesson.pause();
  lesson.position = lesson.segments[lesson.index].start; preview = null; resetFeedback(); renderSteps();
});
for (const [button, input] of [["previewFrom", "sequenceFrom"], ["previewTo", "sequenceTo"]]) {
  $(button).addEventListener("click", () => {
    const time = $(input).valueAsNumber;
    if (!Number.isFinite(time) || !core.sample(originalRecording, time)) {
      error("sequenceError", new Error("No visible pose at the preview time.")); return;
    }
    lesson.pause(); preview = time; resetFeedback();
    $("sequenceSeek").value = time;
  });
}
$("sequenceSeek").addEventListener("input", () => {
  lesson.pause(); preview = Number($("sequenceSeek").value); resetFeedback();
  if (!core.sample(originalRecording, preview)) message = "missingPoints";
});
$("applySequence").addEventListener("click", () => {
  try {
    const trimmed = core.trimSequence(originalRecording, $("sequenceFrom").valueAsNumber, $("sequenceTo").valueAsNumber);
    const next = new core.Lesson(trimmed);
    lesson = next; sequenceApplied = true; preview = null; resetFeedback(); renderSteps(); renderSequence();
  } catch (failure) { error("sequenceError", failure); }
});
$("resetSequence").addEventListener("click", () => {
  lesson = new core.Lesson(originalRecording); sequenceApplied = false; preview = null;
  resetFeedback(); renderSteps(); renderSequence();
});
$("exportSequence").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(lesson.recording)], { type: "application/json" });
  const url = URL.createObjectURL(blob), link = document.createElement("a");
  link.href = url; link.download = `pose-landmarks-trimmed-${new Date().toISOString().replace(/[-:.]/g, "")}.json`;
  link.click(); setTimeout(() => URL.revokeObjectURL(url), 60000);
});
$("tolerance").addEventListener("change", () => {
  if (lesson) { lesson.holdSince = null; lesson.holdMs = 0; lesson.lastMatch = null; lesson.previousMatched = false; }
  comparison = null;
});
$("apply").addEventListener("click", () => {
  try {
    const start = $("from").valueAsNumber, end = $("to").valueAsNumber;
    core.validateStep(lesson.recording, start, end);
    if (lesson.index > 0 && start < lesson.segments[lesson.index - 1].end - 1e-6 ||
        lesson.index + 1 < lesson.segments.length && end > lesson.segments[lesson.index + 1].start + 1e-6)
      throw new Error("Step boundaries cannot overlap neighbouring steps.");
    lesson.segments[lesson.index] = { start, end, automaticStop: false };
    lesson.pause(); lesson.position = start; resetFeedback(); renderSteps();
  } catch (failure) { error("editError", failure); }
});
$("split").addEventListener("click", () => {
  try {
    const segment = lesson.segments[lesson.index], middle = (segment.start + segment.end) / 2;
    core.validateStep(lesson.recording, segment.start, middle);
    core.validateStep(lesson.recording, middle, segment.end);
    lesson.segments.splice(lesson.index, 1, { start: segment.start, end: middle, automaticStop: false },
      { start: middle, end: segment.end, automaticStop: segment.automaticStop });
    lesson.pause(); lesson.position = segment.start; resetFeedback(); renderSteps();
  } catch (failure) { error("editError", failure); }
});
$("avatarView").addEventListener("change", () => { render(performance.now()); rigEngine?.resize(); });
window.addEventListener("resize", () => rigEngine?.resize());
$("files").addEventListener("change", async event => {
  const files = Array.from(event.target.files);
  if (!files.length) return;
  busy = true; lesson?.pause();
  try {
    if (files.length > 3 || files.some(file => file.size > KickitMotion.MAX_FILE_BYTES))
      throw new Error("Choose 1–3 files, each at most 50 MiB.");
    const recordings = await Promise.all(files.map(async file => JSON.parse(await file.text())));
    if (!recordings.every(data => KickitMotion.validate(data, { requireWorld: true }))) throw new Error("Invalid pose recording.");
    let reference = recordings[0];
    if (recordings.length > 1) {
      const fused = KickitFusion.fuseShared(recordings);
      if (!fused.frames) throw new Error(`Shared-camera fusion failed: ${fused.reason}`);
      reference = core.prepare(KickitFusion.sharedRecording(recordings, fused));
    }
    install(reference, files.map(file => file.name));
  } catch (failure) { error("loadError", failure); }
  finally { busy = false; }
});
document.addEventListener("visibilitychange", () => { if (document.hidden) { lesson?.pause(); resetFeedback(); } });
window.addEventListener("pagehide", () => { stopCamera(); model?.close(); });
try {
  if (!globalThis.KickitTrainerReference) throw new Error("The local reference bundle is unavailable.");
  install(KickitTrainerReference.recording, KickitTrainerReference.sources, KickitTrainerReference.originalRecording);
} catch (failure) { error("loadError", failure); }
renderLanguage();
render(performance.now());
requestAnimationFrame(loop);
loadTeacherRig();
