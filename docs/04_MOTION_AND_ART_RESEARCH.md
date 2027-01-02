# 04. 움직임과 원화 강조점 리서치

조사일 2026-12-31. 긴 유튜브 영상은 화면이 아니라 **자막 전문**을 읽었습니다. 4절의 숏츠는 화면을 영상마다 16장씩 뽑아서 봤습니다.
"초록"은 논문의 초록이나 검색 요약만 확인했다는 뜻입니다.

## 1. 움직임: 엔진에 반영한 것

| 근거 | 엔진 |
|---|---|
| 팔다리가 동시에 움직이면 로봇처럼 보인다. 팔은 다리보다 2~3프레임 늦고, 머리도 몸보다 늦다 ([Motion Design School](https://www.youtube.com/watch?v=11CFCzoF0Uk)). 팔뚝과 손은 위팔을 뒤따른다 ([Kuzillon](https://www.youtube.com/watch?v=40ybh6YWsCg)) | 팔을 주기의 6%(24프레임 중 약 1.5프레임) 늦추고 팔뚝은 더 늦춤 |
| 위아래 움직임이 거의 안 보이면 무게가 없어 보인다 (Motion Design School) | 골반 높낮이 폭을 걷기에서 키의 최소 2%, 뛰기에서 최소 2.6%로 둠(기분이 '보통'일 때). 다리가 짧아 더 키우면 주저앉음 |
| 디딘 발은 일정한 속도로 뒤로 간다. 발목을 굴리지 않으면 발이 바닥을 뚫는다 (같은 영상) | 이미 반영됨: 미끄러짐 0px, 뒤꿈치로 디디고 발끝으로 뗌 |
| 접지 → 내려감 → 지나침 → 올라감, 좌우 합쳐 8장 ([Dan Root](https://www.youtube.com/watch?v=GKe4jc25Dj8)) | 스프라이트로 구울 때 8프레임 |
| 네 발 걸음: 뒷발 다음에 **같은 쪽** 앞발이 닿고, 25% 간격이면 네 발이 고르게 닿는다 ([Renous 외 2004](https://comptes-rendus.academie-sciences.fr/biologies/articles/10.1016/j.crvi.2003.11.005/), 초록) | 앞발 순서가 반대였던 오류를 고침 |
| 신난 걸음: 큰 보폭, 통통 튐, 팔을 크게 흔듦. 화난 걸음: 큰 보폭에 더 빠름. 슬픈 걸음: 느리고 짧고 구부정하고 팔이 덜 움직임 ([Halovic & Kroos 2018](https://researchers.westernsydney.edu.au/en/publications/not-all-is-noticed-kinematic-cues-of-emotion-specific-gait/), 초록) | `mood`: calm, happy, sad, angry. **방향만 연구를 따랐고 크기는 임의 값** |

### 걷기·뛰기를 사람 동작과 비교 (두 발)

"여전히 어색하다"는 지적을 받고, 우리 화면을 8장씩 뽑아 머이브리지의 연속 사진(*The Human Figure in Motion*, [저작권 만료 스캔본](https://commons.wikimedia.org/wiki/File:The_human_figure_in_motion.djvu), 걷기 연작 1·2, 뛰기 연작 10)과 나란히 비교했습니다. 아래는 고양이 소녀의 값(도)입니다.

| | 사람 | 고치기 전 | 고친 후 |
|---|---|---|---|
| 걷기: 발이 닿을 때 무릎 | 약 5 ([Physiopedia](https://www.physio-pedia.com/The_Gait_Cycle), 검색 요약) | 51 | 17 |
| 걷기: 공중에서 무릎 최대 | 약 60 | 78 | 69 |
| 걷기: 허벅지 범위(수직 기준, 뒤가 -) | 고관절 기준 -10~30 | 6~41 | -15~40 |
| 뛰기: 허벅지 최대 | 사진에서 약 45~50 | 135 | 57 |
| 뛰기: 허벅지가 뒤로 | 사진에서 뚜렷함 | 가지 않음(16) | -30 |

- **원인:** 발의 경로만 정하고 무릎은 계산 결과에 맡겼습니다. 그래서 걷기는 엉거주춤했고 뛰기는 제자리 무릎 들기가 됐습니다. 이제 허벅지·무릎 각도 곡선에서 출발하고, 디딘 발만 바닥에 고정합니다.
- **신발:** 신발이 높거나 길면 뒤꿈치를 들 때 발목이 앞으로 쏠립니다. 보폭과 뒤꿈치를 드는 시점을 캐릭터마다 계산합니다.
- **팔:** 3/4 시점에서 두 팔을 똑같이 흔들면 벌어졌다 모이는 것처럼 보입니다. 그래서 두 팔을 따로 3D 인물에서 재서 씁니다([문서 05](./05_BODY_PART_GUIDE.md)). 보는 사람 쪽으로 오는 팔은 짧게 그립니다([정면 걷기 강좌](https://design.tutsplus.com/tutorials/animation-for-beginners-how-to-animate-a-character-walking-from-the-front-view--cms-25975)). 사람의 어깨 움직임 폭은 [약 20~25도](https://koreascience.kr/article/JAKO202326857029300.pdf)(검색 요약)인데 이전 값은 48도였습니다.
- **뛰기의 핵심 자세:** 접지 → 눌림(가장 낮음) → 밀기 → 정점(가장 높음) ([AnimSchool](https://blog.animschool.edu/2024/04/10/the-key-poses-of-a-run-cycle/)). 골반이 먼저, 어깨는 반대로, 머리는 충격보다 조금 늦게 ([Game Developer](https://gamedeveloper.com/art/animating-the-run-cycle)).
- **Mixamo와 비교:** [Mixamo](https://www.mixamo.com/)의 기본 Walking(32프레임)과 Running(20프레임)을 우리와 비슷한 3/4 시점으로 돌려 눈으로 비교했습니다. 다리를 고친 뒤에도 남은 차이는 셋이었습니다. ① 몸통: Mixamo는 어깨가 골반과 반대로 도는데 우리는 앞면 그림이 그대로였습니다. 이제 가슴이 원통처럼 좌우로 돌고 골반은 반대로 조금 돕니다. ② 보폭과 뒷다리: 더 넓게 벌리고, 뛸 때 뒤꿈치를 높이 찹니다. ③ 뛰기의 앞 기울기: 9도에서 14도로 늘렸습니다. 수치는 화면을 보고 맞춘 값이며 Mixamo 파일은 내려받거나 쓰지 않았습니다.
- **그 뒤:** 각도 곡선 전체를 담은 공개 측정 데이터를 찾아 곡선을 바꿨습니다. 측정값, 바뀐 수치, 남은 한계는 [문서 05](./05_BODY_PART_GUIDE.md)에 있습니다. 위 표의 "고친 후"는 그 전 값입니다.

## 2. 움직임: 설계 판단을 뒷받침한 것

- **적은 포즈 + 코드 보간**: Overgrowth는 핵심 포즈 13개와 곡선·스프링·2본 IK로 이동 동작을 만들었습니다. 직선 보간은 기계처럼 보입니다. 조작 반응이 먼저이고 애니메이션은 그 위에 얹습니다. ([David Rosen, GDC 2014](https://www.youtube.com/watch?v=LNidsMesxSE))
- **보간하지 않는 편이 더 2D답다**: Guilty Gear Xrd는 포즈 사이를 보간하지 않습니다. 머리카락에도 물리 시뮬레이션을 쓰지 않고, 포즈마다 모양을 조금씩 일그러뜨립니다. 배경과 카메라는 부드럽게 움직입니다. ([Motomura, GDC 2015](https://www.youtube.com/watch?v=yhGjCzxJV3E)) → 스튜디오의 12·8 FPS 모드가 여기에 해당합니다.
- **타이밍을 먼저 확정**: Dead Cells는 키 포즈만으로 타이밍을 잡은 뒤에 보간 프레임을 더합니다. ([Vasseur](https://www.gamedeveloper.com/production/art-design-deep-dive-using-a-3d-pipeline-for-2d-animation-in-i-dead-cells-i-))
- **그럴듯함이 정확함보다 중요**: Rain World는 단순한 뼈대 계산 위에 겉모습을 얹습니다. 다만 발표자는 사람이나 말처럼 익숙한 생물은 어색함이 바로 드러난다고 말합니다. ([GDC](https://www.youtube.com/watch?v=sVntwsrjNe4)) → 두 발 캐릭터의 걸음을 가장 엄격하게 봅니다.

## 3. 원화에서 강조할 곳

| 부위 | 어떻게 | 근거 |
|---|---|---|
| **전체 윤곽** | 검게 칠해도 누구인지 알아볼 수 있게. 뿔·꼬리·날개·머리 모양이 겹치지 않게 | [Valve TF2, GDC 2008](https://cdn.fastly.steamstatic.com/apps/valve/2008/GDC2008_StylizationWithAPurpose_TF2.pdf) |
| **얼굴** | 가장 깨끗하게. 그림자는 의도한 곳에만 | 정지한 인물 그림에서 시선은 얼굴로 간다 ([연구](https://pmc.ncbi.nlm.nih.gov/articles/PMC4620395), 초록). Xrd는 얼굴의 음영을 손으로 따로 다듬음 |
| **가슴·상체** | 명암 대비를 가장 강하게. 배지나 목걸이를 두기 좋은 자리 | TF2: 가슴 높이에서 대비가 가장 강함 |
| **손과 든 물건** | 손이 무언가를 하고 있으면 또렷하게 | 상호작용하는 손에 시선이 더 빨리, 자주 간다 ([Niimi 2020](https://pubmed.ncbi.nlm.nih.gov/31728927/), 초록) |
| **다리·발** | 더 어둡고 단순하게 | TF2: 어두운 발에서 밝은 가슴으로 이어지는 명암 |
| **쉬는 곳** | 종아리와 팔은 비워 둠. 모든 곳이 자세하면 잡음이 됨 | [Riot 아티스트 인터뷰](https://80.lv/articles/character-design-shape-language-and-readability/) |

**포즈:** 골반을 기울이고, 상체는 반대로, 머리는 어깨와 반대로 기울입니다([Proko](https://www.proko.com/course-lesson/soul-sketching-and-how-to-draw-with-more-energy)). 이것은 **보여 주는 원화**의 규칙입니다. 리깅용 기준 그림은 반대로 곧게 서 있어야 합니다. 그래서 원화와 리깅용 그림을 따로 둡니다.

## 4. 도트: 숏츠에서 얻은 것

가장 참고할 채널은 [Ransuz Studio](https://www.youtube.com/channel/UC7ZTIh5mHr9AfTtnxYF9n5Q)입니다. 픽셀 캐릭터를 뼈대로 움직이는 RPG(ProjectNF)의 개발기입니다.

| 영상 | 내용 | 우리 스튜디오 |
|---|---|---|
| [외곽선 자동 조정, 의상 변형](https://www.youtube.com/shorts/TXugqLt2WuE) | 외곽선을 바로 안쪽 픽셀보다 짙은 색으로 칠함. 옷은 가로 한 줄씩 폭을 조정 | **외곽선 반영:** 테두리를 덧붙이지 않고 가장자리 픽셀을 다시 칠해서 크기가 그대로임 |
| [뼈대로 움직이는 픽셀 캐릭터](https://www.youtube.com/shorts/hw0k2uyJ428) | 옷 속의 다리까지 온전히 그린 파츠를 조립하고 뼈대에 연결 | 같은 방식 |
| [휘어지는 낚싯대](https://www.youtube.com/shorts/UVy2ouXERSE) | 끝으로 갈수록 더 많이 휨. 휜 뒤에 도트의 위치와 색을 다시 계산 | 같은 방식 (꼬리·머리카락 체인, 자세를 잡은 뒤 도트로 변환) |
| [모자에 맞춘 머리카락](https://www.youtube.com/shorts/EpqpIKLxOe0) | 윗머리는 모자 안으로 좁히고 아랫머리는 챙을 따라 한 줄씩 옮김 | **모자 반영** (아래) |
| [빛과 그림자](https://www.youtube.com/shorts/bgS5Vkgovnc) | 픽셀마다 표면 방향(노멀맵)을 기록하고 광원에 따라 밝기를 계산 | 후보: 조명 |
| [픽셀로 눈 그리기](https://www.youtube.com/shorts/gkG__6V_L-I), [10초 눈 그리기](https://www.youtube.com/shorts/RmI_57wcgH4) | 눈은 짙은 속눈썹 선, 흰자, 눈동자 몇 칸. 픽셀은 돌리면 쉽게 깨짐 | **대표색 변환 반영** (아래) |
| [움직임은 squash & stretch](https://www.youtube.com/shorts/aAVDlJTRglg) | 키 포즈 → 중간 프레임 → 과장 순서로 작업 | **탄력 반영** (아래) |
| [Live2D 치마](https://www.youtube.com/shorts/9U34HnEtRwY) | 치마를 주름별로 잘게 나눠야 자연스럽게 움직임 | 치마 캐릭터의 파츠를 나눌 때 참고 |

**대표색 변환:** 도트 한 칸의 색을 평균으로 정하면 눈과 가는 선이 뭉개집니다. 칸 안에서 가장 넓은 색 하나를 고르도록 바꿨더니 96px에서도 눈매와 눈동자가 보입니다.
트리케라톱스 소년의 8프레임 대기에서 프레임마다 바뀌는 픽셀이 21.7%에서 14.5%로 줄었습니다(96px). 뛰기에서 색이 왔다 갔다 하는 픽셀은 7.6%에서 8.5%로 조금 늘었습니다.

**탄력(squash & stretch):** 골반이 내려가면 상체가 눌리고 공중에서는 늘어납니다. 크기는 골반이 튀는 폭에 비례합니다.
눌린 만큼 옆으로 넓어지고, 골반 아래는 움직이지 않아 디딘 발이 미끄러지지 않습니다. 머리는 절반만 적용해 얼굴을 지킵니다. 다리가 없는 캐릭터는 온몸에 적용합니다. 비율은 임의 값이고, 스튜디오의 `탄력` 슬라이더로 0~200%까지 조절합니다.

**모자와 의상(`studio/rig/wardrobe.js`):** 모자의 아래 윤곽보다 위에 있는 머리카락은 모자 폭 안으로 눌러 넣고, 그 아래로 내려오면서 원래 폭으로 돌아갑니다. 얼굴이 있는 가운데는 움직이지 않습니다.
의상은 같은 체형의 다른 캐릭터에게서 몸통·팔·다리 파츠를 빌려 옵니다. 뼈 길이와 몸 폭에 맞춰 옮기고, 신발은 원래 바닥 높이에 맞춥니다. 손과 맨다리도 함께 바뀌므로 피부색이 다르면 티가 납니다.

**쓰지 않은 것:** 팔레트에서 얼굴 색을 4배로 우대해도 눈은 나아지지 않았습니다. 원인은 색의 수가 아니라 평균 계산이었습니다.

## 5. 다음 후보

- 광원에 따른 명암. 4절의 Ransuz Studio 영상 참고.
- 심박 스트레스가 오르면 `mood`가 자동으로 바뀌게 연결.

## 6. 찾지 못한 것

- 2~3등신 캐릭터의 걷기 타이밍과 과장 정도를 다룬 근거
- 감정별 관절 각도의 구체적인 수치 (논문 원문이 막혀 있음)
- Dota 2 캐릭터 아트 가이드 원문
