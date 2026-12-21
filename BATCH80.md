# 80개 에이전트 영상 자동 녹화

20개 시나리오의 BASE 20개와 각 시나리오에 배정된 CUE 3개씩 60개를 순차 실행한다. 각 실행마다 별도 Agent S3, Chromium 세션, 파일과 로그를 만든다. OpenCUA는 배치 동안 한 번만 띄운다. 사람 녹화는 포함하지 않는다.

## 서버에서 시작

```bash
git clone https://github.com/dlwlsrnjs/Chi_Cue.git
cd Chi_Cue
bash run80.sh
```

프롬프트에서 OpenAI API 키를 입력한다. 입력은 표시되지 않으며 스크립트는 키를 파일에 쓰지 않는다. 환경변수 OPENAI_API_KEY가 있으면 해당 값을 사용한다. 키를 코드나 셸 명령에 직접 붙여 넣지 않는다. 장시간 진행 시 tmux 같은 지속 세션에서 시작한다.

**이 명령은 실제 유료 GPT-5 호출을 시작한다.** 영상 80개가 API 호출 80회를 의미하지 않는다. 셀당 최대 24단계이며 판단, 반성, 라이브러리 내부 재시도에 따라 호출 수와 비용이 달라진다. 화면과 과제 지시가 외부 모델에 전송된다. 지정된 가상 과제만 사용한다.

### 서버 전제

- Ubuntu x86-64, Git, Python 3와 pip 또는 uv, 인터넷, BF16 지원 NVIDIA GPU와 호환 드라이버가 필요하다. CUDA 장치 선택 예시는 `CUDA_VISIBLE_DEVICES=1 bash run80.sh`이다. 기본값은 보이는 첫 GPU다.
- 80 GB급 A100/H100 한 장을 가급적 비워 둔다. 가중치만 약 67 GB이며 추론용 여유가 더 필요하다. 모델 캐시와 패키지, 영상·임시 프레임에 충분한 저장공간을 확보한다. 홈과 프로젝트가 별도 디스크라면 둘 다 확인한다. 로컬 8000번 포트는 비워 둔다.
- 설치기는 uv, Python 3.11 환경 3개, 고정 버전 패키지와 Chromium을 준비한다. 없는 브라우저 시스템 의존성과 한글 글꼴 설치에는 apt 및 root/sudo 권한이 필요할 수 있다. GPU 드라이버 설치는 포함하지 않는다.
- 기본 모델은 xlangai/OpenCUA-32B의 7fc9dae2a94e7e25f3c23a19a18616fbe792db0f 리비전이다. 모델의 사용자 정의 코드를 실행한다. 검토한 로컬 스냅샷은 OPENCUA_MODEL로 지정한다. 플래너는 gpt-5-2025-08-07 접근 권한과 결제 가능 계정이 필요하다. 다른 모델로 자동 전환하지 않는다.

## 먼저 한 건 확인하기

```bash
bash run80.sh --plan
bash run80.sh --setup-only
bash run80.sh --skip-setup --limit 1
# 첫 영상과 로그 확인 후 나머지 진행
bash run80.sh --skip-setup
```

- plan은 설치와 모델 호출 없이 80개 계획과 기존 실행을 확인한다. setup-only는 패키지와 오프라인 동작을 점검한다. BLOCKED나 missing은 해당 환경 또는 연결을 확인하라는 뜻이다. 서버 시작 전에는 로컬 서비스가 준비되지 않았다는 메시지가 정상이다.
- limit은 이번 호출에서 새로 실행할 횟수다. 별도 배치에서 파일럿을 분리하려면 `CHI_CUE_BATCH=pilot80 bash run80.sh --limit 1`을 사용한다. 같은 배치의 첫 실행은 해당 배치에 계속 포함된다.
- 각 후보는 최대 900초 단계 예산을 사용한다. 개별 프로세스는 설치와 별도로 1,800초가 지나면 종료한다. 가중치 준비와 서버 시작에는 최대 2시간을 둔다.
- 기본값은 셀당 기록 1회다. 미완료 또는 자동 검사 실패가 남으면 부분 결과를 저장하고 0이 아닌 종료 코드를 반환한다. limit으로 일부만 실행한 경우도 같다. 오류가 발생하거나 세 번 연속 미완료면 중지한다. 결과 JSON이 남지 않은 중단 실행은 완료 횟수에 포함되지 않으므로 재개 시 요금이 다시 발생할 수 있다.
- 재개는 같은 코드, 같은 배치에서 같은 명령을 다시 실행한다. 이미 MANUAL_REVIEW인 셀은 건너뛴다. 자동 검사 실패 원인을 확인한 뒤 `bash run80.sh --skip-setup --attempts 2`로 누적 2회까지 허용할 수 있다. 새 코드나 모델·환경 변경 후에는 새 배치를 사용한다. 동일 서버에서 두 배치를 동시에 띄우지 않는다.

## 출력 확인

기본 루트는 `outputs/reproductions/batch-agent80/`이다. 다른 배치라면 아래 명령의 agent80을 변경한다.

```bash
cat outputs/reproductions/batch-agent80/progress.csv
tail -n 30 outputs/reproductions/batch-agent80/ground.log
export CHI_CUE_BATCH=agent80
python3 studio.py review verify
python3 studio.py review sheet
# 검수 담당자와 두 연구자가 검수표를 채운 뒤
python3 studio.py review export
```

- progress.csv에는 셀별 시도 수, 상태, 실행 ID와 길이가 있다. 실제 파일은 예를 들어 S01/BASE/실행ID/video.mp4와 run.json이다. ground.log는 서버 실행 기록이다.
- MANUAL_REVIEW는 검수 가능한 후보를 뜻한다. 실제 의미상 과제 성공과 C5·C6 등의 적합성은 [검수 규칙](README.md#검수와-내보내기)을 따른다. verify의 분모 100은 사람 20개까지 포함한 전체 설계다. 에이전트 전용 배치는 80/100이면 전체 에이전트 슬롯이 채워진 상태다.
- 새 영상은 NEW_REPRODUCTION으로 표시한다. 과거 관측 시간에 맞춘 편집이나 과거 제출 파일로의 대체는 하지 않는다. [백업 및 재현 안내](REPRODUCTION.md)를 참고한다.

## 검증 범위

오프라인으로 80셀 계획, 모의 중단·재개·재시도, 해시 불일치 탐지, 실제 Chromium 및 MP4 생성, Agent S3 모의 입력을 검사했다. 80 GB GPU에서의 실모델 추론과 유료 API를 결합한 전체 배치는 별도 실기 확인이 필요하다.
