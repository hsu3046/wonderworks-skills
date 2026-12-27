# 모달과 복귀 패턴

## 제공 예제

Dialog.tsx + dialog.css를 프로젝트에 함께 복사한다. open, onRequestClose, title, children을 전달한다. 부모가 open을 false로 바꾸는 것이 닫기 확정이다. 모달 내부에서 선택만 바뀌면 dialog 인스턴스를 유지해 포커스/스크롤을 불필요하게 초기화하지 않는다. React 예제는 native dialog showModal로 배경의 입력 차단을 맡기고, 문서 스크롤과 포커스 복원은 명시적으로 처리한다.

예제의 backdrop은 실제 div의 React onClick이며, 배경 바깥 탭을 전역 document pointer listener로 감지하지 않는다. 닫기는 button이다. 예제는 한 번에 한 dialog가 열리는 흐름용이다. 중첩이 필요하면 기존 dialog 관리자 또는 스크롤 lock의 참조 수와 topmost close를 조율하는 관리자를 사용한다.

## 복귀 정보

열기 전 트리거 HTMLElement, 문서 좌표, 필요하면 레일/패널 좌표를 기록한다. 포커스는 preventScroll로 복원한다. 레일이 다시 렌더된다면 stable item ID로 트리거를 찾는다. 닫기에서 무조건 body.scrollTop=0으로 초기화하지 않는다.

focus trap은 숨겨진/disabled/inert 요소를 제외한다. native dialog나 기존 primitive가 처리하는 내용을 중복 구현해 키보드가 두 번 이동하지 않게 한다. 축소 모션에서는 개폐 효과를 줄여도 초점과 잠금 전환은 동일해야 한다.

## 경로와 앵커

공유/새로고침이 필요한 뉴스·작품은 경로형 상세가 적절할 수 있다. 기존 라우터의 modal route 기능이 있으면 검토한다. 단순 모달은 별도 URL이 필요하지 않을 수 있다. 링크 URL과 닫기 button 역할을 섞지 않는다. sticky 섹션 메뉴 이동은 정상 흐름 anchor를 사용한다.

## 검증

버튼/Escape/backdrop, 긴 상세의 독립 스크롤, Tab/Shift+Tab, 트리거 제거, 빠른 열기/닫기, 페이지 이동 시 잠금 해제를 확인한다. 중첩을 지원한다면 마지막 dialog를 닫기 전에는 배경이 잠겨 있어야 한다. console DOM nesting 경고도 실패로 검토한다.

API 근거: [HTML dialog](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/dialog). 예제는 open 속성만으로 모달을 흉내내지 않으며 showModal을 사용한다.
