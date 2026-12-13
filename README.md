# CrowEyes Image Viewer 2.4.0

**CrowEyes**는 Windows 10/11 x64용 이미지 뷰어입니다. 폴더에 있는 사진을 빠르게 넘겨 보다가 같은 화면에서 필요한 부분을 편집하고, 사진 속 글자를 검색하거나 여러 장에 나눠 인쇄할 수 있습니다.

[설치형 EXE](https://github.com/CrowScienceLab/CrowEyes/releases/download/v2.4.0/CrowEyes_Setup_2.4.0_Windows_x64.exe) · [무설치 ZIP](https://github.com/CrowScienceLab/CrowEyes/releases/download/v2.4.0/CrowEyes_Portable_2.4.0_Windows_x64.zip) · [Microsoft Store](https://apps.microsoft.com/detail/9NNHX36VPSQZ)

[2.4.0 릴리스](https://github.com/CrowScienceLab/CrowEyes/releases/tag/v2.4.0) · [2.4.0 소스 코드](https://github.com/CrowScienceLab/CrowEyes/tree/v2.4.0) · [English overview](RELEASE_NOTES_v2.4.0.md#english)

## 주요 기능

| 작업 | 할 수 있는 일 |
| --- | --- |
| 사진 탐색 | 썸네일이나 목록으로 폴더를 탐색하고, 파일 이름의 숫자 순서대로 정렬합니다. 화면 맞춤, 100% 보기, 슬라이드쇼, 이미지 비교를 지원합니다. |
| 편집과 저장 | 필요한 영역만 복사하거나 저장합니다. 크기·회전·반전·밝기·대비를 조절하고 글자, 도형, 형광펜, 모자이크를 적용합니다. 실행 취소와 다시 실행도 지원합니다. |
| 글자 인식과 검색 | 선택 영역의 글자를 인식합니다. 촬영일과 인식한 글자를 색인에 추가하면 파일 이름과 함께 검색할 수 있습니다. |
| 사진 정리 | Ctrl·Shift 또는 드래그로 여러 파일을 선택해 형식이나 이름을 한꺼번에 변경합니다. 같은 사진과 비슷한 사진을 찾고 Windows 숨김 속성을 관리합니다. |
| 인쇄 | 배율, DPI, 상하좌우 여백을 조절합니다. 큰 이미지는 미리보기에서 분할 위치를 확인하고 2장 또는 4장으로 나눠 출력합니다. |
| 사진 정보 | EXIF·GPS와 ICC 프로파일, 포인터 위치의 픽셀 색상을 확인합니다. C2PA 기록이 있으면 출처와 AI 생성 관련 선언을 확인할 수 있습니다. |

## 2.4.0에서 달라진 점

- **사진 위에서 바로 편집** — 원하는 위치를 클릭해 글자를 입력합니다. 글자와 도형을 개별 선택해 이동·회전·반전하거나 크기를 바꿀 수 있습니다. Shift를 누르면 정원, 정사각형, 직선도 쉽게 그릴 수 있습니다.
- **크기와 파일 용량 조절** — 가로·세로 픽셀이나 배율을 직접 입력하거나 70%·50%·35%를 선택합니다. JPEG·WebP·AVIF는 로그 슬라이더나 숫자 입력으로 최대 용량을 0~10 MB에서 지정합니다. 0은 제한 해제이며 설정은 이번 저장에만 적용됩니다.
- **회전과 영역 복사** — 원하는 각도를 소수점 둘째 자리까지 입력해 미리 봅니다. 영역 복사 시 선택 테두리와 픽셀 크기가 표시됩니다.
- **좁은 창에서도 한 줄로** — 파일 목록 헤더와 편집 메뉴를 각각 한 줄로 정리했습니다. 휠로 편집 옵션을 이동해도 저장·적용·닫기 버튼은 오른쪽에 남습니다.
- **오류 수정** — 입력 중 Ctrl+Z가 사진 편집을 취소하던 문제, 회전한 글자의 크기를 바꾸면 위치가 밀리던 문제, 16비트 흑백 PNG의 밝은 부분이 흰색으로 뭉개지던 문제를 고쳤습니다.

**저장 전 참고**  고해상도 사진이 축소 미리보기로 열리면 편집과 저장에도 미리보기 해상도가 사용됩니다. 원본 해상도로 형식을 바꾸려면 일괄 변환을 사용하세요. 사본을 저장하면 글자와 도형이 이미지에 합쳐집니다.

## 설치와 업데이트

- **설치형**은 Setup EXE를 실행합니다. 기존 GitHub 설치형을 업데이트할 때도 같은 파일을 사용합니다.
- **무설치형**은 ZIP 전체를 새 폴더에 풀고 `CrowEyes.exe`를 실행합니다. `_internal` 폴더를 실행 파일과 함께 두세요.
- **Microsoft Store 설치형**은 Store에서 업데이트합니다. GitHub 설치형과 무설치형은 GitHub만 확인합니다. 두 곳의 공개 시점은 다를 수 있습니다.

[SHA-256 체크섬](https://github.com/CrowScienceLab/CrowEyes/releases/download/v2.4.0/SHA256SUMS.txt)으로 설치 파일과 ZIP의 무결성을 확인할 수 있습니다.

시작할 때 업데이트를 확인하는 기능은 기본으로 켜져 있으며 설정에서 끌 수 있습니다. Store에서 설치하면 첫 실행 때 바탕화면 바로가기 추가 여부를 선택할 수 있습니다. 기존 Windows 기본 앱 선택은 유지됩니다.

## 지원 형식과 개인정보

- RAW 파일은 카메라가 저장한 내장 미리보기를 표시합니다. HEIC·HEIF는 Windows 코덱, EPS는 별도의 Ghostscript가 필요합니다.
- OCR 색인은 기기에 저장되며 앱에서 삭제할 수 있습니다. Windows 파일 숨김 속성을 사용해도 파일이 암호화되지는 않습니다.
- 기기 내 성인 콘텐츠 필터는 기본으로 꺼져 있습니다. 필터는 사진과 판정 결과를 외부로 보내지 않으며 잘못 판정할 수 있습니다. C2PA 기록이 없으면 기록만으로 AI 생성 여부를 판단할 수 없습니다.

제작 **Crow Science Lab** · [빌드 안내](https://github.com/CrowScienceLab/CrowEyes/blob/v2.4.0/docs/BUILD_V2.md) · [개인정보](PRIVACY.md) · [라이선스](THIRD_PARTY_NOTICES.md) · [Windows 실행 안내](WINDOWS_SECURITY.md)
