# 보안 감사 리포트

**대상**: Motion Lab 전체 실행 코드·빌드·배포·인터페이스 | **스택**: 정적 HTML/CSS/JS, Python 표준 라이브러리, SQLite FTS5, MCP stdio, Cloudflare Workers/D1 | **일시**: 2026-10-28

## 요약

| 심각도 | 발견 건수 | 수정 | 미해결 |
|---|---:|---:|---:|
| CRITICAL | 0 | 0 | 0 |
| HIGH | 1 | 1 | 0 |
| MEDIUM | 0 | 0 | 0 |
| LOW | 0 | 0 | 0 |

**출시 가능 여부**: 가능. 현재 기능 범위의 운영을 막는 확인된 보안 결함은 없다. HIGH 1건은 공개 사이트의 취약점이 아닌 로컬 배포 도구의 취약한 의존성 묶음이다. 최신 npm 감사에서 전체 잠금 의존성의 취약점은 0건이다. 이 판정은 향후 취약점이나 모든 장치의 GPU 실행 안전성을 보증하지 않는다.

## CRITICAL

확인된 항목 없음.

## HIGH

### H1. 배포 도구에 취약한 undici 버전 포함 - 수정 완료

- **위치**: `package.json:15`, `package-lock.json`의 Wrangler/Miniflare/undici 잠금 항목.
- **분류**: 알려진 취약점이 있는 개발 의존성. 대표 공지 CWE-248/CWE-459, GHSA-xjj6-f33q-929c.
- **뚫리는 방법**: 취약한 undici 클라이언트가 과도한 Content-Encoding과 조기 연결 종료를 조합한 서버 응답을 받으면 로컬 Node 프로세스가 종료될 수 있다. 공지는 캐시·TLS·WebSocket 등 추가 취약점도 포함한다. 실제 공격은 수행하지 않았다.
- **현재 코드 (수정 전)**:
  ```json
  {"devDependencies":{"wrangler":"4.151.1"}}
  ```
- **수정**:
  ```json
  {"devDependencies":{"wrangler":"4.154.0"}}
  ```
- **영향 범위**: 로컬 Wrangler/Miniflare 도구 체인. 사이트 브라우저 번들이나 Cloudflare Worker에는 npm 개발 의존성을 배포하지 않는다. 공개 API에서 같은 공격 경로가 확인됐다는 의미는 아니다.
- **검증**: 설치 스크립트 없이 공식 npm 패키지 갱신. Miniflare `5.20261023.1-beta`, undici `7.30.1` 확인. `npm audit`는 갱신 전 3개 영향 패키지·undici 공지 8개를 반환했고 갱신 후 0건을 반환했다. 같은 원인에서 파생된 패키지를 독립 취약점으로 중복 집계하지 않았다.
- **근거**: [undici 공식 보안 공지](https://github.com/nodejs/undici/security/advisories/GHSA-xjj6-f33q-929c), [Cloudflare 공식 릴리스](https://github.com/cloudflare/workers-sdk/releases/tag/wrangler@4.154.0).

## MEDIUM / LOW

확인된 미해결 항목 없음. 자동 스캔 경고를 검증 없이 취약점으로 집계하지 않았다.

## 확인했지만 문제 없던 항목

| 항목 | 확인 내용과 경계 |
|---|---|
| SQL 인젝션 | Worker·Python 검색/조회는 고정 조건절과 값 바인딩. FTS는 토큰 추출·인용, 필터/정렬은 허용 목록. SQL 파일 생성은 고정 템플릿과 바인딩된 SQLite quote/printf 사용. |
| XSS | 검색어·코드·설명·고지문을 textContent로 표시. SVG는 파싱 후 허용 태그/속성으로 새 DOM 생성, 외부 링크·스크립트·foreignObject 차단. CSS는 빈 sandbox iframe과 내부 CSP로 격리. 수집 JavaScript/HTML/TSX는 원문 텍스트로만 제공. |
| 시크릿 | 현재 텍스트·전체 Git 이력 50커밋의 강한 토큰 패턴 확인. Google-key 경고 5건은 보존된 공개 Google Drive 익명 페이지의 웹클라이언트 bootstrap 값이다. Motion Lab 인증정보가 아니며 공개 dist/런타임/SKILL에 전파되지 않았다. 값 자체는 리포트에 기록하지 않는다. |
| 인증·인가 | 계정·관리자·사용자별 비공개 자료·업로드·결제·수정 라우트 없음. 공개 읽기 전용 서비스로서 모든 item/search/alias 조회에 access='public' 조건. 사용자 세션/RLS를 추가해야 하는 서비스가 아니다. |
| 입력 검증 | 검색·ID·URL·쿼리 키·수치 상한, 닫힌 분류/필터. 검색 limit 100, offset 100000. MCP 입력 256 KiB, 중복 JSON 키/비유한 수/미등록 인자 거부. 상세 샤드 512 KiB, 조회 도구 SHA 검증. |
| Rate limiting | Worker/로컬 API 120회/분. Worker는 Cloudflare가 설정하는 IP 기반 제한, 바인딩이 없으면 fail-closed. 계정/인증/메일/유료 AI API 없음. |
| CSRF·헤더·HTTPS | GET/HEAD만 지원. 상태 변경/세션 쿠키 없음. CSP/nosniff/frame 차단/referrer policy/HSTS, CORS 자격증명 공개 없음. 로컬 서버는 loopback 및 Host/Origin 검사. |
| DB 권한 | Python SQLite mode=ro/query_only. D1은 서버 바인딩 뒤에 있으며 공개 핸들러에는 읽기 쿼리만 있다. Supabase/Firebase 미사용. |

### 서버 라우트 전수 목록

| 라우트 | 메서드 | 공개/권한 경계 |
|---|---|---|
| `/api/search` | GET/HEAD | 공개 원본만. 검증·바인딩·결과 크기 상한·rate limit. |
| `/api/search-index` | GET/HEAD | 같은 공개 조건, 고정 메타데이터 투영. |
| `/api/items/ID` | GET/HEAD | 공개 부모와 그에 속한 공개 별칭 원본만 1회 해석. |
| `/api/stats` | GET/HEAD | 고정 집계 메타데이터만. |
| Worker `/` | GET/HEAD | 고정 `/dist/index.html` 진입 경로. |
| Worker 전체 JSON/collection | GET/HEAD | 빌드 manifest에 등록된 공개 파일만 고정 조각으로 스트리밍. |
| Worker `/dist/*`, 로컬 정적 파일 | GET/HEAD | 공개 dist만. 숨김/내부 bulk/개발 경로 거부. 로컬 resolve 후 dist 내부 검사. 앱용 GLSL은 home-transition 1개만 허용. |
| 기타 경로/쓰기 메서드 | 404/405 | 실행·업로드·변경·원격 MCP·임의 URL 프록시 없음. |

### 빌드·수집·패키징·개인정보

- 실행 Python 모듈 12개, 스크립트 29개, Worker, 독립 SKILL helper, 웹 JS/HTML/CSS, 워크플로와 관련 회귀 검사까지 분담 수동 검토했다.
- importer는 수집 프로그램을 실행/import하지 않는다. 원문·권리·행 범위·해시를 보존한다. staging은 경로·reparse/hardlink·소유권 manifest·바이트 SHA를 검증한다. 사설 검수 아카이브/SQL/인증파일은 공개 assets 밖에 둔다.
- GitHub workflow는 main 전용·권한 축소·action SHA 고정·checkout credential 보존 해제 상태다.
- 회원정보·사용자 사진·결제 입력·분석 SDK·추적 쿠키가 없다. localStorage는 high/low 렌더링 설정만 저장한다. Worker IP는 rate-limit key에 사용하며 invocation 로그는 비활성화돼 있다. Cloudflare 자체 계정 정책은 별도 운영 영역이다.
- 원본 코드의 실행 안전성을 보증하거나 제3자 작품의 재사용 권리를 추가 부여하지 않는다.

### 자동 스캔과 회귀 검사

- 번들 VSF 루트 스캔: 5,921개 파일, 후보 507개. 수집 원문/검수 기록에만 존재했다. 스캐너는 파일 열거 6,000개와 파일당 1.5MB 제한이 있으므로 이것만으로 전체 검사를 주장하지 않았다.
- 별도 dist 스캔: 336개 파일, 원문을 담은 상세 JSON 후보 95개. 실제 실행 JS에는 해당 경고가 없고 원문은 코드 탭에서 텍스트로 표시한다.
- 누락을 보완한 focused 스캔: motionlab 12, scripts 29, Worker 1, SKILL helper 1개 - 모두 후보 0개. 전체 실행 경로는 수동 추적과 경계 회귀 검사로 확인했다.
- Python 282개 중 고유 검사 280개 통과. Windows에서 실제 symlink 생성 권한이 없는 2개는 미실행으로 기록하며, reparse 메타데이터 거부 검사는 통과했다. 샌드박스가 차단한 loopback 3개·hardlink 6개는 필요한 검사만 별도로 실행해 통과했다. 첫 임시 폴더 권한 오류는 제품 결함과 구분했다.
- Worker의 실제 SQLite/FTS5 경계 검사 24개, 원본 변형 UI/레퍼런스 UI/preview 수명 검사 통과. DOM 모형 검사는 실제 GPU 렌더링을 뜻하지 않으며 수집 모션은 실행하지 않았다.
- 영구 기록: `data/security-audit-20261028.json`. 배포 후 정상 페이지·OG·API·SKILL 및 브라우저 확인 결과도 같은 기록에 보존했다. 운영 사이트에 공격 요청은 보내지 않는다.

## 다음 조치

1. 완료: 기존 Cloudflare 사이트에 반영하고 메인·라이브러리·KO/EN AI 연결·OG·일반 읽기 API·경량 SKILL을 확인했다. 정상 읽기 확인 14개 통과, 브라우저 콘솔 오류 0건. Worker `42a4dcfc-0e37-4fc5-9121-2d12f43fb499`, 배포 소스 커밋 `1b52fd0a`. GitHub 푸시 및 D1 변경 없음.
2. 현재 기능 범위에서 추가 개발이 필요한 확인된 차단 사항은 없다. 자료 추가와 정기적인 의존성/출처 점검은 유지보수로 진행할 수 있다.

## 검수 후 파일 정리

2026-10-28: 남은 검수 이미지 5개는 기존 압축본의 객체·원본 경로·SHA-256을 실제 대조한 뒤 중복 사본을 제거했다. Python 바이트코드 8개와 빈 작업 폴더도 정리했다. 감사 원문·배포 기록·회귀 검사·재빌드 및 확장 코드는 보존했다. 최신 화면 증거의 현재 위치는 `data/security-audit-20261028.json`의 `evidence.currentScreenshotStorage`, 전체 정리 내역은 `followUpCleanup`에서 확인할 수 있다.

같은 날 후속 정리에서 GitHub Pages 전용 배포 경로를 퇴역시켰다. 공통 파일·경로 보안 검사는 `scripts/site_files.py`와 Cloudflare 회귀 검사에 보존했다. 위 CI 점검 문장은 감사 당시의 기록이며, 현재 배포·재생성 절차는 수집 문서를 따른다. 퇴역 파일의 보관 위치와 검증 결과는 `data/storage-retention.json`의 마지막 `maintenanceCleanups` 항목에 기록했다.

## 검사 한계

Git 바이너리·암호화된/패턴 미인식 시크릿, 로컬 인증 저장소, Cloudflare 계정 IAM·공급자 보존 정책은 전수 검증을 주장하지 않는다. 모든 수집 원문을 실제 실행하거나 모든 GPU/브라우저를 시험하지 않았다. 이 감사는 침투 테스트나 무결점 인증이 아니다.
