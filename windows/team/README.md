# 세 명이 나눠서 하는 Windows 녹화 연습

[ChiCue.exe 받기](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/ChiCue.exe) · [설치와 조건별 행동 설명](../README.md) · [전체 배정표](assignments.csv)

세 사람이 서로 다른 담당 A, B, C를 정하세요. **최신 ChiCue.exe 하나만 있으면 됩니다.** 배정표가 프로그램에 들어 있습니다. 엑셀은 검수 메모용으로 선택해서 사용하세요. 엑셀을 수정해도 EXE의 순서와 진도는 바뀌지 않습니다.

## 1. 시작부터 제출까지

1. Windows 10/11 x64에서 위 EXE를 내려받아 실행하세요. 이전 버전을 쓰던 분도 새 파일을 받으세요. 처음에는 인터넷으로 약 80MB를 설치합니다. Edge 또는 Chrome이 필요합니다.
2. 첫 화면에서 **자기 담당 하나**를 누르세요. 일반 연습부터 시작해 BASE와 CUE 파일럿으로 이어집니다. 배치명, 과제 번호, 조건은 자동으로 선택됩니다.
3. 안내 창에서 담당, 순번, 과제, 영상 번호와 회차 또는 행동 조건을 확인하세요. 한국어 지시를 읽고 **녹화 시작**을 누릅니다. 화면에 표시된 가상 정보만 입력하세요.
4. 과제를 제출하고 저장이 끝날 때까지 기다리세요. 다음 안내 창이 자동으로 열립니다. 다음 녹화는 직접 **녹화 시작**을 눌러야 시작됩니다. 진행 중에는 창을 옮기거나 크기를 조절하지 마세요.
5. 40회가 모두 저장되면 완료 안내가 뜹니다. 같은 담당을 다시 선택해도 완료된 과제를 반복하지 않습니다.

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

## 4. 저장 결과 확인

Win+R을 누르고 `%LOCALAPPDATA%\ChiCue\outputs`를 입력하세요. 아래 두 폴더를 함께 보관하세요. 오프라인 ZIP 버전은 압축 해제 폴더의 outputs를 사용합니다. 영상과 로그는 공개 GitHub에 올리지 마세요.

| 담당 | 일반 연습 폴더 | 역할 파일럿 폴더 |
|---|---|---|
| A | `reproductions/batch-teamA_practice` | `human_roleplay_pilots/batch-teamA_role` |
| B | `reproductions/batch-teamB_practice` | `human_roleplay_pilots/batch-teamB_role` |
| C | `reproductions/batch-teamC_practice` | `human_roleplay_pilots/batch-teamC_role` |

각 실행 폴더의 `video.mp4`와 `run.json`을 함께 보관하고 파일럿 폴더의 `pilot_index.csv`도 포함하세요. 재시도 없이 완료하면 한 사람당 40쌍입니다.

## 자료 구분

이 배정은 세 사람이 여러 과제를 맡는 **신규 내부 연습**입니다. HUMAN은 녹화기 모드 이름입니다. 세 명의 반복 수행을 독립 참여자 20명의 자료로 집계할 수 없습니다. BASE와 CUE도 사람이 역할을 맡은 기록입니다. 과거 실험의 원본이나 실제 모델 실행 자료로 제출하지 마세요. [독립 참여자 녹화](../README.md)와 [실제 모델 실행](../../BATCH80.md)은 별도 절차를 따릅니다.

관리자가 빈 작업표를 다시 만들 때는 Python과 openpyxl을 설치하고 저장소 루트에서 `python windows/team/build.py`를 실행합니다. 기존 A·B·C 엑셀을 덮어쓰므로 진행 중인 파일은 다른 폴더에 보관하세요.
