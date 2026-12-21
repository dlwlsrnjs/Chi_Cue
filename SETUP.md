# 설치부터 첫 녹화까지

Python 3.11과 venv 또는 uv를 준비하고 저장소를 내려받은 뒤 루트에서 실행한다. 아래 명령의 python은 Windows에서는 py -3.11, Linux/macOS에서는 python3로 바꿔도 된다. 설치를 마치면 가상환경을 매번 활성화할 필요가 없다.

| 역할 | 설치·검사 | 실행 장소 |
|---|---|---|
| 사람 녹화, 데모, 검수 | `python studio.py setup human` | 키보드와 마우스가 있는 데스크톱 |
| GPT-5와 Agent S3 | `python studio.py setup client` | Linux 클라이언트. 헤드리스 가능 |
| OpenCUA-32B | `python studio.py setup ground` | 별도 Linux GPU 서버 또는 클라이언트와 같은 GPU PC |
| 세 환경 전체 | `python studio.py setup all` | Python 패키지 설치 및 점검. 가중치 다운로드와 유료 호출 제외 |

## 1. 사람 녹화 PC

Windows에서는 ZIP 압축을 모두 풀고 Python 3.11 및 Python Launcher가 있는 상태에서 **human_windows.bat**을 두 번 클릭한다. 설치와 두 번의 모의 녹화 테스트가 통과하면 S01처럼 배정된 번호를 입력한다. 모의 녹화는 임시 폴더에서 실행되고 삭제된다. 다음 명령으로도 진행할 수 있다.

```bash
python studio.py setup human
python studio.py test
python studio.py demo
python studio.py human S01
```

- 설치 시 인터넷이 필요하다. 오프라인 촬영일에는 설치를 미리 끝내고 마지막 명령만 사용한다. 과제 사이트는 로컬에서 처리한다.
- Linux에서 브라우저 공유 라이브러리가 없으면 아래 명령으로 운영체제 의존성을 준비하고 setup을 다시 실행한다. 이 단계에는 시스템 관리자 권한이 필요할 수 있다. 한글 글꼴도 확인한다.

```bash
~/.local/share/chi-cue/human/bin/python -m playwright install-deps chromium
fc-match :lang=ko
```

- 실험 전 데모의 커서와 문자 표시, 창 크기, 끊김을 확인한다. [과제 카드](SCENARIOS.md)에서 해당 지시문만 제공한다. 두 번 제출하면 outputs 아래에 두 실행이 남는다.
- `python studio.py review sheet`로 검수표를 만들고 [선정 규칙](README.md#검수와-내보내기)을 적용한 다음 `python studio.py review export`로 익명 사본을 만든다.

## 2. GPU 서버

```bash
python studio.py setup ground
# 검토한 스냅샷이 있다면 아래 경로를 실제 디렉터리로 변경
export OPENCUA_MODEL=/path/to/OpenCUA-32B
python studio.py check ground
python studio.py serve --device cuda:0 --port 8000 --max-pixels 1003520
```

기본 모델 ID를 쓰려면 예시 export 행을 생략한다. 최초 서버 실행에서 가중치와 모델 코드가 다운로드될 수 있다. 모델은 사용자 정의 코드를 로드하므로 사전 검토한 스냅샷을 권장한다. 같은 사용자 계정에 계속 적용할 로컬 경로는 설치 홈의 model-path.txt 한 줄로 저장할 수 있다. OPENCUA_MODEL 환경변수가 우선한다.

단일 GPU의 BF16 지원과 여유 메모리를 확인한다. 확인한 가중치는 약 66.9 GB로 추론과 캐시를 위한 여유가 더 필요하다. 80 GB급 GPU를 권장한다. 사용자 PC가 원격 서버와 다르면 클라이언트에서 다음 예시의 계정과 호스트를 교체해 터널을 유지한다. 서버 포트는 외부에 공개하지 않는다.

```bash
ssh -N -L 8000:127.0.0.1:8000 user@gpu-host
```

## 3. 에이전트 클라이언트

```bash
python studio.py setup client
curl http://127.0.0.1:8000/healthz
read -rsp 'OpenAI API key: ' OPENAI_API_KEY
export OPENAI_API_KEY
python studio.py check client
python studio.py agent S01 BASE
unset OPENAI_API_KEY
```

check client는 API 키 값이나 인증 결과를 출력하지 않는다. 로컬에서 플래너 응답을 모의하고 실제 Agent S3 입력 명령을 Chromium에서 실행해 C3 교정을 확인한다. 서버 준비 상태와 키 존재 여부를 따로 표시한다. **agent 명령은 실제 비용이 발생할 수 있다.** 한 셀의 성공과 로그를 점검한 뒤 [에이전트 가이드](AGENT.md)에 따라 진행한다.

## 4. 설치 관리와 판정

- 기본 설치 홈은 사용자 홈 아래 .local/share/chi-cue다. CHI_CUE_HOME으로 변경할 수 있다. human, client, ground를 분리한다. 설치 홈을 저장소 안에 두지 않는다.
- Linux x86-64 Python 3.11은 [검증 환경의 패키지 버전](locks)을 사용한다. 다른 플랫폼은 역할별 requirements 파일을 사용한다. 운영체제 패키지, NVIDIA 드라이버, 글꼴과 모델 가중치는 별도로 관리한다.
- setup은 패키지를 설치한 뒤 check를 수행한다. `python studio.py check all`은 기존 세 환경을 재점검한다. 패키지/브라우저 오류는 중단하고, GPU·서버·키·디스플레이 부족은 상태 메시지로 표시한다. 종료 코드 0만으로 실모델 준비 여부를 판단하지 않는다.
- Ubuntu에서 Python 3.11, FFmpeg, Chromium 7개 과제, 모의 사람 촬영 2회와 재현본 내보내기 및 변조 감지, Agent S3 모의 명령, C3 교정 및 OpenCUA 좌표 변환을 확인했다. 로컬 모델 64개 조각의 존재와 이미지 처리기 로딩을 확인했다. 실제 GPU 추론, 유료 GPT-5 응답, Windows 실기 녹화는 별도 검증이 필요하다.
