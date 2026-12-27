# 탐색 상태와 표현

## 단일 소유자

페이지/collection이 items와 selectedId를 소유한다. 레일, 미리보기, 상세 dialog는 같은 선택을 표시한다. 목록 순서가 달라지면 기존 ID를 유지하고 삭제되면 명시한 fallback(첫 항목/없음)을 사용한다. 예제 모델은 첫 항목을 fallback으로 사용한다.

## PC→모바일

PC에서 레일과 큰 미리보기를 함께 표시하더라도 모바일에서는 레일→상세 dialog로 바꿀 수 있다. 크기 변경은 선택 콘텐츠를 재설정하는 이벤트가 아니다. 상세 next/previous로 선택이 바뀌었을 때 닫기 후 레일 위치를 보존할지 새 선택으로 이동할지 계약에 기록한다.

## 예제 사용

createGallery(ids, initialId)는 getSnapshot(), select(id), step(delta), setItems(ids), subscribe(listener)를 제공한다. subscribe의 정리 함수를 unmount 때 호출한다. React에서는 useSyncExternalStore 또는 기존 상태 관리에 같은 규칙을 적용한다. 모달 개폐·URL은 모델에 포함하지 않는다.

centerRailItem(viewport, item, behavior)는 실제 item/client 영역 좌표로 중앙 정렬한다. 줄 간격과 가변 폭을 포함하며, 브라우저가 양 끝을 clamp하는 native finite rail용 helper다. ResizeObserver와 폰트 완료 후 필요할 때 다시 호출한다. 순환 DOM 자체를 제공하지는 않는다.

수평 레일의 부모가 grid/flex인 경우 그 부모의 intrinsic minimum도 확인한다. 레일에만 overflow:auto를 지정해도 부모가 min-content 너비로 늘어날 수 있다. 필요한 grid 열에 minmax(0,1fr), 자식에 min-width:0을 적용한다.

## 검증

0/1/N개 항목, 음수·여러 주기 이동, ID 중복 거부, 재정렬/삭제 후 선택, 키보드와 포인터의 같은 결과를 확인한다. 장식 marquee를 콘텐츠 선택 캐러셀로 잘못 연결하지 않는다. 반복 배너는 문구 한 주기 너비로 이동하고 resize 후 이음새를 확인한다.
