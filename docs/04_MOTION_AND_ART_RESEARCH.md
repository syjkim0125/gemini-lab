# 04. 움직임과 원화 강조점 리서치

조사일 2026-12-31. 유튜브 영상은 화면이 아니라 **자막 전문**을 읽었습니다. 화면으로만 보여 준 내용은 빠져 있습니다.
"초록"은 논문의 초록이나 검색 요약만 확인했다는 뜻입니다.

## 1. 움직임: 엔진에 반영한 것

| 근거 | 엔진 |
|---|---|
| 팔다리가 동시에 움직이면 로봇처럼 보인다. 팔은 다리보다 2~3프레임 늦고, 머리도 몸보다 늦다 ([Motion Design School](https://www.youtube.com/watch?v=11CFCzoF0Uk)). 팔뚝과 손은 위팔을 뒤따른다 ([Kuzillon](https://www.youtube.com/watch?v=40ybh6YWsCg)) | 팔을 주기의 6%(24프레임 중 약 1.5프레임) 늦추고 팔뚝은 더 늦춤 |
| 위아래 움직임이 거의 안 보이면 무게가 없어 보인다 (Motion Design School) | 걷기의 골반 높낮이 폭을 키의 최소 2.2%로 올림(기분이 '보통'일 때). 시험 캐릭터는 이전에 1.0%였음 |
| 디딘 발은 일정한 속도로 뒤로 간다. 발목을 굴리지 않으면 발이 바닥을 뚫는다 (같은 영상) | 이미 반영됨: 미끄러짐 0px, 뒤꿈치로 디디고 발끝으로 뗌 |
| 접지 → 내려감 → 지나침 → 올라감, 좌우 합쳐 8장 ([Dan Root](https://www.youtube.com/watch?v=GKe4jc25Dj8)) | 스프라이트로 구울 때 8프레임 |
| 네 발 걸음: 뒷발 다음에 **같은 쪽** 앞발이 닿고, 25% 간격이면 네 발이 고르게 닿는다 ([Renous 외 2004](https://comptes-rendus.academie-sciences.fr/biologies/articles/10.1016/j.crvi.2003.11.005/), 초록) | 앞발 순서가 반대였던 오류를 고침 |
| 신난 걸음: 큰 보폭, 통통 튐, 팔을 크게 흔듦. 화난 걸음: 큰 보폭에 더 빠름. 슬픈 걸음: 느리고 짧고 구부정하고 팔이 덜 움직임 ([Halovic & Kroos 2018](https://researchers.westernsydney.edu.au/en/publications/not-all-is-noticed-kinematic-cues-of-emotion-specific-gait/), 초록) | `mood`: calm, happy, sad, angry. **방향만 연구를 따랐고 크기는 임의 값** |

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

## 4. 시험했지만 쓰지 않은 것

- **도트 팔레트에서 얼굴 색을 4배로 우대:** 96px에서 눈이 뭉개지는 문제가 나아지지 않았습니다. 색이 아니라 픽셀 수가 부족합니다. 얼굴이 중요한 장면은 128px 이상을 쓰거나 `pixelbanana`로 새로 그립니다.

## 5. 다음 후보

- 달리기 착지와 신난 걸음에 몸통 찌그러짐(squash & stretch) 추가. Xrd와 Overgrowth 모두 씁니다.
- 심박 스트레스가 오르면 `mood`가 자동으로 바뀌게 연결.

## 6. 찾지 못한 것

- 2~3등신 캐릭터의 걷기 타이밍과 과장 정도를 다룬 근거
- 감정별 관절 각도의 구체적인 수치 (논문 원문이 막혀 있음)
- Dota 2 캐릭터 아트 가이드 원문
