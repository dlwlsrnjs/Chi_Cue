# 새로 촬영한 영상의 제작과 검증

이 도구는 기존 실험 설계를 다시 실행한다. 새 영상으로 과거 특정 참가자에게 제시된 파일, 당시 지속 시간이나 선택 이력을 입증할 수 없다. 당시 파일과 재촬영 결과는 별도 보관한다. 과거 자료는 원래 이름과 출처 표기 그대로 보존한다.

## 1. 환경과 파일럿

[설치 안내](SETUP.md)에 따라 역할별 환경을 준비한다. 파일럿은 기본 배치 pilot에서 진행한다. 새 터미널에서는 배치명을 다시 설정해야 한다.

```bash
python studio.py setup human
python studio.py test
python studio.py demo
python studio.py list
```

데모는 고정 경로를 실행하는 SCRIPTED_DEMO다. 실제 수행이나 모델 실험에 포함하지 않는다. 사람 녹화는 디스플레이가 있는 PC에서만 진행한다. 에이전트는 [GPU 서버 및 유료 플래너](AGENT.md)를 준비한 뒤 check client에서 연결 상태를 확인한다. 실제 촬영 전 별도 파일럿으로 글꼴, 커서, 입력, 제출, 화면 누락을 확인한다.

## 2. 새 배치로 시작하기

실제 재현 촬영에는 모든 PC에서 동일한 새 배치명을 쓴다. 예를 들어 Linux와 macOS에서는 다음과 같이 설정한다.

```bash
export CHI_CUE_BATCH=repeat01
```

Windows PowerShell에서는 다음을 실행한다. 배치 파일을 사용할 때도 변수 설정 후 같은 창에서 실행한다.

```powershell
$env:CHI_CUE_BATCH = "repeat01"
.\\human_windows.bat
```

- 사람은 새 수집에 필요한 동의와 연구 절차를 확인하고 [과제 카드](SCENARIOS.md)에서 한 과제를 배정한다. 예를 들어 `python studio.py human S01`은 실제 수행자 한 명의 독립된 두 시도를 받는다. 이전 수행자를 흉내 내거나 과거의 영상 길이에 맞추도록 요청하지 않는다.
- 에이전트는 셀마다 별도 실행한다. S01의 경우 아래 네 명령이다. 모델 호출 비용이 발생한다. S02–S20도 배정표에 있는 조건만 사용한다.

```bash
python studio.py agent S01 BASE
python studio.py agent S01 C3
python studio.py agent S01 C4
python studio.py agent S01 C6
```

- 새 환경에서의 지연과 행동 차이는 그대로 남긴다. 과거 표의 숫자에 맞춰 대기를 추가하거나 배속·프레임을 편집하거나 비슷한 결과만 고르지 않는다. 실패한 시도도 보관한다. 재시도 사유와 모델·환경 변경은 배치별 작업 일지에 적는다.
- 사람 20개와 에이전트 80개는 전체 설계를 반복할 때의 최종 슬롯 수다. 부분 재현은 수행한 범위만 보고한다. 동일 설계라도 모델 응답과 사람 행동의 완전한 재생은 불가능하다.

## 3. 측정, 검수, 백업

저장 위치는 `outputs/reproductions/batch-repeat01/<시나리오>/<조건>/<실행ID>/`다. video.mp4와 run.json을 함께 보존한다. 세션 ID나 배치명에 개인정보를 넣지 않는다. 미디어에는 NEW_REPRODUCTION 또는 SCRIPTED_DEMO 주석을 넣는다.

각 PC에서 같은 배치의 하위 폴더를 경로 그대로 중앙 보관소로 복사한다. 중복 경로를 덮어쓰지 않는다. 검수 PC에서도 같은 배치 변수를 설정한다.

```bash
python studio.py review verify
python studio.py review sheet
# README와 PROTOCOL에 따라 독립 채점 후 저장
python studio.py review export
python studio.py review verify
```

verify는 후보 MP4의 SHA-256과 로그의 프레임 수 ÷ 30 관계를 검사하고, 검수 대기 후보가 없는 슬롯을 표시한다. export 후에는 선택표와 복사본까지 검사한다. 이 검사는 파일 이동 중의 변경을 찾기 위한 것이며 독립적인 촬영 시각 인증이나 과거 원본 확인을 제공하지 않는다.

| 자료 | 보관 및 사용 |
|---|---|
| run.json | 실제 촬영 시작 UTC, 실행 ID, 환경 정보, 원본 MP4 해시, 소스 묶음 해시, 기록 프레임 수와 측정 길이. 에이전트 입력이 포함될 수 있어 접근 제한 |
| review.csv, rater1.csv, rater2.csv | 판정과 독립 채점 기록. [선정 규칙](PROTOCOL.md#후보-선정) 적용 |
| selection.csv | 설계 참조 슬롯과 새 실행 ID, 재현 구분, 촬영 시각, 측정 시간과 해시. 연구자용 |
| blind/REPRO-*.mp4 | 새 재현 영상. 원래 V 번호로 바꾸지 않는다 |

검수 후 배치 전체를 접근 제한된 서로 다른 두 저장소에 복사하고 각각 verify를 실행한다. 별도 보관할 때는 Git 커밋과 설치 환경도 남긴다. 공개 저장소에는 영상을 올리지 않는다. 외부에 재현본을 제공할 때는 새 촬영 날짜, 수행 범위와 차이, 측정 방법을 함께 명시하고 공유 범위와 동의를 확인한다.
