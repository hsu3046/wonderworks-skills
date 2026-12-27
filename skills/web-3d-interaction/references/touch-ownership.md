# 스크롤과 공존하는 터치 소유권

## 제품 정책부터 선택

세로 문서 안의 작품은 가로 시작 회전+세로 스크롤, 명시적 조작 모드, 별도 전체 화면 뷰어 중 요구에 맞게 정한다. 두 손가락 조작은 native pinch 확대와 충돌할 수 있으므로 해결책으로 자동 선택하지 않는다. 페이지 확대와 가장자리 내비게이션을 막지 않는다.

가로 시작 회전 예의 상태는 idle → pending → rotate 또는 scroll이다. 문턱 거리와 방향 우세 비율을 정하고, 애매한 대각선은 문서에 양보한다. rotate 확정 후 두 축을 조작할 수 있지만 이미 브라우저가 시작한 scroll을 뒤늦게 회전으로 빼앗지 않는다. 단순 tap은 짧은 시간·작은 최대 이동·단일 접촉이 모두 맞을 때 release에서 한 번 발행한다.

## 브라우저와의 계약

- 조작 영역에 `touch-action: pan-y pinch-zoom` 같은 허용 정책을 제스처 시작 전에 선언한다. 스크롤 조상까지 적용되는 정책을 확인한다. `none`을 페이지 전체에 쓰거나 회전 중 CSS를 바꿔 진행 중 pan/pinch를 되찾으려 하지 않는다.
- Pointer Events만으로 충분하면 별도 Touch Events를 추가하지 않는다. 대상 브라우저에서 확정된 한 손가락 회전이 세로로 새는 것을 재현한 경우에만 국소 non-passive touchmove에서 rotate·단일 접촉·cancelable을 모두 확인해 preventDefault한다. pending/scroll/다중 접촉/영역 밖 입력은 취소하지 않는다.
- Pointer와 Touch Events를 같이 쓰면 실제 좌표 처리/impulse 발행은 하나가 담당하고 다른 쪽은 중재만 담당하게 한다. 같은 움직임을 두 번 적분하지 않는다. 이벤트 등록 위치와 순서에 따라 중재 결과 전달이 누락되지 않는지 확인한다.
- pointercancel 이후 회전을 복원하지 않는다. pointer capture는 요소 밖 이동을 받기 위한 것이며 native pan/zoom 차단 수단이 아니다.

## 취소 전파

두 번째 손가락이 닿으면 회전과 tap 후보를 종료하고, 손가락 하나만 남아도 새 제스처 전에는 회전을 재개하지 않는다. 동시에 진행 중인 프로그램 스크롤/직접 모핑에도 사용자 중단을 알려 늦은 watchdog이 다시 목적지로 이동하지 않게 한다. 소유자가 이미 처리한 단일 회전만 문서 이동 취소에서 제외할 수 있다. 다중 접촉을 통째로 무시하지 않는다.

lostpointercapture는 실제 소유자 손실인지 확인한다. 자식 implicit capture에서 부모 explicit capture로 정상 이관할 때 자식의 이벤트가 버블링될 수 있다. 활성 pointerId/소유 요소로 구별하고 캡처 해제는 idempotent하게 처리한다.

blur·정지·모달·resize·장면 이탈·unmount에서도 소유권과 보류 중 tap을 정리한다. 모바일 클릭으로 이어질 수 있는 합성 click과 별도 tap 처리가 같은 동작을 중복 실행하지 않는지 확인한다.

## 검증

정확한 가로/세로뿐 아니라 얕은 대각선·회전 도중 세로 이동·판단 전 두 손가락·핀치 후 한 손가락·영역 밖 release를 확인한다. 실제 scroll 위치, 회전 각도, tap 1회, visualViewport 확대를 함께 본다. 손가락 정보 없는 `Event('touchmove')`는 native scrolling 재현이 아니다.

근거: [MDN touch-action](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/touch-action). 브라우저별 실제 gesture cancellation 시점은 지원 대상에서 따로 확인한다.

이 정책은 캔버스 제스처 중재용이다. 모달/드롭다운 외부 탭 닫기를 전역 pointer/touch listener로 바꾸라는 지침이 아니다.
