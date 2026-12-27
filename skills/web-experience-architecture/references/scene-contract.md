# 장면·상태 계약

복합 사이트의 설계 시 필요한 항목을 선택해 작성한다. 모든 단순 UI에 이 표를 요구하지 않는다.

| 장면 | 콘텐츠 목적 | 배치/스크롤 소유자 | 입력/변화 | 종료·복귀 | 모바일 형태 |
| --- | --- | --- | --- | --- | --- |
| 제품 이야기 | 핵심 특징 전달 | 문서 + sticky 시각 영역 | 스크롤 진행률→설명 강조 | 다음 섹션 | 정상 흐름 또는 짧은 sticky |
| 옵션 탐색 | 비교·선택 | 내부 수평 레일 | 선택 ID→미리보기 | 선택 유지 | 목록→상세 dialog |

## 상태 계약 예

- 콘텐츠 소유자: products + selectedId. 순서가 바뀌어도 ID를 기준으로 유지한다.
- overlay 소유자: 열린 화면 종류, 열기 전 트리거, 닫기 요청. 콘텐츠 선택을 중복 보관하지 않는다.
- 문서 스크롤: overlay가 열려 있는 동안만 잠금. 내부 상세는 자체 스크롤.
- 복귀 정책: 상세의 다음/이전 이동 후에도 목록의 기존 위치를 보존하거나 새 선택을 중앙에 표시하는 정책 중 제품 요구에 맞게 하나를 택한다.
- breakpoint 전환: 동일 selectedId를 유지하며 같은 상세 콘텐츠를 inline 또는 dialog로 표시한다. 숨겨진 두 UI가 서로 다른 선택을 갖게 하지 않는다.
- 미디어: 재생 요청과 실제 재생 상태를 구별한다. 화면 변경 시 정지/유지 정책을 명시한다.

복합 작업의 전달 형식 예:

```text
대상 장면: collection
상태 소유자: CollectionPage(selectedId)
허용 입력: previous, next, choose(id), openDetail, closeDetail
스크롤 소유자: body / horizontal rail / detail panel
복귀: trigger focus + unchanged rail offset
주소: selection does not change URL; article detail uses router
모션: selection 240ms; reduced motion immediate
```

수치는 이 예제의 값이다. 실제 디자인과 입력 장치에 맞게 바꾼다. 라우터·라이브러리·상태 관리가 이미 있으면 기존 패턴에 이 계약을 적용한다.

## 모션 일정과 자원

장면에 진입한 시점, 미디어 준비 시점, 전환이 끝난 시점을 구별한다. 모든 장식이 계속 실행되지 않도록 의미 없는 화면 밖 모션은 정지할 수 있다. 비디오 용량·디코딩·동시 실행 수를 확인하고, 저사양 기기에서 핵심 조작이 유지되는 대체 표현을 정한다. 시각적 복잡성이 데이터 모델까지 복잡하게 만들 필요는 없다.
