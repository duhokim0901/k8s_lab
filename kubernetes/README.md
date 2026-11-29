# Memo Board (`app.py`)

Kubernetes 실습 및 DB 연동을 검증하기 위한 Flask 기반 메모 게시판 애플리케이션입니다.

## 주요 기능

- **메모 게시판 (`/`)**: 메모 목록 조회 및 신규 메모 작성
- **헬스체크 (`/healthz`)**: DB 상태와 독립적인 Liveness/Readiness 검증용 엔드포인트
- **파드 확인 (`/api/whoami`)**: 요청을 처리한 호스트명(Pod 이름) 반환 (부하분산 확인용)
- **메모 API (`/api/memos`)**: `GET` 목록 조회(최신 50건), `POST` 메모 생성 (`memo` 테이블 자동 생성)
- **지연 주입 (`/api/slow?ms=300`)**: 레이턴시 및 메트릭 수집 확인용 응답 지연 엔드포인트

## 환경변수

| 변수명 | 기본값 | 필수 여부 | 설명 |
| --- | --- | --- | --- |
| `DB_HOST` | `172.18.255.200` | 선택 | MySQL/MariaDB 호스트 |
| `DB_PORT` | `3306` | 선택 | DB 포트 |
| `DB_USER` | `user` | 선택 | DB 사용자 계정 |
| `DB_PASSWORD` | - | **필수** | DB 비밀번호 |
| `DB_NAME` | `commerce` | 선택 | 대상 데이터베이스명 |

## 로컬 실행 방법

### 1. 가상환경 생성 및 패키지 설치

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install flask pymysql