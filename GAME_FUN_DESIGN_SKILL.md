---
name: genre-agnostic-fun-architecture
description: 장르와 무관하게 프로토타입의 재미 결손(지루함, 복잡함, 억울함, 손맛 부재, 동기 충돌)을 5계층 아키텍처와 7대 증상 진단표, 8단계 프로토콜로 진단·재설계할 때 호출하는 게임 디자인 스킬
---

# 장르 불문 게임 재미 설계 및 프로토타입 재설계 통합 가이드

프로토타입에서 재미가 느껴지지 않는 문제를 장르와 무관한 원리에서 진단하고 재설계하기 위해, 핵심 게임 디자인 서적·학술 논문·실무 포스트모템을 10회의 주제별 리서치·비평 사이클로 교차 검토해 그대로 저장·호출할 수 있는 마크다운(`.md`) 스킬 가이드로 정리했습니다. 구조 프레임워크, 동기 심리학, 불확실성·의사결정 이론, 몰입(Flow)·실패·부정적 정서 연구, 손맛(Game Feel)·페이싱, 윤리 설계, 조기 검증 절차를 하나로 엮어 "감으로 고치는 기획"을 "계층별 결함 진단과 가설 검증"으로 바꾸는 것이 목적입니다.

10회 반복 검토에서 확인된 가장 중요한 통찰은 "재미"가 단일 속성이 아니라 서로 의존하는 5개 계층—목표 경험·의미 구조, 인간 동기·욕구, 불확실성·의사결정 루프, 감정 곡선·실패·페이싱, 즉각 감각·손맛—중 어느 한 고리가 끊어질 때 무너진다는 점입니다. 본 문서는 통념에 반하는 학술적 반례(예: 입력 무작위성이 만족도를 낮춘 카드게임 실험, 장기 불균형과 실패를 리듬으로 편입하는 소울라이크의 회복탄력적 몰입, 피상적 자기결정이론 적용에 대한 비판)까지 반영했으며, 동료심사(Peer-reviewed) 논문과 실무 경험칙·벤더 블로그 요약을 엄격히 구분해 표기했습니다. 현재 대상 프로토타입의 장르, 핵심 동사, 불만족 순간이 아직 공유되지 않았으므로, 본 문서로 이론·진단 스킬을 먼저 확립한 뒤 하단 입력 양식을 채워 주시면 즉시 구체적 재설계안을 도출할 수 있습니다.

| 스킬 메타데이터 항목 | 내용 |
| :--- | :--- |
| 문서·스킬 식별자 | `genre-agnostic-fun-architecture` (v1.0; 본문 그대로 `GAME_FUN_DESIGN_GUIDE.md` 저장 가능하며, 에이전트 `SKILL.md` 등록 시 상단에 `name`·`description` 메타데이터를 추가) |
| 기준 시점 | 2026년 12월 기준 검토 문헌 반영 (최신 자료: 2026년 9월 Quantic Foundry v3, 2026년 4월 Struggle as Flow 연구 등) |
| 적용 범위 | PC·콘솔·모바일·보드게임을 아우르는 장르 불문 프로토타입 진단 및 재설계 |
| 호출 조건 | 프로토타입 플레이 후 "지루하다", "왜 하는지 모르겠다", "복잡하다", "억울하다", "손맛이 없다" 등 재미 결손이 발생할 때 |
| 필수 입력 | 장르·핵심 동사, 1판/최소 단위 코어 루프, 목표 동기·레퍼런스, 재미가 무너진 순간, 구현 제약 (하단 양식 참조) |
| 산출물 | 5계층 결함 진단, 7대 증상 기반 우선순위 수정 가설(1회 1변수), HEP/PLAY 및 플레이테스트 검증 계획 |
| 근거 등급 범례 | `A` 동료심사 학술지·학회 논문 및 정식 학술·실험 논문 / `B` 권위 있는 게임 디자인 저서·공식 개발자 발표·포스트모템 / `C` 실무 가이드·블로그·벤더 요약·커뮤니티 논의(2차 자료·경험칙) |

## 10회 반복 리서치 및 비평 사이클 로그

아래 표는 문헌을 단순 나열하지 않고, 각 차수에서 확보한 이론의 공백·한계·반례를 비평해 다음 차수의 탐구 질문을 끌어내는 10단계 반복 검토 구조를 요약한 것입니다. 출처 성격에 따라 근거 등급(A·B·C)을 함께 표기해 개념 모델과 실증 결과를 혼동하지 않도록 했습니다.

| 차수 | 핵심 탐구 질문 | 주요 문헌 및 근거 등급 | 확보한 핵심 이론 | 비평 및 발견된 한계·반례 | 다음 차수 촉발 질문 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1회차 | 게임을 해부하는 보편 구조 언어는 무엇인가? | Hunicke 외(2004, A), Walk 외(2017, A), Fullerton·Swain(2008, B), Schell(2008, B), Gibson Bond(B), 해설 자료(C) | MDA 역방향 설계(제작자 M→D→A, 플레이어 A→D→M)와 8종의 재미, DDE(Design·Dynamics·Experience, Player-Subject·Antagonist), FDD 7대 형식 요소, Elemental/Layered Tetrad | MDA는 실증 측정치가 아닌 사고 틀이며 "어휘이지 방법론이 아니다". Aesthetics 용어가 철학·심리학 개념과 혼동되며, 규칙과 마주하는 플레이어의 정신적 페르소나(Player-Subject)가 누락됨 | 구조 분해를 넘어, 인간의 인지와 정서는 규칙 속에서 왜 의미와 재미를 느끼는가? |
| 2회차 | 행동이 의미와 감정으로 전환되는 인지 기제는? | Salen·Zimmerman(2003/2004, B), Koster(2004 및 개정 2판, B), Sylvester(2013, B), 독자·비평 리뷰(C) | 의미 있는 플레이(식별 가능성·통합성, 3층 규칙), 패턴 인식·청킹·학습으로서의 재미, "경험 엔진"(가치 상태 변화가 감정을 유발) | 한 서평·비평은 학습 이론이 새로움·변주(variance) 추구형 재미를 모두 포괄하지 못한다고 지적함. Goodreads 독자 리뷰에서는 "감정이 청사진"이라는 은유를 "배고픔은 샌드위치 레시피가 아니다"라고 비판함 | 어떤 심리적 욕구가 충족되어야 플레이어가 자발적으로 게임을 시작하고 지속하는가? |
| 3회차 | 게임의 자발적 몰입과 지속 플레이 동기는? | Ryan·Rigby·Przybylski(2006, A), Tyack·Mekler(2020 CHI·2024 TOCHI, A), 학생 요약 리뷰(C) | 자기결정이론(SDT)·PENS(자율성·유능감·관계성·직관적 조작·프레즌스), 유능감의 지속 플레이 예측, 쾌락적·유데모닉 웰빙 구분(Martela & Sheldon 2019 재인용) | 2006년 Study 1의 자율성 척도 신뢰도는 α = 0.66이며, 2차 요약 리뷰에서 표본 편향·장르 제한 한계가 지적됨. Tyack·Mekler는 학계가 SDT를 무비판적으로 얕게 차용하며 유기적 통합 이론(OIT)과 욕구 좌절을 소홀히 한다고 비판함 | 보편 욕구만으로는 개인차가 남는다. 플레이어마다 추구하는 재미 프로필은 어떻게 갈리는가? |
| 4회차 | 플레이어 동기 차이와 재미의 유형은 어떻게 분화되는가? | Quantic Foundry v3(2026 자체 조사, B/C), Lazzaro XEODesign(B), MaxLearn·레딧 요약(C) | 12동기·6쌍·3대 클러스터(BRIGHT·TALL·WIDE), 낮은 점수의 중요성, 4 Keys to Fun(Easy·Hard·People·Serious Fun) | Quantic Foundry 모델은 동료심사 논문이 아닌 자체 시장조사 발표물이며, 동기 분류만으로는 플레이 도중 다음 순간으로 몸을 기울이게 하는 긴장 메커니즘을 설명하지 못함 | 불확실성과 호기심은 구체적으로 어떤 메커니즘을 통해 추동력을 만드는가? |
| 5회차 | 플레이어를 앞으로 밀어붙이는 미지(Unknown)의 구조는? | Costikyan(2013/2015, B), Loewenstein(1994, A), 2024 IJHCI 리뷰(A), DiGRA·AAAI AIIDE(A), Internet Research(A) | 11가지 불확실성, 정보 격차 이론(결핍감, 적정 격차, U자 곡선), 4종 호기심(신체·사회·인식·지각), 지각된 통제감과 호기심의 연결 가설(H2) | 정적 퍼즐은 상태 기계·상호작용성이 없어 본질적으로 불확실하지 않다는 지적(서평 인용)이 있고, 과도한 분석 복잡성은 분석 마비를 유발함. 실무자의 호기심·탐색 혼동과 해설 문서상의 문화별 모호성 내성 차이도 주의해야 함 | 불확실성이 실제 재미있는 선택으로 변하려면 무작위성·트레이드오프·균형 루프를 어떻게 짜야 하는가? |
| 6회차 | 좋은 의사결정, 무작위성, 균형 루프의 실증 원리는? | Sid Meier 회고록(B), Sirlin(B), CCG 통제실험 arXiv:2107.08437(A, 프리프린트), 블로그(C) | 흥미로운 의사결정과 지배 전략 방지, Yomi(심리전), 양의(증폭)/음의(평형) 피드백 루프, 푸시 유어 럭과 데드히트 기댓값 분리 | 핵심 반례: 통념(Engelstein·Burgun)과 달리 CCG 실험에서 입력 무작위성 포함 조건(IR·IOR)의 만족도가 비포함 조건(NR·OR)보다 유의하게 낮았음(F(1, 15) = 6.275, p = 0.024). 단 소표본·하위요인 비유의(p > 0.05)·특정 덱 빌딩 맥락 한계가 있음 | 플레이어가 항상 승리나 쾌감만 원하지 않는 이유는? 실패와 부정적 정서가 왜 몰입을 키우는가? |
| 7회차 | 전통적 Flow의 한계와 실패·고통의 재미는? | Sweetser·Wyeth(2005, A), Sweetser·Ozdowska(2024, A), Juul(2013, B), Bopp 외(2016 CHI, A), Sun 외(2026, A) | GameFlow 8요소(38기준→7 Affordances), 실패의 역설(공정한 재기 기회), 부정적 정서가 즐거움·감상(Appreciation) 촉진, 소울라이크 Resilient Flow | 전통 Flow는 소울라이크의 장기 불균형·실패 리듬을 부분적으로만 설명함. Neptune's Pride 연구에서는 GameFlow 도전 점수와 PENS 유능감 점수가 괴리됐고, Sun 외(2026)는 리뷰 텍스트 마이닝(관찰·정성 연구)이며 인과 실험이 아님 | 구조와 감정 설계가 좋아도 매 순간의 조작감과 강약 호흡이 죽어 있으면 왜 실패하는가? |
| 8회차 | 손맛(Game Feel)과 시간축 페이싱의 설계 법칙은? | Swink(2008/2009, B), Jonasson·Purho(2012, B), Valve L4D Mike Booth 발표(B), 실무 가이드·기사(C) | 실시간 조작→시뮬레이션 공간→폴리시 순서, 7원칙, Juice 위계·예산·가독성; L4D 4상태 FSM(Build Up→Peak→Relax→복귀), 위협 진폭이 아닌 빈도(페이싱) 조절 | 지연된 조작 위 Juice는 시끄러운 결함품이 되며, 과도한 진동·섬광은 멀미·가독성 파괴를 낳음. 히트스톱·버퍼 수치는 학술 상수가 아닌 실무 출발점(C)이며, 강체(Rigid) 편향으로 연성 변형 연구가 적다는 비판도 있음 | 손맛과 페이싱이 좋아도 플레이어가 위선적이거나 조종당한다고 느끼며 이탈하는 이유는? |
| 9회차 | 서사·규칙의 일관성과 설계 윤리의 경계는? | Hocking(2007, B), 루도내러티브 문헌 고찰(A), Zagal·Björk·Lewis(2013 FDG, A), 레딧 논의(C) | 루도내러티브 불협화음(emersion 유발) vs. 창발적 서사(alterbiography), 다크 게임 디자인 패턴(동의 없는 부정 경험) vs. 후속 연구의 래디언트 패턴 | 불협화음이 무조건 악은 아니며 주제적 질문을 던지는 의도적 불협화음 대안이 존재하고, 개념 오남용 비판도 있음. 다크 패턴 역시 구현 맥락과 플레이어 동의 여부에 따라 라이트·다크 경계가 달라짐 | 정립된 이론을 실제 프로토타입 진단·데이터 검증·폐기 결정과 어떻게 연결할 것인가? |
| 10회차 | 프로토타입 검증·튜닝·포스트모템의 실전 법칙은? | Desurvire 외(2004·2006 추정·2009, A), Washburn 외(2016 ICSE, A), Slay the Spire(B), Katamari(B), GMTK(B), 커뮤니티 사례(C) | HEP/PLAY 휴리스틱과 유저 테스트의 상호보완성, 155건 포스트모템의 구현 연동 원칙, 조기 의사결정 텔레메트리와 직관의 결합, 정보 연역(Obra Dinn) | 휴리스틱은 초반 보편 결함 검출에 강하나 게임 고유 문제는 실제 유저 관찰로만 드러남. 지표는 자동 밸런싱 수식이 아닌 해석 도구이며, 모두를 만족시키려다 열광하는 유저를 잃을 위험이 있음 | (정립 완료) 5계층 통합 모델과 7대 증상 진단표로 실제 프로토타입 재설계에 돌입 |

이번 10회 반복 검토가 단순 교과서 요약과 갈라지는 지점은 세 가지 핵심 긴장과 반례입니다. 첫째, 무작위성 영역에서 "입력 무작위성은 전략을 돕고 출력 무작위성은 해롭다"는 업계 통념이 절대 법칙은 아닙니다. IEEE 형식 실험 논문(arXiv:2107.08437)에서 플레이어가 덱 구성 시 선택하지 않은 미스터리 카드(입력 무작위성)를 강제 투입한 조건(IR·IOR)은 비포함 조건(NR·OR)보다 만족도가 유의하게 낮았습니다(F(1, 15) = 6.275, p = 0.024, ηp² = 0.295). 다만 자유도 15의 소규모 표본이라 하위 요인(몰입·즐거움 등) 검정력이 부족했고(p > 0.05) 특정 덱 빌딩 맥락에 국한된 결과이므로, "입력 무작위성이 언제나 나쁘다"고 일반화할 수는 없으며 오히려 "플레이어가 공들여 세운 사전 계획 계약을 침해하는가"가 핵심 변수임을 시사합니다.

둘째, 난이도와 정서 영역에서 "마찰을 없애고 긍정적 감정만 주어야 몰입한다"는 통념이 소울라이크와 서사형 감동 게임의 성공을 설명하지 못합니다. 2026년 소울라이크 리뷰 텍스트 마이닝 연구(arXiv:2604.15318, Springer 등재)는 실패를 몰입의 단절이 아니라 필수적 리듬 박자로 통합하는 회복탄력적 몰입(Resilient Flow)을 제안하며, Bopp·Mekler·Opwis(2016, CHI 우수논문)는 슬픔 같은 부정적 정서가 쾌락적 즐거움(Enjoyment)뿐 아니라 깊은 감상(Appreciation)을 확장할 수 있음을 보고했습니다.

셋째, 이론과 데이터의 무비판적 맹신입니다. Tyack과 Mekler(2020 CHI, 2024 TOCHI)는 자기결정이론(SDT)이 게임 연구에서 피상적 패러다임으로 소비되어 외적 보상이 동기를 왜곡하는 방식(유기적 통합 이론, OIT)과 기본 욕구의 능동적 좌절(Need Frustration)을 놓친다고 경고합니다. 마찬가지로 Slay the Spire 개발팀은 초기 3개에서 적어도 90개 이상으로 확장한 필터 가능 로그 그래프를 구축했지만, 실제 밸런싱과 아키타입 폐기는 수식 자동화가 아니라 패턴 해석과 직관적 실험의 반복으로 수행했습니다.

## 통합 게임 재미 아키텍처 (5계층 장르 불문 코어 모델)

정립된 이론을 실제 프로토타입 진단에 바로 쓸 수 있도록 상호 의존적인 5계층 모델로 압축했습니다. MDA 프레임워크의 가장 깊은 통찰은 제작자가 하위 계층(규칙·조작 구현)부터 쌓아 올리지만, 플레이어는 최상위 계층(감정·경험)을 먼저 체감한 뒤에야 규칙을 역추적한다는 방향성 비대칭입니다. 따라서 프로토타입이 재미없을 때는 L5의 화려한 폴리시(Juice)를 덧칠하기 전에 어느 계층에서 인과가 끊겼는지 양방향으로 점검해야 합니다.

| 계층 | 핵심 역할 (장르 불문 질문) | 통합된 핵심 이론·프레임워크 | 결손 시 하위·상위 전파 효과 |
| :--- | :--- | :--- | :--- |
| L1. 목표 경험·의미 구조 | 어떤 감정과 가치를 전달하려 하며, 모든 요소가 한 방향을 가리키는가? | MDA(Aesthetics 우선), DDE(개념·메커니즘·인터페이스, Player-Subject·Antagonist), FDD 7대 형식 요소, Elemental/Layered Tetrad, 4 Keys to Fun·루도내러티브 조화 | 목표 감정이 모호하면 L2 동기 충돌과 L3 잡다한 규칙 비대화를 유발해 플레이어가 "무엇을 즐겨야 하는지" 잃음 |
| L2. 인간 동기·욕구 | 플레이어는 왜 자발적으로 시작하고 계속하며, 특정 성향을 배제·조종하지 않는가? | SDT/PENS(자율성·유능감·관계성 + OIT + 욕구 좌절 방지), Quantic Foundry 12동기·3클러스터, 후속 연구의 래디언트 패턴 | 자율성·유능감이 좌절되거나 상충하는 동기(예: 느긋한 탐험+강제 경쟁)가 섞이면 외적 숙제감과 이탈이 발생 |
| L3. 인지·불확실성·의사결정 루프 | 매 순간의 행동이 식별 가능하고 전체에 통합되며, 의미 있는 선택과 호기심을 만드는가? | Meaningful Play(식별 가능성·통합성·3층 규칙)·Koster 학습, Costikyan 11종 불확실성·정보 격차, Sid Meier 트레이드오프·무작위성 계약, 피드백 루프·푸시 유어 럭 | 지배 전략이 생기면 즉각 시시해지고, 반대로 분석 복잡성·정보 격차가 과대하면 분석 마비와 포기로 이어짐 |
| L4. 감정 곡선·실패·페이싱 | 긴장과 이완, 실패와 재기가 리듬을 이루고, 가치 변화가 기억할 만한 감정을 빚는가? | GameFlow 8요소(→7 Affordances)·Juul 실패의 역설, Resilient Flow·부정적 정서·감상, 경험 엔진(가치 상태 변화)·L4D 4단계 페이싱 | 상시 고강도 전투는 피로, 장기 공백은 지루함을 만들며, 억울한 실패 귀인은 재도전 욕구 대신 분노를 낳음 |
| L5. 즉각 감각·손맛·조작 | 입력한 순간 의도대로 반응하고, 공간·물리·시청각 피드백이 신뢰와 쾌감을 주는가? | Swink 3요소(실시간 조작→시뮬레이션 공간→폴리시), 7원칙, Juice 계층·빈도 예산·가독성·접근성 | 입력 지연·가독성 파괴가 있으면 상위 L1~L4 설계가 훌륭해도 초반 몇 분(첫인상 형성 구간) 안에 외면받기 쉬움 |

이 5계층을 결속하는 뼈대는 Tracy Fullerton과 Chris Swain의 FDD 7대 형식 요소(플레이어 상호작용 패턴, 목표, 규칙, 절차, 자원, 경계, 결과)입니다. 이 중 하나라도 빠지면 게임 자체가 성립하지 않으며, 규칙은 Salen과 Zimmerman이 나눈 3층 규칙—추상적 수학 로직(구성적 규칙, Constituative), 행동 안내·제약(운영적 규칙, Operational), 플레이어가 무언으로 체득하는 불문율(암묵적 규칙, Implicit)—모두에서 행동과 결과의 관계가 식별 가능(Discernable)하고 전체 시스템에 통합(Integrated)되어야 합니다. Walk·Görlich·Barrett(2017)의 DDE 모델(벤더 해설 블로그 기준 Design을 Blueprint·Mechanics·Interface로, 학술 개요 기준 개념·코드·인터페이스로 확장 요약)이 짚듯 설계가 마주하는 대상은 현실의 자연인 전체가 아니라, 안전한 경계 안에서 위험과 윤리적 선택을 실험하는 정신적 페르소나인 플레이어-주체(Player-Subject)(Sicart, 2009)입니다.

## 핵심 이론별 실전 설계 가이드 (세부 레퍼런스)

### 1. 불확실성 11종 매트릭스와 정보 격차 튜닝

Greg Costikyan(2013/2015)은 결과의 불확실성을 게임 디자인의 가장 근본적인 요소로 보며 11가지 불확실성 출처를 제시했습니다(일부 2차 논문에서 10종으로 요약하기도 하나 원전 체계는 아래 11종입니다). 재미없는 프로토타입은 11종 중 주력 동력이 모호하거나 이미 풀린 퍼즐처럼 불확실성이 소진된 경우가 많습니다. 여기에 George Loewenstein(1994)의 정보 격차 이론을 겹치면 "부분적으로 알지만 완전히 모르기에 생기는 결핍감"을 조절할 수 있습니다. 격차는 너무 작거나 너무 커서는 안 되며, 특정 분야를 많이 알수록 오히려 궁금증이 커지는 U자형 곡선과 해설 자료에서 잠재적 한계로 꼽는 문화권별 모호성 내성 차이도 염두에 두어야 합니다.

| 불확실성 유형 (Costikyan) | 플레이어가 품는 핵심 질문 | 작동 원리 및 장르 불문 적용 예 | 과잉·오용 시 실패 양상 | 연동되는 호기심·주의점 |
| :--- | :--- | :--- | :--- | :--- |
| 수행 불확실성 (Performative) | 알긴 아는데 내 손·반응속도로 해낼 수 있을까? | 손-눈 협응, 타이밍, 정밀 조작 (격투, 액션, 리듬) | 신체·접근성 장벽으로 특정 유저군 배제 | 신체적 호기심; 숙련 상승 시 난이도 동적 확장 필요 |
| 해결자 불확실성 (Solver's) | 정답이 존재하는데 내가 찾을 수 있을까? | 퍼즐, 최적 수 찾기, 추리 연역 | 해답 발견 시 도전 급감; 선형 퍼즐은 진행 차단 | 인식적 호기심; 커뮤니티 논의처럼 정보를 자원으로 설계 가능 |
| 플레이어 예측불가성 (Player Unpredictability) | 상대방(인간)은 다음에 어떤 수를 둘까? | 대인전, 협상, 일꾼 놓기 선점, 블러핑(Yomi) | 선택지 결과가 미미하면 긴장감 상실 | 사회적 호기심; 다인 경쟁에서 깊은 긴장 형성 |
| 무작위성 (Randomness) | 주사위·드로우·확률이 내 편을 들어줄까? | 난수(PRNG), 전리품, 카드 셔플, 치명타 | 실력과 무관한 패배로 억울함·통제력 상실 초래 | 사전 전략 계약 훼손 여부 및 위험 관리 장치 점검 |
| 분석 복잡성 (Analytic Complexity) | 이 선택의 연쇄 파급 효과는 어디까지일까? | 높은 분기 계수, 체스·전략 게임의 수읽기 | 분석 마비(Analysis Paralysis), 밸런스 붕괴 | 인식적 호기심; 시간 배분·정보 시각화로 완화 |
| 숨겨진 정보 (Hidden Information) | 안개 너머·뒤집힌 카드 아래 무엇이 있을까? | 전장의 안개, 탐험, 상대 패 추론 | 단서 없는 완전 암흑은 단순 찍기 게임으로 전락 | 정보 격차의 부분 공개(부분적·불완전 이해)가 핵심 |
| 서사적 기대 (Narrative Anticipation) | 이 인물과 이야기는 결국 어떻게 될까? | 갈등·반전, 결말에 대한 궁금증 | 플레이어 선택이 무관하면 수동 관람화 | 인식·사회 호기심; 행위성(Agency)과 연동 필요 |
| 개발 기대 (Development Anticipation) | 다음 패치·확장팩에 무엇이 추가될까? | 출시 후 업데이트·시즌 콘텐츠 | 본편 코어 루프가 약하면 업데이트 공백 시 이탈 | 장기 커뮤니티 유지용 보조 장치로만 활용 |
| 일정 불확실성 (Schedule Uncertainty) | 정해진 타이밍에 다시 접속해 대응할 수 있을까? | 짧은 세션의 장기 반복, 주기적 이벤트 | "약속 플레이(Playing by Appointment)" 다크 패턴 변질 위험 | 윤리 감사(동의·자율성 침해 여부) 필수 적용 |
| 지각 불확실성 (Uncertainty of Perception) | 지금 화면·소리 속에서 무엇이 진짜 위협·단서인가? | 전경·배경 구분, 위장된 문, 감각적 복잡성 | 의도하지 않은 UI 난잡함과 섞이면 스트레스 유발 | 지각적 호기심; 명확한 시각 계층 유지 전제 |
| 기호적 우연성 (Semiotic Contingency) | 게임 결과를 내가 어떤 의미로 해석해야 할까? | Malaby의 개념; 결과 해석의 예측 불가성과 여운 | 피드백 부족(식별 불가)과 혼동 시 모호함 폭발 | 해석의 다양성을 의도한 서사·예술 지향 설계에 적합 |

해결자 불확실성과 숨겨진 정보를 추리 장르 밖에서도 깊게 쓰려면, Mark Brown(GMTK)이 *Return of the Obra Dinn*과 *The Case of the Golden Idol* 분석에서 정리한 연역 구조—정답을 직접 주지 않고 여러 단서를 교차 참조(Cross-referencing)하고, 소거법(Process of Elimination)을 쓰며, 정황으로 추론(Inference)하게 하는 설계—를 차용할 수 있습니다. 다만 2024년 *International Journal of Human-Computer Interaction* 리뷰가 지적하듯, 실무에서는 단순한 탐색 행동과 정보 격차 기반의 호기심을 자주 혼동하므로 "플레이어가 지금 무엇을 부분적으로 알고 무엇을 모른다고 느끼는가"를 문서로 분리해 정의해야 합니다. 또한 학술 연구(*Internet Research*)에서도 지각된 통제감과 호기심의 정적 관계가 이론적 가설(H2)로 제시되어 있으므로, 정보 격차를 줄일 수 있다는 통제감 피드백을 함께 설계해 볼 가치가 있습니다.

### 2. 동기 스펙트럼 충돌 방지와 SDT 정밀 적용

Quantic Foundry의 게이머 동기 모델(2026년 9월 자체 발표 문서 v3 기준 200만 명 이상 응답 데이터, 2019년 판본 보고 내적 신뢰도 Cronbach's α ≥ 0.75)은 12개 동기를 6쌍·3개 상위 클러스터로 정리합니다. 이 모델은 시장조사 기관의 자체 발표 자료이지만, 실무에서 가장 흔한 오류인 "높은 점수 동기만 채우고 낮은 점수(비선호·거부감)를 무시하는 실수"를 예방하는 데 매우 유용합니다. 모든 동기를 한 프로토타입에 억지로 채우면 *Slay the Spire*의 Anthony Giovannetti가 경고했듯 모두가 무난하게만 느끼고 아무도 열광하지 않는 게임이 됩니다. 또한 언론·커뮤니티의 Quantic Foundry 데이터 요약에 따르면 연령대와 동서양 문화권에 따라 경쟁·흥분 vs. 완료·판타지 선호가 이동하므로 타깃 맥락을 좁혀야 합니다.

| 상위 클러스터 (성격·은유) | 하위 쌍 및 핵심 슬로건 | 12개 세부 동기 | 대응하는 4 Keys to Fun (Lazzaro 발표·2차 요약) | 설계 시 주의할 충돌·함정 |
| :--- | :--- | :--- | :--- | :--- |
| Action–Social (BRIGHT: 즉각성·아드레날린) | Action("Boom!") / Social("Let's Play") | 파괴(Destruction), 흥분(Excitement), 경쟁(Competition), 커뮤니티(Community) | People Fun(협동·경쟁·우정) 및 빠른 반응형 재미 | 독성 행동은 이탈의 주원인이며, 독립 플레이 선호자에겐 강제 협동이 반감을 줌 |
| Mastery–Achievement (TALL: 냉정한 장기 누적·성장) | Mastery("Let Me Think") / Achievement("I Want More") | 도전(Challenge), 전략(Strategy), 완료(Completion), 파워(Power) | Hard Fun(난관 극복과 성취의 자부심 Fiero—2차 요약 기준) | 파워를 위한 반복 성장과 순수 전략·실력 최적화는 같은 클러스터 안에서도 선호가 갈림 |
| Immersion–Creativity (WIDE: 확장적·표현적·탐구적) | Immersion("Once Upon a Time") / Creativity("What if?") | 판타지(Fantasy), 스토리(Story), 디자인(Design), 발견(Discovery) | Easy Fun(새로움·상상·"버블랩" 비유—2차 요약 기준) 및 Serious Fun(의미·가치) | 강제 타이머나 엄격한 정답 루트는 경계를 시험하고 자기를 표현하려는 플레이어를 좌절시킴 |

한편 Ryan·Rigby·Przybylski(2006, *Motivation and Emotion*)의 4개 연구는 자율성·유능감·관계성 충족이 즐거움·지속 플레이·웰빙 변화를 예측하며, 플랫폼 게임 실험(Study 1)에서 직관적 조작의 효과가 자율성과 유능감을 매개해 나타남을 보였습니다. 그러나 Tyack과 Mekler(2020, 2024)의 비평에 따라 다음 3가지 정밀 원칙을 적용해야 합니다. 첫째, 유기적 통합 이론(OIT)에 따라 플레이 동기를 외적 조절(보상·처벌 회피), 내사 조절(죄책감·인정 욕구), 동일시 조절(의식적 가치 부여), 내재적 흥미로 구분해, 외적 보상만으로 동기가 오른다는 착각을 버립니다. 둘째, 욕구 충족의 단순 부재보다 무능감·통제당함·배제를 직접 유발하는 욕구 좌절(Need Frustration)을 먼저 제거합니다. 셋째, 직관적 조작의 초기 체감은 플레이어 배경에 따라 갈릴 수 있으므로(Study 1에서 여성 참가자의 직관적 조작 점수가 남성보다 낮았음: F(1, 87) = 5.60, p < 0.05; 다만 다른 변수를 예측하는 상호작용은 없었음), 조작 진입 장벽을 별도 점검합니다.

### 3. 무작위성, 의사결정, 피드백 루프 설계 원칙

Sid Meier의 정의처럼 게임은 "흥미로운 의사결정의 연속"이며, 기획자의 일차적 과업은 억지로 재미를 만드는 것이 아니라 소재 속에 숨은 재미를 *발견(find the fun)*해 행위성(Agency)을 건네는 것입니다. 어떤 선택지에 명백한 정답, 즉 지배 전략(Dominant Strategy)이 고착되는 순간 다른 선택지는 장식으로 전락합니다. 모든 선택에는 기회비용과 트레이드오프(리스크 대비 보상, 단기 이득 대비 장기 성장 등)가 걸려 있어야 하며, 다인 경쟁에서는 상대의 수를 읽는 심리전(David Sirlin의 Yomi)이 깊이를 더합니다.

무작위성은 단순 이분법보다 사전 계획·전략적 계약(Strategic Contract)의 유지 여부로 판별하는 편이 실증 결과에 부합합니다.

| 구분 | 정의 및 대표 예 | 업계 통념 (Engelstein·Burgun) | 실증 반례 및 한계 (arXiv:2107.08437 CCG 실험) | 프로토타입 실전 채택 기준 |
| :--- | :--- | :--- | :--- | :--- |
| 입력 무작위성 (Input Randomness) | 의사결정 이전에 무작위 정보·상황 제공 (카드 드로우, Catan 맵 생성) | 정보를 보고 계획을 세울 수 있어 전략을 지지하는 "좋은 무작위성" | 직접 고르지 않은 미스터리 카드 투입 조건(IR·IOR)의 만족도가 비포함 조건(NR·OR)보다 유의하게 하락(F(1, 15) = 6.275, p = 0.024, ηp² = 0.295; 단 소표본·하위요인 비유의 p > 0.05) | 플레이어가 사전에 공들여 세운 계획·빌드 계약을 깨지 않는 선에서 변주 부여. *Slay the Spire*처럼 적응 자체를 핵심 계약으로 명시한 경우 효과적 |
| 출력 무작위성 (Output Randomness) | 의사결정 이후에 결과를 난수로 판정 (주사위 명중, Risk 전투) | 완벽한 플레이도 운으로 패배시켜 상태 인과를 끊는 "나쁜 무작위성" | 출력 무작위성(OR) 단독 효과와 상호작용은 만족도에 유의한 하락을 보이지 않음; 논문 해설 요약은 선택 기반의 계획 수립·통제 환상 유지를 원인으로 해석 | 확률·위험 범위가 사전에 투명히 표시되어 리스크 관리와 극적 긴장으로 기능할 때 제한적 허용 |
| 연속 무작위 루프 (Input–Output Loop) | 한 턴의 출력 무작위성이 다음 턴의 입력 무작위성으로 순환 | 양극단 이분법 대신 스펙트럼으로 다뤄야 함(Burgun, Mark Brown) | IR+OR 동시 적용 시 환경이 지나치게 예측 불가해 특정 메커니즘 탓의 불만이 희석될 가능성 논의(해설 요약) | 출력 실패가 발생해도 즉시 대응·회복 전략을 짤 수 있는 후속 입력 기회를 보장 |

시스템의 중장기 흐름은 양의 피드백 루프(Positive Feedback Loop)—성공이 추가 성공을 쉽게 해 기세를 키우지만 방치 시 스노우볼로 조기 결판을 유발—와 음의 피드백 루프(Negative Feedback Loop)—뒤처진 쪽을 보정해 접전을 유지하지만 과하면 실력 플레이를 벌주는 고무줄 현상—의 의도적 배합으로 결정됩니다(실무 블로그 해설, 등급 C). 리스크-리워드 변주로 푸시 유어 럭(Push Your Luck, 치킨 게임)을 도입할 때는 실무 분석 자료(등급 C)가 제시하는 4가지 조건을 점검합니다. 첫째, 버스트(전부 몰수)가 "운이 나빴다"가 아니라 "내가 욕심부렸다"는 납득감을 줄 것, 둘째, 리스크 상승 이상의 보상 인플레이션 곡선을 둘 것, 셋째, 한 번의 큰 실패로 탈락시키지 말고 작은 실패·재기와 대기 시간(다운타임) 해소를 보장할 것, 넷째, 타인과의 순위 경쟁(데드히트)을 섞어 "안전한 수학적 최적해"와 "지지 않기 위해 비합리로 한 걸음 더 가는 승부"를 분리할 것.

### 4. 실패, 고통, 부정적 정서를 재미로 전환하는 조건

초기 프로토타입이 어렵거나 자주 실패한다고 곧바로 난이도만 낮추는 것은 위험합니다. Jesper Juul(2013)의 *실패의 역설(Paradox of Failure)*은 인간이 현실에서 실패를 기피하면서도 게임에서는 예정된 실패를 기꺼이 추구하는 이유를 만회할 공정한 기회(fair chance of redeeming ourselves)에서 찾습니다. 목표 유형(일시적/향상/완료)과 성공 경로(기술/운/노동)의 조합에 따라 실패가 플레이어 자아상에 남기는 의미는 완전히 달라집니다.

전통적 몰입 기반 평가 틀인 GameFlow(Sweetser & Wyeth, 2005, ACM CIE; Semantic Scholar 등 기준 2,400회 이상 피인용)는 집중(Concentration), 도전(Challenge), 기술(Skills), 통제(Control), 명확한 목표(Clear Goals), 피드백(Feedback), 몰입(Immersion), 사회적 상호작용(Social Interaction)의 8요소(38개 기준)로 즐거움을 구조화했습니다. 2024년 Sweetser와 Ozdowska(CHI EA '24)는 15년간(2005–2020) 2,445편 중 식별된 205건의 적용 사례(절반 이상이 기능성 게임)를 종합해 이를 7개 GameFlow Affordances로 재편했습니다. 그러나 *Neptune's Pride* 비교 연구에서 PENS 유능감과 FSS-2 도전-실력 균형은 높게 나온 반면 GameFlow '도전' 점수는 낮게 나오는 괴리가 보고된 바 있으며, 고난도·서사형 게임은 아래 확장 모델을 함께 봐야 합니다.

| 비교 항목 | 전통적 몰입 (Flow / GameFlow) | 회복탄력적 몰입 (Resilient Flow, Sun 외 2026) | 정서적 도전·감상 (Bopp·Mekler·Opwis 2016, 2018) |
| :--- | :--- | :--- | :--- |
| 실패의 위상 | 도전-실력 균형 이탈 시 발생하는 불안·좌절 | 몰입을 깨는 단절이 아니라 필수적인 리듬적 박자 | 갈등·상실·슬픔을 통한 정서적 반향 유발 매개체 |
| 핵심 성립 조건 | 집중·도전·기술·통제·명확한 목표·피드백·몰입·사회적 상호작용 | 리듬적 동기화 + 투명한 공정성 + 전면적 인지 몰입(인지적 차폐) | 부정적 정서가 무의미한 고통이 아닌 가치·서사적 맥락과 결합 |
| 플레이어 귀인·은유 | "실력이 과제에 맞아떨어져 시간이 사라진다" | 폭력→춤·듀엣 은유로 전환; 죽음을 "내 욕심(Greed)" 탓으로 내적 귀인하는 공정한 교육자 | 쾌락적 즐거움(Enjoyment)을 넘어 깊은 감상(Appreciation) 형성 |
| 근거 성격 및 주의점 | 고전 모델이나 적용 연구의 절반이 기능성 게임(Serious Games) | *Sekiro*·*Dark Souls III*·*Elden Ring* 리뷰 200건 이상 사망 기술 텍스트 마이닝(정성 관찰 연구, 인과 실험 아님) | CHI 2016 우수논문(Honorable Mention, 212회 인용); 모든 장르에 비극을 강요하는 근거는 아님 |

여기에 Tynan Sylvester(2013)의 서적 리뷰가 요약한 핵심 기준을 보태면, 사건의 중요도는 자극의 세기가 아니라 플레이어에게 소중한 가치 상태(예: 안전↔위험, 빈곤↔풍요, 낯선 타인↔동료)를 바꾸는가에서 결정되며 미묘한 감정 변화를 포착하는 감각이 중요합니다. 반대로 플레이어가 실패 원인을 불공정한 판정이나 안 보이는 함정 같은 외적 요인으로 귀인하는 순간, 도전은 학습이 아니라 욕구 좌절로 변합니다.

### 5. 손맛(Game Feel)과 동적 페이싱 튜닝 기준표

Steve Swink(2008/2009)는 손맛(Game Feel)의 3요소에 엄격한 순서를 둡니다. 1순위는 실시간 조작(Real-time Control), 2순위는 일관된 무게·충돌을 예측 가능한 시뮬레이션 공간(Simulated Space), 3순위는 애니메이션·시각효과·사운드 등으로 물성을 과장하는 폴리시(Polish, Swink의 5종 폴리시 및 은유 체계)입니다. 입력이 느리거나 물리 예측이 깨진 상태에 화면 흔들림·파티클(Juice)만 얹으면 시끄러운 불량품이 됩니다. 가장 정직한 최소 검증법은 플롯·점수·레벨 디자인·음악·그래픽을 모두 제거하고도 기본 조작 자체가 만질 만한가 확인하는 것입니다.

아래 수치는 동료심사 실험 상수가 아니라 실무 가이드·에이전트 스킬 문서(game-juice, egmatic 등)에서 통용되는 출발값(근거 등급 C 경험칙)입니다. 고정 법칙으로 맹신하지 말고 자체 엔진의 틱레이트와 게임 호흡에 맞춰 조정하십시오. 또한 지나친 진동·섬광은 멀미와 위협 가독성 파괴를 일으키고, 강체(Rigid) 중심의 기존 관행이 연성 변형 표현을 소외시킨다는 비판도 염두에 두어야 합니다.

| 손맛·주스 점검 항목 | 실무 출발값 / 기법 (등급 C 경험칙) | 적용 목적 및 절제 원칙 |
| :--- | :--- | :--- |
| 즉시 응답 & 입력 버퍼 (Input Buffer) | 입력 당 프레임 또는 다음 프레임 시각 반응; 4–6프레임(65–100 ms, 60 FPS 환산) 버퍼 | 동작 종료 직전 입력 유실 방지; 짧은 탭·홀드 등 유사 입력을 의도대로 해석 |
| 코요테 타임 (Coyote Time) | 발판 이탈 후 3–5프레임 점프 허용 (점프 게임 해당 시) | 찰나의 늦은 입력을 벌하지 않는 조작 관대함 부여 |
| 히트스톱 (Hit-stop) | 공격자·피격자 2–4프레임(33–66 ms) 미세 정지 (소리·셰이크 유지) | 타격 중량감 강조; 정지 중 입력은 반드시 버퍼링 |
| 이징 & 방향성 셰이크 | 선형 이동 배제(이징 커브·스쿼시/스트레치); 무작위 진동 대신 공격·반동 벡터 기반 트라우마 제곱(Trauma²) 감쇠 셰이크 | 기계적 움직임 탈피; 정밀 조준 구간에서는 셰이크·섬광 해제 |
| 사운드 계층 & 피치 변주 | 타격음 싱크·비반복 피치 변주(실무 가이드에서는 "체감 중량감의 절반"으로 강조) | 무음 행동의 공허함 방지; 동일 사운드 동시 중첩 수 제한 |
| 이벤트 위계·빈도 예산·중첩 상한 | 이벤트를 3–4티어로 등급화; 잦은 이벤트일수록 짧고 조용하게 | 일상 획득이 보스 처치처럼 보이지 않게 조절; 20타 동시 적중 시 히트스톱·셰이크 상한 고정 |

시간축 강약 조절(Pacing)은 Valve의 *Left 4 Dead* 시리즈 AI Director 설계(Mike Booth 발표 슬라이드, 등급 B)가 명확한 청사진을 제공합니다. 핵심은 위협의 난이도(진폭, Amplitude)가 아니라 위협 등장 빈도(페이싱, Frequency)를 조절해 상시 고강도의 피로와 긴 공백의 지루함을 동시에 피하는 것입니다. 단, 체력이 낮은 팀에 회복 아이템 스폰이 후해지는 보조 적응(위키 문서 기준)은 병행됩니다. AI Director는 생존자의 감정 강도(Intensity, 국내 개발 기사 소개 기준 0–100 스케일 등 단순 휴리스틱)를 추정해 아래 4상태 기계를 순환시킵니다.

| 페이싱 FSM 상태 | 시스템 행동 | 음악·환경 신호 연동 | 장르 불문 설계 의도 |
| :--- | :--- | :--- | :--- |
| Build Up (고조) | 위협·과제·정보 밀도를 점진적으로 배치 (기본 상태) | 환경음과 배경 긴장감 상승 | 플레이어를 수동 대기에서 집중 상태로 부드럽게 견인 |
| Peak (정점) | 최대 감정 강도 도달 시 대형 이벤트 후 신규 위협 생성 중단 | 급박한 정점 큐 재생 | 결정적 클라이맥스 체험(무한 증원으로 인한 압사 방지) |
| Relax (이완) | 주요 위협 제거 및 휴식 구간 부여 (실무 가이드 문서 요약 기준 약 30–45초) | 잔잔한 이완 톤 전환 | 회복·자원 정비·전략 재점검 및 직전 사건 감정 반추 |
| Dead Time / Return (재전환) | 전열 재정비 종료 후 Build Up으로 복귀 | 긴장 전조 신호 재등장 | 예측 불가한 다음 파동을 열어 재플레이성과 리듬 확보 |

## 재미없는 프로토타입 진단 및 재설계 실행 프로토콜

이론을 실제 재설계에 투입할 때는 아래 7대 증상 진단표로 현재 프로토타입에서 느낀 "재미없음"을 먼저 역추적하십시오.

| 관찰된 증상 (플레이어 체감) | 1순위 점검 계층 | 핵심 원인 가설·이론 | 진단 질문 (예/아니오) | 우선 처방 방향 |
| :--- | :--- | :--- | :--- | :--- |
| 뭘 해야 할지 모르겠거나 눌러도 별일이 안 일어난 것 같다 | L1 / L3 / L5 | Meaningful Play 식별 가능성 결핍, HEP Game Play #13 위반, 즉각 피드백 누락 | 첫 행동이 별도 설명 없이 명백하며 즉각적 긍정 피드백으로 이어지는가? | 목표 시각화, 첫 액션 유도, 행동 결과의 대비·피드백 강화 |
| 정답·루틴이 뻔해서 기계적으로 반복하게 된다 | L3 | 지배 전략 고착, Koster 패턴 고갈, 불확실성 결핍 | 매번 같은 최적 행동만 해도 안전하게 이기는가? | 트레이드오프 주입, 비용·리스크 축 추가, 적절한 불확실성 1종 결합 |
| 설명할 게 너무 많고 머리만 아프다 | L3 | 분석 복잡성(Analysis Paralysis) 과잉, 정보 격차 과대, 규칙 3층 불일치 | 한 번의 선택 결과를 가늠하려면 지나치게 많은 변수와 연쇄 결과를 동시에 암산해야 하는가? | 선택지·UI 축소, 구성적 규칙과 암묵적 은유 일치, 단계적 정보 공개 |
| 이겨도 허무하고 지면 억울하고 짜증난다 | L3 / L4 | 통합성 결핍, 전략적 계약 위반, 외적 실패 귀인, 공정한 재기 부재 | 실패 직후 "내 판단·조작 실수였고, 공정하게 다시 도전해 만회할 수 있다"는 느낌이 드는가? | 예고 신호 명확화, 판정·확률 투명화, 재도전 마찰 축소, 핵심 가치 연동 |
| 조작이 답답·미끌·딱딱하고 죽은 느낌이다 | L5 | Swink 1·2층(실시간 응답·시뮬레이션 공간) 붕괴, 선형 이동, 무음 | 플롯·점수·레벨 디자인·음악·그래픽을 모두 꺼도 기본 조작 자체가 만질 만한가? | 폴리시 중단 후 지연·가속도·충돌·버퍼·이징·사운드 순으로 원버튼 감사 |
| 초반에는 괜찮은데 금방 피로하거나 늘어진다 | L4 | L4D 페이싱 부재(연속 정점 또는 긴 공백), 스노우볼/과도한 고무줄 | 고조→정점→이완(실무 가이드 기준 약 30–45초) 파동과 역전 여지가 설계되어 있는가? | 강도 빈도 조절 도입, 중반 이후 선택지·변주 리듬 삽입 |
| 시키는 숙제 같고 게임이 겉도는 느낌이다 | L1 / L2 | 루도내러티브 불협화음, SDT 외적 조절 의존, 동기 충돌, 다크 패턴 | 외적 보상(포인트·출석 강제)을 치우면 그 행동을 여전히 하고 싶은가? | 테마와 보상 인센티브 통일, 타깃 동기 1–2개로 축소, 강제 타이머 제거 |

진단을 마친 뒤의 재설계·검증은 아래 8단계 실행 프로토콜로 진행합니다. 이는 Desurvire·Caplan·Toth(2004, CHI EA)의 HEP(초기 단계 보편 결함 검출에 강하나 게임 고유 문제는 유저 테스트로 보완 필요), Desurvire·Chen 후속 연구(54명이 고·저평가 게임을 116개 원칙으로 평가해 유의한 차이를 보인 48개 원칙 도출) 및 Desurvire·Wiberg(2009, PLAY 휴리스틱), 그리고 Washburn 외(2016, ICSE)의 Gamasutra 포스트모템 155건 분석(인원을 기재한 81% 중 74%가 20인 이하, 기간을 기재한 73% 중 38%가 1년 이하·39%가 1–2년 개발—구현 가능성과 대안을 기획과 동시 고려해야 함)을 결합한 절차입니다.

1. **목표 경험·핵심 동사 고정:** 4 Keys to Fun, MDA 8종의 재미, Quantic Foundry 3대 클러스터 중 주력 목표 1–2개와 핵심 가치 상태 변화를 한 문장으로 잠급니다.
2. **맨손 코어 루프 분리 테스트:** 스토리·메타 성장·임시 아트를 떼어 내고 FDD 7대 형식 요소와 Swink 기본 조작만으로 최소 단위의 코어 루프가 성립하는지 먼저 판정합니다.
3. **HEP·PLAY 조기 휴리스틱 점검:** 변경 비용이 낮은 초반 컨셉·프로토타입 단계에서 HEP 4대 영역(게임 플레이·게임 스토리·게임 메커니즘·사용성) 기준으로 명백한 결함을 미리 걸러냅니다.
4. **1회 1변수 격리 수정:** 타이밍·손맛 판단은 쉽게 무뎌지므로, 한 번의 반복에서 셰이크·코요테 타임·수치를 동시에 바꾸지 말고 하나의 변수만 수정해 판정합니다.
5. **무개입 관찰 플레이테스트:** 제작자 본인의 손은 조작 결함을 무의식중에 보정하므로, 낯선 테스터에게 설명을 끼어들지 말고 침묵으로 관찰하며 발언보다 망설임·오입력·선택 행동을 1차 데이터로 수집합니다.
6. **경량 의사결정 텔레메트리 결합:** *Slay the Spire*처럼 프로토타입 초반부터 선택 비율, 실패 지점, 피해량 등을 질문별로 필터 가능한 로그로 기록하되, 수식 자동 밸런싱이 아니라 직관적 가설과 교차 검증합니다.
7. **과감한 가지치기와 축소 결정:** *Katamari Damacy*(2004)가 메모리·구현 한계로 핵심 후보였던 '부서짐' 기믹을 모호한 부분 구현으로 축소했던 사례와, 커뮤니티에서 자주 회자되는 *Into the Breach* 포스트모템의 대규모 XCOM식 전략 계층 폐기 사례처럼 코어 경험을 흐리는 기능은 매몰비용 없이 덜어냅니다.
8. **윤리·다크 패턴 감사:** 동의 없는 부정 경험이나 "약속 플레이" 같은 강박 장치가 재미를 위장하고 있지 않은지(Zagal·Björk·Lewis, 2013) 점검하고, 후속 연구가 제안하는 자율성·유능감·관계성 지향의 래디언트 패턴으로 치환합니다.

## 즉시 재설계 착수를 위한 프로토타입 입력 양식

아래 6개 항목을 현재 상태 그대로 짧게 채워 보내 주시면, 본 문서의 5계층 모델·불확실성 11종 매트릭스·7대 증상 진단표·8단계 프로토콜을 곧바로 적용해 정확한 병목 원인과 재설계안(버릴 요소, 바꿀 규칙, 1순위 검증 프로토타입 명세)을 도출해 드리겠습니다.

| 입력 항목 | 작성해 줄 내용 (간단한 요약으로 충분) |
| :--- | :--- |
| 현재 장르·핵심 동사 | 예: 턴제 덱빌딩, 3D 플랫포머, 추리 어드벤처 등 / 가장 자주 반복하는 동사 2–3개 |
| 1판 또는 최소 단위 코어 루프 | 시작→행동→피드백→보상/실패→다음 시도의 순환 요약 |
| 노리는 동기·레퍼런스 | 참고하고 싶은 게임 1–2개와 플레이어에게 주고 싶은 핵심 감정 |
| "재미없다"고 느낀 정확한 순간 | 직접 해 보며 손이 멎거나 지루·짜증·혼란을 느낀 지점 2–3곳 |
| 바꾸면 안 되는 제약 vs. 폐기 가능한 요소 | 일정·엔진·플랫폼(PC/모바일)·인원 규모와, 버려도 되는 시스템 |
| 현재 구현 수준과 테스트 환경 | 회색 박스/더미 UI 여부, 사운드·이펙트 유무, 타인 플레이테스트 가능 여부 |

본문 전체를 프로젝트 폴더에 `GAME_FUN_DESIGN_GUIDE.md` 또는 에이전트 스킬 파일로 저장해 두면, 이번 재설계뿐 아니라 이후 마일스톤과 새 프로토타입 검증에도 같은 기준으로 반복 활용할 수 있습니다.

## 참고 문헌 및 출처 목록 (References)

1. **yukaichou.com** — MDA Framework: Mechanics, Dynamics, Aesthetics (Game Design)
2. **github.com** — experience-engine-skill - Justin-sky - GitHub
3. **skillsdirectory.com** — Game Juice (Grade A) - Claude Skill - Skills Directory
4. **microsoft.com** — An Analysis of 155 Postmortems from Game Development - Microsoft
5. **ocw.metu.edu.tr** — Game Usability Heuristics (PLAY) For Evaluating and Designing
6. **gamedeveloper.com** — How Slay the Spire's devs use data to balance their roguelike deck
7. **rochester.edu** — The Motivational Pull of Video Games: A Self-Determination Theory
8. **egmatic.com** — How to Make Your Game Feel Good: Game Feel and Juice - Egmatic
9. **scribd.com** — AI Director Mechanics in Left 4 Dead | PDF - Scribd
10. **arxiv.org** — Struggle as Flow: Challenge, Design, and Experience in Soulslike
11. **designatlas.org** — MDA: mechanics, dynamics and aesthetics - Atlas público de diseño
12. **researchgate.net** — (PDF) Self-Determination Theory and HCI Games Research
13. **arxiv.org** — Effect of Input-output Randomness on Gameplay Satisfaction ... - arXiv
14. **arxiv.org** — Challenge, Design, and Experience in Soulslike Games - arXiv
15. **quanticfoundry.com** — GAMER MOTIVATION MODEL - Quantic Foundry
16. **getcreativetoday.com** — Blueprints for Play: Understanding Game Design - Get Creative Today
17. **openresearch-repository.anu.edu.au** — GameFlow Affordances: Towards a Tool for Designing Gameful
18. **eng.auburn.edu** — Using Heuristics to Evaluate the Playability of Games
19. **maxlearn.com** — How to Apply the DDE framework for Game Design in Microlearning
20. **researchgate.net** — Effect of Input-output Randomness on Gameplay Satisfaction in
21. **researchgate.net** — Flow in games (and everything else) - ResearchGate
22. **researchgate.net** — An Advancement of the MDA Framework for Game Design
23. **researchgate.net** — (PDF) BITE 3723 GAME MECHANICS Analysis of Game Design
24. **ko.wikipedia.org** — 라프 코스터의 재미 이론 - 위키백과, 우리 모두의 백과사전
25. **bumblingthroughdungeons.com** — Games as Learning in Raph Koster's Theory of Fun for Game Design
26. **hanbit.co.kr** — Theory of Fun for Game Design, 2nd Edition - 한빛미디어
27. **sites.cc.gatech.edu** — Rules of Play | Salen and Zimmerman
28. **goodreads.com** — Designing Games: A Guide to Engineering Experiences - Goodreads
29. **ixdf.org** — The 'Rules of Play': Directing Gamer and User Behaviour - IxDF
30. **gbgames.com** — Book Review: Designing Games by Tynan Sylvester - GBGames
31. **researcher.itu.dk** — Self-Determination Theory in HCI Games Research
32. **scholar.google.com** — April Tyack - Google Scholar
33. **scribd.com** — Motivational Pull of Video Games | PDF - Scribd
34. **spiral.imperial.ac.uk** — Self-determination theory in HCI: advancing the field - Spiral
35. **selfdeterminationtheory.org** — The Motivational Pull of Video Games: A Self-Determination Theory
36. **researchgate.net** — Self-Determination Theory in HCI Games Research: Current Uses
37. **reddit.com** — The Gamer Motivation Model: An Empirical Framework : r/VGTx
38. **maxlearn.com** — 4 Fun Types for Highly Engaging Microlearning Gamification
39. **slideshare.net** — The Four Keys to Fun: Designing Emotional Engagement and Viral
40. **microlearningsoftware.wordpress.com** — How the 4 Keys to Fun Turn Repetitive Training into Habit-Forming
41. **quanticfoundry.com** — Gamer-Motivation-Model-Reference.pdf - Quantic Foundry
42. **quanticfoundry.com** — Gamer Motivation Model - Quantic Foundry
43. **chesspub.com** — Uncertainty in chess - ChessPub Forum
44. **dl.digra.org** — Integrating Curiosity and Uncertainty in Game Design
45. **tandfonline.com** — Exploring Curiosity in Games: A Framework and Questionnaire
46. **emerald.com** — The serious gaming randomness in dual-purposed systems: the
47. **ojs.aaai.org** — Cautious Curiosity: A Novel Approach to a Human-Like Gameplay
48. **scispace.com** — making people curious through interactive systems - SciSpace
49. **leonardo.info** — Leonardo Reviews Home
50. **scribd.com** — Psychology of Curiosity: Review 1994 | PDF - Scribd
51. **sirlin.net** — Balancing Multiplayer Games, Part 1: Definitions - Sirlin.Net
52. **bugnet.io** — Positive and Negative Feedback Loops in Game Design | Bugnet Blog
53. **note.com** — [메카 호소] 푸시 유어 럭(Push Your Luck)의 진정한 의미를 알고 있는가?
54. **scribd.com** — Sid Meiers Memoir | PDF | Ascii | Printer (Computing) - Scribd
55. **polarisgamedesign.com** — How To Design Collective Decision-Making Systems
56. **alphaxiv.org** — Effect of Input-output Randomness on Gameplay Satisfaction in
57. **research.aalto.fi** — Negative emotion, positive experience? Emotionally moving
58. **espace.library.uq.edu.au** — GameFlow: A model for evaluating player enjoyment in games - UQ
59. **jesperjuul.net** — The Art of Failure - Jesper Juul
60. **accordionsprout.com** — The Art of Failure by Jesper Juul: Book Review - accordion sprout
61. **openresearch-repository.anu.edu.au** — GameFlow and Player Experience Measures
62. **github.com** — GitHub - dr-jam/GameplayProgramming: Gameplay Programming
63. **kitpa.org** — '죽였다가 살렸다가'… 적응형 난이도가 바꾸는 플레이 체험
64. **en.wikipedia.org** — Game feel - Wikipedia
65. **github.com** — Pacing & the Player Journey — Guide - GitHub
66. **blog.radiator.debacle.us** — Queer Futures in Game Feel - Radiator Blog - Robert Yang
67. **researchgate.net** — Ludonarrative Dissonance: Is Storytelling About Reaching Harmony?
68. **reddit.com** — What's the status of "ludonarrative dissonance" as a serious criticism?
69. **en.wikipedia.org** — Clint Hocking - Wikipedia
70. **fdg2013.org** — Dark Patterns in the Design of Games
71. **semanticscholar.org** — Dark patterns in the design of games - Semantic Scholar
72. **rhombical.medium.com** — More Thoughts on Celeste and Environmental Storytelling - Medium
73. **userbehavioristics.squarespace.com** — Game Playability Principles (PLAY) For Designing Highly Ranked
74. **reddit.com** — Stories of game concepts that didn't work out in their early prototype
75. **gamedeveloper.com** — Postmortem: The singular design of Namco's Katamari Damacy (2004)
76. **scispace.com** — Using heuristics to evaluate the playability of games - SciSpace
77. **gmtk.substack.com** — What Makes a Great Detective Game? - by Mark Brown
78. **hopeinsource.com** — Mastery and Learning through Games (Anthony Giovannetti)
79. **springerprofessional.de** — Struggle as Flow: Challenge, Design, and Experience in Soulslike
80. **researchgate.net** — Negative Emotion, Positive Experience? Emotionally Moving
81. **semanticscholar.org** — Emotionally Moving Moments in Digital Games - Semantic Scholar
82. **stars.library.ucf.edu** — Controlling Randomness: Using Procedural Generation to Influence
83. **openaccess.city.ac.uk** — Measuring Player Uncertainty in Digital Games - City Research Online
84. **analoggamestudies.org** — solvers uncertainty - Analog Game Studies
85. **researchgate.net** — The Role of Curiosity-Triggering Events in Game-Based Learning for
86. **untoldplay.medium.com** — Uncertainty - Terry Pearce - Medium
87. **ptbg.org.pl** — Uncertainty in games – potential benefits and disadvantages
88. **lizengland.com** — Review: Uncertainty in Games by Greg Costikyan - Liz England
89. **reddit.com** — Trying to design a detective based game : r/gamedesign - Reddit
90. **scribd.com** — Gamer-Motivation-Model-Reference-v3.pdf - Scribd
91. **medium.com** — Gamer Motivations: 4 Surprising Findings | by Nick Yee - Medium
92. **github.com** — "Rig the Game or Play": Monopoly as Bad Game Design - GitHub
93. **rieti.go.jp** — RIETI - Strategic Scenario Analysis for Economic Security
94. **kindfortress.com** — Design Patterns: Random Loops | Kind Fortress
95. **reddit.com** — Definition of Feedback Loops : r/gamedesign - Reddit
96. **machinations.io** — Game systems: Feedback loops and how they help craft player
97. **faithforms.games** — Breaking The Fear of Failure | Faith Forms
98. **digitalcommons.odu.edu** — "Review of "The Art of Failure"" by Ian Reyes - ODU Digital Commons
99. **scispace.com** — GameFlow: a model for evaluating player enjoyment in games
100. **semanticscholar.org** — [PDF] GameFlow: a model for evaluating player enjoyment in games
101. **researchgate.net** — GameFlow heuristics for designing and evaluating real-time strategy
102. **eolt.org** — Challenge | Encyclopedia of Ludic Terms
103. **sol.sbc.org.br** — Negativity in Play - How Negative Emotions create Meaningful Games
104. **researchgate.net** — (PDF) Play and Gameful Movies: The Ludification of Modern Cinema
105. **cs.drexel.edu** — 11 Secrets about LEFT 4 DEAD's AI Director and its Procedural
106. **youtube.com** — Left 4 Dead 2's AI Director as a Control Loop: Build It in Unity
107. **left4dead.fandom.com** — The Director | Left 4 Dead Wiki - Fandom
108. **ocw.metu.edu.tr** — Desurvire, H. and Wiberg, C. (2009). Game usability heuristics (PLAY)
