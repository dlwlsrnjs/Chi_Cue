# 에이전트 촬영

데모와 사람 녹화에는 이 과정이 필요 없다. 모델 실행은 API 비용과 GPU 자원이 필요하다. 연구용 가상 과제만 사용한다. Agent S3는 과제 화면과 지시문을 외부 플래너에 전송한다. 사람 촬영 파일을 플래너나 서버에 넣지 않는다.

## 1. OpenCUA 서버

Linux, Python 3.11, CUDA와 호환되는 PyTorch 환경을 사용한다. BF16 32B 가중치만 약 64 GB이고 추론 여유가 더 필요하다. 80 GB급 전용 GPU부터 점검한다. 저장소 루트에서 별도 터미널로 실행한다.

```bash
python3.11 -m venv .venv-ground
source .venv-ground/bin/activate
python -m pip install -r requirements-ground.txt
CUDA_VISIBLE_DEVICES=0 python ground.py --device cuda:0 --port 8000 --max-pixels 1003520
```

기본 모델은 xlangai/OpenCUA-32B다. Transformers가 모델 사용자 정의 코드를 로드하므로 검토한 로컬 스냅샷은 OPENCUA_MODEL 환경변수로 지정한다. 기본값으로 실행하면 가중치를 다운로드한다. 서버는 127.0.0.1에만 바인딩한다. 다른 PC에서 사용할 때는 플래너 PC에서 승인된 GPU 호스트로 로컬 포트 8000을 터널링한다.

```bash
curl http://127.0.0.1:8000/healthz
curl 'http://127.0.0.1:8000/v1/grounding_space?width=1280&height=720'
```

ok가 true이고 모델이 맞는지 확인한다. 좌표계는 서버 응답을 사용한다. 브라우저 해상도와 모델 좌표계를 동일하다고 가정하면 클릭이 어긋날 수 있다.

## 2. 플래너와 브라우저

별도 Linux 터미널에서 시작한다. 계정에 해당 GPT-5 스냅샷 접근 권한이 필요하다. 키는 터미널에서만 입력한다.

```bash
python3.11 -m venv .venv-agent
source .venv-agent/bin/activate
python -m pip install -r requirements-agent.txt
python -m playwright install chromium
read -rsp "OpenAI API key: " OPENAI_API_KEY
export OPENAI_API_KEY
python record.py list
python record.py agent S01 BASE
```

먼저 BASE 한 건의 제출과 클릭 위치를 확인한다. S01의 나머지 배정은 아래와 같다. 명령을 실행할 때마다 새로운 모델 실행, 난수 시드, 브라우저와 출력 폴더가 생긴다.

```bash
python record.py agent S01 C3
python record.py agent S01 C4
python record.py agent S01 C6
unset OPENAI_API_KEY
```

나머지 S02–S20은 [배정표](SCENARIOS.md)를 따른다. 모든 시나리오에 여섯 조건을 다 적용하지 않는다. 실제 촬영 전 일곱 조건 각각 한 건 이상 파일럿을 거쳐 과제와 환경을 검증한다. 전체 자동 실행은 [80개 배치 가이드](BATCH80.md)를 따른다.

## 3. 설정과 파일럿 점검

- 이전 실행기에서 가져온 값은 Agent S3 0.3.2, temperature 1, reflection 활성화, trajectory length 6, 최대 24단계, 단계 간 대기 0.35초다. 900초 예산은 단계 사이에 확인하며 진행 중인 모델 호출을 강제 중단하지 않는다. 모델 지연을 편집으로 없애지 않는다.
- agent.py가 모델 출력 중 지원하는 브라우저 동작만 변환한다. 지원하지 않는 명령, API 오류 또는 OOM이 나오면 해당 실행을 제외하고 로그를 확인한다. 다른 플래너나 모델로 바꾼 경우 별도 조건으로 관리한다.
- 각 실행 폴더에는 video.mp4와 run.json이 생긴다. prompt, profile, trace, stats, metrics, seed, SHA-256과 상태를 확인한다. trace에는 생성한 입력이 포함될 수 있어 공유하지 않는다.
- 파일럿에서는 목표와 제출 내용, 메뉴가 영상에 보이는지, 한글 글꼴, 포인터와 클릭 일치, C3 수정, C4 역전, C5 재확인, C6 실수와 복구를 확인한다. 폼·항공·쇼핑·포럼은 제출 성공만으로 지시 전체를 이행했다고 판단할 수 없다.
- 검증 범위는 로컬 브라우저와 실행기, 모의 입력 및 MP4 저장이다. 실제 GPT-5와 32B 서버를 결합한 비용 발생 실행은 검증하지 않았다.
