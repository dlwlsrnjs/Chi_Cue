# Windows x64 배포판 빌드

## 직접 다운로드하는 EXE

저장소 루트에서 Python 3과 Mono C# 컴파일러(mcs) 또는 .NET Framework C# 컴파일러(csc.exe)를 준비한다.

```bash
python windows/build_exe.py
```

컴파일러를 따로 지정하려면 명령 끝에 컴파일러 경로를 추가한다. windows/ChiCue.exe에 앱 소스와 runtime.lock이 들어간다. 첫 실행에만 사용자 승인 후 잠긴 파일을 받아 SHA-256을 비교한 다음 압축을 푼다. 앱이나 런타임 목록이 바뀌면 새 설치 경로를 사용한다. 녹화 결과 폴더는 별도다. 저장소에서 코드나 지시문을 변경하면 EXE도 다시 빌드한다.

## 오프라인 ZIP 빌드


저장소 루트에서 Linux와 Zig 0.13.0, Python 3.10 이상으로 Windows x64 배포 폴더를 만든다. 패키지 캐시는 매번 새 위치를 사용한다. 패키지에는 Python 3.13.9 임베디드 배포본과 Windows용 휠이 포함된다. 브라우저는 대상 PC의 Edge 또는 Chrome을 사용한다.

```bash
set -eu
cache=$(mktemp -d)
python -m pip install --target "$cache/compiler" ziglang==0.13.0
"$cache/compiler/ziglang/zig" cc -target x86_64-windows-gnu -municode -Wl,--subsystem,windows -Os -s windows/launcher.c -o "$cache/ChiCue.exe"
curl -fsS https://www.python.org/ftp/python/3.13.9/python-3.13.9-embed-amd64.zip -o "$cache/python.zip"
python -m pip download --only-binary=:all: --platform win_amd64 --python-version 313 --implementation cp --abi cp313 -r requirements.txt greenlet==3.5.6 pyee==13.0.1 MarkupSafe==3.0.4 typing_extensions==4.16.0 -d "$cache/wheels"
python windows/package.py "$cache" ../human_release
```

개발 PC에 requirements.txt와 Chromium을 설치한 뒤 `python -m unittest -v`를 실행한다. Windows에서는 새 폴더에 압축을 풀어 시작 화면, 한글 입력 전환, 2회 연속 제출, MP4 재생, 중단 및 기존 자료 보호를 따로 점검한다. 테스트 자료와 실제 수집 폴더를 분리한다.
