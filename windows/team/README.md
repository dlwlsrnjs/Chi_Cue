# 세 명이 나눠서 하는 Windows 녹화 연습

[ChiCue.exe 받기](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/ChiCue.exe) · [설치와 조건별 행동 설명](../README.md) · [전체 배정표](assignments.csv)

세 사람이 서로 다른 담당 A, B, C를 정하세요. **최신 ChiCue.exe 하나만 있으면 됩니다.** 배정표가 프로그램에 들어 있습니다. 엑셀은 검수 메모용으로 선택해서 사용하세요. 엑셀을 수정해도 EXE의 순서와 진도는 바뀌지 않습니다.

## 1. 시작부터 제출까지

1. Windows 10/11 x64에서 위 EXE를 내려받아 실행하세요. 이전 버전을 쓰던 분도 새 파일을 받으세요. 처음에는 인터넷으로 약 80MB를 설치합니다. Edge 또는 Chrome이 필요합니다.
2. 첫 화면에서 **자기 담당 하나**를 누르세요. 일반 연습부터 시작해 BASE와 CUE 파일럿으로 이어집니다. 배치명, 과제 번호, 조건은 자동으로 선택됩니다.
3. 안내 창에서 담당, 순번, 과제, 영상 번호와 회차 또는 행동 조건을 확인하세요. 한국어 지시를 읽고 **녹화 시작**을 누릅니다. 화면에 표시된 가상 정보만 입력하세요.
4. 과제를 제출하고 저장이 끝날 때까지 기다리세요. 다음 안내 창이 자동으로 열립니다. 다음 녹화는 직접 **녹화 시작**을 눌러야 시작됩니다. 진행 중에는 창을 옮기거나 크기를 조절하지 마세요.
5. 40회가 저장되면 자동으로 압축과 검증이 시작됩니다. **완료 안내에서 확인**을 누르면 내 ZIP이 있는 폴더가 열립니다. 이 파일 하나를 연구팀에 비공개로 전달하세요.

예를 들어 C는 S01 V074 일반 연습 1회차와 2회차를 마치면 S08 V008로 넘어갑니다. 일반 연습 12회가 끝나면 S02 V045 C1 포인터 이동 파일럿이 열립니다.

## 2. 중단과 이어하기

- **회차 사이**에 쉬려면 다음 과제 안내에서 **여기서 쉬기**를 누르세요.
- **녹화 중**에는 Esc를 누르면 현재 회차를 취소합니다. 저장된 이전 회차는 남습니다. 저장 중 강제 종료는 피하세요.
- 같은 PC에서 같은 Windows 계정으로 다시 열고 같은 담당을 누르세요. 예를 들어 1회차 저장 뒤 쉬었다면 동일한 세션의 2회차 안내가 열립니다. 미제출 회차는 처음부터 다시 합니다.
- 앱은 배정과 일치하는 제출 로그와 MP4의 SHA-256을 확인합니다. 파일 누락이나 손상으로 확인이 안 되는 첫 회차부터 진행합니다. 두 회차의 세션이 다르면 한 쌍으로 처리하지 않습니다. 이전 버전에서 아래 배치명으로 녹화한 파일도 조건이 일치하면 반영합니다.
- 다른 PC와 자동 동기화되지 않습니다. PC를 바꿀 때는 EXE를 닫고 아래 두 배치 폴더를 원래 구조 그대로 새 계정의 같은 경로에 복사한 후 저장 횟수를 확인하세요. 폴더를 옮기거나 이름을 바꾸면 진도가 달라질 수 있습니다.
- 파일럿 목록 갱신 오류가 뜨면 Excel에서 pilot_index.csv를 닫고 다시 실행하세요. **저장 횟수는 검수 통과 횟수와 다릅니다.** 영상의 과제 성공 여부와 실제 행동은 따로 검토하세요.

## 3. 담당별 배정

| 담당과 작업표 다운로드 | 일반 모드 ID × 2회 | BASE 파일럿 | CUE 파일럿 | 합계 ID | 녹화 횟수 |
|---|---:|---:|---:|---:|---:|
| [A.xlsx](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/team/A.xlsx) | 7 × 2 | 7 | 19 | 33 | 40 |
| [B.xlsx](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/team/B.xlsx) | 7 × 2 | 6 | 20 | 33 | 40 |
| [C.xlsx](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/team/C.xlsx) | 6 × 2 | 7 | 21 | 34 | 40 |

각자 S01부터 S20까지 과제마다 두 번씩 수행합니다. 일반 모드를 맡은 사람은 해당 과제의 파일럿을 맡지 않습니다. 각 C1~C6 조건은 한 사람당 3~4개입니다. 촬영 시간은 정해 두지 않습니다.

## 4. 담당자별 ZIP 전달

**이전 버전에서 이미 40회를 마쳤다면** 같은 PC와 Windows 계정에서 최신 EXE를 열고 기존 담당을 한 번 더 누르세요. 녹화 파일을 확인한 뒤 ZIP을 만듭니다. 녹화할 필요가 없습니다.

| 담당 | 전달할 파일 한 개 | Win+R로 열 수 있는 폴더 |
|---|---|---|
| A | `ChiCue_A_40_PRACTICE.zip` | `%LOCALAPPDATA%\ChiCue\outputs\delivery\A` |
| B | `ChiCue_B_40_PRACTICE.zip` | `%LOCALAPPDATA%\ChiCue\outputs\delivery\B` |
| C | `ChiCue_C_40_PRACTICE.zip` | `%LOCALAPPDATA%\ChiCue\outputs\delivery\C` |

- 각 ZIP에는 영상 40개, 원본 실행 로그 40개, `index.csv`, `pilot_index.csv`, `README_KO.txt`가 들어갑니다. 다른 담당자의 파일과 취소한 회차는 제외됩니다. 같은 과제를 재시도한 경우 진도에 반영된 회차만 들어갑니다. 다른 시도는 원본 폴더에 보관하세요.
- 받는 사람은 A·B·C별로 다른 폴더에 압축을 풀고 `index.csv`에서 순번별 영상과 로그 경로를 확인하세요. 영상 120개와 로그 120개가 세 ZIP에 나뉘어 있습니다. 같은 영상 번호의 일반 1·2회차는 서로 다른 녹화입니다.
- EXE는 로컬에 ZIP을 만들고 폴더를 엽니다. 파일은 암호화되지 않으며 외부로 자동 전송되지 않습니다. 공개 저장소에 올리지 말고 수신자에게만 권한을 준 공유 폴더 등으로 전달하세요.
- 압축이 중단되면 ZIP을 열어 둔 프로그램을 닫고 디스크에 영상 전체 크기만큼 여유 공간을 확보하세요. 원본을 그대로 둔 채 EXE를 다시 실행하고 같은 담당을 선택하세요. 정상 ZIP은 재사용하고, 누락되거나 손상되면 원본으로 다시 만듭니다. `.part` 임시 파일은 보내지 마세요.

## 5. 원본 백업과 PC 이동

Win+R을 누르고 `%LOCALAPPDATA%\ChiCue\outputs`를 입력하세요. 아래 두 폴더를 함께 보관하세요. 오프라인 ZIP 버전은 압축 해제 폴더의 outputs를 사용합니다. 영상과 로그는 공개 GitHub에 올리지 마세요.

| 담당 | 일반 연습 폴더 | 역할 파일럿 폴더 |
|---|---|---|
| A | `reproductions/batch-teamA_practice` | `human_roleplay_pilots/batch-teamA_role` |
| B | `reproductions/batch-teamB_practice` | `human_roleplay_pilots/batch-teamB_role` |
| C | `reproductions/batch-teamC_practice` | `human_roleplay_pilots/batch-teamC_role` |

각 실행 폴더의 `video.mp4`와 `run.json`을 함께 보관하고 파일럿 폴더의 `pilot_index.csv`도 백업하세요. 재시도 없이 완료하면 한 사람당 40쌍입니다.

## 자료 구분

이 배정은 세 사람이 여러 과제를 맡는 **신규 내부 연습**입니다. HUMAN은 녹화기 모드 이름입니다. 세 명의 반복 수행을 독립 참여자 20명의 자료로 집계할 수 없습니다. BASE와 CUE도 사람이 역할을 맡은 기록입니다. 과거 실험의 원본이나 실제 모델 실행 자료로 제출하지 마세요. [독립 참여자 녹화](../README.md)와 [실제 모델 실행](../../BATCH80.md)은 별도 절차를 따릅니다.

관리자가 빈 작업표를 다시 만들 때는 Python과 openpyxl을 설치하고 저장소 루트에서 `python windows/team/build.py`를 실행합니다. 기존 A·B·C 엑셀을 덮어쓰므로 진행 중인 파일은 다른 폴더에 보관하세요.
