# 🧪 Gemini Lab — Game Design R&D & Pixel Rig Studio v5

10회 반복 학술·실무 리서치를 통해 정립한 **장르 불문 게임 재미 설계 아키텍처**와 **캐릭터 원화 → 도트 변환 → 2D 스켈레탈 리깅 통합 파이프라인(`Pixel Rig Studio v5`)** 레포지토리입니다.

## 📂 디렉터리 구조

```text
gemini-lab/
├── index.html                                         # GitHub Pages 메인 런처
├── README.md                                          # 프로젝트 개요 및 문서 색인
├── docs/
│   ├── 01_GAME_DESIGN_BIBLE.md                        # 실무용 5계층 재미 검증 체크리스트 요약본
│   ├── 02_PIXEL_ART_RIGGING_PIPELINE.md               # 실무용 등신대 비율·아모달·3트랙 픽셀 리깅 요약본
│   └── research/
│       ├── 01_game_design_deep_research_raw.md        # [리서치 원본 1] 장르 불문 게임 재미 설계 통합 가이드 (10회 반복)
│       └── 02_pixel_rigging_deep_research_raw.md      # [리서치 원본 2] 원화·도트 변환·2D 스켈레탈 리깅 통합 가이드 (10회 반복)
└── studio/
    ├── pixel_rig_studio_v5.html                       # 차세대 Pixel Rig Studio v5 (단일 파일 웹 스튜디오)
    ├── assets/
    │   ├── sleepy_ammonite_curator_sheet.png          # 다중 포즈(정면 + 3/4 측면) 3.5등신 테스트 원화 시트
    │   ├── sleepy_ammonite_curator_sheet.js           # 위 원화의 데이터 URL 사본 (HTML을 더블클릭해 열 때만 사용)
    │   └── sprites/                                   # 픽셀 스프라이트 시트와 스튜디오용 번들
    └── tools/
        ├── bundle_artwork.py                          # 원화 PNG를 바꾼 뒤 .js 사본을 다시 만듦
        └── bundle_sprite.py                           # pixelbanana-anim 결과를 sprites/로 가져옴
```

## 🚀 빠른 실행 (GitHub Pages / 로컬)

- **GitHub Pages 배포 시:** `Settings → Pages → Deploy from a branch (main / root)` 설정 후 배포 URL 접속 시 `index.html` 런처에서 **`Pixel Rig Studio v5`**와 리서치 문서를 바로 열람할 수 있습니다.
- **로컬 실행:** 별도 빌드 도구 없이 `studio/pixel_rig_studio_v5.html`을 브라우저에서 바로 열면 작동합니다.

## 👾 픽셀 스프라이트 모드 (v5.2)

스튜디오 상단의 **[원화 리깅] / [픽셀 스프라이트]** 탭으로 전환합니다. 픽셀 모드는 [pixelbanana-anim](https://github.com/pkid9212/pixelbanana-skills)이 만든 8방향 × (대기 2 + 걷기 4) 시트를 리샘플링 없이 정수 배율로 재생합니다.

- 방향 버튼 또는 방향키·WASD로 걷기(보폭에 맞춰 바닥이 흐름), 8방향 동시 보기, 프레임 단위 확인, 재생 속도 조절
- 원본 원화 비교, 얼굴 클로즈업, 심박 스트레스, PNG·JSON 내보내기는 두 모드에서 함께 사용
- 새 결과 가져오기: `python3 studio/tools/bundle_sprite.py <pixelbanana 결과 폴더(out/eight/이름)>`
- 저장소에 넣지 않고 볼 때는 1x 시트 PNG와 `sheet.json`을 스튜디오에 드래그 앤 드롭

## ✨ Pixel Rig Studio v5 핵심 업그레이드

1. **Stage 1 다중 포즈 시트 자동 파서:** 한 장에 여러 캐릭터(정면·3/4 측면 등)가 담긴 원화 시트를 업로드하면 외곽 Flood-Fill 배경 제거 및 수직 투영 히스토그램 골짜기 검출로 각 뷰를 자동 분리·선택합니다.
2. **Stage 2 등신대 해부학 관절 & 팔 길이 완벽 교정:** 3.5등신 SD(팔 전체 길이 `41.7%H`, 가랑이 `64.3%H`, 내부 어깨폭 `0.85×`) 및 4.3등신 미소녀(`36.5%H`) 규격과 **Gate 1 관절 피벗 클릭 보정**을 지원합니다.
3. **Stage 3 중증 오클루전 아모달 복원:** 「졸린 암모나이트 박물관장」의 뼈다귀 쿠션 뒤 가려진 원피스·주름치마 영역을 아모달 복원하여 쿠션을 안은 모션과 팔을 자유롭게 흔드는 2-Bone IK 모션을 모두 지원합니다.
4. **Stage 4 이중 주파수 PixelOE 도트화:** 고주파 니트/곱슬머리 양방향 사전 스무딩 + 명암 인지 윤곽 확장 + LAB 팔레트 양자화 + 고아/더블 픽셀 자동 정리를 실시간 수행합니다.
5. **Stage 5 3트랙 하이브리드 픽셀 스냅 & 스텝 보간:** 안면·보석안 정수 픽셀 스냅(Track A), 사지·의상 4× 내부 변형 후 통합 색선 Sel-Out(Track B), 양뿔·소품 강체 바인딩(Track C) 및 *Dead Cells*식 8~12 FPS 스텝 보간과 8프레임 PNG 스프라이트 시트·Spine 호환 JSON 내보내기를 제공합니다.
