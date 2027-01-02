# 🧪 Gemini Lab — Game Design R&D & Pixel Rig Studio v6

10회 반복 학술·실무 리서치를 통해 정립한 **장르 불문 게임 재미 설계 아키텍처**와 **캐릭터 원화 → 도트 변환 → 2D 스켈레탈 리깅 통합 파이프라인(`Pixel Rig Studio v6`)** 레포지토리입니다.

## 📂 디렉터리 구조

```text
gemini-lab/
├── index.html                                         # GitHub Pages 메인 런처
├── README.md                                          # 프로젝트 개요 및 문서 색인
├── docs/
│   ├── 01_GAME_DESIGN_BIBLE.md                        # 실무용 5계층 재미 검증 체크리스트 요약본
│   ├── 02_PIXEL_ART_RIGGING_PIPELINE.md               # 실무용 등신대 비율·아모달·3트랙 픽셀 리깅 요약본
│   ├── 03_ART_TO_RIG_WORKFLOW.md                      # 원화 → 리깅 워크플로의 근거와 한계
│   ├── 04_MOTION_AND_ART_RESEARCH.md                  # 움직임·원화 강조점 리서치 (GDC 발표, 유튜브, 논문)
│   ├── 05_BODY_PART_GUIDE.md                          # 부위별 리깅·모션 지침, 측정값, 확인 기준
│   └── research/
│       ├── 01_game_design_deep_research_raw.md        # [리서치 원본 1] 장르 불문 게임 재미 설계 통합 가이드 (10회 반복)
│       └── 02_pixel_rigging_deep_research_raw.md      # [리서치 원본 2] 원화·도트 변환·2D 스켈레탈 리깅 통합 가이드 (10회 반복)
├── THIRD_PARTY.md                                    # 가져온 코드의 출처와 라이선스
└── studio/
    ├── pixel_rig_studio_v6.html                       # Pixel Rig Studio v6 (브라우저에서 바로 실행)
    ├── rig/engine.js                                  # 뼈대·메시·보행 엔진
    ├── rig/wardrobe.js                                # 모자·의상 입히기
    ├── characters/                                    # 캐릭터별 분석(character.json)과 그리기 요청문 (원화는 올리지 않음)
    ├── assets/
    │   ├── rigs/                                      # 스튜디오가 읽는 리그 번들 (원화가 들어 있어 올리지 않음)
    │   └── sprites/                                   # 픽셀 스프라이트 시트와 스튜디오용 번들
    └── tools/
        ├── rig_character.py                           # 원화 분석 → 리그 번들 조립·검사
        └── bundle_sprite.py                           # pixelbanana-anim 결과를 sprites/로 가져옴
```

## 🚀 빠른 실행 (GitHub Pages / 로컬)

- **GitHub Pages 배포 시:** `Settings → Pages → Deploy from a branch (main / root)` 설정 후 배포 URL 접속 시 `index.html` 런처에서 **`Pixel Rig Studio v6`**와 리서치 문서를 바로 열람할 수 있습니다.
- **로컬 실행:** 별도 빌드 도구 없이 `studio/pixel_rig_studio_v6.html`을 브라우저에서 바로 열면 작동합니다.

## 🦴 원화 리깅 모드

앉아 있거나 팔짱을 낀 원화도 **선 자세와 파츠로 다시 그린 뒤** 뼈대를 입힙니다. Claude Code에서 `/rig-character <원화 파일>`을 실행하면 아래 순서로 진행합니다.

1. 원화 분석: 체형(두 발·네 발·부유), 가려진 곳, 따로 움직이는 부위
2. Gemini로 선 자세 1장, 파츠 시트 1장 생성
3. 관절 지정 → 자동 조립 → 원본과 비교 검사
4. 스튜디오에서 기본 자세·대기·걷기·뛰기·거짓말 텔·꾸벅 졸기 확인

표정 그림 1장을 더하면 눈동자가 마우스를 따라가고, 표정 6가지와 말하는 입이 생깁니다.

스튜디오에서는 뼈대·메시 보기, 관절 끌어서 수정, 파츠 분해, 도트 해상도 미리보기, 스프라이트 시트 내보내기를 할 수 있습니다. **픽셀 스프라이트로 굽기**를 누르면 결과가 픽셀 모드로 넘어갑니다.

## 👾 픽셀 스프라이트 모드

[pixelbanana-anim](https://github.com/pkid9212/pixelbanana-skills)의 8방향 시트나 리그에서 구운 시트를 리샘플링 없이 정수 배율로 재생합니다.

- 방향키·WASD로 이동(Shift는 뛰기 동작이 있는 시트에서만), 모든 방향 보기, 프레임 단위 확인
- 새 결과 가져오기: `python3 studio/tools/bundle_sprite.py <pixelbanana 결과 폴더>` (원화 비교까지 넣으려면 `--art <원화 시트>`)
- 저장소에 넣지 않고 볼 때는 1x 시트 PNG와 `sheet.json`을 스튜디오에 끌어다 놓기
