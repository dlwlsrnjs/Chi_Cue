# 세 명이 나눠서 하는 Windows 녹화 연습

[ChiCue.exe 받기](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/ChiCue.exe) · [설치와 조건별 행동 설명](../README.md) · [전체 배정표](assignments.csv)

세 사람이 A, B, C 중 서로 다른 글자를 하나씩 고른 뒤 아래에서 자기 파일만 내려받으세요. 진행 상황은 각자 저장한 엑셀에서 관리합니다. EXE와 자동 연동되지 않습니다.

| 담당과 작업표 다운로드 | 일반 모드 ID × 2회 | BASE 파일럿 | CUE 파일럿 | 합계 ID | 녹화 횟수 |
|---|---:|---:|---:|---:|---:|
| [A.xlsx](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/team/A.xlsx) | 7 × 2 | 7 | 19 | 33 | 40 |
| [B.xlsx](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/team/B.xlsx) | 7 × 2 | 6 | 20 | 33 | 40 |
| [C.xlsx](https://raw.githubusercontent.com/dlwlsrnjs/Chi_Cue/main/windows/team/C.xlsx) | 6 × 2 | 7 | 21 | 34 | 40 |

각자 S01부터 S20까지 과제마다 두 번씩 수행합니다. 일반 모드를 맡은 사람은 해당 과제의 파일럿을 맡지 않습니다. 각 C1~C6 조건은 한 사람당 3~4개입니다. 촬영 시간은 정해 두지 않습니다.

## 작업표 한 줄씩 진행하기

1. Windows에서 EXE를 실행하고 첫 설치를 마칩니다. 작업표를 위에서부터 진행하세요. H열 **열기**로 한국어 지시문을 미리 확인할 수 있습니다. 녹화 중에는 다른 창으로 전환하지 마세요.
2. 초록색 **HUMAN** 행은 B열의 배치명(예를 들어 A는 `teamA_practice`)을 입력하고 **연구자용 · 별도 파일럿**을 해제합니다. D열 과제 번호를 고르고 안내 확인 후 **과제 안내 보기 → 녹화 시작**을 누릅니다. 평소대로 수행하고 제출합니다. 이어서 두 번째 회차까지 마치면 같은 ID의 두 행이 끝납니다. 재실행하지 마세요.
3. 일반 모드를 모두 마친 뒤 **BASE 또는 C1~C6** 행으로 넘어갑니다. 배치명을 해당 행 값(예를 들어 A는 `teamA_role`)으로 바꾸고 **연구자용 · 별도 파일럿**을 체크하세요. D열 과제와 E·F열의 영상 번호 및 조건을 함께 확인합니다. 화면의 행동 안내를 따라 한 번 수행하고 제출합니다. 다음 행은 EXE를 새로 실행합니다.
4. 저장 후 I열 상태를 **녹화함**으로 바꾸고 J열에 실행 폴더 이름을 적습니다. 영상 재생, 과제 성공 여부와 로그의 과제·조건·회차를 확인한 뒤 **완료**로 변경합니다. 이상이 있으면 **재확인**을 고르고 K열에 사유와 재촬영 기록을 남기세요. 기존 파일은 보존합니다. 상단에 완료·남은 횟수가 계산됩니다.
5. 직접 내려받은 EXE 기준으로 Win+R에서 `%LOCALAPPDATA%\ChiCue\outputs`를 엽니다. 아래 두 폴더와 작성한 엑셀을 담당자별로 묶어 팀의 접근 제한된 저장소에 전달합니다. 영상과 로그는 공개 GitHub에 올리지 마세요.

| 담당 | 일반 연습 폴더 | 역할 파일럿 폴더 |
|---|---|---|
| A | `reproductions/batch-teamA_practice` | `human_roleplay_pilots/batch-teamA_role` |
| B | `reproductions/batch-teamB_practice` | `human_roleplay_pilots/batch-teamB_role` |
| C | `reproductions/batch-teamC_practice` | `human_roleplay_pilots/batch-teamC_role` |

각 실행 폴더의 `video.mp4`와 `run.json`을 함께 보관하고 파일럿 폴더의 `pilot_index.csv`도 포함하세요. 재시도 없이 완료하면 한 사람당 40쌍입니다.

## 자료 구분

이 배정은 세 사람이 여러 과제를 맡는 **신규 내부 연습**입니다. HUMAN은 녹화기 모드 이름입니다. 세 명의 반복 수행을 독립 참여자 20명의 자료로 집계할 수 없습니다. BASE와 CUE도 사람이 역할을 맡은 기록입니다. 과거 실험의 원본이나 실제 모델 실행 자료로 제출하지 마세요. [독립 참여자 녹화](../README.md)와 [실제 모델 실행](../../BATCH80.md)은 별도 절차를 따릅니다.

관리자가 빈 작업표를 다시 만들 때는 Python과 openpyxl을 설치하고 저장소 루트에서 `python windows/team/build.py`를 실행합니다. 기존 A·B·C 엑셀을 덮어쓰므로 진행 중인 파일은 다른 폴더에 보관하세요.
