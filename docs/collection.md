# Motion Lab 수집과 유지 관리

Motion Lab은 공개 원본에서 확인한 코드·색상·이미지와 검토한 레퍼런스를 보관합니다. 현재 수량은 `python -m motionlab stats` 또는 `data/catalog.json`의 `stats`에서 확인합니다. 원본 라이선스와 검토 근거는 레코드 및 `data/upstream/`에 보존합니다.

## 로컬 실행과 재생성

프로젝트 폴더에서 실행합니다. 빌드와 로컬 인터페이스는 Python 3.10+ 표준 라이브러리와 SQLite FTS5만 사용하며 API 키가 필요 없습니다.

```sh
python scripts/build.py
python scripts/verify_catalog.py
python -m motionlab serve --port 8787
```

홈은 `http://127.0.0.1:8787/`, 자료 탐색은 `http://127.0.0.1:8787/library.html`, 저장소형 탐색은 `http://127.0.0.1:8787/repository`입니다. 서버는 루프백에만 바인딩합니다. CLI·HTTP·MCP 연결 방법과 조회 스키마는 [인터페이스](interfaces.md)에 있습니다.

빌드는 보존한 입력·고지·검증 근거만 읽어 카탈로그, SQLite DB와 `dist/`의 검색 목록, 별칭, 컬렉션, `llms.txt`를 생성합니다. 원격 요청과 원본 실행 없이 재생성할 수 있는 전체·경량 카탈로그, 통계, 컬렉션과 SQLite DB는 Git에서 제외합니다. 로컬 CLI·MCP를 처음 쓰기 전에 빌드하세요. 로컬 빌드가 어려우면 배포된 JSON을 사용합니다. 자체 제작 항목의 출처는 코드와 라이선스를 제공하는 개별 공개 API입니다.

웹은 `dist/catalog-browse.json`을 읽고 상세 원문이 필요할 때 `dist/catalog-details/`에서 가져옵니다. 상세 파일 하나에는 코드·고지·변형·검토 근거가 최대 512 KiB, 64개 항목까지 들어갑니다. 이 두 출력과 홈 전환 데이터 `dist/home-transition.json`도 빌드로 생성하며 Git에서 제외합니다.

사이트는 Cloudflare Workers Static Assets와 D1을 사용하며 아래 Cloudflare 배포 절차로 갱신합니다. `scripts/site_files.py`는 공개 `dist/` 파일 목록과 진입 리다이렉트를 관리합니다. 파일 링크·숨김 파일·프로젝트 밖 경로를 차단하며, 기존 `/dist/index.html#library` 주소를 유지합니다.

같은 빌드에서 `README.md`와 `README-KO.md`의 수량 요약 및 공통 원형 그래프 `docs/assets/catalog-composition.svg`도 갱신합니다. 그래프는 대표 탐색 항목의 모션·디자인·레퍼런스 수량을 사용하며 별칭과 보존 원본 변형을 추가로 계산하지 않습니다. README의 자동 생성 마커 밖 문장은 유지합니다. 현재 SQLite 통계로 문서와 그래프만 갱신하려면 `python scripts/readme_assets.py`를 실행합니다. 외부 차트 서비스나 추가 Python 패키지는 필요하지 않습니다.

홈페이지 구성 그래프의 수량과 비율은 같은 빌드에서 생성하는 작은 `dist/catalog-stats.json`을 사용합니다. 전체 카탈로그와 일치하는지 배포 전 검증하므로 자료가 늘어나면 README와 홈페이지가 같은 기준으로 갱신됩니다.

## 입력과 근거

getdesign.md는 [VoltAgent 공개 저장소](https://github.com/VoltAgent/awesome-design-md)의 고정 커밋에서 MIT로 공개한 `DESIGN.md`를 문서당 `design-system` 한 건으로 수록합니다. `data/upstream/expansion12-getdesign/`에는 원문·고지, 출처 분류(`snapshot.json`), 주제와 그리드·모션의 원문 근거(`classification-review.json`), 검수 결과(`review.json`)를 보존합니다. `python -B scripts/import_getdesign.py`로 입력을 재생성하고, `--check`로 기존 입력과 일치하는지 오프라인 검증합니다.

별도로 채택한 공개 카탈로그 항목은 `public-links-review.json`에 접근·이용 조건·중복 검토 근거를 보관합니다. `python -B scripts/import_getdesign_links.py`로 공개 링크와 자체 분류만 재생성하고, `--check`로 확인합니다. 라이브러리에서 이 항목을 열면 카탈로그의 공개 소개 페이지로 이동할 수 있습니다.

| 역할 | 파일 |
| --- | --- |
| 초기 원본·레퍼런스·자체 예제 | `data/imported-items.json`, `research-sources.json`, `jtech-items.json`, `glsl-items.json`, `manual-items.json` |
| CSS·SVG·색상 추가 입력 | `data/expanded-assets.json`, `css-wave-items.json`, `vector-wave-items.json`, `color-wave-items.json` |
| 모션·디자인·소재·추가 형상 | `data/phase2-motion-items.json`, `phase2-design-items.json`, `phase2-material-items.json`, `phase2-game-design-items.json` |
| 12,000개 확장 입력 | `data/expansion12-motion-items.json`, `expansion12-pattern-items.json`, `expansion12-vector-items.json`, `expansion12-material-items.json`, `expansion12-shape-items.json`, `expansion12-openmoji-items.json`, `expansion12-ctrlv-items.json`, `expansion12-motion-reserve-items.json` |
| Grok 후보의 검증된 실제 에셋 | `data/expansion12-grok-items.json`, `data/grok-import-report.json` |
| Promptfilm의 검토된 구성요소 | `data/expansion12-promptfilm-items.json`, `data/promptfilm-import-report.json` |
| 신규 112개 후보의 검증 결과·채택 에셋 | `data/discovery-import-report.json`, `data/expansion12-discovery-items.json` |
| 신규 레퍼런스와 분류·독립 미리보기 | `data/discovery-reference-items.json`, `data/reference-review-discovery.json` |
| Whitespace 개별 실험·MIT 원문 및 독립 미리보기 | `data/whitespace-source-items.json`, `data/whitespace-reference-items.json`, `data/reference-review-whitespace.json` |
| Lucian 신규 UX/UI 및 애니메이션 아이콘 | `data/expansion12-lucian-update-items.json`, `data/expansion12-lucian-icons-items.json` |
| 기존 출처의 후속 갱신 | `data/expansion12-source-refresh-items.json`, `data/source-refresh-reference-items.json`, `data/reference-review-source-refresh.json` |
| 2026-11-03 출처 재검토·신규 소스 | `data/refresh-november-items.json`, `data/source-refresh-report-20261103.json` |
| 원본 변형 병합 정책 | `data/consolidation-policy.json` |
| 레퍼런스 분류·독립 미리보기 | `data/reference-review-cha.json`, `reference-review-sources.json` |
| 접근 불가 레퍼런스 제외 정책 | `data/reference-removals.json` |
| 전체 링크 점검과 정리 결과 | `data/link-audit-report.json` |
| 고정 원본·라이선스·정책·해시·검토 근거 | `data/upstream/` |

입력의 원본 ID·코드·색상·출처·고지를 유지합니다. JSON은 LF로 생성하며 `.gitattributes`는 upstream 원본에 줄바꿈 변환을 적용하지 않습니다. 원본·라이선스·근거 파일이 사라지거나 고정된 해시가 바뀌면 빌드 또는 검증이 실패합니다. 각 검증 JSON은 검사한 카탈로그와 입력 해시에 연결된 기록이므로 당시 범위와 날짜를 읽어야 합니다.

`data/upstream/`의 README, LICENSE, 약관 및 스토리보드는 출처 근거입니다. 프로젝트 안내 문서와 달리 제거하거나 편집하면 원본 검증과 이용 조건 추적이 깨질 수 있습니다.

신규 후보의 채택 목록은 `data/upstream/expansion12-discovery/accepted-manifest.json`입니다. `python scripts/import_discovery.py`는 보존된 원문·줄 범위·권리 고지·해시를 검증한 뒤 에셋 입력을 동일하게 재생성합니다. 이어서 위 빌드와 검증을 실행합니다. 이 과정은 네트워크를 사용하거나 보관 원문을 실행하지 않습니다. 저장 소스에는 `sourceReview`가 필수이며, 기존 네이티브 GLSL 재생 경로로 우회할 수 없습니다. 코드 탭은 원문을 그대로 제공하며, 전체 라이선스는 별도 라이선스 탭과 원본 레코드에 함께 보존합니다.

Lucian UX/UI 자료는 사이트와 GitHub를 같은 출처로 취급하고, 각 컴포넌트의 실제 CSS·DOM·상태 흐름을 검토해 한 항목씩 분할합니다. `python scripts/import_discovery.py --collection lucian`은 `data/upstream/expansion12-lucian-uxui/accepted-manifest.json`에서 입력을 재생성합니다. 전체 HTML 원문과 MIT 고지를 보존하며, 공통 `src/tokens.css`는 별도 의존성입니다. 로컬 미리보기는 독립 CC0 개념도이며 원문 HTML/JS는 실행하지 않습니다. 로그인·결제·권한·업로드 등은 프런트엔드 데모이므로 실제 서비스 기능으로 해석하지 않습니다. 개별 채택·제외 근거는 `data/lucian-import-report.json`에 기록합니다.

후속 UX/UI는 `--collection lucian-updates`, 아이콘은 `--collection lucian-icons`로 재생성합니다. 기존 196개 UX/UI 원문은 고정 버전을 유지하며 신규 컴포넌트만 추가합니다. 아이콘 하나의 형상·포즈·상태·모션 정의를 한 자료로 묶고, 테마나 프레임은 별도 자료로 세지 않습니다. 실제 형상과 모션 데이터에서 변환한 SVG는 `source-adaptation`으로 표시하고 원본 MIT 고지와 출처를 유지합니다. 독립 CC0 개념도와 구분하며 원본 JavaScript 및 공통 런타임은 실행하지 않습니다. 보간·상태·효과의 재현 한계는 각 항목에 명시합니다. 원본 브랜드 아트와 설치용 외부 SKILL은 포함하지 않습니다. 후속 검토 결과는 `data/lucian-update-report.json`, 아이콘 검토는 `data/lucian-icons-import-report.json`에 보존합니다.

Whitespace는 개별 실험을 단위로 분류합니다. MIT가 확인된 Jungle Cursor Canopy는 상태를 공유하는 하나의 씬이므로 완결된 HTML 원문 한 항목을 보존하고, 잎 생성·바람·압력 반응·전환·입자를 구성 요소로 분석합니다. `python scripts/import_discovery.py --collection whitespace`로 고정 원문에서 재생성합니다. 나머지 작품은 원문 재배포 권한을 확인하지 못했으므로 개별 링크·자체 요약·별도 CC0 개념도로 제공합니다. 유료 상품의 소스·영상·이미지·모델·음성은 복제하지 않으며 녹음이나 마이크 권한을 사용하지 않습니다. 원작 실행에 필요한 실험적 브라우저 기능과 로컬 개념도의 차이는 항목별 근거와 제한 사항에서 확인합니다. 채택 결과와 검증 범위는 `data/whitespace-import-report.json`에 기록합니다.

전체 링크 점검 결과는 `data/link-audit-report.json`에 검사 날짜와 카탈로그 해시를 함께 기록합니다. 일반 브라우저에서도 확인할 수 없고 공개 원본 대체 경로가 없는 레퍼런스는 제외 정책으로 사이트·CLI·API·MCP에서 제거합니다. 자동 수집 차단이나 일시적인 요청 실패는 원본 삭제와 구분하며, 공개된 동일 원본이 확인되면 출처를 복구합니다. 삭제 결정과 당시 원본 기록은 감사 근거로 보존합니다.

## 기존 출처의 업데이트 검토

[갱신 요약](../data/source-refresh-report.json)에 신규·변형·갱신·제외 ID와 전수조사 범위를 기록합니다. 출처 감사 폴더의 취득용 원문 사본을 비공개 압축본으로 옮긴 경우에도 [증거 인덱스](../data/review-evidence-index.json)의 원래 경로와 SHA256으로 찾을 수 있습니다. 채택한 원본·고지·의존 파일은 재빌드 경로에 그대로 보존합니다.

`python scripts/source_inventory.py --date YYYY-MM-DD --output 새-검수-경로/inventory.json`으로 대표 항목과 보존 변형을 포함한 출처 목록을 고정합니다. 과거 검수 파일을 덮어쓰지 않습니다. 커밋이 다른 저장소는 전체 트리의 실제 소스 변경을 확인하고, 웹 출처는 공식 목록·개별 원본·팩 해시를 비교합니다. 홈페이지 응답 성공, 파일명 변경이나 문서 수정만으로 신규 에셋을 계산하지 않습니다. 확인 범위와 접근 제한은 `data/upstream/source-refresh-20261026/`의 출처별 판정에 기록했습니다.

채택한 후속 자료는 `python scripts/import_discovery.py --collection source-refresh`로 오프라인 재생성합니다. 원본과 고지는 `data/upstream/expansion12-source-refresh/`에 보존합니다. 이식본은 원저작권자의 조건까지 확인하며, 재배포가 제한된 원문은 저장하지 않습니다. 레퍼런스의 독립 개념도와 실행하지 않은 소스의 설명은 실제 원작 재생 검증과 구분합니다. 원본이나 개념도의 동시 실행 상한은 1개입니다.

2026-11-03 검토의 신규 소스는 `python -B scripts/import_discovery.py --collection refresh-november`로 재생성합니다. 채택 매니페스트와 원본·고지는 `data/upstream/expansion12-refresh-november/`, 출처별 변경·제외·접근 제한 판정은 `data/upstream/source-refresh-20261103/`에 있습니다. 기존 13개 자료의 갱신은 ID를 유지하며 기존 입력에 반영했습니다. [이번 갱신 기록](../data/source-refresh-report-20261103.json)은 조사 범위, 신규 ID, 중복 검사와 검증 결과를 해당 카탈로그 해시에 연결합니다. 검색 결과에 노출된 후보와 실제 채택 자료를 구분하며, 다운로드가 제한되거나 작품 특징을 확인하지 못한 후보는 수량에 포함하지 않습니다.

2026-11-30에는 기준 출처 291곳을 확인하고 디자인 레퍼런스 233건을 추가했습니다. GitHub의 기본 브랜치와 변경 트리, 웹의 공식 목록과 개별 링크, 자체 공개 항목을 비교했습니다. 공개 목록에서 새로 확인한 항목과 게시일이 명시된 항목의 근거를 [11월 30일 갱신 기록](../data/source-refresh-report-20261130.json)에 보존합니다. `python -B scripts/import_refresh_references.py`로 신규 링크 입력을 오프라인에서 재생성하고 `--check`로 검증합니다. Mobbin과 Bounshy는 기존 ID에서 공식 페이지 또는 제작자가 연결한 데모로 열립니다.

3dtextures.me 후속 검수에서는 호출 제한 해제 후 공식 게시물 색인 16페이지를 다시 읽어 기존 736건의 주소와 WordPress ID를 모두 대조했습니다. 이전에 원본 확보가 보류된 Pine과 Walnut 재질은 공개 소개 페이지를 확인해 링크 레퍼런스로 수록했습니다. [후속 검수 기록](../data/3dtextures-followup-report-20261130.json)과 `python -B scripts/import_refresh_references.py --collection 3dtextures-followup-20261130 --check`로 검수 근거와 입력을 확인할 수 있습니다.

새 이미지 비교는 `scripts/duplicate_audit_incremental_images.py --candidates 후보.json --baseline-features 이전-특징.json.gz --output 결과.json`으로 수행합니다. 각 후보는 `record`와 작업 파일의 `workImagePath`를 제공하며 SHA256이 일치해야 합니다. 기존 파일 해시를 전부 검증한 뒤 새 자료와 기존 자료, 새 자료끼리만 비교합니다. D4 방향·반사 및 위치 구조 검사는 후보 선별용이며, 색상·풍화만 다른 재질은 원본을 보존한 하나의 변형 묶음으로 검토합니다. 이 이미지 분석에만 NumPy와 Pillow가 필요합니다. 일반 빌드·CLI·MCP에는 추가 패키지가 필요 없습니다.

### 2026-12-07 기존 출처 점검

[갱신 보고서](../data/source-refresh-report-20261207.json)와 [점검 전 출처 목록](../data/upstream/refresh-20261207/coverage.json)은 대표 항목과 보존 변형을 포함합니다. [GitHub 비교](../data/upstream/refresh-20261207/github.json)는 한국 시간 12월 7일까지의 기본 브랜치 변경을, [웹 점검](../data/upstream/refresh-20261207/web.json)은 공식 목록과 개별 자료의 확인 범위를 기록합니다. [기존 링크 대조](../data/upstream/refresh-20261207/registered-links.json)는 고정 커밋의 트리에서 실제 파일 경로를 대조한 결과와 일부 개별 페이지 응답을 담습니다. 수집이 제한된 출처, 게시일 미상 자료와 확인이 필요한 변형은 새 게시물로 단정하지 않습니다.

이번 수록분에는 11월 점검 때 보류했던 전환 셰이더와 기존 예제집의 미수록 자료도 포함됩니다. [수록 기준과 제외 내역](../data/upstream/refresh-20261207/collection-decisions.json)에 비교 기준을 기록했습니다. 기존 자료의 고정 버전과 고지는 보존합니다. Animation Handbook은 각 예제의 인라인 스크립트를, GL Transitions는 전환 함수와 원본 주석을 담습니다. 미리보기는 원본 실행 없이 작동 원리를 설명하는 개념도입니다. 별도 사용 조건이 있는 라이브러리와 공개 갤러리는 자체 분류 및 소개와 개별 링크만 제공합니다.

같은 갤러리의 개별 문서는 프로젝트 단위로 집계합니다. 이번 정규화로 점검 전의 출처 키 360개가 265개 프로젝트로 묶였습니다. 개별 주소와 원래 식별자는 유지합니다. [파일 변경 대조표](../data/upstream/refresh-20261207/path-changes.json)에서 이전 수록 경로 중 수정된 226개와 사라진 1개, 신규 파일과 새 항목의 대응 관계를 확인할 수 있습니다. 파일 변경만으로 이미 수록한 구간이나 그래픽이 바뀌었다고 판단하지 않습니다.

다음 명령은 보존한 근거로 입력을 재생성하거나 대조합니다. 이후 일반 빌드와 카탈로그 검증을 실행합니다.

```sh
python -B -X utf8 scripts/import_discovery.py --collection refresh-december
python -B -X utf8 scripts/import_refresh_references.py --collection refresh-20261207 --check
python -B -X utf8 scripts/import_dec_motion_refs.py --check
python -B -X utf8 scripts/import_dec_web_refs.py --check
```

## 저장 공간과 수집 캐시

채택한 원본, 전체 고지, 현재 입력이 참조하는 증빙은 `data/upstream/`에 보존합니다. 사이트에서 사용하는 JPEG는 `dist/assets/materials/`를 기준으로 삼으며 같은 미리보기를 upstream에 다시 복사하지 않습니다. 원본과 배포 JPEG가 같아 보여도 원본 영수증이 가리키는 파일을 삭제하거나 재인코딩하지 않습니다.

`exa-results/`는 수집과 검수의 임시 작업 공간입니다. 수집을 마치면 채택 입력·원본·권리 증빙·최종 판정을 먼저 확정하고, 필요한 근거를 보존한 뒤 카탈로그 사본과 재생성 가능한 개별 렌더를 정리합니다. 최종 검수 시트, 권리 원문, 현재 항목이 참조하는 검수 파일과 미검토 후보는 단순 캐시로 취급하지 않습니다. 전체 카탈로그, 컬렉션 JSON 및 배포 이미지는 웹·정적 AI 인터페이스가 사용하므로 유지합니다.

기존 보관 위치와 정리 이력은 [보관 영수증](../data/storage-retention.json)에 있습니다. `duplicate` 항목의 과거 경로는 `replacementPath`에 있는 동일 SHA256 파일로 확인합니다. `derived-cache`는 재생성 가능한 작업 사본을 정리한 기록입니다. `rejected-candidate`는 최종 제외된 이미지 원본을 퇴역시킨 기록이며, 출처 URL·원본 해시·제외 판정·시각 특징·검수 이미지가 남습니다. 과거 보고서는 당시 원본 경로와 해시를 그대로 유지하며, 현재 원본이 남아 있다는 의미로 해석하지 않습니다. 권리나 원본 식별이 보류된 항목, 작은 SVG 기하 증빙은 별도로 보존합니다.

제외된 소재의 검수 JPEG는 `data/upstream/expansion12-materials/retired-review/`에, 현재 CtrlV 자료의 검수 PNG는 `data/upstream/expansion12-ctrlv/preview-proof/`에 보관합니다. 캐시에서 옮긴 파일은 같은 바이트와 SHA256을 유지합니다. 영수증의 `evidencePromotions`와 `metadataMigrations`로 과거 경로를 새 경로에 연결하므로 새 클론과 휴대용 패키지에서도 검수 근거를 확인할 수 있습니다.

다음 확장에서는 새 후보의 원본 해시와 ID를 보관 영수증의 제외 기록에도 대조해 이미 제외한 자료를 다시 수집하지 않습니다. 시각 특징은 후보를 거르는 보조 정보이며 유일성 증명이 아닙니다. 제외 판정을 재검토하려면 공개 원본을 다시 취득하고 작품별 권리·기존 에셋과의 유사를 새로 검증해야 합니다. 정리 이후에도 로컬 빌드, 카탈로그 검증과 휴대용 패키지에서의 독립 재빌드를 통과해야 합니다.

완료된 검수의 로컬 증거 압축본은 `.review-evidence/`에 보관하고 [증거 인덱스](../data/review-evidence-index.json)로 조회합니다. 원장에 남은 `.cache/`·`exa-results/`·`.vsf/` 경로는 검수 당시의 위치이며, 인덱스의 원래 경로와 SHA256으로 압축본의 파일을 찾습니다. 같은 과거 경로의 여러 수정본은 해시로 구분합니다. ZIP 내부 `manifest.json`에도 파일 목록이 있고, 실제 바이트는 인덱스의 `memberRule` 위치에 중복 없이 저장합니다. 서명·원본 응답·검수 캡처·이전 조사 후보는 보존하며, 원장 자체와 기존 카탈로그 해시는 바꾸지 않습니다. 이 로컬 압축본은 Git과 공개 패키지에 포함하지 않으며 사이트·재빌드는 `data/`의 채택 입력과 원본으로 실행합니다. 정리 결과는 [검수 작업 정리 기록](../data/review-cleanup.json)에 남깁니다.

과거 대용량 파일의 Git 이력 정리는 [이력 정리 영수증](../data/history-retention.json)에 별도로 기록합니다. 현재 커밋의 모든 파일 내용·경로·모드를 보호하고, 이전 버전의 불필요한 객체만 제거합니다. 과거 커밋은 일부 파일 없이 남을 수 있으므로 과거 빌드의 완전한 재현을 보장하지 않습니다. 기존 수집 보고서의 원본 해시와 커밋 ID는 당시 증빙으로 보존하며, 재작성된 커밋 ID는 영수증의 매핑으로 확인합니다. 원격 반영 상태도 영수증에서 확인하고, 기존 원격 이력을 다시 병합해 제거한 객체를 복원하지 않도록 합니다.

## 자료 추가와 검증

새 자료는 원본과 적용 라이선스를 확인한 뒤 기존 입력 스키마에 맞게 추가합니다. 코드·DOM·색상·이미지 구성, 출처 URL과 고정 버전, 전체 고지, 원본 및 저장 파일 해시, 검토 근거를 보존합니다. 기존 입력과 보존된 변형도 함께 대조해 같은 코드·색상·형상이나 사실상 같은 효과를 추가 카드로 늘리지 않습니다. 원본이나 고지가 불명확한 링크는 복제 권한이 있는 저장 에셋으로 취급하지 않습니다.

Promptfilm 입력은 `data/upstream/expansion12-promptfilm/`의 고정 원본·고지·`source-lock.json`·`import-plan.json`에서 오프라인으로 재생성합니다. 다음 명령은 검토된 정확한 줄 범위와 SHA256을 확인해 JavaScript 발췌문 및 독립 CC0 개념도를 만들며, 원문 JavaScript를 실행하지 않습니다. 재생성 후 아래 빌드와 검증을 실행합니다.

```sh
python scripts/import_promptfilm.py
```

```sh
python scripts/build.py
python scripts/verify_catalog.py
python scripts/recheck_consolidation.py
```

중복·유사성 재검사는 현재 대표 항목을 CSS·SVG·팔레트·GLSL·레퍼런스·이미지 기준으로 확인하고 `data/consolidation-recheck.json`을 생성합니다. `sourceReview`가 있는 저장 소스는 지원하는 14개 언어 모두 원본 증빙과 정확히 같은 본문만 검사하며, 시각적·동작 유사성은 미검토로 표시합니다. 재생성 가능한 결과 파일은 Git에 보관하지 않습니다. 기존 판정은 원본과 문맥 해시가 일치할 때만 적용됩니다. 검사에서 발견된 미검토 후보를 판단한 뒤 정책을 갱신해야 합니다. 수치·구조 비교가 전 세계의 모든 모션이나 모든 프레임에 대한 유일성을 보장하지는 않습니다. 이미지 중복·유사성 재검사에만 선택 의존성을 사용합니다.

저장량 하한은 무결성 검사와 별도로 `python scripts/verify_catalog.py --minimum-stored N`으로 지정합니다. `N`은 검증할 최소 저장 에셋 수이며 레퍼런스는 제외합니다. 과거 확장의 표본 채택률, 실제 추가 수량, 부족분과 검토한 공급 범위는 `data/expansion12-report.json`에서 확인합니다. 접근 불가·권리 불명·미지원 후보는 채택 가능 자료로 계산하지 않습니다.

```sh
python -m pip install -r scripts/phase2-requirements.txt
python scripts/recheck_consolidation.py
```

공개 원본을 확인할 때 robots.txt와 출처 약관을 따르고 접근 거부·호출 제한에서는 중단합니다. MP4/MOV/WebM은 저장하지 않으며 출처의 실행 스크립트를 사이트에서 실행하지 않습니다. 원본 코드는 추출과 권리 확인의 근거로 보존하며, 검토된 발췌문은 해당 언어와 정확한 줄 범위를 가진 실행하지 않는 원본 데이터로도 저장합니다. 이 발췌문의 개념도는 별도 CC0 코드로 제공하며 원본의 라이선스와 구분합니다. 갱신된 원본에는 기존 병합·레퍼런스 검토 정책의 해시가 맞지 않을 수 있으므로 해당 항목을 다시 검토합니다. 레퍼런스는 자동으로 최신 상태가 보장되지 않습니다.

확장별 표본과 개별 채택·제외 근거는 `data/upstream/expansion12-*/`에 보존합니다. 표본 결과는 검증한 범위에만 적용하며, 전체 공급량으로 채택률을 외삽하지 않습니다.

새 확장 입력의 `collectionEvidence`는 원본 파일·고지·저장 본문의 SHA256을 연결합니다. 빌드와 카탈로그 검증은 네트워크 접속 없이 이 증거를 검사하며, 해시 불일치·누락·프로젝트 밖 경로·파일 링크가 있으면 중단합니다. 절차형 GLSL은 원본 조각과 공개 초깃값을 보존한 로컬 시간 호스트 어댑터로 재생하고, SVG는 허용한 로컬 기하·필터·마스크만 렌더링합니다.

Grok의 후보 4곳은 사이트 전체를 복제할 수 있다는 뜻이 아닙니다. 실제 채택은 개별 작품의 공개 원본·저자·재배포 권리·미리보기·중복 검증을 통과해야 합니다. 동일 작품의 저자 배포본 또는 명시적 CC0 공개 미러를 이용하면 원래 후보 사이트와 대체 원본의 관계를 함께 보존합니다. 접근 또는 권리 확인이 막힌 후보는 저장량에 포함하지 않으며, 이번 결과와 원본 근거는 `data/grok-import-report.json` 및 `data/upstream/expansion12-grok/`에서 확인합니다.

과거 JSON 검토 기록은 당시 실행 결과·카탈로그·원문에 연결된 이력입니다. 그 안에 남은 당시 도구나 개발 문서 경로는 해당 파일이 현재도 존재한다는 보증이 아니며, 현재 재현 명령은 이 문서의 빌드·검증·재검사 명령입니다. 퇴역한 일회성 검수 도구·실행 로그·완료된 작업 사본의 경로와 해시는 보관 영수증의 `maintenanceCleanups`에 기록합니다. 과거 렌더 완료 HTML은 시각·판정 증빙이며 현재 검사 실행용 페이지가 아닙니다.

## 개발 회귀 검사

인터페이스·정책·미리보기 코드의 변경을 확인할 때 실행합니다.

```sh
python -m unittest discover -s tests -p "test_*.py"
node tests/reference-ui-check.js
node tests/variant-ui-check.js
```

`tests/preview-check.html`과 `tests/preview-check.js`는 실제 브라우저에서 CSS·SVG 렌더러와 보안 제한을 확인하는 검사 도구입니다. JavaScript 문법 검사만으로 브라우저 동작을 검증했다고 판단하지 않습니다.

방향만 다른 후보는 `python -B scripts/duplicate_audit_variants.py --output .cache/variant-candidates.json`으로 별도 선별합니다. CSS 전체 프로그램·DOM과 SVG의 순서·기하·색·타이밍을 보존한 전역 회전·반사만 비교하며, 지원하지 않는 표현은 유지합니다. 색상이 핵심인 팔레트·그라디언트나 투명 마스크, 독립 개념도끼리의 닮음은 자동 병합 근거로 사용하지 않습니다. 검토한 원본·문맥 해시를 정책에 명시해야 빌드에 반영됩니다. 정적 디자인 변형은 `design` 모드와 `design-variant` 역할로 보존합니다.

## 패키징과 사이트 자산

```sh
python scripts/package.py
```

현재 파일을 포함한 `Motion-Lab.zip`을 생성하고 ZIP 무결성을 확인합니다. 새 패키지가 필요한 경우 현재 입력으로 빌드·검증한 뒤 생성합니다. `dist/`는 정적 웹 호스팅에 사용할 수 있고 CLI·MCP는 Python 런타임과 데이터베이스를 사용합니다.

패키징은 파일과 부모 경로의 symlink·junction·reparse point 및 프로젝트 밖 경로를 거부합니다. 일반 파일로 준비한 원본을 사용하세요. ZIP은 임시 파일에서 무결성을 확인한 뒤 교체하므로 생성 실패 시 이전 ZIP을 유지합니다.

사이트 OG 이미지와 두 README의 배너는 `dist/assets/og-site.png`를 함께 사용합니다. 호스팅 주소를 정할 때 `dist/index.html`, `dist/library.html`의 `og:url`, `og:image`, `twitter:image`를 실제 HTTPS 주소로 맞춥니다.

## Takayu 모션 사전

TakayuStudio Motion Reference는 공개 목록 782개를 정적 데이터와 개별 정의에서 확인하고, 528개 기법 학습 묶음으로 정리했습니다. `data/upstream/takayu-reference/`에는 자체 작성한 예제별 사실 설명, 분류, 공개 링크, 비교 근거와 원격 파일 해시를 보관합니다. 원본 프로그램·레시피·이미지·영상·음성은 재배포하지 않습니다. `python -B scripts/import_takayu.py`로 레퍼런스 입력과 독립 CC0 개념도를 재생성할 수 있습니다. 원작의 29개 리디렉션은 782개와 별도로 중복 계산하지 않습니다.

## Design Diversity 프레젠테이션·웹 디자인

2026-11-29 기준 Design Diversity의 100개 레퍼런스를 팩당 한 건으로 수록했습니다. PPT 60개에 슬라이드 1,203장, HTML 프레젠테이션 10개에 슬라이드 187장, 웹사이트 디자인 30개에 화면 크기별 레퍼런스 그룹 90개가 있습니다. Motion Lab의 팩 상세에서 원본 순서대로 슬라이드와 화면 크기별 그룹의 이름을 확인할 수 있습니다. 실제 디자인과 템플릿은 원본 갤러리에서 볼 수 있습니다. [Design Diversity 갤러리](https://design-diversity.vercel.app/)

수집 근거는 `data/upstream/design-diversity/catalog.json`과 `data/upstream/design-diversity/LICENSE`에 보존합니다. `python -B scripts/import_design_diversity.py`로 레퍼런스 입력을 오프라인에서 재생성하고, `python -B scripts/import_design_diversity.py --check`로 기존 입력과 일치하는지 확인합니다. [Design Diversity 고정 커밋](https://github.com/epoko77-ai/design-diversity/tree/4435fb31c22be72eaa52463ede159aef1c18125e)

## 웹 UI 레퍼런스

Beautiful UI의 인터랙티브 시연, coss ui와 Componentry의 공식 컴포넌트 문서, 출시 예정인 Origin Kit의 브랜드 디자인 시연을 개별 링크와 한국어·영어 설명으로 수록합니다. 모션 효과, 타이포그래피, 상호작용 및 디자인 시스템은 각 항목이 보여 주는 동작과 용도에 맞춰 분류합니다. 원본 시연은 항목의 출처 링크에서 열 수 있습니다. [Beautiful UI](https://www.beautifului.dev/) · [Origin Kit](https://originkit.com/) · [coss ui](https://coss.com/ui) · [Componentry](https://componentry.dev/)

검토한 목록은 `data/upstream/web-ui-libraries/`에 보관합니다. `python -B scripts/import_web_ui_libraries.py`로 입력을 재생성하고, `--check`로 결과를 대조할 수 있습니다.

## Cloudflare 배포

`wrangler.jsonc`는 Workers Static Assets, 읽기 전용 API, D1 및 호출 제한을 구성합니다. GitHub 연결 없이 Wrangler로 직접 배포합니다. 다른 계정에서는 `account_id`와 D1 바인딩을 해당 계정의 값으로 바꿉니다.

```sh
npm ci
python scripts/build.py
python -B scripts/build_cloudflare.py
```

이미 검증된 `_cloudflare/`가 있으면 `--replace`를 추가합니다. 빌더는 공개 `dist/`와 경량 SKILL ZIP만 `_cloudflare/assets/`에 준비하며, 원본·라이선스를 보존한 D1 입력은 공개 폴더 밖의 `_cloudflare/catalog.sql`에 만듭니다. `.env`, Git 이력, 테스트, 원본 보관 폴더와 인증정보는 업로드하지 않습니다. 정적 보안 헤더는 자산 루트 `_headers`로 배치합니다.

에셋 추가·제거로 ID·rowid·별칭 구성이 바뀌는 확장 배포는 새 버전의 D1을 만듭니다. 이름은 `motion-lab-<카탈로그 SHA256 앞 12자리>` 형태로 지정합니다. `wrangler.jsonc`의 D1 바인딩은 실제 배포한 DB를 가리키며 로컬 자료 추가만으로 바뀌지 않습니다.

```sh
npx wrangler d1 create motion-lab-NEW_VERSION --location apac --update-config=false
```

`NEW_VERSION`을 새 카탈로그 식별자로 바꾸고, 반환된 이름과 ID를 `wrangler.jsonc`의 `DB`에 반영합니다. 비어 있는 새 DB에 한 번만 가져온 뒤 배포합니다.

```sh
npx wrangler d1 execute motion-lab-NEW_VERSION --remote --file=./_cloudflare/catalog.sql --yes
npx wrangler deploy
```

사이트 파일이나 SKILL 안내만 바뀌었고 검증된 `_cloudflare/`가 남아 있다면 `python -B scripts/build_cloudflare.py --replace --site-only` 후 `npx wrangler deploy`를 실행합니다. 이 모드는 카탈로그 해시가 같은 경우에만 기존 SQL을 보존합니다. 임시 스테이지를 정리한 뒤에는 먼저 `python -B scripts/build_cloudflare.py`로 사이트와 SQL을 다시 준비합니다. 카탈로그가 그대로면 현재 D1 바인딩을 유지하며 DB 생성·가져오기를 반복하지 않습니다. 원문과 D1 입력은 로컬에서 다시 생성할 수 있으며, D1의 공급자 Time Travel 보존도 사용할 수 있습니다. 새 버전 검수 전에는 기존 DB를 삭제하지 않습니다.

ID·rowid·별칭이 그대로인 500개 이하의 교정은 `scripts/build_d1_delta.py --baseline .review-evidence/before.sqlite --output .review-evidence/d1-delta`로 기존 D1에 적용할 변경분과 롤백 SQL을 만들 수 있습니다. 기준 SQLite는 재빌드 전에 읽기 전용 백업으로 고정하고, 현재 운영 버전에 대응하는 완전 복원용 SQL과 함께 보관합니다. 내보내기는 모든 변경 전 값과 검색 인덱스를 검증하며, 로컬 D1 구조에서 정방향·롤백·실패 복구를 대조합니다. 생성된 `forward.sql` 전체를 Wrangler의 `d1 execute DB_UUID --remote --file=... --yes` 한 번으로 가져온 뒤 사이트를 배포합니다. 이 가져오기 동안 DB 조회가 잠시 중단될 수 있습니다. SQL을 문장별로 나누거나 `BEGIN/COMMIT`을 추가하지 않습니다. 새 데이터 검증이나 사이트 배포가 실패하면 같은 방식으로 보관한 `rollback.sql` 전체를 적용합니다. 별도 DB를 만들거나 이전 DB를 삭제하지 않는 경로이며, 생성 파일은 비공개 검수 보관소에 둡니다.

25 MiB를 넘는 전체·분야별 JSON은 8 MiB 원문 조각으로 배포하고 기존 JSON URL에서 순차 스트리밍합니다. 원문을 줄이거나 Worker 메모리에 전체 파일을 올리지 않습니다. 빌더는 전체 및 조각 해시를 검증하고, 배포 뒤 전체 수량·검색·개별 원문·별칭·보안 헤더·비공개 경로·전체 JSON 해시를 확인합니다. 배포 결과는 `data/cloudflare-deployment.json`에 기록합니다.
