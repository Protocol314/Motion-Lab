![Motion Lab - motion and design for people and AI](dist/assets/og-site.png)

# Motion Lab

[English](README.md) · **한국어**

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)
![SQLite FTS5](https://img.shields.io/badge/SQLite-FTS5-003B57?style=flat-square)
![MCP stdio](https://img.shields.io/badge/MCP-stdio-222222?style=flat-square)
![KO / EN](https://img.shields.io/badge/UI-KO%20%2F%20EN-555555?style=flat-square)

사람과 AI 도구가 함께 활용하는 모션 코드, 디자인 에셋, 검토 레퍼런스 라이브러리입니다. 로컬 미리보기를 탐색하고 출처와 라이선스가 포함된 코드, 색상, 이미지를 가져올 수 있습니다.

<!-- motionlab:catalog-summary:start -->
**총 15,652건** · 저장 에셋 13,341개 + 검토 레퍼런스 2,311개 · 등록 출처 265개
아래 수량은 2026-12-07 카탈로그 기준입니다. 현재 수량은 `python -m motionlab stats`로 확인하세요.

| 자료 모음 | 수량 | 내용 |
| --- | ---: | --- |
| 모션 | 4,675 | 애니메이션, 전환, 타이포그래피, 로더, 인터랙션 효과 |
| 디자인 | 8,666 | 패턴, 형상, 일러스트, 색상, 소재 이미지, 디자인 시스템 문서 |
| 레퍼런스 | 2,311 | 검토한 예제, 라이브러리, 도구, 사례 연구, 학습 자료 |
<!-- motionlab:catalog-summary:end -->

[Motion Lab 열기](https://motion-lab.jtech-co.workers.dev/) · [데이터 저장소 탐색](https://motion-lab.jtech-co.workers.dev/repository) · [GitHub 소스 (Protocol314)](https://github.com/Protocol314/Motion-Lab)

## 빠른 시작

사이트와 경량 SKILL은 클론이나 API 키 없이 사용할 수 있습니다. 로컬 실행에는 Python 3.10 이상과 FTS5를 지원하는 SQLite가 필요합니다.

```sh
git clone https://github.com/Protocol314/Motion-Lab.git
cd Motion-Lab
python scripts/build.py
python -m motionlab serve --port 8787
```

[소개페이지](http://127.0.0.1:8787/), [라이브러리](http://127.0.0.1:8787/library.html) 또는 [데이터 저장소](http://127.0.0.1:8787/repository)를 엽니다. 소개페이지와 라이브러리는 한국어와 영어를 지원합니다. 영문 저장소에서는 문법 하이라이팅이 적용된 원본 코드, 라이선스 고지, 개별 JSON을 확인할 수 있습니다. 라이브러리 카드는 정지 상태이며 지원되는 원본은 상세 화면에서 개별 재생합니다. 실행할 수 없는 원본은 출처를 안내합니다. 로컬 서버는 루프백 주소에서만 접속할 수 있습니다.

## 자료 구성

![Motion, Design, References 자료 비율](docs/assets/catalog-composition.svg)

`python scripts/build.py`로 카탈로그를 빌드하면 그래프와 두 README의 수량 요약이 함께 자동 갱신됩니다. 보존된 원본 변형은 별도 항목으로 중복 계산하지 않습니다.

## AI 도구 연결

[경량 SKILL ZIP](https://motion-lab.jtech-co.workers.dev/dist/motion-lab-skill.zip)을 받거나 [Motion Lab SKILL 폴더](skills/motion-lab/)만 설치하면 안내와 작은 검색 도구가 공개 라이브러리를 검색한 뒤 선택한 항목을 가져옵니다. 데이터베이스, 이미지, Git 이력은 SKILL이나 AI 문맥에 통째로 넣지 않습니다. 로컬 MCP는 별도 기존 체크아웃을 가리키며, 후보 검색 후 필요한 항목만 조회합니다.

[CLI, 로컬 MCP, HTTP 및 JSON 가이드](docs/interfaces.md)와 사이트의 **AI 연결** 창에서 설정을 확인할 수 있습니다. Cloudflare 사이트는 읽기 전용 HTTP 검색·개별 항목·크기가 제한된 JSON 조회를 제공합니다. 자동화 클라이언트는 식별 가능한 `User-Agent`를 사용하세요. 일부 기본값은 서비스에 도달하기 전 Cloudflare에서 차단합니다. 로컬 MCP는 stdio 방식이며 원격 MCP 엔드포인트는 제공하지 않습니다.

## 재사용과 출처

라이선스는 **에셋별, 원본 변형별**로 적용되며, 필요한 출처 표시와 고지를 유지해야 합니다. 레퍼런스 미리보기에는 별도 조건이 적용되며 참조 작품의 사용 권한을 부여하지 않습니다. 출처 검토는 수집 코드의 실행 안전성을 보증하지 않습니다.

[수집, 재빌드 및 패키징](docs/collection.md) · [분류, 미리보기 및 권리](docs/asset-analysis.md)
