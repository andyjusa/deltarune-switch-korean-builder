# DELTARUNE Switch Korean Builder

사용자가 직접 추출한 **Nintendo Switch판 DELTARUNE v1.09 RomFS**에 공개 한국어 패치를 로컬로 이식해 Atmosphere LayeredFS 패키지를 만드는 도구입니다.

이 저장소에는 게임 파일, 번역문, 폰트, 음성, 영상, NSP/NCA, 키가 포함되지 않습니다. 빌드할 때 다음 원 배포처에서 자동으로 내려받습니다.

- [DELTARUNE 비공식 한국어 패치](https://github.com/newhajinyoon/deltarunekr) v2.1.6
- 같은 제작자가 공개한 UTMT 임포트 에셋
- [UndertaleModTool](https://github.com/UnderminersTeam/UndertaleModTool) CLI v0.9.1.2

## 요구 사항

- macOS 또는 x86_64 Linux
- Python 3.11 이상 또는 [uv](https://docs.astral.sh/uv/)
- 사용자가 합법적으로 추출한 US Switch판 v1.09의 **병합 RomFS**
- 약 4GB 이상의 임시 여유 공간

RomFS에는 다음 파일이 있어야 합니다.

```text
game.win
chapter1_switch/game.win
chapter2_switch/game.win
chapter3_switch/game.win
chapter4_switch/game.win
chapter5_switch/game.win
```

PC판 `game.win`은 바이너리와 플랫폼 자산 구성이 달라 사용할 수 없습니다.

Apple Silicon Mac에서는 공식 UTMT CLI가 x86_64 바이너리이므로 Rosetta 2가 필요합니다.

## 한 번에 빌드

```bash
./build.sh --romfs "/path/to/merged-v1.09-romfs"
```

첫 실행은 공개 패치·에셋·UTMT를 자동 다운로드하고 체크섬을 검증합니다. 결과는 다음에 생성됩니다.

```text
dist/deltarune-korean-switch-v109/
dist/deltarune-korean-switch-v109.zip
```

ZIP 안의 `atmosphere` 폴더를 SD 카드 최상위에 병합합니다.

기존 결과를 교체하려면 `--force`를 사용합니다.

```bash
./build.sh --romfs "/path/to/romfs" --force
```

## 입력 RomFS 추출

이 도구는 원작을 다운로드하거나 DRM을 우회하지 않습니다. 본인이 소유한 Switch판의 Base와 v1.09 업데이트를 합쳐 RomFS로 덤프해야 합니다. 키나 NSP를 저장소 또는 이슈에 업로드하지 마세요.

## 검증 범위

- 지원 버전의 원본 `game.win` 6개 SHA-256 확인
- UTMT를 통한 생성 결과 6개 재파싱
- Chapter 1–5 한국어 JSON 파싱
- 다운로드 체크섬 및 최종 ZIP CRC 검사
- 결과물에서 NSP/NCA/티켓/키 확장자 차단

이는 정적·구조적 검증입니다. Switch 실기에서 전 구간 동작이 수학적으로 보장되는 것은 아닙니다.

## 라이선스와 권리

이 저장소의 빌더 코드는 MIT 라이선스입니다. 자동 다운로드되는 한국어 패치와 에셋은 해당 제작자의 이용 안내를 따르며 MIT 대상이 아닙니다. DELTARUNE 원작의 권리는 DELTARUNE Team에 있습니다. 생성된 전체 `game.win`이 포함된 ZIP은 개인용으로만 사용하고 공개 재배포하지 마세요.
