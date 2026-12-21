# Chi_Cue · GUI 행동 영상 제작

같은 웹 과제를 사람과 에이전트가 독립적으로 수행하고, 브라우저 본문만 무음 MP4로 저장한다. 제출 PDF *Cue-Enhanced GUI-Agent Videos Often Outranked Human Videos in Matched Human-Likeness Judgments*와 §3.2, 표 3·16·17, 부록 B.3를 기준으로 재구성한 **신규 녹화용** 도구다. 과거 실험 영상, 참가자 정보, 모델 가중치, API 키는 포함하지 않는다.

## Windows 한국어 녹화 시작

**[A·B·C 자동 순서와 이어하기](windows/team/README.md)** · 최신 EXE에서 자기 담당을 누르면 40회분이 순서대로 열린다. 안내를 읽고 녹화 시작을 누른다. 제출 후 다음 안내로 자동 전환된다. 중단 후 같은 PC와 계정에서 자기 담당을 누르면 이어진다. 40회가 끝나면 담당자별로 영상과 로그를 ZIP 하나에 담아 검증한다. 완료 창에서 확인을 누르면 전달할 파일이 있는 폴더가 열린다.

**[ChiCue.exe 다운로드](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/ChiCue.exe)** · [한글 사용 설명서](windows/README.md) · [20개 과제와 100개 영상 번호](windows/TASKS.md)

Windows 10/11 x64에서 EXE를 열면 첫 실행 때 필요한 파일 약 80MB를 내려받는다. Edge 또는 Chrome이 필요하다. 개별 녹화는 **직접 선택**을 펼친다. 일반 녹화는 같은 과제를 두 번 수행한다. **연구자용 · 별도 파일럿**을 체크하면 사람이 BASE 또는 지정된 CUE 한 조건을 연습하고 표시된 영상, 실행 로그, 행동 통계 CSV를 별도 폴더에 저장한다. 실제 모델을 실행하려면 아래 GPU 서버 안내를 따른다.

| 작업 | 시작점 |
|---|---|
| **100개 영상별 상세 제작법** | [제작 매뉴얼](docs/production/README.md) · [V001–V100 개별 카드](docs/production/CARDS.md) · [엑셀과 과제지 ZIP](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/docs/production/guide_100.zip) |
| 한국어 Windows 녹화기 | [EXE 실행 및 2회 녹화](windows/README.md) · [배포 패키지 만들기](windows/BUILD.md) · [20개 한국어 지시문](instructions_ko.json) |
| 사람 촬영 | Windows에서 [human_windows.bat](human_windows.bat) 또는 아래 human 명령 |
| 20개 과제 지시문, 조건 배정, V 번호 | [제작표와 한·영 과제 카드](SCENARIOS.md) |
| 수치, 단서별 조작, 논문과 구현 차이 | [제작 프로토콜](PROTOCOL.md) |
| Agent S3와 OpenCUA 설치 및 실행 | [에이전트 가이드](AGENT.md) |
| 검수·선정·익명 파일 내보내기 | [검수 방법](#검수와-내보내기) |

## 에이전트 80개 일괄 녹화

Ubuntu 80 GB급 GPU 서버에서 저장소 루트의 **`bash run80.sh`** 를 실행하고 API 키를 입력한다. 실제 GPT-5 과금이 발생한다. 계획만 확인하려면 `bash run80.sh --plan`, 한 건 먼저 녹화하려면 `bash run80.sh --limit 1`을 쓴다. [서버 요구 사항, 비용, 재개 및 검수 안내](BATCH80.md)를 먼저 확인한다.

## 재촬영

[재현 촬영과 파일 검증 안내](REPRODUCTION.md)를 먼저 읽는다. 기본 배치는 pilot이다. 모든 새 실행은 `outputs/reproductions/batch-<배치명>/`에 저장한다. 과거 V 번호는 설계 참조용이며 새 영상에는 독립된 실행 ID를 부여한다.

## 빠른 시작

[운영체제별 설치와 GPU 연결](SETUP.md)에서 PC 역할에 맞는 환경을 고른다. Windows 사람 촬영은 **human_windows.bat**을 실행한다. 아래는 프로젝트 루트에서 실행하는 자동 설치 방식이다.

```bash
python studio.py setup human
python studio.py test
python studio.py demo
python studio.py human S01
```

에이전트 클라이언트는 `python studio.py setup client`, GPU 서버는 `python studio.py setup ground`를 사용한다. 전체 설치는 `python studio.py setup all`이다. 설치 후에는 setup 단계를 건너뛸 수 있다.

## 1. 수동 설치를 원하는 경우

사람 촬영과 데모에는 Python 3.11, 화면이 있는 PC(사람 촬영), 설치 시 인터넷이 필요하다. 실험 PC에는 한글 글꼴을 설치하고 100% 배율에서 1280×720 본문과 창 테두리가 모두 보이게 한다. 1920×1080 이상을 권장한다. Chromium과 FFmpeg는 아래 설치 과정에서 준비된다.

**Windows**에서 가장 간단한 방법은 저장소 ZIP을 풀고 Python 3.11과 Python Launcher를 설치한 뒤 `human_windows.bat`을 실행하는 것이다. 첫 실행 때 패키지를 받고 S01 같은 번호를 묻는다. 직접 설치할 때는 PowerShell에서 다음을 실행한다.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe record.py demo
.\.venv\Scripts\python.exe record.py human S01
```

**macOS / Linux**에서 압축을 푼 디렉터리로 이동해 실행한다.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
# Ubuntu에 공유 라이브러리가 없으면 관리자와 함께 다음 명령 실행
# python -m playwright install-deps chromium
python -m unittest -v
python record.py demo
python record.py list
```

데모는 S01의 시간표와 공지를 찾아 C-212를 한 번 고쳐 쓰는 고정 경로다. 모델과 결제 없이 캡처를 점검한다. 결과는 `outputs/reproductions/batch-<배치명>/S01/DEMO/<실행번호>/video.mp4`에 생긴다. 데모는 검수표에서 자동 제외한다.

## 2. 사람 촬영 SOP

1. 연구자가 동의와 녹화 범위를 설명하고, 수행자 한 명에게 시나리오 하나만 배정한다. 실제 성명, 이메일, 계정, 개인 경험의 식별 정보는 입력하지 않는다. 연구자용 단서표와 목표 길이는 보여주지 않는다.
2. [과제 카드](SCENARIOS.md)에서 해당 과제 지시문만 별도 종이로 준비한다. 브라우저 안에는 지시문을 띄워 두지 않는다. 녹화 중에는 과제 수행 방식을 지도하지 않는다.
3. 예를 들어 `python record.py human S01`을 실행한다. 화면에서 지시문을 읽고 **녹화 시작**을 누른 뒤 직접 마우스와 키보드로 수행한다. 운영체제 화면, 웹캠, 마이크는 수집하지 않는다. 화면에 입력한 내용은 영상에 남는다.
4. 정답 확인 또는 제출 후 MP4 인코딩이 끝날 때까지 기다린다. 두 번째 창에서 같은 과제를 처음부터 한 번 더 수행한다. 두 번째도 제출하면 종료된다. 두 결과는 같은 session 값과 서로 다른 run 값으로 연결된다.
5. Esc로 중단하면 해당 시도의 영상을 저장하지 않고 종료한다. 앞서 저장된 시도는 자동 삭제되지 않는다. 강제 종료 시 임시 프레임이 남을 수 있으므로 해당 폴더를 확인한다. 창을 바꾸거나 크기를 조절하지 않는다.
6. `outputs/reproductions/batch-<배치명>/S01/HUMAN/<실행번호>/` 아래의 video.mp4와 run.json을 짝으로 보관한다. 연구자만 접근하는 저장소를 쓴다. 사람 실험에는 GPT나 외부 서버가 필요 없다. 같은 PC에서 두 번째 사람을 녹화할 때는 새 명령으로 시작한다.

사람 20명 × 2회 = 원본 40개. 두 시도 중 개인정보, 과제 성공, 정상 녹화를 모두 통과한 첫 시도를 채택한다. 둘 다 실패하면 결측과 사유를 기록하고 새 수집 여부를 연구 계획에 따라 결정한다.

## 검수와 내보내기

```bash
python review.py sheet
# 배치 폴더의 review.csv와 rater1.csv, rater2.csv를 UTF-8 CSV로 편집하고 저장
python review.py export
python review.py verify
```

- sheet는 새 실행만 추가한다. 여러 PC에서 찍었다면 각 PC의 outputs 아래 하위 경로를 그대로 합친 뒤 중앙에서 표를 만든다. 검수 중인 표는 별도 백업한다.
- 자동 상태 MANUAL_REVIEW는 수동 검수 대기다. INCOMPLETE는 미제출·오류, CHECK_CAPTURE는 포커스·리사이즈·프레임 문제다. 그 밖의 CHECK 항목은 해당 단서 로그를 확인한다. 제출 버튼만으로 내용 정답을 보장하지 않는다.
- 사람은 review.csv의 privacy, task, capture에 각각 PASS 또는 FAIL을 입력한다. 같은 세션의 녹화 2개를 모두 검수한다. 프로그램은 세 기준을 모두 통과한 첫 시도를 고른다.
- 에이전트는 자동 검사 후 review.csv의 cue에 PASS 또는 FAIL을 기록한다. C6은 실수 한 번과 즉시 복구를 확인한 뒤 run.json의 trace에서 mistake_step과 recovery_step에 해당하는 단계 번호를 옮긴다. 번호는 0부터 시작한다.
- 적격 에이전트 영상은 연구자 2명이 각각 rater1.csv, rater2.csv에서 [6개 기술 항목](PROTOCOL.md#후보-선정)을 독립적으로 채점한다. cue 탈락 후보는 점수를 비워 둔다. 두 파일의 run 번호를 유지한다.
- export는 24점 만점 최고점과 동점 시 가장 이른 녹화 시각을 적용하고, 선택한 파일의 SHA-256을 확인한다. 배치 폴더의 selection.csv에 결정 근거를 기록하고 blind/REPRO-<실행번호>.mp4만 평가용으로 복사한다. 일부 슬롯만으로도 실행되므로 최종 출력이 **100 / 100**인지 확인한다. 기존 blind 폴더는 덮어쓰지 않는다. 재실행 전 기존 blind와 selection.csv를 함께 백업한다.
- 이전 버전의 검수표는 별도 보관 후 sheet로 새 표를 만든다. started_ns가 없는 과거 에이전트 실행은 동점 순서를 보증할 수 없으므로 새 수집과 분리한다. 평가자에게 검수표나 이 저장소를 함께 제공하지 않는다.

## 검증 범위

Linux Chromium에서 7종 화면 로드, 모의 사람 2회 저장, C3 입력, MP4 디코딩과 검수 후 복사를 테스트한다. 자동 입력은 사람 실험 자료로 사용하지 않는다. 실제 배포 전 사용 PC에서 한글·커서·입력·두 번째 창과 녹화본 전체를 확인한다. 실모델 조합은 [파일럿 점검](AGENT.md)을 별도로 거친다.
